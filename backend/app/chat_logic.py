# backend/app/chat_logic.py

from sqlalchemy.orm import Session
from . import models, schemas

def process_message(message: str, current_user: models.User, db: Session) -> str:
    """
    Procesa el mensaje entrante del usuario y devuelve la respuesta del agente.
    Esta es la primera capa de nuestra lógica conversacional.
    """
    lowered_message = message.lower()

    # Layer 1: Rule-Based Engine (Static Commands)
    if "hola" in lowered_message:
        return f"¡Hola, {current_user.name}! ¿En qué puedo ayudarte hoy?"

    if "quién está en la familia" in lowered_message or "muéstrame los miembros" in lowered_message:
        family_members = [user.name for user in current_user.family.users]
        if not family_members:
            return "Aún no hay miembros en tu familia."
        return "Los miembros de tu familia son: " + ", ".join(family_members)

    # TODO: Migrar el resto de la lógica de useChatStore.ts aquí
    # (añadir tarea, invitar, posponer, etc.)

    # Default fallback response
    return "Lo siento, todavía estoy aprendiendo. No entendí tu mensaje."