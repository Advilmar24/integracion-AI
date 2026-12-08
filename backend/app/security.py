"""Validación de la clave X-API-Key."""
import secrets

from fastapi import Header, HTTPException

from app.config import settings

API_KEY_ERROR = "Falta la clave o es incorrecta"


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = settings.api_key  # se lee en cada llamada
    if not expected or x_api_key is None or not secrets.compare_digest(
        x_api_key.encode("utf-8"), expected.encode("utf-8")
    ):
        raise HTTPException(status_code=401, detail=API_KEY_ERROR)
