# backend/tests/test_email.py

from unittest.mock import MagicMock
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app import crud, schemas, models

def test_send_invitation_email_on_create_family_member(db_session: Session, authenticated_client: TestClient, mocker):
    """
    Verifica (AC 5) que al crear un miembro de la familia con email,
    se llama a la utilidad de envío de correos con los parámetros correctos.
    """
    # 1. Arrange
    # Mockear la función de envío de correos para que no se ejecute realmente.
    mock_send_email = mocker.patch("app.email_utils.send_invitation_email")
    
    inviting_user = authenticated_client.user
    family = crud.get_family(db_session, inviting_user.family_id)
    
    new_member_data = schemas.MemberCreate(name="John Doe", email="john.doe@example.com")

    # 2. Act
    # Llamamos a la función que queremos probar.
    crud.create_family_member(
        db=db_session, 
        members=[new_member_data], 
        family_id=inviting_user.family_id,
        inviting_user=inviting_user
    )

    # 3. Assert
    # Verificamos que nuestro mock fue llamado exactamente una vez.
    mock_send_email.assert_called_once()

    # Verificamos que fue llamado con los argumentos correctos.
    mock_send_email.assert_called_with(
        member_email="john.doe@example.com",
        family_name=family.name,
        inviting_user_name=inviting_user.name
    )

def test_no_email_sent_for_member_without_email(db_session: Session, authenticated_client: TestClient, mocker):
    """
    Verifica que no se intente enviar un correo si el miembro no tiene un email (es un placeholder).
    """
    # 1. Arrange
    mock_send_email = mocker.patch("app.email_utils.send_invitation_email")
    inviting_user = authenticated_client.user
    
    # Creamos un miembro sin email
    new_member_data = schemas.MemberCreate(name="Placeholder User")

    # 2. Act
    crud.create_family_member(
        db=db_session, 
        members=[new_member_data], 
        family_id=inviting_user.family_id,
        inviting_user=inviting_user
    )

    # 3. Assert
    # Verificamos que la función de envío de correo NO fue llamada.
    mock_send_email.assert_not_called()