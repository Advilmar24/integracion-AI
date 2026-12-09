from datetime import datetime, timezone

from app.dates import BOGOTA
from conftest import FIXED_NOW, deactivate

DEMO = {
    "payment_method": "efectivo",
    "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1},
        {"product_id": 4, "quantity": 3},
    ],
}
URL = "/api/summary/today"


def test_resumen_tras_cargar_datos_p07(client, auth, sales_seed):
    response = client.get(URL, headers=auth)
    assert response.status_code == 200
    assert response.json() == {
        "date": "2026-12-09",
        "total": 86400,
        "sales_count": 9,
        "low_stock_count": 2,
        "by_payment": {"efectivo": 48100, "tarjeta": 16100, "transferencia": 22200},
    }


def test_demo_deja_el_dia_en_98100_p08(client, auth, sales_seed):
    assert client.post("/api/sales", json=DEMO, headers=auth).status_code == 201
    response = client.get(URL, headers=auth)
    assert response.json() == {
        "date": "2026-12-09",
        "total": 98100,
        "sales_count": 10,
        "low_stock_count": 2,
        "by_payment": {"efectivo": 59800, "tarjeta": 16100, "transferencia": 22200},
    }


def test_resumen_sin_ventas_en_cero(client, auth, frozen_now):
    response = client.get(URL, headers=auth)
    assert response.json() == {
        "date": "2026-12-09",
        "total": 0,
        "sales_count": 0,
        "low_stock_count": 2,
        "by_payment": {"efectivo": 0, "tarjeta": 0, "transferencia": 0},
    }


def test_resumen_de_otro_dia(client, auth, sales_seed, set_now):
    set_now(datetime(2026, 12, 10, 10, 0, tzinfo=BOGOTA))
    body = client.get(URL, headers=auth).json()
    assert body["date"] == "2026-12-10"
    assert body["total"] == 0
    assert body["sales_count"] == 0


def test_bordes_del_dia(client, auth, set_now, add_sale):
    set_now(datetime(2026, 12, 9, 12, 0, tzinfo=BOGOTA))
    add_sale(datetime(2026, 12, 8, 23, 59, 59, tzinfo=BOGOTA), [(2, 1, 1000)])
    add_sale(datetime(2026, 12, 9, 0, 0, 0, tzinfo=BOGOTA), [(2, 1, 2000)])
    add_sale(datetime(2026, 12, 9, 19, 30, 0, tzinfo=BOGOTA), [(2, 1, 4000)])
    add_sale(datetime(2026, 12, 9, 23, 59, 59, tzinfo=BOGOTA), [(2, 1, 8000)])
    add_sale(datetime(2026, 12, 10, 0, 0, 0, tzinfo=BOGOTA), [(2, 1, 16000)])
    body = client.get(URL, headers=auth).json()
    assert body["total"] == 14000
    assert body["sales_count"] == 3


def test_fecha_de_colombia_aunque_utc_sea_otro_dia(client, auth, set_now):
    set_now(datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc).astimezone(BOGOTA))
    assert client.get(URL, headers=auth).json()["date"] == "2026-12-09"


def test_low_stock_count_solo_activos(client, auth, frozen_now, db_session):
    deactivate(db_session, 5)
    assert client.get(URL, headers=auth).json()["low_stock_count"] == 1


def test_by_payment_siempre_tres_claves(client, auth, frozen_now, add_sale):
    from datetime import timedelta

    add_sale(FIXED_NOW - timedelta(hours=1), [(2, 1, 1800)], "tarjeta")
    by_payment = client.get(URL, headers=auth).json()["by_payment"]
    assert list(by_payment) == ["efectivo", "tarjeta", "transferencia"]
    assert list(by_payment.values()) == [0, 1800, 0]
