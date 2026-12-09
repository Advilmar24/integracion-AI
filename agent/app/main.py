"""Aplicación FastAPI del agente Jarvis: salud y chat."""
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints

from app import agent as jarvis
from app.config import settings
from app.security import require_api_key

INVALID_QUESTION = "Pregunta inválida: escribe entre 1 y 300 caracteres"
UNAVAILABLE = "Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad."

Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class ChatIn(BaseModel):
    question: Question


class ChatOut(BaseModel):
    answer: str
    tools_used: list[str]


@asynccontextmanager
async def lifespan(app: FastAPI):
    jarvis.warm_up()
    yield


app = FastAPI(title="POS con Jarvis - agente", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "X-API-Key"],
)


async def _invalid_question(request, exc):
    return JSONResponse(status_code=422, content={"detail": INVALID_QUESTION})


app.add_exception_handler(RequestValidationError, _invalid_question)


@app.get("/health")
def health() -> dict[str, str]:
    """Estado del servicio; no exige clave."""
    return {"status": "ok"}


@app.post("/chat", response_model=ChatOut, dependencies=[Depends(require_api_key)])
async def chat(data: ChatIn):
    try:
        return await jarvis.ask(data.question)
    except jarvis.AgentUnavailable:
        raise HTTPException(status_code=503, detail=UNAVAILABLE)
