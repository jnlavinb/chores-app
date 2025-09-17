# backend/app/date_parser.py
from datetime import date, timedelta

def parse_relative_date(date_str: str | None) -> date | None:
    """
    Convierte un string de fecha (como 'today', 'tomorrow', o 'YYYY-MM-DD')
    en un objeto de fecha.
    """
    if not date_str:
        return None
    
    today = date.today()
    ds = date_str.lower()

    if "today" in ds:
        return today
    if "tomorrow" in ds:
        return today + timedelta(days=1)
    
    try:
        return date.fromisoformat(date_str)
    except (ValueError, TypeError):
        return None