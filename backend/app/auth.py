import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext

# --- Configuración de Seguridad ---
# Es MUY IMPORTANTE que uses una clave secreta fuerte y la gestiones
# a través de variables de entorno en un entorno de producción.
SECRET_KEY = os.getenv("SECRET_KEY", "un-valor-secreto-muy-seguro-para-desarrollo")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Contexto para el hash de contraseñas (igual que en main.py)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- Funciones de Utilidad ---

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt