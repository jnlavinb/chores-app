# backend/app/crud.py

from sqlalchemy.orm import Session
from . import models, schemas
from passlib.context import CryptContext
from datetime import date
import logging

logger = logging.getLogger(__name__)

# Configuration for password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_user_by_email(db: Session, email: str):
    """
    Finds and returns a user by their email address.
    """
    return db.query(models.User).filter(models.User.email == email).first()

def create_user(db: Session, user: schemas.UserCreate):
    """
    Creates a new user and a new family for that user.
    First, it checks if a user with the same email already exists.
    """
    # Check for existing user
    existing_user = get_user_by_email(db, user.email)
    if existing_user:
        return None # Indicate that the user already exists

    # Hash the password before saving it
    hashed_password = pwd_context.hash(user.password)

    # 1. Create the new family
    new_family = models.Family(name=f"{user.name}'s Family")
    db.add(new_family)
    db.commit()
    db.refresh(new_family)

    # 2. Create the new user and associate them with the newly created family
    db_user = models.User(
        name=user.name,
        email=user.email,
        hashed_password=hashed_password,
        family_id=new_family.id,
        status="active"  # The creating user is always active
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user

# --- New CRUD functions for Family ---

def get_family(db: Session, family_id: int):
    """
    Finds and returns a family by its ID.
    """
    return db.query(models.Family).filter(models.Family.id == family_id).first()

def get_families(db: Session, skip: int = 0, limit: int = 100):
    """
    Returns a list of families.
    """
    return db.query(models.Family).offset(skip).limit(limit).all()

def create_family_member(db: Session, member: schemas.MemberCreate, family_id: int):
    """
    Creates a new user with a 'pending_invitation' status.
    If no email is provided, it creates a placeholder user.
    """
    # If a real email is provided, this is an invitation
    if member.email:
        # Check if user already exists
        existing_user = get_user_by_email(db, member.email)
        if existing_user:
            # Here you could add logic to add an existing user to a family,
            # but for now, we'll just prevent creating a duplicate.
            return None

        db_user = models.User(
            name=member.name,
            email=member.email,
            hashed_password="",  # No password until they accept the invitation
            family_id=family_id,
            status="pending_invitation"
        )
    else:
        # Fallback to create a placeholder user without a real email
        temp_email = f"temp_{member.name.replace(' ', '_').lower()}_{family_id}@choresapp.com"
        db_user = models.User(
            name=member.name,
            email=temp_email,
            hashed_password="",
            family_id=family_id,
            status="pending_invitation" # Placeholder users are also pending
        )
        
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user
    
# ... (rest of the file remains the same)
def create_family(db: Session, family: schemas.FamilyCreate):
    """
    Creates a new family.
    """
    db_family = models.Family(name=family.name, description=family.description)
    db.add(db_family)
    db.commit()
    db.refresh(db_family)
    return db_family

def update_family(db: Session, family_id: int, family: schemas.FamilyUpdate):
    """
    Updates the details of a family.
    """
    db_family = get_family(db, family_id)
    if db_family:
        # CORRECCIÓN: el schema de pydantic v2 no tiene el método .dict()
        # se usa .model_dump() en su lugar
        update_data = family.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_family, key, value)
        db.commit()
        db.refresh(db_family)
    return db_family

def get_chores_for_user_today(db: Session, user_id: int):
    """
    Gets all chores assigned to a user that are due today.
    """
    today = date.today()
    
    # LOG 1: Qué estamos buscando
    logger.info(f"Buscando tareas para hoy ({today}) para el user_id: {user_id}")
    
    chores = db.query(models.Chore).filter(
        models.Chore.assignee_id == user_id,
        models.Chore.due_date == today,
        models.Chore.status == "pending"
    ).all()
    
    # LOG 2: Qué hemos encontrado
    logger.info(f"Se encontraron {len(chores)} tareas para el user_id: {user_id}")
    
    return chores

def get_pending_chores_for_user(db: Session, user_id: int):
    """
    Obtiene todas las tareas pendientes asignadas a un usuario.
    """
    return db.query(models.Chore).filter(
        models.Chore.assignee_id == user_id,
        models.Chore.status == "pending"
    ).all()

def update_chore_status(db: Session, chore_id: int, status: str):
    """
    Updates the status of a specific chore.
    """
    db_chore = db.query(models.Chore).filter(models.Chore.id == chore_id).first()
    if db_chore:
        db_chore.status = status
        db.commit()
        db.refresh(db_chore)
    return db_chore

def get_chore(db: Session, chore_id: int):
    """
    Gets a single chore by its ID.
    """
    return db.query(models.Chore).filter(models.Chore.id == chore_id).first()


def update_chore(db: Session, chore_id: int, chore_update: schemas.ChoreUpdate):
    """
    Updates a chore's properties, like status or due_date.
    """
    db_chore = get_chore(db, chore_id)
    if db_chore:
        # CORRECCIÓN: el schema de pydantic v2 no tiene el método .dict()
        # se usa .model_dump() en su lugar
        update_data = chore_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_chore, key, value)
        db.commit()
        db.refresh(db_chore)
    return db_chore

def create_chore(db: Session, chore: schemas.ChoreCreate, family_id: int):
    """
    Creates a new chore for a family.
    """
    db_chore = models.Chore(
        # CORRECCIÓN: el schema de pydantic v2 no tiene el método .dict()
        # se usa .model_dump() en su lugar
        **chore.model_dump(),
        family_id=family_id
    )
    db.add(db_chore)
    db.commit()
    db.refresh(db_chore)
    return db_chore

def get_chores_by_family(db: Session, family_id: int):
    """
    Gets all chores for a given family.
    """
    return db.query(models.Chore).filter(models.Chore.family_id == family_id).all()

def update_user_conversation_state(
    db: Session, 
    user: models.User, 
    state: str | None, 
    context: str | None
):
    """Actualiza el estado y contexto de la conversación para un usuario."""
    user.conversation_state = state
    user.conversation_context = context
    db.commit()
    db.refresh(user)
    return user
