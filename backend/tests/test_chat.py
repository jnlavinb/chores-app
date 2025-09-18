from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from unittest.mock import patch, MagicMock, AsyncMock # <-- LÍNEA CORREGIDA
from datetime import date

from app import crud, schemas, models

def test_chat_out_of_scope(authenticated_client: TestClient, mocker):
    """Verifica que una pregunta fuera de contexto reciba la respuesta predefinida."""
    mocker.patch("app.llm_service._is_in_scope_intent", new_callable=AsyncMock, return_value=False)
    
    response = authenticated_client.post("/chat", json={"message": "¿Cuál es la capital de Chile?"})
    
    assert response.status_code == 200
    assert "Mi propósito es ayudarte con las tareas del hogar." in response.json()["response"]


def test_chat_query_pending_chores(authenticated_client: TestClient, db_session: Session):
    """Verifica que el chat devuelva la lista de tareas pendientes."""
    user = authenticated_client.user
    # Crear tareas de prueba
    crud.create_chore(db_session, schemas.ChoreCreate(description="Pasear al perro"), family_id=user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Comprar leche"), family_id=user.family_id)
    
    response = authenticated_client.post("/chat", json={"message": "¿qué falta por hacer?"})
    
    assert response.status_code == 200
    response_text = response.json()["response"]
    assert "Pasear al perro" in response_text
    assert "Comprar leche" in response_text

def test_chat_complete_chore(authenticated_client: TestClient, db_session: Session):
    """Verifica que se pueda completar una tarea desde el chat."""
    user = authenticated_client.user
    chore_desc = "Lavar los platos"
    chore = crud.create_chore(db_session, schemas.ChoreCreate(description=chore_desc), family_id=user.family_id)
    assert chore.status == "pending"

    response = authenticated_client.post("/chat", json={"message": "Listo, ya terminé de lavar los platos"})

    assert response.status_code == 200
    db_session.refresh(chore)
    assert chore.status == "completed"
    assert f"'{chore_desc}' como completada" in response.json()["response"]


@patch("app.llm_service.process_user_message_for_chore", new_callable=AsyncMock)
def test_chat_add_chore_via_llm(mock_llm_process_message: MagicMock, authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica que una petición compleja para añadir tarea llame al LLM mockeado
    y cree la tarea correspondiente en la base de datos.
    """
    user = authenticated_client.user
    mock_llm_response = {
        "description": "arreglar el grifo que gotea",
        "due_date": "2025-09-20"
    }
    mock_llm_process_message.return_value = mock_llm_response
    mocker.patch("app.llm_service._is_in_scope_intent", new_callable=AsyncMock, return_value=True)

    user_input_message = "Añade a la lista de tareas arreglar el grifo que gotea para el fin de semana"
    
    response = authenticated_client.post("/chat", json={"message": user_input_message})

    assert response.status_code == 200
    assert "Ok, he añadido 'arreglar el grifo que gotea' a la lista de tareas." in response.json()["response"]
    
    chores = db_session.query(models.Chore).filter(models.Chore.family_id == user.family_id).all()
    assert len(chores) > 0
    new_chore = chores[-1]
    assert new_chore.description == "arreglar el grifo que gotea"
    assert new_chore.due_date == date(2025, 9, 20)
