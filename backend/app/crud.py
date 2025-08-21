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

    return db_user