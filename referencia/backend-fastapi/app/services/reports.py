"""Reportes: resumen del día y más vendidos."""
from datetime import date

from sqlalchemy.orm import Session

from app import dates
from app.repositories import products as product_repo
from app.repositories import sales as sale_repo


def get_today_summary(db: Session) -> dict:
    today = dates.today_bogota()
    by_payment = {"efectivo": 0, "tarjeta": 0, "transferencia": 0}
    count = 0
    for r in sale_repo.totals_by_payment(db, *dates.range_bounds(today, today)):
        by_payment[r.payment_method] = int(r.total)
        count += int(r.count)
    return {
        "date": today.isoformat(),
        "total": sum(by_payment.values()),
        "sales_count": count,
        "low_stock_count": len(product_repo.list_low_stock(db)),
        "by_payment": by_payment,
    }


def get_daily_summary_data(db: Session) -> dict:
    summary = get_today_summary(db)
    return {
        "date": summary["date"],
        "total": summary["total"],
        "sales_count": summary["sales_count"],
        "low_stock": [
            {"name": p.name, "stock": p.stock, "min_stock": p.min_stock}
            for p in product_repo.list_low_stock(db)
        ],
    }


def get_top_products(db: Session, start: date, end: date, limit: int) -> list[dict]:
    rows = sale_repo.top_products(db, *dates.range_bounds(start, end), limit)
    return [{"name": r.name, "units": int(r.units), "revenue": int(r.revenue)} for r in rows]
