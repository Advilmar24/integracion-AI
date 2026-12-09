import pytest

from conftest import API_KEY, DEMO

NO_KEY = {"detail": "Falta la clave o es incorrecta"}
GASEOSA = {"name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2500, "stock": 24, "min_stock": 10}
JUGO = {"name": "Jugo 300 ml", "category": "Bebidas", "price": 2000, "stock": 20, "min_stock": 5}

PROTECTED = [
    ("GET", "/api/products", None),
    ("GET", "/api/products/low-stock", None),
    ("POST", "/api/products", JUGO),
    ("PUT", "/api/products/1", GASEOSA),
    ("DELETE", "/api/products/1", None),
    ("POST", "/api/sales", DEMO),
    ("GET", "/api/sales", None),
    ("GET", "/api/summary/today", None),
    ("GET", "/api/reports/top-products", None),
    ("POST", "/api/notifications/daily-summary", None),
]
BAD_KEYS = [
    None,
    {"X-API-Key": "otra"},
    {"X-API-Key": API_KEY.upper()},
    {"X-API-Key": "cláve".encode("utf-8")},
]


def test_health_sin_clave(anon):
    response = anon.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("method,path,body", PROTECTED)
@pytest.mark.parametrize("headers", BAD_KEYS, ids=["sin", "otra", "mayusculas", "no-ascii"])
def test_ruta_protegida_401(anon, method, path, body, headers):
    response = anon.request(method, path, json=body, headers=headers)
    assert response.status_code == 401
    assert response.json() == NO_KEY


def test_clave_valida_pasa(api):
    assert api.get("/api/products").status_code == 200


def test_clave_gana_a_cuerpo_invalido(anon, snapshot):
    before = snapshot()
    assert anon.post("/api/products", json={**JUGO, "price": 0}).status_code == 401
    assert anon.post("/api/sales", json={"payment_method": "efectivo", "items": []}).status_code == 401
    assert anon.get("/api/reports/top-products", params={"limit": 0}).status_code == 401
    assert anon.put("/api/products/abc", json=GASEOSA).status_code == 401
    assert snapshot() == before


def test_delete_sin_clave_no_desactiva(anon, db):
    assert anon.delete("/api/products/1").status_code == 401
    assert db.execute("SELECT active FROM products WHERE id = 1").fetchone()[0] is True


@pytest.mark.parametrize("path", ["/api/no-existe", "/foo"])
def test_ruta_inexistente_404(anon, path):
    response = anon.get(path)
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


@pytest.mark.parametrize("method,path", [("PATCH", "/api/products/1"), ("PUT", "/api/products")])
def test_metodo_no_permitido_405(anon, method, path):
    response = anon.request(method, path)
    assert response.status_code == 405
    assert response.json() == {"detail": "Method Not Allowed"}


def test_preflight_origen_permitido(anon):
    response = anon.options(
        "/api/products",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "x-api-key",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_401_lleva_cabecera_cors(anon):
    response = anon.get("/api/products", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_origen_no_permitido_sin_cabecera(anon):
    response = anon.options(
        "/api/products",
        headers={
            "Origin": "http://evil.test",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "x-api-key",
        },
    )
    assert "access-control-allow-origin" not in response.headers
