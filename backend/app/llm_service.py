# backend/app/llm_service.py

import os
import anthropic
from typing import Dict, Any, List

class LLMService:
    def __init__(self, api_key: str):
        if not api_key:
            print("WARNING: Anthropic API key is not configured. LLM will not function.")
            self.client = None
        else:
            self.client = anthropic.Anthropic(api_key=api_key)

    def process_user_message_for_chore(self, user_message: str) -> Dict[str, Any]:
        if not self.client: return {}
        tool_schema = {
            "name": "create_or_update_chore",
            "description": "Extracts the details of a chore from a user's message.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "description": {"type": "string", "description": "The specific task to be done."},
                    "due_date": {"type": "string", "description": "The due date in YYYY-MM-DD format."}
                }, "required": ["description"]
            }
        }
        try:
            response = self.client.messages.create(
                model="claude-3-haiku-20240307", # <-- Corregido a Haiku
                max_tokens=1024,
                messages=[{"role": "user", "content": user_message}],
                tools=[tool_schema],
            )
            for content_block in response.content:
                if content_block.type == "tool_use": return content_block.input
            return {}
        except Exception as e:
            print(f"Error calling Anthropic API: {e}")
            return {}

    def generate_chore_suggestions(self, home_description: str) -> List[str]:
        if not self.client: return []
        try:
            prompt = f"Basado en la siguiente descripción de un hogar, genera una lista de 5 a 7 tareas domésticas comunes y esenciales. Responde únicamente con la lista de tareas, cada una en una nueva línea, sin numeración ni guiones.\n\nDescripción: \"{home_description}\""
            response = self.client.messages.create(
                model="claude-3-haiku-20240307", # <-- Ya estaba correcto
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )
            full_response_text = response.content[0].text
            suggested_chores = [line.strip() for line in full_response_text.split('\n') if line.strip()]
            return suggested_chores
        except Exception as e:
            print(f"Error generating chore suggestions: {e}")
            return []

    def extract_family_members(self, family_description: str) -> List[str]:
        if not self.client: return []
        tool_schema = {
            "name": "extract_members",
            # --- START: MEJORA DE PROMPT ---
            "description": "Extrae una lista de nombres propios de una frase que describe a una familia. Ignora pronombres como 'yo', 'mi', 'nosotros'.",
            # --- END: MEJORA DE PROMPT ---
            "input_schema": {
                "type": "object",
                "properties": {"members": {"type": "array", "items": {"type": "string"}}},
                "required": ["members"]
            }
        }
        try:
            response = self.client.messages.create(
                model="claude-3-haiku-20240307", # <-- Corregido a Haiku
                max_tokens=1024,
                messages=[{"role": "user", "content": family_description}],
                tools=[tool_schema],
                tool_choice={"type": "tool", "name": "extract_members"}
            )
            for content_block in response.content:
                if content_block.type == "tool_use":
                    return content_block.input.get("members", [])
            return []
        except Exception as e:
            print(f"Error extracting family members: {e}")
            return []

llm_service = LLMService(api_key=os.getenv("ANTHROPIC_API_KEY"))