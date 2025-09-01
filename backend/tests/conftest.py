# backend/tests/conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app import models, crud, schemas
from app.database import Base

# Configuración de la base de datos de prueba en memoria
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session():
    """Crea una base de datos y una sesión limpias para cada test."""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def test_user(db_session):
    """Crea un usuario y una familia de prueba (onboarding completado) y devuelve el objeto de usuario."""
    user_in = schemas.UserCreate(name="Test User", email="test@example.com", password="password")
    user = crud.create_user(db=db_session, user=user_in)
    # Simula que el onboarding ya se completó
    family_update = schemas.FamilyUpdate(description="A test home")
    crud.update_family(db=db_session, family_id=user.family_id, family=family_update)
    return user

# --- NUEVO FIXTURE PARA PROBAR EL ONBOARDING ---
@pytest.fixture(scope="function")
def new_user_fixture(db_session):
    """Crea un usuario cuya familia NO ha completado el onboarding (sin descripción)."""
    user_in = schemas.UserCreate(name="New User", email="new@example.com", password="password")
    user = crud.create_user(db=db_session, user=user_in)
    # Aseguramos que la descripción de la familia sea None para activar el onboarding
    user.family.description = None
    db_session.commit()
    db_session.refresh(user)
    return user