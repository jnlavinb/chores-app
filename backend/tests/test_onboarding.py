# backend/tests/test_onboarding.py

from unittest.mock import patch
from sqlalchemy.orm import Session
from app import models

# Las fixtures se importan automáticamente desde conftest.py

def test_onboarding_step_1_description_and_suggestion(authenticated_client, db_session: Session):
    """
    Verifica que un usuario nuevo, al dar una descripción, recibe sugerencias
    de tareas y su estado de onboarding avanza.
    """
    user = authenticated_client.user
    # Forzamos el estado inicial de onboarding para este test
    user.onboarding_step = "description_pending"
    db_session.commit()
    db_session.refresh(user)

    home_description = "un apartamento de 2 habitaciones"
    
    with patch("app.agent_logic.llm_service.generate_chore_suggestions") as mock_suggest:
        mock_suggest.return_value = ["Lavar los platos", "Sacar la basura"]
        
        response = authenticated_client.post("/chat", json={"message": home_description})

    assert response.status_code == 200
    mock_suggest.assert_called_once_with(home_description)
    
    response_text = response.json()["response"]
    assert "Lavar los platos" in response_text
    assert "¿quiénes forman parte de tu familia?" in response_text

    db_session.refresh(user)
    assert user.onboarding_step == "family_pending"

def test_onboarding_step_2_family_extraction(authenticated_client, db_session: Session):
    """
    Verifica que, al dar una descripción de la familia, se extraen los miembros,
    se crean en la BBDD y el onboarding se completa.
    """
    user = authenticated_client.user
    user.onboarding_step = "family_pending"
    db_session.commit()
    db_session.refresh(user)

    family_description = "somos yo, mi esposa Juana y nuestro hijo Pedro"

    with patch("app.agent_logic.llm_service.extract_family_members") as mock_extract:
        mock_extract.return_value = ["Juana", "Pedro"]
        response = authenticated_client.post("/chat", json={"message": family_description})

    assert response.status_code == 200
    mock_extract.assert_called_once_with(family_description)
    assert "He añadido a Juana y Pedro" in response.json()["response"]
    
    db_session.refresh(user)
    assert user.onboarding_step == "completed"

    members = db_session.query(models.User).filter(models.User.family_id == user.family_id, models.User.id != user.id).all()
    assert len(members) == 2
    member_names = {m.name for m in members}
    assert "Juana" in member_names
    assert "Pedro" in member_names