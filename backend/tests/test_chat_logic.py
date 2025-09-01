# backend/tests/test_chat_logic.py

import json
from app.chat_logic import process_message, get_initial_message
from app import crud, models

# --- Test para la lógica de Onboarding ---

def test_onboarding_flow_multi_person(db_session, new_user_fixture):
    """Verifica el flujo de onboarding de 2 pasos para una familia nueva."""
    # 1. El agente debe iniciar el onboarding
    initial_reply = get_initial_message(db=db_session, current_user=new_user_fixture)
    assert "describir brevemente tu casa" in initial_reply
    db_session.refresh(new_user_fixture)
    assert new_user_fixture.conversation_state == 'awaiting_description'

    # 2. El usuario proporciona la descripción
    reply_after_desc = process_message(
        message="Un apartamento de 2 habitaciones",
        current_user=new_user_fixture,
        db=db_session
    )
    # --- FIX: Actualizamos la aserción para que coincida con el nuevo prompt ---
    assert "¿hay otros miembros en tu familia además de ti?" in reply_after_desc
    db_session.refresh(new_user_fixture)
    assert new_user_fixture.conversation_state == 'awaiting_members'
    assert new_user_fixture.family.description == "Un apartamento de 2 habitaciones"

    # 3. El usuario añade miembros
    reply_after_members = process_message(
        message="Ana, Pedro",
        current_user=new_user_fixture,
        db=db_session
    )
    assert "He añadido a todos" in reply_after_members
    db_session.refresh(new_user_fixture)
    assert new_user_fixture.conversation_state is None # El onboarding ha terminado

    # Verificar que los miembros se crearon
    family_members = db_session.query(models.User).filter(models.User.family_id == new_user_fixture.family_id).all()
    assert len(family_members) == 3 # El usuario original + 2 nuevos
    member_names = {u.name for u in family_members}
    assert "Ana" in member_names
    assert "Pedro" in member_names

def test_onboarding_flow_single_person(db_session, new_user_fixture):
    """Verifica que el onboarding maneja correctamente el caso de un solo miembro."""
    get_initial_message(db=db_session, current_user=new_user_fixture)
    process_message(message="Mi casa", current_user=new_user_fixture, db=db_session)
    
    final_reply = process_message(message="solo yo", current_user=new_user_fixture, db=db_session)

    assert "¡Entendido! Todo listo para empezar" in final_reply
    db_session.refresh(new_user_fixture)
    assert new_user_fixture.conversation_state is None

# --- Tests para Intenciones de Chat Existentes ---

def test_add_chore_intent(db_session, test_user):
    """Verifica que la intención 'añade una tarea' funciona."""
    reply = process_message(message="Añade comprar leche", current_user=test_user, db=db_session)
    assert 'Ok, he añadido "comprar leche" a la lista' in reply
    
    chores = crud.get_chores_by_family(db=db_session, family_id=test_user.family_id)
    assert len(chores) == 1
    assert chores[0].description == "comprar leche"

def test_invite_member_multi_step_conversation(db_session, test_user):
    """Verifica el flujo completo de una conversación de varios pasos para invitar a un miembro."""
    reply1 = process_message(message="invita a Bob", current_user=test_user, db=db_session)
    assert "cuál es el email de Bob" in reply1
    db_session.refresh(test_user)
    assert test_user.conversation_state == 'awaiting_email_for_invite'
    context = json.loads(test_user.conversation_context)
    assert context['invitee_name'] == "Bob"

    reply2 = process_message(message="bob@example.com", current_user=test_user, db=db_session)
    assert "He enviado una invitación a Bob" in reply2
    db_session.refresh(test_user)
    assert test_user.conversation_state is None
    new_member = crud.get_user_by_email(db_session, "bob@example.com")
    assert new_member is not None