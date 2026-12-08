"""Configuración del backend leída de variables de entorno."""
import os

from dotenv import load_dotenv

load_dotenv()


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings:
    """Valores de configuración; sin secretos en el código."""

    def __init__(self) -> None:
        self.database_url: str | None = os.environ.get("DATABASE_URL") or None
        self.api_key: str | None = os.environ.get("API_KEY") or None
        self.notifier_url: str | None = os.environ.get("NOTIFIER_URL") or None
        self.webhook_secret: str | None = os.environ.get("WEBHOOK_SECRET") or None
        self.cors_origins: list[str] = _split_csv(
            os.environ.get("CORS_ORIGINS") or "http://localhost:5173"
        )


settings = Settings()
