"""Reglas de negocio de las ventas: una venta = una transacción."""
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from app import dates
from app.models import Sale, SaleItem
from app.repositories import products as product_repo
from app.repositories import sales as sale_repo
from app.schemas import MAX_INT, SaleCreate, SaleItemIn
from app.services.products import ProductNotFound


class InsufficientStock(Exception):
    def __init__(self, name: str, available: int) -> None:
        super().__init__(f"Stock insuficiente: {name} (disponible {available})")


class SaleTotalTooLarge(Exception):
    def __init__(self) -> None:
        super().__init__("Datos inválidos: el total de la venta supera el máximo permitido")


@dataclass(frozen=True)
class SaleLine:
    product_id: int
    name: str
    quantity: int
    unit_price: int
    subtotal: int


@dataclass(frozen=True)
class LowStockProduct:
    id: int
    name: str
    stock: int
    min_stock: int


@dataclass(frozen=True)
class SaleResult:
    sale_id: int
    total: int
    created_at: datetime
    payment_method: str
    items: list[SaleLine]
    low_stock: list[LowStockProduct]


def aggregate_items(items: Iterable[SaleItemIn]) -> dict[int, int]:
    """Suma las cantidades por producto; ids en orden ascendente."""
    totals: dict[int, int] = {}
    for item in items:
        totals[item.product_id] = totals.get(item.product_id, 0) + item.quantity
    return dict(sorted(totals.items()))


def create_sale(db: Session, data: SaleCreate) -> SaleResult:
    quantities = aggregate_items(data.items)  # 1. suma ANTES de validar stock
    try:
        found = product_repo.get_many(db, list(quantities))
        for pid in quantities:  # 2. 404 antes de tocar stock (menor id primero)
            p = found.get(pid)
            if p is None or not p.active:
                raise ProductNotFound(pid)
        lines, low = [], []
        for pid, q in quantities.items():  # 3. orden ascendente de id: evita interbloqueos
            row = product_repo.decrement_stock(db, pid, q)  # UPDATE ... AND active AND stock >= :q
            if row is None:  # 0 filas → releer y decidir 404 o 409
                current = product_repo.get_current(db, pid)
                if current is None or not current.active:
                    raise ProductNotFound(pid)
                raise InsufficientStock(current.name, current.stock)
            subtotal = row.price * q  # 4. precio de la base (RETURNING), nunca del cliente
            lines.append(SaleLine(pid, row.name, q, row.price, subtotal))
            if row.stock <= row.min_stock:
                low.append(LowStockProduct(row.id, row.name, row.stock, row.min_stock))
        total = sum(line.subtotal for line in lines)
        if total > MAX_INT:
            raise SaleTotalTooLarge()
        created_at = dates.now_bogota()
        sale = sale_repo.add_sale(
            db,
            Sale(
                created_at=created_at,
                total=total,
                payment_method=data.payment_method,
                items=[
                    SaleItem(
                        product_id=l.product_id,
                        quantity=l.quantity,
                        unit_price=l.unit_price,
                        subtotal=l.subtotal,
                    )
                    for l in lines
                ],
            ),
        )
        sale_id = sale.id  # leído tras el flush, ANTES del commit
        db.commit()  # 5. ÚNICO commit
    except Exception:
        db.rollback()  # 6. revierte TODOS los descuentos ante cualquier error
        raise
    return SaleResult(sale_id, total, created_at, data.payment_method, lines, low)


def list_sales(db: Session, start: date, end: date) -> list[Sale]:
    return sale_repo.list_between(db, *dates.range_bounds(start, end))
