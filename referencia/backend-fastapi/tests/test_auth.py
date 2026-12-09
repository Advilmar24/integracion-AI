import pytest
from sqlalchemy import text

from app.config import settings

JUGO = {"name": "Jugo 300 ml", "category": "Bebidas", "price": 2000, "stock": 20, "min_stock": 5}
GASEOSA_COMPLETA = {
    "name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2500, "stock": 24, "min_stock": 10,
}
DEMO = {
    "payment_method": "efectivo",
    "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1},
        {"product_id": 4, "quantity": 3},
    ],
}

PROTECTED_ROUTES = [
    ("GET", "/api/products", None),
    ("GET", "/api/products/low-stock", None),
    ("POST", "/api/products", JUGO),
    ("PUT", "/api/products/1", GASEOSA_COMPLETA),
    ("DELETE", "/api/products/1", None),
    ("POST", "/api/sales", DEMO),
    ("GET", "/api/sales", None),
    ("GET", "/api/summary/today", None),
    ("GET", "/api/reports/top-products", None),
    ("POST", "/api/notifications/daily-summary", None),
]
ERROR = {"detail": "Falta la clave o es incorrecta"}


@pytest.mark.parametrize("method,url,body", PROTECTED_ROUTES)
def test_sin_clave_401(client, method, url, body):
    response = client.request(method, url, json=body)
    assert response.status_code == 401
    assert response.json() == ERROR


@pytest.mark.parametrize("key", ["otra", "CLAVE-DE-PRUEBA", "clave de-prueba"])
@pytest.mark.parametrize("method,url,body", PROTECTED_ROUTES)
def test_clave_incorrecta_401(client, method, url, body, key):
    response = client.request(method, url, json=body, headers={"X-API-Key": key})
    assert response.status_code == 401
    assert response.json() == ERROR


def test_sin_clave_y_datos_invalidos_401(client):
    response = client.post("/api/products", json={**JUGO, "price": 0})
    assert response.status_code == 401


@pytest.mark.parametrize("configured", [None, ""])
@pytest.mark.parametrize("header", ["", "clave-de-prueba"])
def test_servidor_sin_clave_configurada_401(client, monkeypatch, configured, header):
    monkeypatch.setattr(settings, "api_key", configured)
    response = client.get("/api/products", headers={"X-API-Key": header})
    assert response.status_code == 401


def test_clave_no_ascii_no_falla(client):
    response = client.get("/api/products", headers={"X-API-Key": "cláve".encode("utf-8")})
    assert response.status_code == 401


def test_sin_clave_no_modifica(client, db_session):
    response = client.delete("/api/products/1")
    assert response.status_code == 401
    active = db_session.execute(text("SELECT active FROM products WHERE id = 1")).scalar_one()
    assert active is True


def test_clave_correcta_200(client, auth):
    response = client.get("/api/products", headers=auth)
    assert response.status_code == 200
    assert len(response.json()) == 6


def test_health_sigue_sin_clave(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_venta_sin_clave_no_descuenta(client, snapshot):
    before = snapshot()
    response = client.post("/api/sales", json=DEMO)
    assert response.status_code == 401
    assert response.json() == ERROR
    assert snapshot() == before


def test_venta_sin_clave_y_carrito_vacio_401(client):
    response = client.post("/api/sales", json={"payment_method": "efectivo", "items": []})
    assert response.status_code == 401


def test_top_sin_clave_y_limit_invalido_401(client):
    response = client.get("/api/reports/top-products", params={"limit": 0})
    assert response.status_code == 401
