import logging
from datetime import datetime

import httpx
import pytest

from app import dates
from app.config import settings
from app.services import notifier
from app.services.sales import LowStockProduct, SaleLine, SaleResult

SECRET = "secreto-de-prueba"
LOW = {"products": [{"name": "Papas 45 g", "stock": 5, "min_stock": 8}]}


@pytest.fixture
def sent(monkeypatch):
    calls = []

    def fake_post(url, *, json, headers, timeout):
        calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return httpx.Response(202)

    monkeypatch.setattr(settings, "notifier_url", "http://notifier.test")
    monkeypatch.setattr(settings, "webhook_secret", SECRET)
    monkeypatch.setattr(notifier.httpx, "post", fake_post)
    return calls


def test_sin_url_solo_log(monkeypatch, caplog):
    calls = []
    monkeypatch.setattr(notifier.httpx, "post", lambda *a, **k: calls.append(1))
    with caplog.at_level(logging.WARNING):
        notifier.send_event("low_stock", LOW)
    assert calls == []
    assert "low_stock" in caplog.text


def test_sin_secreto_solo_log(monkeypatch):
    calls = []
    monkeypatch.setattr(settings, "notifier_url", "http://notifier.test")
    monkeypatch.setattr(notifier.httpx, "post", lambda *a, **k: calls.append(1))
    notifier.send_event("low_stock", LOW)
    assert calls == []


def test_envia_con_secreto_y_timeout(sent):
    notifier.send_event("low_stock", LOW)
    assert sent == [
        {
            "url": "http://notifier.test",
            "json": {"type": "low_stock", "data": LOW},
            "headers": {"X-Webhook-Secret": SECRET},
            "timeout": 5.0,
        }
    ]


@pytest.mark.parametrize(
    "error", [httpx.ConnectError("x"), httpx.ReadTimeout("x"), RuntimeError("x")]
)
def test_errores_no_lanzan(sent, monkeypatch, caplog, error):
    def boom(*a, **k):
        raise error

    monkeypatch.setattr(notifier.httpx, "post", boom)
    with caplog.at_level(logging.WARNING):
        assert notifier.send_event("low_stock", LOW) is None
    assert type(error).__name__ in caplog.text
    assert SECRET not in caplog.text


def test_respuesta_502_se_registra(sent, monkeypatch, caplog):
    monkeypatch.setattr(notifier.httpx, "post", lambda *a, **k: httpx.Response(502))
    with caplog.at_level(logging.WARNING):
        notifier.send_event("low_stock", LOW)
    assert "502" in caplog.text
    assert SECRET not in caplog.text


def test_sale_event_data():
    result = SaleResult(
        sale_id=10,
        total=11700,
        created_at=datetime(2026, 12, 9, 9, 15, tzinfo=dates.BOGOTA),
        payment_method="efectivo",
        items=[
            SaleLine(1, "Gaseosa 400 ml", 2, 2500, 5000),
            SaleLine(3, "Papas 45 g", 1, 2200, 2200),
            SaleLine(4, "Chocolatina", 3, 1500, 4500),
        ],
        low_stock=[LowStockProduct(3, "Papas 45 g", 5, 8)],
    )
    assert notifier.sale_event_data(result) == {
        "sale_id": 10,
        "created_at": "2026-12-09T09:15:00-05:00",
        "payment_method": "efectivo",
        "total": 11700,
        "items": [
            {"name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000},
            {"name": "Papas 45 g", "quantity": 1, "unit_price": 2200, "subtotal": 2200},
            {"name": "Chocolatina", "quantity": 3, "unit_price": 1500, "subtotal": 4500},
        ],
    }


def test_low_stock_event_data():
    assert notifier.low_stock_event_data([LowStockProduct(3, "Papas 45 g", 5, 8)]) == LOW
