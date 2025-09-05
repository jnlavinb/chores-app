# backend/tests/test_api.py
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app, get_db

# Importamos la sesión de test para el override DENTRO de los tests
from .conftest import TestingSessionLocal

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Status": "API is running"}

def test_create_user_and_login(db_session: Session):
    # Sobrescribimos la dependencia SÓLO para este test
    app.dependency_overrides[get_db] = lambda: db_session
    
    user_data = {
        "name": "Test User API", "email": "testuser_api@example.com", "password": "testpassword123"
    }
    response_create = client.post("/users/", json=user_data)
    assert response_create.status_code == 200
    
    login_data = {"username": user_data["email"], "password": user_data["password"]}
    response_login = client.post("/token", data=login_data)
    assert response_login.status_code == 200
    assert "access_token" in response_login.cookies
    
    app.dependency_overrides.clear()

def test_create_user_duplicate_email(db_session: Session):
    # Sobrescribimos la dependencia SÓLO para este test
    app.dependency_overrides[get_db] = lambda: db_session
    
    user_data = {
        "name": "Another Test User", "email": "another@example.com", "password": "password123"
    }
    response1 = client.post("/users/", json=user_data)
    assert response1.status_code == 200

    response2 = client.post("/users/", json=user_data)
    assert response2.status_code == 400
    assert response2.json() == {"detail": "Email already registered"}
    
    app.dependency_overrides.clear()