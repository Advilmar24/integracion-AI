"""Rutas de notificaciones por correo (spec 005)."""
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import require_api_key
from app.services import notifier
from app.services import reports as report_service

router = APIRouter(
    prefix="/api/notifications", tags=["notifications"], dependencies=[Depends(require_api_key)]
)
ACCEPTED = {"detail": "Resumen aceptado para envío"}


@router.post("/daily-summary", status_code=202)
def post_daily_summary(background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> dict:
    data = report_service.get_daily_summary_data(db)
    background_tasks.add_task(notifier.send_event, "daily_summary", data)
    return ACCEPTED
