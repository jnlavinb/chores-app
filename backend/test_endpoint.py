#!/usr/bin/env python3
"""
Script para probar el endpoint /users/me/tasks/today directamente
"""

import requests
import json
from jose import jwt
from app import auth

# Crear token de prueba (ajustar según tu configuración)
def test_endpoint():
    base_url = "http://localhost:8000"
    
    # Necesitarás autenticarte primero o usar un token válido
    print("Para probar el endpoint:")
    print("1. Inicia sesión en el frontend")
    print("2. Abre las herramientas de desarrollador (F12)")
    print("3. Ve a la pestaña Network")
    print("4. Refresca el dashboard (F5)")
    print("5. Busca la petición a /users/me/tasks/today")
    print("6. Verifica la respuesta")
    print()
    print("O usa curl:")
    print("curl -H 'Cookie: access_token=TU_TOKEN' http://localhost:8000/users/me/tasks/today")
    print()
    print("El endpoint debería retornar las tareas con due_date=2025-10-30")

if __name__ == "__main__":
    test_endpoint()

