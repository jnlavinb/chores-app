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
    # NEW: Add status to the response model
    status: str
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

# Schema for creating a chore (what the API receives)
class ChoreCreate(BaseModel):
    description: str
    due_date: Optional[datetime.date] = None
    assignee_id: Optional[int] = None

# Schema for updating a chore (what the API receives)
class ChoreUpdate(BaseModel):
    status: Optional[str] = None
    due_date: Optional[datetime.date] = None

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

class Family(BaseModel):
    id: int
    created_at: datetime.datetime
    users: list[User] = []
    name: str
    description: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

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