import asyncio

import httpx
import pytest

from app import tools
from tests.conftest import GASEOSA, LOW_STOCK, SUMMARY, TOP3

DETAIL = "Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD"


def run(tool, args=None):
    return asyncio.run(tool.ainvoke(args or {}))


def ok(data):
    return lambda request: httpx.Response(200, json=data)


def test_ventas_del_dia(backend):
    requests = backend(ok(SUMMARY))
    assert run(tools.ventas_del_dia) == SUMMARY
    assert len(requests) == 1
    r = requests[0]
    assert r.method == "GET"
    assert str(r.url) == "http://backend.test/api/summary/today"
    assert r.headers["X-API-Key"] == "clave-test"


def test_stock_bajo(backend):
    requests = backend(ok(LOW_STOCK))
    assert run(tools.productos_con_stock_bajo) == LOW_STOCK
    assert requests[0].url.path == "/api/products/low-stock"


def test_stock_bajo_vacio(backend):
    backend(ok([]))
    assert run(tools.productos_con_stock_bajo) == []


def test_consultar_stock(backend):
    requests = backend(ok([GASEOSA]))
    assert run(tools.consultar_stock, {"nombre": "gaseosas"}) == [GASEOSA]
    assert requests[0].url.path == "/api/products"
    assert dict(requests[0].url.params) == {"name": "gaseosas"}


def test_consultar_stock_sin_resultados(backend):
    backend(ok([]))
    assert run(tools.consultar_stock, {"nombre": "cerveza"}) == []


def test_consultar_stock_nombre_vacio_no_llama(backend):
    requests = backend(ok([]))
    assert run(tools.consultar_stock, {"nombre": "   "}) == "Falta el nombre del producto."
    assert requests == []


def test_mas_vendidos_por_defecto(backend):
    requests = backend(ok(TOP3[:1]))
    assert run(tools.productos_mas_vendidos) == TOP3[:1]
    assert requests[0].url.path == "/api/reports/top-products"
    assert dict(requests[0].url.params) == {"limit": "5"}


def test_mas_vendidos_con_fechas(backend):
    requests = backend(ok(TOP3))
    args = {"desde": "2026-12-07", "hasta": "2026-12-08", "limite": 3}
    assert run(tools.productos_mas_vendidos, args) == TOP3
    assert dict(requests[0].url.params) == {"from": "2026-12-07", "to": "2026-12-08", "limit": "3"}


def test_422_del_backend(backend):
    backend(lambda request: httpx.Response(422, json={"detail": DETAIL}))
    assert run(tools.productos_mas_vendidos, {"desde": "x"}) == {"error": DETAIL}


def _raise(exc):
    def handler(request):
        raise exc
    return handler


@pytest.mark.parametrize(
    "handler",
    [
        lambda r: httpx.Response(401, json={"detail": "x"}),
        lambda r: httpx.Response(404, json={"detail": "x"}),
        lambda r: httpx.Response(500),
        lambda r: httpx.Response(503),
        _raise(httpx.ConnectError("caído")),
        _raise(httpx.ReadTimeout("lento")),
    ],
)
def test_errores_son_backend_no_disponible(backend, handler):
    backend(handler)
    with pytest.raises(tools.BackendUnavailable):
        run(tools.ventas_del_dia)


def test_timeout_10_segundos(backend):
    requests = backend(ok(SUMMARY))
    run(tools.ventas_del_dia)
    assert requests[0].extensions["timeout"] == {"connect": 10, "read": 10, "write": 10, "pool": 10}


def test_solo_lectura(backend):
    requests = backend(ok([]))
    run(tools.productos_con_stock_bajo)
    run(tools.consultar_stock, {"nombre": "x"})
    run(tools.productos_mas_vendidos)
    assert all(r.method == "GET" for r in requests)
    assert [t.name for t in tools.TOOLS] == [
        "ventas_del_dia", "productos_con_stock_bajo", "consultar_stock", "productos_mas_vendidos",
    ]
