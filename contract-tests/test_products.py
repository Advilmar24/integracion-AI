import pytest

from conftest import deactivate

JUGO = {"name": "Jugo 300 ml", "category": "Bebidas", "price": 2000, "stock": 20, "min_stock": 5}
GASEOSA = {"name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2500, "stock": 24, "min_stock": 10}
AGUA = {"name": "Agua 600 ml", "category": "Bebidas", "price": 1800, "stock": 30, "min_stock": 10}
PAPAS = {"name": "Papas 45 g", "category": "Snacks", "price": 2200, "stock": 6, "min_stock": 8}
ID_INT = {"detail": "Datos inválidos: id debe ser un número entero"}


def count_rows(db):
    return db.execute("SELECT count(*) FROM products").fetchone()[0]


def test_crear_ejemplo_api(api):
    response = api.post("/api/products", json=JUGO)
    assert response.status_code == 201
    assert response.json() == {**JUGO, "id": 7, "active": True}
    assert list(response.json()) == ["id", "name", "category", "price", "stock", "min_stock", "active"]
    names = [p["name"] for p in api.get("/api/products").json()]
    assert "Jugo 300 ml" in names


def test_crear_sin_min_stock_usa_5(api):
    body = {k: v for k, v in JUGO.items() if k != "min_stock"}
    response = api.post("/api/products", json=body)
    assert response.status_code == 201
    assert response.json()["min_stock"] == 5


def test_crear_recorta_espacios(api):
    response = api.post("/api/products", json={**JUGO, "name": "  Jugo 300 ml  ", "category": " Bebidas "})
    assert response.status_code == 201
    assert response.json()["name"] == "Jugo 300 ml"
    assert response.json()["category"] == "Bebidas"


def test_crear_ignora_id_y_active(api):
    response = api.post("/api/products", json={**JUGO, "id": 99, "active": False})
    assert response.status_code == 201
    assert response.json()["id"] == 7
    assert response.json()["active"] is True


def test_crear_stock_cero_valido(api):
    assert api.post("/api/products", json={**JUGO, "stock": 0}).status_code == 201


@pytest.mark.parametrize("name", ["Gaseosa 400 ml", "gaseosa 400 ML", "Gaseósa  400 ml"])
def test_nombre_repetido_409(api, db, name):
    response = api.post("/api/products", json={**JUGO, "name": name})
    assert response.status_code == 409
    assert response.json() == {"detail": "Ya existe un producto con el nombre «Gaseosa 400 ml»"}
    assert count_rows(db) == 6


def test_nombre_de_inactivo_409(api, db):
    deactivate(db, 5)
    response = api.post("/api/products", json={**JUGO, "name": "Galletas"})
    assert response.status_code == 409
    assert response.json() == {"detail": "Ya existe un producto inactivo con el nombre «Galletas»"}
    assert count_rows(db) == 6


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
    ({"price": "5"}, "Datos inválidos: precio debe ser un número entero"),
    ({"price": 1000.0}, "Datos inválidos: precio debe ser un número entero"),
    ({"price": True}, "Datos inválidos: precio debe ser un número entero"),
    ({"name": 123}, "Datos inválidos: nombre debe ser un texto"),
    ({"name": None}, "Datos inválidos: nombre debe ser un texto"),
    ({"price": 3000000000}, "Datos inválidos: precio debe ser menor o igual que 2147483647"),
    ({"__quitar": "name"}, "Datos inválidos: nombre es obligatorio"),
]


@pytest.mark.parametrize("change,detail", INVALID_CREATE)
def test_crear_invalido_422(api, db, change, detail):
    body = {**JUGO, **change}
    if "__quitar" in body:
        del body[body.pop("__quitar")]
    response = api.post("/api/products", json=body)
    assert response.status_code == 422
    assert response.json() == {"detail": detail}
    assert count_rows(db) == 6


def test_crear_orden_de_validacion(api):
    response = api.post("/api/products", json={"name": "  ", "category": "", "price": 0})
    assert response.json() == {"detail": "Datos inválidos: nombre no puede estar vacío"}


@pytest.mark.parametrize(
    "content,headers,detail",
    [
        ("[]", {"Content-Type": "application/json"}, "Datos inválidos: el cuerpo debe ser un objeto JSON"),
        ("null", {"Content-Type": "application/json"}, "Datos inválidos: el cuerpo debe ser un objeto JSON"),
        ("5", {"Content-Type": "application/json"}, "Datos inválidos: el cuerpo debe ser un objeto JSON"),
        ('"x"', {"Content-Type": "application/json"}, "Datos inválidos: el cuerpo debe ser un objeto JSON"),
        ("", {"Content-Type": "application/json"}, "Datos inválidos: el cuerpo debe ser un objeto JSON"),
        ('{"name": ', {"Content-Type": "application/json"}, "Datos inválidos: el cuerpo no es un JSON válido"),
        ("{} x", {"Content-Type": "application/json"}, "Datos inválidos: el cuerpo no es un JSON válido"),
    ],
)
def test_cuerpo_invalido_422(api, db, content, headers, detail):
    response = api.post("/api/products", content=content, headers=headers)
    assert response.status_code == 422
    assert response.json() == {"detail": detail}
    assert count_rows(db) == 6


def test_cuerpo_solo_espacios_422(api, db):
    # el detalle exacto (objeto o JSON inválido) difiere entre FastAPI y el plan: solo se exige 422 y texto de cuerpo
    response = api.post("/api/products", content="   ", headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert response.json()["detail"] in (
        "Datos inválidos: el cuerpo debe ser un objeto JSON",
        "Datos inválidos: el cuerpo no es un JSON válido",
    )
    assert count_rows(db) == 6


def test_sin_cuerpo_422(api):
    response = api.post("/api/products")
    assert response.status_code == 422
    assert response.json() == {"detail": "Datos inválidos: el cuerpo debe ser un objeto JSON"}


def test_editar_precio(api):
    response = api.put("/api/products/1", json={**GASEOSA, "price": 2300})
    assert response.status_code == 200
    assert response.json()["price"] == 2300
    assert api.get("/api/products").json()[0]["price"] == 2300


def test_editar_conserva_propio_nombre(api):
    response = api.put("/api/products/1", json={**GASEOSA, "name": "GASEOSA 400 ML"})
    assert response.status_code == 200
    assert response.json()["name"] == "GASEOSA 400 ML"


def test_editar_con_nombre_de_otro_409(api, db):
    response = api.put("/api/products/1", json={**GASEOSA, "name": "agua 600 ml"})
    assert response.status_code == 409
    assert response.json() == {"detail": "Ya existe un producto con el nombre «Agua 600 ml»"}
    assert db.execute("SELECT name FROM products WHERE id = 1").fetchone()[0] == "Gaseosa 400 ml"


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
def test_editar_invalido_422(api, db, body, detail):
    response = api.put("/api/products/1", json=body)
    assert response.status_code == 422
    assert response.json() == {"detail": detail}
    row = db.execute("SELECT price, stock, min_stock FROM products WHERE id = 1").fetchone()
    assert tuple(row) == (2500, 24, 10)


def test_editar_inexistente_404(api):
    response = api.put("/api/products/999", json=GASEOSA)
    assert response.status_code == 404
    assert response.json() == {"detail": "Producto no encontrado"}


def test_editar_inactivo_404(api, db):
    deactivate(db, 5)
    body = {"name": "Galletas", "category": "Snacks", "price": 9999, "stock": 5, "min_stock": 10}
    assert api.put("/api/products/5", json=body).status_code == 404
    assert db.execute("SELECT price FROM products WHERE id = 5").fetchone()[0] == 1200


def test_editar_no_cambia_active(api):
    response = api.put("/api/products/1", json={**GASEOSA, "active": False})
    assert response.status_code == 200
    assert response.json()["active"] is True


def test_id_no_entero_422(api):
    for response in (api.put("/api/products/abc", json=GASEOSA), api.delete("/api/products/abc")):
        assert response.status_code == 422
        assert response.json() == ID_INT


def test_id_decimal_422_antes_que_cuerpo(api):
    response = api.put("/api/products/1.5", json={})
    assert response.status_code == 422
    assert response.json() == ID_INT


def test_desactivar(api, db):
    response = api.delete("/api/products/5")
    assert response.status_code == 204
    assert response.content == b""
    assert "Galletas" not in [p["name"] for p in api.get("/api/products").json()]
    row = db.execute("SELECT name, category, price, stock, min_stock, active FROM products WHERE id = 5").fetchone()
    assert tuple(row) == ("Galletas", "Snacks", 1200, 5, 10, False)


def test_desactivar_inexistente_404(api):
    response = api.delete("/api/products/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Producto no encontrado"}


def test_desactivar_dos_veces_404(api):
    assert api.delete("/api/products/5").status_code == 204
    assert api.delete("/api/products/5").status_code == 404


# --- low-stock

def low(api):
    response = api.get("/api/products/low-stock")
    assert response.status_code == 200
    return response.json()


def test_low_stock_datos_prueba(api):
    assert low(api) == [
        {"id": 3, "name": "Papas 45 g", "category": "Snacks", "price": 2200, "stock": 6, "min_stock": 8, "active": True},
        {"id": 5, "name": "Galletas", "category": "Snacks", "price": 1200, "stock": 5, "min_stock": 10, "active": True},
    ]


def test_low_stock_igual_al_minimo_cuenta(api):
    assert api.put("/api/products/2", json={**AGUA, "stock": 10, "min_stock": 10}).status_code == 200
    assert [p["name"] for p in low(api)] == ["Agua 600 ml", "Papas 45 g", "Galletas"]


def test_low_stock_cero_cuenta(api):
    body = {"name": "Jugo 300 ml", "category": "Bebidas", "price": 2000, "stock": 0, "min_stock": 0}
    assert api.post("/api/products", json=body).status_code == 201
    assert "Jugo 300 ml" in [p["name"] for p in low(api)]


def test_reponer_saca_de_la_lista(api):
    assert api.put("/api/products/3", json={**PAPAS, "stock": 9}).status_code == 200
    assert [p["name"] for p in low(api)] == ["Galletas"]


def test_low_stock_inactivo_no_cuenta(api, db):
    deactivate(db, 5)
    assert [p["name"] for p in low(api)] == ["Papas 45 g"]


def test_low_stock_no_es_un_id(api):
    response = api.put("/api/products/low-stock", json=AGUA)
    assert response.status_code == 422
    assert response.json() == ID_INT
    assert api.delete("/api/products/low-stock").status_code == 422
