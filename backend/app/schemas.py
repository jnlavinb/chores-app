# backend/app/schemas.py

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Any
import datetime

# Schema for creating a user (what the API receives)
class UserCreate(BaseModel):
    name: str
    email: str
    password: str

# Schema for reading/returning a user (what the API sends)
# We don't include the password here for security.
class User(BaseModel):
    id: int
    name: str
    email: str
    family_id: int
    status: str
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class ChoreCreate(BaseModel):
    description: str
    due_date: Optional[datetime.date] = None
    assignee_id: Optional[int] = None
    is_recurrent: Optional[bool] = False
    recurrence_day_of_week: Optional[int] = None

# Schema for creating a chore (what the API receives)
class ChoreUpdate(BaseModel):
    status: Optional[str] = None
    due_date: Optional[datetime.date] = None
    is_recurrent: Optional[bool] = None
    recurrence_day_of_week: Optional[int] = None

# Schema for reading/returning a chore (what the API sends)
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
    recurrence_day_of_week: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# --- Schemas for Family ---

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

class ChatResponse(BaseModel):
    reply: str

class ChatInitResponse(BaseModel):
    initial_message: str


class ChatMessage(BaseModel):
    text: str
    conversation_state: Optional[str] = None
    context: Optional[dict[str, Any]] = None

class ChatResponse(BaseModel):
    text: str
    next_state: Optional[str] = None
    context: Optional[dict[str, Any]] = None