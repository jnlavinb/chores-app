# backend/tests/test_onboarding.py

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app import crud, models, schemas
from app.conversation_states import ConversationState
from app.main import app, get_db

def test_onboarding_starts_for_new_user(db_session: Session):
    """
    Verifica (AC 1) que un usuario recién creado recibe el primer mensaje de onboarding.
    """
    client = TestClient(app)
    app.dependency_overrides[get_db] = lambda: db_session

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
    assert data["quick_replies"] == ["Confirmar", "Modificar Tareas"] # <-- Aserción añadida
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION

def test_onboarding_step_2_processes_chore_confirmation(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    user.onboarding_step = "description_pending"
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    # El contexto ahora es una lista de strings, no de dicts.
    user.conversation_context = {"suggested_chores": ["Test Chore"]}
    db_session.commit()

    # El mensaje del usuario ahora es el valor del botón.
    response = authenticated_client.post("/chat", json={"message": "Confirmar"})

    assert response.status_code == 200
    assert "dime quiénes viven en casa" in response.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION
    assert db_session.query(models.Chore).count() == 1

def test_onboarding_chore_modification_loop(authenticated_client: TestClient, db_session: Session, mocker: MagicMock):
    """
    Verifica que el usuario puede entrar en el modo de modificación de tareas,
    que el LLM es llamado, y que el flujo regresa a la confirmación.
    """
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    user.conversation_context = {"suggested_chores": ["Tarea Original"]}
    db_session.commit()
    mock_llm = mocker.patch("app.llm_service.modify_chore_list", new_callable=AsyncMock)
    mock_llm.return_value = ["Tarea Modificada"]

    response1 = authenticated_client.post("/chat", json={"message": "Modificar Tareas"})
    assert response1.status_code == 200
    assert "dime qué quieres cambiar" in response1.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_MODIFICATION

    response2 = authenticated_client.post("/chat", json={"message": "cambia la tarea"})
    assert response2.status_code == 200
    assert "¡Lista actualizada!" in response2.json()["response"]
    assert "Tarea Modificada" in response2.json()["response"]
    assert response2.json()["quick_replies"] == ["Confirmar", "Modificar Tareas"]
    mock_llm.assert_awaited_once_with("cambia la tarea", ["Tarea Original"])
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    assert user.conversation_context["suggested_chores"] == ["Tarea Modificada"]

def test_onboarding_step_3_processes_family_description(authenticated_client: TestClient, db_session: Session, mocker):
    user = authenticated_client.user # Nombre de usuario de prueba es "Fixture User"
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
    expected_response_substring = "miembros de la familia son: Alex, Fixture User, Luna, Nina. ¿Es correcto?"
    assert expected_response_substring in data["response"]
    assert data["quick_replies"] == ["Sí, es correcto", "Corregir"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION

def test_onboarding_invitation_loop(authenticated_client: TestClient, db_session: Session, mocker: MagicMock):
    """
    Verifica el bucle completo de invitación por email para múltiples miembros.
    """
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION
    user.conversation_context = {"extracted_names": [user.name, "Alex", "Luna"]}
    db_session.commit()
    mock_email = mocker.patch("app.email_utils.send_invitation_email")

    response1 = authenticated_client.post("/chat", json={"message": "Sí, es correcto"})
    assert response1.status_code == 200
    assert "¿Cuál es el correo electrónico de Alex?" in response1.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL

    response2 = authenticated_client.post("/chat", json={"message": "alex@example.com"})
    assert response2.status_code == 200
    assert "¡Invitación enviada a Alex!" in response2.json()["response"]
    assert "¿cuál es el correo de Luna?" in response2.json()["response"]
    assert mock_email.call_count == 1
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL
    assert user.conversation_context["current_invite_name"] == "Luna"

    response3 = authenticated_client.post("/chat", json={"message": "luna@test.com"})
    assert response3.status_code == 200
    assert "¡Invitación enviada a Luna!" in response3.json()["response"]
    assert "He añadido a todos" in response3.json()["response"]
    assert mock_email.call_count == 2
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE
    assert user.onboarding_step == "completed"
    
    family_members = db_session.query(models.User).filter(models.User.family_id == user.family_id).all()
    assert len(family_members) == 3

@patch("app.email_utils.send_invitation_email")
def test_onboarding_step_4_completes_after_invites(mock_send_email: MagicMock, authenticated_client: TestClient, db_session: Session):
    """
    Verifica que el onboarding finaliza correctamente DESPUÉS del bucle de invitaciones.
    """
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBER_EMAIL
    user.conversation_context = {"members_to_invite": [], "current_invite_name": "Alex"}
    db_session.commit()
    
    response = authenticated_client.post("/chat", json={"message": "alex@final.com"})

    assert response.status_code == 200
    assert "¡Invitación enviada a Alex!" in response.json()["response"]
    assert "He añadido a todos" in response.json()["response"]
    mock_send_email.assert_called_once()
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE
    assert user.onboarding_step == "completed"
    assert db_session.query(models.User).filter(models.User.family_id == user.family_id).count() == 2
