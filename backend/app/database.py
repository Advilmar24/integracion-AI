"""Engine y sesión de SQLAlchemy."""
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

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
