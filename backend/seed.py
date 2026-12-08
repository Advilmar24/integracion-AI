"""Carga los datos de prueba: python seed.py --reset (borra todo)."""
import sys
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import dates
from app.models import Base, Product, Sale, SaleItem

PRODUCTS: list[dict] = [
    {"name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2500, "stock": 24, "min_stock": 10},
    {"name": "Agua 600 ml", "category": "Bebidas", "price": 1800, "stock": 30, "min_stock": 10},
    {"name": "Papas 45 g", "category": "Snacks", "price": 2200, "stock": 6, "min_stock": 8},
    {"name": "Chocolatina", "category": "Dulces", "price": 1500, "stock": 40, "min_stock": 15},
    {"name": "Galletas", "category": "Snacks", "price": 1200, "stock": 5, "min_stock": 10},
    {"name": "Café 250 g", "category": "Despensa", "price": 9800, "stock": 12, "min_stock": 4},
]

SALES: list[dict] = [
    {"payment_method": "efectivo", "items": [("Gaseosa 400 ml", 2), ("Chocolatina", 2)], "total": 8000},
    {"payment_method": "tarjeta", "items": [("Café 250 g", 1)], "total": 9800},
    {"payment_method": "efectivo", "items": [("Gaseosa 400 ml", 3), ("Agua 600 ml", 1)], "total": 9300},
    {"payment_method": "transferencia", "items": [("Agua 600 ml", 2), ("Papas 45 g", 3)], "total": 10200},
    {"payment_method": "efectivo", "items": [("Café 250 g", 1), ("Galletas", 2)], "total": 12200},
    {"payment_method": "efectivo", "items": [("Gaseosa 400 ml", 4)], "total": 10000},
    {"payment_method": "tarjeta", "items": [("Chocolatina", 3), ("Agua 600 ml", 1)], "total": 6300},
    {"payment_method": "transferencia", "items": [("Café 250 g", 1), ("Papas 45 g", 1)], "total": 12000},
    {"payment_method": "efectivo", "items": [("Gaseosa 400 ml", 2), ("Agua 600 ml", 2)], "total": 8600},
]

USAGE = "Uso: python seed.py --reset  (borra todos los datos y carga los datos de prueba)"


def insert_sales(session: Session, now: datetime) -> int:
    """Inserta las 9 ventas con el ORM, sin tocar stock ni hacer commit."""
    if now.tzinfo is None:
        raise ValueError("now debe tener zona horaria")
    now = now.astimezone(dates.BOGOTA)
    inicio = dates.day_start(now.date())
    products = {p.name: p for p in session.scalars(select(Product))}
    for i, data in enumerate(SALES, start=1):
        created_at = (inicio + (now - inicio) * i / 10).replace(microsecond=0)
        items = []
        for name, quantity in data["items"]:
            product = products[name]
            items.append(
                SaleItem(
                    product_id=product.id,
                    quantity=quantity,
                    unit_price=product.price,
                    subtotal=product.price * quantity,
                )
            )
        total = sum(item.subtotal for item in items)
        assert total == data["total"], f"Total de la venta {i}: {total} != {data['total']}"
        session.add(
            Sale(
                created_at=created_at,
                total=total,
                payment_method=data["payment_method"],
                items=items,
            )
        )
    session.flush()
    return len(SALES)


def reset_database(engine, now: datetime | None = None) -> int:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        for data in PRODUCTS:
            session.add(Product(**data, active=True))
        session.flush()
        insert_sales(session, now or dates.now_bogota())
        session.commit()
    return len(PRODUCTS)


def main(argv: list[str]) -> int:
    from app.database import engine

    if argv != ["--reset"]:
        print(USAGE)
        return 2
    if engine is None:
        print("Falta DATABASE_URL", file=sys.stderr)
        return 1
    count = reset_database(engine)
    print(f"Base de datos reiniciada: {count} productos y {len(SALES)} ventas cargados.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
