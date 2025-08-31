# backend/tests/test_api.py

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app, get_db  # <-- CORRECTED IMPORT
from app.database import Base      # <-- CORRECTED IMPORT

# Use an in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables in the in-memory database
Base.metadata.create_all(bind=engine)

# Dependency override: Use the test database instead of the default one
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_read_root():
    """
    Tests if the root endpoint returns a successful response and the expected JSON.
    """
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Status": "API is running"}


def test_create_user_and_login():
    """
    Tests creating a new user and then logging in with that user's credentials.
    """
    # Part 1: Create a new user
    user_data = {
        "name": "Test User",
        "email": "testuser@example.com",
        "password": "testpassword123"
    }
    response_create = client.post("/users/", json=user_data)
    
    assert response_create.status_code == 200
    created_user = response_create.json()
    assert created_user["email"] == user_data["email"]
    assert "id" in created_user
    
    # Part 2: Log in with the new user
    login_data = {
        "username": user_data["email"],
        "password": user_data["password"]
    }
    response_login = client.post("/token", data=login_data)
    
    assert response_login.status_code == 200
    assert "access_token" in response_login.cookies
    assert response_login.json() == {"message": "Login successful"}

def test_create_user_duplicate_email():
    """
    Tests that creating a user with a duplicate email fails.
    """
    user_data = {
        "name": "Another Test User",
        "email": "another@example.com",
        "password": "password123"
    }
    # First creation should succeed
    response1 = client.post("/users/", json=user_data)
    assert response1.status_code == 200

    # Second creation with the same email should fail
    response2 = client.post("/users/", json=user_data)
    assert response2.status_code == 400
    assert response2.json() == {"detail": "Email already registered"}