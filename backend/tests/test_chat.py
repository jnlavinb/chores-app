# backend/tests/test_chat.py
from app import agent_logic, crud, schemas

def test_chat_out_of_scope(authenticated_client):
    """Verifica que una pregunta fuera de contexto reciba la respuesta predefinida."""
    response = authenticated_client.post("/chat", json={"message": "¿Cuál es la capital de Chile?"})
    assert response.status_code == 200
    assert response.json()["reply"] == agent_logic.OUT_OF_SCOPE_REPLY

def test_chat_in_scope(authenticated_client):
    """Verifica que una petición sobre tareas no devuelva la respuesta de rechazo."""
    in_scope_message = "añade a la lista comprar pan"
    response = authenticated_client.post("/chat", json={"message": in_scope_message})
    assert response.status_code == 200
    assert response.json()["reply"] != agent_logic.OUT_OF_SCOPE_REPLY

def test_chat_query_pending_chores(authenticated_client, db_session):
    """Verifica que el chat devuelva la lista de tareas pendientes."""
    user = authenticated_client.user
    # Crear tareas de prueba
    crud.create_chore(db_session, schemas.ChoreCreate(description="Pasear al perro"), family_id=user.family_id)
    crud.create_chore(db_session, schemas.ChoreCreate(description="Comprar leche"), family_id=user.family_id)
    
    response = authenticated_client.post("/chat", json={"message": "¿qué falta por hacer?"})
    assert response.status_code == 200
    reply = response.json()["reply"]
    assert "Pasear al perro" in reply
    assert "Comprar leche" in reply

def test_chat_complete_chore(authenticated_client, db_session):
    """Verifica que se pueda completar una tarea desde el chat."""
    user = authenticated_client.user
    chore_desc = "Lavar los platos"
    chore = crud.create_chore(db_session, schemas.ChoreCreate(description=chore_desc), family_id=user.family_id)
    assert chore.status == "pending"

    response = authenticated_client.post("/chat", json={"message": "Listo, ya terminé de lavar los platos"})
    assert response.status_code == 200
    
    expected_reply = f"¡Genial! Ya he marcado '{chore_desc}' como completada."
    assert response.json()["reply"] == expected_reply

    db_session.refresh(chore)
    assert chore.status == "completed"