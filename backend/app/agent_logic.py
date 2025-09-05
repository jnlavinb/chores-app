# backend/app/agent_logic.py

import re
from sqlalchemy.orm import Session
from datetime import date, timedelta
from . import models, schemas, crud
from .llm_service import llm_service

# --- CONSTANTES ---
OUT_OF_SCOPE_REPLY = "Mi propósito es ayudarte con las tareas del hogar. ¿Puedo asistirte con alguna tarea?"
NO_PENDING_CHORES_REPLY = "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."
GENERIC_COMPLETE_REPLY = "¡Fantástico! Si te referías a una tarea específica, no la encontré, pero confío en ti."

# --- FUNCIÓN DE AYUDA PARA PARSEAR FECHAS ---
def parse_relative_date(date_str: str | None) -> date | None:
    """
    Convierte strings de fecha relativos (ej. "today", "tomorrow") a objetos date.
    """
    if not date_str:
        return None
    
    today = date.today()
    date_str_lower = date_str.lower()
    
    if "today" in date_str_lower:
        return today
    if "tomorrow" in date_str_lower:
        return today + timedelta(days=1)
    
    try:
        return date.fromisoformat(date_str)
    except (ValueError, TypeError):
        return None

# --- CAPAS DE LÓGICA ---

def classify_intent(message: str) -> str:
    message_lower = message.lower()
    keywords = [
        "tarea", "limpiar", "lavar", "ordenar", "comprar", "lista", "cocinar",
        "basura", "arreglar", "reparar", "ayuda", "hacer", "añadir", "agrega", "crea",
        "recordar", "pendiente", "terminé", "listo", "completado", "posponer",
        "queda", "falta"
    ]
    if any(keyword in message_lower for keyword in keywords):
        return "IN_SCOPE"
    return "OUT_OF_SCOPE"

def handle_query_pending_chores(db: Session, user: models.User) -> str:
    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
    if not pending_chores:
        return NO_PENDING_CHORES_REPLY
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

# --- ORQUESTADOR PRINCIPAL ---
def process_chat_message(message: str, current_user: models.User, db: Session) -> str:
    user_input = message.lower()

    completion_keywords = ["listo", "terminé", "ya", "hecho", "completado"]
    if any(keyword in user_input for keyword in completion_keywords):
        return handle_complete_chore(message, db, current_user)

    query_keywords = ["queda", "falta", "pendiente", "¿qué hay que hacer?"]
    if any(keyword in user_input for keyword in query_keywords):
        return handle_query_pending_chores(db, current_user)

    intent = classify_intent(user_input)
    if intent == "OUT_OF_SCOPE":
        return OUT_OF_SCOPE_REPLY

    # --- CAPA 3: LLAMADA AL LLM ---
    tool_input = llm_service.process_user_message_for_chore(message)

    if tool_input and "description" in tool_input:
        # **AQUÍ ESTÁ LA LÓGICA CLAVE DE TRADUCCIÓN**
        parsed_date = parse_relative_date(tool_input.get("due_date"))
        
        chore_data = schemas.ChoreCreate(
            description=tool_input.get("description"),
            due_date=parsed_date
        )
        crud.create_chore(db=db, chore=chore_data, family_id=current_user.family_id)
        return f"Ok, he añadido '{chore_data.description}' a la lista de tareas."

    return "Entendido, pero no estoy seguro de cómo proceder. ¿Podrías reformularlo?"