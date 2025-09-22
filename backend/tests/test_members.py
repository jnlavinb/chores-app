# backend/tests/test_members.py

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app import crud, schemas, models, main

def test_remove_member_from_family_success(authenticated_client: TestClient, db_session: Session):
    """Prueba el caso de éxito: un usuario elimina a otro miembro de su propia familia."""
    user_a = authenticated_client.user
    user_b_schema = schemas.MemberCreate(name="User B", email="userb@example.com")
    created_users = crud.create_family_member(db_session, [user_b_schema], user_a.family_id, inviting_user=user_a)
    user_b = created_users[0]

    response = authenticated_client.delete(f"/members/{user_b.id}")

    assert response.status_code == 204
    db_session.refresh(user_b)
    # --- ASEVERACIÓN CORREGIDA ---
    # Verificamos que el estado del usuario ahora es 'inactive', que es la lógica de negocio correcta.
    assert user_b.status == 'inactive'

def test_remove_member_from_different_family_fails(authenticated_client: TestClient, db_session: Session):
    """Prueba que un usuario no puede eliminar a un miembro de otra familia."""
    # Crear una segunda familia y usuario
    user_c_schema = schemas.UserCreate(name="User C", email="userc@example.com", password="password")
    user_c = crud.create_user(db_session, user_c_schema)
    
    response = authenticated_client.delete(f"/members/{user_c.id}")
    
    assert response.status_code == 403

def test_remove_self_fails(authenticated_client: TestClient):
    """Prueba que un usuario no puede eliminarse a sí mismo."""
    user_a = authenticated_client.user
    response = authenticated_client.delete(f"/members/{user_a.id}")
    assert response.status_code == 400