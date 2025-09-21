# backend/tests/test_e2e_chat.py

import pytest
from sqlalchemy.orm import Session
from unittest.mock import AsyncMock
from datetime import date

from app import models

# Las fixtures `authenticated_client` y `db_session` se importan automáticamente desde conftest.py

# El marcador @pytest.mark.e2e ha sido eliminado.
def test_chat_add_chore_with_mocked_llm(authenticated_client, db_session: Session, mocker):
    """
    Test de Integración: Verifica que una petición de usuario para añadir una tarea
    es procesada correctamente por la lógica del agente y crea una tarea en la BBDD,
    utilizando un LLM mockeado.
    """
    # 1. Arrange (Preparación)
    user = authenticated_client.user
    user_input_message = "Por favor, añade 'Comprar pan' a la lista de tareas para mañana."
    
    # Mockeamos la respuesta del LLM para que devuelva datos predecibles.
    # Usamos AsyncMock porque la función original es asíncrona.
    mocked_llm_response = {
        "description": "Comprar pan",
        "due_date": "2025-09-21"  # Usamos una fecha fija para el test
    }
    
    # Mockeamos el "Gatekeeper" para asegurar que la intención se considera "IN_SCOPE"
    mocker.patch(
        "app.llm_service._is_in_scope_intent",
        new_callable=AsyncMock,
        return_value=True
    )
    
    # Mockeamos la función principal de procesamiento del LLM
    mocker.patch(
        "app.llm_service.process_user_message_for_chore",
        new_callable=AsyncMock,
        return_value=mocked_llm_response
    )

    # 2. Act (Acción)
    # El endpoint /chat internamente llamará a los servicios que hemos mockeado.
    response = authenticated_client.post("/chat", json={"message": user_input_message})
    
    # 3. Assert (Verificación)
    assert response.status_code == 200
    # La respuesta del agente debe reflejar el éxito de la operación
    assert "Ok, he añadido 'Comprar pan' a la lista de tareas." in response.json()["response"]

    # Verificamos directamente en la base de datos de prueba que la tarea fue creada
    # con los datos que proveyó nuestro mock.
    chore = db_session.query(models.Chore).filter(models.Chore.description == "Comprar pan").first()
    assert chore is not None
    assert chore.family_id == user.family_id
    assert chore.due_date == date(2025, 9, 21)