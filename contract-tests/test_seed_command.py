import os
import subprocess

import pytest

from conftest import CONTRACT_DATABASE_URL, SEED_CMD, SEED_CWD

pytestmark = pytest.mark.skipif(not SEED_CMD, reason="SEED_CMD no definido")


def test_comando_seed(api, db, today):
    db.execute("TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE")
    result = subprocess.run(
        SEED_CMD,
        shell=True,
        cwd=SEED_CWD or None,
        env={**os.environ, "DATABASE_URL": CONTRACT_DATABASE_URL},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Base de datos reiniciada: 6 productos y 9 ventas cargados." in result.stdout
    assert api.get("/api/summary/today").json() == {
        "date": today(),
        "total": 86400,
        "sales_count": 9,
        "low_stock_count": 2,
        "by_payment": {"efectivo": 48100, "tarjeta": 16100, "transferencia": 22200},
    }
    assert len(api.get("/api/products").json()) == 6
    assert api.get("/api/reports/top-products", params={"limit": 1}).json() == [
        {"name": "Gaseosa 400 ml", "units": 11, "revenue": 27500}
    ]
    assert db.execute("SELECT count(*) FROM sales").fetchone()[0] == 9
    assert db.execute("SELECT count(*) FROM sale_items").fetchone()[0] == 16
