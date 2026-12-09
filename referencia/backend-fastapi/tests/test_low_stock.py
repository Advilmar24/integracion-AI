from tests.conftest import deactivate

AGUA = {"name": "Agua 600 ml", "category": "Bebidas", "price": 1800, "stock": 30, "min_stock": 10}
PAPAS = {"name": "Papas 45 g", "category": "Snacks", "price": 2200, "stock": 6, "min_stock": 8}


def low(client, auth):
    response = client.get("/api/products/low-stock", headers=auth)
    assert response.status_code == 200
    return response.json()


def test_low_stock_datos_prueba(client, auth):
    data = low(client, auth)
    assert [p["name"] for p in data] == ["Papas 45 g", "Galletas"]
    assert data == [
        {"id": 3, "name": "Papas 45 g", "category": "Snacks", "price": 2200, "stock": 6,
         "min_stock": 8, "active": True},
        {"id": 5, "name": "Galletas", "category": "Snacks", "price": 1200, "stock": 5,
         "min_stock": 10, "active": True},
    ]


def test_stock_igual_al_minimo_cuenta(client, auth):
    response = client.put(
        "/api/products/2", json={**AGUA, "stock": 10, "min_stock": 10}, headers=auth
    )
    assert response.status_code == 200
    assert [p["name"] for p in low(client, auth)] == ["Agua 600 ml", "Papas 45 g", "Galletas"]


def test_stock_cero_cuenta(client, auth):
    body = {"name": "Jugo 300 ml", "category": "Bebidas", "price": 2000, "stock": 0, "min_stock": 0}
    assert client.post("/api/products", json=body, headers=auth).status_code == 201
    assert "Jugo 300 ml" in [p["name"] for p in low(client, auth)]


def test_reponer_saca_de_la_lista(client, auth):
    response = client.put("/api/products/3", json={**PAPAS, "stock": 9}, headers=auth)
    assert response.status_code == 200
    assert [p["name"] for p in low(client, auth)] == ["Galletas"]


def test_inactivo_no_cuenta(client, auth, db_session):
    deactivate(db_session, 5)
    assert [p["name"] for p in low(client, auth)] == ["Papas 45 g"]


def test_low_stock_no_es_un_id(client, auth):
    response = client.put("/api/products/low-stock", json=AGUA, headers=auth)
    assert response.status_code == 422
    assert response.json() == {"detail": "Datos inválidos: id debe ser un número entero"}
