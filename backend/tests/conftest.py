# backend/tests/conftest.py
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from app.main import app, get_db, get_current_user
from app.database import Base
from app import models, schemas, crud
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def authenticated_client(db_session: Session):
    def override_get_db():
        return db_session

    test_user_create = schemas.UserCreate(
        name="Fixture User", email="fixture-user@example.com", password="testpassword"
    )
    user = crud.create_user(db=db_session, user=test_user_create)
    
    # CORRECCIÓN CLAVE: Forzamos que el usuario de prueba ya haya completado el onboarding.
    user.onboarding_step = "completed"
    family = crud.get_family(db_session, user.family_id)
    family.description = "A complete test home"
    db_session.commit()
    db_session.refresh(user)

    def override_get_current_user_for_test():
        return user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user_for_test
    
    client = TestClient(app)
    client.post("/token", data={"username": user.email, "password": "pw"})
    client.user = user
    
    yield client
    
    app.dependency_overrides.clear()