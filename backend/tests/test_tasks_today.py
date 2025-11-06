# backend/tests/test_tasks_today.py

import pytest
from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app import models
from app.date_utils import get_chile_date

def test_get_tasks_today_requires_authentication(db_session: Session):
    """
    Verifica que el endpoint /users/me/tasks/today requiere autenticación.
    """
    from app.main import app
    client = TestClient(app)
    
    response = client.get("/users/me/tasks/today")
    assert response.status_code == 401
    assert "Could not validate credentials" in response.json()["detail"]


def test_get_tasks_today_returns_empty_list_when_no_tasks(
    authenticated_client: TestClient
):
    """
    Verifica que el endpoint devuelve una lista vacía cuando el usuario no tiene tareas para hoy.
    """
    response = authenticated_client.get("/users/me/tasks/today")
    assert response.status_code == 200
    assert response.json() == []


def test_get_tasks_today_returns_only_today_tasks(
    authenticated_client: TestClient,
    db_session: Session
):
    """
    Verifica que el endpoint devuelve solo tareas con due_date == hoy,
    no de ayer ni de mañana.
    """
    user = authenticated_client.user
    today = get_chile_date()  # Usar la misma función que el endpoint
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    
    # Crear tarea de ayer
    task_yesterday = models.Chore(
        description="Tarea de ayer",
        due_date=yesterday,
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=False
    )
    
    # Crear tarea de hoy
    task_today = models.Chore(
        description="Tarea de hoy",
        due_date=today,
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=False
    )
    
    # Crear tarea de mañana
    task_tomorrow = models.Chore(
        description="Tarea de mañana",
        due_date=tomorrow,
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=False
    )
    
    db_session.add_all([task_yesterday, task_today, task_tomorrow])
    db_session.commit()
    
    response = authenticated_client.get("/users/me/tasks/today")
    tasks = response.json()
    
    assert response.status_code == 200
    assert len(tasks) == 1
    assert tasks[0]["description"] == "Tarea de hoy"
    assert tasks[0]["due_date"] == str(today)


def test_get_tasks_today_returns_only_user_tasks(
    authenticated_client: TestClient,
    db_session: Session
):
    """
    Verifica que el endpoint devuelve solo tareas del usuario autenticado,
    no de otros usuarios.
    """
    user = authenticated_client.user
    today = get_chile_date()  # Usar la misma función que el endpoint
    
    # Crear otro usuario en la misma familia
    other_user = models.User(
        name="Otro Usuario",
        email="otro@example.com",
        hashed_password="hash",
        family_id=user.family_id,
        status="active"
    )
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)
    
    # Crear tarea del usuario autenticado
    task_mine = models.Chore(
        description="Mi tarea",
        due_date=today,
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=False
    )
    
    # Crear tarea del otro usuario
    task_other = models.Chore(
        description="Tarea del otro",
        due_date=today,
        assignee_id=other_user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=False
    )
    
    db_session.add_all([task_mine, task_other])
    db_session.commit()
    
    response = authenticated_client.get("/users/me/tasks/today")
    tasks = response.json()
    
    assert response.status_code == 200
    assert len(tasks) == 1
    assert tasks[0]["description"] == "Mi tarea"
    assert tasks[0]["assignee_id"] == user.id


def test_get_tasks_today_includes_recurrent_tasks(
    authenticated_client: TestClient,
    db_session: Session
):
    """
    Verifica que el endpoint incluye tareas recurrentes que tocan el día actual
    según recurrence_days.
    """
    user = authenticated_client.user
    today = get_chile_date()  # Usar la misma función que el endpoint
    today_weekday = today.weekday()  # 0=Lunes, ..., 6=Domingo
    
    # Crear tarea recurrente que toca hoy
    task_recurrent_today = models.Chore(
        description="Tarea recurrente de hoy",
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=True,
        recurrence_days=[today_weekday]  # Solo hoy
    )
    
    # Crear tarea recurrente que NO toca hoy
    other_weekday = (today_weekday + 1) % 7
    task_recurrent_other = models.Chore(
        description="Tarea recurrente de otro día",
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=True,
        recurrence_days=[other_weekday]  # Otro día
    )
    
    db_session.add_all([task_recurrent_today, task_recurrent_other])
    db_session.commit()
    
    response = authenticated_client.get("/users/me/tasks/today")
    tasks = response.json()
    
    assert response.status_code == 200
    assert len(tasks) == 1
    assert tasks[0]["description"] == "Tarea recurrente de hoy"
    assert tasks[0]["is_recurrent"] is True


def test_get_tasks_today_includes_completed_tasks(
    authenticated_client: TestClient,
    db_session: Session
):
    """
    Verifica que el endpoint incluye tanto tareas pendientes como completadas.
    """
    user = authenticated_client.user
    today = get_chile_date()  # Usar la misma función que el endpoint
    
    # Crear tarea pendiente
    task_pending = models.Chore(
        description="Tarea pendiente",
        due_date=today,
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=False
    )
    
    # Crear tarea completada
    task_completed = models.Chore(
        description="Tarea completada",
        due_date=today,
        assignee_id=user.id,
        family_id=user.family_id,
        status="completed",
        is_recurrent=False
    )
    
    db_session.add_all([task_pending, task_completed])
    db_session.commit()
    
    response = authenticated_client.get("/users/me/tasks/today")
    tasks = response.json()
    
    assert response.status_code == 200
    assert len(tasks) == 2
    
    # Verificar que ambas tareas están presentes
    descriptions = [task["description"] for task in tasks]
    assert "Tarea pendiente" in descriptions
    assert "Tarea completada" in descriptions


def test_get_tasks_today_orders_by_status_then_created_at(
    authenticated_client: TestClient,
    db_session: Session
):
    """
    Verifica que las tareas se ordenan primero por status (pending antes que completed).
    El orden dentro del mismo status no está garantizado cuando los timestamps son idénticos.
    """
    user = authenticated_client.user
    today = get_chile_date()  # Usar la misma función que el endpoint
    
    # Crear tareas con diferentes status
    task_completed = models.Chore(
        description="Completada",
        due_date=today,
        assignee_id=user.id,
        family_id=user.family_id,
        status="completed",
        is_recurrent=False
    )
    
    task_pending_1 = models.Chore(
        description="Pendiente 1",
        due_date=today,
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=False
    )
    
    task_pending_2 = models.Chore(
        description="Pendiente 2",
        due_date=today,
        assignee_id=user.id,
        family_id=user.family_id,
        status="pending",
        is_recurrent=False
    )
    
    db_session.add_all([task_completed, task_pending_1, task_pending_2])
    db_session.commit()
    
    response = authenticated_client.get("/users/me/tasks/today")
    tasks = response.json()
    
    assert response.status_code == 200
    assert len(tasks) == 3
    
    # Verificar que las tareas pending están primero
    assert tasks[0]["status"] == "pending"
    assert tasks[1]["status"] == "pending"
    assert tasks[2]["status"] == "completed"
    
    # Verificar que ambas tareas pendientes están presentes
    pending_descriptions = {tasks[0]["description"], tasks[1]["description"]}
    assert "Pendiente 1" in pending_descriptions
    assert "Pendiente 2" in pending_descriptions
    assert tasks[2]["description"] == "Completada"
