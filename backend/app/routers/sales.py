"""Rutas de ventas."""
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import dates
from app.database import get_db
from app.models import Sale
from app.schemas import LowStockOut, SaleCreate, SaleCreatedOut, SaleItemOut, SaleOut
from app.security import require_api_key
from app.services import sales as sale_service
from app.services.products import ProductNotFound
from app.services.sales import InsufficientStock, SaleTotalTooLarge

router = APIRouter(prefix="/api/sales", tags=["sales"], dependencies=[Depends(require_api_key)])


def _to_sale_out(sale: Sale) -> SaleOut:
    return SaleOut(
        id=sale.id,
        created_at=dates.to_bogota_iso(sale.created_at),
        total=sale.total,
        payment_method=sale.payment_method,
        items=[
            SaleItemOut(
                product_id=item.product_id,
                product_name=item.product.name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=item.subtotal,
            )
            for item in sale.items
        ],
    )


@router.post("", response_model=SaleCreatedOut, status_code=201)
def post_sale(data: SaleCreate, db: Session = Depends(get_db)):
    try:
        r = sale_service.create_sale(db, data)
    except ProductNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InsufficientStock as e:
        raise HTTPException(status_code=409, detail=str(e))
    except SaleTotalTooLarge as e:
        raise HTTPException(status_code=422, detail=str(e))
    # Punto de extensión (spec 005): con la venta YA confirmada, aquí se agregarán
    #   background_tasks.add_task(<envío>, "sale", <datos de result>)
    #   y, solo si result.low_stock no está vacío,
    #   background_tasks.add_task(<envío>, "low_stock", {"products": [{"name", "stock", "min_stock"} de result.low_stock]})
    # Nunca dentro de create_sale ni antes del commit. Un fallo del envío no deshace ni bloquea la venta.
    return SaleCreatedOut(
        sale_id=r.sale_id,
        total=r.total,
        created_at=dates.to_bogota_iso(r.created_at),
        low_stock=[LowStockOut(**asdict(p)) for p in r.low_stock],
    )


@router.get("", response_model=list[SaleOut])
def get_sales(
    from_: str | None = Query(None, alias="from"),
    to: str | None = Query(None),
    db: Session = Depends(get_db),
):
    try:
        start, end = dates.resolve_range(from_, to)
    except (dates.InvalidDateParam, dates.InvalidDateRange) as e:
        raise HTTPException(status_code=422, detail=str(e))
    return [_to_sale_out(s) for s in sale_service.list_sales(db, start, end)]
