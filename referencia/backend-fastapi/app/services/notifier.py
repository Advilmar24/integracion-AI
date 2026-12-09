"""Aviso al Worker notificador (spec 005). send_event nunca lanza excepciones."""
import logging
from collections.abc import Iterable

import httpx

from app import dates
from app.config import settings
from app.services.sales import LowStockProduct, SaleResult

logger = logging.getLogger(__name__)
TIMEOUT_SECONDS = 5.0


def sale_event_data(result: SaleResult) -> dict:
    return {
        "sale_id": result.sale_id,
        "created_at": dates.to_bogota_iso(result.created_at),
        "payment_method": result.payment_method,
        "total": result.total,
        "items": [
            {
                "name": line.name,
                "quantity": line.quantity,
                "unit_price": line.unit_price,
                "subtotal": line.subtotal,
            }
            for line in result.items
        ],
    }


def low_stock_event_data(products: Iterable[LowStockProduct]) -> dict:
    return {
        "products": [
            {"name": p.name, "stock": p.stock, "min_stock": p.min_stock} for p in products
        ]
    }


def send_event(event_type: str, data: dict) -> None:
    url = settings.notifier_url  # se leen en cada llamada (las pruebas usan monkeypatch)
    secret = settings.webhook_secret
    if not url or not secret:
        logger.warning(
            "Notificación sin enviar (falta NOTIFIER_URL o WEBHOOK_SECRET): %s %s", event_type, data
        )
        return
    try:
        response = httpx.post(
            url,
            json={"type": event_type, "data": data},
            headers={"X-Webhook-Secret": secret},
            timeout=TIMEOUT_SECONDS,
        )
    except Exception as exc:  # incluye httpx.TimeoutException y httpx.ConnectError
        logger.warning("No se pudo avisar al notificador (%s): %s", event_type, type(exc).__name__)
        return
    if response.status_code != 202:
        logger.warning("El notificador respondió %s para %s", response.status_code, event_type)
