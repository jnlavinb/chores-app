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
    
    response = authenticated_client.post("/chat", json={"message": ""})
    
    assert response.status_code == 200
    data = response.json()
    assert f"¡Bienvenido, {user.name}!" in data["response"]
    assert "describirme brevemente tu casa" in data["response"]

    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION

def test_onboarding_step_1_processes_home_description(authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica (AC 2) que tras enviar la descripción, el sistema sugiere tareas.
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
    assert "¿Te parece bien esta lista?" in data["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    chores = db_session.query(models.Chore).filter_by(family_id=user.family_id).all()
    assert len(chores) == 2

def test_onboarding_step_2_completes_onboarding(authenticated_client: TestClient, db_session: Session):
    """
    Verifica que tras confirmar las tareas, el onboarding finaliza correctamente.
    """
    # 1. Setup
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    db_session.commit()

    # 2. Act: El usuario responde "sí" para confirmar.
    response = authenticated_client.post("/chat", json={"message": "sí, está perfecta"})

    # 3. Assert: El onboarding debe terminar y el estado volver a IDLE.
    assert response.status_code == 200
    assert "Hemos terminado la configuración inicial" in response.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE