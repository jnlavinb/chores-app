# backend/tests/test_chat.py

from unittest.mock import patch, MagicMock
from app import agent_logic, crud, schemas, models

def test_chat_out_of_scope(authenticated_client):
    """Verifica que una pregunta fuera de contexto reciba la respuesta predefinida."""
    response = authenticated_client.post("/chat", json={"message": "¿Cuál es la capital de Chile?"})
    assert response.status_code == 200
    assert response.json()["response"] == agent_logic.OUT_OF_SCOPE_REPLY

def test_chat_query_pending_chores(authenticated_client, db_session):
    """Verifica que el chat devuelva la lista de tareas pendientes."""
    user = authenticated_client.user
    # Crear tareas de prueba
    crud.create_chore(db_session, schemas.ChoreCreate(description="Pasear al perro"), family_id=user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Comprar leche"), family_id=user.family_id)
    
    response = authenticated_client.post("/chat", json={"message": "¿qué falta por hacer?"})
    assert response.status_code == 200
    reply = response.json()["response"]
    assert "Pasear al perro" in reply
    assert "Comprar leche" in reply

def test_chat_complete_chore(authenticated_client, db_session):
    """Verifica que se pueda completar una tarea desde el chat."""
    user = authenticated_client.user
    chore_desc = "Lavar los platos"
    chore = crud.create_chore(db_session, schemas.ChoreCreate(description=chore_desc), family_id=user.family_id)
    assert chore.status == "pending"

    response = authenticated_client.post("/chat", json={"message": "Listo, ya terminé de lavar los platos"})
    assert response.status_code == 200
    
    expected_reply = f"¡Genial! Ya he marcado '{chore_desc}' como completada."
    assert response.json()["response"] == expected_reply

    db_session.refresh(chore)
    assert chore.status == "completed"

# --- NUEVO TEST DE INTEGRACIÓN CON LLM MOCKEADO ---
@patch("app.agent_logic.llm_service.process_user_message_for_chore")
def test_chat_add_chore_via_llm(mock_llm_process_message: MagicMock, authenticated_client, db_session):
    """
    Verifica que una petición compleja para añadir tarea llame al LLM mockeado
    y cree la tarea correspondiente en la base de datos.
    """
    # 1. Arrange: Configurar el mock del LLM y el usuario
    user = authenticated_client.user
    mock_llm_response = {
        "description": "arreglar el grifo que gotea",
        "due_date": "2025-09-08"
    }
    mock_llm_process_message.return_value = mock_llm_response
    
    user_input_message = "Añade a la lista de tareas arreglar el grifo que gotea para el fin de semana"

    # 2. Act: Realizar la llamada al endpoint de chat
    response = authenticated_client.post("/chat", json={"message": user_input_message})

    # 3. Assert: Verificar los resultados
    assert response.status_code == 200
    assert "Ok, he añadido 'arreglar el grifo que gotea' a la lista de tareas." in response.json()["response"]

    # Verificar que el servicio del LLM fue llamado una vez con el mensaje del usuario
    mock_llm_process_message.assert_called_once_with(user_input_message)

    # Verificar que la tarea se creó correctamente en la base de datos
    chore = db_session.query(models.Chore).filter(models.Chore.description == mock_llm_response["description"]).first()
    assert chore is not None
    assert chore.family_id == user.family_id
    assert str(chore.due_date) == mock_llm_response["due_date"]