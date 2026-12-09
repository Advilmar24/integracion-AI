import httpx
import pytest

from app import tools
from app.config import settings

SUMMARY = {
    "date": "2026-12-09",
    "total": 86400,
    "sales_count": 9,
    "low_stock_count": 2,
    "by_payment": {"efectivo": 48100, "tarjeta": 16100, "transferencia": 22200},
}
LOW_STOCK = [
    {"id": 3, "name": "Papas 45 g", "category": "Snacks", "price": 2000, "stock": 6, "min_stock": 8, "active": True},
    {"id": 5, "name": "Galletas", "category": "Snacks", "price": 1500, "stock": 5, "min_stock": 10, "active": True},
]
GASEOSA = {"id": 1, "name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2500, "stock": 24,
           "min_stock": 10, "active": True}
TOP3 = [
    {"name": "Gaseosa 400 ml", "units": 11, "revenue": 27500},
    {"name": "Agua 600 ml", "units": 6, "revenue": 10800},
    {"name": "Chocolatina", "units": 5, "revenue": 7500},
]


def _no_simulado(request):
    pytest.fail("petición al backend no simulada")


@pytest.fixture(autouse=True)
def config(monkeypatch):
    monkeypatch.setattr(settings, "api_key", "clave-test")
    monkeypatch.setattr(settings, "backend_url", "http://backend.test")
    monkeypatch.setattr(settings, "llm_model", None)
    monkeypatch.setattr(tools, "_transport", httpx.MockTransport(_no_simulado))


@pytest.fixture
def backend(monkeypatch):
    requests = []

    def set_backend(handler):
        async def wrapper(request):
            requests.append(request)
            result = handler(request)
            if hasattr(result, "__await__"):
                result = await result
            return result

        monkeypatch.setattr(tools, "_transport", httpx.MockTransport(wrapper))
        return requests

    return set_backend
