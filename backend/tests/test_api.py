# backend/tests/test_api.py
from app import schemas, crud

def test_read_root(client):
    """Tests the root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Status": "API is running"}

def test_create_user_and_login(client, db_session):
    """Tests creating and logging in a user."""
    user_data = {
        "name": "Test User", "email": "testuser@example.com", "password": "testpassword123"
    }
    response_create = client.post("/users/", json=user_data)
    assert response_create.status_code == 200
    
    login_data = {"username": user_data["email"], "password": user_data["password"]}
    response_login = client.post("/token", data=login_data)
    assert response_login.status_code == 200
    assert "access_token" in response_login.cookies

def test_create_user_duplicate_email(client, db_session):
    """Tests that creating a user with a duplicate email fails."""
    user_data = {
        "name": "Another Test User", "email": "another@example.com", "password": "password123"
    }
    client.post("/users/", json=user_data) # First time OK
    response2 = client.post("/users/", json=user_data) # Second time Fails
    assert response2.status_code == 400
    assert response2.json() == {"detail": "Email already registered"}