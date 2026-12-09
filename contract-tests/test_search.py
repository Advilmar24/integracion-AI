import pytest

from conftest import deactivate

ALL = ["Gaseosa 400 ml", "Agua 600 ml", "Papas 45 g", "Chocolatina", "Galletas", "Café 250 g"]


def names(response):
    assert response.status_code == 200
    return [p["name"] for p in response.json()]


def test_catalogo_6_activos_en_orden(api):
    data = api.get("/api/products").json()
    assert [p["id"] for p in data] == [1, 2, 3, 4, 5, 6]
    assert data[0] == {
        "id": 1, "name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2500,
        "stock": 24, "min_stock": 10, "active": True,
    }


@pytest.mark.parametrize(
    "term,expected",
    [
        ("gase", ["Gaseosa 400 ml"]),
        ("AGUA", ["Agua 600 ml"]),
        ("400", ["Gaseosa 400 ml"]),
        ("ga", ["Gaseosa 400 ml", "Galletas"]),
        ("gas", ["Gaseosa 400 ml"]),
        ("cafe", ["Café 250 g"]),
        ("CAFÉ", ["Café 250 g"]),
        ("café", ["Café 250 g"]),
        ("cafes", ["Café 250 g"]),
        ("galleta", ["Galletas"]),
        ("galletas", ["Galletas"]),
        ("gaseosas", ["Gaseosa 400 ml"]),
        ("xyz", []),
        ("%", []),
        ("_", []),
        ("'", []),
        ('"', []),
    ],
)
def test_busqueda(api, term, expected):
    assert names(api.get("/api/products", params={"name": term})) == expected


@pytest.mark.parametrize("term", ["", "   "])
def test_filtro_vacio_devuelve_todo(api, term):
    assert names(api.get("/api/products", params={"name": term})) == ALL


def test_inactivo_no_aparece(api, db):
    deactivate(db, 5)
    assert "Galletas" not in names(api.get("/api/products"))
    assert names(api.get("/api/products", params={"name": "galle"})) == []
