import httpx
import pytest

from app.config import settings
from app.services import notifier

DEMO = {
    "payment_method": "efectivo",
    "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1},
        {"product_id": 4, "quantity": 3},
    ],
}
SALE_EVENT = {
    "type": "sale",
    "data": {
        "sale_id": 10,
        "created_at": "2026-12-09T09:15:00-05:00",
        "payment_method": "efectivo",
        "total": 11700,
        "items": [
            {"name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000},
            {"name": "Papas 45 g", "quantity": 1, "unit_price": 2200, "subtotal": 2200},
            {"name": "Chocolatina", "quantity": 3, "unit_price": 1500, "subtotal": 4500},
        ],
    },
}
LOW_EVENT = {
    "type": "low_stock",
    "data": {"products": [{"name": "Papas 45 g", "stock": 5, "min_stock": 8}]},
}


@pytest.fixture
def sent(monkeypatch):
    calls = []

    def fake_post(url, *, json, headers, timeout):
        calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return httpx.Response(202)

    monkeypatch.setattr(settings, "notifier_url", "http://notifier.test")
    monkeypatch.setattr(settings, "webhook_secret", "secreto-de-prueba")
    monkeypatch.setattr(notifier.httpx, "post", fake_post)
    return calls


def post(client, auth, body):
    return client.post("/api/sales", json=body, headers=auth)


def test_demo_envia_sale_y_low_stock(client, auth, sales_seed, sent):
    assert post(client, auth, DEMO).status_code == 201
    assert [c["json"] for c in sent] == [SALE_EVENT, LOW_EVENT]


def test_cafe_solo_sale(client, auth, sales_seed, sent):
    body = {"payment_method": "efectivo", "items": [{"product_id": 6, "quantity": 1}]}
    assert post(client, auth, body).status_code == 201
    assert len(sent) == 1
    assert sent[0]["json"]["type"] == "sale"


def test_409_no_envia(client, auth, sales_seed, sent):
    body = {"payment_method": "efectivo", "items": [{"product_id": 5, "quantity": 6}]}
    assert post(client, auth, body).status_code == 409
    assert sent == []


def test_404_no_envia(client, auth, sales_seed, sent):
    body = {"payment_method": "efectivo", "items": [{"product_id": 999, "quantity": 1}]}
    assert post(client, auth, body).status_code == 404
    assert sent == []


@pytest.mark.parametrize(
    "error", [httpx.ConnectError("x"), httpx.ReadTimeout("x"), RuntimeError("x")]
)
def test_p10_notificador_caido(client, auth, sales_seed, sent, monkeypatch, snapshot, error):
    def boom(*a, **k):
        raise error

    monkeypatch.setattr(notifier.httpx, "post", boom)
    response = post(client, auth, DEMO)
    assert response.status_code == 201
    assert response.json()["total"] == 11700
    snap = snapshot()
    assert snap["sales"] == 10
    assert snap["stock"][3] == 5
    summary = client.get("/api/summary/today", headers=auth).json()
    assert summary["total"] == 98100
    assert summary["sales_count"] == 10


def test_p10_sin_url(client, auth, sales_seed):
    assert post(client, auth, DEMO).status_code == 201
    summary = client.get("/api/summary/today", headers=auth).json()
    assert summary["total"] == 98100
    assert summary["sales_count"] == 10
