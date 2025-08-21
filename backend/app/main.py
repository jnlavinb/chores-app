from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from passlib.context import CryptContext

from . import models, schemas
from .database import SessionLocal, engine

# Crea las tablas en la base de datos (si no existen)
models.Base.metadata.create_all(bind=engine)

# Configuración para el hash de contraseñas
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

app = FastAPI()

# Dependencia para obtener la sesión de la base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Funciones de utilidad para la autenticación ---

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# --- Endpoints de la API ---

@app.get("/")
def read_root():
    return {"Status": "API is running"}

@app.post("/users/", response_model=schemas.User)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    # Verificamos si el email ya existe
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hasheamos la contraseña antes de guardarla
    hashed_password = get_password_hash(user.password)
    
    # Creamos el nuevo usuario
    # NOTA: Asumimos que un usuario crea su propia familia al registrarse por ahora
    # Esto se puede mejorar más adelante.
    new_family = models.Family(name=f"{user.name}'s Family")
    db.add(new_family)
    db.commit()
    db.refresh(new_family)

    db_user = models.User(
        email=user.email, 
        name=user.name, 
        hashed_password=hashed_password,
        family_id=new_family.id
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user