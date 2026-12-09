from datetime import timedelta

import pytest

from conftest import FIXED_NOW, deactivate

DEMO = {
    "payment_method": "efectivo",
    "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1},
        {"product_id": 4, "quantity": 3},
    ],
}
URL = "/api/reports/top-products"
TOP5 = [
    {"name": "Gaseosa 400 ml", "units": 11, "revenue": 27500},
    {"name": "Agua 600 ml", "units": 6, "revenue": 10800},
    {"name": "Chocolatina", "units": 5, "revenue": 7500},
    {"name": "Papas 45 g", "units": 4, "revenue": 8800},
    {"name": "Café 250 g", "units": 3, "revenue": 29400},
]


def test_top_limit_1(client, auth, sales_seed):
    response = client.get(URL, params={"limit": 1}, headers=auth)
    assert response.status_code == 200
    assert response.json() == [{"name": "Gaseosa 400 ml", "units": 11, "revenue": 27500}]


def test_top_por_defecto_5(client, auth, sales_seed):
    assert client.get(URL, headers=auth).json() == TOP5


def test_top_limit_10_incluye_galletas(client, auth, sales_seed):
    body = client.get(URL, params={"limit": 10}, headers=auth).json()
    assert len(body) == 6
    assert body[-1] == {"name": "Galletas", "units": 2, "revenue": 2400}


def test_top_despues_de_demo(client, auth, sales_seed):
    assert client.post("/api/sales", json=DEMO, headers=auth).status_code == 201
    assert client.get(URL, params={"limit": 1}, headers=auth).json() == [
        {"name": "Gaseosa 400 ml", "units": 13, "revenue": 32500}
    ]
    assert client.get(URL, headers=auth).json() == [
        {"name": "Gaseosa 400 ml", "units": 13, "revenue": 32500},
        {"name": "Chocolatina", "units": 8, "revenue": 12000},
        {"name": "Agua 600 ml", "units": 6, "revenue": 10800},
        {"name": "Papas 45 g", "units": 5, "revenue": 11000},
        {"name": "Café 250 g", "units": 3, "revenue": 29400},
    ]


def test_top_rango_sin_ventas(client, auth, sales_seed):
    response = client.get(URL, params={"from": "2026-12-08", "to": "2026-12-08"}, headers=auth)
    assert response.status_code == 200
    assert response.json() == []


def test_top_desempate(client, auth, frozen_now, add_sale):
    add_sale(FIXED_NOW - timedelta(hours=1), [(1, 2, 1000), (2, 2, 1000), (4, 2, 1500)])
    body = client.get(URL, headers=auth).json()
    assert body == [
        {"name": "Chocolatina", "units": 2, "revenue": 3000},
        {"name": "Agua 600 ml", "units": 2, "revenue": 2000},
        {"name": "Gaseosa 400 ml", "units": 2, "revenue": 2000},
    ]


def test_top_incluye_inactivos(client, auth, sales_seed, db_session):
    deactivate(db_session, 1)
    body = client.get(URL, params={"limit": 1}, headers=auth).json()
    assert body == [{"name": "Gaseosa 400 ml", "units": 11, "revenue": 27500}]


def test_top_desde_fecha_hasta_hoy(client, auth, sales_seed):
    response = client.get(URL, params={"from": "2026-12-01"}, headers=auth)
    assert response.json() == TOP5


@pytest.mark.parametrize(
    "limit,detail",
    [
        ("0", "Datos inválidos: límite debe ser mayor o igual que 1"),
        ("-3", "Datos inválidos: límite debe ser mayor o igual que 1"),
        ("51", "Datos inválidos: límite debe ser menor o igual que 50"),
        ("abc", "Datos inválidos: límite debe ser un número entero"),
    ],
)
def test_top_limit_invalido_422(client, auth, frozen_now, limit, detail):
    response = client.get(URL, params={"limit": limit}, headers=auth)
    assert response.status_code == 422
    assert response.json() == {"detail": detail}


@pytest.mark.parametrize(
    "params,detail",
    [
        ({"from": "hoy"}, "Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD"),
        ({"to": "09/12/2026"}, "Datos inválidos: fecha final debe tener el formato AAAA-MM-DD"),
        (
            {"from": "2026-12-10", "to": "2026-12-09"},
            "Datos inválidos: la fecha inicial no puede ser posterior a la final",
        ),
    ],
)
def test_top_fechas_invalidas_422(client, auth, frozen_now, params, detail):
    response = client.get(URL, params=params, headers=auth)
    assert response.status_code == 422
    assert response.json() == {"detail": detail}
