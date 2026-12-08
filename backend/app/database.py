"""Engine y sesión de SQLAlchemy."""
import logging
from collections.abc import Iterator

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

engine = None
if settings.database_url:
    # Se adapta el prefijo una sola vez para usar psycopg 3
    url = settings.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_engine(url, pool_pre_ping=True)
else:
    logger.warning("DATABASE_URL no está definida; el backend arranca sin base de datos")

SessionLocal = sessionmaker(bind=engine, autoflush=False) if engine else None


def get_db() -> Iterator[Session]:
    """Sesión por petición; 503 si el backend arrancó sin base."""
    if SessionLocal is None:
        raise HTTPException(status_code=503, detail="Base de datos no disponible")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
