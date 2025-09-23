# backend/tests/test_api.py
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app, get_db

client = TestClient(app)
def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Status": "API is running"}

def test_create_user_and_login(db_session: Session):
    app.dependency_overrides[get_db] = lambda: db_session
    user_data = {"name": "Test User API", "email": "test@example.com", "password": "pw"}
    response_create = client.post("/users/", json=user_data)
    assert response_create.status_code == 200
    
    login_data = {"username": user_data["email"], "password": user_data["password"]}
    response_login = client.post("/token", data=login_data)
    assert response_login.status_code == 200
    assert "access_token" in response_login.cookies
    app.dependency_overrides.clear()

def test_create_user_duplicate_email(db_session: Session):
    app.dependency_overrides[get_db] = lambda: db_session
    user_data = {"name": "Another Test User", "email": "another@example.com", "password": "pw"}
    client.post("/users/", json=user_data)
    response2 = client.post("/users/", json=user_data)
    assert response2.status_code == 400
    assert response2.json() == {"detail": "Email already registered"}
    app.dependency_overrides.clear()