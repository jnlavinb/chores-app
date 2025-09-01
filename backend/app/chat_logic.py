# backend/app/chat_logic.py

from sqlalchemy.orm import Session
from datetime import date, timedelta
from . import models, schemas, crud

def process_message(message: str, current_user: models.User, db: Session) -> str:
    """
    Procesa el mensaje entrante del usuario y devuelve la respuesta del agente.
    """
    lowered_message = message.lower()

    # Layer 1 & 2: Rules and DB Queries
    if "hola" in lowered_message:
        return f"¡Hola, {current_user.name}! ¿En qué puedo ayudarte hoy?"

    if "quién está en la familia" in lowered_message or "muéstrame los miembros" in lowered_message:
        family_members = [user.name for user in current_user.family.users]
        if not family_members:
            return "Aún no hay miembros en tu familia."
        return "Los miembros de tu familia son: " + ", ".join(family_members)

    add_keywords = ["añade", "agrega", "crea la tarea", "nuevo recordatorio"]
    if any(keyword in lowered_message for keyword in add_keywords):
        description = message
        for keyword in add_keywords:
            if keyword in lowered_message:
                start_index = lowered_message.find(keyword)
                description = message[start_index + len(keyword):].strip()
                break
        
        if description:
            chore_to_create = schemas.ChoreCreate(description=description)
            crud.create_chore(db=db, chore=chore_to_create, family_id=current_user.family_id)
            return f'Ok, he añadido "{description}" a la lista.'
        else:
            return "Parece que quieres añadir una tarea, pero no entendí cuál. Inténtalo de nuevo."

    postpone_keywords = ["posponer", "no puedo", "no haré", "pasa para mañana"]
    if any(keyword in lowered_message for keyword in postpone_keywords):
        # Primero, busca las tareas pendientes de la familia
        all_chores = crud.get_chores_by_family(db, family_id=current_user.family_id)
        pending_chores = [c for c in all_chores if c.status == 'pending']
        
        # Intenta encontrar la tarea mencionada en el mensaje
        found_chore = None
        for chore in pending_chores:
            # Una forma simple de buscar: si la descripción de la tarea está en el mensaje
            if chore.description.lower() in lowered_message:
                found_chore = chore
                break
        
        if found_chore:
            tomorrow = date.today() + timedelta(days=1)
            chore_update = schemas.ChoreUpdate(due_date=tomorrow)
            crud.update_chore(db=db, chore_id=found_chore.id, chore_update=chore_update)
            return f"Ok, he movido '{found_chore.description}' para mañana."
        else:
            return "Entiendo que quieres posponer una tarea, pero no estoy seguro de cuál. ¿Puedes ser más específico?"

    # Default fallback response
    return "Lo siento, todavía estoy aprendiendo. No entendí tu mensaje."