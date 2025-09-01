# backend/app/chat_logic.py

import re
import json
from sqlalchemy.orm import Session
from datetime import date, timedelta
from . import models, schemas, crud

def get_initial_message(db: Session, current_user: models.User) -> str:
    # (Esta función no necesita cambios)
    db.refresh(current_user.family)
    if not current_user.family.description:
        crud.update_user_conversation_state(db, current_user, 'awaiting_description', None)
        return f"¡Bienvenido, {current_user.name}! Soy tu asistente personal. Para empezar, ¿podrías describir brevemente tu casa?"
    today_chores = crud.get_chores_for_user_today(db, user_id=current_user.id)
    if today_chores:
        chore_text = "\\n".join([f"- {c.description}" for c in today_chores])
        return f"¡Buenos días, {current_user.name}! Tus tareas para hoy son:\\n{chore_text}"
    return "¡Hola! ¿Cómo podemos organizar tu casa hoy?"


def process_message(message: str, current_user: models.User, db: Session) -> str:
    state = current_user.conversation_state
    
    if state == 'awaiting_description':
        family_update = schemas.FamilyUpdate(description=message)
        crud.update_family(db, family_id=current_user.family_id, family=family_update)
        crud.update_user_conversation_state(db, user=current_user, state='awaiting_members', context=None)
        
        # --- MENSAJE MEJORADO ---
        return "¡Genial, gracias! Ahora, ¿hay otros miembros en tu familia además de ti? Si es así, puedes listarlos separados por comas. Si no, solo di 'solo yo'."

    if state == 'awaiting_members':
        # --- LÓGICA MEJORADA PARA MANEJAR EL CASO DE UN SOLO MIEMBRO ---
        lowered_message = message.lower()
        if lowered_message in ["solo yo", "no", "nadie más", "no hay nadie mas"]:
            crud.update_user_conversation_state(db, user=current_user, state=None, context=None)
            return "¡Entendido! Todo listo para empezar. ¿En qué puedo ayudarte?"

        member_names = [name.strip() for name in message.split(',') if name.strip()]
        for name in member_names:
            member_data = schemas.MemberCreate(name=name)
            crud.create_family_member(db, member=member_data, family_id=current_user.family_id)

        crud.update_user_conversation_state(db, user=current_user, state=None, context=None)
        return "¡Perfecto! He añadido a todos. Ahora sí, ¿en qué puedo ayudarte?"

    # ... (El resto de la función process_message para 'awaiting_email', 'hola', 'añade', etc. se mantiene exactamente igual)
    # ... (por brevedad, no se repite aquí, pero debe estar en tu archivo)
    if state == 'awaiting_email_for_invite':
        context = json.loads(current_user.conversation_context)
        invitee_name = context.get("invitee_name", "la persona")
        email = message.strip()
        email_pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
        if not re.match(email_pattern, email):
            return "Eso no parece un email válido. Por favor, introduce un email correcto."
        member_to_create = schemas.MemberCreate(name=invitee_name, email=email)
        crud.create_family_member(db=db, member=member_to_create, family_id=current_user.family_id)
        crud.update_user_conversation_state(db=db, user=current_user, state=None, context=None)
        return f"¡Hecho! He enviado una invitación a {invitee_name.title()}."
    
    lowered_message = message.lower()
    if "hola" in lowered_message:
        return f"¡Hola, {current_user.name}! ¿En qué puedo ayudarte hoy?"
    if "quién está en la familia" in lowered_message or "muéstrame los miembros" in lowered_message:
        family_members = [user.name for user in current_user.family.users]
        if not family_members: return "Aún no hay miembros en tu familia."
        return "Los miembros de tu familia son: " + ", ".join(family_members)
    add_keywords = ["añade", "agrega", "crea la tarea"]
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
            return "Parece que quieres añadir una tarea, pero no entendí cuál."
    postpone_keywords = ["posponer", "no puedo", "no haré"]
    if any(keyword in lowered_message for keyword in postpone_keywords):
        all_chores = crud.get_chores_by_family(db, family_id=current_user.family_id)
        pending_chores = [c for c in all_chores if c.status == 'pending']
        found_chore = None
        for chore in pending_chores:
            if chore.description.lower() in lowered_message:
                found_chore = chore
                break
        if found_chore:
            tomorrow = date.today() + timedelta(days=1)
            chore_update = schemas.ChoreUpdate(due_date=tomorrow)
            crud.update_chore(db=db, chore_id=found_chore.id, chore_update=chore_update)
            return f"Ok, he movido '{found_chore.description}' para mañana."
        else:
            return "Entiendo que quieres posponer una tarea, pero no estoy seguro de cuál."
    invite_keywords = ["invita a", "añade a"]
    if any(keyword in lowered_message for keyword in invite_keywords):
        email_pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
        match = re.search(email_pattern, message)
        name_part = ""
        for keyword in invite_keywords:
            if keyword in lowered_message:
                start = lowered_message.find(keyword) + len(keyword)
                name_part = message[start:].strip()
                break
        if match:
            email = match.group(0)
            name_part = name_part.replace(email, "").strip().replace("a ", "")
            member_to_create = schemas.MemberCreate(name=name_part.title(), email=email)
            crud.create_family_member(db=db, member=member_to_create, family_id=current_user.family_id)
            return f"¡Hecho! He enviado una invitación a {name_part.title()}."
        elif name_part:
            context = {"invitee_name": name_part}
            crud.update_user_conversation_state(
                db=db, 
                user=current_user, 
                state='awaiting_email_for_invite', 
                context=json.dumps(context)
            )
            return f"Claro, ¿cuál es el email de {name_part.title()}?"
        return "Para invitar a alguien, dime su nombre, por ejemplo: 'invita a Juan'."
    return "Lo siento, todavía estoy aprendiendo. No entendí tu mensaje."