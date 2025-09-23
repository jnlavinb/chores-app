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
    ONBOARDING_AWAITING_MEMBERS_DESCRIPTION = "ONBOARDING_AWAITING_MEMBERS_DESCRIPTION"
    ONBOARDING_AWAITING_MEMBERS_CONFIRMATION = "ONBOARDING_AWAITING_MEMBERS_CONFIRMATION"
    
    # --- Flujo de Posponer Tarea ---
    AWAITING_POSTPONE_CONFIRMATION = "AWAITING_POSTPONE_CONFIRMATION"
    
    # --- Flujos de Gestión de Miembros ---
    AWAITING_MEMBER_TO_INVITE_EMAIL = "AWAITING_MEMBER_TO_INVITE_EMAIL"
    AWAITING_REMOVE_CONFIRMATION = "AWAITING_REMOVE_CONFIRMATION"

    # --- Flujo de Planificación Semanal  ---
    PLANNING_AWAITING_TASK_ASSIGNMENT = "PLANNING_AWAITING_TASK_ASSIGNMENT"