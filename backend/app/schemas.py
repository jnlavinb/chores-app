# backend/app/schemas.py

from pydantic import BaseModel, ConfigDict
from typing import Optional, List
import datetime

# --- Schemas de Usuario (sin cambios) ---
class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class User(BaseModel):
    id: int
    name: str
    email: str
    family_id: int
    status: str
    onboarding_step: str
    created_at: datetime.datetime
    weekly_planning_completed: Optional[bool] = False
    last_planning_offer_date: Optional[datetime.date] = None
    model_config = ConfigDict(from_attributes=True)

# --- Schemas de Tareas (Chore) ---
class ChoreCreate(BaseModel):
    description: str
    due_date: Optional[datetime.date] = None
    assignee_id: Optional[int] = None
    is_recurrent: Optional[bool] = False
    recurrence_days: Optional[List[int]] = None

class ChoreUpdate(BaseModel):
    status: Optional[str] = None
    due_date: Optional[datetime.date] = None
    is_recurrent: Optional[bool] = None
    recurrence_days: Optional[List[int]] = None

class Chore(BaseModel):
    id: int
    description: str
    status: str
    due_date: Optional[datetime.date] = None
    family_id: int
    assignee_id: Optional[int] = None
    created_at: datetime.datetime
    updated_at: Optional[datetime.datetime] = None
    is_recurrent: bool
    recurrence_days: Optional[List[int]] = None
    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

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
    model_config = ConfigDict(from_attributes=True)

class MemberCreate(BaseModel):
    name: str
    email: Optional[str] = None

class ChatRequest(BaseModel):
    message: str

class ReplyOption(BaseModel):
    type: str
    label: str
    payload: dict

class ChatResponse(BaseModel):
    response: str
    reply_options: Optional[ReplyOption] = None
