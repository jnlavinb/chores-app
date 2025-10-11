# backend/app/crud.py

import time
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_
from sqlalchemy.orm.attributes import flag_modified  # <-- [CORRECCIÓN] Importar flag_modified
from . import models, schemas, email_utils
from passlib.context import CryptContext
from datetime import date, timedelta
from typing import Optional, List, Dict, Any

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- Funciones de Usuario (sin cambios) ---
def get_user_by_id(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def get_user_by_name_in_family(db: Session, name: str, family_id: int):
    """Encuentra un usuario por su nombre dentro de una familia específica."""
    return db.query(models.User).filter(models.User.name.ilike(f"%{name}%"), models.User.family_id == family_id).first()

def create_user(db: Session, user: schemas.UserCreate):
    existing_user = get_user_by_email(db, user.email)
    if existing_user:
        return None
    hashed_password = pwd_context.hash(user.password)
    new_family = models.Family(name=f"{user.name}'s Family")
    db.add(new_family)
    db.commit()
    db.refresh(new_family)
    db_user = models.User(
        name=user.name,
        email=user.email,
        hashed_password=hashed_password,
        family_id=new_family.id,
        status="active",
        onboarding_step="description_pending"
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def create_user_in_family(db: Session, user: schemas.UserCreate, family_id: int):
    """Crea un nuevo usuario dentro de una familia existente."""
    if get_user_by_email(db, user.email):
        return None  # El email ya existe
    hashed_password = pwd_context.hash(user.password)
    db_user = models.User(
        name=user.name,
        email=user.email,
        hashed_password=hashed_password,
        family_id=family_id,
        status="active",
        onboarding_step="completed" # Los usuarios invitados ya completaron el onboarding
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user_onboarding_step(db: Session, user_id: int, step: str) -> models.User:
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user:
        db_user.onboarding_step = step
        db.commit()
        db.refresh(db_user)
    return db_user

def update_user_status(db: Session, user_id: int, new_status: str):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user:
        user.status = new_status
        db.commit()
        db.refresh(user)
    return user

def remove_user_from_family(db: Session, user_id_to_remove: int, family_id: int):
    """Establece el estado de un usuario a 'inactive'."""
    user = db.query(models.User).filter(models.User.id == user_id_to_remove, models.User.family_id == family_id).first()
    if user:
        user.status = 'inactive'
        db.commit()
        db.refresh(user)
    return user

# --- Funciones de Familia (sin cambios) ---
def get_family(db: Session, family_id: int):
    return db.query(models.Family).options(joinedload(models.Family.users)).filter(models.Family.id == family_id).first()

def get_families(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Family).offset(skip).limit(limit).all()

def create_family_member(db: Session, members: List[schemas.MemberCreate], family_id: int, inviting_user: models.User):
    created_users = []
    family = get_family(db, family_id)
    if not family:
        return []
    
    for member in members:
        if member.email and get_user_by_email(db, member.email):
            continue
        
        unique_id = int(time.time() * 1000000)
        temp_email = member.email if member.email else f"temp_{member.name.replace(' ', '_').lower()}_{unique_id}@choresapp.com"

        db_user = models.User(
            name=member.name, email=temp_email, hashed_password="", family_id=family_id,
            status="pending_invitation", onboarding_step="completed"
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        created_users.append(db_user)

        if member.email:
            email_utils.send_invitation_email(
                member_email=member.email,
                inviting_user_name=inviting_user.name,
                family_name=family.name
            )
            
    return created_users

def update_family(db: Session, family_id: int, family_update_data: dict):
    db_family = get_family(db, family_id)
    if db_family:
        for key, value in family_update_data.items():
            setattr(db_family, key, value)
        db.commit()
        db.refresh(db_family)
    return db_family

def get_family_members(db: Session, family_id: int):
    return db.query(models.User).filter(models.User.family_id == family_id).all()

# --- Funciones de Tareas (Chore) (sin cambios) ---
def get_chores_for_user_today(db: Session, user_id: int):
    today = date.today()
    return db.query(models.Chore).filter(
        models.Chore.assignee_id == user_id,
        models.Chore.due_date == today,
        models.Chore.status == "pending"
    ).all()

def get_chore(db: Session, chore_id: int):
    return db.query(models.Chore).filter(models.Chore.id == chore_id).first()

def get_chores_by_family(db: Session, family_id: int, status: Optional[str] = None):
    query = db.query(models.Chore).filter(models.Chore.family_id == family_id)
    if status:
        query = query.filter(models.Chore.status == status)
    return query.all()

def create_chore(db: Session, chore: schemas.ChoreCreate, family_id: int):
    db_chore = models.Chore(
        **chore.model_dump(),
        family_id=family_id
    )
    db.add(db_chore)
    db.commit()
    db.refresh(db_chore)
    return db_chore

def update_chore_status(db: Session, chore_id: int, status: str):
    db_chore = get_chore(db, chore_id)
    if db_chore:
        db_chore.status = status
        db.commit()
        db.refresh(db_chore)
    return db_chore

def update_chore(db: Session, chore_id: int, chore_update: schemas.ChoreUpdate):
    db_chore = get_chore(db, chore_id)
    if db_chore:
        update_data = chore_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_chore, key, value)
        db.commit()
        db.refresh(db_chore)
    return db_chore

# --- Funciones de Conversación ---
def update_user_conversation_state(db: Session, user_id: int, state: str, context: Optional[Dict[str, Any]] = None) -> Optional[models.User]:
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user:
        db_user.conversation_state = state
        db_user.conversation_context = context if context is not None else {}
        
        # [CORRECCIÓN] Notificar a SQLAlchemy que el campo JSON ha sido modificado internamente.
        # Esto asegura que los cambios en la `planning_queue` (como .pop()) se persistan en la BD.
        flag_modified(db_user, "conversation_context")

        db.commit()
        db.refresh(db_user)
    return db_user


# --- Funciones de Planificación Semanal (sin cambios) ---
def get_recurrent_chore_templates(db: Session, family_id: int) -> List[models.Chore]:
    """
    Obtiene todas las tareas marcadas como recurrentes para una familia,
    que servirán como plantillas.
    """
    return db.query(models.Chore).filter(
        models.Chore.family_id == family_id,
        models.Chore.is_recurrent == True
    ).all()

def create_weekly_chores_from_templates(db: Session, family_id: int):
    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    templates = get_recurrent_chore_templates(db, family_id)

    for template in templates:
        if template.recurrence_days and isinstance(template.recurrence_days, list):
            for day_index in template.recurrence_days:
                chore_date = start_of_week + timedelta(days=day_index)
                if chore_date >= today: # No crear tareas para días pasados
                    exists = db.query(models.Chore).filter(and_(
                        models.Chore.family_id == family_id,
                        models.Chore.description == template.description,
                        models.Chore.due_date == chore_date,
                        models.Chore.is_recurrent == False
                    )).first()
                    if not exists:
                        db.add(models.Chore(
                            description=template.description,
                            family_id=family_id,
                            due_date=chore_date,
                            status="pending",
                            is_recurrent=False
                        ))
    db.commit()


def create_chore_instances_for_week(db: Session, family_id: int, description: str, days_of_week: list[int]):
    """
    Crea instancias de tareas no recurrentes para los días de la semana seleccionados.
    """
    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())

    for day_index in days_of_week:
        chore_date = start_of_week + timedelta(days=day_index)
        
        if chore_date >= today:
            exists = db.query(models.Chore).filter(
                models.Chore.family_id == family_id,
                models.Chore.description == description,
                models.Chore.due_date == chore_date,
                models.Chore.is_recurrent == False
            ).first()

            if not exists:
                new_chore_instance = models.Chore(
                    description=description,
                    family_id=family_id,
                    due_date=chore_date,
                    status="pending",
                    is_recurrent=False
                )
                db.add(new_chore_instance)
    
    db.commit()

def get_user_tasks_for_today(db: Session, user_id: int) -> List[models.Chore]:
    """
    Obtiene todas las tareas del usuario para el día actual, incluyendo:
    - Tareas únicas con due_date == today (pendientes y completadas)
    - Tareas recurrentes que tocan hoy según recurrence_days (pendientes y completadas)
    
    Ordena por status (pending primero) y luego por created_at DESC.
    """
    today = date.today()
    today_weekday = today.weekday()
    
    # 1. Obtener tareas únicas con due_date == today
    unique_tasks = db.query(models.Chore).filter(
        models.Chore.assignee_id == user_id,
        models.Chore.due_date == today,
        models.Chore.is_recurrent == False
    ).all()
    
    # 2. Obtener tareas recurrentes del usuario que tocan hoy
    recurrent_tasks = db.query(models.Chore).filter(
        models.Chore.assignee_id == user_id,
        models.Chore.is_recurrent == True
    ).all()
    
    # 3. Filtrar tareas recurrentes que corresponden al día de hoy
    recurrent_tasks_today = [
        task for task in recurrent_tasks 
        if task.recurrence_days and today_weekday in task.recurrence_days
    ]
    
    # 4. Combinar ambas listas
    all_tasks = unique_tasks + recurrent_tasks_today
    
    # 5. Ordenar: primero pendientes, luego completadas; 
    #    dentro de cada grupo por created_at DESC (más recientes primero)
    sorted_tasks = sorted(
        all_tasks,
        key=lambda task: (
            0 if task.status == "pending" else 1,  # pending=0 va primero, completed=1 va después
            -task.created_at.timestamp() if task.created_at else 0  # Negativo para DESC (más recientes primero)
        )
    )
    
    return sorted_tasks