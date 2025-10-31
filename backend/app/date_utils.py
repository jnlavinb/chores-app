# backend/app/date_utils.py
"""
Utilidades para manejo de fechas con zona horaria de Chile (America/Santiago).
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

# Zona horaria de Chile
CHILE_TZ = ZoneInfo("America/Santiago")


def get_chile_now() -> datetime:
    """
    Obtiene la fecha y hora actual en zona horaria de Chile.
    
    Returns:
        datetime: Fecha y hora actual en Chile
    """
    return datetime.now(CHILE_TZ)


def get_chile_date() -> date:
    """
    Obtiene la fecha actual (solo fecha, sin hora) en zona horaria de Chile.
    
    Returns:
        date: Fecha actual en Chile
    """
    return get_chile_now().date()


def is_sunday_in_chile() -> bool:
    """
    Verifica si hoy es domingo en Chile.
    La semana se define como LUNES (0) a DOMINGO (6).
    
    Returns:
        bool: True si es domingo en Chile, False en caso contrario
    """
    chile_date = get_chile_date()
    # weekday() retorna: Lunes=0, Martes=1, ..., Domingo=6
    return chile_date.weekday() == 6


def is_monday_in_chile() -> bool:
    """
    Verifica si hoy es lunes en Chile.
    
    Returns:
        bool: True si es lunes en Chile, False en caso contrario
    """
    chile_date = get_chile_date()
    # weekday() retorna: Lunes=0
    return chile_date.weekday() == 0


def get_current_week_start_in_chile() -> date:
    """
    Obtiene el lunes de la semana actual en Chile.
    La semana se define como LUNES-DOMINGO.
    
    Returns:
        date: Fecha del lunes de la semana actual
    """
    chile_date = get_chile_date()
    days_since_monday = chile_date.weekday()
    return chile_date - timedelta(days=days_since_monday)


def get_next_week_start_in_chile() -> date:
    """
    Obtiene el lunes de la semana siguiente en Chile.
    
    Returns:
        date: Fecha del lunes de la semana siguiente
    """
    current_week_start = get_current_week_start_in_chile()
    return current_week_start + timedelta(days=7)

