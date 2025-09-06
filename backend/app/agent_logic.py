# backend/app/agent_logic.py

from sqlalchemy.orm import Session
from datetime import date, timedelta
from . import models, schemas, crud
from .llm_service import llm_service

# --- Constantes ---
OUT_OF_SCOPE_REPLY = "Mi propósito es ayudarte con las tareas del hogar. ¿Puedo asistirte con alguna tarea?"
NO_PENDING_CHORES_REPLY = "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."
GENERIC_COMPLETE_REPLY = "¡Fantástico! Ya lo he marcado como hecho."

# --- Funciones de Ayuda ---
def parse_relative_date(date_str: str | None) -> date | None:
    if not date_str: return None
    today = date.today()
    ds = date_str.lower()
    if "today" in ds: return today
    if "tomorrow" in ds: return today + timedelta(days=1)
    try: return date.fromisoformat(date_str)
    except (ValueError, TypeError): return None

# --- Capa 1: Clasificador de Intención ---
def classify_intent(message: str) -> str:
    message_lower = message.lower()
    keywords = ["tarea", "limpiar", "lavar", "ordenar", "comprar", "lista", "cocinar", "basura", "arreglar", "reparar", "ayuda", "hacer", "añadir", "agrega", "crea", "recordar", "pendiente", "terminé", "listo", "completado", "posponer", "queda", "falta", "miembro", "familia"]
    if any(keyword in message_lower for keyword in keywords):
        return "IN_SCOPE"
    return "OUT_OF_SCOPE"

# --- Capa 2: Lógica de BBDD Directa ---
def handle_query_pending_chores(db: Session, user: models.User) -> str:
    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
    if not pending_chores: return NO_PENDING_CHORES_REPLY
    tasks_list_str = "\n".join([f"- {chore.description}" for chore in pending_chores])
    return f"Claro, estas son las tareas pendientes:\n{tasks_list_str}"

def handle_complete_chore(message: str, db: Session, user: models.User) -> str:
    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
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
    return GENERIC_COMPLETE_REPLY

def handle_query_family_members(db: Session, user: models.User) -> str:
    members = crud.get_family_members(db, family_id=user.family_id)
    active_members = [m.name for m in members if m.status == 'active']
    if not active_members: return "Aún no hay miembros en tu familia."
    members_list_str = "\n".join([f"- {name}" for name in active_members])
    return f"Los miembros de tu familia son:\n{members_list_str}"

# --- Lógica de Onboarding ---
def handle_onboarding_description(message: str, current_user: models.User, db: Session) -> str:
    crud.update_family(db, current_user.family_id, schemas.FamilyUpdate(description=message))
    suggested_chores = llm_service.generate_chore_suggestions(message)
    if not suggested_chores:
        return "Gracias por la descripción. Puedes añadir tareas manualmente diciendo 'añade <tarea>'."
    for chore_desc in suggested_chores:
        crud.create_chore(db, schemas.ChoreCreate(description=chore_desc), current_user.family_id)
    crud.update_user_onboarding_step(db, current_user.id, "family_pending")
    chores_list_str = "\n".join([f"- {desc}" for desc in suggested_chores])
    return f"¡Entendido! He creado esta lista inicial de tareas:\n\n{chores_list_str}\n\nAhora, para terminar, ¿quiénes forman parte de tu familia?"

def handle_onboarding_family(message: str, current_user: models.User, db: Session) -> str:
    member_names = llm_service.extract_family_members(message)
    if not member_names:
        crud.update_user_onboarding_step(db, current_user.id, "completed")
        return "No he podido identificar a los miembros, pero ¡la configuración ha terminado!"
    members_to_create = [schemas.MemberCreate(name=name) for name in member_names]
    crud.create_family_member(db, members_to_create, current_user.family_id)
    crud.update_user_onboarding_step(db, current_user.id, "completed")
    names_str = " y ".join(member_names)
    return f"¡Perfecto! He añadido a {names_str} a tu familia. ¡La configuración ha terminado!"

# --- Orquestador Principal ---
def process_chat_message(message: str, current_user: models.User, db: Session) -> str:
    if current_user.onboarding_step != "completed":
        if current_user.onboarding_step == "description_pending":
            return handle_onboarding_description(message, current_user, db)
        if current_user.onboarding_step == "family_pending":
            return handle_onboarding_family(message, current_user, db)

    user_input = message.lower()
    
    if any(k in user_input for k in ["listo", "terminé", "hecho", "completado"]):
        return handle_complete_chore(message, db, current_user)
    if any(k in user_input for k in ["quienes son", "miembros", "familia"]):
        return handle_query_family_members(db, current_user)
    if any(k in user_input for k in ["que tareas hay", "qué tareas hay", "queda", "falta", "pendiente"]):
        return handle_query_pending_chores(db, current_user)

    if classify_intent(user_input) == "OUT_OF_SCOPE":
        return OUT_OF_SCOPE_REPLY

    tool_input = llm_service.process_user_message_for_chore(message)
    if tool_input and "description" in tool_input:
        chore_data = schemas.ChoreCreate(
            description=tool_input.get("description"),
            due_date=parse_relative_date(tool_input.get("due_date"))
        )
        crud.create_chore(db=db, chore=chore_data, family_id=current_user.family_id)
        return f"Ok, he añadido '{chore_data.description}' a la lista de tareas."

    return "Entendido, pero no estoy seguro de cómo proceder. ¿Podrías reformularlo?"