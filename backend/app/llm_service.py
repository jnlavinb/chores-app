# backend/app/llm_service.py

import os
import json
import re
from typing import List, Dict, Any
import anthropic
from sqlalchemy.orm import Session
from datetime import date, timedelta

from . import models, crud, schemas
from .date_parser import parse_relative_date

# --- Cliente de Anthropic ---
client = anthropic.AsyncAnthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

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
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.content[0].text
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            return data.get("chores", [])
        return []
    except (json.JSONDecodeError, IndexError, KeyError, anthropic.APIError) as e:
        print(f"Error en LLM (suggest_chores): {e}")
        return ["Limpiar la cocina", "Sacar la basura", "Pasar la aspiradora", "Hacer la colada", "Limpiar los baños"]

async def extract_family_members_from_description(description: str) -> List[str]:
    """Extrae nombres de miembros de la familia de una descripción."""
    
    prompt = f"""
    Tu tarea es extraer los nombres de las personas de la siguiente descripción de una familia. Ignora pronombres como 'yo', 'nosotros', 'mi esposa'. Devuelve solo los nombres propios.

    Aquí tienes algunos ejemplos:
    - Descripción: "Vivimos mi esposa Ana, mi hijo Leo y yo." -> Salida: Ana, Leo
    - Descripción: "Somos Juan, María y nuestros dos perros." -> Salida: Juan, María
    - Descripción: "De momento solo estoy yo y mi pareja, Carlos." -> Salida: Carlos
    - Descripción: "En casa estamos Clara y yo." -> Salida: Clara

    Ahora, procesa la siguiente descripción:
    "{description}"

    Devuelve SOLAMENTE la lista de nombres separados por comas. Si no encuentras nombres, no devuelvas nada.
    """
    
    response = await client.messages.create(
        model="claude-3-haiku-20240307",
        max_tokens=256,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    
    names_str = response.content[0].text
    if not names_str:
        return []
    
    names = [name.strip().title() for name in names_str.split(',') if name.strip()]
    return names

async def get_raw_text_response(prompt: str) -> str:
    """
    Obtiene una respuesta de texto simple de un modelo rápido para tareas de clasificación.
    """
    try:
        response = await client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=150, # Aumentado ligeramente para dar espacio a respuestas JSON
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text
    except (anthropic.APIError, IndexError) as e:
        print(f"Error en LLM (get_raw_text_response): {e}")
        return ""

async def _is_in_scope_intent(message: str) -> bool:
    prompt = f"""
    Evalúa si el siguiente mensaje de usuario está relacionado con la gestión de tareas del hogar.
    Responde únicamente con "IN_SCOPE" o "OUT_OF_SCOPE".

    Mensaje: "{message}"
    """
    response_text = await get_raw_text_response(prompt)
    return "IN_SCOPE" in response_text

async def complete_chore_with_llm(message: str, user: models.User, db: Session) -> str:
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
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            chore_to_complete = data.get("completed_chore")

            if chore_to_complete:
                chore_obj = next((c for c in pending_chores if c.description == chore_to_complete), None)
                if chore_obj:
                    crud.update_chore_status(db, chore_id=chore_obj.id, status="completed")
                    return f"¡Genial! Ya he marcado '{chore_obj.description}' como completada."

    except (json.JSONDecodeError, IndexError) as e:
        print(f"Error en LLM (complete_chore): {e}")
    
    return "¡Entendido! Lo he marcado como hecho."

async def process_user_message_for_chore(user_message: str) -> Dict[str, Any]:
    """
    Utiliza el LLM para extraer detalles de una tarea.
    """
    today_str = date.today().isoformat()
    tomorrow_str = (date.today() + timedelta(days=1)).isoformat()
    system_prompt = f"""
    Tu única función es analizar el mensaje del usuario para extraer los detalles de una tarea del hogar y devolverlos en formato JSON.
    Hoy es {today_str}.
    El JSON debe contener las siguientes claves:
    - "description": (string) La descripción de la tarea.
    - "due_date": (string, opcional) La fecha de vencimiento en formato YYYY-MM-DD. Si se mencionan días relativos como "hoy", usa "{today_str}". Si se menciona "mañana", usa "{tomorrow_str}".
    
    Si el mensaje no parece ser una solicitud para crear una tarea, devuelve un JSON vacío: {{}}.
    
    Ejemplos:
    - Usuario: "añade a la lista de tareas arreglar el grifo que gotea para el fin de semana" -> {{"description": "arreglar el grifo que gotea"}}
    - Usuario: "recuérdame comprar leche mañana" -> {{"description": "comprar leche", "due_date": "{tomorrow_str}"}}
    - Usuario: "¿qué tiempo hace?" -> {{}}
    """
    try:
        response = await client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=1024,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message}
            ]
        )
        response_text = response.content[0].text
        
        # [CORRECCIÓN] Extraer el bloque JSON de la respuesta para evitar errores de parseo.
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
            tool_input = json.loads(json_str)
            return tool_input
        return {}
    except (json.JSONDecodeError, IndexError, anthropic.APIError) as e:
        print(f"Error procesando mensaje del usuario para chore: {e}")
        return {}
    

async def identify_chore_for_postponing(message: str, pending_chores: List[models.Chore]) -> int | None:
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
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            return data.get("chore_id")
        return None
    except (json.JSONDecodeError, IndexError):
        return None

async def modify_chore_list(instruction: str, current_chores: List[str]) -> List[str]:
    """Modifica una lista de tareas basada en la instrucción del usuario."""
    
    current_chores_str = "\n".join([f"- {c}" for c in current_chores])
    
    # --- PROMPT REFORZADO ---
    system_prompt = "Eres un asistente que solo modifica listas de tareas. Tu única función es tomar una lista existente y una instrucción, y devolver la lista modificada. No alteres nada que no se te pida explícitamente."
    user_prompt = f"""
    Mi lista de tareas actual es:
    {current_chores_str}

    Por favor, aplica esta instrucción: "{instruction}"

    Reglas importantes:
    1.  Mantén todas las tareas que no se mencionan en la instrucción.
    2.  Solo añade o quita lo que se pide.
    3.  Devuelve únicamente la lista final, cada tarea en una línea nueva con un guion. No añadas introducciones ni despedidas.
    """
    
    response = await client.messages.create(
        model="claude-3-haiku-20240307",
        max_tokens=1024,
        system=system_prompt,
        messages=[
            {"role": "user", "content": user_prompt}
        ]
    )
    
    modified_list_str = response.content[0].text
    modified_chores = [line.strip().lstrip('- ').capitalize() for line in modified_list_str.split('\n') if line.strip().lstrip('- ')]
    return modified_chores