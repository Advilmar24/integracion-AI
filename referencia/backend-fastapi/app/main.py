"""Aplicación FastAPI del backend."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.errors import validation_exception_handler
from app.models import Base
from app.routers import notifications, products, reports, sales

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Crea las tablas al arrancar sin tumbar el servicio si falla."""
    try:
        if engine is None:
            logger.warning("Sin engine: se omite create_all")
        else:
            Base.metadata.create_all(engine)
    except Exception:
        logger.exception("No se pudieron crear las tablas")
    yield


app = FastAPI(title="POS con Jarvis - backend", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "X-API-Key"],
)


app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.include_router(products.router)
app.include_router(sales.router)
app.include_router(reports.router)
app.include_router(notifications.router)


@app.get("/health")
def health() -> dict[str, str]:
    """Estado del servicio; no usa la base ni exige clave."""
    return {"status": "ok"}
