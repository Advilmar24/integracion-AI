"""Único punto que lee el reloj y reglas de los días de Colombia (America/Bogota)."""
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

BOGOTA = ZoneInfo("America/Bogota")
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


class InvalidDateParam(Exception):
    """label: «fecha inicial» o «fecha final»."""

    def __init__(self, label: str) -> None:
        super().__init__(f"Datos inválidos: {label} debe tener el formato AAAA-MM-DD")


class InvalidDateRange(Exception):
    def __init__(self) -> None:
        super().__init__("Datos inválidos: la fecha inicial no puede ser posterior a la final")


def now_bogota() -> datetime:
    return datetime.now(BOGOTA)


def today_bogota() -> date:
    return now_bogota().date()


def day_start(d: date) -> datetime:
    return datetime.combine(d, time.min, tzinfo=BOGOTA)


def range_bounds(start: date, end: date) -> tuple[datetime, datetime]:
    """Límites [inicio, fin) de los días start..end, ambos incluidos."""
    return day_start(start), day_start(end + timedelta(days=1))


def to_bogota_iso(dt: datetime) -> str:
    return dt.astimezone(BOGOTA).isoformat(timespec="seconds")


def parse_day(value: str | None, label: str) -> date | None:
    if value is None or value.strip() == "":
        return None
    if _DATE_RE.fullmatch(value) is None:
        raise InvalidDateParam(label)
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise InvalidDateParam(label)


def resolve_range(from_value: str | None, to_value: str | None) -> tuple[date, date]:
    """from → to → rango; cada uno ausente es hoy en Colombia."""
    start = parse_day(from_value, "fecha inicial")
    end = parse_day(to_value, "fecha final")
    today = today_bogota()
    start = start or today
    end = end or today
    if start > end:
        raise InvalidDateRange()
    return start, end
