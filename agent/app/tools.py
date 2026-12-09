"""Herramientas de solo lectura de Jarvis: consultan el backend por GET con X-API-Key."""
import unicodedata

import httpx
from langchain_core.tools import tool

from app.config import settings

TIMEOUT_S = 10
_transport: httpx.AsyncBaseTransport | None = None  # solo las pruebas lo cambian
MISSING_NAME = "Falta el nombre del producto."


class BackendUnavailable(Exception):
    """El backend no respondió bien (red, tiempo o código inesperado)."""


async def api_get(path: str, params: dict | None = None):
    try:
        async with httpx.AsyncClient(
            base_url=settings.backend_url,
            headers={"X-API-Key": settings.api_key or ""},
            timeout=TIMEOUT_S,
            transport=_transport,
        ) as client:
            response = await client.get(path, params=params)
    except httpx.HTTPError as e:
        raise BackendUnavailable(type(e).__name__) from e
    if response.status_code == 200:
        return response.json()
    if response.status_code == 422:
        try:
            detail = response.json().get("detail", "Datos inválidos")
        except Exception:
            detail = "Datos inválidos"
        return {"error": detail}
    raise BackendUnavailable(f"backend {response.status_code}")


@tool
async def ventas_del_dia() -> dict:
    """Resumen de hoy (fecha de Colombia): total vendido en pesos (total), número de ventas (sales_count), productos en
    stock bajo (low_stock_count) y total por método de pago (by_payment). Úsala para preguntas sobre lo vendido hoy."""
    return await api_get("/api/summary/today")


@tool
async def productos_con_stock_bajo() -> list | dict:
    """Productos activos con stock igual o menor a su stock mínimo, con su stock actual. Úsala para saber qué se está
    agotando. Si la lista está vacía, ningún producto está por agotarse."""
    return await api_get("/api/products/low-stock")


@tool
async def consultar_stock(nombre: str) -> list | dict | str:
    """Busca productos activos por nombre y devuelve su stock. Pasa el nombre en singular y con tildes (por ejemplo
    «gaseosa», «café»). Si la lista está vacía, ese producto no está en el inventario. Si hay varias coincidencias,
    nómbralas todas con su stock."""
    if not nombre.strip():
        return MISSING_NAME
    return await api_get("/api/products", {"name": nombre.strip()})


@tool
async def productos_mas_vendidos(desde: str = "", hasta: str = "", limite: int = 5) -> list | dict:
    """Productos más vendidos por unidades (units) en un periodo. desde y hasta son fechas AAAA-MM-DD (días de
    Colombia, ambos incluidos); si se dejan vacías se usa hoy. limite es cuántos productos devolver (1 a 50, por
    defecto 5). Si la lista está vacía, no hubo ventas en ese periodo."""
    params = {"limit": limite}
    if desde.strip():
        params["from"] = desde.strip()
    if hasta.strip():
        params["to"] = hasta.strip()
    return await api_get("/api/reports/top-products", params)


def _plain(text: str) -> str:
    """Minúsculas y sin tildes, para comparar categorías como las escribe la persona."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


@tool
async def listar_productos(categoria: str = "") -> list | dict:
    """Catálogo de productos activos del inventario: id, nombre (name), categoría (category), precio en pesos (price),
    stock y stock mínimo (min_stock), ordenados por id. Úsala para preguntas sobre qué productos hay o se han creado,
    qué categorías existen, precios o el inventario completo. No hay fecha de creación: los de id más alto son los
    agregados más recientemente. categoria (opcional) filtra por categoría, sin importar mayúsculas ni tildes. Si la
    lista está vacía, no hay productos activos (o ninguno de esa categoría)."""
    data = await api_get("/api/products")
    if isinstance(data, list) and categoria.strip():
        wanted = _plain(categoria.strip())
        data = [p for p in data if _plain(str(p.get("category", ""))) == wanted]
    return data


MAX_SALES = 20  # ventas que se pasan al modelo; el resumen cuenta todas

HELP = """Mi Tienda POS es el punto de venta web de una tienda en Colombia, con tres pantallas:
- Vender: se busca el producto, se agrega al carrito, se ajustan cantidades, se elige el método de pago (efectivo,
  tarjeta o transferencia) y se confirma. El total lo calcula el backend con el precio guardado. La venta es todo o
  nada: si un producto no tiene stock suficiente se rechaza completa y no se descuenta nada.
- Inventario: se crean productos (nombre, categoría, precio, stock y stock mínimo, que por defecto es 5), se editan
  y se desactivan; los productos no se borran para no perder el historial de ventas. Un producto está en stock bajo
  cuando su stock es igual o menor a su stock mínimo.
- Jarvis: este asistente. Responde en español con los datos reales de la tienda (ventas, catálogo, stock, más
  vendidos), solo consulta y nunca cambia nada. Se le puede escribir o hablar con el micrófono (Chrome o Edge) y lee
  las respuestas en voz alta con los montos en pesos.
Para entrar se usa la clave de administrador; la sesión se cierra al cerrar la pestaña. "Hoy" es la fecha de Colombia.
Tecnología: frontend en React con Vite (Vercel); backend en Java 21 con Spring Boot y PostgreSQL (Railway); Jarvis en
Python con FastAPI, LangChain y Google Gemini (Railway). Es el proyecto final del SENA, hecho en pareja."""


@tool
async def ventas_del_periodo(desde: str = "", hasta: str = "") -> dict:
    """Ventas registradas en un día o rango, con su detalle. desde y hasta son fechas AAAA-MM-DD (días de Colombia,
    ambos incluidos); si se dejan vacías se usa hoy; para un solo día pon la misma fecha en las dos. Devuelve
    numero_de_ventas, total (pesos), total_por_metodo_de_pago (ya sumados por el sistema: úsalos tal cual) y ventas:
    las más recientes primero, cada una con id, created_at, total, payment_method e items (product_name, quantity,
    subtotal). Úsala para ventas de ayer o de otra fecha, la última venta, qué se vendió en una venta o los métodos de
    pago. Para lo vendido hoy en total prefiere ventas_del_dia."""
    params = {}
    if desde.strip():
        params["from"] = desde.strip()
    if hasta.strip():
        params["to"] = hasta.strip()
    data = await api_get("/api/sales", params)
    if not isinstance(data, list):
        return data  # {"error": ...} si la fecha no es válida
    by_method: dict[str, int] = {}
    for sale in data:
        method = sale.get("payment_method", "")
        by_method[method] = by_method.get(method, 0) + int(sale.get("total", 0))
    recent = sorted(data, key=lambda s: s.get("id", 0), reverse=True)
    result = {
        "numero_de_ventas": len(data),
        "total": sum(int(s.get("total", 0)) for s in data),
        "total_por_metodo_de_pago": by_method,
        "ventas": recent[:MAX_SALES],
    }
    if len(data) > MAX_SALES:
        result["nota"] = f"Se muestran las {MAX_SALES} ventas más recientes de {len(data)}."
    return result


@tool
async def ayuda_del_sistema() -> str:
    """Explica qué es Mi Tienda POS y cómo se usa: pantallas Vender, Inventario y Jarvis, cómo registrar una venta,
    crear, editar o desactivar productos, qué es stock bajo, la voz, la clave y la tecnología del proyecto. Úsala para
    preguntas sobre el programa o sobre cómo hacer algo, no para cifras."""
    return HELP


TOOLS = [
    ventas_del_dia,
    productos_con_stock_bajo,
    consultar_stock,
    productos_mas_vendidos,
    listar_productos,
    ventas_del_periodo,
    ayuda_del_sistema,
]
