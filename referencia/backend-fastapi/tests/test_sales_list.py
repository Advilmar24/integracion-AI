from datetime import datetime

import pytest

from app.dates import BOGOTA

URL = "/api/sales"


def test_lista_ventas_de_hoy(client, auth, sales_seed):
    response = client.get(URL, headers=auth)
    assert response.status_code == 200
    sales = response.json()
    assert [s["id"] for s in sales] == list(range(1, 10))
    totals = [8000, 9800, 9300, 10200, 12200, 10000, 6300, 12000, 8600]
    assert [s["total"] for s in sales] == totals
    assert sum(totals) == 86400
    assert [s["payment_method"] for s in sales] == [
        "efectivo", "tarjeta", "efectivo", "transferencia", "efectivo",
        "efectivo", "tarjeta", "transferencia", "efectivo",
    ]
    assert sales[0]["created_at"] == "2026-12-09T00:55:30-05:00"
    assert sales[8]["created_at"] == "2026-12-09T08:19:30-05:00"


def test_detalle_venta_1(client, auth, sales_seed):
    first = client.get(URL, headers=auth).json()[0]
    assert first["items"] == [
        {"product_id": 1, "product_name": "Gaseosa 400 ml", "quantity": 2,
         "unit_price": 2500, "subtotal": 5000},
        {"product_id": 4, "product_name": "Chocolatina", "quantity": 2,
         "unit_price": 1500, "subtotal": 3000},
    ]


def test_precio_conservado(client, auth, frozen_now):
    body = {"payment_method": "efectivo", "items": [{"product_id": 1, "quantity": 2}]}
    assert client.post(URL, json=body, headers=auth).status_code == 201
    put = client.put(
        "/api/products/1",
        json={"name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2700,
              "stock": 22, "min_stock": 10},
        headers=auth,
    )
    assert put.status_code == 200
    sale = client.get(URL, headers=auth).json()[0]
    assert sale["total"] == 5000
    assert sale["items"][0]["unit_price"] == 2500
    assert sale["items"][0]["subtotal"] == 5000


def test_rango_sin_ventas(client, auth, sales_seed):
    response = client.get(URL, params={"from": "2026-12-08", "to": "2026-12-08"}, headers=auth)
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "params",
    [{"from": "2026-12-01"}, {"to": "2026-12-09"}, {"from": "", "to": ""}],
)
def test_fechas_por_defecto(client, auth, sales_seed, params):
    response = client.get(URL, params=params, headers=auth)
    assert response.status_code == 200
    assert len(response.json()) == 9


def test_solo_to_anterior_a_hoy_422(client, auth, frozen_now):
    response = client.get(URL, params={"to": "2026-12-08"}, headers=auth)
    assert response.status_code == 422
    assert response.json() == {
        "detail": "Datos inválidos: la fecha inicial no puede ser posterior a la final"
    }


@pytest.mark.parametrize(
    "params,detail",
    [
        ({"from": "2026-13-01"}, "fecha inicial"),
        ({"from": "2026-02-30"}, "fecha inicial"),
        ({"from": "hoy"}, "fecha inicial"),
        ({"to": "09/12/2026"}, "fecha final"),
    ],
)
def test_fechas_invalidas_422(client, auth, frozen_now, params, detail):
    response = client.get(URL, params=params, headers=auth)
    assert response.status_code == 422
    assert response.json() == {
        "detail": f"Datos inválidos: {detail} debe tener el formato AAAA-MM-DD"
    }


def test_rango_un_dia_incluye_1930(client, auth, frozen_now, add_sale):
    add_sale(datetime(2026, 12, 9, 19, 30, tzinfo=BOGOTA), [(2, 1, 1800)])
    same_day = client.get(URL, params={"from": "2026-12-09", "to": "2026-12-09"}, headers=auth)
    assert [s["created_at"] for s in same_day.json()] == ["2026-12-09T19:30:00-05:00"]
    next_day = client.get(URL, params={"from": "2026-12-10", "to": "2026-12-10"}, headers=auth)
    assert next_day.json() == []


def test_nombre_tras_desactivar(client, auth, frozen_now):
    body = {"payment_method": "efectivo", "items": [{"product_id": 5, "quantity": 1}]}
    assert client.post(URL, json=body, headers=auth).status_code == 201
    assert client.delete("/api/products/5", headers=auth).status_code == 204
    line = client.get(URL, headers=auth).json()[0]["items"][0]
    assert line["product_name"] == "Galletas"
    assert line["unit_price"] == 1200
