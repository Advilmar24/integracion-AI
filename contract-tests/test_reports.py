from datetime import timedelta

import pytest

from conftest import DEMO, day_start_bogota, deactivate

URL = "/api/reports/top-products"
SALES = "/api/sales"
SUMMARY = "/api/summary/today"
TOP5 = [
    {"name": "Gaseosa 400 ml", "units": 11, "revenue": 27500},
    {"name": "Agua 600 ml", "units": 6, "revenue": 10800},
    {"name": "Chocolatina", "units": 5, "revenue": 7500},
    {"name": "Papas 45 g", "units": 4, "revenue": 8800},
    {"name": "Café 250 g", "units": 3, "revenue": 29400},
]


def yesterday(today):
    return (day_start_bogota() - timedelta(days=1)).date().isoformat()


# --- resumen

def test_resumen_tras_cargar_datos_p07(api, today):
    response = api.get(SUMMARY)
    assert response.status_code == 200
    assert response.json() == {
        "date": today(),
        "total": 86400,
        "sales_count": 9,
        "low_stock_count": 2,
        "by_payment": {"efectivo": 48100, "tarjeta": 16100, "transferencia": 22200},
    }
    assert list(response.json()) == ["date", "total", "sales_count", "low_stock_count", "by_payment"]


def test_demo_deja_el_dia_en_98100_p08(api, today):
    assert api.post("/api/sales", json=DEMO).status_code == 201
    assert api.get(SUMMARY).json() == {
        "date": today(),
        "total": 98100,
        "sales_count": 10,
        "low_stock_count": 2,
        "by_payment": {"efectivo": 59800, "tarjeta": 16100, "transferencia": 22200},
    }


def test_resumen_sin_ventas_tres_claves(api, db):
    db.execute("TRUNCATE sale_items, sales RESTART IDENTITY CASCADE")
    body = api.get(SUMMARY).json()
    assert body["total"] == 0 and body["sales_count"] == 0 and body["low_stock_count"] == 2
    assert list(body["by_payment"]) == ["efectivo", "tarjeta", "transferencia"]
    assert list(body["by_payment"].values()) == [0, 0, 0]


def test_low_stock_count_solo_activos(api, db):
    deactivate(db, 5)
    assert api.get(SUMMARY).json()["low_stock_count"] == 1


def test_bordes_del_dia(api, db, add_sale):
    db.execute("TRUNCATE sale_items, sales RESTART IDENTITY CASCADE")
    start = day_start_bogota()
    add_sale(start - timedelta(seconds=1), [(2, 1, 1000)])
    add_sale(start, [(2, 1, 2000)])
    add_sale(start + timedelta(hours=19, minutes=30), [(2, 1, 4000)])
    add_sale(start + timedelta(hours=23, minutes=59, seconds=59), [(2, 1, 8000)])
    add_sale(start + timedelta(days=1), [(2, 1, 16000)])
    body = api.get(SUMMARY).json()
    assert body["total"] == 14000
    assert body["sales_count"] == 3


# --- top productos

def test_top_limit_1(api):
    assert api.get(URL, params={"limit": 1}).json() == [TOP5[0]]


def test_top_por_defecto_5(api):
    assert api.get(URL).json() == TOP5


def test_top_limit_10_incluye_galletas(api):
    body = api.get(URL, params={"limit": 10}).json()
    assert len(body) == 6
    assert body[-1] == {"name": "Galletas", "units": 2, "revenue": 2400}


def test_top_despues_de_demo(api):
    assert api.post("/api/sales", json=DEMO).status_code == 201
    assert api.get(URL, params={"limit": 1}).json() == [{"name": "Gaseosa 400 ml", "units": 13, "revenue": 32500}]
    assert api.get(URL).json() == [
        {"name": "Gaseosa 400 ml", "units": 13, "revenue": 32500},
        {"name": "Chocolatina", "units": 8, "revenue": 12000},
        {"name": "Agua 600 ml", "units": 6, "revenue": 10800},
        {"name": "Papas 45 g", "units": 5, "revenue": 11000},
        {"name": "Café 250 g", "units": 3, "revenue": 29400},
    ]


def test_top_rango_sin_ventas(api, today):
    y = yesterday(today)
    assert api.get(URL, params={"from": y, "to": y}).json() == []


def test_top_desde_fecha_anterior(api):
    assert api.get(URL, params={"from": "2020-01-01"}).json() == TOP5


def test_top_desempate(api, db, add_sale):
    db.execute("TRUNCATE sale_items, sales RESTART IDENTITY CASCADE")
    add_sale(day_start_bogota(), [(1, 2, 1000), (2, 2, 1000), (4, 2, 1500)])
    assert api.get(URL).json() == [
        {"name": "Chocolatina", "units": 2, "revenue": 3000},
        {"name": "Agua 600 ml", "units": 2, "revenue": 2000},
        {"name": "Gaseosa 400 ml", "units": 2, "revenue": 2000},
    ]


def test_top_incluye_inactivos(api, db):
    deactivate(db, 1)
    assert api.get(URL, params={"limit": 1}).json() == [TOP5[0]]


@pytest.mark.parametrize(
    "limit,detail",
    [
        ("0", "Datos inválidos: límite debe ser mayor o igual que 1"),
        ("-3", "Datos inválidos: límite debe ser mayor o igual que 1"),
        ("51", "Datos inválidos: límite debe ser menor o igual que 50"),
        ("abc", "Datos inválidos: límite debe ser un número entero"),
        ("", "Datos inválidos: límite debe ser un número entero"),
    ],
)
def test_top_limit_invalido_422(api, limit, detail):
    response = api.get(URL, params={"limit": limit})
    assert response.status_code == 422
    assert response.json() == {"detail": detail}


def test_limit_se_valida_antes_que_fechas(api):
    response = api.get(URL, params={"limit": 0, "from": "x"})
    assert response.json() == {"detail": "Datos inválidos: límite debe ser mayor o igual que 1"}


@pytest.mark.parametrize("limit", [" 5", "+3", "1.0"])
def test_top_limit_laxo_200(api, limit):
    assert api.get(URL, params={"limit": limit}).status_code == 200


FECHA_I = "Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD"
FECHA_F = "Datos inválidos: fecha final debe tener el formato AAAA-MM-DD"
ORDEN = "Datos inválidos: la fecha inicial no puede ser posterior a la final"


@pytest.mark.parametrize("path", [URL, SALES])
@pytest.mark.parametrize(
    "params,detail",
    [
        ({"from": "hoy"}, FECHA_I),
        ({"from": "2026-13-01"}, FECHA_I),
        ({"from": "2026-02-30"}, FECHA_I),
        ({"to": "09/12/2026"}, FECHA_F),
        ({"from": "x", "to": "y"}, FECHA_I),
        ({"from": "2026-12-10", "to": "2026-12-09"}, ORDEN),
    ],
)
def test_fechas_invalidas_422(api, path, params, detail):
    response = api.get(path, params=params)
    assert response.status_code == 422
    assert response.json() == {"detail": detail}


@pytest.mark.parametrize("path", [URL, SALES])
def test_solo_to_ayer_422(api, today, path):
    response = api.get(path, params={"to": yesterday(today)})
    assert response.status_code == 422
    assert response.json() == {"detail": ORDEN}


# --- lista de ventas

def test_lista_ventas_de_hoy(api, today):
    sales = api.get(SALES).json()
    assert [s["id"] for s in sales] == list(range(1, 10))
    totals = [8000, 9800, 9300, 10200, 12200, 10000, 6300, 12000, 8600]
    assert [s["total"] for s in sales] == totals
    assert [s["payment_method"] for s in sales] == [
        "efectivo", "tarjeta", "efectivo", "transferencia", "efectivo",
        "efectivo", "tarjeta", "transferencia", "efectivo",
    ]
    assert list(sales[0]) == ["id", "created_at", "total", "payment_method", "items"]
    assert all(s["created_at"].startswith(today()) and s["created_at"].endswith("-05:00") for s in sales)
    stamps = [s["created_at"] for s in sales]
    assert stamps == sorted(stamps)


def test_detalle_venta_1(api):
    first = api.get(SALES).json()[0]
    assert first["items"] == [
        {"product_id": 1, "product_name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000},
        {"product_id": 4, "product_name": "Chocolatina", "quantity": 2, "unit_price": 1500, "subtotal": 3000},
    ]
    assert list(first["items"][0]) == ["product_id", "product_name", "quantity", "unit_price", "subtotal"]


def test_precio_conservado(api, db):
    assert api.post(SALES, json={"payment_method": "efectivo", "items": [{"product_id": 1, "quantity": 2}]}).status_code == 201
    put = api.put(
        "/api/products/1",
        json={"name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2700, "stock": 22, "min_stock": 10},
    )
    assert put.status_code == 200
    sale = api.get(SALES).json()[-1]
    assert sale["id"] == 10
    assert sale["total"] == 5000
    assert sale["items"][0]["unit_price"] == 2500
    assert sale["items"][0]["subtotal"] == 5000


def test_rango_sin_ventas(api, today):
    y = yesterday(today)
    assert api.get(SALES, params={"from": y, "to": y}).json() == []


def test_fechas_por_defecto(api, today):
    for params in ({"from": "2020-01-01"}, {"to": today()}, {"from": "", "to": ""}, {"from": " ", "to": " "}):
        response = api.get(SALES, params=params)
        assert response.status_code == 200
        assert len(response.json()) == 9


def test_rango_un_dia_incluye_1930(api, db, add_sale, today):
    db.execute("TRUNCATE sale_items, sales RESTART IDENTITY CASCADE")
    add_sale(day_start_bogota() + timedelta(hours=19, minutes=30), [(2, 1, 1800)])
    t = today()
    same_day = api.get(SALES, params={"from": t, "to": t}).json()
    assert [s["created_at"] for s in same_day] == [f"{t}T19:30:00-05:00"]
    tomorrow = (day_start_bogota() + timedelta(days=1)).date().isoformat()
    assert api.get(SALES, params={"from": tomorrow, "to": tomorrow}).json() == []


def test_nombre_tras_desactivar(api):
    assert api.post(SALES, json={"payment_method": "efectivo", "items": [{"product_id": 5, "quantity": 1}]}).status_code == 201
    assert api.delete("/api/products/5").status_code == 204
    line = api.get(SALES).json()[-1]["items"][0]
    assert line["product_name"] == "Galletas"
    assert line["unit_price"] == 1200
