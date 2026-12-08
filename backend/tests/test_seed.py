from datetime import datetime, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

import seed
from app.dates import BOGOTA
from app.services import sales as sale_service
from conftest import FIXED_NOW

EXPECTED = [
    (1, "Gaseosa 400 ml", "Bebidas", 2500, 24, 10, True),
    (2, "Agua 600 ml", "Bebidas", 1800, 30, 10, True),
    (3, "Papas 45 g", "Snacks", 2200, 6, 8, True),
    (4, "Chocolatina", "Dulces", 1500, 40, 15, True),
    (5, "Galletas", "Snacks", 1200, 5, 10, True),
    (6, "Café 250 g", "Despensa", 9800, 12, 4, True),
]
QUERY = text(
    "SELECT id, name, category, price, stock, min_stock, active FROM products ORDER BY id"
)


def rows(engine):
    with engine.connect() as conn:
        return [tuple(r) for r in conn.execute(QUERY)]


def test_reset_carga_6_productos(test_engine):
    assert seed.reset_database(test_engine) == 6
    assert rows(test_engine) == EXPECTED


def test_reset_dos_veces_no_duplica(test_engine):
    seed.reset_database(test_engine)
    seed.reset_database(test_engine)
    assert rows(test_engine) == EXPECTED


@pytest.mark.parametrize("argv", [[], ["--otra"]])
def test_main_sin_reset_no_toca_la_base(monkeypatch, capsys, argv):
    def fail(engine):
        raise AssertionError("reset_database no debe llamarse")

    monkeypatch.setattr(seed, "reset_database", fail)
    assert seed.main(argv) == 2
    assert "Uso: python seed.py --reset" in capsys.readouterr().out


TOTALS = [8000, 9800, 9300, 10200, 12200, 10000, 6300, 12000, 8600]
PAYMENTS = [
    "efectivo", "tarjeta", "efectivo", "transferencia", "efectivo",
    "efectivo", "tarjeta", "transferencia", "efectivo",
]


def sales_rows(engine):
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT id, created_at, total, payment_method FROM sales ORDER BY id")
        ).all()


def count(engine, table):
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()


def assert_hours(engine, now, expected_day="2026-12-09"):
    rows = sales_rows(engine)
    stamps = [r.created_at for r in rows]
    assert len(rows) == 9
    assert all(t.astimezone(BOGOTA).date().isoformat() == expected_day for t in stamps)
    assert all(t < now for t in stamps)
    assert all(a < b for a, b in zip(stamps, stamps[1:]))
    return stamps


def test_reset_carga_9_ventas(test_engine):
    assert seed.reset_database(test_engine, now=FIXED_NOW) == 6
    rows = sales_rows(test_engine)
    assert [r.id for r in rows] == list(range(1, 10))
    assert [r.total for r in rows] == TOTALS
    assert [r.payment_method for r in rows] == PAYMENTS
    assert count(test_engine, "sale_items") == 16
    assert sum(r.total for r in rows) == 86400


def test_reset_no_descuenta_stock(test_engine):
    seed.reset_database(test_engine, now=FIXED_NOW)
    with test_engine.connect() as conn:
        stocks = conn.execute(text("SELECT name, stock FROM products ORDER BY id")).all()
    assert [(r.name, r.stock) for r in stocks] == [(p["name"], p["stock"]) for p in seed.PRODUCTS]


def test_horas_de_hoy_antes_de_la_carga(test_engine):
    seed.reset_database(test_engine, now=FIXED_NOW)
    stamps = assert_hours(test_engine, FIXED_NOW)
    assert stamps[0].astimezone(BOGOTA).strftime("%H:%M:%S") == "00:55:30"
    assert stamps[8].astimezone(BOGOTA).strftime("%H:%M:%S") == "08:19:30"


def test_carga_a_las_0005(test_engine):
    now = datetime(2026, 12, 9, 0, 5, tzinfo=BOGOTA)
    seed.reset_database(test_engine, now=now)
    stamps = assert_hours(test_engine, now)
    assert [(b - a).total_seconds() for a, b in zip(stamps, stamps[1:])] == [30.0] * 8


def test_carga_a_las_000030(test_engine):
    now = datetime(2026, 12, 9, 0, 0, 30, tzinfo=BOGOTA)
    seed.reset_database(test_engine, now=now)
    stamps = assert_hours(test_engine, now)
    assert [(b - a).total_seconds() for a, b in zip(stamps, stamps[1:])] == [3.0] * 8


def test_carga_con_now_en_utc(test_engine):
    now = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc)
    seed.reset_database(test_engine, now=now)
    assert_hours(test_engine, now)


def test_reset_dos_veces_no_duplica_ventas(test_engine):
    seed.reset_database(test_engine, now=FIXED_NOW)
    seed.reset_database(test_engine, now=FIXED_NOW)
    assert [r.id for r in sales_rows(test_engine)] == list(range(1, 10))
    assert count(test_engine, "sale_items") == 16


def test_insert_sales_exige_zona_horaria(test_engine):
    with Session(test_engine) as session:
        with pytest.raises(ValueError):
            seed.insert_sales(session, datetime(2026, 12, 9, 9, 15))


def test_seed_no_usa_el_servicio_de_ventas(test_engine, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("create_sale no debe llamarse")

    monkeypatch.setattr(sale_service, "create_sale", fail)
    seed.reset_database(test_engine, now=FIXED_NOW)


def test_main_imprime_productos_y_ventas(monkeypatch, capsys):
    monkeypatch.setattr(seed, "reset_database", lambda engine, now=None: 6)
    assert seed.main(["--reset"]) == 0
    assert "Base de datos reiniciada: 6 productos y 9 ventas cargados." in capsys.readouterr().out
