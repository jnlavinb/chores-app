from sqlalchemy.orm import Session
from . import models, schemas
from passlib.context import CryptContext

# Configuración para el hasheo de contraseñas
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_user_by_email(db: Session, email: str):
    """
    Busca y devuelve un usuario por su dirección de email.
    """
    return db.query(models.User).filter(models.User.email == email).first()

def create_user(db: Session, user: schemas.UserCreate):
    """
    Crea un nuevo usuario y una nueva familia para ese usuario.
    """
    # Hashea la contraseña antes de guardarla
    hashed_password = pwd_context.hash(user.password)

    # 1. Crea la nueva familia
    new_family = models.Family(name=f"{user.name}'s Family")
    db.add(new_family)
    db.commit()
    db.refresh(new_family)

    # 2. Crea el nuevo usuario y lo asocia con la familia recién creada
    db_user = models.User(
        name=user.name,
        email=user.email,
        hashed_password=hashed_password,
        family_id=new_family.id
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return 

# --- New CRUD functions for Family ---

def get_family(db: Session, family_id: int):
    """
    Busca y devuelve una familia por su ID.
    """
    return db.query(models.Family).filter(models.Family.id == family_id).first()

def get_families(db: Session, skip: int = 0, limit: int = 100):
    """
    Devuelve una lista de familias.
    """
    return db.query(models.Family).offset(skip).limit(limit).all()

def create_family(db: Session, family: schemas.FamilyCreate):
    """
    Crea una nueva familia.
    """
    db_family = models.Family(name=family.name, description=family.description)
    db.add(db_family)
    db.commit()
    db.refresh(db_family)
    return db_family

def update_family(db: Session, family_id: int, family: schemas.FamilyUpdate):
    """
    Actualiza los detalles de una familia.
    """
    db_family = get_family(db, family_id)
    if db_family:
        update_data = family.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_family, key, value)
        db.commit()
        db.refresh(db_family)
    return db_family

