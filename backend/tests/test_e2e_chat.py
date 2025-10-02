# backend/tests/test_e2e_chat.py

from sqlalchemy.orm import Session
from unittest.mock import AsyncMock

from app import models
from app.conversation_states import ConversationState

def test_chat_add_chore_with_mocked_llm_e2e(authenticated_client, db_session: Session, mocker):
    """
    Test End-to-End: Verifica el flujo completo de añadir una tarea, desde la petición
    inicial hasta la creación final en la BBDD tras la confirmación del usuario.
    """
    # 1. Arrange
    user = authenticated_client.user
    user_input_message = "Por favor, añade 'Comprar pan' a la lista de tareas."
    
    mocked_llm_response = {"description": "Comprar pan"}
    mocker.patch("app.llm_service._is_in_scope_intent", new_callable=AsyncMock, return_value=True)
    mocker.patch("app.llm_service.process_user_message_for_chore", new_callable=AsyncMock, return_value=mocked_llm_response)

    # 2. Act (Paso 1: Iniciar la creación de la tarea)
    response1 = authenticated_client.post("/chat", json={"message": user_input_message})
    
    # 3. Assert (Paso 1)
    assert response1.status_code == 200
    assert "¿Es una tarea que se repite durante la semana?" in response1.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.AWAITING_RECURRENCE_CONFIRMATION
    
    # 4. Act (Paso 2: Confirmar que NO es recurrente)
    response2 = authenticated_client.post("/chat", json={"message": "no"})

    # 5. Assert (Paso 2)
    assert response2.status_code == 200
    assert "Ok, he añadido 'Comprar pan' a la lista como una tarea única." in response2.json()["response"]

    # Verificar que la tarea se creó finalmente en la BBDD
    chore = db_session.query(models.Chore).filter(models.Chore.description == "Comprar pan").first()
    assert chore is not None
    assert chore.family_id == user.family_id
    assert chore.is_recurrent is False