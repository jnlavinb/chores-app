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
        from_attributes = True # Permite que Pydantic lea datos de objetos ORM

# Schema para la creación de una tarea (lo que la API recibe)
class ChoreCreate(BaseModel):
    description: str
    due_date: Optional[datetime.date] = None
    assignee_id: Optional[int] = None

# Schema para leer/devolver una tarea (lo que la API envía)
class Chore(BaseModel):
    id: int
    description: str
    status: str
    due_date: Optional[datetime.date] = None
    family_id: int
    assignee_id: Optional[int] = None
    created_at: datetime.datetime
    updated_at: Optional[datetime.datetime] = None

    class Config:
        from_attributes = True # Permite que Pydantic lea datos de objetos ORM

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# --- New Schemas for Family ---

class FamilyBase(BaseModel):
    name: str
    description: Optional[str] = None

class FamilyCreate(FamilyBase):
    pass

class FamilyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class Family(FamilyBase):
    id: int
    created_at: datetime.datetime
    users: list[User] = []

    class Config:
        from_attributes = True