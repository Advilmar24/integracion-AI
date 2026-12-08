"""Acceso a la tabla products. Nunca hace commit."""
from sqlalchemy import Row, select, update
from sqlalchemy.orm import Session

from app.models import Product


def get_by_id(db: Session, product_id: int) -> Product | None:
    return db.get(Product, product_id)


def list_active(db: Session) -> list[Product]:
    stmt = select(Product).where(Product.active.is_(True)).order_by(Product.id)
    return list(db.scalars(stmt))


def list_all(db: Session) -> list[Product]:
    return list(db.scalars(select(Product).order_by(Product.id)))


def list_low_stock(db: Session) -> list[Product]:
    stmt = (
        select(Product)
        .where(Product.active.is_(True), Product.stock <= Product.min_stock)
        .order_by(Product.id)
    )
    return list(db.scalars(stmt))


def add(db: Session, product: Product) -> Product:
    db.add(product)
    db.flush()
    return product


def get_many(db: Session, ids: list[int]) -> dict[int, Product]:
    """Productos por id, en cualquier estado."""
    stmt = select(Product).where(Product.id.in_(ids))
    return {p.id: p for p in db.scalars(stmt)}


def decrement_stock(db: Session, product_id: int, quantity: int) -> Row | None:
    """Descuento condicional; None si el producto no está activo o no alcanza."""
    stmt = (
        update(Product)
        .where(
            Product.id == product_id,
            Product.active.is_(True),
            Product.stock >= quantity,
        )
        .values(stock=Product.stock - quantity)
        .returning(Product.id, Product.name, Product.price, Product.stock, Product.min_stock)
        .execution_options(synchronize_session=False)
    )
    return db.execute(stmt).one_or_none()


def get_current(db: Session, product_id: int) -> Row | None:
    """Lee la base (columnas, no la entidad) para decidir entre 404 y 409."""
    stmt = select(Product.name, Product.stock, Product.active).where(Product.id == product_id)
    return db.execute(stmt).one_or_none()
