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
    run(tools.listar_productos)
    run(tools.ventas_del_periodo)
    assert all(r.method == "GET" for r in requests)
    assert [t.name for t in tools.TOOLS] == [
        "ventas_del_dia", "productos_con_stock_bajo", "consultar_stock", "productos_mas_vendidos",
        "listar_productos", "ventas_del_periodo", "ayuda_del_sistema",
    ]


CATALOGO = [GASEOSA, *LOW_STOCK]


def test_listar_productos(backend):
    requests = backend(ok(CATALOGO))
    assert run(tools.listar_productos) == CATALOGO
    assert len(requests) == 1
    assert requests[0].method == "GET"
    assert requests[0].url.path == "/api/products"
    assert "name" not in requests[0].url.params


def test_listar_productos_por_categoria_sin_tildes_ni_mayusculas(backend):
    backend(ok(CATALOGO))
    assert run(tools.listar_productos, {"categoria": "SNACKS"}) == LOW_STOCK
    backend(ok([{**GASEOSA, "category": "Lácteos"}]))
    assert len(run(tools.listar_productos, {"categoria": "lacteos"})) == 1


def test_listar_productos_categoria_inexistente(backend):
    backend(ok(CATALOGO))
    assert run(tools.listar_productos, {"categoria": "Ferretería"}) == []


VENTAS = [
    {"id": 7, "created_at": "2026-12-08T10:00:00-05:00", "total": 5000, "payment_method": "efectivo",
     "items": [{"product_id": 1, "product_name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000}]},
    {"id": 9, "created_at": "2026-12-08T18:00:00-05:00", "total": 3000, "payment_method": "tarjeta",
     "items": [{"product_id": 5, "product_name": "Galletas", "quantity": 2, "unit_price": 1500, "subtotal": 3000}]},
    {"id": 8, "created_at": "2026-12-08T12:00:00-05:00", "total": 1500, "payment_method": "efectivo",
     "items": [{"product_id": 5, "product_name": "Galletas", "quantity": 1, "unit_price": 1500, "subtotal": 1500}]},
]


def test_ventas_del_periodo_resumen_y_orden(backend):
    requests = backend(ok(VENTAS))
    r = run(tools.ventas_del_periodo, {"desde": "2026-12-08", "hasta": "2026-12-08"})
    assert requests[0].url.path == "/api/sales"
    assert dict(requests[0].url.params) == {"from": "2026-12-08", "to": "2026-12-08"}
    assert r["numero_de_ventas"] == 3
    assert r["total"] == 9500
    assert r["total_por_metodo_de_pago"] == {"efectivo": 6500, "tarjeta": 3000}
    assert [v["id"] for v in r["ventas"]] == [9, 8, 7]
    assert "nota" not in r


def test_ventas_del_periodo_sin_fechas_y_limite(backend):
    muchas = [{"id": i, "created_at": "", "total": 100, "payment_method": "efectivo", "items": []} for i in range(1, 26)]
    requests = backend(ok(muchas))
    r = run(tools.ventas_del_periodo)
    assert "from" not in requests[0].url.params
    assert r["numero_de_ventas"] == 25 and r["total"] == 2500
    assert len(r["ventas"]) == 20 and r["ventas"][0]["id"] == 25
    assert "20" in r["nota"]


def test_ventas_del_periodo_fecha_invalida(backend):
    backend(lambda request: httpx.Response(422, json={"detail": DETAIL}))
    assert run(tools.ventas_del_periodo, {"desde": "ayer"}) == {"error": DETAIL}


def test_ayuda_del_sistema_no_consulta_backend(backend):
    requests = backend(ok({}))
    texto = run(tools.ayuda_del_sistema)
    assert requests == []
    assert "Vender" in texto and "Inventario" in texto and "stock mínimo" in texto
