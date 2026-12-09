from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import dates
from app.dates import BOGOTA

FIXED_NOW = datetime(2026, 12, 9, 9, 15, tzinfo=BOGOTA)
BACKEND = Path(__file__).resolve().parent.parent


@pytest.fixture
def fixed(monkeypatch):
    monkeypatch.setattr(dates, "now_bogota", lambda: FIXED_NOW)


def test_now_bogota_desfase_menos_5():
    now = dates.now_bogota()
    assert now.utcoffset() == timedelta(hours=-5)
    assert abs(now - datetime.now(timezone.utc)) < timedelta(seconds=5)


def test_range_bounds_en_utc():
    start, end = dates.range_bounds(date(2026, 12, 9), date(2026, 12, 9))
    assert start.astimezone(timezone.utc) == datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)
    assert end.astimezone(timezone.utc) == datetime(2026, 12, 10, 5, 0, tzinfo=timezone.utc)


def test_1930_bogota_es_otro_dia_en_utc():
    moment = datetime(2026, 12, 9, 19, 30, tzinfo=BOGOTA)
    assert moment.astimezone(timezone.utc) == datetime(2026, 12, 10, 0, 30, tzinfo=timezone.utc)
    start, end = dates.range_bounds(date(2026, 12, 9), date(2026, 12, 9))
    assert start <= moment < end
    start, end = dates.range_bounds(date(2026, 12, 10), date(2026, 12, 10))
    assert not (start <= moment < end)


def test_today_con_reloj_utc_del_dia_siguiente(monkeypatch):
    utc_now = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(dates, "now_bogota", lambda: utc_now.astimezone(BOGOTA))
    assert dates.today_bogota() == date(2026, 12, 9)


def test_to_bogota_iso():
    dt = datetime(2026, 12, 9, 14, 15, 0, 123456, tzinfo=timezone.utc)
    assert dates.to_bogota_iso(dt) == "2026-12-09T09:15:00-05:00"


def test_parse_day_validas():
    assert dates.parse_day("2026-12-09", "fecha inicial") == date(2026, 12, 9)
    assert dates.parse_day(None, "fecha inicial") is None
    assert dates.parse_day("", "fecha inicial") is None
    assert dates.parse_day("  ", "fecha inicial") is None


@pytest.mark.parametrize(
    "value",
    [
        "2026-13-01", "2026-02-30", "09/12/2026", "hoy", "2026-1-5",
        "2026-12-09T00:00:00", "2026-12-09\n", "٢٠٢٦-١٢-٠٩",
    ],
)
def test_parse_day_invalidas(value):
    with pytest.raises(dates.InvalidDateParam) as info:
        dates.parse_day(value, "fecha inicial")
    assert str(info.value) == "Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD"


def test_resolve_range_por_defecto_hoy(fixed):
    d9, d1 = date(2026, 12, 9), date(2026, 12, 1)
    assert dates.resolve_range(None, None) == (d9, d9)
    assert dates.resolve_range("2026-12-01", None) == (d1, d9)
    assert dates.resolve_range(None, "2026-12-09") == (d9, d9)
    assert dates.resolve_range("", "") == (d9, d9)


def test_resolve_range_invertido(fixed):
    with pytest.raises(dates.InvalidDateRange):
        dates.resolve_range("2026-12-10", "2026-12-09")
    with pytest.raises(dates.InvalidDateRange):
        dates.resolve_range(None, "2026-12-08")


def test_resolve_range_orden_de_errores(fixed):
    with pytest.raises(dates.InvalidDateParam) as info:
        dates.resolve_range("hoy", "mal")
    assert "fecha inicial" in str(info.value)


def test_reloj_unico():
    forbidden = ["datetime.now(", "utcnow", "date.today(", "time.time(", "func.now(", "func.date("]
    files = [*(BACKEND / "app").rglob("*.py"), BACKEND / "seed.py"]
    found: dict[str, list[str]] = {}
    for path in files:
        text = path.read_text(encoding="utf-8")
        for token in forbidden:
            if token in text:
                found.setdefault(token, []).append(path.relative_to(BACKEND).as_posix())
    assert found == {"datetime.now(": ["app/dates.py"]}
    assert (BACKEND / "app" / "dates.py").read_text(encoding="utf-8").count("datetime.now(") == 1
