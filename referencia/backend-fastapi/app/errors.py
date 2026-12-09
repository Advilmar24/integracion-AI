"""Errores 422 en español con la forma {"detail": "mensaje"}."""
from collections.abc import Sequence

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

FIELD_LABELS: dict[str, str] = {
    "name": "nombre",
    "category": "categoría",
    "price": "precio",
    "stock": "stock",
    "min_stock": "stock mínimo",
    "product_id": "producto",
    "payment_method": "método de pago",
    "items": "carrito",
    "quantity": "cantidad",
    "limit": "límite",
}

LOCATED_LABELS: dict[tuple[str, str], str] = {("path", "product_id"): "id"}

REASONS: dict[str, str] = {
    "missing": "es obligatorio",
    "string_too_short": "no puede estar vacío",
    "string_too_long": "admite máximo {max_length} caracteres",
    "string_type": "debe ser un texto",
    "greater_than": "debe ser mayor que {gt}",
    "greater_than_equal": "debe ser mayor o igual que {ge}",
    "less_than_equal": "debe ser menor o igual que {le}",
    "int_type": "debe ser un número entero",
    "int_parsing": "debe ser un número entero",
    "int_from_float": "debe ser un número entero",
    "too_short": "no puede estar vacío",
    "literal_error": "debe ser efectivo, tarjeta o transferencia",
    "list_type": "debe ser una lista",
}
DEFAULT_REASON = "tiene un valor inválido"


def _label(loc: Sequence) -> str:
    for part in reversed(loc):
        if isinstance(part, str) and part not in ("body", "path", "query"):
            located = LOCATED_LABELS.get((str(loc[0]), part))
            return located or FIELD_LABELS.get(part, part)
    return "valor"


def _reason(error: dict) -> str:
    template = REASONS.get(error.get("type", ""))
    if template is None:
        return DEFAULT_REASON
    ctx = error.get("ctx") or {}
    return template.format(**{key: str(value) for key, value in ctx.items()})


def validation_message(errors: Sequence[dict]) -> str:
    """Mensaje a partir del primer error; nunca usa el valor recibido."""
    error = errors[0]
    loc = tuple(error.get("loc", ()))
    if error.get("type") == "json_invalid":
        return "Datos inválidos: el cuerpo no es un JSON válido"
    if loc == ("body",):
        return "Datos inválidos: el cuerpo debe ser un objeto JSON"
    return f"Datos inválidos: {_label(loc)} {_reason(error)}"


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": validation_message(exc.errors())})
