"""Batería de contrato de caja negra: solo habla HTTP con BASE_URL y SQL con pos_contract."""
import json
import os
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import httpx
import psycopg
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8010")
API_KEY = os.environ.get("API_KEY", "clave-contrato")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "secreto-contrato")
NOTIFIER_PORT = int(os.environ.get("NOTIFIER_PORT", "8799"))
CONTRACT_DATABASE_URL = os.environ.get(
    "CONTRACT_DATABASE_URL", "postgresql://postgres:pos@localhost:5432/pos_contract"
)
SEED_CMD = os.environ.get("SEED_CMD")
SEED_CWD = os.environ.get("SEED_CWD")

BOGOTA = ZoneInfo("America/Bogota")

PRODUCTS = [
    ("Gaseosa 400 ml", "Bebidas", 2500, 24, 10),
    ("Agua 600 ml", "Bebidas", 1800, 30, 10),
    ("Papas 45 g", "Snacks", 2200, 6, 8),
    ("Chocolatina", "Dulces", 1500, 40, 15),
    ("Galletas", "Snacks", 1200, 5, 10),
    ("Café 250 g", "Despensa", 9800, 12, 4),
]
SALES = [
    ("efectivo", [("Gaseosa 400 ml", 2), ("Chocolatina", 2)]),
    ("tarjeta", [("Café 250 g", 1)]),
    ("efectivo", [("Gaseosa 400 ml", 3), ("Agua 600 ml", 1)]),
    ("transferencia", [("Agua 600 ml", 2), ("Papas 45 g", 3)]),
    ("efectivo", [("Café 250 g", 1), ("Galletas", 2)]),
    ("efectivo", [("Gaseosa 400 ml", 4)]),
    ("tarjeta", [("Chocolatina", 3), ("Agua 600 ml", 1)]),
    ("transferencia", [("Café 250 g", 1), ("Papas 45 g", 1)]),
    ("efectivo", [("Gaseosa 400 ml", 2), ("Agua 600 ml", 2)]),
]

DEMO = {
    "payment_method": "efectivo",
    "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1},
        {"product_id": 4, "quantity": 3},
    ],
}


def venta(*pairs, payment_method="efectivo"):
    return {
        "payment_method": payment_method,
        "items": [{"product_id": pid, "quantity": q} for pid, q in pairs],
    }


def today_bogota() -> str:
    return datetime.now(BOGOTA).date().isoformat()


def day_start_bogota() -> datetime:
    return datetime.now(BOGOTA).replace(hour=0, minute=0, second=0, microsecond=0)


# --------------------------------------------------------------------------- guardias

def pytest_sessionstart(session):
    parsed = urlparse(CONTRACT_DATABASE_URL)
    db_name = parsed.path.lstrip("/")
    if parsed.hostname not in ("localhost", "127.0.0.1") or not db_name.endswith("_contract"):
        pytest.exit("CONTRACT_DATABASE_URL debe ser local y de una base terminada en _contract", 2)
    try:
        ok = httpx.get(f"{BASE_URL}/health", timeout=5).status_code == 200
    except httpx.HTTPError:
        ok = False
    if not ok:
        pytest.exit("Backend apagado en BASE_URL", 2)


# --------------------------------------------------------------------------- notificador falso

class FakeNotifier:
    def __init__(self):
        self.events: list[dict] = []
        self.delay = 0
        self.dirty = False
        self.lock = threading.Lock()


@pytest.fixture(scope="session")
def fake_notifier():
    state = FakeNotifier()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length)
            try:
                body = json.loads(raw.decode("utf-8"))
            except ValueError:
                body = None
            with state.lock:
                state.events.append({"headers": {k.lower(): v for k, v in self.headers.items()}, "json": body})
            try:
                if state.delay:
                    time.sleep(state.delay)
                self.send_response(202)
                self.send_header("Content-Length", "0")
                self.end_headers()
            except OSError:
                pass

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", NOTIFIER_PORT), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield state
    server.shutdown()
    server.server_close()


# --------------------------------------------------------------------------- base de datos

@pytest.fixture(scope="session")
def db():
    conn = psycopg.connect(CONTRACT_DATABASE_URL, autocommit=True)
    yield conn
    conn.close()


def insert_sale(conn, created_at, payment_method, lines):
    """lines: [(product_id, quantity, unit_price)]"""
    total = sum(q * p for _, q, p in lines)
    sale_id = conn.execute(
        "INSERT INTO sales (created_at, total, payment_method) VALUES (%s, %s, %s) RETURNING id",
        (created_at, total, payment_method),
    ).fetchone()[0]
    for product_id, quantity, unit_price in lines:
        conn.execute(
            "INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, subtotal) "
            "VALUES (%s, %s, %s, %s, %s)",
            (sale_id, product_id, quantity, unit_price, quantity * unit_price),
        )
    return sale_id


def reset_database(conn):
    with conn.transaction():
        _reset(conn)


def _reset(conn):
    conn.execute("TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE")
    for name, category, price, stock, min_stock in PRODUCTS:
        conn.execute(
            "INSERT INTO products (name, category, price, stock, min_stock, active) "
            "VALUES (%s, %s, %s, %s, %s, true)",
            (name, category, price, stock, min_stock),
        )
    ids = {name: (i, price) for i, (name, _, price, _, _) in enumerate(PRODUCTS, start=1)}
    now = datetime.now(BOGOTA)
    inicio = now.replace(hour=0, minute=0, second=0, microsecond=0)
    for i, (payment, items) in enumerate(SALES, start=1):
        created_at = (inicio + (now - inicio) * i / 10).replace(microsecond=0)
        lines = [(ids[n][0], q, ids[n][1]) for n, q in items]
        insert_sale(conn, created_at, payment, lines)


def deactivate(conn, product_id):
    conn.execute("UPDATE products SET active = false WHERE id = %s", (product_id,))


def clear_sales(conn):
    conn.execute("TRUNCATE sale_items, sales RESTART IDENTITY CASCADE")


@pytest.fixture
def add_sale(db):
    def _add(created_at, lines, payment_method="efectivo"):
        return insert_sale(db, created_at, payment_method, lines)

    return _add


@pytest.fixture(autouse=True)
def fresh(db, fake_notifier):
    with fake_notifier.lock:
        fake_notifier.events.clear()
    fake_notifier.delay = 0
    fake_notifier.dirty = False
    reset_database(db)
    yield
    if fake_notifier.dirty:
        # deja terminar los avisos en segundo plano para que no caigan en la prueba siguiente
        time.sleep(0.4)


# --------------------------------------------------------------------------- clientes HTTP

def _mark(fake_notifier):
    def hook(response):
        req = response.request
        if req.method == "POST" and req.url.path in ("/api/sales", "/api/notifications/daily-summary"):
            fake_notifier.dirty = True

    return hook


@pytest.fixture
def new_client(fake_notifier):
    """Fábrica de clientes con clave (para hilos)."""
    clients = []

    def _make(headers=None):
        c = httpx.Client(
            base_url=BASE_URL,
            headers={"X-API-Key": API_KEY} if headers is None else headers,
            timeout=10,
            event_hooks={"response": [_mark(fake_notifier)]},
        )
        clients.append(c)
        return c

    yield _make
    for c in clients:
        c.close()


@pytest.fixture
def api(new_client):
    return new_client()


@pytest.fixture
def anon(new_client):
    return new_client(headers={})


@pytest.fixture
def snapshot(db):
    def _snap():
        stock = {r[0]: r[1] for r in db.execute("SELECT id, stock FROM products ORDER BY id").fetchall()}
        return {
            "sales": db.execute("SELECT count(*) FROM sales").fetchone()[0],
            "sale_items": db.execute("SELECT count(*) FROM sale_items").fetchone()[0],
            "stock": stock,
        }

    return _snap


@pytest.fixture
def today():
    return today_bogota


@pytest.fixture
def wait_events(fake_notifier):
    def _wait(n, timeout=8):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            with fake_notifier.lock:
                if len(fake_notifier.events) >= n:
                    break
            time.sleep(0.1)
        with fake_notifier.lock:
            return list(fake_notifier.events)

    return _wait
