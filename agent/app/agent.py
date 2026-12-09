"""Agente de LangChain: elige herramientas, consulta el backend y redacta la respuesta."""
import asyncio
import logging

from langchain.agents import create_agent

from app.config import settings
from app.prompt import build_prompt
from app.tools import TOOLS

logger = logging.getLogger(__name__)
TOTAL_TIMEOUT_S = 25
RECURSION_LIMIT = 10


class AgentUnavailable(Exception):
    """Modelo, backend o configuración no disponibles."""


def build_model():
    """Lo que recibe create_agent; las pruebas lo reemplazan por un modelo falso."""
    if not settings.llm_model:
        raise AgentUnavailable("LLM_MODEL sin configurar")
    return settings.llm_model  # "proveedor:modelo"


async def _run(question: str) -> dict:
    agent = create_agent(model=build_model(), tools=TOOLS, system_prompt=build_prompt())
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
