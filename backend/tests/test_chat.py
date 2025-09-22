from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import date, timedelta

from app import crud, schemas, models
from app.conversation_states import ConversationState

def test_chat_out_of_scope(authenticated_client: TestClient, mocker):
    """Verifica que una pregunta fuera de contexto reciba la respuesta predefinida."""
    mocker.patch("app.llm_service._is_in_scope_intent", new_callable=AsyncMock, return_value=False)
    
    response = authenticated_client.post("/chat", json={"message": "¿Cuál es la capital de Chile?"})
    
    assert response.status_code == 200
    assert "Mi propósito es ayudarte con las tareas del hogar." in response.json()["response"]


def test_chat_query_pending_chores(authenticated_client: TestClient, db_session: Session):
    """Verifica que el chat devuelva la lista de tareas pendientes."""
    user = authenticated_client.user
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

def test_postpone_chore_conversation_flow(authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica (HU-8) el flujo de conversación de dos pasos para posponer una tarea.
    """
    # 1. Setup
    user = authenticated_client.user
    chore = crud.create_chore(db_session, schemas.ChoreCreate(description="Limpiar la cocina"), user.family_id)
    assert chore.due_date is None

    # Mockear el LLM
    mocker.patch(
        "app.agent_logic.llm_service.identify_chore_for_postponing",
        new_callable=AsyncMock,
        return_value=chore.id
    )

    # 2. Act - Paso 1
    response1 = authenticated_client.post("/chat", json={"message": "Hoy no puedo limpiar la cocina"})
    
    # 3. Assert - Paso 1
    assert response1.status_code == 200
    assert "No hay problema. La muevo para mañana?" in response1.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.AWAITING_POSTPONE_CONFIRMATION
    assert user.conversation_context['chore_to_postpone_id'] == chore.id

    # 4. Act - Paso 2
    response2 = authenticated_client.post("/chat", json={"message": "sí, por favor"})

    # 5. Assert - Paso 2
    assert response2.status_code == 200
    assert "¡Hecho! La he movido para mañana." in response2.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE
    assert user.conversation_context == {}

    db_session.refresh(chore)
    tomorrow = date.today() + timedelta(days=1)
    assert chore.due_date == tomorrow

def test_chat_layer_1_simple_commands(authenticated_client: TestClient):
    """
    Verifica (HT-12, AC 1) que la Capa 1 responde a comandos simples sin
    llamar a la BD o a la IA.
    """
    # Probar un saludo
    response_hola = authenticated_client.post("/chat", json={"message": "hola"})
    assert response_hola.status_code == 200
    assert "¡Hola," in response_hola.json()["response"]

    # Probar el comando de ayuda
    response_ayuda = authenticated_client.post("/chat", json={"message": "/ayuda"})
    assert response_ayuda.status_code == 200
    assert "Puedo ayudarte a gestionar las tareas" in response_ayuda.json()["response"]

def test_chat_query_family_members(authenticated_client: TestClient, db_session: Session):
    """
    Verifica (HU-10) que se pueda consultar la lista de miembros de la familia
    y que la respuesta contenga los nombres correctos.
    """
    # 1. Arrange
    user = authenticated_client.user
    new_member_data = schemas.MemberCreate(name="Alex")
    # --- LÍNEA CORREGIDA ---
    crud.create_family_member(db=db_session, members=[new_member_data], family_id=user.family_id, inviting_user=user)
    
    alex_user = db_session.query(models.User).filter(models.User.name == "Alex").first()
    alex_user.status = "active"
    db_session.commit()
    db_session.refresh(alex_user)

    # 2. Act
    response = authenticated_client.post("/chat", json={"message": "¿Quiénes son los miembros de la familia?"})
    
    # 3. Assert
    assert response.status_code == 200
    response_text = response.json()["response"]
    
    assert user.name in response_text
    assert "Alex" in response_text
    assert "Los miembros de tu familia son:" in response_text