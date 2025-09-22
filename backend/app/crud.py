# backend/app/crud.py

import time
from sqlalchemy.orm import Session, joinedload
from . import models, schemas, email_utils # <--- Importamos el nuevo módulo
from passlib.context import CryptContext
from datetime import date
from typing import Optional
from typing import List, Dict, Any

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_user_by_email(db: Session, email: str):
    
    return db.query(models.User).filter(models.User.email == email).first()

def get_user_by_id(db: Session, user_id: int):
    """Obtiene un usuario por su ID."""
    return db.query(models.User).filter(models.User.id == user_id).first()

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

def update_user_onboarding_step(db: Session, user_id: int, step: str) -> models.User:
    """Actualiza el paso del onboarding de un usuario."""
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user:
        db_user.onboarding_step = step
        db.commit()
        db.refresh(db_user)
    return db_user

def get_family(db: Session, family_id: int):
    """
    Encuentra una familia por su ID y carga explícitamente a los usuarios relacionados.
    """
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
            name=member.name, 
            email=temp_email, 
            hashed_password="", 
            family_id=family_id,
            status="pending_invitation", 
            onboarding_step="invitation_pending"
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        created_users.append(db_user)

        # AC 4: Si se proporcionó un email, se envía la invitación.
        if member.email:
            email_utils.send_invitation_email(
                member_email=member.email,
                family_name=family.name,
                inviting_user_name=inviting_user.name
            )
            
    return created_users
    
def create_family(db: Session, family: schemas.FamilyCreate):
    
    db_family = models.Family(name=family.name, description=family.description)
    db.add(db_family)
    db.commit()
    db.refresh(db_family)
    return db_family

def update_family(db: Session, family_id: int, family_update_data: dict):
    """
    Updates a family's attributes from a dictionary.
    """
    db_family = get_family(db, family_id)
    if db_family:
        for key, value in family_update_data.items():
            setattr(db_family, key, value)
        db.commit()
        db.refresh(db_family)
    return db_family

def get_chores_for_user_today(db: Session, user_id: int):
    
    today = date.today()
    return db.query(models.Chore).filter(
        models.Chore.assignee_id == user_id,
        models.Chore.due_date == today,
        models.Chore.status == "pending"
    ).all()

def update_chore_status(db: Session, chore_id: int, status: str):
    
    db_chore = db.query(models.Chore).filter(models.Chore.id == chore_id).first()
    if db_chore:
        db_chore.status = status
        db.commit()
        db.refresh(db_chore)
    return db_chore

def get_chore(db: Session, chore_id: int):
    
    return db.query(models.Chore).filter(models.Chore.id == chore_id).first()

def update_chore(db: Session, chore_id: int, chore_update: schemas.ChoreUpdate):
    """
    Updates a chore's attributes from a ChoreUpdate schema.
    """
    db_chore = db.query(models.Chore).filter(models.Chore.id == chore_id).first()
    if db_chore:
        update_data = chore_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_chore, key, value)
        db.commit()
        db.refresh(db_chore)
    return db_chore

def create_chore(db: Session, chore: schemas.ChoreCreate, family_id: int):
    
    db_chore = models.Chore(
        **chore.model_dump(),
        family_id=family_id
    )
    db.add(db_chore)
    db.commit()
    db.refresh(db_chore)
    return db_chore

def get_chores_by_family(db: Session, family_id: int, status: Optional[str] = None):
    
    query = db.query(models.Chore).filter(models.Chore.family_id == family_id)
    if status:
        query = query.filter(models.Chore.status == status)
    return query.all()

def get_family_members(db: Session, family_id: int):
    """Obtiene todos los usuarios de una familia."""
    return db.query(models.User).filter(models.User.family_id == family_id).all()

def update_user_conversation_state(db: Session, user_id: int, state: str, context: Dict[str, Any] = None):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if db_user:
        db_user.conversation_state = state
        db_user.conversation_context = context
        db.commit()
        db.refresh(db_user)
    return db_user

def get_user_by_name_in_family(db: Session, name: str, family_id: int) -> Optional[models.User]:
    """Encuentra a un usuario por su nombre dentro de una familia específica."""
    return db.query(models.User).filter(
        models.User.name.ilike(f"%{name}%"), 
        models.User.family_id == family_id
    ).first()

def remove_user_from_family(db: Session, user_to_remove: models.User) -> models.User:
    """
    Desvincula a un usuario de su familia estableciendo family_id a NULL.
    (AC 4) No elimina el registro del usuario.
    """
    user_to_remove.family_id = None
    db.commit()
    db.refresh(user_to_remove)
    return user_to_remove