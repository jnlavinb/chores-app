# backend/tests/test_planning.py

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import date, timedelta

from app.main import get_current_user
from app import crud, models, schemas
from app.conversation_states import ConversationState

def test_planning_does_not_trigger_for_non_admin(authenticated_client: TestClient, db_session: Session):
    admin_user = authenticated_client.user
    crud.create_chore(db_session, schemas.ChoreCreate(description="Test Recurrent", is_recurrent=True, recurrence_days=[0]), admin_user.family_id)
    
    other_user = models.User(name="Member", email="member@test.com", hashed_password="pw", family_id=admin_user.family_id, status="active", onboarding_step="completed")
    db_session.add(other_user)
    db_session.commit()

    authenticated_client.app.dependency_overrides[get_current_user] = lambda: other_user
    
    response = authenticated_client.post("/chat", json={"message": "planificar semana"})

    assert response.status_code == 200
    assert "Solo el administrador de la familia puede iniciar la planificación semanal." in response.json()["response"]
    db_session.refresh(other_user)
    assert other_user.conversation_state == ConversationState.IDLE

def test_planning_does_not_trigger_without_recurrent_chores(authenticated_client: TestClient, db_session: Session):
    response = authenticated_client.post("/chat", json={"message": "planificar semana"})
    
    assert response.status_code == 200
    assert "No hay tareas recurrentes configuradas" in response.json()["response"]
    db_session.refresh(authenticated_client.user)
    assert authenticated_client.user.conversation_state == ConversationState.IDLE

def test_create_weekly_chores_from_templates_works(authenticated_client: TestClient, db_session: Session, mocker):
    mocked_today = date(2025, 9, 22) # Lunes
    mocker.patch("app.crud.date").today.return_value = mocked_today
    user = authenticated_client.user
    
    crud.create_chore(db_session, schemas.ChoreCreate(description="Lunes", is_recurrent=True, recurrence_days=[0]), user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Miércoles", is_recurrent=True, recurrence_days=[2]), user.family_id)
    db_session.commit()
    
    crud.create_weekly_chores_from_templates(db=db_session, family_id=user.family_id)
    
    chores = db_session.query(models.Chore).filter_by(is_recurrent=False).all()
    
    assert len(chores) == 2
    assert chores[0].due_date == mocked_today
    assert chores[1].due_date == mocked_today + timedelta(days=2)

def test_create_weekly_chores_is_idempotent(authenticated_client: TestClient, db_session: Session, mocker):
    mocked_today = date(2025, 9, 24) # Miércoles
    mocker.patch("app.crud.date").today.return_value = mocked_today
    user = authenticated_client.user

    crud.create_chore(db_session, schemas.ChoreCreate(description="Lunes", is_recurrent=True, recurrence_days=[0]), user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Viernes", is_recurrent=True, recurrence_days=[4]), user.family_id)
    db_session.commit()

    crud.create_weekly_chores_from_templates(db=db_session, family_id=user.family_id)
    assert db_session.query(models.Chore).filter_by(is_recurrent=False).count() == 1
    
    crud.create_weekly_chores_from_templates(db=db_session, family_id=user.family_id)
    assert db_session.query(models.Chore).filter_by(is_recurrent=False).count() == 1