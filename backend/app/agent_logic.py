import json
import re
import unicodedata
from sqlalchemy.orm import Session
from datetime import date, timedelta

from . import crud, models, schemas, llm_service
from .conversation_states import ConversationState
from .date_parser import parse_relative_date

# --- Constantes ---
OUT_OF_SCOPE_REPLY = "Mi propósito es ayudarte con las tareas del hogar. ¿Puedo asistirte con alguna tarea?"
GENERIC_COMPLETE_REPLY = "¡Fantástico! Ya lo he marcado como hecho."
NO_PENDING_CHORES_REPLY = "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."

# --- Normalización de texto ---
def normalize_text(text: str) -> str:
    """Función de ayuda para normalizar texto (minúsculas y sin acentos)."""
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn').lower()

# --- Funciones de Ayuda (Heurísticas - Capa 2) ---
def handle_complete_chore_heuristic(message: str, db: Session, user: models.User) -> str | None:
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
    crud.update_user_conversation_state(
        db, user.id,
        state=ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION,
        context={}
    )
    return "¡Perfecto! Ahora, para poder asignar tareas, por favor, dime quiénes viven en casa."

# backend/app/agent_logic.py

import json
import re
import unicodedata
from sqlalchemy.orm import Session
from datetime import date, timedelta

from . import crud, models, schemas, llm_service
from .conversation_states import ConversationState
from .date_parser import parse_relative_date

# --- Constantes y Funciones de Ayuda ---
# ... (sin cambios)

# --- Manejadores de Estado de Conversación ---
# ... (otros manejadores sin cambios)

async def _handle_onboarding_members_description(db: Session, user: models.User, message: str) -> str:
    # --- INICIO: LÓGICA MEJORADA PARA FTUX ---
    normalized_message = normalize_text(message)
    solo_keywords = ["solo yo", "yo solo", "nadie mas", "solamente yo"]
    
    if any(keyword in normalized_message for keyword in solo_keywords):
        # Si el usuario indica que está solo, no necesitamos más confirmaciones.
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        crud.update_user_onboarding_step(db, user_id=user.id, step="completed")
        return "¡Entendido! Ya está todo listo para empezar. ¿Qué te gustaría hacer primero?"
    # --- FIN: LÓGICA MEJORADA PARA FTUX ---

    # Si no es el caso de "solo yo", procedemos con la lógica del LLM como antes.
    extracted_names = await llm_service.extract_family_members_from_description(message)
    if not extracted_names:
        return "No pude identificar los nombres. ¿Podrías intentarlo de nuevo?"

    context = {"extracted_names": extracted_names}
    crud.update_user_conversation_state(
        db, user.id,
        state=ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION,
        context=context
    )
    names_list_str = ", ".join(extracted_names)
    return f"Ok, he entendido que los miembros de la familia son: {names_list_str}. ¿Es correcto?"

async def _handle_onboarding_members_confirmation(db: Session, user: models.User, message: str) -> str:
    if "no" in message.lower():
        crud.update_user_conversation_state(
            db, user.id,
            state=ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION,
            context={}
        )
        return "Entendido. Por favor, dime de nuevo los nombres de los miembros de tu familia."

    context = user.conversation_context or {}
    extracted_names = context.get("extracted_names", [])
    names_to_create = [name for name in extracted_names if name.lower() != user.name.lower()]
    
    if names_to_create:
        members_to_create = [schemas.MemberCreate(name=name) for name in names_to_create]
        crud.create_family_member(db, members=members_to_create, family_id=user.family_id, inviting_user=user)

    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
    crud.update_user_onboarding_step(db, user_id=user.id, step="completed")
    
    if names_to_create:
        return "¡Genial! He añadido a todos a la familia. Ya está todo listo para empezar. ¿Qué te gustaría hacer primero?"
    else:
        return "¡Entendido! Ya está todo listo para empezar. ¿Qué te gustaría hacer primero?"

async def _handle_remove_confirmation(db: Session, user: models.User, message: str) -> str:
    context = user.conversation_context or {}
    member_id = context.get("member_to_remove_id")

    if not member_id:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return "Disculpa, me he perdido. ¿Qué querías hacer?"

    if "sí" in message.lower() or "si" in message.lower():
        member_to_remove = crud.get_user_by_id(db, member_id)
        if not member_to_remove:
            crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
            return "Parece que ese miembro ya no existe."
        
        crud.update_user_status(db, user_id=member_id, new_status="inactive")
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return f"Hecho. He eliminado a {member_to_remove.name} de la familia."
    else:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return "Entendido, no haré ningún cambio."


async def handle_idle_state(db: Session, user: models.User, message: str) -> str:
    """Maneja la conversación normal siguiendo la arquitectura en capas."""
    msg_normalized = normalize_text(message.strip())
    
    # --- Capa 1: Reglas Simples y Comandos ---
    if msg_normalized in ["hola", "buenos dias", "buenas tardes"]:
        return f"¡Hola, {user.name}! ¿En qué puedo ayudarte hoy?"
    if msg_normalized in ["ayuda", "/ayuda", "help", "comandos"]:
        return (
            "Puedo ayudarte a gestionar las tareas de tu hogar. Intenta decirme cosas como:\n"
            "- 'Añade comprar pan para mañana'\n"
            "- '¿Qué tareas quedan pendientes?'\n"
            "- 'Invita a Juan a la familia'\n"
            "- 'Ya terminé de sacar la basura'"
        )

    # Lógica de invitación
    invitation_match = re.search(r'(invit\w*|anade)\s+a\s+([a-zA-Z\s]{2,30})', msg_normalized)
    if invitation_match and "lista" not in msg_normalized:
        member_name = invitation_match.group(2).strip().title()
        context = {"member_name_to_invite": member_name}
        crud.update_user_conversation_state(
            db, user.id,
            state=ConversationState.AWAITING_MEMBER_TO_INVITE_EMAIL,
            context=context
        )
        return f"¡Claro! ¿Cuál es el correo electrónico de {member_name}?"

    # Lógica de eliminación de miembros
    removal_match = re.search(r'\b(elimina|saca|quita)\s+a\s+([a-zA-Z\s]{2,30})', msg_normalized)
    if removal_match:
        member_name = removal_match.group(2).strip().title()
        
        if normalize_text(member_name) == normalize_text(user.name):
            return "No puedes eliminarte a ti mismo."

        member_to_remove = crud.get_user_by_name_in_family(db, name=member_name, family_id=user.family_id)
        
        if not member_to_remove:
            return f"No encontré a nadie llamado '{member_name}' en tu familia."

        context = {"member_to_remove_id": member_to_remove.id}
        crud.update_user_conversation_state(
            db, user.id,
            state=ConversationState.AWAITING_REMOVE_CONFIRMATION,
            context=context
        )
        return f"¿Estás seguro de que quieres eliminar a {member_name} de la familia?"

    # --- Capa 2: Consultas a BD y Heurísticas ---
    if any(k in msg_normalized for k in ["que tareas hay", "que queda", "que falta", "pendientes"]):
        pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
        if not pending_chores: return NO_PENDING_CHORES_REPLY
        tasks_list_str = "\n".join([f"- {chore.description}" for chore in pending_chores])
        return f"Claro, estas son las tareas pendientes:\n{tasks_list_str}"

    family_query_keywords = ["quienes son", "quienes somos", "miembros", "familia", "viven aqui", "vive aqui"]
    if any(k in msg_normalized for k in family_query_keywords):
        members = crud.get_family_members(db, family_id=user.family_id)
        active_members = [m.name for m in members if m.status in ['active', 'pending_invitation'] or m.id == user.id]
        if len(active_members) <= 1:
            return "Parece que eres el único miembro en esta familia por ahora."
        member_list_str = "\n".join([f"- {name}" for name in active_members])
        return f"Los miembros de tu familia son:\n{member_list_str}"

    completion_keywords = ["listo", "termine", "ya", "hecho", "completado"]
    if any(keyword in msg_normalized for keyword in completion_keywords):
        response = handle_complete_chore_heuristic(message, db, user)
        if response is None:
            response = await llm_service.complete_chore_with_llm(message, user, db)
        return response

    # --- Capa 2.5: Detección de intenciones complejas (LLM barato) ---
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

    # --- Capa 3: Creación de Tareas (LLM principal) y Fallback ---
    if not await llm_service._is_in_scope_intent(message):
        return OUT_OF_SCOPE_REPLY

    return await llm_service.get_chat_response(message, user, db)


# --- Función Principal (Enrutador) ---
async def handle_chat_message(db: Session, user: models.User, message: str) -> str:
    # Lógica de Onboarding primero
    if user.onboarding_step != "completed" and not message:
         # El estado inicial se fuerza aquí si el onboarding no está completo
        crud.update_user_conversation_state(
            db, 
            user.id, 
            state=ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION
        )
        return f"¡Bienvenido, {user.name}! Soy tu asistente personal para el hogar. Para empezar, ¿podrías describirme brevemente tu casa? Por ejemplo: 'Es un departamento de 2 habitaciones y 2 baños con balcón'."

    state = ConversationState(user.conversation_state)
    state_handlers = {
        ConversationState.IDLE: handle_idle_state,
        ConversationState.AWAITING_POSTPONE_CONFIRMATION: _handle_postpone_confirmation,
        ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION: _handle_onboarding_home_description,
        ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION: _handle_onboarding_chore_confirmation,
        ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION: _handle_onboarding_members_description,
        ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION: _handle_onboarding_members_confirmation,
        ConversationState.AWAITING_REMOVE_CONFIRMATION: _handle_remove_confirmation,
    }
    handler = state_handlers.get(state)
    
    if handler:
        return await handler(db, user, message)
    
    # Fallback por si el estado es inválido o no se encuentra un manejador
    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
    return "Parece que hubo un problema, pero ya lo solucioné. ¿En qué te puedo ayudar?"