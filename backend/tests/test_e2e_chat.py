# backend/tests/test_e2e_chat.py

import json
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

def test_chat_add_recurrent_chore_e2e(authenticated_client, db_session: Session, mocker):
    """
    Test End-to-End: Verifica el flujo completo de añadir una tarea RECURRENTE,
    desde la petición inicial hasta la creación final en la BBDD.
    """
    # 1. Arrange
    user = authenticated_client.user
    user_input_message = "Añade pasear al perro"
    
    # Mockear las llamadas al LLM para aislar la prueba a la lógica del agente
    mocked_llm_response = {"description": "pasear al perro"}
    mocker.patch("app.llm_service._is_in_scope_intent", new_callable=AsyncMock, return_value=True)
    mocker.patch("app.llm_service.process_user_message_for_chore", new_callable=AsyncMock, return_value=mocked_llm_response)

    # 2. Act (Paso 1: Iniciar la creación de la tarea)
    response1 = authenticated_client.post("/chat", json={"message": user_input_message})
    
    # 3. Assert (Paso 1: Verificar la pregunta de recurrencia)
    assert response1.status_code == 200
    assert "¿Es una tarea que se repite durante la semana?" in response1.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.AWAITING_RECURRENCE_CONFIRMATION
    
    # 4. Act (Paso 2: Confirmar que SÍ es recurrente)
    response2 = authenticated_client.post("/chat", json={"message": "yes"})

    # 5. Assert (Paso 2: Verificar la pregunta de los días)
    assert response2.status_code == 200
    assert "¿Qué días de la semana se repite 'pasear al perro'?" in response2.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.AWAITING_RECURRENCE_DAY_SELECTION

    # 6. Act (Paso 3: Enviar los días seleccionados)
    days_payload = {"selected_days": ["1", "3"]} # Martes y Jueves
    response3 = authenticated_client.post("/chat", json={"message": json.dumps(days_payload)})

    # 7. Assert (Paso 3: Verificar la confirmación y la creación en BD)
    assert response3.status_code == 200
    assert "¡Perfecto! He creado 'pasear al perro' como una tarea recurrente." in response3.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE # El estado debe volver a IDLE

    # Verificar directamente en la base de datos
    chore_in_db = db_session.query(models.Chore).filter(models.Chore.description == "pasear al perro").first()
    assert chore_in_db is not None
    assert chore_in_db.is_recurrent is True
    assert chore_in_db.recurrence_days == [1, 3] # Asegurarse de que los días se guardaron como enteros