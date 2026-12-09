"""Instrucciones del sistema de Jarvis con la fecha de Bogotá."""
from datetime import datetime
from zoneinfo import ZoneInfo

BOGOTA = ZoneInfo("America/Bogota")
WEEKDAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
SYSTEM_PROMPT = """Eres Jarvis, el asistente de una tienda en Colombia.
Responde en español, en máximo dos frases.
Para cualquier cifra usa una herramienta; nunca inventes datos.
Si no hay datos o la pregunta no es del negocio, dilo claramente.
Valores en pesos colombianos. Fecha de hoy: {fecha}.
Solo puedes consultar: no registras ventas ni modificas productos.
Escribe los valores con punto de miles, por ejemplo $86.400."""


def today_label(now: datetime | None = None) -> str:
    now = now or datetime.now(BOGOTA)
    d = now.astimezone(BOGOTA).date()
    return f"{WEEKDAYS[d.weekday()]} {d.isoformat()}"  # "martes 2026-12-08"


def build_prompt(now: datetime | None = None) -> str:
    return SYSTEM_PROMPT.format(fecha=today_label(now))
