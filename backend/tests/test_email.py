# backend/tests/test_email.py

from unittest.mock import MagicMock
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from app import crud, schemas

def test_send_invitation_email_on_create_family_member(db_session: Session, authenticated_client: TestClient, mocker: MagicMock):
    """
    Verifica (AC 5) que al crear un miembro de la familia con email,
    se llama a la utilidad de envío de correos con los parámetros correctos.
    """
    # 1. Arrange
    mock_send_email = mocker.patch("app.email_utils.send_invitation_email")
    
    inviting_user = authenticated_client.user
    family = crud.get_family(db_session, inviting_user.family_id)
    
    new_member_data = schemas.MemberCreate(name="John Doe", email="john.doe@example.com")

    # 2. Act
    crud.create_family_member(
        db=db_session,
        members=[new_member_data],
        family_id=inviting_user.family_id,
        inviting_user=inviting_user
    )

    # 3. Assert
    mock_send_email.assert_called_once()

    # --- BLOQUE CORREGIDO ---
    # La aserción ahora coincide con la firma estandarizada.
    mock_send_email.assert_called_with(
        member_email="john.doe@example.com",
        family_name=family.name,
        inviting_user_name=inviting_user.name
    )

def test_no_email_sent_for_member_without_email(db_session: Session, authenticated_client: TestClient, mocker: MagicMock):
    """
    Verifica que no se intente enviar un correo si el nuevo miembro no tiene un email.
    """
    mock_send_email = mocker.patch("app.email_utils.send_invitation_email")
    inviting_user = authenticated_client.user
    new_member_data = schemas.MemberCreate(name="Jane Doe", email=None) # Sin email

    crud.create_family_member(
        db=db_session,
        members=[new_member_data],
        family_id=inviting_user.family_id,
        inviting_user=inviting_user
    )

    mock_send_email.assert_not_called()