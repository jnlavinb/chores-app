# backend/tests/test_chat_logic.py

import json
from app.chat_logic import process_message
from app import crud

def test_invite_member_multi_step_conversation(db_session, test_user):
    """
    Verifica el flujo completo de una conversación de varios pasos para invitar a un miembro.
    """
    # --- Paso 1: El usuario inicia la invitación con solo el nombre ---
    reply1 = process_message(
        message="invita a Bob",
        current_user=test_user,
        db=db_session
    )

    # Verificar la respuesta del agente
    assert "cuál es el email de Bob" in reply1

    # Verificar que el estado de la conversación del usuario se actualizó correctamente
    db_session.refresh(test_user) # Recargar el estado del usuario desde la BD
    assert test_user.conversation_state == 'awaiting_email_for_invite'
    
    context = json.loads(test_user.conversation_context)
    
    # --- FIX: Verificar contra el nombre con mayúscula, que es el comportamiento real ---
    assert context['invitee_name'] == "Bob"

    # --- Paso 2: El usuario proporciona el email ---
    reply2 = process_message(
        message="bob@example.com",
        current_user=test_user,
        db=db_session
    )

    # Verificar la respuesta final del agente
    assert "He enviado una invitación a Bob" in reply2

    # Verificar que el estado de la conversación se ha limpiado
    db_session.refresh(test_user)
    assert test_user.conversation_state is None
    assert test_user.conversation_context is None

    # Verificar que el nuevo miembro fue creado en la base de datos
    new_member = crud.get_user_by_email(db_session, "bob@example.com")
    assert new_member is not None
    assert new_member.name == "Bob"
    assert new_member.family_id == test_user.family_id