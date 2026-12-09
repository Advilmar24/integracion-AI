"""Herramientas de solo lectura de Jarvis: consultan el backend por GET con X-API-Key."""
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


TOOLS = [ventas_del_dia, productos_con_stock_bajo, consultar_stock, productos_mas_vendidos]
