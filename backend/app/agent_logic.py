# backend/app/agent_logic.py

import json
import re
import unicodedata
from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import date, timedelta
from typing import Dict, Any, List, Optional

from . import crud, models, schemas, llm_service
from .conversation_states import ConversationState

# --- Constantes y Normalización ---
OUT_OF_SCOPE_REPLY = "Mi propósito es ayudarte con las tareas del hogar. ¿Puedo asistirte con alguna tarea?"
GENERIC_ERROR_REPLY = "Parece que hubo un problema, pero ya lo solucioné. ¿En qué puedo ayudarte?"
NO_PENDING_CHORES_REPLY = "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."
GENERIC_COMPLETE_REPLY = "¡Fantástico! Ya lo he marcado como hecho."

def normalize_text(text: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn').lower()

def get_remaining_week_days() -> list[Dict[str, Any]]:
    """
    Obtiene los días disponibles para planificar.
    
    Lógica:
    - Si es domingo en Chile: devuelve todos los días de la semana SIGUIENTE (lunes a domingo)
    - Si es otro día (lunes-sábado): devuelve los días restantes de la semana ACTUAL (desde hoy)
    """
    from .date_utils import get_chile_date, is_sunday_in_chile
    
    today_chile = get_chile_date()
    days_of_week = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    remaining_days = []
    
    if is_sunday_in_chile():
        # Domingo: planificar para la semana SIGUIENTE - mostrar todos los días (0-6)
        for i in range(0, 7):
            day_name = days_of_week[i]
            remaining_days.append({"label": day_name, "value": str(i)})
    else:
        # Lunes-Sábado: planificar para la semana ACTUAL - mostrar días restantes desde hoy
        for i in range(today_chile.weekday(), 7):
            day_name = days_of_week[i]
            remaining_days.append({"label": day_name, "value": str(i)})
    
    return remaining_days

def _is_admin(db: Session, user: models.User) -> bool:
    """Verifica si el usuario es el primer miembro (admin) de la familia."""
    first_user = db.query(models.User).filter(models.User.family_id == user.family_id).order_by(models.User.id.asc()).first()
    if not first_user:
        return False
    return first_user.id == user.id

def _present_next_planning_chore(db: Session, user: models.User) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    planning_queue = context.get("planning_queue", [])
    
    if not planning_queue:
        # 🆕 Marcar planificación como completada
        crud.mark_planning_completed(db, user.id)
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return schemas.ChatResponse(response="¡Hemos terminado de configurar las tareas recurrentes para esta semana!")

    next_chore_id = planning_queue[0]
    next_chore = crud.get_chore(db, next_chore_id)
    
    if not next_chore:
        planning_queue.pop(0)
        updated_user = crud.update_user_conversation_state(db, user.id, user.conversation_state, {"planning_queue": planning_queue})
        return _present_next_planning_chore(db, updated_user)

    context["current_chore_id"] = next_chore.id
    context["current_chore_description"] = next_chore.description
    crud.update_user_conversation_state(db, user.id, ConversationState.PLANNING_AWAITING_CHORE_RECURRENCE_CONFIRMATION, context)
    
    total_recurrent_chores = context.get("total_recurrent_chores", len(planning_queue))
    greeting = "Empecemos con" if len(planning_queue) == total_recurrent_chores else "Siguiente tarea"

    return schemas.ChatResponse(
        response=f"{greeting}: **{next_chore.description}**. ¿Quieres repetirla esta semana?",
        reply_options=schemas.ReplyOption(
            type="buttons", 
            label="Confirmar recurrencia", 
            payload={"options": [{"label": "Sí, repetir esta semana", "value": "yes"}, {"label": "No, saltar esta semana", "value": "no"}]}
        )
    )


async def _handle_planning_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    normalized = normalize_text(message)
    if "planificar" in normalized or "planning" in normalized:
        if not _is_admin(db, user):
            return schemas.ChatResponse(response="Solo el administrador de la familia puede iniciar la planificación semanal.")

        recurrent_chores = crud.get_recurrent_chore_templates(db, user.family_id)
        if not recurrent_chores:
            return schemas.ChatResponse(response="No hay tareas recurrentes configuradas para planificar.")
        
        chore_ids = [c.id for c in recurrent_chores]
        context = { "planning_queue": chore_ids, "total_recurrent_chores": len(chore_ids) }
        updated_user = crud.update_user_conversation_state(db, user.id, ConversationState.PLANNING_AWAITING_CHORE_RECURRENCE_CONFIRMATION, context)
        return _present_next_planning_chore(db, updated_user)
    return None

async def _handle_planning_recurrence_confirmation(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    current_chore_desc = context.get("current_chore_description")
    
    if message == "yes":
        crud.update_user_conversation_state(db, user.id, ConversationState.PLANNING_AWAITING_DAY_SELECTION, context)
        return schemas.ChatResponse(
            response=f"Perfecto. ¿Qué días quieres hacer la tarea '{current_chore_desc}'?",
            reply_options=schemas.ReplyOption(type="multiselect", label="Selecciona los días", payload={"options": get_remaining_week_days()})
        )
    else: # message == "no"
        planning_queue = context.get("planning_queue", [])
        if planning_queue:
            planning_queue.pop(0) # Se procesa y elimina la tarea actual de la cola
        
        context.pop("current_chore_id", None)
        context.pop("current_chore_description", None)
        context["planning_queue"] = planning_queue

        updated_user = crud.update_user_conversation_state(db, user.id, user.conversation_state, context)
        return _present_next_planning_chore(db, updated_user)

async def _handle_planning_day_selection(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    chore_description = context.get("current_chore_description")
    try:
        payload = json.loads(message)
        day_indices = [int(day) for day in payload.get("selected_days", [])]
    except (json.JSONDecodeError, TypeError, ValueError):
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return schemas.ChatResponse(response=GENERIC_ERROR_REPLY)

    # Crear las instancias de tareas para la semana
    if chore_description and day_indices:
        crud.create_chore_instances_for_week(db, user.family_id, chore_description, day_indices)
        # Refrescar el usuario para asegurar que los cambios estén reflejados
        db.refresh(user)
    
    planning_queue = context.get("planning_queue", [])
    if planning_queue:
        planning_queue.pop(0) # Se procesa y elimina la tarea actual de la cola

    context.pop("current_chore_id", None)
    context.pop("current_chore_description", None)
    context["planning_queue"] = planning_queue
    
    updated_user = crud.update_user_conversation_state(db, user.id, user.conversation_state, context)
    return _present_next_planning_chore(db, updated_user)



async def _handle_greeting_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    msg_normalized = normalize_text(message.strip())
    if not msg_normalized or msg_normalized in ["hola", "buenos dias", "buenas tardes"]:
        return schemas.ChatResponse(response=f"¡Hola, {user.name}! ¿En qué puedo ayudarte hoy?")
    return None

async def _handle_help_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    if normalize_text(message.strip()) in ["ayuda", "/ayuda", "help", "comandos"]:
        return schemas.ChatResponse(response="Puedo ayudarte a gestionar las tareas de tu hogar...")
    return None

async def _handle_chore_query_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    if any(k in normalize_text(message) for k in ["que tareas hay", "que queda", "que falta", "pendientes"]):
        pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
        if not pending_chores:
            return schemas.ChatResponse(response=NO_PENDING_CHORES_REPLY)
        chore_list = "\n".join([f"- {c.description}" for c in pending_chores])
        return schemas.ChatResponse(response=f"Claro, estas son las tareas pendientes:\n{chore_list}")
    return None

async def _handle_member_query_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    keywords = ["quienes son", "quienes somos", "miembros", "familia", "viven aqui", "vive aqui"]
    if any(k in normalize_text(message) for k in keywords):
        members = crud.get_family_members(db, family_id=user.family_id)
        active_members = [m.name for m in members if m.status in ['active', 'pending_invitation']] or [user.name]
        return schemas.ChatResponse(response=f"Los miembros de tu familia son:\n" + "\n".join([f"- {name}" for name in active_members]))
    return None

async def _handle_invitation_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    match = re.search(r'(invit\w*|anade)\s+a\s+([a-zA-Z\s]{2,30})', normalize_text(message))
    if match and "lista" not in normalize_text(message):
        member_name = match.group(2).strip().title()
        crud.update_user_conversation_state(db, user.id, state=ConversationState.AWAITING_MEMBER_TO_INVITE_EMAIL, context={"member_name_to_invite": member_name})
        return schemas.ChatResponse(response=f"¡Claro! ¿Cuál es el correo electrónico de {member_name}?")
    return None

async def _handle_removal_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    match = re.search(r'\b(elimina|saca|quita)\s+a\s+([a-zA-Z\s]{2,30})', normalize_text(message))
    if match:
        member_name = match.group(2).strip().title()
        if normalize_text(member_name) == normalize_text(user.name):
            return schemas.ChatResponse(response="No puedes eliminarte a ti mismo.")
        member_to_remove = crud.get_user_by_name_in_family(db, name=member_name, family_id=user.family_id)
        if not member_to_remove:
            return schemas.ChatResponse(response=f"No encontré a nadie llamado '{member_name}' en tu familia.")
        crud.update_user_conversation_state(db, user.id, state=ConversationState.AWAITING_REMOVE_CONFIRMATION, context={"member_to_remove_id": member_to_remove.id})
        return schemas.ChatResponse(response=f"¿Estás seguro de que quieres eliminar a {member_name} de la familia?")
    return None

async def _handle_completion_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    if any(keyword in normalize_text(message) for keyword in ["listo", "termine", "ya", "hecho", "completado"]):
        response_text = await llm_service.complete_chore_with_llm(message, user, db)
        return schemas.ChatResponse(response=response_text)
    return None

async def _handle_postpone_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
    if pending_chores:
        chore_to_postpone_id = await llm_service.identify_chore_for_postponing(message, pending_chores)
        if chore_to_postpone_id:
            crud.update_user_conversation_state(db, user.id, state=ConversationState.AWAITING_POSTPONE_CONFIRMATION, context={"chore_to_postpone_id": chore_to_postpone_id})
            return schemas.ChatResponse(response="No hay problema. ¿La muevo para mañana?")
    return None

async def _handle_postpone_confirmation(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    chore_id = context.get("chore_to_postpone_id")
    if not chore_id:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response="Disculpa, me he perdido. ¿Qué querías hacer?")
    if "sí" in normalize_text(message) or "si" in normalize_text(message):
        tomorrow = date.today() + timedelta(days=1)
        crud.update_chore(db, chore_id=chore_id, chore_update=schemas.ChoreUpdate(due_date=tomorrow))
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response="¡Hecho! La he movido para mañana.")
    else:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response="Entendido. Dejaré la tarea como estaba.")

async def _handle_onboarding_home_description(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    if message:
        crud.update_family(db, user.family_id, {"description": message})
    
    suggested_chores = await llm_service.suggest_chores_from_description(message)
    context = {"suggested_chores": suggested_chores}
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION, context=context)
    
    chore_list_str = "\n".join([f"- {c}" for c in suggested_chores])
    
    return schemas.ChatResponse(
        response=f"¡Entendido! Basado en tu descripción, he creado esta lista de tareas inicial para ti:\n\n{chore_list_str}\n\n¿Te parece bien así o prefieres modificarla?",
        reply_options=schemas.ReplyOption(
            type="buttons",
            label="Confirmar lista",
            payload={"options": [{"label": "Sí, me parece bien", "value": "si"}, {"label": "Modificar lista", "value": "modificar"}]}
        )
    )

async def _handle_onboarding_chore_confirmation(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    norm_message = normalize_text(message)
    context = user.conversation_context or {}
    if "modificar" in norm_message:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_CHORE_MODIFICATION, context=context)
        return schemas.ChatResponse(response="Ok, dime qué quieres cambiar. Por ejemplo: 'quita sacar la basura y añade limpiar ventanas'.")
    chores_to_create = context.get("suggested_chores", [])
    for chore_desc in chores_to_create:
        crud.create_chore(db, schemas.ChoreCreate(description=chore_desc), family_id=user.family_id)
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION, context={})
    return schemas.ChatResponse(response="¡Perfecto! Ahora, para poder asignar tareas, por favor, dime quiénes viven en casa (incluyéndote a ti).")

async def _handle_onboarding_chore_modification(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    current_chores = context.get("suggested_chores", [])
    modified_chores = await llm_service.modify_chore_list(message, current_chores)
    new_context = {"suggested_chores": modified_chores}
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION, context=new_context)
    chore_list_str = "\n".join([f"- {c}" for c in modified_chores])
    
    return schemas.ChatResponse(
        response=f"¡Lista actualizada! Así es como queda:\n\n{chore_list_str}\n\n¿La confirmamos?",
        reply_options=schemas.ReplyOption(
            type="buttons",
            label="Confirmar lista modificada",
            payload={"options": [{"label": "Confirmar", "value": "si"}, {"label": "Modificar de nuevo", "value": "modificar"}]}
        )
    )

async def _handle_onboarding_members_description(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    normalized_message = normalize_text(message)
    if any(keyword in normalized_message for keyword in ["solo yo", "yo solo", "nadie mas", "solamente yo", "vivo solo"]):
        crud.update_user_onboarding_step(db, user_id=user.id, step="completed")
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response="¡Entendido! Ya está todo listo para empezar. ¿Qué te gustaría hacer primero?")
    
    extracted_names = await llm_service.extract_family_members_from_description(message)
    if not extracted_names: return schemas.ChatResponse(response="No pude identificar los nombres. ¿Podrías intentarlo de nuevo?")
    
    final_names = sorted(list(set([name.strip().title() for name in extracted_names] + [user.name])))

    context = {"extracted_names": final_names}
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION, context=context)
    
    return schemas.ChatResponse(
        response=f"Ok, he entendido que los miembros de la familia son: {', '.join(final_names)}. ¿Es correcto?",
        reply_options=schemas.ReplyOption(
            type="buttons",
            label="Confirmar miembros",
            payload={"options": [{"label": "Sí, es correcto", "value": "si"}, {"label": "Corregir", "value": "corregir"}]}
        )
    )

async def _handle_onboarding_members_confirmation(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    if "corregir" in normalize_text(message):
        crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION, context={})
        return schemas.ChatResponse(response="Entendido. Por favor, dime de nuevo los nombres de los miembros de tu familia.")
    context = user.conversation_context or {}
    all_names = context.get("extracted_names", [])
    other_members = [name for name in all_names if normalize_text(name) != normalize_text(user.name)]
    if not other_members:
        crud.update_user_onboarding_step(db, user_id=user.id, step="completed")
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response="¡Genial! Todo listo para empezar. ¿Qué te gustaría hacer?")
    first_member_to_invite = other_members.pop(0)
    new_context = {"members_to_invite": other_members, "current_invite_name": first_member_to_invite}
    crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL, context=new_context)
    return schemas.ChatResponse(response=f"¡Perfecto! Comencemos con las invitaciones. ¿Cuál es el correo electrónico de {first_member_to_invite}?")

async def _handle_onboarding_awaiting_member_email(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    member_name = context.get("current_invite_name")
    norm_message = normalize_text(message)
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', message)
    response_intro = ""
    if email_match:
        email_to_use = email_match.group(0)
        crud.create_family_member(db, [schemas.MemberCreate(name=member_name, email=email_to_use)], user.family_id, user)
        response_intro = f"¡Invitación enviada a {member_name}!"
    elif any(word in norm_message for word in ["no tiene", "saltar", "no"]):
        crud.create_family_member(db, [schemas.MemberCreate(name=member_name)], user.family_id, user)
        response_intro = f"Ok, he añadido a {member_name} sin correo."
    else:
        return schemas.ChatResponse(response="No parece un correo válido. Por favor, introduce el email de nuevo o escribe 'saltar'.")
    remaining_members = context.get("members_to_invite", [])
    if remaining_members:
        next_member = remaining_members.pop(0)
        new_context = {"members_to_invite": remaining_members, "current_invite_name": next_member}
        crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL, context=new_context)
        return schemas.ChatResponse(response=f"{response_intro} Ahora, ¿cuál es el correo de {next_member}?")
    else:
        crud.update_user_onboarding_step(db, user_id=user.id, step="completed")
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response=f"{response_intro} He añadido a todos. Ya está todo listo para empezar.")

async def _handle_awaiting_member_to_invite_email(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    member_name = context.get("member_name_to_invite")
    if not member_name:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE)
        return schemas.ChatResponse(response="Me he perdido un poco. ¿A quién querías invitar?")
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', message)
    if not email_match: return schemas.ChatResponse(response="No parece un correo electrónico válido. ¿Podrías intentarlo de nuevo?")
    email = email_match.group(0)
    crud.create_family_member(db, [schemas.MemberCreate(name=member_name, email=email)], user.family_id, user)
    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE)
    return schemas.ChatResponse(response=f"Perfecto. He enviado una invitación a {member_name} a la dirección {email}.")

async def _handle_remove_confirmation(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    member_id = context.get("member_to_remove_id")
    if not member_id:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response="Disculpa, me he perdido. ¿Qué querías hacer?")
    if "sí" in normalize_text(message) or "si" in normalize_text(message):
        member_to_remove = crud.get_user_by_id(db, member_id)
        if not member_to_remove:
            crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
            return schemas.ChatResponse(response="Parece que ese miembro ya no existe.")
        crud.remove_user_from_family(db=db, user_id_to_remove=member_id, family_id=user.family_id)
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response=f"Hecho. He eliminado a {member_to_remove.name} de la familia.")
    else:
        crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
        return schemas.ChatResponse(response="Entendido, no haré ningún cambio.")

async def _handle_awaiting_recurrence_confirmation(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    chore_description = context.get("chore_description")
    if not chore_description:
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return schemas.ChatResponse(response=GENERIC_ERROR_REPLY)
    if message == 'yes':
        crud.update_user_conversation_state(db, user.id, ConversationState.AWAITING_RECURRENCE_DAY_SELECTION, context)
        return schemas.ChatResponse(
            response=f"Entendido. ¿Qué días de la semana se repite '{chore_description}'?",
            reply_options=schemas.ReplyOption(type="multiselect", label="Selecciona los días de recurrencia", payload={"options": [{"label": day, "value": str(i)} for i, day in enumerate(["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"])]})
        )
    else: 
        crud.create_chore(db, schemas.ChoreCreate(description=chore_description), user.family_id)
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return schemas.ChatResponse(response=f"Ok, he añadido '{chore_description}' a la lista como una tarea única.")

async def _handle_awaiting_recurrence_day_selection(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    context = user.conversation_context or {}
    chore_description = context.get("chore_description")
    try:
        payload = json.loads(message)
        day_indices = [int(day) for day in payload.get("selected_days", [])]
    except (json.JSONDecodeError, TypeError, ValueError):
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return schemas.ChatResponse(response=GENERIC_ERROR_REPLY)
    if chore_description and day_indices:
        crud.create_chore(db, schemas.ChoreCreate(description=chore_description, is_recurrent=True, recurrence_days=day_indices), user.family_id)
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return schemas.ChatResponse(response=f"¡Perfecto! He creado '{chore_description}' como una tarea recurrente.")
    else:
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return schemas.ChatResponse(response="No has seleccionado ningún día. He cancelado la creación de la tarea recurrente.")

async def _handle_add_chore_intent(db: Session, user: models.User, message: str) -> Optional[schemas.ChatResponse]:
    if not await llm_service._is_in_scope_intent(message):
        return schemas.ChatResponse(response=OUT_OF_SCOPE_REPLY)
    chore_details = await llm_service.process_user_message_for_chore(message)
    if chore_details and chore_details.get("description"):
        description = chore_details["description"]
        context = {"chore_description": description}
        crud.update_user_conversation_state(db, user.id, ConversationState.AWAITING_RECURRENCE_CONFIRMATION, context)
        return schemas.ChatResponse(
            response=f"Ok, voy a añadir '{description}'. ¿Es una tarea que se repite durante la semana?",
            reply_options=schemas.ReplyOption(type="buttons", label="Confirmar recurrencia", payload={"options": [{"label": "Sí, es recurrente", "value": "yes"}, {"label": "No, es una vez", "value": "no"}]})
        )
    return schemas.ChatResponse(response="No estoy seguro de cómo ayudarte con eso. Intenta pedirme que 'añada una tarea'.")

async def _check_and_offer_weekly_planning(db: Session, user: models.User) -> Optional[schemas.ChatResponse]:
    """
    Verifica si debe ofrecer planificación semanal de forma proactiva.
    
    Esta función se llama ANTES de procesar cualquier mensaje del usuario.
    Si se debe ofrecer planificación, retorna un ChatResponse con la oferta.
    Si no, retorna None y el flujo continúa normal.
    """
    # Verificar si debe ofrecer (usando la función de CRUD)
    if not crud.should_offer_planning(db, user):
        return None
    
    # Registrar que se ofreció hoy
    crud.mark_planning_offered(db, user.id)
    
    # Preparar el contexto para el estado
    recurrent_chores = crud.get_recurrent_chore_templates(db, user.family_id)
    chore_ids = [c.id for c in recurrent_chores]
    context = {
        "planning_queue": chore_ids,
        "total_recurrent_chores": len(chore_ids),
        "proactive_offer": True  # Flag para saber que fue oferta proactiva
    }
    
    # Cambiar estado a WEEKLY_PLANNING_STARTED (pendiente de confirmación)
    crud.update_user_conversation_state(
        db, 
        user.id, 
        ConversationState.WEEKLY_PLANNING_STARTED, 
        context
    )
    
    # Refrescar el usuario para que los cambios se reflejen en memoria
    db.refresh(user)
    
    return schemas.ChatResponse(
        response="¡Hola! ¿Quieres que planifiquemos las tareas de la semana?",
        reply_options=schemas.ReplyOption(
            type="buttons",
            label="Iniciar planificación",
            payload={
                "options": [
                    {"label": "Sí, empecemos", "value": "yes"},
                    {"label": "Ahora no", "value": "no"}
                ]
            }
        )
    )


async def _handle_weekly_planning_started(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    """
    Maneja la respuesta del usuario cuando se le ofrece iniciar planificación.
    """
    context = user.conversation_context or {}
    
    if message == "yes":
        # Usuario acepta: iniciar flujo de planificación
        updated_user = crud.update_user_conversation_state(
            db, 
            user.id, 
            ConversationState.PLANNING_AWAITING_CHORE_RECURRENCE_CONFIRMATION, 
            context
        )
        return _present_next_planning_chore(db, updated_user)
    
    else:  # message == "no"
        # Usuario rechaza: volver a IDLE
        # La oferta se volverá a presentar mañana (gracias a should_offer_planning)
        crud.update_user_conversation_state(db, user.id, ConversationState.IDLE, {})
        return schemas.ChatResponse(
            response="No hay problema. Te volveré a preguntar mañana. ¿En qué más puedo ayudarte?"
        )

# --- Enrutador de Intenciones (para estado IDLE) ---
async def handle_idle_state(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    intent_handlers = [
        _handle_greeting_intent, 
        _handle_planning_intent,
        _handle_chore_query_intent, 
        _handle_member_query_intent, 
        _handle_invitation_intent,
        _handle_removal_intent, 
        _handle_completion_intent, 
        _handle_postpone_intent,
    ]
    for handler in intent_handlers:
        response = await handler(db=db, user=user, message=message)
        if response:
            return response
    return await _handle_add_chore_intent(db, user, message)

# --- Enrutador de Estados (Principal) ---
async def handle_chat_message(db: Session, user: models.User, message: str) -> schemas.ChatResponse:
    # Evitar oferta proactiva si el usuario explícitamente pide planificar
    normalized_msg = normalize_text(message or "")
    if user.conversation_state != ConversationState.WEEKLY_PLANNING_STARTED:
        if not ("planificar" in normalized_msg or "planning" in normalized_msg):
            proactive_offer = await _check_and_offer_weekly_planning(db, user)
            if proactive_offer:
                return proactive_offer
    
    if user.onboarding_step != "completed" and (user.conversation_state == "IDLE" and not message):
        crud.update_user_conversation_state(db, user.id, state=ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION)
        return schemas.ChatResponse(response=f"¡Bienvenido, {user.name}! Soy tu asistente para el hogar. Para empezar, ¿podrías describirme tu casa?")
    
    state_str = user.conversation_state or "IDLE"
    state = ConversationState(state_str)
    
    state_handlers = {
        ConversationState.IDLE: handle_idle_state,
        ConversationState.WEEKLY_PLANNING_STARTED: _handle_weekly_planning_started,  
        ConversationState.PLANNING_AWAITING_CHORE_RECURRENCE_CONFIRMATION: _handle_planning_recurrence_confirmation,
        ConversationState.PLANNING_AWAITING_DAY_SELECTION: _handle_planning_day_selection,
        ConversationState.AWAITING_POSTPONE_CONFIRMATION: _handle_postpone_confirmation,
        ConversationState.AWAITING_MEMBER_TO_INVITE_EMAIL: _handle_awaiting_member_to_invite_email,
        ConversationState.AWAITING_REMOVE_CONFIRMATION: _handle_remove_confirmation,
        ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION: _handle_onboarding_home_description,
        ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION: _handle_onboarding_chore_confirmation,
        ConversationState.ONBOARDING_AWAITING_CHORE_MODIFICATION: _handle_onboarding_chore_modification,
        ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION: _handle_onboarding_members_description,
        ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION: _handle_onboarding_members_confirmation,
        ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL: _handle_onboarding_awaiting_member_email,
        ConversationState.AWAITING_RECURRENCE_CONFIRMATION: _handle_awaiting_recurrence_confirmation,
        ConversationState.AWAITING_RECURRENCE_DAY_SELECTION: _handle_awaiting_recurrence_day_selection,
    }
    handler = state_handlers.get(state)
    if handler:
        return await handler(db=db, user=user, message=message)

    crud.update_user_conversation_state(db, user.id, state=ConversationState.IDLE, context={})
    return schemas.ChatResponse(response=GENERIC_ERROR_REPLY)