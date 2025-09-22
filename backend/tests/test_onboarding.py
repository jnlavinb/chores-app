# backend/tests/test_onboarding.py

import pytest
from unittest.mock import AsyncMock, patch
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app import crud, models, schemas
from app.conversation_states import ConversationState

def test_onboarding_starts_for_new_user(authenticated_client: TestClient, db_session: Session):
    """
    Verifica (AC 1) que un usuario recién creado recibe el primer mensaje de onboarding.
    """
    user = authenticated_client.user
    user.onboarding_step = "description_pending" # Forzamos el estado inicial
    db_session.commit()

    response = authenticated_client.post("/chat", json={"message": ""})
    
    assert response.status_code == 200
    data = response.json()
    assert f"¡Bienvenido, {user.name}!" in data["response"]
    assert "describirme brevemente tu casa" in data["response"]

    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION

def test_onboarding_step_1_processes_home_description(authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica (AC 2) que tras enviar la descripción, el sistema sugiere tareas
    y avanza al estado de confirmación de tareas.
    """
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION
    db_session.commit()

    mocker.patch(
        "app.llm_service.suggest_chores_from_description",
        new_callable=AsyncMock,
        return_value=["Lavar los platos", "Sacar la basura"]
    )

    response = authenticated_client.post("/chat", json={"message": "Un piso pequeño con cocina."})
    
    assert response.status_code == 200
    data = response.json()
    assert "he creado esta lista de tareas inicial" in data["response"]
    assert "Lavar los platos" in data["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    chores = db_session.query(models.Chore).filter_by(family_id=user.family_id).all()
    assert len(chores) >= 2

def test_onboarding_step_2_processes_chore_confirmation(authenticated_client: TestClient, db_session: Session):
    """
    Verifica (AC 3 y 4) que tras confirmar las tareas, el sistema pide la descripción de la familia.
    """
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    db_session.commit()

    response = authenticated_client.post("/chat", json={"message": "sí, está perfecta"})

    assert response.status_code == 200
    assert "dime quiénes viven en casa" in response.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION

def test_onboarding_step_3_processes_family_description(authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica (AC 5, parte 1) que el sistema extrae nombres y pide confirmación.
    """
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
    assert user.conversation_context['extracted_names'] == ["Alex", "Luna", "Nina"]

def test_onboarding_step_4_processes_members_confirmation_and_completes(authenticated_client: TestClient, db_session: Session):
    """
    Verifica (AC 5, parte 2) que al confirmar, los miembros se crean y el onboarding finaliza.
    """
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION
    user.conversation_context = {"extracted_names": ["Alex", "Luna"]}
    db_session.commit()
    
    response = authenticated_client.post("/chat", json={"message": "Sí, es correcto"})

    assert response.status_code == 200
    assert "He añadido a todos a la familia" in response.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE
    assert user.conversation_context == {}
    assert user.onboarding_step == "completed"

    members = db_session.query(models.User).filter(models.User.family_id == user.family_id).all()
    assert len(members) == 3 
    member_names = {m.name for m in members}
    assert "Alex" in member_names
    assert "Luna" in member_names