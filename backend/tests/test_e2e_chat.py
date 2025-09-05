# backend/tests/test_e2e_chat.py

import pytest
from sqlalchemy.orm import Session
from app import models

# Las fixtures `authenticated_client` y `db_session` se importan automáticamente desde conftest.py

# Marcamos este test como 'e2e'. Podemos decidir correr solo los tests que no tengan esta marca.
@pytest.mark.e2e
def test_e2e_chat_add_chore_with_real_llm_call(authenticated_client, db_session: Session):
    """
    Test End-to-End: Sends a message to the /chat endpoint and expects
    the real Anthropic API to process it and create a chore in the database.
    
    NOTE: This test makes a REAL API call to Anthropic and will consume tokens.
    """
    # 1. Arrange
    user = authenticated_client.user
    user_input_message = "Por favor, añade 'Comprar pan' a la lista de tareas para mañana."
    
    # 2. Act
    response = authenticated_client.post("/chat", json={"message": user_input_message})
    
    # 3. Assert
    assert response.status_code == 200
    # Verificamos que la respuesta del agente sea la esperada
    assert "Ok, he añadido 'Comprar pan' a la lista de tareas." in response.json()["response"]

    # Verificar directamente en la base de datos de prueba que la tarea fue creada
    chore = db_session.query(models.Chore).filter(models.Chore.description == "Comprar pan").first()
    assert chore is not None
    assert chore.family_id == user.family_id
    # Nota: No verificamos la fecha exacta porque el LLM puede interpretarla de varias formas,
    # pero sí verificamos que la tarea existe, que es el objetivo principal.