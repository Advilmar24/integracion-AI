# Implementation Plan: Productos e inventario

**Branch**: `002-productos-inventario` (la crea la persona al empezar a implementar) | **Date**: 2026-12-08 |
**Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/002-productos-inventario/spec.md`

**Estado**: Borrador. Escrito con las opciones recomendadas, aprobadas el 2026-12-08, de las [decisiones](#decisiones) 002-a a
002-g; si la persona elige otra opción, se ajustan spec, este plan y las tareas antes de implementar. La
spec sigue en «Borrador (pendiente de aprobación)».

## Summary

Agregar al backend de la 001 el catálogo de productos: tabla `products` (creada por el `create_all` que ya está en el
lifespan), dependencia `require_api_key` con comparación en tiempo constante contra `settings.api_key`, las cinco rutas
de `references/api.md` (listar con búsqueda tolerante, crear, editar, desactivar, stock bajo), un manejador que
devuelve los 422 como `{"detail": "mensaje"}` en español, `seed.py --reset` con los 6 productos y pruebas pytest
contra una base PostgreSQL separada y protegida. Se redespliega solo el backend y se verifica P01–P03 en producción.
Sin dependencias nuevas.

## Technical Context

**Language/Version**: Python 3.12 (`backend/.python-version`).

**Primary Dependencies**: las de `backend/requirements.txt` (FastAPI, Pydantic v2 vía FastAPI, SQLAlchemy 2,
psycopg 3, python-dotenv, httpx, pytest). Ninguna nueva.

**Storage**: PostgreSQL. Local: contenedor `pos-db` con las bases `pos` (desarrollo) y `pos_test` (pruebas).
Producción: servicio Postgres de Railway.

**Testing**: pytest + `fastapi.testclient.TestClient` contra PostgreSQL real en `TEST_DATABASE_URL` (002-f).
`backend/pytest.ini` con `pythonpath = .` (ver [Decisiones técnicas](#decisiones-técnicas)).

**Target Platform**: Railway (servicio `backend`).

**Project Type**: servicio web; en esta spec solo cambia `backend/`.

**Performance Goals**: cada consulta del catálogo responde en < 1 s con el servicio activo.

**Constraints**: contratos de `references/api.md` y `references/modelo-datos.md`; sin migraciones; sin dependencias
nuevas; mensajes en español; dinero entero; no tocar `/health`, CORS ni el lifespan de la 001.

**Scale/Scope**: 1 tabla, 5 rutas, 6–20 productos, 1 comando de carga.

## Constitution Check

*GATE: pasa antes del diseño y se revisó otra vez al terminarlo (sin cambios).*

| Principio | Cómo lo cumple este plan | Estado |
|---|---|---|
| I. Simplicidad | Solo las 5 rutas de `api.md`; sin `GET /{id}`, reactivación, paginación, índices extra ni dependencias. Búsqueda tolerante en Python (sin extensiones). | ✅ |
| II. Ninguna funcionalidad sin spec | Spec 002 con criterios; decisiones 002-a…g aprobadas por la persona; no se implementa hasta aprobar la spec. | ✅ (pendiente aprobación) |
| III. Capas y contratos | router → servicio → repositorio; DDL literal; rutas y códigos de `api.md`; errores `{"detail": "..."}` incluido el 422. | ✅ |
| IV. Agente solo lee por API | No aplica directo; deja `GET /api/products?name=` y `/low-stock` listos para `consultar_stock` y `productos_con_stock_bajo`. | ✅ |
| V. Secretos fuera | `API_KEY` y `TEST_DATABASE_URL` solo en variables / `backend/.env`; la clave nunca en respuestas ni logs; la URL pública de Postgres la maneja la persona. | ✅ |
| VI. Pruebas obligatorias | La regla crítica es de la 003, pero la 002 prueba clave, validaciones, 409, 404, búsqueda, stock bajo y seed contra base separada con protección `_test`. | ✅ |
| VII. Desplegar por CLI | `railway up` + seed por CLI; registro en `docs/despliegue.md`. | ✅ |
| VIII. Español | Mensajes 401/404/409/422 en español; código en inglés. | ✅ |

## Decisiones técnicas

Una línea por decisión, con su razón. Las que cambian comportamiento son las [decisiones](#decisiones) 002-a a 002-g.

- **Ampliar la 001 sin reescribirla**: `config.py` ya expone `settings.api_key` (sin constante de módulo) y `main.py`
  ya llama `create_all`; solo se agregan `get_db()`, `Product`, el manejador 422 y el router. `/health`, CORS y
  lifespan no cambian.
- **Capas router → servicio → repositorio**: el servicio lanza excepciones de dominio (`ProductNotFound`,
  `DuplicateProductName`) y el router las traduce a 404/409; `HTTPException` en el servicio acoplaría capas y
  complicaría la 003.
- **Clave como dependencia del router**: se resuelve antes del cuerpo (sin clave y con datos inválidos → 401, no
  422); excepción aceptada: un cuerpo que ni siquiera es JSON lo rechaza FastAPI (422) antes de las dependencias.
- **`compare_digest` sobre bytes UTF-8**: tiempo constante y sin `TypeError` con claves no ASCII.
- **`settings.api_key` se lee en cada llamada**: así las pruebas la sustituyen con `monkeypatch.setattr`.
- **`SessionLocal` sin `expire_on_commit=False`**: no se toca la 001; el servicio hace `db.refresh()` tras cada
  `commit`.
- **Tabla creada por el lifespan de la 001**: basta definir `Product` en `app/models.py`; si la base no estaba lista
  al arrancar en Railway, `railway redeploy --service backend`.
- **Búsqueda tolerante en Python** (002-a): sin `unaccent` (exige `CREATE EXTENSION`) ni `LIKE`, así `%`, `_`, `\` y
  comillas no necesitan escape; con decenas de productos el costo es despreciable.
- **Umbral de 3 caracteres al quitar «s»/«es»**: evita que «gas» se vuelva «ga» y traiga «Galletas».
- **Nombre único con `normalize_text` contra todos los productos** (002-b): evita «Café 250 g» y «Cafe 250 g» como
  dos productos; la `UNIQUE` del DDL se queda y cubre la carrera (`IntegrityError` → mismo 409).
- **Enteros estrictos (`strict=True`) con `le=2147483647`**: rechazan `"2500"`, `2500.5`, `true` y evitan un 500
  de PostgreSQL por desbordamiento.
- **Textos con `strip_whitespace` antes de medir**: `"   "` da `string_too_short`; campos extra se ignoran
  (`extra="ignore"` por defecto).
- **Manejador propio del 422** (002-e): FastAPI responde una lista en inglés, lo que contradice `api.md` y FR-009.
- **PostgreSQL real para pruebas** (002-f): SQLite no reproduce `CHECK`, tipos ni el comportamiento de PostgreSQL;
  `pytest.fail` (no `skip`) si la base no es segura.
- **`backend/pytest.ini` con `pythonpath = .`**: `tests/` no tiene `__init__.py` y `pytest` a secas no agregaría
  `backend/` a `sys.path` para importar `app` y `seed`.
- **Cuerpos JSON en PowerShell 5.1 con `[IO.File]::WriteAllText`**: `Out-File -Encoding utf8` agrega BOM y el
  servidor lo rechaza.

## Project Structure

### Documentation (this feature)

```text
specs/002-productos-inventario/
├── spec.md                # de Martin, con los cambios de las decisiones aprobadas
├── plan.md                # este archivo (contratos, modelo, seed y verificación manual incluidos)
├── checklists/requirements.md
└── tasks.md
```

### Source Code

Solo `backend/`. **N** = nuevo, **M** = modificado (existe desde la 001).

```text
backend/
├── app/
│   ├── config.py              # sin cambios (ya tiene settings.api_key)
│   ├── database.py            # M: + get_db()
│   ├── models.py              # M: + Product (Base ya existe)
│   ├── schemas.py             # N: ProductCreate, ProductUpdate, ProductOut
│   ├── security.py            # N: require_api_key
│   ├── errors.py              # N: FIELD_LABELS, validation_message, validation_exception_handler
│   ├── main.py                # M: + exception handler 422 + include_router (lifespan, CORS, /health sin cambios)
│   ├── routers/products.py    # N
│   ├── services/products.py   # N: excepciones, normalize_text, search_variants, reglas
│   └── repositories/products.py  # N
├── tests/
│   ├── conftest.py            # N: base de pruebas protegida, client, auth
│   ├── test_errors.py         # N: unitarias del 422 (sin base)
│   ├── test_search_text.py    # N: unitarias de normalize_text / search_variants (sin base)
│   ├── test_auth.py           # N: P01
│   ├── test_products.py       # N: crear, editar, desactivar (P02)
│   ├── test_search.py         # N: catálogo y búsqueda por API
│   ├── test_low_stock.py      # N: P03
│   ├── test_seed.py           # N
│   └── test_health.py         # sin cambios
├── seed.py                    # N
├── pytest.ini                 # N
└── .env.example               # M: + TEST_DATABASE_URL
```

**Structure Decision**: la de la 001. Módulos con el mismo nombre en `routers/`, `services/` y `repositories/`; se
importan con alias: `from app.services import products as product_service`,
`from app.repositories import products as product_repo`.

## Contratos de esta spec

Rutas, ejemplo de `POST` y códigos: [`references/api.md`](../../.claude/skills/pos-jarvis/references/api.md) (no se
copian aquí). DDL y datos de prueba: [`references/modelo-datos.md`](../../.claude/skills/pos-jarvis/references/modelo-datos.md).
Lo que esas referencias no definen está abajo.

| Método | Ruta | Éxito | Errores |
|---|---|---|---|
| GET | `/api/products?name=` | 200 `[Product]` | 401 |
| POST | `/api/products` | 201 `Product` | 401, 409, 422 |
| PUT | `/api/products/{id}` | 200 `Product` | 401, 404, 409, 422 |
| DELETE | `/api/products/{id}` | 204 sin cuerpo | 401, 404, 422 |
| GET | `/api/products/low-stock` | 200 `[Product]` | 401 |
| GET | `/health` | 200 `{"status":"ok"}` (sin clave, 001) | — |

Rutas que **no** existen: `GET /api/products/{id}`, `PATCH`, borrado físico y reactivación (FastAPI responde lo que
haga por defecto, igual que para rutas o métodos inexistentes: 404/405 sin modificar).

### Objeto `Product`

Respuesta de todas las rutas con cuerpo; exactamente estos 7 campos (enteros `id`, `price`, `stock`, `min_stock`;
booleano `active`), sin campos extra:

```json
{ "id": 1, "name": "Gaseosa 400 ml", "category": "Bebidas", "price": 2500, "stock": 24, "min_stock": 10, "active": true }
```

Reglas de entrada (se validan antes de llegar a la base):

| Campo | Regla en la API |
|---|---|
| `id` | Solo salida. En la ruta `{product_id}` debe ser entero (si no, 422). En el cuerpo se ignora. |
| `name` | Texto; se recortan espacios de los extremos; 1 a 80 caracteres; se guarda recortado. Único entre **todos** los productos (activos e inactivos) comparando con `normalize_text` → 409 (002-b). |
| `category` | Texto; se recortan espacios de los extremos; 1 a 40 caracteres. Sin lista cerrada. |
| `price` | Entero estricto (no texto, decimal ni booleano); `1 ≤ price ≤ 2147483647`. |
| `stock` | Entero estricto; `0 ≤ stock ≤ 2147483647`. |
| `min_stock` | Entero estricto; `0 ≤ min_stock ≤ 2147483647`. Opcional al crear (5); **obligatorio** al editar (002-d). |
| `active` | Solo salida. `true` al crear; pasa a `false` solo con `DELETE` (única transición; sin reactivación). En el cuerpo se ignora. |

Por ruta:
- `GET /api/products?name=`: activos ordenados por `id` (002-c); `name` ausente, vacío o solo espacios → sin filtro;
  `[]` si no hay coincidencias.
- `PUT`: reemplazo completo (002-d); el nombre se compara con los **demás** productos (conservar el propio con otras
  mayúsculas o tildes no es conflicto y se guarda tal como se envía); nunca cambia `active`. Orden de comprobación:
  401 → 422 → 404 → 409. 404 si no existe o está inactivo.
- `DELETE`: pone `active = false`, nunca borra la fila; 404 si no existe o ya estaba inactivo.
- `GET /api/products/low-stock`: activos con `stock <= min_stock`, por `id`, objeto completo. Con los datos de
  prueba (P03): `[{"id": 3, "name": "Papas 45 g", "category": "Snacks", "price": 2200, "stock": 6, "min_stock": 8, "active": true}, {"id": 5, "name": "Galletas", "category": "Snacks", "price": 1200, "stock": 5, "min_stock": 10, "active": true}]`.

### Búsqueda tolerante (002-a)

Se hace en Python sobre los activos (sin `LIKE`):
- `normalize_text(s)`: `unicodedata.normalize("NFKD", s)`, quitar marcas combinantes (tildes, diéresis; «ñ» → «n»),
  `casefold()`, colapsar espacios (`" ".join(s.split())`).
- `search_variants(texto)`: `t = normalize_text(texto)`; vacío → sin filtro. Variantes: `t`; `t[:-2]` si termina en
  «es» y quedan ≥ 3 caracteres; `t[:-1]` si termina en «s» y quedan ≥ 3 caracteres.
- Coincide si alguna variante está contenida en `normalize_text(product.name)`.

Ejemplos con los datos de prueba (los usa `test_search.py`):

| `name` | Resultado (nombres, en orden) |
|---|---|
| (ausente), `""`, `"   "` | Gaseosa 400 ml, Agua 600 ml, Papas 45 g, Chocolatina, Galletas, Café 250 g |
| `gase` | Gaseosa 400 ml |
| `AGUA` | Agua 600 ml |
| `400` | Gaseosa 400 ml |
| `ga` | Gaseosa 400 ml, Galletas |
| `gas` | Gaseosa 400 ml (no se quita la «s»: quedarían 2 caracteres) |
| `cafe`, `CAFÉ`, `café`, `cafes` | Café 250 g |
| `galleta`, `galletas` | Galletas |
| `gaseosas` | Gaseosa 400 ml |
| `xyz`, `%`, `_`, `'`, `"` | (vacío) |

### Errores

Todo error es `application/json` con un único campo `detail` de tipo **texto** en español. Nunca trazas, SQL,
nombres de tablas, la URL de la base ni el valor recibido.

| Código | Cuándo | `detail` |
|---|---|---|
| 401 | Falta `X-API-Key`, no coincide (incluye otra mayúscula o espacio interno) o el servidor no tiene `API_KEY` (`None` o vacía: falla cerrada) | `Falta la clave o es incorrecta` |
| 404 | `PUT`/`DELETE` de un id inexistente o inactivo | `Producto no encontrado` |
| 409 | Nombre de un producto activo (`POST` o `PUT`) | `Ya existe un producto con el nombre «<nombre guardado>»` |
| 409 | Nombre de un producto inactivo | `Ya existe un producto inactivo con el nombre «<nombre guardado>»` |
| 422 | Datos inválidos | ver abajo |
| 503 | Solo si el servidor arrancó sin `DATABASE_URL` (fuera de los casos de la spec) | `Base de datos no disponible` |

- `<nombre guardado>` es el nombre existente tal como está en la base (crear `"gaseosa 400 ML"` →
  `Ya existe un producto con el nombre «Gaseosa 400 ml»`). Comillas `«` (U+00AB) y `»` (U+00BB).
- La clave nunca aparece en respuestas ni logs. El preflight `OPTIONS` no exige clave (CORS de la 001). Espacios al
  inicio o final del encabezado los descarta HTTP (RFC 9110): no se prueban (002-g).

**422** (002-e). Un manejador de `RequestValidationError` responde `422 {"detail": "<mensaje>"}` a partir del
**primer** error de `exc.errors()`, en este orden:
1. `type == "json_invalid"` → `Datos inválidos: el cuerpo no es un JSON válido`
2. `loc == ("body",)` con otro `type` (cuerpo ausente o que no es objeto, p. ej. `[]`) →
   `Datos inválidos: el cuerpo debe ser un objeto JSON`
3. Error de un campo → `Datos inválidos: <etiqueta> <motivo>`

Etiqueta: último elemento de tipo texto de `loc` que no sea `body`, `path` ni `query`, traducido con `FIELD_LABELS`
(la 003 agrega las suyas). Motivo según `type`; los límites salen de `ctx`, formateados con `str()`.

| Campo | Etiqueta | | `type` | Motivo |
|---|---|---|---|---|
| `name` | `nombre` | | `missing` | `es obligatorio` |
| `category` | `categoría` | | `string_too_short` | `no puede estar vacío` |
| `price` | `precio` | | `string_too_long` | `admite máximo {max_length} caracteres` |
| `stock` | `stock` | | `string_type` | `debe ser un texto` |
| `min_stock` | `stock mínimo` | | `greater_than` | `debe ser mayor que {gt}` |
| `product_id` (ruta) | `id` | | `greater_than_equal` | `debe ser mayor o igual que {ge}` |
| otro | el nombre del campo tal cual | | `less_than_equal` | `debe ser menor o igual que {le}` |
| | | | `int_type`, `int_parsing`, `int_from_float` | `debe ser un número entero` |
| | | | cualquier otro | `tiene un valor inválido` |

Ejemplos exactos (los usan las pruebas):

| Entrada | `detail` |
|---|---|
| `price: 0` | `Datos inválidos: precio debe ser mayor que 0` |
| `stock: -1` | `Datos inválidos: stock debe ser mayor o igual que 0` |
| `min_stock: -1` | `Datos inválidos: stock mínimo debe ser mayor o igual que 0` |
| `name: "   "` | `Datos inválidos: nombre no puede estar vacío` |
| `name` de 81 caracteres | `Datos inválidos: nombre admite máximo 80 caracteres` |
| `category: ""` | `Datos inválidos: categoría no puede estar vacío` |
| `category` de 41 caracteres | `Datos inválidos: categoría admite máximo 40 caracteres` |
| `price: "dos mil"` o `price: "2500"` | `Datos inválidos: precio debe ser un número entero` |
| `price: 2500.5` | `Datos inválidos: precio debe ser un número entero` |
| sin `name` | `Datos inválidos: nombre es obligatorio` |
| `price: 3000000000` | `Datos inválidos: precio debe ser menor o igual que 2147483647` |
| `PUT /api/products/abc` | `Datos inválidos: id debe ser un número entero` |
| `PUT` sin `min_stock` | `Datos inválidos: stock mínimo es obligatorio` |
| cuerpo `{"name": ` (cortado) | `Datos inválidos: el cuerpo no es un JSON válido` |
| cuerpo `[]` | `Datos inválidos: el cuerpo debe ser un objeto JSON` |

### Comando `seed.py`

Desde `backend/` con `.venv` activado. Base destino: la de `DATABASE_URL` (variable de entorno; si no está, la de
`backend/.env` vía `load_dotenv()`, que no sobrescribe variables ya definidas). En esta spec **solo los 6
productos**; la 003 agrega las 9 ventas.

| Comando | Efecto | Salida | Código |
|---|---|---|---|
| `python seed.py --reset` | Borra todas las tablas del modelo, las recrea y carga los 6 productos | stdout: `Base de datos reiniciada: 6 productos cargados.` | 0 |
| `python seed.py` (sin argumentos) o con otro argumento | No toca la base | stdout: `Uso: python seed.py --reset  (borra todos los datos y carga los datos de prueba)` | 2 |
| `python seed.py --reset` sin `DATABASE_URL` | No toca nada | stderr: `Falta DATABASE_URL` | 1 |
| `python seed.py --reset` con la base caída | No carga nada | error de SQLAlchemy en stderr | ≠ 0 |

Resultado garantizado: exactamente los 6 productos de la tabla de datos de prueba de
[`references/modelo-datos.md`](../../.claude/skills/pos-jarvis/references/modelo-datos.md), ids 1–6 en ese orden
(Gaseosa 1, Agua 2, Papas 3, Chocolatina 4, Galletas 5, Café 6), todos `active = true`. Dos ejecuciones dejan lo
mismo (los ids vuelven a 1–6).

Interfaz Python (para pruebas y para la 003):
- `PRODUCTS: list[dict]` — los 6 productos, claves `name`, `category`, `price`, `stock`, `min_stock`.
- `reset_database(engine) -> int` — `Base.metadata.drop_all(engine)`, `Base.metadata.create_all(engine)`, inserta
  `PRODUCTS` con `Session(engine)`, `commit`; devuelve 6.
- `main(argv: list[str]) -> int` — interpreta argumentos; importa `engine` de `app.database` **dentro** de la función
  (importar `seed` en pruebas no usa la base de `DATABASE_URL`).
- `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`

## Diseño por componente (todo responsable A)

### `app/database.py` (M)
- Agregar `def get_db() -> Iterator[Session]`: si `SessionLocal is None` →
  `raise HTTPException(status_code=503, detail="Base de datos no disponible")`; si no, `db = SessionLocal()`,
  `try: yield db` / `finally: db.close()`.
- No cambiar `engine` ni `SessionLocal` (se queda sin `expire_on_commit=False`).

### `app/models.py` (M)
DDL literal de [`references/modelo-datos.md`](../../.claude/skills/pos-jarvis/references/modelo-datos.md). Agregar
debajo de `Base` (que ya existe; `main.py` ya la importa, así `create_all` crea `products`):

- `class Product(Base)`, `__tablename__ = "products"`.
- `id: Mapped[int] = mapped_column(Integer, primary_key=True)` (PostgreSQL genera `SERIAL`).
- `name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)`
- `category: Mapped[str] = mapped_column(String(40), nullable=False)`
- `price: Mapped[int] = mapped_column(Integer, nullable=False)`
- `stock: Mapped[int] = mapped_column(Integer, nullable=False)`
- `min_stock: Mapped[int] = mapped_column(Integer, nullable=False, default=5, server_default=text("5"))`
- `active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))`
- `__table_args__ = (CheckConstraint("price > 0", name="ck_products_price_positive"),
  CheckConstraint("stock >= 0", name="ck_products_stock_non_negative"),
  CheckConstraint("min_stock >= 0", name="ck_products_min_stock_non_negative"))`
- Sin índices ni columnas extra.

### `app/schemas.py` (N)
```python
MAX_INT = 2_147_483_647
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Category = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Price = Annotated[int, Field(strict=True, gt=0, le=MAX_INT)]
Quantity = Annotated[int, Field(strict=True, ge=0, le=MAX_INT)]
```
- `ProductCreate(BaseModel)`: `name: Name`, `category: Category`, `price: Price`, `stock: Quantity`,
  `min_stock: Quantity = 5`.
- `ProductUpdate(BaseModel)`: los mismos cinco, `min_stock: Quantity` **sin** valor por defecto (002-d).
- `ProductOut(BaseModel)`: `model_config = ConfigDict(from_attributes=True)`; `id: int`, `name: str`,
  `category: str`, `price: int`, `stock: int`, `min_stock: int`, `active: bool`.
- Sin `extra="forbid"`: `id`, `active` y otros campos del cuerpo se ignoran.

### `app/security.py` (N)
```python
API_KEY_ERROR = "Falta la clave o es incorrecta"

def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = settings.api_key            # from app.config import settings; se lee en cada llamada
    if not expected or x_api_key is None or not secrets.compare_digest(
        x_api_key.encode("utf-8"), expected.encode("utf-8")
    ):
        raise HTTPException(status_code=401, detail=API_KEY_ERROR)
```
- Importar el objeto (`from app.config import settings`), nunca `from app.config import settings.api_key` ni copiar
  el valor a una constante de módulo: las pruebas usan `monkeypatch.setattr(settings, "api_key", ...)`.
- No registrar la clave en logs. La 003 y la 005 reutilizan esta dependencia.

### `app/errors.py` (N)
- `FIELD_LABELS: dict[str, str]` y `REASONS` según [Errores](#errores).
- `validation_message(errors: Sequence[dict]) -> str`: función pura con el orden de evaluación de [Errores](#errores)
  (solo el primer error; nunca usa `input`).
- `async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse`:
  `JSONResponse(status_code=422, content={"detail": validation_message(exc.errors())})`.

### `app/repositories/products.py` (N)
Reciben `db: Session`; nunca hacen `commit`.

| Función | Consulta |
|---|---|
| `list_active(db) -> list[Product]` | `select(Product).where(Product.active.is_(True)).order_by(Product.id)` |
| `list_low_stock(db) -> list[Product]` | activos con `Product.stock <= Product.min_stock`, `.order_by(Product.id)` |
| `list_all(db) -> list[Product]` | todos (activos e inactivos), `.order_by(Product.id)` — para el control de nombre |
| `get_by_id(db, product_id: int) -> Product \| None` | `db.get(Product, product_id)` (cualquier estado) |
| `add(db, product: Product) -> Product` | `db.add(product)`; `db.flush()`; devuelve `product` |

### `app/services/products.py` (N)
Excepciones de dominio (mensaje en `str(exc)`):
- `ProductNotFound()` → `"Producto no encontrado"`.
- `DuplicateProductName(existing_name: str, existing_active: bool)` →
  `"Ya existe un producto con el nombre «{existing_name}»"` o
  `"Ya existe un producto inactivo con el nombre «{existing_name}»"`.

Funciones puras (002-a), probadas sin base:
- `normalize_text(value: str) -> str`: `unicodedata.normalize("NFKD", value)`, quitar caracteres con
  `unicodedata.combining(c)`, `casefold()`, `" ".join(s.split())`.
- `search_variants(term: str) -> list[str]`: `t = normalize_text(term)`; `[]` si `t == ""`; variantes `[t]`, más
  `t[:-2]` si `t.endswith("es") and len(t) - 2 >= 3`, más `t[:-1]` si `t.endswith("s") and len(t) - 1 >= 3`.
- `matches(name: str, variants: list[str]) -> bool`: alguna variante contenida en `normalize_text(name)`.

Reglas:

| Función | Comportamiento |
|---|---|
| `list_products(db, name: str \| None) -> list[Product]` | `products = product_repo.list_active(db)`; `variants = search_variants(name or "")`; si `variants` vacío → todos; si no, `[p for p in products if matches(p.name, variants)]` (conserva orden por `id`) |
| `list_low_stock(db) -> list[Product]` | `product_repo.list_low_stock(db)` |
| `create_product(db, data: ProductCreate) -> Product` | `_ensure_unique_name(db, data.name, None)`; `product_repo.add(db, Product(**data.model_dump(), active=True))`; `_commit(db, data.name)`; `db.refresh(p)`; devuelve `p` |
| `update_product(db, product_id: int, data: ProductUpdate) -> Product` | `p = product_repo.get_by_id(db, product_id)`; `None` o inactivo → `ProductNotFound`; `_ensure_unique_name(db, data.name, product_id)`; asignar los 5 campos (no `active`); `_commit(db, data.name)`; `db.refresh(p)`; devuelve `p` |
| `deactivate_product(db, product_id: int) -> None` | misma búsqueda y `ProductNotFound`; `p.active = False`; `db.commit()` |
| `_ensure_unique_name(db, name, exclude_id)` | `key = normalize_text(name)`; recorre `product_repo.list_all(db)`; el primero con `p.id != exclude_id` y `normalize_text(p.name) == key` → `DuplicateProductName(p.name, p.active)` |
| `_commit(db, name)` | `try: db.commit()` / `except IntegrityError: db.rollback(); raise DuplicateProductName(name, True)` (carrera contra la `UNIQUE`) |

### `app/routers/products.py` (N)
```python
router = APIRouter(prefix="/api/products", tags=["products"], dependencies=[Depends(require_api_key)])
```
Rutas **en este orden** (`/low-stock` antes que `/{product_id}`):

| Decorador | Función | Respuesta |
|---|---|---|
| `@router.get("/low-stock", response_model=list[ProductOut])` | `get_low_stock(db: Session = Depends(get_db))` | 200 |
| `@router.get("", response_model=list[ProductOut])` | `get_products(name: str \| None = None, db=Depends(get_db))` | 200 |
| `@router.post("", response_model=ProductOut, status_code=201)` | `post_product(data: ProductCreate, db=...)` | 201; `DuplicateProductName` → `HTTPException(409, str(e))` |
| `@router.put("/{product_id}", response_model=ProductOut)` | `put_product(product_id: int, data: ProductUpdate, db=...)` | 200; `ProductNotFound` → 404; `DuplicateProductName` → 409 |
| `@router.delete("/{product_id}", status_code=204)` | `delete_product(product_id: int, db=...) -> Response` | `Response(status_code=204)`; `ProductNotFound` → 404 |

### `app/main.py` (M)
- Agregar `app.add_exception_handler(RequestValidationError, validation_exception_handler)` y
  `app.include_router(products.router)` (`from app.routers import products`).
- Lifespan, CORS y `/health` **sin cambios**.

### `seed.py` (N)
Según [Comando `seed.py`](#comando-seedpy): `PRODUCTS`, `reset_database(engine) -> int`, `main(argv) -> int`.
`from app.database import engine` solo dentro de `main()`; si `engine is None` → imprime `Falta DATABASE_URL` en
stderr y devuelve 1. **Solo los 6 productos**; las ventas las agrega la 003.

### `pytest.ini` (N)
```ini
[pytest]
pythonpath = .
testpaths = tests
```

### `.env.example` (M)
Agregar al final:
```
# Solo local: base separada para pytest (el nombre debe terminar en _test). Nunca en Railway
TEST_DATABASE_URL=postgresql://postgres:pos@localhost:5432/pos_test
```

## Variables por entorno

| Variable | Local | Producción | Cambio en la 002 |
|---|---|---|---|
| `API_KEY` | `backend/.env` (valor local largo) | Railway (paso de la 001) | Empieza a usarse |
| `TEST_DATABASE_URL` | `backend/.env` | **no se define** | Nueva, solo local |
| `DATABASE_URL`, `CORS_ORIGINS`, `NOTIFIER_URL`, `WEBHOOK_SECRET` | sin cambios | sin cambios | — |

## Pruebas

Ubicación `backend/tests/`. Comando: desde `backend/`, `.venv\Scripts\Activate.ps1 ; pytest -q` (o
`pytest -q tests/<archivo>.py`). Terminado = **todas pasan, 0 skipped, 0 errors**, incluida `test_health.py` de la
001. Datos: `seed.PRODUCTS` recargados antes de cada prueba con base (ids 1–6: Gaseosa 1, Agua 2, Papas 3,
Chocolatina 4, Galletas 5, Café 6). Clave de prueba: `"clave-de-prueba"`. En pruebas, la búsqueda se envía con
`client.get("/api/products", params={"name": valor}, headers=auth)` para que `%`, `_` y tildes se codifiquen bien.

### Infraestructura (`tests/conftest.py`)

| Fixture | Alcance | Hace |
|---|---|---|
| `test_engine` | session | Lee `os.environ["TEST_DATABASE_URL"]` (`app.config` ya llamó `load_dotenv()`); `pytest.fail` si falta, si `make_url(url).database` no termina en `_test` o si `url == settings.database_url`. Motor con la URL adaptada a `postgresql+psycopg://`; `Base.metadata.drop_all` + `create_all`; al final `dispose()`. |
| `db_session` | function | `TRUNCATE products RESTART IDENTITY CASCADE`; inserta `seed.PRODUCTS` en orden; `commit`; entrega `Session(test_engine)` para comprobaciones directas; la cierra al final. |
| `client` | function | Depende de `db_session`; `monkeypatch.setattr(settings, "api_key", "clave-de-prueba")`; `app.dependency_overrides[get_db]` = generador con `Session(test_engine)`; devuelve `TestClient(app)` **sin** `with` (no corre el lifespan ni toca `DATABASE_URL`); al final `app.dependency_overrides.clear()`. |
| `auth` | function | `{"X-API-Key": "clave-de-prueba"}` |

Ninguna fixture es `autouse`. Mensajes exactos de `pytest.fail`:
- `Falta TEST_DATABASE_URL en backend/.env (ver specs/002-productos-inventario/plan.md, «Verificación manual»)`
- `TEST_DATABASE_URL debe apuntar a una base cuyo nombre termine en _test`
- `TEST_DATABASE_URL no puede ser igual a DATABASE_URL`

Helper `deactivate(db_session, product_id)` en `conftest.py`: `UPDATE products SET active = false WHERE id = :id` +
`commit` (para probar inactivos sin depender de la ruta `DELETE`).

### `tests/test_errors.py` — 002-e (sin base)

Parametrizada sobre `validation_message` con listas escritas a mano:

| Entrada | Esperado |
|---|---|
| `[{"type": "json_invalid", "loc": ("body", 9)}]` | `Datos inválidos: el cuerpo no es un JSON válido` |
| `[{"type": "model_attributes_type", "loc": ("body",)}]` | `Datos inválidos: el cuerpo debe ser un objeto JSON` |
| `[{"type": "missing", "loc": ("body", "name")}]` | `Datos inválidos: nombre es obligatorio` |
| `[{"type": "greater_than", "loc": ("body", "price"), "ctx": {"gt": 0}}]` | `Datos inválidos: precio debe ser mayor que 0` |
| `[{"type": "string_too_long", "loc": ("body", "category"), "ctx": {"max_length": 40}}]` | `Datos inválidos: categoría admite máximo 40 caracteres` |
| `[{"type": "int_parsing", "loc": ("path", "product_id")}]` | `Datos inválidos: id debe ser un número entero` |
| `[{"type": "otro", "loc": ("body", "campo_x")}]` | `Datos inválidos: campo_x tiene un valor inválido` |
| dos errores (`missing` de `name` y `greater_than` de `price`) | solo el primero |

### `tests/test_search_text.py` — 002-a (sin base)

| Prueba | Esperado |
|---|---|
| `normalize_text("  Café   250 G ")` | `"cafe 250 g"` |
| `normalize_text("CAFÉ")`, `normalize_text("Ñame")` | `"cafe"`, `"name"` |
| `search_variants("gaseosas")` | `["gaseosas", "gaseosa"]` |
| `search_variants("limones")` | `["limones", "limon", "limone"]` |
| `search_variants("gas")` | `["gas"]` (no quita: quedarían 2) |
| `search_variants("")`, `search_variants("   ")` | `[]` |
| `matches("Café 250 g", search_variants("cafes"))` | `True` |
| `matches("Galletas", search_variants("gas"))` | `False` |

### `tests/test_auth.py` — P01, US1

| Prueba | Datos | Esperado |
|---|---|---|
| `test_sin_clave_401` (parametrizada con `PROTECTED_ROUTES`: `GET /api/products`, `GET /api/products/low-stock`, `POST /api/products` con Jugo, `PUT /api/products/1` con Gaseosa completa, `DELETE /api/products/1`) | sin encabezado | 401 `{"detail": "Falta la clave o es incorrecta"}` en las 5 |
| `test_clave_incorrecta_401` (parametrizada) | `X-API-Key`: `otra`, `CLAVE-DE-PRUEBA` (otra mayúscula), `clave de-prueba` (espacio interno) | 401 |
| `test_sin_clave_y_datos_invalidos_401` | `POST` sin clave con `price: 0` | 401 (no 422) |
| `test_servidor_sin_clave_configurada_401` (parametrizada) | `settings.api_key` = `None` y `""`; encabezado `X-API-Key: ""` y `clave-de-prueba` | 401 |
| `test_clave_no_ascii_no_falla` | `X-API-Key` con bytes no ASCII (`"cláve".encode("utf-8")` en el encabezado) | 401, no 500 |
| `test_sin_clave_no_modifica` | `DELETE /api/products/1` sin clave | 401 y en la base Gaseosa sigue `active = true` |
| `test_clave_correcta_200` | `GET /api/products` con `auth` | 200, 6 productos |
| `test_health_sigue_sin_clave` | `GET /health` sin encabezados | 200 `{"status": "ok"}` |

### `tests/test_search.py` — US4 y FR-007 (API)

| Prueba | Datos | Esperado (nombres en orden) |
|---|---|---|
| `test_catalogo_6_activos_en_orden` | `GET /api/products` | 6 objetos en orden de id; el primero = `{"id":1,"name":"Gaseosa 400 ml","category":"Bebidas","price":2500,"stock":24,"min_stock":10,"active":true}` |
| `test_busqueda` (parametrizada con la tabla de [Búsqueda tolerante](#búsqueda-tolerante-002-a)) | `gase`, `AGUA`, `400`, `ga`, `gas`, `cafe`, `CAFÉ`, `cafes`, `galleta`, `galletas`, `gaseosas`, `xyz`, `%`, `_`, `'`, `"` | la lista exacta de la tabla |
| `test_filtro_vacio_devuelve_todo` | `name=""` y `name="   "` | 6 productos |
| `test_inactivo_no_aparece` | `deactivate(5)`; `GET` sin filtro y `name=galle` | sin Galletas / `[]` |

### `tests/test_products.py` — US2, US5, P02

| Prueba | Datos | Esperado |
|---|---|---|
| `test_crear_ejemplo_api` | Jugo 300 ml, Bebidas, 2000, 20, 5 | 201; cuerpo = entrada + `"id": 7`, `"active": true`; aparece en `GET` |
| `test_crear_sin_min_stock_usa_5` | sin `min_stock` | 201, `min_stock == 5` |
| `test_crear_recorta_espacios` | `name: "  Jugo 300 ml  "`, `category: " Bebidas "` | 201, guardados sin espacios en los extremos |
| `test_crear_ignora_id_y_active` | cuerpo con `"id": 99, "active": false` | 201, `id == 7`, `active == true` |
| `test_crear_stock_cero_valido` | `stock: 0` | 201 |
| `test_nombre_repetido_409` (parametrizada) | `Gaseosa 400 ml`, `gaseosa 400 ML`, `Gaseósa  400 ml` | 409 `Ya existe un producto con el nombre «Gaseosa 400 ml»`; siguen 6 filas |
| `test_nombre_de_inactivo_409` | `deactivate(5)`; crear `Galletas` | 409 `Ya existe un producto inactivo con el nombre «Galletas»` |
| `test_crear_invalido_422` (parametrizada con los ejemplos exactos de [Errores](#errores) para `POST`) | `price` 0, `stock` -1, `min_stock` -1, `name` "   ", `name` 81 car., `category` "", `category` 41 car., `price` "dos mil", `price` 2500.5, sin `name`, `price` 3000000000 | 422 con el `detail` exacto; `detail` es `str`; siguen 6 filas |
| `test_cuerpo_no_objeto_422` | cuerpo `[]` (`json=[]`) y `{"name": ` (`content=`, `Content-Type: application/json`) | 422 `...el cuerpo debe ser un objeto JSON` / `...el cuerpo no es un JSON válido` |
| `test_editar_precio` | `PUT /1` con Gaseosa completa y `price: 2300` | 200, `price == 2300`; `GET` lo refleja |
| `test_editar_conserva_propio_nombre` | `PUT /1` con `name: "GASEOSA 400 ML"` | 200, `name == "GASEOSA 400 ML"` |
| `test_editar_con_nombre_de_otro_409` | `PUT /1` con `name: "agua 600 ml"` | 409 `Ya existe un producto con el nombre «Agua 600 ml»`; Gaseosa sin cambios en la base |
| `test_editar_invalido_422` (parametrizada) | `PUT /1` con `price: 0`, `stock: -1`, sin `min_stock` | 422 con el `detail` exacto; Gaseosa sin cambios |
| `test_editar_inexistente_404` | `PUT /999` | 404 `Producto no encontrado` |
| `test_editar_inactivo_404` | `deactivate(5)`; `PUT /5` con `price: 9999` | 404; en la base `price` sigue 1200 |
| `test_editar_no_cambia_active` | `PUT /1` con `"active": false` | 200, `active == true` |
| `test_id_no_entero_422` | `PUT /api/products/abc` y `DELETE /api/products/abc` | 422 `Datos inválidos: id debe ser un número entero` |
| `test_desactivar` | `DELETE /5` | 204 sin cuerpo; `GET` sin Galletas; en la base la fila 5 existe con `active = false` y datos intactos |
| `test_desactivar_inexistente_404` | `DELETE /999` | 404 `Producto no encontrado` |
| `test_desactivar_dos_veces_404` | `DELETE /5` dos veces | 204 y luego 404 |

### `tests/test_low_stock.py` — US3, P03

| Prueba | Datos | Esperado |
|---|---|---|
| `test_low_stock_datos_prueba` | `GET /api/products/low-stock` | 200; nombres `["Papas 45 g", "Galletas"]`; objetos completos (stock 6/min 8 y 5/min 10) |
| `test_stock_igual_al_minimo_cuenta` | `PUT /2` Agua con `stock: 10, min_stock: 10` | aparece Agua 600 ml (orden por id: Agua, Papas, Galletas) |
| `test_stock_cero_cuenta` | `POST` producto con `stock: 0, min_stock: 0` | aparece |
| `test_reponer_saca_de_la_lista` | `PUT /3` Papas con `stock: 9` | `["Galletas"]` |
| `test_inactivo_no_cuenta` | `deactivate(5)` | `["Papas 45 g"]` |
| `test_low_stock_no_es_un_id` | `PUT /api/products/low-stock` con cuerpo válido | 422 `Datos inválidos: id debe ser un número entero` (nunca se trata como producto) |

### `tests/test_seed.py` — US6

| Prueba | Datos | Esperado |
|---|---|---|
| `test_reset_carga_6_productos` | `seed.reset_database(test_engine)` | devuelve 6; filas ids 1–6 con los valores exactos de la tabla de datos de prueba de `references/modelo-datos.md`; todas activas |
| `test_reset_dos_veces_no_duplica` | llamarlo dos veces | 6 filas; ids 1–6 |
| `test_main_sin_reset_no_toca_la_base` | `monkeypatch` de `seed.reset_database` que falla si se llama; `seed.main([])` y `seed.main(["--otra"])` | devuelve 2; `capsys` contiene `Uso: python seed.py --reset` |

`test_seed.py` usa `test_engine` (no `client`); como `reset_database` hace `drop_all`/`create_all`, deja la base
como la espera `db_session`.

## Verificación manual

Comprobación de punta a punta en PowerShell 5.1, en local y en producción (P01–P03).

### Requisitos previos

- 001 funcionando en local (backend `/health` 200). Para producción, 001 desplegada en Railway.
- Contenedor `pos-db` encendido: `docker start pos-db`.
- Base de pruebas (una sola vez): `docker exec pos-db createdb -U postgres pos_test` (si ya existe, seguir).
- Entorno del backend (una sola vez, desde `backend/`): `uv venv --python 3.12` (o `py -3.12 -m venv .venv`),
  `.venv\Scripts\Activate.ps1`, `uv pip install -r requirements.txt` (uv está en
  `%APPDATA%\Python\Python312\Scripts`, fuera del PATH).
- `backend/.env` (ignorado por Git) con `DATABASE_URL=postgresql://postgres:pos@localhost:5432/pos`,
  `API_KEY=<valor local largo>` y `TEST_DATABASE_URL=postgresql://postgres:pos@localhost:5432/pos_test`.
- La clave en una variable de la sesión, sin escribirla en archivos ni en el chat:
  `$env:POS_API_KEY = Read-Host "Clave"` (local: la de `backend/.env`; producción: la de Railway).
- Cuerpos JSON en UTF-8 sin BOM:
  ```powershell
  $f = "$env:TEMP\p.json"
  [IO.File]::WriteAllText($f, '{"name":"Jugo 300 ml","category":"Bebidas","price":2000,"stock":20,"min_stock":5}')
  curl.exe -i -X POST -H "X-API-Key: $env:POS_API_KEY" -H "Content-Type: application/json" --data-binary "@$f" <URL>/api/products
  ```

### A. Local

Desde `backend/` con `.venv` activado:
1. `pytest -q` → todas pasan, **0 skipped, 0 errors** (incluye `test_health.py`).
2. `python seed.py --reset` → `Base de datos reiniciada: 6 productos cargados.`; `python seed.py ; $LASTEXITCODE` →
   mensaje de uso y `2`.
3. `uvicorn app.main:app --reload --port 8000` y recorrer la tabla B con `<URL>` = `http://localhost:8000`.

### B. Criterios (local y producción)

Antes de empezar: `python seed.py --reset` contra la base correspondiente.

| # | Comprobación | Esperado | Criterio |
|---|---|---|---|
| 1 | `curl.exe -i <URL>/api/products` | 401 `{"detail":"Falta la clave o es incorrecta"}` | P01, US1-1 |
| 2 | `curl.exe -i -H "X-API-Key: incorrecta" <URL>/api/products` | 401 | US1-2 |
| 3 | `curl.exe -i <URL>/health` | 200 `{"status":"ok"}` | US1-3 |
| 4 | `curl.exe -s -H "X-API-Key: $env:POS_API_KEY" <URL>/api/products` | 6 productos en orden de id | US1-4, SC-003 |
| 5 | `... "<URL>/api/products?name=gase"` y `?name=AGUA` | `Gaseosa 400 ml`; `Agua 600 ml` | US4-1, US4-2 |
| 6 | `... "<URL>/api/products?name=cafe"` y `?name=gaseosas` | `Café 250 g`; `Gaseosa 400 ml` | US4-5 (002-a) |
| 7 | `... "<URL>/api/products?name=xyz"` y `?name=%25` | `[]` con 200 | US4-4, caso límite |
| 8 | `... <URL>/api/products/low-stock` | exactamente `Papas 45 g` y `Galletas` | **P03**, US3-1 |
| 9 | `POST` con `{"name":"Gaseosa 400 ml","category":"Bebidas","price":2500,"stock":1}` | 409 `Ya existe un producto con el nombre «Gaseosa 400 ml»`; la fila 4 sigue dando 6 | **P02**, US2-2 |
| 10 | `POST` con `price: 0` y otro con `stock: -1` | 422 `Datos inválidos: precio debe ser mayor que 0` / `... stock debe ser mayor o igual que 0` | US2-3, US2-4, SC-002 |
| 11 | `POST` con el cuerpo de Jugo 300 ml | 201 con `"id": 7` y `"active": true` | US2-1 |
| 12 | `PUT <URL>/api/products/7` con Jugo y `price: 2300` | 200 y `price` 2300 | US2-6 |
| 13 | `DELETE <URL>/api/products/7` dos veces | 204; luego 404 `Producto no encontrado` | US5-1, US5-3 |
| 14 | `... "<URL>/api/products?name=jugo"` | `[]` | US5-2, SC-004 |
| 15 | `Measure-Command { curl.exe -s -H "X-API-Key: $env:POS_API_KEY" <URL>/api/products }` | < 1 s | meta de rendimiento |

En producción, al terminar, volver a ejecutar el seed (las filas 11–13 crean y desactivan «Jugo 300 ml»).

### C. Producción (USUARIO)

1. `railway up ./backend --path-as-root --service backend`; `curl.exe -i <URL_BACKEND>/health` → 200.
2. Desde `backend/`: `$env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; python seed.py --reset ; Remove-Item Env:DATABASE_URL`.
   La URL pública no se pega en ningún documento, chat ni `docs/despliegue.md`.
3. Tabla B con `<URL>` = `<URL_BACKEND>` (como mínimo filas 1, 8 y 9 = P01, P03, P02).
4. Registrar fecha, comandos y resultados en `docs/despliegue.md`, sin clave ni URL de base.

Si la fila 4 responde 500 en producción, revisar `railway logs --service backend`: lo más probable es que la tabla no
se creara porque la base no estaba lista al arrancar; `railway redeploy --service backend` y repetir.

## Despliegue (solo lo que cambia)

Requiere que la 001 esté desplegada (T017–T019 de la 001 siguen pendientes en `estado.md`).

1. **USUARIO** — `railway up ./backend --path-as-root --service backend`; `curl.exe -i <URL_BACKEND>/health` → 200.
2. **USUARIO** — seed en producción desde `backend/`:
   `$env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; python seed.py --reset ; Remove-Item Env:DATABASE_URL`.
3. **USUARIO** — [Verificación manual](#verificación-manual), tabla B, contra `<URL_BACKEND>` (P01–P03); al final,
   volver a correr el seed.
4. **A** — registrar en `docs/despliegue.md` fecha, comandos y resultados, sin clave ni URL de base.

No cambian frontend, agent ni Worker. B puede avanzar la 004 con respuestas simuladas según
[Contratos de esta spec](#contratos-de-esta-spec).

## Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| Pruebas contra producción o desarrollo | `TEST_DATABASE_URL` obligatoria, nombre `_test`, distinta de `DATABASE_URL` (conftest falla). |
| `pytest` no encuentra `app` | `pytest.ini` con `pythonpath = .`. |
| Sin PostgreSQL local | Respaldo de 002-f: base `pos_test` en el servidor de Railway (USUARIO). |
| Tabla no creada porque la base no estaba lista al arrancar | El lifespan registra el error; `railway redeploy --service backend` y repetir. |
| Búsqueda tolerante trae más resultados de los esperados | Umbral de 3 caracteres y pruebas con «gas», «ga», «%». Con 6 productos el efecto es visible y controlado. |
| `requirements.txt` sin versiones fijas cambia de comportamiento entre local y Railway | Fuera del alcance de la 002; verificar `pip freeze` local contra las versiones de `estado.md` si algo falla. |
| `seed.py --reset` contra producción por error | Exige `--reset` explícito; es lo esperado el día de la demo. |
| Edición de stock simultánea a una venta (003) | Un solo administrador; la venta usa descuento condicional. Aceptado. |

## Decisiones

**Aprobadas por la persona el 2026-12-08** con la opción A (recomendada) de cada una; los cambios a `spec.md` ya están
aplicados. Antes eran propuestas del arquitecto (también quedan en
`.claude/skills/pos-jarvis/references/estado.md`, «Decisiones»). Este plan está escrito con la opción
recomendada de cada una.

### 002-a — Búsqueda tolerante a tildes y plurales (resuelve el `[NEEDS CLARIFICATION]` de US4)
- **A (recomendada)**: ignorar mayúsculas, tildes y espacios repetidos, y tolerar una «s» o «es» final del texto
  buscado (si quedan ≥ 3 caracteres). Se filtra en Python; sin dependencias. Resuelve también FR-011 de la 006.
- B: solo mayúsculas (`ILIKE` con escape de `%`, `_`, `\`); «cafe» no encuentra «Café» y Jarvis depende del modelo.
- **Cambio exacto propuesto en spec.md** (si se aprueba A):
  - US4, escenario 5 → «5. **Given** la base de prueba, **When** se busca «cafe», «CAFÉ», «galleta» o «gaseosas»,
    **Then** devuelve «Café 250 g», «Café 250 g», «Galletas» y «Gaseosa 400 ml» respectivamente.»
    (se elimina el `[NEEDS CLARIFICATION]`).
  - FR-007 → «El catálogo MUST listar solo productos activos y permitir filtrar por parte del nombre sin distinguir
    mayúsculas, minúsculas ni tildes, y tolerando una «s» o «es» final en el texto buscado.»
  - `checklists/requirements.md`: marcar «No [NEEDS CLARIFICATION] markers remain».

### 002-b — Nombre repetido: ¿se distinguen mayúsculas?
- **A (recomendada)**: repetido = mismo nombre comparado sin mayúsculas, sin tildes y con espacios internos
  colapsados (la misma `normalize_text` de la búsqueda), contra activos **e inactivos**; 409 con mensaje distinto si
  el existente está inactivo. Al editar, el propio nombre con otras mayúsculas no es conflicto.
- B: comparar tal como se escribe (solo la `UNIQUE` del DDL), como dice hoy el supuesto.
- C: solo mayúsculas, sin tildes.
- **Cambio exacto propuesto en spec.md** (si se aprueba A):
  - Supuesto «El nombre se compara tal como se escribe: «Gaseosa 400 ml» y «gaseosa 400 ml» se consideran nombres
    distintos.» → «El nombre se compara sin distinguir mayúsculas, tildes ni espacios repetidos: «gaseosa 400 ML» y
    «Gaseósa 400 ml» son el mismo nombre que «Gaseosa 400 ml». Al editar, conservar el propio nombre con otras
    mayúsculas no es conflicto.»
  - FR-003 → «El sistema MUST rechazar con 409 un nombre que ya use otro producto, activo o no, comparando sin
    distinguir mayúsculas ni tildes.»
  - US2, agregar escenario 10: «**Given** «Gaseosa 400 ml» existe, **When** se crea «gaseosa 400 ML», **Then**
    responde 409.»

### 002-c — Orden y forma de las listas
- **A (recomendada)**: catálogo y stock bajo ordenados por `id` ascendente (stock bajo con datos de prueba:
  Papas 45 g y luego Galletas, como el ejemplo del spec); ambas devuelven el objeto `Product` completo de 7 campos.
- B: stock bajo por `stock` ascendente (Galletas primero) y/o forma reducida `{id, name, stock, min_stock}`.
- **Cambio propuesto en spec.md** (opcional, aclaratorio): al final de FR-007 y FR-008 agregar «, ordenados por su
  identificador».

### 002-d — `PUT` completo o parcial
- **A (recomendada)**: reemplazo completo; los cinco campos obligatorios, `min_stock` sin valor por defecto. Editar
  «solo el precio» = enviar el objeto completo con el precio nuevo (el frontend ya tiene el objeto).
- B: `PUT` parcial (solo los campos enviados).
- **Cambio propuesto en spec.md** (aclaratorio): US2 escenario 6 → «**When** se edita enviando todos sus datos con
  el precio 2300, **Then** ...». Sin cambio en el supuesto (ya dice reemplazo completo).

### 002-e — Formato del 422
- **A (recomendada)**: manejador propio → `422 {"detail": "Datos inválidos: precio debe ser mayor que 0"}`, un solo
  mensaje en español a partir del primer error. Cumple `api.md` y FR-009; el frontend muestra `detail` tal cual en
  todos los errores. La 003 agrega sus etiquetas al mismo diccionario.
- B: lista por defecto de FastAPI (en inglés, `detail` es lista).
- Sin cambio en spec.md (FR-009 ya lo exige).

### 002-f — Dónde corren las pruebas con base de datos
- **A (recomendada)**: base `pos_test` en el contenedor local `pos-db`, en `TEST_DATABASE_URL`; las pruebas se
  niegan a correr si el nombre no termina en `_test` o coincide con `DATABASE_URL`. Respaldo: base `pos_test` aparte
  en el servidor Postgres de Railway (nunca la de producción), creada por la persona.
- C: SQLite en memoria — descartada (no reproduce PostgreSQL).
- Sin cambio en spec.md (el supuesto ya dice base separada).

### 002-g — Clave con espacios (menor)
- El caso límite dice «Clave enviada con espacios ... se trata como incorrecta». Los espacios al inicio o al final
  del encabezado los quita el protocolo HTTP antes de llegar al backend, así que no pueden producir 401.
- **Recomendada**: probar espacios internos y otra mayúscula (401) y ajustar la redacción.
- **Cambio exacto propuesto en spec.md**: caso límite → «Clave enviada con espacios internos o en otra mayúscula: se
  trata como incorrecta (401). Los espacios al inicio o al final los descarta el protocolo HTTP.»

## Complexity Tracking

Sin violaciones de la constitution que justificar.
