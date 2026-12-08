---
description: "Tareas de la spec 002: productos e inventario"
---

# Tasks: Productos e inventario

**Input**: `specs/002-productos-inventario/` ([plan.md](./plan.md), [spec.md](./spec.md))

**Tests**: sí. Constitution VI y la sección «Pruebas» de plan.md definen cada caso con sus datos y resultado. Cada
tarea escribe sus pruebas junto con el código y solo se marca `[x]` si pasan.

**Estado**: Borrador, escrito con las opciones recomendadas de las decisiones 002-a a 002-g (plan.md, «Decisiones»). No se implementa hasta T001.

## Format: `[ID] [P?] [Story] (Responsable) Descripción`

- **[P]**: puede ir en paralelo (archivos distintos, sin dependencias pendientes).
- **[US1]…[US6]**: historia de la spec (US1 clave · US2 crear/editar · US3 stock bajo · US4 búsqueda ·
  US5 desactivar · US6 datos de prueba).
- **(A)** integrante A (la pareja puede repartir). **USUARIO**: exige logins, claves reales, la URL de la base de
  producción o despliegue; ningún agente la ejecuta ni ve esos valores.

## Convenciones para todas las tareas

- Comandos desde `backend/` con el entorno activado: `.venv\Scripts\Activate.ps1`.
- Pruebas: `pytest -q tests/<archivo>.py`; al cerrar cada fase, `pytest -q` completo. Terminado = todas pasan,
  **0 skipped, 0 errors**, y `tests/test_health.py` sigue pasando.
- Mensajes de error: copiar literalmente de [plan.md «Errores»](./plan.md#errores) (con `«` `»` y tildes). Archivos en UTF-8.
- Búsqueda en pruebas: `client.get("/api/products", params={"name": valor}, headers=auth)`.
- No agregar dependencias. No crear rutas fuera de [plan.md «Contratos de esta spec»](./plan.md#contratos-de-esta-spec). No tocar
  `/health`, CORS ni el lifespan de `app/main.py`.

---

## Phase 1: Setup

- [ ] T001 (A+B) Aprobar spec, plan, tareas y decisiones 002-a a 002-g en `specs/002-productos-inventario/`
  - Archivos: `spec.md` (la persona aplica los cambios exactos listados en plan.md «Decisiones» (ya aplicados el 2026-12-08) para las
    opciones aprobadas y cambia el estado a «Aprobada»); `checklists/requirements.md`;
    `.claude/skills/pos-jarvis/references/estado.md` (mover las decisiones de «pendientes» a «Hecho» con fecha).
  - Regla: aprueba la persona (el otro integrante revisa). Si alguna decisión cambia, el arquitecto ajusta antes
    el plan y estas tareas.
  - Terminado cuando: spec sin `[NEEDS CLARIFICATION]` y con estado «Aprobada».

- [ ] T002 (A, USUARIO) Crear la rama de la spec en el repositorio
  - Comandos (raíz): `git checkout main ; git pull ; git checkout -b 002-productos-inventario`.
  - Terminado cuando: `git branch --show-current` muestra `002-productos-inventario`.

- [x] T003 (A) Preparar entorno, base de pruebas y configuración de pytest en `backend/`
  - Archivos: `backend/pytest.ini` (N: `[pytest]`, `pythonpath = .`, `testpaths = tests`); `backend/.env.example`
    (M: agregar al final el comentario y `TEST_DATABASE_URL=postgresql://postgres:pos@localhost:5432/pos_test` del
    plan); `backend/.env` (local, ignorado: `DATABASE_URL`, `API_KEY=<valor local largo>`, `TEST_DATABASE_URL`).
  - Comandos: `docker start pos-db` ; `docker exec pos-db createdb -U postgres pos_test` ;
    en `backend/`: `uv venv --python 3.12` (o `py -3.12 -m venv .venv`) ; `.venv\Scripts\Activate.ps1` ;
    `uv pip install -r requirements.txt` (uv está en `%APPDATA%\Python\Python312\Scripts`).
  - Casos borde: `createdb` dice que ya existe → seguir. Sin Docker ni PostgreSQL local → respaldo de 002-f
    (USUARIO: crear `pos_test` en el servidor Postgres de Railway y poner esa URL en `TEST_DATABASE_URL`).
  - Prueba que lo verifica: `tests/test_health.py` (001).
  - Comando: `pytest -q` → 1 passed (sin `python -m`). `git check-ignore backend/.env` imprime la ruta.

---

## Phase 2: Foundational (bloquea todas las historias)

- [x] T004 [P] (A) Modelo `Product` en `backend/app/models.py`
  - Agregar `class Product(Base)` debajo de `Base` (que ya existe; no tocarla).
  - Reglas: mapeo de [plan.md «app/models.py»](./plan.md#appmodelspy-m) para `Product.id`, `Product.name`,
    `Product.category`, `Product.price`, `Product.stock`, `Product.min_stock`, `Product.active` (DDL literal de
    `references/modelo-datos.md`; nombres de `CheckConstraint` del plan). Sin índices ni columnas extra.
  - Comando: con la base local encendida,
    `python -c "from app.database import engine; from app.models import Base; Base.metadata.create_all(engine)"` y
    `docker exec pos-db psql -U postgres -d pos -c "\d products"` → `id` con `nextval`, `name varchar(80)` con
    índice único, `min_stock` `DEFAULT 5`, `active` `DEFAULT true` y los 3 `CHECK`.

- [x] T005 [P] (A) Esquemas Pydantic en `backend/app/schemas.py`
  - Firmas: `MAX_INT`, `Name`, `Category`, `Price`, `Quantity`, `ProductCreate`, `ProductUpdate`, `ProductOut`
    (código del plan, «app/schemas.py»).
  - Reglas: [plan.md «Objeto Product»](./plan.md#objeto-product) `Product.name`, `Product.category` (recorte y longitudes);
    `Product.price`, `Product.stock`, `Product.min_stock` (enteros estrictos, `le=2147483647`); `Product.min_stock`
    con 5 en `ProductCreate` y **obligatorio** en `ProductUpdate` (002-d); `Product.id` y `Product.active` no están
    en los esquemas de entrada. Sin `extra="forbid"`.
  - Casos borde: `"2500"`, `2500.5`, `true` en `price` → `int_type`; `"   "` en `name` → `string_too_short`.
  - Comando: `python -c "from app.schemas import ProductCreate as P; print(P(name=' A ', category='B', price=1, stock=0).model_dump())"`
    → `{'name': 'A', 'category': 'B', 'price': 1, 'stock': 0, 'min_stock': 5}`.

- [x] T006 [P] (A) Validación de la clave en `backend/app/security.py`
  - Firmas: `API_KEY_ERROR = "Falta la clave o es incorrecta"`;
    `require_api_key(x_api_key: str | None = Header(default=None)) -> None` (código del plan).
  - Reglas: [plan.md «Errores»](./plan.md#errores) (fila 401). `from app.config import settings`
    y leer `settings.api_key` **en cada llamada** (no hay `API_KEY` de módulo); `settings.api_key` `None` o vacía →
    401; comparar bytes UTF-8 con `secrets.compare_digest` (tiempo constante); nunca registrar la clave.
  - Casos borde: encabezado ausente, vacío, incorrecto, otra mayúscula, espacio interno, bytes no ASCII (no debe
    lanzar `TypeError`).
  - Prueba que lo verifica: `tests/test_auth.py` (T013).

- [x] T007 [P] (A) Errores 422 en español en `backend/app/errors.py` y `backend/tests/test_errors.py`
  - Firmas: `FIELD_LABELS: dict[str, str]`; `validation_message(errors: Sequence[dict]) -> str` (pura);
    `async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse`.
  - Reglas: etiquetas, motivos y orden de evaluación de [plan.md «Errores»](./plan.md#errores)
    (422); solo el primer error; nunca incluir `input`. (El registro en `main.py` va en T011.)
  - Prueba: `tests/test_errors.py`, tabla «test_errors.py» del plan (8 casos, sin base).
  - Comando: `pytest -q tests/test_errors.py` → 8 passed.

- [x] T008 [P] (A) Búsqueda y comparación de nombres (funciones puras) en `backend/app/services/products.py` y `backend/tests/test_search_text.py`
  - Firmas: `normalize_text(value: str) -> str`; `search_variants(term: str) -> list[str]`;
    `matches(name: str, variants: list[str]) -> bool`; excepciones `ProductNotFound` y
    `DuplicateProductName(existing_name: str, existing_active: bool)` con los mensajes exactos del plan.
  - Reglas: 002-a ([plan.md «Búsqueda tolerante»](./plan.md#búsqueda-tolerante-002-a)); umbral de 3
    caracteres al quitar «es»/«s»; `unicodedata` de la biblioteca estándar (sin dependencias).
  - Prueba: `tests/test_search_text.py`, tabla del plan (sin base).
  - Comando: `pytest -q tests/test_search_text.py`.

- [x] T009 (A) `get_db()` en `backend/app/database.py`
  - Firma: `def get_db() -> Iterator[Session]`; si `SessionLocal is None` →
    `HTTPException(status_code=503, detail="Base de datos no disponible")`; si no, `try: yield db` /
    `finally: db.close()`.
  - Reglas: no cambiar `engine` ni `SessionLocal` (sin `expire_on_commit=False`; el servicio hace `db.refresh`).
  - Comando: `python -c "from app.database import get_db"` sin error con la base apagada;
    `pytest -q tests/test_health.py` sigue pasando.

- [x] T010 (A) Comando de datos de prueba `backend/seed.py` (solo productos)
  - Firmas: `PRODUCTS: list[dict]`; `reset_database(engine) -> int`; `main(argv: list[str]) -> int`;
    `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`.
  - Reglas: [plan.md «Comando seed.py»](./plan.md#comando-seedpy) (textos y códigos de salida exactos); valores y orden
    de la tabla de datos de prueba de `references/modelo-datos.md` (`Product.name` con tildes exactas, p. ej. `Café 250 g`;
    `Product.price`, `Product.stock`, `Product.min_stock` enteros); `drop_all` + `create_all` (reinicia ids);
    `from app.database import engine` solo dentro de `main()`; **sin ventas** (las agrega la 003).
  - Casos borde: sin argumentos u otro argumento → uso y 2 sin tocar la base; `engine is None` → `Falta DATABASE_URL`
    en stderr y 1; dos ejecuciones seguidas no duplican.
  - Comando: `python seed.py --reset` → `Base de datos reiniciada: 6 productos cargados.`;
    `docker exec pos-db psql -U postgres -d pos -c "select id,name,price,stock,min_stock,active from products order by id"`
    → las 6 filas; `python seed.py ; $LASTEXITCODE` → uso y `2`.
  - Prueba que lo verifica: `tests/test_seed.py` (T021).

- [x] T011 (A) Router registrado, repositorio base y manejador 422
  - Archivos: `backend/app/routers/products.py` (N: `router = APIRouter(prefix="/api/products", tags=["products"], dependencies=[Depends(require_api_key)])`,
    sin rutas aún); `backend/app/repositories/products.py` (N: imports y `get_by_id(db, product_id: int) -> Product | None`);
    `backend/app/main.py` (M: `app.add_exception_handler(RequestValidationError, validation_exception_handler)` y
    `app.include_router(products.router)`; lifespan, CORS y `/health` sin cambios).
  - Comando: `python -c "import app.main"` sin error; `pytest -q` pasa (health, errors, search_text).

- [x] T012 (A) Infraestructura de pruebas con base separada en `backend/tests/conftest.py`
  - Fixtures: `test_engine` (session), `db_session`, `client`, `auth` y helper `deactivate(db_session, product_id)`,
    según plan «Pruebas / Infraestructura».
  - Reglas: los tres mensajes exactos de `pytest.fail`; URL adaptada a `postgresql+psycopg://`;
    `TRUNCATE products RESTART IDENTITY CASCADE` + `seed.PRODUCTS` antes de cada prueba con base;
    `monkeypatch.setattr(settings, "api_key", "clave-de-prueba")`; `app.dependency_overrides[get_db]`;
    `TestClient(app)` **sin** `with`; `app.dependency_overrides.clear()` al final; **ninguna fixture `autouse`**.
  - Casos borde: sin `TEST_DATABASE_URL` → las pruebas con base fallan con el mensaje (no se omiten);
    `TEST_DATABASE_URL` apuntando a `pos` → falla con el mensaje `_test`; las pruebas sin base siguen corriendo.
  - Comando: quitar temporalmente `TEST_DATABASE_URL` del `.env` y correr una prueba con `client` (se escribe en T013)
    → falla con `Falta TEST_DATABASE_URL...`; restaurarla → pasa. `pytest -q tests/test_health.py` pasa en ambos casos.

**Checkpoint**: `pytest -q` → health, errors y search_text pasan; conftest listo.

---

## Phase 3: User Story 1 - Solo quien tiene la clave usa la tienda (P1) 🎯 MVP

**Goal**: toda ruta `/api/products*` responde 401 sin clave válida; `/health` sigue abierta.
**Independent Test**: `pytest -q tests/test_auth.py`; plan «Verificación manual», tabla B filas 1–4.

- [x] T013 [US1] (A) Catálogo sin filtro protegido y pruebas de la clave
  - Archivos: `backend/app/repositories/products.py` (`list_active(db) -> list[Product]`, activos `order_by(Product.id)`);
    `backend/app/services/products.py` (`list_products(db, name: str | None) -> list[Product]`; en esta tarea puede
    ignorar `name`, el filtro llega en T023); `backend/app/routers/products.py`
    (`@router.get("", response_model=list[ProductOut])` `get_products(name: str | None = None, db: Session = Depends(get_db))`);
    `backend/tests/test_auth.py`.
  - Reglas: [plan.md «Errores»](./plan.md#errores) (401); lista `PROTECTED_ROUTES` de tuplas
    `(método, url, cuerpo)` que por ahora solo tiene `("GET", "/api/products", None)`; T016, T018, T020 y T025
    agregan las demás.
  - Pruebas: tabla «test_auth.py» del plan (las que aplican a `GET`: sin clave, clave incorrecta parametrizada,
    servidor sin clave, no ASCII, clave correcta 200 con 6 productos, health sin clave).
  - Comando: `pytest -q tests/test_auth.py`.

**Checkpoint**: P01 cubierto en local.

---

## Phase 4: User Story 2 - Crear y editar productos (P1)

**Goal**: crear y editar con validaciones, 409 por nombre repetido y 404 por inexistente o inactivo.
**Independent Test**: `pytest -q tests/test_products.py`; plan «Verificación manual», tabla B filas 9–12.

- [x] T014 [US2] (A) Repositorio para crear y comprobar nombres en `backend/app/repositories/products.py`
  - Firmas: `list_all(db) -> list[Product]` (activos e inactivos, `order_by(Product.id)`);
    `add(db, product: Product) -> Product` (`db.add`, `db.flush`). Nunca `commit`.

- [x] T015 [US2] (A) Servicio de creación en `backend/app/services/products.py`
  - Firmas: `create_product(db, data: ProductCreate) -> Product`; `_ensure_unique_name(db, name: str, exclude_id: int | None) -> None`;
    `_commit(db, name: str) -> None` (tabla del plan).
  - Reglas: 002-b — comparar `normalize_text` contra **todos** los productos ([plan.md «Objeto Product»](./plan.md#objeto-product)
    `Product.name`); mensaje con el nombre guardado y variante «inactivo»; `IntegrityError` → `rollback` +
    `DuplicateProductName`; `db.refresh(p)` tras el `commit`; `active=True` siempre (`Product.active`).

- [x] T016 [US2] (A) Ruta `POST` y pruebas de creación
  - Archivos: `backend/app/routers/products.py` (`@router.post("", response_model=ProductOut, status_code=201)`
    `post_product(data: ProductCreate, db=Depends(get_db))`; `DuplicateProductName` → `HTTPException(409, str(e))`);
    `backend/tests/test_products.py`; `backend/tests/test_auth.py` (agregar `("POST", "/api/products", JUGO)` a
    `PROTECTED_ROUTES` y la prueba `test_sin_clave_y_datos_invalidos_401`).
  - Pruebas: del plan, `test_crear_ejemplo_api`, `test_crear_sin_min_stock_usa_5`, `test_crear_recorta_espacios`,
    `test_crear_ignora_id_y_active`, `test_crear_stock_cero_valido`, `test_nombre_repetido_409` (3 variantes),
    `test_nombre_de_inactivo_409`, `test_crear_invalido_422` (11 casos), `test_cuerpo_no_objeto_422`.
  - Casos borde: tras cada 409/422 siguen 6 filas en la base (consultar con `db_session`).
  - Comando: `pytest -q tests/test_products.py tests/test_auth.py`.

- [x] T017 [US2] (A) Servicio de edición en `backend/app/services/products.py`
  - Firma: `update_product(db, product_id: int, data: ProductUpdate) -> Product`.
  - Reglas: `get_by_id`; `None` o `not p.active` → `ProductNotFound`; `_ensure_unique_name(db, data.name, product_id)`
    (el propio nombre con otras mayúsculas no es conflicto); asignar los 5 campos, nunca `active`;
    `_commit` + `db.refresh`. Orden: 404 antes que 409.

- [x] T018 [US2] (A) Ruta `PUT` y pruebas de edición
  - Archivos: `backend/app/routers/products.py` (`@router.put("/{product_id}", response_model=ProductOut)`
    `put_product(product_id: int, data: ProductUpdate, db=Depends(get_db))`; 404 y 409 desde las excepciones);
    `backend/tests/test_products.py`; `backend/tests/test_auth.py` (agregar `("PUT", "/api/products/1", GASEOSA_COMPLETA)`).
  - Pruebas: del plan, `test_editar_precio`, `test_editar_conserva_propio_nombre`, `test_editar_con_nombre_de_otro_409`,
    `test_editar_invalido_422`, `test_editar_inexistente_404`, `test_editar_inactivo_404` (usa `deactivate`),
    `test_editar_no_cambia_active`, `test_id_no_entero_422` (parte `PUT`).
  - Comando: `pytest -q tests/test_products.py tests/test_auth.py`.

**Checkpoint**: P02 cubierto en local.

---

## Phase 5: User Story 3 - Ver qué productos están en stock bajo (P1)

**Goal**: `GET /api/products/low-stock` devuelve los activos con `stock <= min_stock`, por `id`.
**Independent Test**: `pytest -q tests/test_low_stock.py`; plan «Verificación manual», tabla B fila 8.

- [x] T019 [US3] (A) Repositorio y servicio de stock bajo
  - Archivos: `backend/app/repositories/products.py` (`list_low_stock(db) -> list[Product]`: `Product.active.is_(True)`,
    `Product.stock <= Product.min_stock`, `order_by(Product.id)`); `backend/app/services/products.py`
    (`list_low_stock(db) -> list[Product]`).
  - Reglas: stock bajo = activo con `stock <= min_stock` (`references/modelo-datos.md`); orden 002-c.

- [x] T020 [US3] (A) Ruta `/low-stock` (primera del router) y pruebas P03
  - Archivos: `backend/app/routers/products.py` (`@router.get("/low-stock", response_model=list[ProductOut])`
    `get_low_stock(db=Depends(get_db))`, **declarada al principio del archivo, antes de `GET ""` y de cualquier ruta
    con `{product_id}`**); `backend/tests/test_low_stock.py`; `backend/tests/test_auth.py` (agregar
    `("GET", "/api/products/low-stock", None)`).
  - Pruebas: tabla «test_low_stock.py» del plan (incluye `test_low_stock_no_es_un_id`).
  - Casos borde: stock igual al mínimo cuenta; stock 0 cuenta; inactivo no cuenta.
  - Comando: `pytest -q tests/test_low_stock.py tests/test_auth.py`.

**Checkpoint**: P03 cubierto en local.

---

## Phase 6: User Story 6 - Cargar los productos de prueba (P1)

**Goal**: `seed.py --reset` deja siempre los mismos 6 productos.
**Independent Test**: `pytest -q tests/test_seed.py`; ejecutar el seed dos veces.

- [x] T021 [P] [US6] (A) Pruebas del comando de carga en `backend/tests/test_seed.py`
  - Pruebas: tabla «test_seed.py» del plan (usa `test_engine`, no `client`).
  - Casos borde: dos ejecuciones → 6 filas, ids 1–6; `main([])` y `main(["--otra"])` → 2 sin llamar a
    `reset_database`.
  - Comando: `pytest -q tests/test_seed.py`.

- [x] T022 [US6] (A) Verificación manual del seed en la base local `pos`
  - Comando: `python seed.py --reset` dos veces y la consulta `psql` de T010 → 6 filas, sin duplicados.

---

## Phase 7: User Story 4 - Buscar productos por nombre (P2)

**Goal**: filtro parcial tolerante a mayúsculas, tildes y plural (002-a).
**Independent Test**: `pytest -q tests/test_search.py`; plan «Verificación manual», tabla B filas 5–7.

- [x] T023 [US4] (A) Filtro en `list_products` de `backend/app/services/products.py`
  - Regla: `variants = search_variants(name or "")`; vacío → todos los activos; si no,
    `[p for p in product_repo.list_active(db) if matches(p.name, variants)]` (conserva orden por `id`). Sin `LIKE`
    ni SQL con texto: `%`, `_`, `\` y comillas son caracteres normales.

- [x] T024 [US4] (A) Pruebas de catálogo y búsqueda en `backend/tests/test_search.py`
  - Pruebas: tabla «test_search.py» del plan (parametrizada con la tabla de ejemplos de
    [plan.md «Búsqueda tolerante»](./plan.md#búsqueda-tolerante-002-a)).
  - Comando: `pytest -q tests/test_search.py`.

---

## Phase 8: User Story 5 - Desactivar un producto (P2)

**Goal**: `DELETE` pone `active = false`, responde 204 y el producto desaparece de catálogo, búsqueda y stock bajo.
**Independent Test**: pruebas de desactivación en `tests/test_products.py`; plan «Verificación manual», tabla B filas 13–14.

- [x] T025 [US5] (A) Servicio, ruta `DELETE` y pruebas de desactivación
  - Archivos: `backend/app/services/products.py` (`deactivate_product(db, product_id: int) -> None`: `None` o
    inactivo → `ProductNotFound`; `p.active = False`; `db.commit()`; nunca `db.delete`);
    `backend/app/routers/products.py` (`@router.delete("/{product_id}", status_code=204)`
    `delete_product(product_id: int, db=Depends(get_db)) -> Response`, devuelve `Response(status_code=204)`; 404);
    `backend/tests/test_products.py`; `backend/tests/test_auth.py` (agregar `("DELETE", "/api/products/1", None)` y
    `test_sin_clave_no_modifica`).
  - Reglas: [plan.md «Objeto Product»](./plan.md#objeto-product) `Product.active` (única transición activo → inactivo).
  - Pruebas: del plan, `test_desactivar`, `test_desactivar_inexistente_404`, `test_desactivar_dos_veces_404`,
    `test_id_no_entero_422` (parte `DELETE`).
  - Comando: `pytest -q tests/test_products.py tests/test_auth.py`.

---

## Phase 9: Polish, despliegue y verificación en producción

- [ ] T026 (A) Validación local completa
  - Comando: `pytest -q` → todas pasan, **0 skipped, 0 errors**; plan «Verificación manual» A y tabla B (filas 1–15) contra
    `http://localhost:8000`.
  - Revisar: `/low-stock` es la primera ruta del router; ninguna clave en código, logs ni pruebas salvo
    `"clave-de-prueba"`; `.env` sin rastrear (`git status`).

- [ ] T027 (A, USUARIO) Desplegar el backend en Railway
  - Requiere: 001 desplegada (T017–T019 de la 001) y `railway login` hecho por la persona.
  - Comando (raíz): `railway up ./backend --path-as-root --service backend`; luego
    `curl.exe -i <URL_BACKEND>/health` → 200. Si `/api/products` da 500, `railway logs --service backend` y
    `railway redeploy --service backend` (la tabla se crea al arrancar).

- [ ] T028 (A, USUARIO) Cargar los 6 productos en producción
  - Comando (desde `backend/`):
    `$env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; python seed.py --reset ; Remove-Item Env:DATABASE_URL`.
  - Regla: la URL pública no se escribe en ningún archivo ni chat.
  - Terminado cuando: imprime `Base de datos reiniciada: 6 productos cargados.`

- [ ] T029 (A, USUARIO) Verificar P01–P03 en producción
  - Comandos: plan «Verificación manual», tabla B, con `<URL>` = `<URL_BACKEND>` y `$env:POS_API_KEY` = clave de Railway; como mínimo:
    fila 1 (**P01**: sin clave → 401), fila 9 (**P02**: nombre repetido → 409), fila 8 (**P03**: low-stock →
    exactamente Papas 45 g y Galletas). Al terminar, repetir T028 para dejar los datos limpios.
  - Terminado cuando: SC-001 a SC-004 pasan en producción.

- [ ] T030 [P] (A) Registrar el despliegue en `docs/despliegue.md`
  - Fecha, spec 002, comandos y resultado de T027–T029 (URL del backend sí; clave y URL de base nunca).

- [ ] T031 [P] (A) Cerrar el estado
  - Archivos: `specs/002-productos-inventario/spec.md` («Implementación» → hecha y desplegada);
    `.claude/skills/pos-jarvis/references/estado.md` (1–2 líneas en «Hecho»).

- [ ] T032 (A+B, USUARIO) Commit, push y pull request de `002-productos-inventario`; el otro integrante revisa (el
  `arquitecto` revisa el diff antes del commit).

---

## Dependencies & Execution Order

- **Setup (T001–T003)** → **Foundational (T004–T012)** → historias.
- Dentro de Foundational: T004, T005, T006, T007, T008 en paralelo; T009 cuando se quiera; T010 después de T004; T011 después de
  T006, T007 y T009; T012 después de T004, T009 y T010.
- **US1 (T013)** primero (MVP). **US2 (T014–T018)** después de US1. **US3 (T019–T020)** puede empezar tras US1, pero
  sus pruebas de edición (`PUT`) necesitan T018. **US6 (T021–T022)** solo necesita Foundational. **US4 (T023–T024)**
  necesita T013. **US5 (T025)** necesita T013.
- T026 al final de todas las historias; T027 → T028 → T029 → T030/T031 → T032.
- Todas las tareas tocan `backend/` y varias el mismo `routers/products.py` o `services/products.py`: las marcadas
  `[P]` son las únicas seguras en paralelo. En paralelo con esta spec, B puede avanzar la 004 en `frontend/`.

## Parallel Example

```text
Foundational: T004 (models.py) | T005 (schemas.py) | T006 (security.py) | T007 (errors.py + test_errors.py) | T008 (funciones puras + test_search_text.py)
Tras Foundational: T021 (test_seed.py) en paralelo con T013 (US1)
Cierre: T030 (docs/despliegue.md) | T031 (estado y spec)
```

## Implementation Strategy

1. MVP: Setup + Foundational + US1 → P01 en local.
2. US2 (P02) y US3 (P03) → los tres criterios de la entrega en local; US6 asegura los datos.
3. US4 y US5 (P2).
4. T026–T029: validación local completa, despliegue y P01–P03 en producción. La spec termina cuando pasan
   desplegadas.
