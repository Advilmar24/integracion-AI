from datetime import datetime

import httpx
import pytest

from app import dates
from app.config import settings
from app.services import notifier

URL = "/api/notifications/daily-summary"
ACCEPTED = {"detail": "Resumen aceptado para envío"}
DEMO = {
    "payment_method": "efectivo",
    "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1},
        {"product_id": 4, "quantity": 3},
    ],
}
BAJOS = [
    {"name": "Papas 45 g", "stock": 6, "min_stock": 8},
    {"name": "Galletas", "stock": 5, "min_stock": 10},
]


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


def test_resumen_seed_202(client, auth, sales_seed, frozen_now, sent):
    response = client.post(URL, headers=auth)
    assert response.status_code == 202
    assert response.json() == ACCEPTED
    assert [c["json"] for c in sent] == [
        {
            "type": "daily_summary",
            "data": {"date": "2026-12-09", "total": 86400, "sales_count": 9, "low_stock": BAJOS},
        }
    ]


def test_resumen_tras_demo(client, auth, sales_seed, frozen_now, sent):
    assert client.post("/api/sales", json=DEMO, headers=auth).status_code == 201
    assert client.post(URL, headers=auth).status_code == 202
    assert sent[-1]["json"] == {
        "type": "daily_summary",
        "data": {
            "date": "2026-12-09",
            "total": 98100,
            "sales_count": 10,
            "low_stock": [
                {"name": "Papas 45 g", "stock": 5, "min_stock": 8},
                {"name": "Galletas", "stock": 5, "min_stock": 10},
            ],
        },
    }


def test_resumen_sin_ventas(client, auth, frozen_now, sent):
    assert client.post(URL, headers=auth).status_code == 202
    assert sent[-1]["json"]["data"] == {
        "date": "2026-12-09",
        "total": 0,
        "sales_count": 0,
        "low_stock": BAJOS,
    }


def test_resumen_despues_de_medianoche(client, auth, sales_seed, set_now, sent):
    set_now(datetime(2026, 12, 10, 0, 5, tzinfo=dates.BOGOTA))
    assert client.post(URL, headers=auth).status_code == 202
    data = sent[-1]["json"]["data"]
    assert (data["date"], data["total"], data["sales_count"]) == ("2026-12-10", 0, 0)


def test_resumen_sin_url_202(client, auth, frozen_now):
    response = client.post(URL, headers=auth)
    assert response.status_code == 202
    assert response.json() == ACCEPTED


def test_resumen_notificador_caido_202(client, auth, frozen_now, sent, monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("x")

    monkeypatch.setattr(notifier.httpx, "post", boom)
    assert client.post(URL, headers=auth).status_code == 202


def test_resumen_sin_clave_401(client, sent):
    assert client.post(URL).status_code == 401
    assert client.post(URL, headers={"X-API-Key": "otra"}).status_code == 401
    assert sent == []
