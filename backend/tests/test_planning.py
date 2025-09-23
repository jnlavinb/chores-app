# backend/tests/test_planning.py

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import date, timedelta

from app.main import get_current_user
from app import crud, models, schemas
from app.conversation_states import ConversationState

def test_planning_does_not_trigger_for_non_admin(authenticated_client: TestClient, db_session: Session):
    admin_user = authenticated_client.user
    crud.create_chore(db_session, schemas.ChoreCreate(description="Test Recurrent", is_recurrent=True, recurrence_day_of_week=0), admin_user.family_id)
    
    other_user = models.User(name="Member", email="member@test.com", hashed_password="pw", family_id=admin_user.family_id, status="active", onboarding_step="completed")
    db_session.add(other_user)
    db_session.commit()

    authenticated_client.app.dependency_overrides[get_current_user] = lambda: other_user
    
    response = authenticated_client.post("/chat", json={"message": ""})

    assert response.status_code == 200
    assert "vamos a planificar" not in response.json()["response"]
    db_session.refresh(other_user)
    assert other_user.conversation_state == ConversationState.IDLE

def test_planning_does_not_trigger_without_recurrent_chores(authenticated_client: TestClient, db_session: Session):
    response = authenticated_client.post("/chat", json={"message": ""})
    
    assert response.status_code == 200
    assert "vamos a planificar" not in response.json()["response"]
    db_session.refresh(authenticated_client.user)
    assert authenticated_client.user.conversation_state == ConversationState.IDLE

def test_planning_triggers_for_admin_with_recurrent_chores(authenticated_client: TestClient, db_session: Session):
    user = authenticated_client.user
    crud.create_chore(db_session, schemas.ChoreCreate(description="Sacar la basura", is_recurrent=True, recurrence_day_of_week=0), user.family_id)

    response = authenticated_client.post("/chat", json={"message": ""})
    
    assert response.status_code == 200
    assert "vamos a planificar" in response.json()["response"]
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.PLANNING_AWAITING_TASK_ASSIGNMENT

# --- TESTS CORREGIDOS ---

def test_create_weekly_chores_from_templates_works(authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica que la función de CRUD crea correctamente las tareas
    para los días futuros de la semana.
    """
    # Congelamos el tiempo a un LUNES para que el test sea determinista
    mocked_today = date(2025, 9, 22) # Esto es un lunes
    mocker.patch("app.crud.date").today.return_value = mocked_today
    
    user = authenticated_client.user
    
    crud.create_chore(db_session, schemas.ChoreCreate(description="Lunes", is_recurrent=True, recurrence_day_of_week=0), user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Miércoles", is_recurrent=True, recurrence_day_of_week=2), user.family_id)
    crud.create_weekly_chores_from_templates(db=db_session, family_id=user.family_id)
    
    chores = db_session.query(models.Chore).filter_by(is_recurrent=False).all()
    
    # Como es lunes, ambas tareas (lunes y miércoles) deben crearse.
    assert len(chores) == 2
    assert chores[0].due_date == mocked_today
    assert chores[1].due_date == mocked_today + timedelta(days=2)

def test_create_weekly_chores_is_idempotent(authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica que llamar la función varias veces no crea duplicados.
    """
    # Congelamos el tiempo a un MIÉRCOLES.
    mocked_today = date(2025, 9, 24) # Esto es un miércoles
    mocker.patch("app.crud.date").today.return_value = mocked_today
    
    user = authenticated_client.user
    # Creamos plantillas para Lunes y Viernes
    crud.create_chore(db_session, schemas.ChoreCreate(description="Lunes", is_recurrent=True, recurrence_day_of_week=0), user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Viernes", is_recurrent=True, recurrence_day_of_week=4), user.family_id)
    
    # Primera llamada
    crud.create_weekly_chores_from_templates(db=db_session, family_id=user.family_id)
    # Solo debe crear la tarea del viernes, porque el lunes ya pasó.
    assert db_session.query(models.Chore).filter_by(is_recurrent=False).count() == 1
    
    # Segunda llamada
    crud.create_weekly_chores_from_templates(db=db_session, family_id=user.family_id)
    # El número de tareas no debe cambiar.
    assert db_session.query(models.Chore).filter_by(is_recurrent=False).count() == 1