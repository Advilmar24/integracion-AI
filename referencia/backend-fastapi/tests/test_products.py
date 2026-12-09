import pytest
from sqlalchemy import text

from tests.conftest import deactivate

JUGO = {"name": "Jugo 300 ml", "category": "Bebidas", "price": 2000, "stock": 20, "min_stock": 5}
GASEOSA = {
    "name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2500, "stock": 24, "min_stock": 10,
}


def count_rows(db_session):
    return db_session.execute(text("SELECT count(*) FROM products")).scalar_one()


def test_crear_ejemplo_api(client, auth):
    response = client.post("/api/products", json=JUGO, headers=auth)
    assert response.status_code == 201
    assert response.json() == {**JUGO, "id": 7, "active": True}
    names = [p["name"] for p in client.get("/api/products", headers=auth).json()]
    assert "Jugo 300 ml" in names


def test_crear_sin_min_stock_usa_5(client, auth):
    body = {k: v for k, v in JUGO.items() if k != "min_stock"}
    response = client.post("/api/products", json=body, headers=auth)
    assert response.status_code == 201
    assert response.json()["min_stock"] == 5


def test_crear_recorta_espacios(client, auth):
    body = {**JUGO, "name": "  Jugo 300 ml  ", "category": " Bebidas "}
    response = client.post("/api/products", json=body, headers=auth)
    assert response.status_code == 201
    assert response.json()["name"] == "Jugo 300 ml"
    assert response.json()["category"] == "Bebidas"


def test_crear_ignora_id_y_active(client, auth):
    response = client.post(
        "/api/products", json={**JUGO, "id": 99, "active": False}, headers=auth
    )
    assert response.status_code == 201
    assert response.json()["id"] == 7
    assert response.json()["active"] is True


def test_crear_stock_cero_valido(client, auth):
    response = client.post("/api/products", json={**JUGO, "stock": 0}, headers=auth)
    assert response.status_code == 201


@pytest.mark.parametrize("name", ["Gaseosa 400 ml", "gaseosa 400 ML", "Gaseósa  400 ml"])
def test_nombre_repetido_409(client, auth, db_session, name):
    response = client.post("/api/products", json={**JUGO, "name": name}, headers=auth)
    assert response.status_code == 409
    assert response.json() == {"detail": "Ya existe un producto con el nombre «Gaseosa 400 ml»"}
    assert count_rows(db_session) == 6


def test_nombre_de_inactivo_409(client, auth, db_session):
    deactivate(db_session, 5)
    response = client.post("/api/products", json={**JUGO, "name": "Galletas"}, headers=auth)
    assert response.status_code == 409
    assert response.json() == {
        "detail": "Ya existe un producto inactivo con el nombre «Galletas»"
    }
    assert count_rows(db_session) == 6


LONG81 = "a" * 81
LONG41 = "b" * 41
INVALID_CREATE = [
    ({"price": 0}, "Datos inválidos: precio debe ser mayor que 0"),
    ({"stock": -1}, "Datos inválidos: stock debe ser mayor o igual que 0"),
    ({"min_stock": -1}, "Datos inválidos: stock mínimo debe ser mayor o igual que 0"),
    ({"name": "   "}, "Datos inválidos: nombre no puede estar vacío"),
    ({"name": LONG81}, "Datos inválidos: nombre admite máximo 80 caracteres"),
    ({"category": ""}, "Datos inválidos: categoría no puede estar vacío"),
    ({"category": LONG41}, "Datos inválidos: categoría admite máximo 40 caracteres"),
    ({"price": "dos mil"}, "Datos inválidos: precio debe ser un número entero"),
    ({"price": 2500.5}, "Datos inválidos: precio debe ser un número entero"),
    ({"name": None}, "Datos inválidos: nombre es obligatorio"),
    ({"price": 3000000000}, "Datos inválidos: precio debe ser menor o igual que 2147483647"),
]


@pytest.mark.parametrize("change,detail", INVALID_CREATE)
def test_crear_invalido_422(client, auth, db_session, change, detail):
    body = {**JUGO, **change}
    body = {k: v for k, v in body.items() if v is not None}
    response = client.post("/api/products", json=body, headers=auth)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)
    assert response.json() == {"detail": detail}
    assert count_rows(db_session) == 6


def test_cuerpo_no_objeto_422(client, auth):
    response = client.post("/api/products", json=[], headers=auth)
    assert response.status_code == 422
    assert response.json() == {"detail": "Datos inválidos: el cuerpo debe ser un objeto JSON"}
    response = client.post(
        "/api/products",
        content='{"name": ',
        headers={**auth, "Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "Datos inválidos: el cuerpo no es un JSON válido"}


def test_editar_precio(client, auth):
    response = client.put("/api/products/1", json={**GASEOSA, "price": 2300}, headers=auth)
    assert response.status_code == 200
    assert response.json()["price"] == 2300
    products = client.get("/api/products", headers=auth).json()
    assert products[0]["price"] == 2300


def test_editar_conserva_propio_nombre(client, auth):
    response = client.put(
        "/api/products/1", json={**GASEOSA, "name": "GASEOSA 400 ML"}, headers=auth
    )
    assert response.status_code == 200
    assert response.json()["name"] == "GASEOSA 400 ML"


def test_editar_con_nombre_de_otro_409(client, auth, db_session):
    response = client.put(
        "/api/products/1", json={**GASEOSA, "name": "agua 600 ml"}, headers=auth
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Ya existe un producto con el nombre «Agua 600 ml»"}
    name = db_session.execute(text("SELECT name FROM products WHERE id = 1")).scalar_one()
    assert name == "Gaseosa 400 ml"


@pytest.mark.parametrize(
    "body,detail",
    [
        ({**GASEOSA, "price": 0}, "Datos inválidos: precio debe ser mayor que 0"),
        ({**GASEOSA, "stock": -1}, "Datos inválidos: stock debe ser mayor o igual que 0"),
        (
            {k: v for k, v in GASEOSA.items() if k != "min_stock"},
            "Datos inválidos: stock mínimo es obligatorio",
        ),
    ],
)
def test_editar_invalido_422(client, auth, db_session, body, detail):
    response = client.put("/api/products/1", json=body, headers=auth)
    assert response.status_code == 422
    assert response.json() == {"detail": detail}
    row = db_session.execute(
        text("SELECT price, stock, min_stock FROM products WHERE id = 1")
    ).one()
    assert tuple(row) == (2500, 24, 10)


def test_editar_inexistente_404(client, auth):
    response = client.put("/api/products/999", json=GASEOSA, headers=auth)
    assert response.status_code == 404
    assert response.json() == {"detail": "Producto no encontrado"}


def test_editar_inactivo_404(client, auth, db_session):
    deactivate(db_session, 5)
    body = {"name": "Galletas", "category": "Snacks", "price": 9999, "stock": 5, "min_stock": 10}
    response = client.put("/api/products/5", json=body, headers=auth)
    assert response.status_code == 404
    price = db_session.execute(text("SELECT price FROM products WHERE id = 5")).scalar_one()
    assert price == 1200


def test_editar_no_cambia_active(client, auth):
    response = client.put(
        "/api/products/1", json={**GASEOSA, "active": False}, headers=auth
    )
    assert response.status_code == 200
    assert response.json()["active"] is True


def test_id_no_entero_422(client, auth):
    expected = {"detail": "Datos inválidos: id debe ser un número entero"}
    response = client.put("/api/products/abc", json=GASEOSA, headers=auth)
    assert response.status_code == 422
    assert response.json() == expected
    response = client.delete("/api/products/abc", headers=auth)
    assert response.status_code == 422
    assert response.json() == expected


def test_desactivar(client, auth, db_session):
    response = client.delete("/api/products/5", headers=auth)
    assert response.status_code == 204
    assert response.content == b""
    names = [p["name"] for p in client.get("/api/products", headers=auth).json()]
    assert "Galletas" not in names
    row = db_session.execute(
        text("SELECT name, category, price, stock, min_stock, active FROM products WHERE id = 5")
    ).one()
    assert tuple(row) == ("Galletas", "Snacks", 1200, 5, 10, False)


def test_desactivar_inexistente_404(client, auth):
    response = client.delete("/api/products/999", headers=auth)
    assert response.status_code == 404
    assert response.json() == {"detail": "Producto no encontrado"}


def test_desactivar_dos_veces_404(client, auth):
    assert client.delete("/api/products/5", headers=auth).status_code == 204
    assert client.delete("/api/products/5", headers=auth).status_code == 404
