---
description: "Tareas de la spec 003: ventas"
---

# Tasks: Ventas

**Input**: `specs/003-ventas/` ([plan.md](./plan.md), [spec.md](./spec.md))

**Tests**: sí. Constitution VI, la regla de oro 11 y la sección «Pruebas» de plan.md definen cada caso con sus datos y
resultado. Cada tarea escribe sus pruebas junto con el código y solo se marca `[x]` si pasan.

**Estado**: Borrador, escrito con las opciones recomendadas de las decisiones 003-a a 003-i (plan.md, «Decisiones
abiertas», **pendientes de la persona**). No se implementa hasta T001.

## Format: `[ID] [P?] [Story] (Responsable) Descripción`

- **[P]**: puede ir en paralelo (archivos distintos, sin dependencias pendientes).
- **[US1]…[US6]**: historia de la spec (US1 registrar venta · US2 rechazar sin cambiar nada · US3 resumen del día ·
  US4 más vendidos · US5 listar ventas · US6 ventas de prueba).
- **(A)** integrante A (la pareja puede repartir). **USUARIO**: exige logins, claves reales, la URL de la base de
  producción o despliegue; ningún agente la ejecuta ni ve esos valores.

## Convenciones para todas las tareas

- Comandos desde `backend/` con el entorno activado: `.venv\Scripts\Activate.ps1`.
- Pruebas: `pytest -q tests/<archivo>.py`; al cerrar cada fase, `pytest -q` completo. Terminado = todas pasan
  (001, 002 y 003), **0 skipped, 0 errors**.
- Mensajes de error: copiar literalmente de [plan.md «Contratos de esta spec»](./plan.md#contratos-de-esta-spec) y
  [plan.md «Errores»](./plan.md#errores) (con tildes). Archivos en UTF-8.
- Reloj: **siempre** `from app import dates` y `dates.now_bogota()`; nunca `from app.dates import now_bogota`, ni
  `datetime.now(`, `utcnow`, `date.today(`, `time.time(`, `func.now(` o `func.date(` fuera de `app/dates.py`.
- Consultas con fechas en pruebas: `client.get(url, params={"from": ..., "to": ...}, headers=auth)`.
- No agregar dependencias. No crear rutas fuera de [plan.md «Contratos de esta spec»](./plan.md#contratos-de-esta-spec).
  No tocar `/health`, CORS, el lifespan ni el manejador 422 de `app/main.py`. No agregar `BackgroundTasks`, módulo de
  notificaciones ni lectura de `NOTIFIER_URL` (es de la 005).
- Ningún `commit` en repositorios; en `create_sale`, un único `commit` (pseudocódigo obligatorio del plan).

---

## Phase 1: Setup

- [x] T001 (A+B) Aprobar spec, plan, tareas y decisiones 003-a a 003-i en `specs/003-ventas/`
  - Archivos: `spec.md` (la persona aplica los cambios exactos listados en plan.md «Decisiones abiertas» para las
    opciones aprobadas y cambia el estado a «Aprobada»); `checklists/requirements.md` (marcar «No [NEEDS
    CLARIFICATION] markers remain»); `.claude/skills/pos-jarvis/references/estado.md` (pasar 003-a…i de
    «pendientes» a «aprobadas» con fecha).
  - Regla: aprueba la persona (el otro integrante revisa). Si alguna decisión cambia, el arquitecto ajusta antes el
    plan y estas tareas.
  - Terminado cuando: spec sin `[NEEDS CLARIFICATION]` y con estado «Aprobada».

- [ ] T002 (A, USUARIO) Crear la rama de la spec en el repositorio
  - Requiere: la 002 integrada en `main` (T032 de la 002).
  - Comandos (raíz): `git checkout main ; git pull ; git checkout -b 003-ventas`.
  - Terminado cuando: `git branch --show-current` muestra `003-ventas`.

- [x] T003 (A) Comprobar la base de la 002 y los tipos de error de Pydantic en `backend/`
  - Comandos: `docker start pos-db` ; `.venv\Scripts\Activate.ps1` ; `pytest -q` → todas las pruebas de la 001 y la
    002 pasan, **0 skipped, 0 errors**.
  - Tipos de error (sin escribir archivos): en la consola de Python (`python`), definir
    `class M(BaseModel): p: Literal["efectivo", "tarjeta", "transferencia"]; i: Annotated[list[int], Field(min_length=1)]`
    (un campo por línea), validar `M.model_validate({"p": "x", "i": []})` y `M.model_validate({"p": "efectivo", "i": {}})`
    dentro de `try/except ValidationError as e` e imprimir `[err["type"] for err in e.errors()]`.
  - Esperado: `['literal_error', 'too_short']` y `['list_type']`. Si alguno difiere, usar el real en T007 y avisar al
    arquitecto (plan, «Decisiones técnicas»).
  - Casos borde: si `pytest -q` de la 002 no está en verde, **parar**: la 003 no empieza sobre una 002 rota.

---

## Phase 2: Foundational (bloquea todas las historias)

- [x] T004 [P] (A) Reloj único y días de Colombia en `backend/app/dates.py` y `backend/tests/test_dates.py`
  - Firmas: `BOGOTA`, `_DATE_RE`, `InvalidDateParam(label: str)`, `InvalidDateRange()`, `now_bogota() -> datetime`,
    `today_bogota() -> date`, `day_start(d: date) -> datetime`,
    `range_bounds(start: date, end: date) -> tuple[datetime, datetime]`, `to_bogota_iso(dt: datetime) -> str`,
    `parse_day(value: str | None, label: str) -> date | None`,
    `resolve_range(from_value: str | None, to_value: str | None) -> tuple[date, date]` (código del plan,
    «app/dates.py»).
  - Reglas: [plan.md «Parámetros de fecha comunes»](./plan.md#parámetros-de-fecha-comunes-003-c); `datetime.now(`
    aparece **una sola vez** en el proyecto (aquí); expresión `[0-9]{4}-[0-9]{2}-[0-9]{2}` con `re.fullmatch` (no
    `\d`) + `date.fromisoformat`; `None`, `""` y solo espacios → `None`; orden `from` → `to` → rango; límites
    `[d 00:00, d+1 00:00)` aware en Bogotá.
  - Casos borde: `2026-02-30`, `2026-1-5`, `2026-12-09T00:00:00`, `"2026-12-09\n"`, dígitos árabes → `InvalidDateParam`;
    19:30 Bogotá = 00:30 UTC del día siguiente y cuenta en el día de Bogotá.
  - Prueba: `tests/test_dates.py`, tabla «test_dates.py» del plan (11 pruebas, sin base; incluye `test_reloj_unico`).
  - Comando: `pytest -q tests/test_dates.py`.

- [x] T005 [P] (A) Modelos `Sale` y `SaleItem` en `backend/app/models.py`
  - Agregar debajo de `Product` (que no cambia; sin relación inversa).
  - Reglas: [plan.md «Mapeo SQLAlchemy 2»](./plan.md#mapeo-sqlalchemy-2-backendappmodelspy-debajo-de-product) para
    `Sale.id`, `Sale.created_at` (`DateTime(timezone=True)`, `server_default=text("now()")`, **no** `func.now()`),
    `Sale.total`, `Sale.payment_method`, `Sale.items` (`order_by="SaleItem.id"`), `SaleItem.id`, `SaleItem.sale_id`,
    `SaleItem.product_id`, `SaleItem.quantity`, `SaleItem.unit_price`, `SaleItem.subtotal`, `SaleItem.sale`,
    `SaleItem.product`; nombres de `CheckConstraint` del plan (`ck_sales_total_positive`, `ck_sales_payment_method`,
    `ck_sale_items_quantity_positive`). DDL literal de `references/modelo-datos.md`. Sin `ON DELETE`, índices ni
    columnas extra.
  - Comando: con la base local encendida,
    `python -c "from app.database import engine; from app.models import Base; Base.metadata.create_all(engine)"` y
    `docker exec pos-db psql -U postgres -d pos -c "\d sales" -c "\d sale_items"` → `created_at timestamptz` con
    `DEFAULT now()`, los 3 `CHECK` y las 2 `FOREIGN KEY`. `pytest -q` de la 002 sigue pasando.

- [x] T006 [P] (A) Esquemas de venta y reportes en `backend/app/schemas.py`
  - Firmas: `PaymentMethod`, `PositiveId`, `SaleQuantity`, `SaleItemIn`, `SaleCreate`, `LowStockOut`,
    `SaleCreatedOut`, `SaleItemOut`, `SaleOut`, `ByPayment`, `SummaryOut`, `TopProductOut` (código del plan,
    «app/schemas.py»; un campo por línea).
  - Reglas: [plan.md «POST /api/sales»](./plan.md#post-apisales) (enteros estrictos, `items` con `min_length=1`,
    `Literal` en minúsculas); reutilizar `MAX_INT` de la 002; **no** importar `date` de `datetime` (choca con
    `SummaryOut.date`); sin `extra="forbid"` (precios del cliente se ignoran, US1-5).
  - Casos borde: `quantity` `"2"`, `1.5`, `true` → `int_type`/`int_from_float`; `payment_method` `"Efectivo"` →
    `literal_error`.
  - Comando: `python -c "from app.schemas import SaleCreate as S; print(S(payment_method='efectivo', items=[{'product_id': 1, 'quantity': 2}], total=1).model_dump())"`
    → `{'payment_method': 'efectivo', 'items': [{'product_id': 1, 'quantity': 2}]}`.

- [x] T007 [P] (A) Mensajes 422 nuevos en `backend/app/errors.py` y `backend/tests/test_errors.py`
  - Firmas: `LOCATED_LABELS: dict[tuple[str, str], str] = {("path", "product_id"): "id"}`; `FIELD_LABELS` y `REASONS`
    ampliados; `validation_message` busca primero `(loc[0], campo)` en `LOCATED_LABELS`.
  - Reglas: [plan.md «Errores»](./plan.md#errores) (422): `product_id` → `producto`, `payment_method` →
    `método de pago`, `items` → `carrito`, `quantity` → `cantidad`, `limit` → `límite`; motivos `too_short`,
    `literal_error`, `list_type` (con los nombres confirmados en T003). Los casos de la 002 no cambian.
  - Prueba: `tests/test_errors.py`, tabla «test_errors.py — 002-e ampliado» del plan (7 casos nuevos, sin base; los 8
    de la 002 intactos).
  - Comando: `pytest -q tests/test_errors.py` → 15 passed.

- [x] T008 [P] (A) `ProductNotFound` con id opcional en `backend/app/services/products.py`
  - Firma: `ProductNotFound.__init__(self, product_id: int | None = None)`.
  - Reglas: sin id → `"Producto no encontrado"` (texto de la 002, sin cambios); con id →
    `"Producto no encontrado (id {product_id})"` (003-e). Ningún otro cambio en el archivo.
  - Comando: `python -c "from app.services.products import ProductNotFound as E; print(str(E()), '|', str(E(999)))"`
    → `Producto no encontrado | Producto no encontrado (id 999)`; `pytest -q tests/test_products.py` sigue pasando.

- [x] T009 (A) Truncado de 3 tablas (003-h) y fixtures de reloj y datos en `backend/tests/conftest.py`
  - Cambios: en `db_session`, `TRUNCATE products RESTART IDENTITY CASCADE` →
    `TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE` (lo demás igual). Nuevos: constante `FIXED_NOW`,
    fixtures `frozen_now`, `set_now`, `add_sale`, `snapshot` según plan «Pruebas / Infraestructura» (`sales_seed`
    llega en T010).
  - Reglas: ninguna fixture `autouse`; `set_now` y `add_sale` rechazan `datetime` sin zona (`ValueError`);
    `add_sale(created_at, items, payment_method="efectivo") -> int` con `items = [(product_id, quantity, unit_price)]`,
    total = suma, **sin tocar stock**; `snapshot()` hace `db_session.expire_all()` antes de contar.
  - Requiere: T004 (`dates.BOGOTA`) y T005 (tablas).
  - Comando: `pytest -q` → todas las pruebas de la 002 siguen pasando (no piden fixtures nuevas).

- [x] T010 (A) Las 9 ventas de prueba en `backend/seed.py` y fixture `sales_seed` en `backend/tests/conftest.py`
  - Firmas: `SALES: list[dict]`; `insert_sales(session: Session, now: datetime) -> int`;
    `reset_database(engine, now: datetime | None = None) -> int`; `main` con el texto nuevo.
  - Reglas: [plan.md «Comando seed.py»](./plan.md#comando-seedpy) (salida exacta
    `Base de datos reiniciada: 6 productos y 9 ventas cargados.`, códigos 0/2/1); ventas y totales de la tabla de
    `references/modelo-datos.md` en ese orden (ids 1–9); `unit_price` = precio de `PRODUCTS`; `assert` de cada total
    contra `SALES`; horas 003-a (`inicio + (now − inicio) × i / 10`, `replace(microsecond=0)`, `inicio` = 00:00 Bogotá
    del día de `now`); **no** modifica `stock`; **no** usa `sale_service`, la API ni red; `insert_sales` no hace
    `commit`; `reset_database` sigue devolviendo **6**; `from app import dates` arriba, `from app.database import
    engine` solo dentro de `main()`.
  - Fixture: `sales_seed` (depende de `db_session` y `frozen_now`): `seed.insert_sales(db_session, FIXED_NOW)`; `commit`.
  - Casos borde: `now` sin zona → `ValueError("now debe tener zona horaria")`; `now` en UTC se convierte a Bogotá
    antes de calcular `inicio`.
  - Comando: `python seed.py --reset` → el mensaje nuevo;
    `docker exec pos-db psql -U postgres -d pos -c "select count(*), sum(total) from sales" -c "select count(*) from sale_items"`
    → `9 | 86400` y `16`; `pytest -q tests/test_seed.py` (las 3 de la 002) pasa.
  - Prueba que lo verifica: `tests/test_seed.py` (T019).

- [x] T011 (A) Routers registrados y repositorio de ventas base
  - Archivos: `backend/app/routers/sales.py` (N: `router = APIRouter(prefix="/api/sales", tags=["sales"], dependencies=[Depends(require_api_key)])`,
    sin rutas aún); `backend/app/routers/reports.py` (N: `router = APIRouter(tags=["reports"], dependencies=[Depends(require_api_key)])`,
    sin rutas); `backend/app/repositories/sales.py` (N: imports y `add_sale(db, sale: Sale) -> Sale`: `db.add`,
    `db.flush`); `backend/app/main.py` (M: `from app.routers import products, sales, reports`;
    `app.include_router(sales.router)`; `app.include_router(reports.router)`; lo demás sin cambios).
  - Comando: `python -c "import app.main"` sin error; `pytest -q` pasa (001, 002, dates, errors).

**Checkpoint**: `pytest -q` en verde; `seed.py --reset` carga 6 productos y 9 ventas; conftest listo.

---

## Phase 3: User Story 1 - Registrar una venta que descuenta inventario (P1) 🎯 MVP

**Goal**: `POST /api/sales` descuenta stock en una transacción, calcula el total con el precio de la base y devuelve
`sale_id`, `total`, `created_at` en hora de Colombia y `low_stock` de la venta.
**Independent Test**: `pytest -q tests/test_sales.py -k "p04 or p08 or precios or repetidas or low_stock or created_at or cero or minimo or aggregate"`;
plan «Verificación manual», tabla B filas 11–12 y 14.

- [x] T012 [US1] (A) Repositorio de productos para la venta en `backend/app/repositories/products.py`
  - Firmas: `get_many(db, ids: list[int]) -> dict[int, Product]`;
    `decrement_stock(db, product_id: int, quantity: int) -> Row | None`;
    `get_current(db, product_id: int) -> Row | None` (consultas exactas del plan, «app/repositories/products.py»).
  - Reglas: `decrement_stock` = `UPDATE ... WHERE id = :id AND active AND stock >= :q RETURNING id, name, price,
    stock, min_stock` con `synchronize_session=False`; `get_current` selecciona **columnas** (no la entidad) para leer
    la base y no el mapa de identidad; nunca `commit`; nunca SQL armado con texto.
  - Prueba que lo verifica: `tests/test_sales.py` (T014) y `tests/test_sales_concurrency.py` (T016).

- [x] T013 [US1] (A) Servicio de venta transaccional en `backend/app/services/sales.py`
  - Firmas: `InsufficientStock(name: str, available: int)`; `SaleTotalTooLarge()`; dataclasses `SaleLine`,
    `LowStockProduct`, `SaleResult`; `aggregate_items(items: Iterable[SaleItemIn]) -> dict[int, int]`;
    `create_sale(db, data: SaleCreate) -> SaleResult` (código del plan, «app/services/sales.py»).
  - Reglas: **copiar el pseudocódigo obligatorio del plan sin reordenar** (regla de oro 2): suma de repetidos antes de
    validar; 404 (`ProductNotFound(pid)`, menor id) antes de tocar stock; descuento por id ascendente; 0 filas →
    `get_current` decide 404 o 409; `subtotal` con el `price` del `RETURNING`; `total > MAX_INT` →
    `SaleTotalTooLarge`; `created_at = dates.now_bogota()`; `sale_id` leído tras el `flush` y **antes** del único
    `db.commit()`; `except Exception: db.rollback(); raise`; `low_stock` en orden de id (003-g). Sin red, sin
    `BackgroundTasks`, sin logs con datos de la venta.
  - Casos borde: tras el `commit` no se lee ningún atributo ORM (sesión sin `expire_on_commit=False`).

- [x] T014 [US1] (A) Ruta `POST /api/sales`, punto de extensión y pruebas de la venta
  - Archivos: `backend/app/routers/sales.py` (`@router.post("", response_model=SaleCreatedOut, status_code=201)`
    `post_sale(data: SaleCreate, db: Session = Depends(get_db))`; `ProductNotFound` → `HTTPException(404, str(e))`,
    `InsufficientStock` → 409, `SaleTotalTooLarge` → 422; respuesta con `dates.to_bogota_iso(r.created_at)` y
    `LowStockOut(**asdict(p))`; **comentario literal** del plan «Punto de extensión para la 005» después de
    `create_sale` y antes del `return`, sin código); `backend/tests/test_sales.py` (N, constante `DEMO`);
    `backend/tests/test_auth.py` (agregar `("POST", "/api/sales", DEMO)` a `PROTECTED_ROUTES`,
    `test_venta_sin_clave_no_descuenta` y `test_venta_sin_clave_y_carrito_vacio_401`).
  - Pruebas: del plan, `test_vender_2_gaseosas_p04`, `test_venta_demostracion_p08` (cuerpo **exacto**, `sale_id` 10),
    `test_ignora_precios_del_cliente`, `test_suma_cantidades_repetidas`, `test_venta_deja_stock_en_cero`,
    `test_stock_igual_al_minimo_cuenta`, `test_low_stock_solo_de_la_venta`, `test_low_stock_ordenado_por_id`,
    `test_created_at_en_hora_colombia`, `test_aggregate_items`.
  - Casos borde: stock igual al mínimo entra en `low_stock`; Galletas ya baja pero no vendida no entra; repetidos
    guardan **una** línea.
  - Comando: `pytest -q tests/test_sales.py tests/test_auth.py`.

**Checkpoint**: P04 y P08 (parte de la venta) cubiertos en local.

---

## Phase 4: User Story 2 - Rechazar una venta sin cambiar nada si falta stock (P1)

**Goal**: 409, 404 y 422 dejan stock, ventas y líneas exactamente como estaban, también con ventas simultáneas.
**Independent Test**: `pytest -q tests/test_sales.py tests/test_sales_concurrency.py`; plan «Verificación manual»,
tabla B filas 6–10.

- [x] T015 [US2] (A) Pruebas de rechazo en `backend/tests/test_sales.py`
  - Pruebas: del plan, `test_sin_stock_409_p05`, `test_venta_mixta_409_no_guarda_nada_p06`,
    `test_repetidos_que_superan_stock_409`, `test_varios_insuficientes_nombra_menor_id` (ambos órdenes),
    `test_reintento_tras_409`, `test_producto_inexistente_404`, `test_producto_inactivo_404`,
    `test_inexistente_gana_a_insuficiente`, `test_desactivado_durante_la_venta_404`, `test_datos_invalidos_venta_422`
    (parametrizada con los 14 ejemplos de [plan.md «Errores»](./plan.md#errores) para `POST /api/sales`),
    `test_total_supera_maximo_422`, `test_error_inesperado_revierte_todo`.
  - Reglas: cada rechazo compara `snapshot()` antes y después (stock, ventas y líneas idénticos, SC-004); `detail` es
    `str`. La comprobación «resumen sigue 86400 y 9» de `test_sin_stock_409_p05` se agrega en T018, cuando exista la
    ruta; hasta entonces basta `snapshot()` (9 ventas, 16 líneas).
  - Casos borde: si alguna prueba falla por el orden 404/409 o por una venta parcial, se corrige `create_sale`
    siguiendo el pseudocódigo del plan, nunca la prueba.
  - Comando: `pytest -q tests/test_sales.py`.

- [x] T016 [P] [US2] (A) Pruebas de concurrencia en `backend/tests/test_sales_concurrency.py`
  - Pruebas: del plan, `test_update_condicional_espera_y_reevalua` (dos sesiones, hilo `daemon=True`, `join(timeout=1)`
    con el hilo aún vivo, luego `A.commit()`) y `test_dos_ventas_simultaneas_del_ultimo_stock` (`threading.Barrier(2)`,
    cada hilo con su `Session(test_engine)`).
  - Reglas: en `finally`, `A.rollback()` si no confirmó, `t.join(5)` y cerrar todas las sesiones (una sesión colgada
    bloquea el `TRUNCATE` de la siguiente prueba); usa `db_session` solo para preparar y comprobar.
  - Esperado: stock final de Galletas 2; una venta; un `InsufficientStock` `Stock insuficiente: Galletas (disponible 2)`.
  - Comando: `pytest -q tests/test_sales_concurrency.py` (repetir 3 veces: debe pasar siempre).

**Checkpoint**: P05 y P06 cubiertos en local; FR-008 probado.

---

## Phase 5: User Story 3 - Consultar el resumen del día (P1)

**Goal**: `GET /api/summary/today` con fecha, total, ventas, stock bajo y los tres métodos de pago del día de Colombia.
**Independent Test**: `pytest -q tests/test_summary.py`; plan «Verificación manual», tabla B filas 2 y 15.

- [x] T017 [US3] (A) Agregación por método de pago y servicio de resumen
  - Archivos: `backend/app/repositories/sales.py` (`totals_by_payment(db, start, end) -> list[Row]`:
    `SUM(total)` y `COUNT(*)` por `payment_method` con `created_at >= start AND created_at < end`);
    `backend/app/services/reports.py` (N: `get_today_summary(db) -> dict`, tabla del plan).
  - Reglas: [plan.md «GET /api/summary/today»](./plan.md#get-apisummarytoday): `today = dates.today_bogota()`;
    límites de `dates.range_bounds(today, today)` (aware; nunca `func.date`); `by_payment` arranca con las tres claves
    en 0 y en ese orden; `low_stock_count = len(product_repo.list_low_stock(db))` (activos de todo el catálogo);
    `int(...)` sobre las sumas.

- [x] T018 [US3] (A) Ruta `GET /api/summary/today` y pruebas del resumen
  - Archivos: `backend/app/routers/reports.py` (`@router.get("/api/summary/today", response_model=SummaryOut)`
    `get_summary_today(db: Session = Depends(get_db))`); `backend/tests/test_summary.py` (N);
    `backend/tests/test_auth.py` (agregar `("GET", "/api/summary/today", None)`); `backend/tests/test_sales.py`
    (completar en `test_sin_stock_409_p05` la comprobación del resumen: 86400 y 9).
  - Pruebas: tabla «test_summary.py» del plan (P07 y P08 con el cuerpo **exacto**, día sin ventas, otro día, bordes
    00:00 / 19:30 / 23:59:59, UTC del día siguiente, `low_stock_count` solo activos, tres claves siempre).
  - Casos borde: venta a las 23:59:59 del 8 no cuenta; a las 00:00:00 del 10 no cuenta; a las 19:30 del 9 sí.
  - Comando: `pytest -q tests/test_summary.py tests/test_sales.py tests/test_auth.py`.

**Checkpoint**: P07 y P08 completos en local.

---

## Phase 6: User Story 6 - Cargar las 9 ventas de prueba (P1)

**Goal**: `seed.py --reset` deja siempre 6 productos y 9 ventas de hoy, antes de la carga, sin descontar ni avisar.
**Independent Test**: `pytest -q tests/test_seed.py`; plan «Verificación manual», tabla B fila 1.

- [x] T019 [P] [US6] (A) Pruebas del seed con ventas en `backend/tests/test_seed.py`
  - Pruebas: tabla «test_seed.py — US6» del plan (10 nuevas; las 3 de la 002 siguen igual).
  - Reglas: usan `test_engine` y su propia `Session(test_engine)`; **no** piden `db_session`, `snapshot` ni `client`
    (una sesión abierta bloquearía el `drop_all`); cerrar cada sesión antes de volver a llamar `reset_database`.
  - Casos borde: carga a las 00:00:30 (cada 3 s) y a las 00:05 (cada 30 s); `now` en UTC = 22:00 Bogotá del 9;
    `now` sin zona → `ValueError`; dos cargas → 9 ventas, 16 líneas, ids 1–9; `sale_service.create_sale` nunca se
    llama.
  - Comando: `pytest -q tests/test_seed.py` → 13 passed.

- [x] T020 [US6] (A) Verificación manual del seed en la base local `pos`
  - Comando: `python seed.py --reset` dos veces y la consulta `psql` de T010 → `9 | 86400` y `16`, sin duplicados;
    `docker exec pos-db psql -U postgres -d pos -c "select id, created_at at time zone 'America/Bogota', total, payment_method from sales order by id"`
    → todas con la fecha de hoy y horas anteriores a la carga.

---

## Phase 7: User Story 4 - Ver lo más vendido (P2)

**Goal**: `GET /api/reports/top-products` por unidades, con desempate estable, por defecto hoy y 5.
**Independent Test**: `pytest -q tests/test_top_products.py`; plan «Verificación manual», tabla B filas 3 y 16.

- [x] T021 [US4] (A) Consulta y servicio de más vendidos
  - Archivos: `backend/app/repositories/sales.py` (`top_products(db, start, end, limit: int) -> list[Row]`, consulta
    exacta del plan); `backend/app/services/reports.py` (`get_top_products(db, start: date, end: date, limit: int) -> list[dict]`).
  - Reglas: [plan.md «GET /api/reports/top-products»](./plan.md#get-apireportstop-productsfromtolimit): `SUM(quantity)`
    y `SUM(subtotal)` por producto; `GROUP BY Product.id, Product.name`; orden `units DESC, revenue DESC, name ASC`
    (003-d); **sin** filtrar por `active` (incluye desactivados con ventas); `int(...)` sobre las sumas.

- [x] T022 [US4] (A) Ruta `GET /api/reports/top-products` y pruebas
  - Archivos: `backend/app/routers/reports.py` (`@router.get("/api/reports/top-products", response_model=list[TopProductOut])`
    `get_top_products(from_: str | None = Query(None, alias="from"), to: str | None = Query(None), limit: int = Query(5, ge=1, le=50), db=Depends(get_db))`;
    `start, end = dates.resolve_range(from_, to)`; `InvalidDateParam`/`InvalidDateRange` → `HTTPException(422, str(e))`);
    `backend/tests/test_top_products.py` (N); `backend/tests/test_auth.py` (agregar
    `("GET", "/api/reports/top-products", None)` y `test_top_sin_clave_y_limit_invalido_401`).
  - Pruebas: tabla «test_top_products.py» del plan (`limit=1` → Gaseosa 11/27500; por defecto los 5 de la tabla del
    plan; `limit=10` con Galletas 2/2400; tras la demo Gaseosa 13/32500; rango sin ventas `[]`; desempate; inactivos;
    `from` hasta hoy; `limit` 0/51/abc; fechas inválidas).
  - Casos borde: `limit` inválido sin clave → 401 (no 422).
  - Comando: `pytest -q tests/test_top_products.py tests/test_auth.py`.

---

## Phase 8: User Story 5 - Listar las ventas de un periodo (P3)

**Goal**: `GET /api/sales?from=&to=` con detalle, en orden cronológico y hora de Colombia.
**Independent Test**: `pytest -q tests/test_sales_list.py`; plan «Verificación manual», tabla B fila 4.

- [x] T023 [US5] (A) Listado de ventas: repositorio, servicio, ruta y pruebas
  - Archivos: `backend/app/repositories/sales.py` (`list_between(db, start, end) -> list[Sale]`, con
    `selectinload(Sale.items).selectinload(SaleItem.product)` y `order_by(Sale.created_at, Sale.id)`);
    `backend/app/services/sales.py` (`list_sales(db, start: date, end: date) -> list[Sale]`);
    `backend/app/routers/sales.py` (`@router.get("", response_model=list[SaleOut])`
    `get_sales(from_: str | None = Query(None, alias="from"), to: str | None = Query(None), db=Depends(get_db))`;
    `_to_sale_out(sale)` con `dates.to_bogota_iso(sale.created_at)` y `product_name=item.product.name`; 422 de fechas
    como en T022); `backend/tests/test_sales_list.py` (N); `backend/tests/test_auth.py` (agregar
    `("GET", "/api/sales", None)`; quedan 9 rutas en `PROTECTED_ROUTES`).
  - Reglas: [plan.md «GET /api/sales»](./plan.md#get-apisalesfromto) (003-b) y
    [«Parámetros de fecha comunes»](./plan.md#parámetros-de-fecha-comunes-003-c); sin `limit`.
  - Pruebas: tabla «test_sales_list.py» del plan (9 ventas con totales, pagos y horas exactas; detalle de la venta 1;
    precio conservado tras `PUT` con 2700; rango sin ventas; fechas por defecto; solo `to` anterior a hoy → 422;
    fechas inválidas; 19:30 en el día correcto; nombre de un producto desactivado).
  - Comando: `pytest -q tests/test_sales_list.py tests/test_auth.py`.

---

## Phase 9: Polish, despliegue y verificación en producción

- [x] T024 (A) Validación local completa
  - Comandos: `pytest -q` → todas pasan (001, 002 y 003), **0 skipped, 0 errors**;
    `git grep -nE "datetime\.now\(|utcnow|date\.today\(|time\.time\(|func\.now\(|func\.date\(" -- backend/app backend/seed.py`
    → solo `backend/app/dates.py`; plan «Verificación manual» A y tabla B (filas 1–18, en orden) contra
    `http://localhost:8000`.
  - Revisar: un único `db.commit()` en `create_sale` y ninguno en `repositories/`; el comentario del punto de extensión
    está en `post_sale` después de `create_sale`; ninguna clave en código, logs ni pruebas salvo `"clave-de-prueba"`;
    `.env` sin rastrear (`git status`).

- [ ] T025 (A, USUARIO) Desplegar el backend en Railway
  - Requiere: la 002 desplegada y `railway login` hecho por la persona.
  - Comando (raíz): `railway up ./backend --path-as-root --service backend`; luego
    `curl.exe -i <URL_BACKEND>/health` → 200. Si una ruta de ventas da 500, `railway logs --service backend` y
    `railway redeploy --service backend` (las tablas se crean al arrancar).

- [ ] T026 (A, USUARIO) Cargar productos y ventas en producción
  - Comando (desde `backend/`):
    `$env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; python seed.py --reset ; Remove-Item Env:DATABASE_URL`.
  - Regla: la URL pública no se escribe en ningún archivo ni chat.
  - Terminado cuando: imprime `Base de datos reiniciada: 6 productos y 9 ventas cargados.`

- [ ] T027 (A, USUARIO) Verificar P04–P08 en producción
  - Comandos: plan «Verificación manual», tabla B, con `<URL>` = `<URL_BACKEND>` y `$env:POS_API_KEY` = clave de
    Railway, **en este orden**: seed (T026) → **P07** (fila 2: 86400, 9, 48100/16100/22200) → **P05** (filas 7–8:
    409 Galletas, stock 5) → **P06** (filas 9–10: 409, Gaseosa 24, siguen 9 ventas) → **P04** (filas 11–12: 201 total
    5000, Gaseosa 22) → seed → **P08** (filas 14–16: 201 total 11700 con Papas en `low_stock`; día 98100 y 10 ventas) →
    seed final.
  - Terminado cuando: SC-001 y SC-002 pasan en producción y la base queda recién cargada.

- [ ] T028 [P] (A) Registrar el despliegue en `docs/despliegue.md`
  - Fecha, spec 003, comandos y resultado de T025–T027 (URL del backend sí; clave y URL de base nunca). Anotar que el
    seed se vuelve a correr el miércoles 9 antes de presentar.

- [ ] T029 [P] (A) Cerrar el estado
  - Archivos: `specs/003-ventas/spec.md` («Implementación» → hecha y desplegada);
    `.claude/skills/pos-jarvis/references/estado.md` (1–2 líneas en «Hecho»).

- [ ] T030 (A+B, USUARIO) Commit, push y pull request de `003-ventas`; el otro integrante revisa (el `arquitecto`
  revisa el diff antes del commit).

---

## Dependencies & Execution Order

- **Setup (T001–T003)** → **Foundational (T004–T011)** → historias.
- Dentro de Foundational: T004, T005, T006, T007, T008 en paralelo (T007 después de T003); T009 después de T004 y
  T005; T010 después de T005 y T009; T011 después de T005 y T006.
- **US1 (T012–T014)** primero (MVP). **US2 (T015–T016)** después de T014 (T016 solo necesita T012 y T013).
  **US3 (T017–T018)** necesita Foundational; su `test_demo_deja_el_dia_en_98100_p08` necesita T014. **US6 (T019–T020)**
  solo necesita Foundational. **US4 (T021–T022)** necesita Foundational; `test_top_despues_de_demo` necesita T014.
  **US5 (T023)** necesita Foundational; `test_precio_conservado` y `test_nombre_tras_desactivar` necesitan T014.
- T024 al final de todas las historias; T025 → T026 → T027 → T028/T029 → T030.
- Todas las tareas tocan `backend/`; varias el mismo `routers/sales.py`, `routers/reports.py`, `repositories/sales.py`
  o `tests/test_auth.py`: las marcadas `[P]` son las únicas seguras en paralelo. En paralelo con esta spec, B puede
  avanzar la 004 en `frontend/` con las respuestas del plan.

## Parallel Example

```text
Foundational: T004 (dates.py + test_dates.py) | T005 (models.py) | T006 (schemas.py) | T007 (errors.py + test_errors.py) | T008 (services/products.py)
Tras T013: T016 (test_sales_concurrency.py) en paralelo con T014/T015 (test_sales.py)
Tras Foundational: T019 (test_seed.py) en paralelo con US1
Cierre: T028 (docs/despliegue.md) | T029 (estado y spec)
```

## Implementation Strategy

1. MVP: Setup + Foundational + US1 → P04 y la venta de P08 en local.
2. US2 (P05, P06) y US3 (P07, P08) → los cinco criterios de la entrega en local; US6 asegura los datos.
3. US4 (más vendidos, lo usa Jarvis) y US5 (listado).
4. T024–T027: validación local completa, despliegue y P04–P08 en producción. La spec termina cuando pasan
   desplegadas.
