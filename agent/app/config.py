"""Configuración del agente leída de variables de entorno."""
import os

from dotenv import load_dotenv

load_dotenv()


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings:
    """Valores de configuración; el agente no recibe DATABASE_URL."""

    def __init__(self) -> None:
        self.backend_url: str = (
            os.environ.get("BACKEND_URL") or "http://localhost:8000"
        ).rstrip("/")
        self.api_key: str | None = os.environ.get("API_KEY") or None
        self.llm_model: str | None = os.environ.get("LLM_MODEL") or None
        self.cors_origins: list[str] = _split_csv(
            os.environ.get("CORS_ORIGINS") or "http://localhost:5173"
        )


settings = Settings()
