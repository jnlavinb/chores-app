import json
from sqlalchemy.orm import Session
from datetime import date, timedelta # <-- IMPORTACIÓN CORREGIDA Y AÑADIDA

from . import crud, models, schemas, llm_service
from .conversation_states import ConversationState
from .date_parser import parse_relative_date

# --- Constantes ---
OUT_OF_SCOPE_REPLY = "Mi propósito es ayudarte con las tareas del hogar. ¿Puedo asistirte con alguna tarea?"
GENERIC_COMPLETE_REPLY = "¡Fantástico! Ya lo he marcado como hecho."
NO_PENDING_CHORES_REPLY = "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."

# --- Funciones de Ayuda (Heurísticas - Capa 2) ---
def handle_complete_chore_heuristic(message: str, db: Session, user: models.User) -> str | None:
    """
    Intenta completar una tarea usando una heurística simple de coincidencia de palabras.
    Devuelve None si no encuentra una coincidencia clara, para escalar al LLM.
    """
    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
    if not pending_chores:
        return NO_PENDING_CHORES_REPLY
        
    message_words = set(message.lower().split())
    best_match = None
    highest_score = 0
    for chore in pending_chores:
        chore_words = set(chore.description.lower().split())
        score = len(message_words.intersection(chore_words))
        if score > highest_score:
            highest_score = score
            best_match = chore
            
    if best_match and highest_score > 0:
        crud.update_chore_status(db, chore_id=best_match.id, status="completed")
        return f"¡Genial! Ya he marcado '{best_match.description}' como completada."
    
    completion_keywords = ["listo", "terminé", "ya", "hecho", "completado"]
    if any(keyword in message.lower() for keyword in completion_keywords):
        return None 
        
    return GENERIC_COMPLETE_REPLY

# --- Manejadores de Estado de Conversación ---

async def _handle_postpone_confirmation(db: Session, user: models.User, message: str) -> str:
    """Maneja la confirmación del usuario para posponer una tarea."""
    context = user.conversation_context or {}
    chore_id = context.get("chore_to_postpone_id")

    if not chore_id:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return "Disculpa, me he perdido. ¿Qué querías hacer?"

    if "sí" in message.lower() or "si" in message.lower() or "ya" in message.lower():
        tomorrow = date.today() + timedelta(days=1)
        crud.update_chore(db, chore_id=chore_id, chore_update=schemas.ChoreUpdate(due_date=tomorrow))
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return "¡Hecho! La he movido para mañana."
    else:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return "Entendido. Dejaré la tarea como estaba."

async def _handle_onboarding_home_description(db: Session, user: models.User, message: str) -> str:
    """Maneja el primer paso del onboarding: descripción del hogar."""
    crud.update_family(db, user.family_id, {"description": message})
    suggested_chores = await llm_service.suggest_chores_from_description(message)
    
    chore_objects = []
    for chore_desc in suggested_chores:
        chore_obj = crud.create_chore(db, schemas.ChoreCreate(description=chore_desc), family_id=user.family_id)
        chore_objects.append({"id": chore_obj.id, "description": chore_obj.description})

    context = {"suggested_chores": chore_objects}
    crud.update_user_conversation_state(
        db, user.id,
        state=ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION,
        context=context
    )
    chore_list_str = "\n".join([f"- {c}" for c in suggested_chores])
    return (
        f"¡Entendido! Basado en tu descripción, he creado esta lista de tareas inicial para ti:\n\n"
        f"{chore_list_str}\n\n"
        "¿Te parece bien esta lista? Puedes decirme si quieres 'añadir' o 'quitar' alguna tarea, o simplemente decir 'sí' para continuar."
    )

async def _handle_onboarding_chore_confirmation(db: Session, user: models.User, message: str) -> str:
    """Maneja la confirmación de tareas durante el onboarding."""
    crud.update_user_conversation_state(
        db, user.id,
        state=ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION,
        context={}
    )
    return "¡Perfecto! Ahora, para poder asignar tareas, por favor, dime quiénes viven en casa. Por ejemplo: 'Vivimos mi esposa Ana, mi hijo Leo y yo, Juan.'"

async def _handle_onboarding_members_description(db: Session, user: models.User, message: str) -> str:
    """Maneja la descripción de miembros de la familia durante el onboarding."""
    extracted_names = await llm_service.extract_family_members_from_description(message)
    if not extracted_names:
        return "No pude identificar los nombres. ¿Podrías intentarlo de nuevo, por favor? Por ejemplo: 'Somos Ana, Leo y Juan'."

    context = {"extracted_names": extracted_names}
    crud.update_user_conversation_state(
        db, user.id,
        state=ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION,
        context=context
    )
    names_list_str = ", ".join(extracted_names)
    return f"Ok, he entendido que los miembros de la familia son: {names_list_str}. ¿Es correcto?"

async def _handle_onboarding_members_confirmation(db: Session, user: models.User, message: str) -> str:
    """Maneja la confirmación de miembros y finaliza el onboarding."""
    if "no" in message.lower():
        crud.update_user_conversation_state(
            db, user.id,
            state=ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION,
            context={}
        )
        return "Entendido. Por favor, dime de nuevo los nombres de los miembros de tu familia."

    context = user.conversation_context or {}
    names_to_create = context.get("extracted_names", [])
    members_to_create = [schemas.MemberCreate(name=name) for name in names_to_create]
    
    if members_to_create:
        crud.create_family_member(db, members=members_to_create, family_id=user.family_id)

    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
    return "¡Genial! He añadido a todos a la familia. A partir de ahora, estoy listo para ayudarte a organizar tu hogar. ¿Qué te gustaría hacer primero?"

async def handle_idle_state(db: Session, user: models.User, message: str) -> str:
    """
    Maneja la conversación normal siguiendo una arquitectura en capas.
    """
    msg_lower = message.lower()
    
    # --- Capa 2: Comandos directos y heurísticas ---
    if any(k in msg_lower for k in ["qué tareas hay", "que queda", "qué falta", "pendientes"]):
        pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
        if not pending_chores: return NO_PENDING_CHORES_REPLY
        tasks_list_str = "\n".join([f"- {chore.description}" for chore in pending_chores])
        return f"Claro, estas son las tareas pendientes:\n{tasks_list_str}"

    if any(k in msg_lower for k in ["quienes son", "miembros", "familia"]):
        members = crud.get_family_members(db, family_id=user.family_id)
        active_members = [m.name for m in members if m.status == 'active']
        if not active_members: return "Aún no hay miembros activos en tu familia."
        return f"Los miembros de tu familia son:\n" + "\n".join([f"- {name}" for name in active_members])

    completion_keywords = ["listo", "terminé", "ya", "hecho", "completado"]
    if any(keyword in msg_lower for keyword in completion_keywords):
        response = handle_complete_chore_heuristic(message, db, user)
        if response is None:
            response = await llm_service.complete_chore_with_llm(message, user, db)
        return response

    # --- Capa 2.5: Detección de intenciones más complejas ---
    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
    if pending_chores:
        chore_to_postpone_id = await llm_service.identify_chore_for_postponing(message, pending_chores)
        if chore_to_postpone_id:
            context = {"chore_to_postpone_id": chore_to_postpone_id}
            crud.update_user_conversation_state(
                db, user.id,
                state=ConversationState.AWAITING_POSTPONE_CONFIRMATION,
                context=context
            )
            return "¿No hay problema. La muevo para mañana?"

    # --- Capa 3: Creación de Tareas y Fallback ---
    if not await llm_service._is_in_scope_intent(message):
        return OUT_OF_SCOPE_REPLY

    return await llm_service.get_chat_response(message, user, db)

# --- Función Principal (Enrutador) ---
async def handle_chat_message(db: Session, user: models.User, message: str) -> str:
    """Enruta el mensaje del usuario basado en el estado de la conversación."""
    state = ConversationState(user.conversation_state)

    state_handlers = {
        ConversationState.IDLE: handle_idle_state,
        ConversationState.AWAITING_POSTPONE_CONFIRMATION: _handle_postpone_confirmation,
        ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION: _handle_onboarding_home_description,
        ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION: _handle_onboarding_chore_confirmation,
        ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION: _handle_onboarding_members_description,
        ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION: _handle_onboarding_members_confirmation,
    }

    handler = state_handlers.get(state)
    if handler:
        return await handler(db, user, message)

    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
    return "Parece que hubo un problema, pero ya lo solucioné. ¿En qué te puedo ayudar?"