import time

from conftest import DEMO, WEBHOOK_SECRET, venta

URL = "/api/notifications/daily-summary"
ACCEPTED = {"detail": "Resumen aceptado para envío"}
BAJOS = [
    {"name": "Papas 45 g", "stock": 6, "min_stock": 8},
    {"name": "Galletas", "stock": 5, "min_stock": 10},
]


def test_demo_envia_sale_y_low_stock(api, wait_events):
    response = api.post("/api/sales", json=DEMO)
    assert response.status_code == 201
    events = wait_events(2)
    time.sleep(0.5)
    events = wait_events(2)
    assert len(events) == 2
    assert [e["json"]["type"] for e in events] == ["sale", "low_stock"]
    for e in events:
        assert e["headers"]["x-webhook-secret"] == WEBHOOK_SECRET
        assert e["headers"]["content-type"].startswith("application/json")
    assert events[0]["json"] == {
        "type": "sale",
        "data": {
            "sale_id": 10,
            "created_at": response.json()["created_at"],
            "payment_method": "efectivo",
            "total": 11700,
            "items": [
                {"name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000},
                {"name": "Papas 45 g", "quantity": 1, "unit_price": 2200, "subtotal": 2200},
                {"name": "Chocolatina", "quantity": 3, "unit_price": 1500, "subtotal": 4500},
            ],
        },
    }
    assert events[1]["json"] == {
        "type": "low_stock",
        "data": {"products": [{"name": "Papas 45 g", "stock": 5, "min_stock": 8}]},
    }


def test_cafe_solo_sale(api, wait_events):
    assert api.post("/api/sales", json=venta((6, 1))).status_code == 201
    wait_events(1)
    time.sleep(0.5)
    events = wait_events(1)
    assert [e["json"]["type"] for e in events] == ["sale"]


def test_409_y_404_no_envian(api, wait_events):
    assert api.post("/api/sales", json=venta((5, 6))).status_code == 409
    assert api.post("/api/sales", json=venta((999, 1))).status_code == 404
    time.sleep(1)
    assert wait_events(1, timeout=0.1) == []


def test_resumen_seed_202(api, wait_events, today):
    response = api.post(URL)
    assert response.status_code == 202
    assert response.json() == ACCEPTED
    events = wait_events(1)
    time.sleep(0.5)
    events = wait_events(1)
    assert len(events) == 1
    assert events[0]["headers"]["x-webhook-secret"] == WEBHOOK_SECRET
    assert events[0]["json"] == {
        "type": "daily_summary",
        "data": {"date": today(), "total": 86400, "sales_count": 9, "low_stock": BAJOS},
    }


def test_resumen_tras_demo(api, wait_events, today):
    assert api.post("/api/sales", json=DEMO).status_code == 201
    wait_events(2)
    time.sleep(0.5)
    assert api.post(URL).status_code == 202
    events = wait_events(3)
    assert len(events) == 3
    assert events[-1]["json"] == {
        "type": "daily_summary",
        "data": {
            "date": today(),
            "total": 98100,
            "sales_count": 10,
            "low_stock": [
                {"name": "Papas 45 g", "stock": 5, "min_stock": 8},
                {"name": "Galletas", "stock": 5, "min_stock": 10},
            ],
        },
    }


def test_resumen_sin_clave_401(anon, wait_events):
    assert anon.post(URL).status_code == 401
    assert anon.post(URL, headers={"X-API-Key": "otra"}).status_code == 401
    time.sleep(0.5)
    assert wait_events(1, timeout=0.1) == []


def test_worker_lento_no_bloquea(api, fake_notifier, wait_events):
    fake_notifier.delay = 6
    start = time.monotonic()
    response = api.post("/api/sales", json=DEMO)
    elapsed = time.monotonic() - start
    assert response.status_code == 201
    assert elapsed < 3
    summary = api.get("/api/summary/today").json()
    assert summary["total"] == 98100
    # deja que el aviso expire (5 s) y se envíe el segundo, para no contaminar la prueba siguiente
    assert len(wait_events(2, timeout=15)) == 2
    time.sleep(1)
