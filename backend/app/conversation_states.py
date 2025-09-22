# backend/app/conversation_states.py
from enum import Enum

class ConversationState(str, Enum):
    """
    Define los posibles estados de una conversación para un usuario.
    Esto permite al agente de IA seguir flujos de conversación específicos.
    """
    # Estado por defecto cuando no hay un flujo activo
    IDLE = "IDLE"

    # --- Flujo de Onboarding ---
    ONBOARDING_AWAITING_HOME_DESCRIPTION = "ONBOARDING_AWAITING_HOME_DESCRIPTION"
    ONBOARDING_AWAITING_CHORE_CONFIRMATION = "ONBOARDING_AWAITING_CHORE_CONFIRMATION"

    # --- Flujos de Conversación Comunes ---
    AWAITING_POSTPONE_CONFIRMATION = "AWAITING_POSTPONE_CONFIRMATION"

    # --- Flujo de Invitación ---
    AWAITING_MEMBER_TO_INVITE_EMAIL = "AWAITING_MEMBER_TO_INVITE_EMAIL"

    # --- FLujo de eliminación ---
    AWAITING_REMOVE_CONFIRMATION = "AWAITING_REMOVE_CONFIRMATION"