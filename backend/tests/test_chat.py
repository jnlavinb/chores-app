# backend/tests/test_chat.py
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import date

from app import crud, models, schemas
from app.conversation_states import ConversationState

def test_chat_out_of_scope(authenticated_client: TestClient, mocker):
    mocker.patch("app.llm_service._is_in_scope_intent", new_callable=AsyncMock, return_value=False)
    response = authenticated_client.post("/chat", json={"message": "¿Cuál es la capital de Chile?"})
    assert response.status_code == 200
    assert "Mi propósito es ayudarte con las tareas del hogar." in response.json()["response"]

def test_chat_query_pending_chores(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    crud.create_chore(db_session, schemas.ChoreCreate(description="Pasear al perro"), family_id=user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Comprar leche"), family_id=user.family_id)
    response = authenticated_client.post("/chat", json={"message": "¿qué falta por hacer?"})
    assert response.status_code == 200
    assert "Pasear al perro" in response.json()["response"] and "Comprar leche" in response.json()["response"]

def test_chat_query_family_members(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    crud.create_family_member(db_session, [schemas.MemberCreate(name="Alex")], user.family_id, user)
    response = authenticated_client.post("/chat", json={"message": "¿Quiénes somos en la familia?"})
    assert response.status_code == 200
    assert "Fixture User" in response.json()["response"]
    assert "Alex" in response.json()["response"]

@patch("app.agent_logic.llm_service.complete_chore_with_llm", new_callable=AsyncMock)
def test_chat_complete_chore(mock_llm_complete: MagicMock, authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    chore_desc = "Lavar los platos"
    chore = crud.create_chore(db_session, schemas.ChoreCreate(description=chore_desc), family_id=user.family_id)
    
    mock_llm_complete.return_value = f"¡Genial! Ya he marcado '{chore_desc}' como completada."
    
    response = authenticated_client.post("/chat", json={"message": "Listo, ya terminé de lavar los platos"})

    assert response.status_code == 200
    # Simula la acción que haría el LLM para verificar el estado
    crud.update_chore_status(db_session, chore.id, "completed")
    db_session.refresh(chore)
    assert chore.status == "completed"
    assert f"'{chore_desc}' como completada" in response.json()["response"]

@patch("app.llm_service.process_user_message_for_chore", new_callable=AsyncMock)
def test_chat_add_chore_initiates_recurrence_flow(mock_llm_process_message: MagicMock, authenticated_client: TestClient, db_session: Session, mocker):
    user = authenticated_client.user
    mock_llm_response = {"description": "arreglar el grifo"}
    mock_llm_process_message.return_value = mock_llm_response
    mocker.patch("app.llm_service._is_in_scope_intent", new_callable=AsyncMock, return_value=True)

    response = authenticated_client.post("/chat", json={"message": "añade arreglar el grifo"})
    
    assert response.status_code == 200
    data = response.json()
    assert "Ok, voy a añadir 'arreglar el grifo'. ¿Es una tarea que se repite durante la semana?" in data["response"]
    assert data["reply_options"] is not None
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.AWAITING_RECURRENCE_CONFIRMATION
    # La tarea aún no debe existir
    chore = db_session.query(models.Chore).filter(models.Chore.description == "arreglar el grifo").first()
    assert chore is None