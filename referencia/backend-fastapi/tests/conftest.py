import os
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

import seed
from app import dates
from app.config import settings
from app.database import get_db
from app.main import app
from app.models import Base, Product, Sale, SaleItem

TEST_API_KEY = "clave-de-prueba"
FIXED_NOW = datetime(2026, 12, 9, 9, 15, tzinfo=dates.BOGOTA)


@pytest.fixture(scope="session")
def test_engine():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail(
            "Falta TEST_DATABASE_URL en backend/.env "
            "(ver specs/002-productos-inventario/plan.md, «Verificación manual»)"
        )
    database = make_url(url).database or ""
    if not database.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL debe apuntar a una base cuyo nombre termine en _test")
    if url == settings.database_url:
        pytest.fail("TEST_DATABASE_URL no puede ser igual a DATABASE_URL")
    engine = create_engine(
        url.replace("postgresql://", "postgresql+psycopg://", 1), pool_pre_ping=True
    )
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    with test_engine.begin() as conn:
        conn.execute(text("TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE"))
    with Session(test_engine) as session:
        for data in seed.PRODUCTS:
            session.add(Product(**data, active=True))
        session.commit()
    session = Session(test_engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session, test_engine, monkeypatch):
    monkeypatch.setattr(settings, "api_key", TEST_API_KEY)

    def override_get_db():
        db = Session(test_engine)
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def auth():
    return {"X-API-Key": TEST_API_KEY}


def deactivate(db_session, product_id):
    db_session.execute(
        text("UPDATE products SET active = false WHERE id = :id"), {"id": product_id}
    )
    db_session.commit()


@pytest.fixture
def frozen_now(monkeypatch):
    monkeypatch.setattr(dates, "now_bogota", lambda: FIXED_NOW)
    return FIXED_NOW


@pytest.fixture
def set_now(frozen_now, monkeypatch):
    def _set(dt):
        if dt.tzinfo is None:
            raise ValueError("dt debe tener zona horaria")
        monkeypatch.setattr(dates, "now_bogota", lambda: dt)

    return _set


@pytest.fixture
def sales_seed(db_session, frozen_now):
    seed.insert_sales(db_session, FIXED_NOW)
    db_session.commit()


@pytest.fixture
def add_sale(db_session):
    def _add(created_at, items, payment_method="efectivo"):
        if created_at.tzinfo is None:
            raise ValueError("created_at debe tener zona horaria")
        lines = [
            SaleItem(
                product_id=product_id,
                quantity=quantity,
                unit_price=unit_price,
                subtotal=quantity * unit_price,
            )
            for product_id, quantity, unit_price in items
        ]
        sale = Sale(
            created_at=created_at,
            total=sum(line.subtotal for line in lines),
            payment_method=payment_method,
            items=lines,
        )
        db_session.add(sale)
        db_session.commit()
        return sale.id

    return _add


@pytest.fixture
def snapshot(db_session):
    def _snapshot():
        db_session.expire_all()
        return {
            "sales": db_session.execute(text("SELECT count(*) FROM sales")).scalar_one(),
            "sale_items": db_session.execute(text("SELECT count(*) FROM sale_items")).scalar_one(),
            "stock": {
                row.id: row.stock
                for row in db_session.execute(text("SELECT id, stock FROM products ORDER BY id"))
            },
        }

    return _snapshot


@pytest.fixture(autouse=True)
def no_notifier(monkeypatch):
    """Ninguna prueba llama al Worker real aunque backend/.env tenga NOTIFIER_URL."""
    monkeypatch.setattr(settings, "notifier_url", None)
    monkeypatch.setattr(settings, "webhook_secret", None)
