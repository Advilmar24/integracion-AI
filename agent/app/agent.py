"""Agente de LangChain: elige herramientas, consulta el backend y redacta la respuesta."""
import asyncio
import logging

from langchain.agents import create_agent
from langchain.agents.middleware import wrap_model_call
from langchain.chat_models import init_chat_model

from app.config import settings
from app.prompt import build_prompt
from app.tools import TOOLS

logger = logging.getLogger(__name__)
TOTAL_TIMEOUT_S = 28  # menor que CHAT_TIMEOUT_MS del frontend (30 s)
RECURSION_LIMIT = 10
# Cada llamada al LLM tiene un límite total y se reintenta una vez (sin él, una llamada colgada esperaba >60 s):
# una respuesta normal de Gemini tarda 0,5-4 s, pero el 2026-12-09 en producción llegó a 6-8 s con herramientas.
LLM_ATTEMPT_TIMEOUT_S = 12
LLM_ATTEMPTS = 2
LLM_MAX_RETRIES = 2  # reintentos del SDK ante 429/503 (Gemini: 2 intentos en total; por defecto eran 6)
_models: dict = {}  # un modelo (y su cliente HTTP) por "proveedor:modelo", reutilizado entre peticiones


class AgentUnavailable(Exception):
    """Modelo, backend o configuración no disponibles."""


def build_model():
    """Lo que recibe create_agent; las pruebas lo reemplazan por un modelo falso."""
    if not settings.llm_model:
        raise AgentUnavailable("LLM_MODEL sin configurar")
    model = _models.get(settings.llm_model)
    if model is None:
        # Sin timeout del SDK: Gemini lo envía como plazo al servidor (mínimo 10 s); el límite lo pone llm_deadline.
        model = init_chat_model(settings.llm_model, max_retries=LLM_MAX_RETRIES)
        _models[settings.llm_model] = model
    return model


def warm_up() -> None:
    """Crea el modelo al arrancar para que la primera pregunta no pague la importación ni el cliente."""
    try:
        build_model()
    except Exception as e:  # sin clave o sin modelo: /chat responderá 503, /health sigue bien
        logger.warning("No se pudo preparar el modelo: %s", type(e).__name__)


@wrap_model_call
async def llm_deadline(request, handler):
    """Corta la llamada al LLM que pase de LLM_ATTEMPT_TIMEOUT_S y la repite una vez."""
    for attempt in range(1, LLM_ATTEMPTS + 1):
        try:
            return await asyncio.wait_for(handler(request), timeout=LLM_ATTEMPT_TIMEOUT_S)
        except TimeoutError:
            logger.warning("El modelo tardó más de %s s (intento %s)", LLM_ATTEMPT_TIMEOUT_S, attempt)
            if attempt == LLM_ATTEMPTS:
                raise


async def _run(question: str) -> dict:
    agent = create_agent(
        model=build_model(), tools=TOOLS, system_prompt=build_prompt(), middleware=[llm_deadline]
    )
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": question}]},
        {"recursion_limit": RECURSION_LIMIT},
    )
    messages = result["messages"]
    answer = messages[-1].text.strip()  # .text es propiedad en langchain-core 1.x
    if not answer:
        raise AgentUnavailable("respuesta vacía")
    tools_used = list(dict.fromkeys(m.name for m in messages if m.type == "tool"))
    return {"answer": answer, "tools_used": tools_used}


async def ask(question: str) -> dict:
    try:
        return await asyncio.wait_for(_run(question), timeout=TOTAL_TIMEOUT_S)
    except Exception as e:  # modelo, backend, recursión, tiempo, configuración
        logger.warning("Jarvis no disponible: %s", type(e).__name__)
        raise AgentUnavailable() from e
