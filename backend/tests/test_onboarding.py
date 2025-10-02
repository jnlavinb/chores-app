# backend/tests/test_onboarding.py

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app import crud, models, schemas
from app.conversation_states import ConversationState
from app.main import app, get_db

def test_onboarding_starts_for_new_user(db_session: Session, mocker):
    client = TestClient(app)
    app.dependency_overrides[get_db] = lambda: db_session
    mocker.patch("app.llm_service.suggest_chores_from_description", new_callable=AsyncMock, return_value=[])

    user_data = {"name": "Onboarding User", "email": "onboarding@test.com", "password": "password"}
    client.post("/users/", json=user_data)
    client.post("/token", data={"username": user_data["email"], "password": "password"})
    
    response = client.post("/chat", json={"message": ""})
    
    assert response.status_code == 200
    data = response.json()
    assert f"¡Bienvenido, {user_data['name']}!" in data["response"]
    
    user = crud.get_user_by_email(db_session, user_data["email"])
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION
    
    app.dependency_overrides.clear()

def test_onboarding_step_1_processes_home_description(authenticated_client: TestClient, db_session: Session, mocker):
    user = authenticated_client.user
    user.onboarding_step = "description_pending"
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION
    db_session.commit()

    mocker.patch(
        "app.llm_service.suggest_chores_from_description",
        new_callable=AsyncMock,
        return_value=["Lavar los platos", "Sacar la basura"]
    )

    response = authenticated_client.post("/chat", json={"message": "Un piso pequeño con cocina."})
    
    data = response.json()
    assert response.status_code == 200
    assert "he creado esta lista de tareas inicial" in data["response"]
    assert data["reply_options"]["type"] == "buttons"
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION

def test_onboarding_step_2_confirms_chores(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    user.conversation_context = {"suggested_chores": ["Test Chore"]}
    db_session.commit()

    response = authenticated_client.post("/chat", json={"message": "si"})

    assert response.status_code == 200
    assert "dime quiénes viven en casa" in response.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION
    assert db_session.query(models.Chore).filter_by(description="Test Chore").count() == 1

def test_onboarding_chore_modification_flow(authenticated_client: TestClient, db_session: Session, mocker: MagicMock):
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    user.conversation_context = {"suggested_chores": ["Tarea Original"]}
    db_session.commit()
    mock_llm = mocker.patch("app.llm_service.modify_chore_list", new_callable=AsyncMock)
    mock_llm.return_value = ["Tarea Modificada"]

    response1 = authenticated_client.post("/chat", json={"message": "modificar"})
    assert response1.status_code == 200
    assert "dime qué quieres cambiar" in response1.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_MODIFICATION

    response2 = authenticated_client.post("/chat", json={"message": "cambia la tarea"})
    assert response2.status_code == 200
    data = response2.json()
    assert "¡Lista actualizada!" in data["response"]
    assert "Tarea Modificada" in data["response"]
    assert data["reply_options"]["type"] == "buttons"

def test_onboarding_step_3_processes_family_description(authenticated_client: TestClient, db_session: Session, mocker):
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION
    db_session.commit()

    mocker.patch(
        "app.llm_service.extract_family_members_from_description",
        new_callable=AsyncMock,
        return_value=["Alex", "Luna", "Nina"]
    )

    response = authenticated_client.post("/chat", json={"message": "Somos mi esposo Alex, nuestra hija Luna y yo, Nina."})

    data = response.json()
    assert response.status_code == 200
    assert "Alex, Fixture User, Luna, Nina. ¿Es correcto?" in data["response"]
    assert data["reply_options"]["type"] == "buttons"
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION

def test_onboarding_step_4_completes_with_other_members(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION
    user.conversation_context = {"extracted_names": ["Alex", "Fixture User"]}
    db_session.commit()
    
    response = authenticated_client.post("/chat", json={"message": "si"})

    assert response.status_code == 200
    assert "Comencemos con las invitaciones. ¿Cuál es el correo electrónico de Alex?" in response.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL

def test_onboarding_step_4_completes_with_no_other_members(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION
    user.conversation_context = {"extracted_names": ["Fixture User"]}
    db_session.commit()
    
    response = authenticated_client.post("/chat", json={"message": "si"})

    assert response.status_code == 200
    assert "¡Genial! Todo listo para empezar" in response.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE
    assert user.onboarding_step == "completed"