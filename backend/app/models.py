# backend/app/models.py

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base
import json 

class Family(Base):
    __tablename__ = "families"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Define la relación: Una familia puede tener muchos usuarios
    users = relationship("User", back_populates="family")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    status = Column(String, default="active")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    conversation_state = Column(String, nullable=True)
    conversation_context = Column(Text, nullable=True) # Usaremos Text para guardar un JSON

    family_id = Column(Integer, ForeignKey("families.id"))

    family = relationship("Family", back_populates="users")

class Chore(Base):
    __tablename__ = "chores"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(Text, nullable=False)
    status = Column(String, default="pending")  # e.g., 'pending', 'completed'
    due_date = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Foreign Keys para las relaciones
    family_id = Column(Integer, ForeignKey("families.id"))
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Definimos las relaciones para que SQLAlchemy las entienda
    family = relationship("Family")
    assignee = relationship("User")