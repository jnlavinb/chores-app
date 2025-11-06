# backend/app/crud.py

import time
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_
from sqlalchemy.orm.attributes import flag_modified  # <-- [CORRECCIÓN] Importar flag_modified
from . import models, schemas, email_utils
from .date_utils import get_chile_date, is_sunday_in_chile, is_monday_in_chile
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
    """
    Obtiene las tareas del usuario para el día actual (en zona horaria de Chile).
    """
    today_chile = get_chile_date()
    return db.query(models.Chore).filter(
        models.Chore.assignee_id == user_id,
        models.Chore.due_date == today_chile,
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

def delete_chore(db: Session, chore_id: int, family_id: int):
    """Elimina una tarea si pertenece a la familia especificada."""
    db_chore = get_chore(db, chore_id)
    if db_chore and db_chore.family_id == family_id:
        db.delete(db_chore)
        db.commit()
        return True
    return False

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
    
    Lógica:
    - Si es domingo en Chile: crea tareas para la semana SIGUIENTE (lunes a domingo siguiente)
    - Si es otro día (lunes-sábado): crea tareas para la semana ACTUAL restante (desde hoy)
    """
    from .date_utils import get_chile_date, is_sunday_in_chile, get_current_week_start_in_chile, get_next_week_start_in_chile
    
    today_chile = get_chile_date()
    today_weekday = today_chile.weekday()
    
    # Si es domingo (weekday=6), planificar para la semana SIGUIENTE
    # Si es otro día (lunes-sábado), planificar para la semana ACTUAL desde hoy
    if is_sunday_in_chile():
        # Domingo: planificar para la semana siguiente (lunes a domingo siguiente)
        start_of_week = get_next_week_start_in_chile()
    else:
        # Lunes-Sábado: planificar para la semana actual desde hoy
        start_of_week = get_current_week_start_in_chile()

    for day_index in days_of_week:
        chore_date = start_of_week + timedelta(days=day_index)
        
        # Solo crear tareas para fechas futuras
        # Si es domingo y planificamos para semana siguiente, todas las fechas son futuras
        # Si es otro día, solo crear para fechas >= hoy
        if chore_date >= today_chile:
            # Verificar que no exista ya una instancia con esta descripción y fecha
            # (independientemente de assignee_id para evitar duplicados)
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
    
    # Hacer flush antes del commit para detectar problemas de duplicación
    db.flush()
    
    db.commit()

def get_user_tasks_for_today(db: Session, user_id: int) -> List[models.Chore]:
    """
    Obtiene todas las tareas del usuario para el día actual (en zona horaria de Chile), incluyendo:
    - Tareas asignadas al usuario (assignee_id == user_id)
    - Tareas sin asignar de su familia (assignee_id == None) - HU-43 FIX
    - Incluye: Tareas únicas con due_date == today (Chile)
    - Incluye: Tareas recurrentes que tocan hoy según recurrence_days
    
    Ordena por status (pending primero) y luego por created_at DESC.
    """
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        return []
    
    # Usar zona horaria de Chile para obtener la fecha actual
    today_chile = get_chile_date()
    today_weekday = today_chile.weekday()
    
    # 1. Obtener tareas únicas con due_date == today (Chile) (asignadas al usuario O sin asignar)
    unique_tasks = db.query(models.Chore).filter(
        models.Chore.family_id == user.family_id,
        models.Chore.due_date == today_chile,
        models.Chore.is_recurrent == False,
        or_(
            models.Chore.assignee_id == user_id,
            models.Chore.assignee_id == None
        )
    ).all()
    
    # 2. Función auxiliar para normalizar descripciones
    def normalize_chore_desc_local(desc: str) -> str:
        """Normaliza descripción removiendo artículos comunes"""
        normalized = desc.lower().strip()
        articles = ['el ', 'la ', 'los ', 'las ', 'un ', 'una ', 'unos ', 'unas ']
        for article in articles:
            normalized = normalized.replace(article, ' ')
        return ' '.join(normalized.split()).strip()
    
    # 3. Crear un set de descripciones normalizadas de instancias existentes para hoy (para evitar duplicados)
    instance_descriptions_today = {normalize_chore_desc_local(task.description) for task in unique_tasks}
    
    # 4. Obtener tareas recurrentes del usuario (asignadas O sin asignar)
    recurrent_tasks = db.query(models.Chore).filter(
        models.Chore.family_id == user.family_id,
        models.Chore.is_recurrent == True,
        or_(
            models.Chore.assignee_id == user_id,
            models.Chore.assignee_id == None
        )
    ).all()
    
    # 5. Filtrar tareas recurrentes que corresponden al día de hoy
    # PERO solo incluir si NO hay ya una instancia para hoy con la misma descripción normalizada
    recurrent_tasks_today = [
        task for task in recurrent_tasks 
        if task.recurrence_days 
        and today_weekday in task.recurrence_days
        and normalize_chore_desc_local(task.description) not in instance_descriptions_today  # Evitar duplicar si hay instancia
    ]
    
    # 5. Combinar ambas listas
    all_tasks = unique_tasks + recurrent_tasks_today
    
    # 6. Deduplicar por descripción normalizada (por si acaso hay múltiples instancias con la misma descripción)
    # Normalizar descripciones para detectar variaciones como "limpiar baño" vs "limpiar el baño"
    def normalize_chore_desc(desc: str) -> str:
        """Normaliza descripción removiendo artículos comunes"""
        normalized = desc.lower().strip()
        articles = ['el ', 'la ', 'los ', 'las ', 'un ', 'una ', 'unos ', 'unas ']
        for article in articles:
            normalized = normalized.replace(article, ' ')
        return ' '.join(normalized.split()).strip()
    
    seen_normalized_descriptions = set()
    deduplicated_tasks = []
    for task in all_tasks:
        normalized_desc = normalize_chore_desc(task.description)
        if normalized_desc not in seen_normalized_descriptions:
            seen_normalized_descriptions.add(normalized_desc)
            deduplicated_tasks.append(task)
        # Si ya existe, mantener solo si la actual es instancia de hoy y la existente no
        else:
            existing = next((t for t in deduplicated_tasks if normalize_chore_desc(t.description) == normalized_desc), None)
            if existing:
                if task.due_date == today_chile and existing.due_date != today_chile:
                    # Reemplazar por la de hoy
                    deduplicated_tasks.remove(existing)
                    deduplicated_tasks.append(task)
    all_tasks = deduplicated_tasks
    
    # 7. Ordenar: primero pendientes, luego completadas; 
    #    dentro de cada grupo por created_at DESC (más recientes primero)
    sorted_tasks = sorted(
        all_tasks,
        key=lambda task: (
            0 if task.status == "pending" else 1,  # pending=0 va primero, completed=1 va después
            -task.created_at.timestamp() if task.created_at else 0  # Negativo para DESC (más recientes primero)
        )
    )
    
    return sorted_tasks

def reset_weekly_planning_if_monday(db: Session) -> None:
    """
    Resetea el flag weekly_planning_completed para todos los usuarios admin
    si es lunes en Chile. Esto permite que se pueda ofrecer planificación
    nuevamente para la nueva semana.
    
    Esta función debe llamarse antes de should_offer_planning() para asegurar
    que el flag se resetee al inicio de cada semana.
    """
    if not is_monday_in_chile():
        return
    
    # Obtener todos los usuarios que son admin (primer usuario de cada familia)
    all_users = db.query(models.User).all()
    admin_user_ids = set()
    
    # Identificar admins por familia
    families_with_admins = {}
    for user in all_users:
        if user.family_id not in families_with_admins:
            families_with_admins[user.family_id] = user.id
        elif families_with_admins[user.family_id] > user.id:
            # El usuario con menor ID es el admin
            families_with_admins[user.family_id] = user.id
    
    admin_user_ids = set(families_with_admins.values())
    
    # Resetear el flag para todos los admins
    for admin_id in admin_user_ids:
        admin_user = db.query(models.User).filter(models.User.id == admin_id).first()
        if admin_user and admin_user.weekly_planning_completed:
            admin_user.weekly_planning_completed = False
    
    db.commit()


def should_offer_planning(db: Session, user: models.User) -> bool:
    """
    Determina si se debe ofrecer planificación semanal al usuario.
    
    Reglas:
    - Solo usuarios admin
    - Solo si es DOMINGO en Chile (el ofrecimiento se hace el domingo para la semana siguiente)
    - Solo si NO ha completado la planificación esta semana
    - Solo si NO se le ofreció HOY (máximo 1 vez al día)
    - La semana se define como LUNES-DOMINGO
    - El ofrecimiento se hace el DOMINGO para planificar la semana SIGUIENTE
    
    Returns:
        bool: True si se debe ofrecer, False en caso contrario
    """
    # Resetear flag si es lunes (inicio de nueva semana)
    reset_weekly_planning_if_monday(db)
    db.refresh(user)
    
    # Verificar si es admin
    if not _is_admin(db, user):
        return False
    
    # Verificar que es DOMINGO en Chile
    if not is_sunday_in_chile():
        return False
    
    # Verificar si ya completó la planificación esta semana
    if user.weekly_planning_completed:
        return False
    
    # Verificar si ya se le ofreció hoy
    today_chile = get_chile_date()
    if user.last_planning_offer_date == today_chile:
        return False
    
    # Verificar que haya tareas recurrentes para planificar
    recurrent_chores = get_recurrent_chore_templates(db, user.family_id)
    if not recurrent_chores:
        return False
    
    return True


def mark_planning_offered(db: Session, user_id: int) -> Optional[models.User]:
    """
    Registra que se ofreció planificación al usuario HOY (en zona horaria de Chile).
    """
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user:
        db_user.last_planning_offer_date = get_chile_date()
        db.commit()
        db.refresh(db_user)
    return db_user


def mark_planning_completed(db: Session, user_id: int) -> Optional[models.User]:
    """
    Marca que el usuario completó la planificación de la semana.
    """
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user:
        db_user.weekly_planning_completed = True
        db.commit()
        db.refresh(db_user)
    return db_user


def reset_weekly_planning(db: Session, user_id: int) -> Optional[models.User]:
    """
    Resetea el flag de planificación completada al inicio de una nueva semana.
    Esta función debería llamarse automáticamente cada lunes.
    """
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user:
        db_user.weekly_planning_completed = False
        db.commit()
        db.refresh(db_user)
    return db_user


def _is_admin(db: Session, user: models.User) -> bool:
    """
    Verifica si el usuario es el primer miembro (admin) de la familia.
    NOTA: Si esta función ya existe en agent_logic.py, eliminar esta copia.
    """
    first_user = db.query(models.User).filter(
        models.User.family_id == user.family_id
    ).order_by(models.User.id.asc()).first()
    
    if not first_user:
        return False
    
    return first_user.id == user.id