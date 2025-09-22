# backend/app/agent_logic.py

import json
import re
from sqlalchemy.orm import Session
from datetime import date, timedelta

from . import crud, models, schemas, llm_service
from .conversation_states import ConversationState
from .date_parser import parse_relative_date

# --- Constantes ---
OUT_OF_SCOPE_REPLY = "Mi propósito es ayudarte con las tareas del hogar. ¿Puedo asistirte con alguna tarea?"
GENERIC_COMPLETE_REPLY = "¡Fantástico! Ya lo he marcado como hecho."
NO_PENDING_CHORES_REPLY = "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."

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
        state=ConversationState.IDLE,
        context={}
    )
    return "¡Perfecto! Hemos terminado la configuración inicial. Ahora puedes añadir tareas, completarlas o invitar a miembros de tu familia diciendo, por ejemplo, 'invita a Juan'."

async def _handle_awaiting_member_to_invite_email(db: Session, user: models.User, message: str) -> str:
    context = user.conversation_context or {}
    member_name_to_invite = context.get("member_name_to_invite")

    if not member_name_to_invite:
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return "Lo siento, me he perdido. ¿A quién querías invitar?"

    member_email = message.strip()
    
    member_data = schemas.MemberCreate(name=member_name_to_invite, email=member_email)
    
    crud.create_family_member(
        db, 
        members=[member_data], 
        family_id=user.family_id, 
        inviting_user=user
    )

    crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
    return f"¡Hecho! He enviado una invitación a {member_name_to_invite} a la dirección {member_email}."

async def _handle_awaiting_remove_confirmation(db: Session, user: models.User, message: str) -> str:
    context = user.conversation_context or {}
    member_to_remove_id = context.get("member_to_remove_id")

    if not member_to_remove_id:
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return "Lo siento, hubo un error. ¿A quién querías eliminar?"
    
    if "sí" in message.lower() or "si" in message.lower():
        member_to_remove = crud.get_user_by_id(db, user_id=member_to_remove_id)
        if not member_to_remove or member_to_remove.family_id != user.family_id:
             crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
             return "Parece que ese miembro ya no está en tu familia."
        
        crud.remove_user_from_family(db, user_to_remove=member_to_remove)
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return f"Hecho. {member_to_remove.name} ha sido eliminado de la familia."
    else:
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return "Entendido. No se ha eliminado a nadie."

async def handle_idle_state(db: Session, user: models.User, message: str) -> str:
    """Maneja la conversación normal siguiendo la arquitectura en capas."""
    msg_lower = message.lower().strip()
    
    # --- Capa 1: Reglas Simples y Comandos ---
    if msg_lower in ["hola", "buenos días", "buenas tardes"]:
        return f"¡Hola, {user.name}! ¿En qué puedo ayudarte hoy?"
    if msg_lower in ["ayuda", "/ayuda", "help", "comandos"]:
        return (
            "Puedo ayudarte a gestionar las tareas de tu hogar. Intenta decirme cosas como:\n"
            "- 'Añade comprar pan para mañana'\n"
            "- '¿Qué tareas quedan pendientes?'\n"
            "- 'Invita a Juan a la familia'\n"
            "- 'Ya terminé de sacar la basura'"
        )

    # Lógica de invitación
    invitation_match = re.search(r'(invit\w*|añade)\s+a\s+([a-zA-Z\s]{2,30})', msg_lower)
    if invitation_match and "lista" not in msg_lower:
        member_name = invitation_match.group(2).strip().title()
        context = {"member_name_to_invite": member_name}
        crud.update_user_conversation_state(
            db, user.id,
            state=ConversationState.AWAITING_MEMBER_TO_INVITE_EMAIL,
            context=context
        )
        return f"¡Claro! ¿Cuál es el correo electrónico de {member_name}?"

    # --- BLOQUE DE CÓDIGO AÑADIDO PARA HT-11 ---
    # Lo he colocado aquí, junto a otras lógicas de comandos directos.
    removal_match = re.search(r'\b(elimina|saca|quita)\s+a\s+([a-zA-Z\s]{2,30})', msg_lower)
    if removal_match:
        member_name = removal_match.group(2).strip().title()
        
        if member_name.lower() == user.name.lower():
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
    # --- FIN DEL BLOQUE DE CÓDIGO AÑADIDO ---

    # --- Capa 2: Consultas a BD y Heurísticas ---
    if any(k in msg_lower for k in ["qué tareas hay", "que queda", "qué falta", "pendientes"]):
        pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
        if not pending_chores: return NO_PENDING_CHORES_REPLY
        tasks_list_str = "\n".join([f"- {chore.description}" for chore in pending_chores])
        return f"Claro, estas son las tareas pendientes:\n{tasks_list_str}"

    if any(k in msg_lower for k in ["quienes son", "miembros", "familia"]):
        members = crud.get_family_members(db, family_id=user.family_id)
        if not members: return "Aún no hay miembros en tu familia."
        member_names = [m.name for m in members]
        return f"Los miembros de tu familia son:\n" + "\n".join([f"- {name}" for name in member_names])

    completion_keywords = ["listo", "terminé", "ya", "hecho", "completado"]
    if any(keyword in msg_lower for keyword in completion_keywords):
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

    invitation_match = re.search(r'\b(invita|añade)\b.*?\b(a)\b\s+([a-zA-Z\s]{2,30})', msg_lower)
    if invitation_match and "lista" not in msg_lower and "tareas" not in msg_lower:
        member_name = invitation_match.group(3).strip().title()
        context = {"member_name_to_invite": member_name}
        crud.update_user_conversation_state(
            db, user.id,
            state=ConversationState.AWAITING_MEMBER_TO_INVITE_EMAIL,
            context=context
        )
        return f"¡Claro! ¿Cuál es el correo electrónico de {member_name}?"
    
    if any(k in msg_lower for k in ["qué tareas hay", "que queda", "qué falta", "pendientes"]):
        pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
        if not pending_chores: return NO_PENDING_CHORES_REPLY
        tasks_list_str = "\n".join([f"- {chore.description}" for chore in pending_chores])
        return f"Claro, estas son las tareas pendientes:\n{tasks_list_str}"

    if any(k in msg_lower for k in ["quienes son", "miembros", "familia"]):
        members = crud.get_family_members(db, family_id=user.family_id)
        if not members: return "Aún no hay miembros en tu familia."
        member_names = [m.name for m in members]
        return f"Los miembros de tu familia son:\n" + "\n".join([f"- {name}" for name in member_names])

    completion_keywords = ["listo", "terminé", "ya", "hecho", "completado"]
    if any(keyword in msg_lower for keyword in completion_keywords):
        response = handle_complete_chore_heuristic(message, db, user)
        if response is None:
            response = await llm_service.complete_chore_with_llm(message, user, db)
        return response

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

    if not await llm_service._is_in_scope_intent(message):
        return OUT_OF_SCOPE_REPLY

    return await llm_service.get_chat_response(message, user, db)

async def handle_chat_message(db: Session, user: models.User, message: str) -> str:
    state = ConversationState(user.conversation_state)
    state_handlers = {
        ConversationState.IDLE: handle_idle_state,
        ConversationState.AWAITING_POSTPONE_CONFIRMATION: _handle_postpone_confirmation,
        ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION: _handle_onboarding_home_description,
        ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION: _handle_onboarding_chore_confirmation,
        ConversationState.AWAITING_MEMBER_TO_INVITE_EMAIL: _handle_awaiting_member_to_invite_email,
        ConversationState.AWAITING_REMOVE_CONFIRMATION: _handle_awaiting_remove_confirmation,
    }
    handler = state_handlers.get(state)
    if handler:
        return await handler(db, user, message)
    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
    return "Parece que hubo un problema, pero ya lo solucioné. ¿En qué te puedo ayudar?"