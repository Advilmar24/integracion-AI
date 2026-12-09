from datetime import datetime
from types import SimpleNamespace

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.repositories import products as product_repo
from app.repositories import sales as sale_repo
from app.schemas import SaleCreate, SaleItemIn
from app.services import sales as sale_service
from conftest import FIXED_NOW, deactivate

DEMO = {
    "payment_method": "efectivo",
    "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1},
        {"product_id": 4, "quantity": 3},
    ],
}
GALLETAS_5 = "Stock insuficiente: Galletas (disponible 5)"


def venta(*pairs, payment_method="efectivo"):
    return {
        "payment_method": payment_method,
        "items": [{"product_id": pid, "quantity": q} for pid, q in pairs],
    }


def stock(db_session, product_id):
    db_session.expire_all()
    return db_session.execute(
        text("SELECT stock FROM products WHERE id = :id"), {"id": product_id}
    ).scalar_one()


def post(client, auth, body):
    return client.post("/api/sales", json=body, headers=auth)


def test_vender_2_gaseosas_p04(client, auth, frozen_now, db_session):
    response = post(client, auth, venta((1, 2)))
    assert response.status_code == 201
    body = response.json()
    assert body["total"] == 5000
    assert body["low_stock"] == []
    assert stock(db_session, 1) == 22


def test_venta_demostracion_p08(client, auth, frozen_now, sales_seed, db_session):
    response = post(client, auth, DEMO)
    assert response.status_code == 201
    assert response.json() == {
        "sale_id": 10,
        "total": 11700,
        "created_at": "2026-12-09T09:15:00-05:00",
        "low_stock": [{"id": 3, "name": "Papas 45 g", "stock": 5, "min_stock": 8}],
    }
    assert [stock(db_session, pid) for pid in (1, 3, 4)] == [22, 5, 37]
    lines = db_session.execute(
        text(
            "SELECT product_id, quantity, unit_price, subtotal FROM sale_items "
            "WHERE sale_id = 10 ORDER BY id"
        )
    ).all()
    assert [tuple(r) for r in lines] == [(1, 2, 2500, 5000), (3, 1, 2200, 2200), (4, 3, 1500, 4500)]


def test_ignora_precios_del_cliente(client, auth, frozen_now, db_session):
    body = {
        **DEMO,
        "total": 1,
        "items": [{**i, "unit_price": 1, "subtotal": 1, "price": 1} for i in DEMO["items"]],
    }
    response = post(client, auth, body)
    assert response.status_code == 201
    assert response.json()["total"] == 11700
    prices = db_session.execute(
        text("SELECT unit_price FROM sale_items ORDER BY id")
    ).scalars().all()
    assert prices == [2500, 2200, 1500]


def test_suma_cantidades_repetidas(client, auth, frozen_now, db_session):
    response = post(client, auth, venta((1, 1), (1, 1)))
    assert response.status_code == 201
    assert response.json()["total"] == 5000
    assert stock(db_session, 1) == 22
    lines = db_session.execute(text("SELECT product_id, quantity FROM sale_items")).all()
    assert [tuple(r) for r in lines] == [(1, 2)]


def test_venta_deja_stock_en_cero(client, auth, frozen_now):
    response = post(client, auth, venta((5, 5)))
    assert response.status_code == 201
    assert response.json()["low_stock"] == [
        {"id": 5, "name": "Galletas", "stock": 0, "min_stock": 10}
    ]


def test_stock_igual_al_minimo_cuenta(client, auth, frozen_now):
    response = post(client, auth, venta((2, 20)))
    assert response.status_code == 201
    assert response.json()["low_stock"] == [
        {"id": 2, "name": "Agua 600 ml", "stock": 10, "min_stock": 10}
    ]


def test_low_stock_solo_de_la_venta(client, auth, frozen_now):
    response = post(client, auth, venta((6, 1)))
    assert response.status_code == 201
    assert response.json()["low_stock"] == []


def test_low_stock_ordenado_por_id(client, auth, frozen_now):
    response = post(client, auth, venta((5, 1), (3, 1)))
    assert response.status_code == 201
    assert response.json()["low_stock"] == [
        {"id": 3, "name": "Papas 45 g", "stock": 5, "min_stock": 8},
        {"id": 5, "name": "Galletas", "stock": 4, "min_stock": 10},
    ]


def test_created_at_en_hora_colombia(client, auth, frozen_now, db_session):
    response = post(client, auth, venta((1, 1)))
    assert response.json()["created_at"] == "2026-12-09T09:15:00-05:00"
    stored = db_session.execute(text("SELECT created_at FROM sales")).scalar_one()
    assert stored == FIXED_NOW


def test_sin_stock_409_p05(client, auth, frozen_now, sales_seed, snapshot):
    before = snapshot()
    response = post(client, auth, venta((5, 10)))
    assert response.status_code == 409
    assert response.json() == {"detail": GALLETAS_5}
    assert snapshot() == before
    summary = client.get("/api/summary/today", headers=auth).json()
    assert summary["total"] == 86400
    assert summary["sales_count"] == 9


def test_venta_mixta_409_no_guarda_nada_p06(client, auth, frozen_now, sales_seed, snapshot):
    before = snapshot()
    response = post(client, auth, venta((1, 2), (5, 10)))
    assert response.status_code == 409
    assert response.json() == {"detail": GALLETAS_5}
    after = snapshot()
    assert after == before
    assert after["stock"][1] == 24
    assert after["sales"] == 9 and after["sale_items"] == 16


def test_repetidos_que_superan_stock_409(client, auth, frozen_now, snapshot):
    before = snapshot()
    response = post(client, auth, venta((5, 3), (5, 3)))
    assert response.status_code == 409
    assert response.json()["detail"] == GALLETAS_5
    assert snapshot() == before


@pytest.mark.parametrize("pairs", [[(3, 7), (5, 6)], [(5, 6), (3, 7)]])
def test_varios_insuficientes_nombra_menor_id(client, auth, frozen_now, pairs):
    response = post(client, auth, venta(*pairs))
    assert response.status_code == 409
    assert response.json()["detail"] == "Stock insuficiente: Papas 45 g (disponible 6)"


def test_reintento_tras_409(client, auth, frozen_now, db_session):
    assert post(client, auth, venta((5, 10))).status_code == 409
    assert post(client, auth, venta((5, 5))).status_code == 201
    assert stock(db_session, 5) == 0


def test_producto_inexistente_404(client, auth, frozen_now, snapshot):
    before = snapshot()
    response = post(client, auth, venta((1, 2), (999, 1)))
    assert response.status_code == 404
    assert response.json() == {"detail": "Producto no encontrado (id 999)"}
    assert snapshot() == before


def test_producto_inactivo_404(client, auth, frozen_now, db_session, snapshot):
    deactivate(db_session, 5)
    before = snapshot()
    response = post(client, auth, venta((5, 1)))
    assert response.status_code == 404
    assert response.json()["detail"] == "Producto no encontrado (id 5)"
    assert snapshot() == before


def test_inexistente_gana_a_insuficiente(client, auth, frozen_now):
    response = post(client, auth, venta((5, 10), (999, 1)))
    assert response.status_code == 404
    assert response.json()["detail"] == "Producto no encontrado (id 999)"


def test_desactivado_durante_la_venta_404(client, auth, frozen_now, db_session, monkeypatch):
    deactivate(db_session, 5)
    monkeypatch.setattr(
        product_repo, "get_many", lambda db, ids: {5: SimpleNamespace(id=5, active=True)}
    )
    response = post(client, auth, venta((5, 1)))
    assert response.status_code == 404
    assert response.json()["detail"] == "Producto no encontrado (id 5)"
    assert stock(db_session, 5) == 5


INVALIDOS = [
    ({"items": []}, "Datos inválidos: carrito no puede estar vacío"),
    ("sin_items", "Datos inválidos: carrito es obligatorio"),
    ({"items": {"product_id": 1, "quantity": 1}}, "Datos inválidos: carrito debe ser una lista"),
    ({"items": [{"product_id": 1, "quantity": 0}]}, "Datos inválidos: cantidad debe ser mayor que 0"),
    ({"items": [{"product_id": 1, "quantity": -2}]}, "Datos inválidos: cantidad debe ser mayor que 0"),
    ({"items": [{"product_id": 1, "quantity": 1.5}]}, "Datos inválidos: cantidad debe ser un número entero"),
    ({"items": [{"product_id": 1, "quantity": "2"}]}, "Datos inválidos: cantidad debe ser un número entero"),
    ({"items": [{"product_id": 1}]}, "Datos inválidos: cantidad es obligatorio"),
    ({"items": [{"product_id": "1", "quantity": 1}]}, "Datos inválidos: producto debe ser un número entero"),
    ({"items": [{"product_id": 0, "quantity": 1}]}, "Datos inválidos: producto debe ser mayor o igual que 1"),
    ({"payment_method": "bitcoin"}, "Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia"),
    ({"payment_method": "Efectivo"}, "Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia"),
    ("sin_pago", "Datos inválidos: método de pago es obligatorio"),
    ("lista", "Datos inválidos: el cuerpo debe ser un objeto JSON"),
]


@pytest.mark.parametrize("cambio,detail", INVALIDOS)
def test_datos_invalidos_venta_422(client, auth, frozen_now, snapshot, cambio, detail):
    before = snapshot()
    base = venta((1, 1))
    if cambio == "sin_items":
        body = {"payment_method": "efectivo"}
    elif cambio == "sin_pago":
        body = {"items": base["items"]}
    elif cambio == "lista":
        body = []
    else:
        body = {**base, **cambio}
    response = client.post("/api/sales", json=body, headers=auth)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)
    assert response.json()["detail"] == detail
    assert snapshot() == before


def test_total_supera_maximo_422(client, auth, frozen_now, db_session):
    put = client.put(
        "/api/products/6",
        json={"name": "Café 250 g", "category": "Despensa", "price": 9800,
              "stock": 1000000, "min_stock": 4},
        headers=auth,
    )
    assert put.status_code == 200
    response = post(client, auth, venta((6, 300000)))
    assert response.status_code == 422
    assert response.json()["detail"] == "Datos inválidos: el total de la venta supera el máximo permitido"
    assert stock(db_session, 6) == 1000000
    assert db_session.execute(text("SELECT count(*) FROM sales")).scalar_one() == 0


def test_error_inesperado_revierte_todo(test_engine, frozen_now, db_session, snapshot, monkeypatch):
    def boom(db, sale):
        raise RuntimeError("fallo simulado")

    monkeypatch.setattr(sale_repo, "add_sale", boom)
    before = snapshot()
    with Session(test_engine) as session:
        with pytest.raises(RuntimeError):
            sale_service.create_sale(session, SaleCreate(**DEMO))
    after = snapshot()
    assert after == before
    assert after["stock"][1] == 24 and after["stock"][3] == 6 and after["stock"][4] == 40
    assert after["sales"] == 0


def test_aggregate_items():
    items = [SaleItemIn(product_id=p, quantity=q) for p, q in [(4, 1), (1, 2), (4, 2)]]
    result = sale_service.aggregate_items(items)
    assert result == {1: 2, 4: 3}
    assert list(result) == [1, 4]
