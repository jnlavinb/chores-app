# backend/tests/test_planning_flow.py

from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import crud, models, schemas, main
from app.conversation_states import ConversationState

@patch("app.agent_logic._present_next_planning_chore", return_value=schemas.ChatResponse(response="OK"))
def test_start_planning_flow_as_admin(mock_present_chore, authenticated_client: TestClient, db_session: Session):
    # Arrange
    user = authenticated_client.user
    # Crear una tarea recurrente para que el flujo pueda iniciar
    crud.create_chore(db_session, schemas.ChoreCreate(description="Test Recurrent", is_recurrent=True), user.family_id)

    # Act
    response = authenticated_client.post("/chat", json={"message": "planificar semana"})
    
    # Assert
    assert response.status_code == 200
    mock_present_chore.assert_called_once()

def test_start_planning_flow_as_non_admin(authenticated_client: TestClient, db_session: Session):
    # Arrange
    # El usuario de la fixture es el admin
    admin_user = authenticated_client.user
    
    # Creamos un segundo usuario en la misma familia
    non_admin_user_data = schemas.UserCreate(name="Non Admin", email="nonadmin@test.com", password="password")
    # Usamos create_user, que le crea su propia familia temporalmente
    crud.create_user(db=db_session, user=non_admin_user_data)
    non_admin_user = db_session.query(models.User).filter(models.User.email == "nonadmin@test.com").first()
    # Lo movemos a la familia del admin
    non_admin_user.family_id = admin_user.family_id
    db_session.commit()
    
    # Creamos un cliente de test nuevo para el usuario no-admin
    client = TestClient(main.app) 
    client.post("/token", data={"username": "nonadmin@test.com", "password": "password"})
    
    # Sobrescribimos la dependencia para que get_current_user devuelva el no-admin
    main.app.dependency_overrides[main.get_current_user] = lambda: non_admin_user

    # Act
    response = client.post("/chat", json={"message": "planificar semana"})
    
    # Assert
    assert response.status_code == 200
    assert "Solo el administrador" in response.json()["response"]

    # Limpieza
    main.app.dependency_overrides = {}