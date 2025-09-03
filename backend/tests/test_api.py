# backend/tests/test_api.py

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import date, timedelta

# Asegúrate de importar los módulos necesarios
from app.main import app, get_db
from app.database import Base
from app import crud, schemas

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

def test_get_today_briefing():
    """
    Tests the daily briefing endpoint to ensure it returns only today's pending chores for the user.
    """
    db = TestingSessionLocal()

    # 1. Crear un nuevo usuario y familia
    user_schema = schemas.UserCreate(
        name="Briefing User",
        email="briefing@example.com",
        password="password123"
    )
    user = crud.create_user(db, user_schema)
    assert user is not None
    assert user.family_id is not None

    # 2. Iniciar sesión para obtener el token de autenticación
    login_data = {"username": user.email, "password": "password123"}
    response_login = client.post("/token", data=login_data)
    assert response_login.status_code == 200
    
    # Extraer la cookie de la respuesta de login para usarla en la siguiente petición
    cookies = response_login.cookies

    # 3. Crear varias tareas para ese usuario
    today = date.today()
    tomorrow = today + timedelta(days=1)

    # Tarea pendiente para hoy (debería aparecer)
    crud.create_chore(db, schemas.ChoreCreate(description="Sacar la basura hoy", due_date=today, assignee_id=user.id), family_id=user.family_id)
    
    # Tarea completada para hoy (no debería aparecer)
    chore_completed = crud.create_chore(db, schemas.ChoreCreate(description="Lavar los platos hoy", due_date=today, assignee_id=user.id), family_id=user.family_id)
    crud.update_chore_status(db, chore_completed.id, "completed")

    # Tarea pendiente para mañana (no debería aparecer)
    crud.create_chore(db, schemas.ChoreCreate(description="Comprar pan mañana", due_date=tomorrow, assignee_id=user.id), family_id=user.family_id)

    # 4. Llamar al endpoint del briefing
    response_briefing = client.get("/users/me/today-briefing", cookies=cookies)
    
    # 5. Verificar la respuesta
    assert response_briefing.status_code == 200
    chores = response_briefing.json()
    
    assert len(chores) == 1
    assert chores[0]["description"] == "Sacar la basura hoy"
    assert chores[0]["status"] == "pending"
    assert chores[0]["assignee_id"] == user.id

    db.close()    

def test_chat_complete_chore():
    """
    Tests the /chat endpoint for completing a chore.
    """
    db = TestingSessionLocal()

    # 1. Crear usuario y familia
    user_schema = schemas.UserCreate(
        name="Chat User",
        email="chat@example.com",
        password="password123"
    )
    user = crud.create_user(db, user_schema)
    assert user is not None

    # 2. Asignarle una tarea pendiente
    chore_desc = "Lavar los platos"
    chore = crud.create_chore(db, schemas.ChoreCreate(description=chore_desc, assignee_id=user.id), family_id=user.family_id)
    assert chore.status == "pending"

    # 3. Iniciar sesión para obtener cookies
    login_data = {"username": user.email, "password": "password123"}
    response_login = client.post("/token", data=login_data)
    cookies = response_login.cookies

    # 4. Enviar mensaje al chat para completar la tarea
    chat_message = {"text": "Listo, ya terminé de lavar los platos"}
    response_chat = client.post("/chat", json=chat_message, cookies=cookies)

    # 5. Verificar la respuesta de la API (LÍNEA CORREGIDA)
    assert response_chat.status_code == 200
    # Usamos un f-string para que la aserción coincida con la respuesta dinámica
    expected_reply = f"¡Genial! Ya he marcado '{chore_desc}' como completada."
    assert response_chat.json()["text"] == expected_reply

    # 6. Verificar que la tarea fue actualizada en la BD
    db.refresh(chore)
    assert chore.status == "completed"
    
    db.close()

def test_chat_query_pending_chores():
    """
    Tests the /chat endpoint for querying the status of pending chores.
    """
    db = TestingSessionLocal()

    # 1. Crear usuario y familia
    user_schema = schemas.UserCreate(
        name="Query User",
        email="query@example.com",
        password="password123"
    )
    user = crud.create_user(db, user_schema)
    assert user is not None

    # 2. Crear varias tareas para la familia
    # Pendientes (deben aparecer)
    chore1 = crud.create_chore(db, schemas.ChoreCreate(description="Pasear al perro"), family_id=user.family_id)
    chore2 = crud.create_chore(db, schemas.ChoreCreate(description="Comprar leche"), family_id=user.family_id)
    # Completada (no debe aparecer)
    chore3_completed = crud.create_chore(db, schemas.ChoreCreate(description="Pagar la cuenta de luz"), family_id=user.family_id)
    crud.update_chore_status(db, chore_id=chore3_completed.id, status="completed")

    # 3. Iniciar sesión para obtener cookies
    login_data = {"username": user.email, "password": "password123"}
    response_login = client.post("/token", data=login_data)
    cookies = response_login.cookies

    # 4. Enviar mensaje al chat para consultar tareas
    chat_message = {"text": "¿qué falta por hacer?"}
    response_chat = client.post("/chat", json=chat_message, cookies=cookies)

    # 5. Verificar la respuesta de la API
    assert response_chat.status_code == 200
    reply_text = response_chat.json()["text"]
    
    assert "estas son las tareas pendientes" in reply_text
    assert chore1.description in reply_text
    assert chore2.description in reply_text
    assert chore3_completed.description not in reply_text
    
    db.close()

def test_chat_query_no_pending_chores():
    """
    Tests the /chat endpoint response when there are no pending chores.
    """
    db = TestingSessionLocal()

    # 1. Crear usuario y familia
    user_schema = schemas.UserCreate(
        name="NoChore User",
        email="nochore@example.com",
        password="password123"
    )
    user = crud.create_user(db, user_schema)
    assert user is not None

    # 2. Iniciar sesión
    login_data = {"username": user.email, "password": "password123"}
    response_login = client.post("/token", data=login_data)
    cookies = response_login.cookies

    # 3. Enviar mensaje de consulta
    chat_message = {"text": "¿qué tareas pendientes hay?"}
    response_chat = client.post("/chat", json=chat_message, cookies=cookies)

    # 4. Verificar la respuesta
    assert response_chat.status_code == 200
    assert response_chat.json()["text"] == "¡Buenas noticias! No hay ninguna tarea pendiente en este momento."
    
    db.close()
