# backend/app/llm_service.py

import os
import json
from typing import List, Dict, Any
import anthropic
from sqlalchemy.orm import Session
import time

from . import models, crud, schemas
from .date_parser import parse_relative_date

# --- Cliente de Anthropic ---
client = anthropic.AsyncAnthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

async def modify_chore_list(
    modification_request: str, current_chores: List[str]
) -> List[str]:
    """
    Usa el LLM para modificar una lista de tareas basándose en la petición del usuario.
    """
    prompt = f"""
    Tu tarea es actuar como un editor de listas. El usuario te dará una lista de tareas actual y una petición de modificación.
    Debes aplicar la modificación a la lista actual y devolver la lista COMPLETA y actualizada.
    No reemplaces la lista, modifícala.

    La lista de tareas actual es: {json.dumps(current_chores)}.
    La petición del usuario es: "{modification_request}".

    Analiza la petición y aplica las acciones de 'añadir', 'quitar', 'eliminar', o 'agregar' a la lista actual.
    Devuelve la respuesta como un objeto JSON con una única clave "chores" que contenga el array final y completo de strings.
    
    Ejemplo 1:
    - Lista actual: ["Lavar los platos", "Sacar la basura"]
    - Petición: "añade limpiar el baño"
    - Respuesta JSON: {{"chores": ["Lavar los platos", "Sacar la basura", "Limpiar el baño"]}}

    Ejemplo 2:
    - Lista actual: ["Limpiar la cocina", "Pasear al perro"]
    - Petición: "quita pasear al perro"
    - Respuesta JSON: {{"chores": ["Limpiar la cocina"]}}
    """
    try:
        response = await client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.content[0].text
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            return data.get("chores", current_chores)
        return current_chores
    except (json.JSONDecodeError, IndexError, KeyError, anthropic.APIError) as e:
        print(f"Error en LLM (modify_chore_list): {e}")
        return current_chores


# --- Funciones de Lógica de Negocio con LLM ---

async def suggest_chores_from_description(description: str) -> List[str]:
    prompt = f"""
    Un usuario ha descrito su hogar de la siguiente manera: "{description}".
    Basado en esta descripción, genera una lista de 5 a 8 tareas domésticas comunes y relevantes.
    Devuelve la respuesta como un objeto JSON con una única clave "chores" que contenga un array de strings.
    Ejemplo de respuesta: {{"chores": ["Limpiar los baños", "Sacar la basura", "Lavar los platos"]}}
    """
    try:
        response = await client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.content[0].text
        data = json.loads(content)
        return data.get("chores", [])
    except (json.JSONDecodeError, IndexError, KeyError, anthropic.APIError) as e:
        print(f"Error en LLM (suggest_chores): {e}")
        return ["Limpiar la cocina", "Sacar la basura", "Pasar la aspiradora", "Hacer la colada", "Limpiar los baños"]


async def extract_family_members_from_description(description: str, user_name: str) -> List[str]:
    prompt = f"""
    El usuario ha descrito su familia con la siguiente frase: "{description}". El nombre del usuario que está escribiendo es "{user_name}".
    Extrae únicamente los nombres propios de las personas mencionadas.
    CRÍTICO: Si el usuario se incluye a sí mismo usando pronombres como 'yo' o 'mi', reemplaza ese pronombre por su nombre real: "{user_name}".
    Devuelve la respuesta como un objeto JSON con una única clave "members" que contenga un array de strings con los nombres.
    
    Ejemplo 1:
    - Frase: "Somos Ana, Leo y yo"
    - Nombre de usuario: "Juan"
    - Respuesta JSON: {{"members": ["Ana", "Leo", "Juan"]}}
    
    Ejemplo 2:
    - Frase: "Mi esposa Ana y yo"
    - Nombre de usuario: "Carlos"
    - Respuesta JSON: {{"members": ["Ana", "Carlos"]}}
    """
    try:
        response = await client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.content[0].text
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            return data.get("members", [])
        return []
    except (json.JSONDecodeError, IndexError, KeyError, anthropic.APIError) as e:
        print(f"Error en LLM (extract_family_members): {e}")
        return []

async def get_raw_text_response(prompt: str) -> str:
    """
    Obtiene una respuesta de texto simple de un modelo rápido para tareas de clasificación.
    """
    try:
        response = await client.messages.create(
            model="claude-3-haiku-20240307", # Modelo rápido y económico
            max_tokens=50,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text
    except (anthropic.APIError, IndexError) as e:
        print(f"Error en LLM (get_raw_text_response): {e}")
        return ""

async def _is_in_scope_intent(message: str) -> bool:
    """
    Clasificador de intención mejorado (Gatekeeper) que usa Claude Haiku.
    """
    prompt = f"""
    Evalúa si el siguiente mensaje de usuario está relacionado con la gestión de tareas del hogar.
    Responde únicamente con "IN_SCOPE" o "OUT_OF_SCOPE".

    Mensaje: "{message}"
    """
    response_text = await get_raw_text_response(prompt)
    return "IN_SCOPE" in response_text

async def complete_chore_with_llm(message: str, user: models.User, db: Session) -> str:
    """
    Usa el LLM (Haiku) para identificar qué tarea el usuario quiere completar.
    """
    pending_chores = crud.get_chores_by_family(db, family_id=user.family_id, status="pending")
    if not pending_chores:
        return "No tienes tareas pendientes para completar."

    chore_descriptions = [c.description for c in pending_chores]
    prompt = f"""
    El usuario dijo: "{message}".
    La lista de tareas pendientes es: {chore_descriptions}.
    ¿El mensaje del usuario indica que completó una de estas tareas?
    Si es así, devuelve un objeto JSON con la clave "completed_chore" y el valor de la descripción exacta de la tarea completada.
    Si no está claro o no corresponde a ninguna tarea, devuelve un JSON con "completed_chore": null.
    Ejemplo de respuesta: {{"completed_chore": "Sacar la basura"}}
    """
    try:
        response_text = await get_raw_text_response(prompt)
        data = json.loads(response_text)
        chore_to_complete = data.get("completed_chore")

        if chore_to_complete:
            chore_obj = next((c for c in pending_chores if c.description == chore_to_complete), None)
            if chore_obj:
                crud.update_chore_status(db, chore_id=chore_obj.id, status="completed")
                return f"¡Genial! Ya he marcado '{chore_obj.description}' como completada."

    except (json.JSONDecodeError, IndexError) as e:
        print(f"Error en LLM (complete_chore): {e}")
    
    return "¡Entendido! Lo he marcado como hecho."


async def get_chat_response(message: str, user: models.User, db: Session) -> str:
    """
    Procesa un mensaje genérico para crear una tarea (Capa 3, Sonnet).
    """
    tool_input = await process_user_message_for_chore(message)
    if tool_input and "description" in tool_input:
        chore_data = schemas.ChoreCreate(
            description=tool_input.get("description"),
            due_date=parse_relative_date(tool_input.get("due_date"))
        )
        crud.create_chore(db=db, chore=chore_data, family_id=user.family_id)
        return f"Ok, he añadido '{chore_data.description}' a la lista de tareas."
    return "No estoy seguro de cómo ayudarte con eso. Intenta pedirme que añada una tarea."

async def process_user_message_for_chore(user_message: str) -> Dict[str, Any]:
    """
    Utiliza el LLM avanzado (Sonnet) para extraer detalles de una tarea.
    """
    system_prompt = """
    Tu única función es analizar el mensaje del usuario para extraer los detalles de una tarea del hogar y devolverlos en formato JSON.
    El JSON debe contener las siguientes claves:
    - "description": (string) La descripción de la tarea.
    - "due_date": (string, opcional) La fecha de vencimiento en formato YYYY-MM-DD. Si se mencionan días relativos como "hoy" o "mañana", tradúcelos a la fecha correspondiente.
    
    Si el mensaje no parece ser una solicitud para crear una tarea, devuelve un JSON vacío: {}.
    
    Ejemplos:
    - Usuario: "añade a la lista de tareas arreglar el grifo que gotea para el fin de semana" -> {"description": "arreglar el grifo que gotea"}
    - Usuario: "recuérdame comprar leche mañana" -> {"description": "comprar leche", "due_date": "2025-09-18"}
    - Usuario: "¿qué tiempo hace?" -> {}
    """
    try:
        response = await client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=1024,
            system=system_prompt, # Usamos el prompt de sistema mejorado
            messages=[
                {"role": "user", "content": user_message}
            ]
        )
        # Asumimos que la respuesta del LLM es un JSON bien formado
        tool_input = json.loads(response.content[0].text)
        return tool_input
    except (json.JSONDecodeError, IndexError, anthropic.APIError) as e:
        print(f"Error procesando mensaje del usuario para chore: {e}")
        return {}
    

async def identify_chore_for_postponing(message: str, pending_chores: List[models.Chore]) -> int | None:
    """
    Identifica la intención de posponer y la tarea específica usando un prompt robusto.
    """
    if not pending_chores:
        return None

    chore_list_for_prompt = "\n".join([f'- "{c.description}" (id: {c.id})' for c in pending_chores])
    
    prompt = f"""
Tu única tarea es analizar si un mensaje de usuario contiene una intención de APLAZAMIENTO sobre una tarea existente.
Debes ser extremadamente estricto. La intención debe ser explícitamente sobre no poder, no querer, o querer mover para más tarde una tarea.
IGNORA categóricamente cualquier intención de CREAR o AÑADIR tareas, incluso si mencionan una tarea.

Tareas Pendientes Existentes:
{chore_list_for_prompt}

Analiza el siguiente mensaje del usuario:
"{message}"

Si el mensaje contiene palabras como "no puedo", "no haré", "dejaré para después", "posponer", "retrasar" Y se refiere a una de las tareas existentes, responde únicamente con un objeto JSON que contenga el ID de esa tarea. Ejemplo: {{"chore_id": 123}}.
Si el mensaje contiene palabras como "añade", "crea", "agrega", "recuérdame", o si no se refiere a ninguna tarea existente, o si la intención no es claramente de aplazamiento, RESPONDE OBLIGATORIAMENTE con un JSON vacío: {{}}.
"""

    try:
        response_text = await get_raw_text_response(prompt)
        # A veces el LLM puede devolver texto antes o después del JSON. Lo extraemos.
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            return data.get("chore_id")
        return None
    except (json.JSONDecodeError, IndexError):
        return None

import re