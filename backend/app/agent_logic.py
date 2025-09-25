# backend/app/agent_logic.py

import json
import re
import unicodedata
from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import date, timedelta
from typing import Dict, Any


from . import crud, models, schemas, llm_service, email_utils
from .conversation_states import ConversationState
from .date_parser import parse_relative_date

# --- Constantes y Normalización ---
OUT_OF_SCOPE_REPLY = "Mi propósito es ayudarte con las tareas del hogar. ¿Puedo asistirte con alguna tarea?"
GENERIC_COMPLETE_REPLY = "¡Fantástico! Ya lo he marcado como hecho."
NO_PENDING_CHORES_REPLY = "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."

def normalize_text(text: str) -> str:
    """Función de ayuda para normalizar texto (minúsculas y sin acentos)."""
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn').lower()

# --- Función Auxiliar para crear respuestas ---
def create_response(text: str, replies: list[str] | None = None) -> Dict[str, Any]:
    """Crea un diccionario de respuesta estándar."""
    return {"response": text, "quick_replies": replies or []}

# --- Lógica de Disparo (Trigger) ---
def _is_planning_needed_for_week(db: Session, user: models.User) -> bool:
    family = crud.get_family(db, user.family_id)
    if not family: return False
    admin_user = db.query(models.User).filter(models.User.family_id == user.family_id).order_by(models.User.id.asc()).first()
    if not admin_user or user.id != admin_user.id: return False
    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    if family.last_planning_date and family.last_planning_date >= start_of_week: return False
    return True

# --- Manejadores de Estado de Conversación ---

async def _handle_postpone_confirmation(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    context = user.conversation_context or {}
    chore_id = context.get("chore_to_postpone_id")
    if not chore_id:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return create_response("Disculpa, me he perdido. ¿Qué querías hacer?")
    
    if "sí" in normalize_text(message) or "si" in normalize_text(message):
        tomorrow = date.today() + timedelta(days=1)
        crud.update_chore(db, chore_id=chore_id, chore_update=schemas.ChoreUpdate(due_date=tomorrow))
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return create_response("¡Hecho! La he movido para mañana.")
    else:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return create_response("Entendido. Dejaré la tarea como estaba.")

async def _handle_onboarding_home_description(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    crud.update_family(db, user.family_id, {"description": message})
    suggested_chores = await llm_service.suggest_chores_from_description(message)
    context = {"suggested_chores": suggested_chores}
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION, context=context)
    chore_list_str = "\n".join([f"- {c}" for c in suggested_chores])
    response_text = f"¡Entendido! Basado en tu descripción, he creado esta lista de tareas inicial para ti:\n\n{chore_list_str}\n\n¿Te parece bien así o prefieres modificarla?"
    return create_response(response_text, ["Confirmar", "Modificar Tareas"])

async def _handle_onboarding_chore_confirmation(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    norm_message = normalize_text(message)
    context = user.conversation_context or {}
    if "modificar" in norm_message:
        crud.update_user_conversation_state(
            db, 
            user.id, 
            state=ConversationState.ONBOARDING_AWAITING_CHORE_MODIFICATION,
            context=context  # <-- CORRECCIÓN: Preservar el contexto
        )
        return create_response("Ok, dime qué quieres cambiar. Por ejemplo: 'quita sacar la basura y añade limpiar ventanas'.")
    chores_to_create = context.get("suggested_chores", [])
    for chore_desc in chores_to_create:
        crud.create_chore(db, schemas.ChoreCreate(description=chore_desc), family_id=user.family_id)
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION, context={})
    return create_response("¡Perfecto! Ahora, para poder asignar tareas, por favor, dime quiénes viven en casa (incluyéndote a ti).")

async def _handle_onboarding_chore_modification(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    context = user.conversation_context or {}
    current_chores = context.get("suggested_chores", [])
    modified_chores = await llm_service.modify_chore_list(message, current_chores)
    new_context = {"suggested_chores": modified_chores}
    crud.update_user_conversation_state(
        db,
        user.id,
        state=ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION,
        context=new_context
    )
    chore_list_str = "\n".join([f"- {c}" for c in modified_chores])
    response_text = f"¡Lista actualizada! Así es como queda:\n\n{chore_list_str}\n\n¿La confirmamos?"
    return create_response(response_text, ["Confirmar", "Modificar Tareas"])

async def _handle_onboarding_members_description(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    normalized_message = normalize_text(message)
    solo_keywords = ["solo yo", "yo solo", "nadie mas", "solamente yo"]
    if any(keyword in normalized_message for keyword in solo_keywords):
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        crud.update_user_onboarding_step(db, user_id=user.id, step="completed")
        return create_response("¡Entendido! Ya está todo listo para empezar. ¿Qué te gustaría hacer primero?")
    
    extracted_names = await llm_service.extract_family_members_from_description(message, user_name=user.name)
    if not extracted_names: return create_response("No pude identificar los nombres. ¿Podrías intentarlo de nuevo?")

    # REGLA DE NEGOCIO (CAPA 1): Limpiar y validar la lista de nombres.
    final_names = {name for name in extracted_names if normalize_text(name) not in ["yo", "mi"]}
    final_names.add(user.name) # Asegurar que el usuario actual siempre esté en la lista.
    sorted_final_names = sorted(list(final_names))

    context = {"extracted_names": sorted(list(sorted_final_names))} # Guardar una lista ordenada
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION, context=context)
    response_text = f"Ok, he entendido que los miembros de la familia son: {', '.join(sorted(list(sorted_final_names)))}. ¿Es correcto?"
    return create_response(response_text, ["Sí, es correcto", "Corregir"])

async def _handle_onboarding_members_confirmation(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    if "corregir" in normalize_text(message):
        crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION, context={})
        return create_response("Entendido. Por favor, dime de nuevo los nombres de los miembros de tu familia.")
    
    context = user.conversation_context or {}
    all_names = context.get("extracted_names", [])
    
    other_members = [name for name in all_names if normalize_text(name) != normalize_text(user.name)]
    
    if not other_members:
        crud.update_user_onboarding_step(db, user_id=user.id, step="completed")
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return create_response("¡Genial! Todo listo para empezar. ¿Qué te gustaría hacer?")

    first_member_to_invite = other_members.pop(0)
    new_context = {"members_to_invite": other_members, "current_invite_name": first_member_to_invite}
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL, context=new_context)
    
    return create_response(f"¡Perfecto! Comencemos con las invitaciones. ¿Cuál es el correo electrónico de {first_member_to_invite}?")

async def _handle_onboarding_awaiting_member_email(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    context = user.conversation_context or {}
    member_name = context.get("current_invite_name")
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', message)
    if not email_match:
        return create_response("No parece un correo válido. Por favor, introduce el email de nuevo.")
    email = email_match.group(0)
    crud.create_family_member(db, [schemas.MemberCreate(name=member_name, email=email)], user.family_id, user)
    remaining_members = context.get("members_to_invite", [])
    if remaining_members:
        next_member = remaining_members.pop(0)
        new_context = {"members_to_invite": remaining_members, "current_invite_name": next_member}
        crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL, context=new_context)
        return create_response(f"¡Invitación enviada a {member_name}! Ahora, ¿cuál es el correo de {next_member}?")
    else:
        crud.update_user_onboarding_step(db, user_id=user.id, step="completed")
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return create_response(f"¡Invitación enviada a {member_name}! He añadido a todos. Ya está todo listo para empezar. ¿Qué te gustaría hacer primero?")

async def _handle_awaiting_member_to_invite_email(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    context = user.conversation_context or {}
    member_name = context.get("member_name_to_invite")
    if not member_name:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE)
        return create_response("Me he perdido un poco. ¿A quién querías invitar?")
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', message)
    if not email_match: return create_response("No parece un correo electrónico válido. ¿Podrías intentarlo de nuevo?")
    email = email_match.group(0)
    crud.create_family_member(db, [schemas.MemberCreate(name=member_name, email=email)], user.family_id, user)
    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE)
    return create_response(f"Perfecto. He enviado una invitación a {member_name} a la dirección {email}.")

async def _handle_remove_confirmation(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    context = user.conversation_context or {}
    member_id = context.get("member_to_remove_id")
    if not member_id:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return create_response("Disculpa, me he perdido. ¿Qué querías hacer?")
    
    if "sí" in normalize_text(message) or "si" in normalize_text(message):
        member_to_remove = crud.get_user_by_id(db, member_id)
        if not member_to_remove:
            crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
            return create_response("Parece que ese miembro ya no existe.")
        
        crud.remove_user_from_family(db=db, user_id_to_remove=member_id, family_id=user.family_id)
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return create_response(f"Hecho. He eliminado a {member_to_remove.name} de la familia.")
    else:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return create_response("Entendido, no haré ningún cambio.")

async def _handle_planning_awaiting_task_assignment(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, context={})
    return create_response("¡Perfecto! Ahora podemos empezar a asignar las tareas. (Esta lógica se implementará en la siguiente historia).")

async def handle_idle_state(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    if _is_planning_needed_for_week(db, user) and crud.get_recurrent_chore_templates(db, user.family_id):
        crud.create_weekly_chores_from_templates(db, user.family_id)
        crud.update_family(db, user.family_id, {"last_planning_date": date.today()})
        crud.update_user_conversation_state(db, user.id, state=ConversationState.PLANNING_AWAITING_TASK_ASSIGNMENT)
        return create_response(
            f"¡Hola {user.name}! Parece que es una nueva semana, ¡vamos a planificar! "
            "Ya he creado las tareas recurrentes para los próximos días. ¿Quieres añadir alguna tarea única para esta semana?"
        )
    
    msg_normalized = normalize_text(message.strip())
    if not msg_normalized:
        return create_response(f"¡Hola, {user.name}! ¿En qué puedo ayudarte hoy?")
        
    if msg_normalized in ["hola", "buenos dias", "buenas tardes"]:
        return create_response(f"¡Hola, {user.name}! ¿En qué puedo ayudarte hoy?")
    
    if msg_normalized in ["ayuda", "/ayuda", "help", "comandos"]:
        return create_response("Puedo ayudarte a gestionar las tareas de tu hogar...")

    if any(k in msg_normalized for k in ["que tareas hay", "que queda", "que falta", "pendientes"]):
        pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
        if not pending_chores:
            return create_response(NO_PENDING_CHORES_REPLY)
        return create_response(f"Claro, estas son las tareas pendientes:\n" + "\n".join([f"- {c.description}" for c in pending_chores]))

    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
    if pending_chores:
        chore_to_postpone_id = await llm_service.identify_chore_for_postponing(message, pending_chores)
        if chore_to_postpone_id:
            crud.update_user_conversation_state(db, user.id, state=ConversationState.AWAITING_POSTPONE_CONFIRMATION, context={"chore_to_postpone_id": chore_to_postpone_id})
            return create_response("No hay problema. ¿La muevo para mañana?", ["Sí", "No"])

    invitation_match = re.search(r'(invit\w*|anade)\s+a\s+([a-zA-Z\s]{2,30})', msg_normalized)
    if invitation_match and "lista" not in msg_normalized:
        member_name = invitation_match.group(2).strip().title()
        crud.update_user_conversation_state(db, user.id, state=ConversationState.AWAITING_MEMBER_TO_INVITE_EMAIL, context={"member_name_to_invite": member_name})
        return create_response(f"¡Claro! ¿Cuál es el correo electrónico de {member_name}?")

    removal_match = re.search(r'\b(elimina|saca|quita)\s+a\s+([a-zA-Z\s]{2,30})', msg_normalized)
    if removal_match:
        member_name = removal_match.group(2).strip().title()
        if normalize_text(member_name) == normalize_text(user.name):
            return create_response("No puedes eliminarte a ti mismo.")
        member_to_remove = crud.get_user_by_name_in_family(db, name=member_name, family_id=user.family_id)
        if not member_to_remove:
            return create_response(f"No encontré a nadie llamado '{member_name}' en tu familia.")
        crud.update_user_conversation_state(db, user.id, state=ConversationState.AWAITING_REMOVE_CONFIRMATION, context={"member_to_remove_id": member_to_remove.id})
        return create_response(f"¿Estás seguro de que quieres eliminar a {member_name} de la familia?", ["Sí", "No"])

    family_query_keywords = ["quienes son", "quienes somos", "miembros", "familia", "viven aqui", "vive aqui"]
    if any(k in msg_normalized for k in family_query_keywords):
        members = crud.get_family_members(db, family_id=user.family_id)
        active_members = [m.name for m in members if m.status in ['active', 'pending_invitation'] or m.id == user.id]
        if len(active_members) <= 1:
            return create_response("Parece que eres el único miembro en esta familia por ahora.")
        return create_response(f"Los miembros de tu familia son:\n" + "\n".join([f"- {name}" for name in active_members]))

    completion_keywords = ["listo", "termine", "ya", "hecho", "completado"]
    if any(keyword in msg_normalized for keyword in completion_keywords):
        response_text = await llm_service.complete_chore_with_llm(message, user, db)
        return create_response(response_text)
    
    if not await llm_service._is_in_scope_intent(message):
        return create_response(OUT_OF_SCOPE_REPLY)
    
    response_text = await llm_service.get_chat_response(message, user, db)
    return create_response(response_text)

# --- Función Principal (Enrutador) ---
async def handle_chat_message(db: Session, user: models.User, message: str) -> Dict[str, Any]:
    if user.onboarding_step == "description_pending" and not message:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION)
        return create_response(f"¡Bienvenido, {user.name}! Soy tu asistente para el hogar. Para empezar, ¿podrías describirme tu casa?")
    
    state = ConversationState(user.conversation_state)
    state_handlers = {
        ConversationState.IDLE: handle_idle_state,
        ConversationState.AWAITING_POSTPONE_CONFIRMATION: _handle_postpone_confirmation,
        ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION: _handle_onboarding_home_description,
        ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION: _handle_onboarding_chore_confirmation,
        ConversationState.ONBOARDING_AWAITING_CHORE_MODIFICATION: _handle_onboarding_chore_modification,
        ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION: _handle_onboarding_members_description,
        ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION: _handle_onboarding_members_confirmation,
        ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL: _handle_onboarding_awaiting_member_email,
        ConversationState.AWAITING_MEMBER_TO_INVITE_EMAIL: _handle_awaiting_member_to_invite_email,
        ConversationState.AWAITING_REMOVE_CONFIRMATION: _handle_remove_confirmation,
        ConversationState.PLANNING_AWAITING_TASK_ASSIGNMENT: _handle_planning_awaiting_task_assignment,
    }
    handler = state_handlers.get(state)
    if handler:
        result = await handler(db, user, message)
        return result
    
    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
    return create_response("Parece que hubo un problema, pero ya lo solucioné. ¿En qué puedo ayudarte?")