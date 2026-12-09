import threading

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.repositories import products as product_repo
from app.schemas import SaleCreate, SaleItemIn
from app.services import sales as sale_service
from app.services.sales import InsufficientStock


def _stock(db_session, product_id):
    db_session.expire_all()
    return db_session.execute(
        text("SELECT stock FROM products WHERE id = :id"), {"id": product_id}
    ).scalar_one()


def test_update_condicional_espera_y_reevalua(test_engine, db_session):
    a = Session(test_engine)
    b = Session(test_engine)
    result = {}
    committed = False

    def worker():
        result["row"] = product_repo.decrement_stock(b, 5, 3)
        b.commit()

    t = threading.Thread(target=worker, daemon=True)
    try:
        first = product_repo.decrement_stock(a, 5, 3)
        assert first is not None and first.stock == 2
        t.start()
        t.join(timeout=1)
        assert t.is_alive()  # bloqueado por la fila que A todavía no confirmó
        a.commit()
        committed = True
        t.join(timeout=10)
        assert not t.is_alive()
        assert result["row"] is None
        assert _stock(db_session, 5) == 2
    finally:
        if not committed:
            a.rollback()
        t.join(5)
        a.close()
        b.close()


def test_dos_ventas_simultaneas_del_ultimo_stock(test_engine, db_session, frozen_now):
    barrier = threading.Barrier(2)
    outcomes = []
    sessions = [Session(test_engine), Session(test_engine)]

    def worker(session):
        data = SaleCreate(
            payment_method="efectivo", items=[SaleItemIn(product_id=5, quantity=3)]
        )
        barrier.wait(timeout=10)
        try:
            outcomes.append(sale_service.create_sale(session, data))
        except Exception as e:  # se comprueba el tipo abajo
            outcomes.append(e)

    threads = [threading.Thread(target=worker, args=(s,), daemon=True) for s in sessions]
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=15)
    finally:
        for t in threads:
            t.join(5)
        for s in sessions:
            s.close()
    failures = [o for o in outcomes if isinstance(o, InsufficientStock)]
    successes = [o for o in outcomes if isinstance(o, sale_service.SaleResult)]
    assert len(outcomes) == 2 and len(successes) == 1 and len(failures) == 1
    assert str(failures[0]) == "Stock insuficiente: Galletas (disponible 2)"
    assert _stock(db_session, 5) == 2
    assert db_session.execute(text("SELECT count(*) FROM sales")).scalar_one() == 1
