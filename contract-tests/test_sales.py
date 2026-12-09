import re
import threading

import pytest

from conftest import DEMO, deactivate, venta

GALLETAS_5 = "Stock insuficiente: Galletas (disponible 5)"


def stock(db, product_id):
    return db.execute("SELECT stock FROM products WHERE id = %s", (product_id,)).fetchone()[0]


def test_vender_2_gaseosas_p04(api, db):
    response = api.post("/api/sales", json=venta((1, 2)))
    assert response.status_code == 201
    body = response.json()
    assert body["total"] == 5000
    assert body["low_stock"] == []
    assert stock(db, 1) == 22


def test_venta_demostracion_p08(api, db, today):
    response = api.post("/api/sales", json=DEMO)
    assert response.status_code == 201
    body = response.json()
    assert list(body) == ["sale_id", "total", "created_at", "low_stock"]
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-05:00", body["created_at"])
    assert body["created_at"][:10] == today()
    assert {k: v for k, v in body.items() if k != "created_at"} == {
        "sale_id": 10,
        "total": 11700,
        "low_stock": [{"id": 3, "name": "Papas 45 g", "stock": 5, "min_stock": 8}],
    }
    assert [stock(db, pid) for pid in (1, 3, 4)] == [22, 5, 37]
    lines = db.execute(
        "SELECT product_id, quantity, unit_price, subtotal FROM sale_items WHERE sale_id = 10 ORDER BY id"
    ).fetchall()
    assert [tuple(r) for r in lines] == [(1, 2, 2500, 5000), (3, 1, 2200, 2200), (4, 3, 1500, 4500)]


def test_ignora_precios_del_cliente(api, db):
    body = {
        **DEMO,
        "total": 1,
        "items": [{**i, "unit_price": 1, "subtotal": 1, "price": 1} for i in DEMO["items"]],
    }
    response = api.post("/api/sales", json=body)
    assert response.status_code == 201
    assert response.json()["total"] == 11700
    prices = [r[0] for r in db.execute("SELECT unit_price FROM sale_items WHERE sale_id = 10 ORDER BY id")]
    assert prices == [2500, 2200, 1500]


def test_suma_cantidades_repetidas(api, db):
    response = api.post("/api/sales", json=venta((1, 1), (1, 1)))
    assert response.status_code == 201
    assert response.json()["total"] == 5000
    assert stock(db, 1) == 22
    lines = db.execute("SELECT product_id, quantity FROM sale_items WHERE sale_id = 10").fetchall()
    assert [tuple(r) for r in lines] == [(1, 2)]


def test_venta_deja_stock_en_cero(api):
    response = api.post("/api/sales", json=venta((5, 5)))
    assert response.status_code == 201
    assert response.json()["low_stock"] == [{"id": 5, "name": "Galletas", "stock": 0, "min_stock": 10}]


def test_stock_igual_al_minimo_cuenta(api):
    response = api.post("/api/sales", json=venta((2, 20)))
    assert response.status_code == 201
    assert response.json()["low_stock"] == [{"id": 2, "name": "Agua 600 ml", "stock": 10, "min_stock": 10}]


def test_low_stock_solo_de_la_venta(api):
    response = api.post("/api/sales", json=venta((6, 1)))
    assert response.status_code == 201
    assert response.json()["low_stock"] == []


def test_low_stock_ordenado_por_id(api):
    response = api.post("/api/sales", json=venta((5, 1), (3, 1)))
    assert response.status_code == 201
    assert response.json()["low_stock"] == [
        {"id": 3, "name": "Papas 45 g", "stock": 5, "min_stock": 8},
        {"id": 5, "name": "Galletas", "stock": 4, "min_stock": 10},
    ]


def test_metodos_de_pago_validos(api, db):
    for method in ("efectivo", "tarjeta", "transferencia"):
        assert api.post("/api/sales", json=venta((2, 1), payment_method=method)).status_code == 201
    rows = db.execute("SELECT payment_method FROM sales WHERE id > 9 ORDER BY id").fetchall()
    assert [r[0] for r in rows] == ["efectivo", "tarjeta", "transferencia"]


def test_sin_stock_409_p05(api, snapshot):
    before = snapshot()
    response = api.post("/api/sales", json=venta((5, 10)))
    assert response.status_code == 409
    assert response.json() == {"detail": GALLETAS_5}
    assert snapshot() == before
    summary = api.get("/api/summary/today").json()
    assert summary["total"] == 86400
    assert summary["sales_count"] == 9


def test_venta_mixta_409_no_guarda_nada_p06(api, snapshot):
    before = snapshot()
    response = api.post("/api/sales", json=venta((1, 2), (5, 10)))
    assert response.status_code == 409
    assert response.json() == {"detail": GALLETAS_5}
    after = snapshot()
    assert after == before
    assert after["stock"][1] == 24
    assert after["sales"] == 9 and after["sale_items"] == 16


def test_repetidos_que_superan_stock_409(api, snapshot):
    before = snapshot()
    response = api.post("/api/sales", json=venta((5, 3), (5, 3)))
    assert response.status_code == 409
    assert response.json()["detail"] == GALLETAS_5
    assert snapshot() == before


@pytest.mark.parametrize("pairs", [[(3, 7), (5, 6)], [(5, 6), (3, 7)]])
def test_varios_insuficientes_nombra_menor_id(api, pairs):
    response = api.post("/api/sales", json=venta(*pairs))
    assert response.status_code == 409
    assert response.json()["detail"] == "Stock insuficiente: Papas 45 g (disponible 6)"


def test_reintento_tras_409(api, db):
    assert api.post("/api/sales", json=venta((5, 10))).status_code == 409
    assert api.post("/api/sales", json=venta((5, 5))).status_code == 201
    assert stock(db, 5) == 0


def test_producto_inexistente_404(api, snapshot):
    before = snapshot()
    response = api.post("/api/sales", json=venta((1, 2), (999, 1)))
    assert response.status_code == 404
    assert response.json() == {"detail": "Producto no encontrado (id 999)"}
    assert snapshot() == before


def test_producto_inactivo_404(api, db, snapshot):
    deactivate(db, 5)
    before = snapshot()
    response = api.post("/api/sales", json=venta((5, 1)))
    assert response.status_code == 404
    assert response.json()["detail"] == "Producto no encontrado (id 5)"
    assert snapshot() == before


def test_inexistente_gana_a_insuficiente(api):
    response = api.post("/api/sales", json=venta((5, 10), (999, 1)))
    assert response.status_code == 404
    assert response.json()["detail"] == "Producto no encontrado (id 999)"


INVALIDOS = [
    ({"items": []}, "Datos inválidos: carrito no puede estar vacío"),
    ("sin_items", "Datos inválidos: carrito es obligatorio"),
    ({"items": {"product_id": 1, "quantity": 1}}, "Datos inválidos: carrito debe ser una lista"),
    ({"items": None}, "Datos inválidos: carrito debe ser una lista"),
    ({"items": [1]}, "Datos inválidos: carrito tiene un valor inválido"),
    ({"items": [{"product_id": 1, "quantity": 0}]}, "Datos inválidos: cantidad debe ser mayor que 0"),
    ({"items": [{"product_id": 1, "quantity": -2}]}, "Datos inválidos: cantidad debe ser mayor que 0"),
    ({"items": [{"product_id": 1, "quantity": 1.5}]}, "Datos inválidos: cantidad debe ser un número entero"),
    ({"items": [{"product_id": 1, "quantity": "2"}]}, "Datos inválidos: cantidad debe ser un número entero"),
    ({"items": [{"product_id": 1, "quantity": 3000000000}]}, "Datos inválidos: cantidad debe ser menor o igual que 2147483647"),
    ({"items": [{"product_id": 1}]}, "Datos inválidos: cantidad es obligatorio"),
    ({"items": [{"product_id": "1", "quantity": 1}]}, "Datos inválidos: producto debe ser un número entero"),
    ({"items": [{"product_id": True, "quantity": 1}]}, "Datos inválidos: producto debe ser un número entero"),
    ({"items": [{"product_id": 0, "quantity": 1}]}, "Datos inválidos: producto debe ser mayor o igual que 1"),
    ({"payment_method": "bitcoin"}, "Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia"),
    ({"payment_method": "Efectivo"}, "Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia"),
    ({"payment_method": None}, "Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia"),
    ("sin_pago", "Datos inválidos: método de pago es obligatorio"),
    ("lista", "Datos inválidos: el cuerpo debe ser un objeto JSON"),
]


@pytest.mark.parametrize("cambio,detail", INVALIDOS)
def test_datos_invalidos_venta_422(api, snapshot, cambio, detail):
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
    response = api.post("/api/sales", json=body)
    assert response.status_code == 422
    assert response.json() == {"detail": detail}
    assert snapshot() == before


def test_total_supera_maximo_422(api, db):
    put = api.put(
        "/api/products/6",
        json={"name": "Café 250 g", "category": "Despensa", "price": 9800, "stock": 1000000, "min_stock": 4},
    )
    assert put.status_code == 200
    response = api.post("/api/sales", json=venta((6, 300000)))
    assert response.status_code == 422
    assert response.json()["detail"] == "Datos inválidos: el total de la venta supera el máximo permitido"
    assert stock(db, 6) == 1000000
    assert db.execute("SELECT count(*) FROM sales").fetchone()[0] == 9


def test_concurrencia_no_vende_de_mas(new_client, db):
    barrier = threading.Barrier(2)
    codes = []

    def worker():
        client = new_client()
        barrier.wait(timeout=10)
        codes.append(client.post("/api/sales", json=venta((5, 3))).status_code)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=20)
    assert sorted(codes) == [201, 409]
    assert stock(db, 5) == 2
    assert db.execute("SELECT count(*) FROM sales").fetchone()[0] == 10
