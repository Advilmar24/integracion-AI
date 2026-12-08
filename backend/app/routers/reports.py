"""Rutas de reportes: resumen del día y más vendidos."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import dates
from app.database import get_db
from app.schemas import SummaryOut, TopProductOut
from app.security import require_api_key
from app.services import reports as report_service

router = APIRouter(tags=["reports"], dependencies=[Depends(require_api_key)])


@router.get("/api/summary/today", response_model=SummaryOut)
def get_summary_today(db: Session = Depends(get_db)):
    return report_service.get_today_summary(db)


@router.get("/api/reports/top-products", response_model=list[TopProductOut])
def get_top_products(
    from_: str | None = Query(None, alias="from"),
    to: str | None = Query(None),
    limit: int = Query(5, ge=1, le=50),
    db: Session = Depends(get_db),
):
    try:
        start, end = dates.resolve_range(from_, to)
    except (dates.InvalidDateParam, dates.InvalidDateRange) as e:
        raise HTTPException(status_code=422, detail=str(e))
    return report_service.get_top_products(db, start, end, limit)
