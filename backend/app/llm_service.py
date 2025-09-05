# backend/app/llm_service.py

import os
import anthropic
from typing import Dict, Any, List

class LLMService:
    """
    A generic service to interact with a Large Language Model.
    This class encapsulates the logic for calling the LLM API,
    making it easy to swap providers in the future.
    """

    def __init__(self, api_key: str):
        if not api_key:
            # En un entorno real, esto podría lanzar un error o loguear una advertencia crítica.
            print("WARNING: Anthropic API key is not configured. LLM will not function.")
            self.client = None
        else:
            self.client = anthropic.Anthropic(api_key=api_key)

    def process_user_message_for_chore(self, user_message: str) -> Dict[str, Any]:
        """
        Processes a user's message using the 'Tool Use' feature to extract
        structured data for creating or modifying a chore.
        """
        if not self.client:
            return {}

        # Definimos la "herramienta" que queremos que el LLM utilice.
        # Esto fuerza al modelo a devolver un JSON con una estructura predecible.
        tool_schema = {
            "name": "create_or_update_chore",
            "description": "Extracts the details of a chore from a user's message, including the description and due date.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "description": {
                        "type": "string",
                        "description": "The specific task to be done. Example: 'fix the leaky faucet' or 'buy milk'"
                    },
                    "due_date": {
                        "type": "string",
                        "description": "The due date in YYYY-MM-DD format. If a relative date is given (e.g., 'this weekend'), convert it. Example: '2025-09-08'"
                    }
                },
                "required": ["description"]
            }
        }

        try:
            # La llamada correcta no usa .beta.tools
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1024,
                messages=[{"role": "user", "content": user_message}],
                tools=[tool_schema],
            )

            for content_block in response.content:
                if content_block.type == "tool_use":
                    return content_block.input

            return {}

        except Exception as e:
            print(f"Error calling Anthropic API: {e}")
            return {}

# Creamos una única instancia del servicio para ser usada en toda la aplicación.
llm_service = LLMService(api_key=os.getenv("ANTHROPIC_API_KEY"))