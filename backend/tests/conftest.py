# backend/tests/conftest.py
import sys
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Añadir la ruta de la app para que pytest encuentre los módulos
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.main import app, get_db
from app.database import Base
from app import models, schemas, crud

# Configuración de la base de datos de prueba en memoria
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session():
    """Fixture para proporcionar una sesión de base de datos de prueba limpia."""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db_session):
    """Fixture para el TestClient de FastAPI con la base de datos mockeada."""
    def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    del app.dependency_overrides[get_db]

@pytest.fixture(scope="function")
def authenticated_client(client, db_session):
    """Fixture para un cliente ya autenticado con un usuario de prueba."""
    user_schema = schemas.UserCreate(
        name="Test User", email="test@example.com", password="password"
    )
    user = crud.create_user(db=db_session, user=user_schema)
    
    login_data = {"username": user.email, "password": "password"}
    response = client.post("/token", data=login_data)
    assert response.status_code == 200
    
    token = response.cookies.get("access_token")
    client.cookies.set("access_token", token)
    
    # Añadimos el usuario al cliente para poder usarlo en los tests
    client.user = user
    return client