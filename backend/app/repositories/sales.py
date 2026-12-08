"""Acceso a las tablas sales y sale_items. Nunca hace commit."""
from datetime import datetime

from sqlalchemy import Row, func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Product, Sale, SaleItem


def add_sale(db: Session, sale: Sale) -> Sale:
    db.add(sale)
    db.flush()
    return sale


def list_between(db: Session, start: datetime, end: datetime) -> list[Sale]:
    stmt = (
        select(Sale)
        .where(Sale.created_at >= start, Sale.created_at < end)
        .order_by(Sale.created_at, Sale.id)
        .options(selectinload(Sale.items).selectinload(SaleItem.product))
    )
    return list(db.scalars(stmt))


def totals_by_payment(db: Session, start: datetime, end: datetime) -> list[Row]:
    stmt = (
        select(
            Sale.payment_method,
            func.sum(Sale.total).label("total"),
            func.count().label("count"),
        )
        .where(Sale.created_at >= start, Sale.created_at < end)
        .group_by(Sale.payment_method)
    )
    return list(db.execute(stmt))


def top_products(db: Session, start: datetime, end: datetime, limit: int) -> list[Row]:
    units = func.sum(SaleItem.quantity)
    revenue = func.sum(SaleItem.subtotal)
    stmt = (
        select(Product.name, units.label("units"), revenue.label("revenue"))
        .select_from(SaleItem)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .join(Product, SaleItem.product_id == Product.id)
        .where(Sale.created_at >= start, Sale.created_at < end)
        .group_by(Product.id, Product.name)
        .order_by(units.desc(), revenue.desc(), Product.name.asc())
        .limit(limit)
    )
    return list(db.execute(stmt))
