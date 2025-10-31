# backend/app/models.py

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Date, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class Family(Base):
    __tablename__ = "families"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(Text, nullable=True)
    last_planning_date = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    users = relationship("User", back_populates="family")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    status = Column(String, default="active")
    onboarding_step = Column(String, default="description_pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Conversación
    conversation_state = Column(String, default="IDLE", nullable=False)
    conversation_context = Column(JSON, nullable=True)
    
    last_planning_offer_date = Column(Date, nullable=True)
    weekly_planning_completed = Column(Boolean, default=False, nullable=False)

    # Relaciones
    family_id = Column(Integer, ForeignKey("families.id"))
    family = relationship("Family", back_populates="users")


class Chore(Base):
    __tablename__ = "chores"
    id = Column(Integer, primary_key=True, index=True)
    description = Column(Text, nullable=False)
    status = Column(String, default="pending")
    due_date = Column(Date, nullable=True)
    is_recurrent = Column(Boolean, default=False, nullable=False)
    recurrence_days = Column(JSON, nullable=True) 
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    family_id = Column(Integer, ForeignKey("families.id"))
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    family = relationship("Family")
    assignee = relationship("User")


