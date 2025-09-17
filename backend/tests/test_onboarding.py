# backend/tests/test_onboarding.py

import pytest
from unittest.mock import AsyncMock, patch
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app import crud, models, schemas
from app.conversation_states import ConversationState

# El marcador pytestmark no es necesario si las fixtures se inyectan directamente.

def test_onboarding_starts_for_new_user(authenticated_client: TestClient, db_session: Session):
    """
    Verifica (AC 1) que un usuario recién creado (sin descripción de familia)
    recibe el primer mensaje de onboarding al llamar a /chat sin contenido.
    """
    # 1. Setup: El usuario ya está creado y logueado a través de la fixture.
    user = authenticated_client.user
    
    # 2. Act: Se realiza la primera llamada a /chat, que el frontend haría al inicializar.
    response = authenticated_client.post("/chat", json={"message": ""})
    
    # 3. Assert
    assert response.status_code == 200
    data = response.json()
    assert f"¡Bienvenido, {user.name}!" in data["response"]
    assert "describirme brevemente tu casa" in data["response"]

    # Verificar que el estado del usuario cambió en la BBDD
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION

def test_onboarding_step_1_processes_home_description(authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica (AC 2) que tras enviar la descripción, el sistema sugiere tareas
    y avanza al estado de confirmación de tareas.
    """
    # 1. Setup: Forzamos el estado del usuario para este paso específico.
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_HOME_DESCRIPTION
    db_session.commit()

    # Mockear la llamada al LLM para que devuelva tareas predecibles
    mocker.patch(
        "app.llm_service.suggest_chores_from_description",
        new_callable=AsyncMock,
        return_value=["Lavar los platos", "Sacar la basura"]
    )

    # 2. Act: El usuario envía la descripción de su hogar.
    response = authenticated_client.post("/chat", json={"message": "Un piso pequeño con cocina."})
    
    # 3. Assert
    assert response.status_code == 200
    data = response.json()
    assert "he creado esta lista de tareas inicial" in data["response"]
    assert "Lavar los platos" in data["response"]
    assert "¿Te parece bien esta lista?" in data["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    chores = db_session.query(models.Chore).filter_by(family_id=user.family_id).all()
    assert len(chores) == 2

def test_onboarding_step_2_processes_chore_confirmation(authenticated_client: TestClient, db_session: Session):
    """
    Verifica (AC 3 y 4) que tras confirmar las tareas, el sistema pide la descripción de la familia.
    """
    # 1. Setup
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_CHORE_CONFIRMATION
    db_session.commit()

    # 2. Act: El usuario responde "sí" para confirmar.
    response = authenticated_client.post("/chat", json={"message": "sí, está perfecta"})

    # 3. Assert
    assert response.status_code == 200
    assert "dime quiénes viven en casa" in response.json()["response"]
    
    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION

def test_onboarding_step_3_processes_family_description(authenticated_client: TestClient, db_session: Session, mocker):
    """
    Verifica (AC 5, parte 1) que el sistema extrae nombres y pide confirmación.
    """
    # 1. Setup
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBERS_DESCRIPTION
    db_session.commit()

    # Mockear la extracción de nombres
    mocker.patch(
        "app.llm_service.extract_family_members_from_description",
        new_callable=AsyncMock,
        return_value=["Alex", "Luna", "Nina"]
    )

    # 2. Act
    response = authenticated_client.post("/chat", json={"message": "Somos mi esposo Alex, nuestra hija Luna y yo, Nina."})

    # 3. Assert
    assert response.status_code == 200
    assert "miembros de la familia son: Alex, Luna, Nina. ¿Es correcto?" in response.json()["response"]

    db_session.refresh(user)
    assert user.conversation_state == ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION
    # El contexto debe contener los nombres extraídos
    assert user.conversation_context['extracted_names'] == ["Alex", "Luna", "Nina"]

def test_onboarding_step_4_processes_members_confirmation_and_completes(authenticated_client: TestClient, db_session: Session):
    """
    Verifica (AC 5, parte 2) que al confirmar, los miembros se crean y el onboarding finaliza.
    """
    # 1. Setup
    user = authenticated_client.user
    user.conversation_state = ConversationState.ONBOARDING_AWAITING_MEMBERS_CONFIRMATION
    user.conversation_context = {"extracted_names": ["Alex", "Luna"]}
    db_session.commit()
    
    # 2. Act
    response = authenticated_client.post("/chat", json={"message": "Sí, es correcto"})

    # 3. Assert
    assert response.status_code == 200
    assert "He añadido a todos a la familia" in response.json()["response"]
    
    db_session.refresh(user)
    # El estado final debe ser IDLE
    assert user.conversation_state == ConversationState.IDLE
    assert user.conversation_context == {} # El contexto debe limpiarse

    # Verificar que los nuevos miembros existen en la BBDD
    members = db_session.query(models.User).filter(models.User.family_id == user.family_id).all()
    # Debería haber 3 miembros: el usuario original + Alex + Luna
    assert len(members) == 3 
    member_names = {m.name for m in members}
    assert "Alex" in member_names
    assert "Luna" in member_names