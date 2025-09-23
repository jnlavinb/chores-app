# backend/tests/test_onboarding.py

import pytest
from unittest.mock import AsyncMock, patch
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app import crud, models, schemas
from app.conversation_states import ConversationState
# CORRECCIÓN: Importar 'app' y 'get_db' desde el lugar correcto
from app.main import app, get_db

def test_onboarding_starts_for_new_user(db_session: Session):
    """
    Verifica (AC 1) que un usuario recién creado recibe el primer mensaje de onboarding.
    """
    client = TestClient(app)
    # CORRECCIÓN: Sobrescribir la dependencia 'get_db' desde app.main
    app.dependency_overrides[get_db] = lambda: db_session

    # Arrange: Crear un usuario y loguearse desde cero
    user_data = {"name": "Onboarding User", "email": "onboarding@test.com", "password": "password"}
    client.post("/users/", json=user_data)
    client.post("/token", data={"username": user_data["email"], "password": user_data["password"]})
    
    # Act: Enviar un mensaje vacío para disparar el chat
    response = client.post("/chat", json={"message": ""})
    
    # Assert
    assert response.status_code == 200
    data = response.json()
    assert f"¡Bienvenido, {user_data['name']}!" in data["response"]
    
    user = crud.get_user_by_email(db_session, user_data["email"])
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION
    
    # Limpiar para no afectar otros tests
    app.dependency_overrides.clear()

# El resto de tus tests de onboarding ya eran correctos y no necesitan cambios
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
    
    assert response.status_code == 200
    assert "he creado esta lista de tareas inicial" in response.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION

def test_onboarding_step_2_processes_chore_confirmation(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    user.onboarding_step = "description_pending"
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    user.conversation_context = {"suggested_chores": [{"description": "Test Chore"}]}
    db_session.commit()

    response = authenticated_client.post("/chat", json={"message": "sí, está perfecta"})

    assert response.status_code == 200
    assert "dime quiénes viven en casa" in response.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION
    assert db_session.query(models.Chore).count() == 1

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

    assert response.status_code == 200
    assert "miembros de la familia son: Alex, Luna, Nina. ¿Es correcto?" in response.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION

def test_onboarding_step_4_processes_members_confirmation_and_completes(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION
    user.conversation_context = {"extracted_names": ["Alex", "Luna"]}
    db_session.commit()
    
    response = authenticated_client.post("/chat", json={"message": "Sí, es correcto"})

    assert response.status_code == 200
    assert "He añadido a todos" in response.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE
    assert user.onboarding_step == "completed"
    assert db_session.query(models.User).filter(models.User.family_id == user.family_id).count() == 3