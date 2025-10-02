# backend/tests/test_planning_flow.py

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import date, timedelta

from app import crud, models, schemas
from app.conversation_states import ConversationState

@pytest.fixture(scope="function", autouse=True)
def setup_recurrent_chores(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    db_session.query(models.Chore).filter(models.Chore.family_id == user.family_id).delete()
    
    crud.create_chore(db_session, schemas.ChoreCreate(description="Limpiar cocina", is_recurrent=True, recurrence_days=[0, 2, 4]), user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Sacar basura", is_recurrent=True, recurrence_days=[1, 3]), user.family_id)
    db_session.commit()
    yield

def test_planning_flow_starts_correctly(authenticated_client: TestClient, db_session: Session):
    response = authenticated_client.post("/chat", json={"message": "planificar semana"})
    
    assert response.status_code == 200
    data = response.json()
    assert "Empecemos con: **Limpiar cocina**. ¿Quieres repetirla esta semana?" in data["response"]
    assert data["reply_options"]["type"] == "buttons"
    
    user = authenticated_client.user
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.PLANNING_AWAITING_CHORE_RECURRENCE_CONFIRMATION

def test_planning_flow_skip_chore_and_advances(authenticated_client: TestClient, db_session: Session):
    authenticated_client.post("/chat", json={"message": "planificar semana"})
    response = authenticated_client.post("/chat", json={"message": "no"})
    
    assert response.status_code == 200
    data = response.json()
    assert "Siguiente tarea: **Sacar basura**. ¿Quieres repetirla esta semana?" in data["response"]
    
    user = authenticated_client.user
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.PLANNING_AWAITING_CHORE_RECURRENCE_CONFIRMATION
    assert len(user.conversation_context["planning_queue"]) == 1

def test_planning_flow_configure_chore_and_advances(authenticated_client: TestClient, db_session: Session, mocker):
    mocked_today = date(2025, 9, 22) # Lunes
    mocker.patch("app.agent_logic.date").today.return_value = mocked_today
    mocker.patch("app.crud.date").today.return_value = mocked_today

    authenticated_client.post("/chat", json={"message": "planificar semana"})
    response_yes = authenticated_client.post("/chat", json={"message": "yes"})
    assert "Perfecto. ¿Qué días quieres hacer la tarea 'Limpiar cocina'?" in response_yes.json()["response"]

    wednesday_index = 2
    saturday_index = 5
    response_days = authenticated_client.post("/chat", json={"message": f'{{\"selected_days\":[\"{wednesday_index}\",\"{saturday_index}\"]}}'})
    
    assert response_days.status_code == 200
    data = response_days.json()
    assert "Siguiente tarea: **Sacar basura**" in data["response"]

    start_of_week = mocked_today - timedelta(days=mocked_today.weekday())
    wednesday_date = start_of_week + timedelta(days=wednesday_index)
    saturday_date = start_of_week + timedelta(days=saturday_index)
    
    chore1 = db_session.query(models.Chore).filter_by(description="Limpiar cocina", due_date=wednesday_date).first()
    chore2 = db_session.query(models.Chore).filter_by(description="Limpiar cocina", due_date=saturday_date).first()
    assert chore1 is not None
    assert chore2 is not None

def test_planning_flow_completes_and_resets_state(authenticated_client: TestClient, db_session: Session):
    authenticated_client.post("/chat", json={"message": "planificar semana"})
    authenticated_client.post("/chat", json={"message": "no"})
    response = authenticated_client.post("/chat", json={"message": "no"})

    assert response.status_code == 200
    data = response.json()
    assert "¡Hemos terminado de configurar las tareas recurrentes para esta semana!" in data["response"]
    
    user = authenticated_client.user
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.IDLE
    assert not user.conversation_context.get("planning_queue")