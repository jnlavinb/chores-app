from pydantic import BaseModel
from typing import Optional
import datetime

# Schema para la creación de un usuario (lo que la API recibe)
class UserCreate(BaseModel):
    name: str
    email: str
    password: str

# Schema para leer/devolver un usuario (lo que la API envía)
# No incluimos la contraseña aquí por seguridad.
class User(BaseModel):
    id: int
    name: str
    email: str
    family_id: int
    created_at: datetime.datetime

    class Config:
        orm_mode = True # Permite que Pydantic lea datos de objetos ORM