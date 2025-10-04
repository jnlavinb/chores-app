# backend/tests/test_onboarding.py

import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import crud, models
from app.conversation_states import ConversationState

@patch("app.agent_logic.llm_service.suggest_chores_from_description", new_callable=AsyncMock)
def test_onboarding_start_and_chore_suggestion(mock_suggest_chores, authenticated_client: TestClient, db_session: Session):
    # Arrange: Poner al usuario del authenticated_client en estado de onboarding
    user = authenticated_client.user
    user.onboarding_step = "description_pending"
    db_session.commit()
    
    mock_suggest_chores.return_value = ["Limpiar el baño", "Aspirar el suelo"]

    # Act: Primera llamada para iniciar
    response = authenticated_client.post("/chat", json={"message": ""})
    
    # Assert
    assert response.status_code == 200
    assert "describirme tu casa" in response.json()["response"]
    db_user = db_session.query(models.User).filter(models.User.id == user.id).first()
    assert db_user.conversation_state == ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION

@patch("app.agent_logic.llm_service.modify_chore_list", new_callable=AsyncMock)
def test_onboarding_chore_modification_logic(mock_modify_chores, authenticated_client: TestClient, db_session: Session):
    # Arrange
    user = authenticated_client.user
    user.onboarding_step = "description_pending"
    db_session.commit()
    crud.update_user_conversation_state(db_session, user.id, ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION, {"suggested_chores": ["Limpiar ventanas"]})
    mock_modify_chores.return_value = ["Limpiar ventanas", "Añadir tarea"]

    # Act
    authenticated_client.post("/chat", json={"message": "modificar"})
    response = authenticated_client.post("/chat", json={"message": "añade una tarea"})
    
    # Assert
    assert response.status_code == 200
    assert "Lista actualizada" in response.json()["response"]
    mock_modify_chores.assert_called_once()