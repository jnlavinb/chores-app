# backend/app/agent_logic.py

import re
from sqlalchemy.orm import Session
from . import models, schemas, crud

# --- CONSTANTES ---
OUT_OF_SCOPE_REPLY = "Mi propósito es ayudarte con las tareas del hogar. ¿Puedo asistirte con alguna tarea?"
NO_PENDING_CHORES_REPLY = "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."
GENERIC_COMPLETE_REPLY = "¡Fantástico! Si te referías a una tarea específica, no la encontré, pero confío en ti."

# --- CAPA 1: Comandos Simples y Clasificación ---

def classify_intent(message: str) -> str:
    """Clasifica la intención del mensaje como IN_SCOPE o OUT_OF_SCOPE."""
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

# --- CAPA 2: Lógica de Base de Datos ---

def handle_add_chore(message: str, db: Session, user: models.User) -> str:
    """Maneja la creación de una nueva tarea."""
    match = re.match(r"(?:añade|agrega|crea)(?:\s+la\s+tarea(?:\s+de)?)?\s+(.*)", message, re.IGNORECASE)
    if match:
        description = match.group(1).strip()
        if description:
            crud.create_chore(db, schemas.ChoreCreate(description=description), family_id=user.family_id)
            return f"Ok, he añadido '{description}' a la lista de tareas."
    return None

def handle_query_pending_chores(db: Session, user: models.User) -> str:
    """Maneja la consulta de tareas pendientes."""
    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
    if not pending_chores:
        return NO_PENDING_CHORES_REPLY
    
    tasks_list_str = "\n".join([f"- {chore.description}" for chore in pending_chores])
    return f"Claro, estas son las tareas pendientes:\n{tasks_list_str}"

def handle_complete_chore(message: str, db: Session, user: models.User) -> str:
    """Intenta marcar una tarea como completada basándose en el mensaje."""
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

# --- Orquestador Principal de Lógica de Chat ---

def process_chat_message(message: str, current_user: models.User, db: Session) -> str:
    """
    Procesa el mensaje del usuario a través de las capas de lógica.
    """
    user_input = message.lower()

    # --- CORRECCIÓN DE LÓGICA DE INTENCIONES ---
    # Se evalúan las intenciones en un orden lógico.

    # 1. Intención de Añadir Tarea (muy específica)
    add_chore_reply = handle_add_chore(message, db, current_user)
    if add_chore_reply:
        return add_chore_reply

    # 2. Intención de Completar Tarea
    completion_keywords = ["listo", "terminé", "ya", "hecho", "completado"]
    if any(keyword in user_input for keyword in completion_keywords):
        return handle_complete_chore(message, db, current_user)

    # 3. Intención de Consultar Tareas (ahora más flexible)
    query_keywords = ["queda", "falta", "pendiente"]
    if any(keyword in user_input for keyword in query_keywords):
        return handle_query_pending_chores(db, current_user)

    # 4. Gatekeeper: Clasificador para el resto
    intent = classify_intent(user_input)
    if intent == "OUT_OF_SCOPE":
        return OUT_OF_SCOPE_REPLY

    # 5. Respuesta por defecto para intenciones no manejadas
    return f"Entendido. Procesando tu petición sobre: '{message}'"