# Implementation Plan: Ventas

**Branch**: `003-ventas` (la crea la persona al empezar a implementar) | **Date**: 2026-12-08 |
**Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/003-ventas/spec.md`

**Estado**: Borrador. Escrito con la opción recomendada de cada [decisión abierta](#decisiones-abiertas) 003-a a
003-i, **aprobadas por la persona el 2026-12-08 con la opción A**. La spec sigue en «Borrador (pendiente de
aprobación)»; los cambios que proponía este plan a `spec.md` ya se aplicaron (T001).

## Summary

Agregar al backend de la 002 las ventas: tablas `sales` y `sale_items` (DDL literal, creadas por el `create_all` del
lifespan), `POST /api/sales` en **una** transacción que suma cantidades repetidas, comprueba 404 antes de tocar stock,
descuenta con `UPDATE ... WHERE id = :id AND active AND stock >= :q RETURNING ...` por id ascendente, toma el precio
de la base y revierte todo (409) si algo no alcanza; `GET /api/sales`, `GET /api/summary/today` y
`GET /api/reports/top-products` con días de America/Bogota leídos de un único reloj (`app/dates.py`); las 9 ventas de
prueba en `seed.py --reset` y pruebas pytest (incluida una de concurrencia determinista) contra `pos_test`. Queda
definido, sin implementar, dónde la 005 enviará los eventos `sale` y `low_stock`. Se redespliega solo el backend y se
verifican P04–P08 en producción. Sin dependencias nuevas.

## Technical Context

**Language/Version**: Python 3.12 (`backend/.python-version`).

**Primary Dependencies**: las de `backend/requirements.txt` (FastAPI, Pydantic v2, SQLAlchemy 2, psycopg 3,
python-dotenv, httpx, **tzdata**, pytest). Biblioteca estándar: `zoneinfo`, `re`, `dataclasses`, `threading`
(pruebas). Ninguna nueva.

**Storage**: PostgreSQL. Nuevas `sales` y `sale_items`; `products` (002) sin cambios.

**Testing**: pytest + `TestClient` contra `TEST_DATABASE_URL` (002-f), con el conftest de la 002 ampliado; reloj fijo
con `monkeypatch.setattr(dates, "now_bogota", ...)` en **2026-12-09 09:15 Bogotá**.

**Target Platform**: Railway (servicio `backend`).

**Project Type**: servicio web; solo cambia `backend/`.

**Performance Goals**: venta y resumen < 1 s cada uno con el servicio activo.

**Constraints**: contratos de `references/api.md` y `references/modelo-datos.md`; reglas de oro 1, 2, 5 y 7 de
`CLAUDE.md`; una transacción y un solo `commit` por venta; sin red dentro de la venta; sin migraciones; mensajes en
español; dinero entero.

**Scale/Scope**: 2 tablas, 4 rutas, 9 ventas de prueba, ~10–20 ventas el día de la demo.

**Base existente verificada** (leyendo `backend/` y el plan aprobado de la 002): hoy `backend/` solo tiene lo de la
001 (`config.py` con `settings`, `database.py` con `engine`/`SessionLocal` sin `expire_on_commit=False`, `main.py`
con lifespan + CORS + `/health`, `models.py` solo con `Base`, `tzdata` en `requirements.txt`). Esta spec **exige la
002 implementada** (T001–T026 de la 002): reutiliza `get_db`, `require_api_key`, `app/errors.py`, `schemas.MAX_INT`,
`Product`, `product_repo.list_low_stock`, `ProductNotFound`, `seed.PRODUCTS`/`reset_database`/`main` y el conftest
(`test_engine`, `db_session`, `client`, `auth`, `deactivate`).

## Constitution Check

*GATE: pasa antes del diseño y se revisó otra vez al terminarlo (sin cambios).*

| Principio | Cómo lo cumple este plan | Estado |
|---|---|---|
| I. Simplicidad | Solo las 4 rutas de ventas de `api.md`; sin `GET /api/sales/{id}`, anulaciones, paginación, índices ni dependencias. La 005 no se adelanta: solo un comentario y el `SaleResult` que ya necesita la respuesta. `low_stock_count` reutiliza `list_low_stock` de la 002. | ✅ |
| II. Ninguna funcionalidad sin spec | Spec 003 con criterios; decisiones 003-a…i pendientes; no se implementa hasta T001. | ✅ (pendiente aprobación) |
| III. Capas y contratos | router → servicio → repositorio; DDL literal; cuerpos 201/409, resumen y más vendidos idénticos a `api.md`; total calculado en el backend con el precio de la base. | ✅ |
| IV. Agente solo lee por API | `summary/today` y `top-products` quedan listos para `ventas_del_dia` y `productos_mas_vendidos` (006); la única ruta que escribe es `POST /api/sales`, que el agente no usa. | ✅ |
| V. Secretos fuera | Sin variables nuevas; la URL pública de Postgres solo la maneja la persona al correr el seed. | ✅ |
| VI. Pruebas obligatorias | Descuento, 409 sin cambios, suma de repetidos, precio de la base, rollback ante error inesperado, concurrencia determinista, bordes del día en Bogotá, resumen, más vendidos y seed; base `_test`. | ✅ |
| VII. Desplegar por CLI | `railway up` + seed por CLI; registro en `docs/despliegue.md`. | ✅ |
| VIII. Español | Mensajes 404/409/422 en español; código en inglés. | ✅ |

## Decisiones técnicas

Una línea por decisión, con su razón. Las que cambian comportamiento son las [decisiones abiertas](#decisiones-abiertas)
003-a a 003-i.

- **Ampliar la 002 sin duplicar**: solo tres cambios a código de la 002, compatibles: `ProductNotFound(product_id=None)`
  (003-e), etiquetas nuevas en `errors.py` y la línea del `TRUNCATE` del conftest (003-h).
- **Dos routers (`sales`, `reports`)**: un solo router mezclaría los prefijos `/api/sales`, `/api/summary` y
  `/api/reports`.
- **Fechas interpretadas en el router** con `dates.resolve_range`; el servicio recibe `date`: el servicio no conoce
  texto HTTP.
- **404 antes de tocar stock** (`get_many` previo): no se descuenta nada que luego haya que revertir por un 404.
- **Descuento por id ascendente**: dos ventas que bloquean las mismas filas en distinto orden pueden interbloquearse
  (PostgreSQL aborta una → 500); con varios insuficientes, el 409 nombra el de menor id.
- **`UPDATE ... RETURNING` (id, name, price, stock, min_stock)**: precio, nombre y stock resultante salen de la misma
  sentencia que descuenta; no hay ventana entre leer el precio y descontar.
- **El `UPDATE` condicional basta con ventas simultáneas**: en Read Committed (nivel por defecto) un `UPDATE` sobre una
  fila bloqueada espera y reevalúa el `WHERE` sobre la versión confirmada
  (https://www.postgresql.org/docs/current/transaction-iso.html, 13.2.1); defensa extra: `CHECK (stock >= 0)`.
  Descartados `SELECT ... FOR UPDATE` (dos sentencias, mismo efecto) y `SERIALIZABLE` (exige reintentos).
- **`sale_id` y `created_at` en variables antes del `commit`**: `SessionLocal` no usa `expire_on_commit=False`
  (decisión de la 002) y los atributos ORM expiran tras el `commit`.
- **`except Exception: rollback`** (no solo excepciones de dominio): revierte también ante errores de base de datos.
- **`app/dates.py` como único reloj** (`dates.now_bogota()`, importado como módulo): las pruebas lo fijan con
  `monkeypatch`; `test_reloj_unico` lo vigila.
- **Límites del día como datetimes aware** (`[d 00:00, d+1 00:00)` Bogotá): psycopg 3 los envía como `timestamptz` y
  PostgreSQL compara instantes aunque la sesión esté en UTC (Railway). Nunca `func.date(created_at)`.
- **`combine(..., tzinfo=BOGOTA)` es seguro**: Colombia es UTC-5 fijo, sin horario de verano desde 1993.
- **`server_default=text("now()")`** en `Sale.created_at`, no `func.now()`: lo exige el guardián del reloj; el servicio
  siempre envía `created_at` explícito.
- **Fechas validadas a mano** (`re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")` + `date.fromisoformat`): `from` es palabra
  reservada (`from_` con `alias="from"`) y el modo flexible de Pydantic acepta fechas con hora y marcas numéricas;
  `\d` no se usa porque acepta dígitos no ASCII.
- **Tipos de error de Pydantic confirmados con la versión instalada** (T003): `too_short`, `literal_error`,
  `list_type` son los de la documentación de Pydantic v2; si alguno difiere, se usa el real y se avisa al arquitecto.
- **Reloj de las pruebas en 2026-12-09 09:15 Bogotá** (el `created_at` del ejemplo de `api.md`): cifras, `sale_id` y
  fechas exactas sin depender del día en que se corran.
- **Seed con ORM directo** (`insert_sales`), sin `sale_service` ni red: no descuenta stock ni genera avisos (US6-1,
  US6-3); `reset_database` sigue devolviendo 6 para no romper `test_seed.py` de la 002.
- **`test_seed.py` sin `db_session`**: una sesión abierta bloquearía el `drop_all` de `reset_database`.
- **Punto de extensión de la 005 en el router tras el `commit`**: `references/api.md` (paso 7) y regla de oro 4;
  fijarlo ahora evita que la 005 toque el servicio de ventas.

## Project Structure

### Documentation (this feature)

```text
specs/003-ventas/
├── spec.md                  # de Martin (sin cambios; cambios propuestos en «Decisiones abiertas»)
├── plan.md                  # este archivo (contratos, modelo, seed y verificación manual incluidos)
├── checklists/requirements.md
└── tasks.md
```

### Source Code

Solo `backend/`. **N** = nuevo, **M** = modificado (existe tras la 002).

```text
backend/
├── app/
│   ├── dates.py                  # N: único reloj (now_bogota) y reglas de días de Colombia
│   ├── models.py                 # M: + Sale, SaleItem
│   ├── schemas.py                # M: + esquemas de venta y reportes
│   ├── errors.py                 # M: + LOCATED_LABELS, etiquetas y motivos nuevos
│   ├── main.py                   # M: + include_router(sales.router), include_router(reports.router)
│   ├── routers/sales.py          # N: POST /api/sales, GET /api/sales
│   ├── routers/reports.py        # N: GET /api/summary/today, GET /api/reports/top-products
│   ├── services/products.py      # M: ProductNotFound acepta product_id opcional (003-e)
│   ├── services/sales.py         # N: create_sale, list_sales, aggregate_items, excepciones, SaleResult
│   ├── services/reports.py       # N: get_today_summary, get_top_products
│   ├── repositories/products.py  # M: + get_many, decrement_stock, get_current
│   └── repositories/sales.py     # N: add_sale, list_between, totals_by_payment, top_products
├── tests/
│   ├── conftest.py               # M: TRUNCATE de 3 tablas (003-h); frozen_now, set_now, sales_seed, add_sale, snapshot
│   ├── test_dates.py             # N (sin base) + guardián del reloj
│   ├── test_errors.py            # M: casos nuevos
│   ├── test_auth.py              # M: 4 rutas nuevas en PROTECTED_ROUTES
│   ├── test_sales.py             # N: US1 y US2 (P04, P05, P06, P08)
│   ├── test_sales_concurrency.py # N
│   ├── test_summary.py           # N: US3 (P07, P08)
│   ├── test_top_products.py      # N: US4
│   ├── test_sales_list.py        # N: US5 y precio conservado
│   └── test_seed.py              # M: US6
└── seed.py                       # M: SALES, insert_sales, reset_database(engine, now=None), texto de salida
```

**Structure Decision**: la de la 001/002. Imports con alias: `from app.services import sales as sale_service`,
`from app.services import reports as report_service`, `from app.repositories import sales as sale_repo`,
`from app.repositories import products as product_repo`, `from app import dates`. **Siempre**
`dates.now_bogota()` (atributo del módulo), nunca `from app.dates import now_bogota`, para que `monkeypatch` funcione.

## Contratos de esta spec

Rutas, ejemplos de `POST /api/sales` (201 y 409), resumen, más vendidos, códigos y flujo de la venta:
[`references/api.md`](../../.claude/skills/pos-jarvis/references/api.md) (no se copian aquí). DDL y datos de prueba:
[`references/modelo-datos.md`](../../.claude/skills/pos-jarvis/references/modelo-datos.md). Clave (401) y formato
`{"detail": "texto"}`: los de la 002 ([plan de la 002, «Errores»](../002-productos-inventario/plan.md#errores)), sin
cambios; 401 antes que cualquier otra validación. Lo que esas fuentes no definen está abajo (decisiones 003-b…g).

| Método | Ruta | Éxito | Errores |
|---|---|---|---|
| POST | `/api/sales` | 201 `{sale_id, total, created_at, low_stock}` | 401, 404, 409, 422 |
| GET | `/api/sales?from=&to=` | 200 `[Sale con items]` | 401, 422 |
| GET | `/api/summary/today` | 200 `{date, total, sales_count, low_stock_count, by_payment}` | 401 |
| GET | `/api/reports/top-products?from=&to=&limit=` | 200 `[{name, units, revenue}]` | 401, 422 |

Mensajes nuevos: 404 `Producto no encontrado (id N)` (003-e) · 409 `Stock insuficiente: {nombre} (disponible {stock})`
· 422 de fechas, límite y total (ver [Errores](#errores)).

### `POST /api/sales`

El cliente **no** envía precios; si envía `total`, `unit_price`, `subtotal` o `price`, se ignoran.

| Campo | Regla |
|---|---|
| `payment_method` | Exactamente `efectivo`, `tarjeta` o `transferencia` (minúsculas; `Efectivo` → 422). |
| `items` | Lista con al menos 1 elemento. |
| `items[].product_id` | Entero estricto (no texto, no decimal), `1 ≤ id ≤ 2147483647`. Debe existir y estar activo (si no, 404). |
| `items[].quantity` | Entero estricto, `1 ≤ q ≤ 2147483647`. Las líneas con el mismo `product_id` se suman antes de validar (se guarda **una línea por producto**). |

| Código | Cuándo | Cuerpo |
|---|---|---|
| 201 | Venta registrada | `{"sale_id", "total", "created_at", "low_stock"}` (ejemplo en `api.md`) |
| 401 | Falta la clave o es incorrecta | `{"detail": "Falta la clave o es incorrecta"}` |
| 404 | Algún producto no existe o está inactivo (se comprueba antes que el stock; nombra el **menor id** que falla) | `{"detail": "Producto no encontrado (id 999)"}` (003-e) |
| 409 | Algún producto no alcanza (tras sumar repetidos; nombra el **menor id** que no alcanza) | `{"detail": "Stock insuficiente: Galletas (disponible 5)"}` |
| 422 | Datos inválidos o total mayor que 2.147.483.647 | `{"detail": "Datos inválidos: ..."}` (ver [Errores](#errores)) |

Con 404, 409 o 422 **no cambia nada**: ningún stock, ninguna venta, ninguna línea.

| Campo de la 201 | Significado |
|---|---|
| `sale_id` | Número de la venta (`sales.id`). |
| `total` | Suma de `precio de la base × cantidad`, entero en pesos. |
| `created_at` | Hora de registro en Colombia, ISO 8601 con segundos y `-05:00`, p. ej. `2026-12-09T09:15:00-05:00` (003-f). |
| `low_stock` | Productos **de esta venta** que quedaron con `stock <= min_stock`, forma `{id, name, stock, min_stock}`, por `id` ascendente; `[]` si ninguno (003-g). |

Ejemplos con los datos de prueba (`{id, q}` = `{"product_id": id, "quantity": q}`):

| `items` | Respuesta |
|---|---|
| `[{1, 2}]` | 201, `total` 5000, `low_stock` `[]`; Gaseosa queda en 22 (P04) |
| `[{1, 1}, {1, 1}]` | 201, `total` 5000; una sola línea de 2 unidades |
| `[{5, 10}]` | 409 `Stock insuficiente: Galletas (disponible 5)`; Galletas sigue en 5 (P05) |
| `[{1, 2}, {5, 10}]` | 409 igual; Gaseosa sigue en 24; ninguna venta nueva (P06) |
| `[{5, 3}, {5, 3}]` | 409 `Stock insuficiente: Galletas (disponible 5)` (se suman 6) |
| `[{3, 7}, {5, 6}]` (en cualquier orden) | 409 `Stock insuficiente: Papas 45 g (disponible 6)` |
| `[{1, 2}, {999, 1}]` | 404 `Producto no encontrado (id 999)` |
| `[{5, 10}, {999, 1}]` | 404 `Producto no encontrado (id 999)` (el 404 gana) |
| `[{5, 5}]` | 201, `low_stock` `[{"id": 5, "name": "Galletas", "stock": 0, "min_stock": 10}]` |
| `[{6, 1}]` | 201, `low_stock` `[]` (Papas y Galletas siguen bajos pero no se vendieron) |
| venta de demostración (tras el seed) | 201 `{"sale_id": 10, "total": 11700, "created_at": "2026-12-09T09:15:00-05:00", "low_stock": [{"id": 3, "name": "Papas 45 g", "stock": 5, "min_stock": 8}]}` con reloj en 2026-12-09 09:15 (P08) |

### `GET /api/sales?from=&to=`

`from` y `to` según [Parámetros de fecha comunes](#parámetros-de-fecha-comunes-003-c). Sin `limit`.

| Código | Cuerpo |
|---|---|
| 200 | lista (puede ser `[]`) en orden cronológico (`created_at`, luego `id`) (003-b) |
| 401 | `Falta la clave o es incorrecta` |
| 422 | fecha inválida o rango invertido |

```json
[ { "id": 1, "created_at": "2026-12-09T00:55:30-05:00", "total": 8000, "payment_method": "efectivo",
    "items": [ {"product_id": 1, "product_name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000},
               {"product_id": 4, "product_name": "Chocolatina", "quantity": 2, "unit_price": 1500, "subtotal": 3000} ] } ]
```

- `items` en el orden en que se guardaron (`sale_items.id`), que es el de `product_id` ascendente.
- `product_name` es el nombre actual del producto, aunque esté desactivado; `unit_price` es el del momento de la venta.

### Parámetros de fecha comunes (003-c)

Valen para `GET /api/sales` y `GET /api/reports/top-products`.

- `from` y `to` son **días de calendario de Colombia** en formato estricto `AAAA-MM-DD`, **ambos incluidos**: el rango
  consultado es `[from 00:00 -05:00, (to + 1 día) 00:00 -05:00)`, comparado con `created_at`.
- Cada uno ausente, vacío o solo espacios = **hoy** en Colombia, **por separado**: `from=2026-12-01` llega hasta hoy;
  solo `to=2026-12-09` empieza hoy.
- Orden de comprobación: `from` → `to` → rango. Solo se informa el primer error.

| Entrada | Respuesta |
|---|---|
| `from` con otro formato o fecha inexistente (`hoy`, `2026-13-01`, `2026-02-30`, `2026-1-5`, `2026-12-09T00:00:00`, dígitos no ASCII) | 422 `Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD` |
| `to` inválido (p. ej. `09/12/2026`) | 422 `Datos inválidos: fecha final debe tener el formato AAAA-MM-DD` |
| `from` posterior a `to` (incluye solo `to` anterior a hoy) | 422 `Datos inválidos: la fecha inicial no puede ser posterior a la final` |
| rango válido sin ventas | 200 `[]` |

### `GET /api/summary/today`

Sin parámetros. «Hoy» = `dates.today_bogota()`.

| Campo | Regla |
|---|---|
| `date` | Hoy en Colombia, `AAAA-MM-DD` (aunque en UTC ya sea el día siguiente). |
| `total` | Suma de `total` de las ventas de hoy; 0 sin ventas. |
| `sales_count` | Número de ventas de hoy; 0 sin ventas. |
| `low_stock_count` | Productos **activos** del catálogo con `stock <= min_stock` (todos, no solo los vendidos hoy). |
| `by_payment` | **Siempre las tres claves**, en este orden: `efectivo`, `tarjeta`, `transferencia`; 0 si no hubo ventas con ese método. |

| Situación (reloj en 2026-12-09) | 200 |
|---|---|
| Tras el seed (P07) | `{"date": "2026-12-09", "total": 86400, "sales_count": 9, "low_stock_count": 2, "by_payment": {"efectivo": 48100, "tarjeta": 16100, "transferencia": 22200}}` |
| Tras el seed y la venta de demostración (P08) | `{"date": "2026-12-09", "total": 98100, "sales_count": 10, "low_stock_count": 2, "by_payment": {"efectivo": 59800, "tarjeta": 16100, "transferencia": 22200}}` |
| Día sin ventas (productos del seed) | `{"date": "2026-12-09", "total": 0, "sales_count": 0, "low_stock_count": 2, "by_payment": {"efectivo": 0, "tarjeta": 0, "transferencia": 0}}` |

Códigos: 200 y 401.

### `GET /api/reports/top-products?from=&to=&limit=`

- `from`, `to`: [Parámetros de fecha comunes](#parámetros-de-fecha-comunes-003-c) (por defecto hoy).
- `limit`: entero de 1 a 50; 5 si falta.
- Por producto en el rango: `units = SUM(quantity)`, `revenue = SUM(subtotal)`; orden `units` desc, luego `revenue`
  desc, luego `name` asc (003-d). Incluye productos desactivados con ventas en el rango.
- Respuesta 200: `[{"name": str, "units": int, "revenue": int}, ...]`; `[]` si no hay ventas en el rango.

| `limit` | 422 |
|---|---|
| `0` o negativo | `Datos inválidos: límite debe ser mayor o igual que 1` |
| `51` | `Datos inválidos: límite debe ser menor o igual que 50` |
| `abc` | `Datos inválidos: límite debe ser un número entero` |

Con los datos de prueba (cifras verificadas contra la tabla de ventas de `references/modelo-datos.md`):

| Consulta | Resultado (`name` units/revenue) |
|---|---|
| `?limit=1` tras el seed | Gaseosa 400 ml 11/27.500 |
| sin parámetros tras el seed | Gaseosa 400 ml 11/27.500, Agua 600 ml 6/10.800, Chocolatina 5/7.500, Papas 45 g 4/8.800, Café 250 g 3/29.400 |
| `?limit=10` tras el seed | los 5 anteriores y Galletas 2/2.400 |
| `?limit=1` tras la venta de demostración | Gaseosa 400 ml 13/32.500 |
| sin parámetros tras la venta de demostración | Gaseosa 400 ml 13/32.500, Chocolatina 8/12.000, Agua 600 ml 6/10.800, Papas 45 g 5/11.000, Café 250 g 3/29.400 |
| `from=2026-12-08&to=2026-12-08` | `[]` |

Café tiene más dinero que Gaseosa: el orden es por unidades.

### Errores

**404 y 409**: textos en la tabla de [`POST /api/sales`](#post-apisales). `ProductNotFound` sin id conserva el texto de
la 002 (`Producto no encontrado`).

**422 (extiende 002-e)**. El formato, el orden de evaluación y las etiquetas y motivos de la 002 **no cambian**; solo
se agregan entradas en `backend/app/errors.py`. Búsqueda de la etiqueta en `validation_message`:
1. Si `(loc[0], campo)` está en `LOCATED_LABELS`, usar esa etiqueta.
2. Si no, si `campo` está en `FIELD_LABELS`, usar esa.
3. Si no, el nombre del campo tal cual.

`campo` = último elemento de tipo texto de `loc` que no sea `body`, `path` ni `query` (los índices como `0` en
`("body", "items", 0, "quantity")` se saltan por no ser texto).

```python
LOCATED_LABELS = {("path", "product_id"): "id"}   # conserva el comportamiento de la 002
```

| Campo (`FIELD_LABELS`) | Etiqueta | | `type` nuevo | Motivo |
|---|---|---|---|---|
| `product_id` (cuerpo de una venta) | `producto` (antes `id`; la ruta sigue dando `id` por `LOCATED_LABELS`) | | `too_short` (lista con menos de `min_length`) | `no puede estar vacío` |
| `payment_method` | `método de pago` | | `literal_error` | `debe ser efectivo, tarjeta o transferencia` (el único `Literal` del proyecto) |
| `items` | `carrito` | | `list_type` | `debe ser una lista` |
| `quantity` | `cantidad` | | | |
| `limit` | `límite` | | | |

Ejemplos exactos (los usan las pruebas):

| Entrada en `POST /api/sales` (resto válido) | `detail` |
|---|---|
| `"items": []` | `Datos inválidos: carrito no puede estar vacío` |
| sin `items` | `Datos inválidos: carrito es obligatorio` |
| `"items": {"product_id": 1, "quantity": 1}` | `Datos inválidos: carrito debe ser una lista` |
| `"quantity": 0` | `Datos inválidos: cantidad debe ser mayor que 0` |
| `"quantity": -2` | `Datos inválidos: cantidad debe ser mayor que 0` |
| `"quantity": 1.5` | `Datos inválidos: cantidad debe ser un número entero` |
| `"quantity": "2"` | `Datos inválidos: cantidad debe ser un número entero` |
| sin `quantity` | `Datos inválidos: cantidad es obligatorio` |
| `"product_id": "1"` | `Datos inválidos: producto debe ser un número entero` |
| `"product_id": 0` | `Datos inválidos: producto debe ser mayor o igual que 1` |
| `"payment_method": "bitcoin"` | `Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia` |
| `"payment_method": "Efectivo"` | `Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia` |
| sin `payment_method` | `Datos inválidos: método de pago es obligatorio` |
| cuerpo `[]` | `Datos inválidos: el cuerpo debe ser un objeto JSON` (regla de la 002) |

Mensajes 422 que no vienen del manejador (los lanza el router con `HTTPException(status_code=422, detail=str(e))`):

| Excepción | `detail` |
|---|---|
| `dates.InvalidDateParam("fecha inicial")` | `Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD` |
| `dates.InvalidDateParam("fecha final")` | `Datos inválidos: fecha final debe tener el formato AAAA-MM-DD` |
| `dates.InvalidDateRange()` | `Datos inválidos: la fecha inicial no puede ser posterior a la final` |
| `sales.SaleTotalTooLarge()` | `Datos inválidos: el total de la venta supera el máximo permitido` |

No regresión: todos los casos de `tests/test_errors.py` de la 002 siguen pasando sin cambios (en particular
`("path", "product_id")` → `Datos inválidos: id debe ser un número entero`).

## Modelo de datos

DDL literal de `sales` y `sale_items`: [`references/modelo-datos.md`](../../.claude/skills/pos-jarvis/references/modelo-datos.md)
(contrato; no se cambia sin actualizar antes la spec). `products` no cambia.

### Mapeo SQLAlchemy 2 (`backend/app/models.py`, debajo de `Product`)

- `class Sale(Base)`, `__tablename__ = "sales"`:
  - `id: Mapped[int] = mapped_column(Integer, primary_key=True)`
  - `created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))`
    (`text("now()")`, **no** `func.now()`: lo exige el guardián del reloj `test_reloj_unico`)
  - `total: Mapped[int] = mapped_column(Integer, nullable=False)`
  - `payment_method: Mapped[str] = mapped_column(String(20), nullable=False)`
  - `items: Mapped[list["SaleItem"]] = relationship(back_populates="sale", order_by="SaleItem.id")`
  - `__table_args__ = (CheckConstraint("total > 0", name="ck_sales_total_positive"),
    CheckConstraint("payment_method IN ('efectivo','tarjeta','transferencia')", name="ck_sales_payment_method"))`
- `class SaleItem(Base)`, `__tablename__ = "sale_items"`:
  - `id: Mapped[int] = mapped_column(Integer, primary_key=True)`
  - `sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"), nullable=False)`
  - `product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)`
  - `quantity: Mapped[int] = mapped_column(Integer, nullable=False)`; `unit_price` y `subtotal` igual.
  - `sale: Mapped["Sale"] = relationship(back_populates="items")`
  - `product: Mapped["Product"] = relationship()` (solo lectura, para `product_name` en el listado)
  - `__table_args__ = (CheckConstraint("quantity > 0", name="ck_sale_items_quantity_positive"),)`
- Sin `ON DELETE`, sin índices ni columnas extra. `Product` no cambia (sin relación inversa).

### Reglas del servicio por campo

| Campo | Regla |
|---|---|
| `Sale.created_at` | Lo fija el servicio con `dates.now_bogota()` (aware); nunca un `datetime` sin zona. |
| `Sale.total` | Suma de subtotales, calculada por el servicio. `> 2147483647` → 422 antes del `INSERT` (003-e). |
| `SaleItem.sale_id` | Lo asigna el ORM por la relación al hacer `flush`. |
| `SaleItem.unit_price` | `products.price` del `UPDATE ... RETURNING` de la misma transacción; nunca del cliente; se conserva aunque el precio cambie después. |
| `SaleItem.subtotal` | `unit_price × quantity`. |
| `SaleItem.id` | No se expone; ordena las líneas de una venta. |

Una venta tiene un único estado: **confirmada** (se crea en una sola transacción con sus líneas y el descuento; no se
edita, anula ni borra). Una venta rechazada (401, 404, 409, 422) no deja ninguna fila ni cambia ningún stock.

### Datos de prueba y cifras esperadas

Productos, las 9 ventas (detalle, pago y total), los totales del día (86.400; efectivo 48.100, tarjeta 16.100,
transferencia 22.200), el más vendido y la venta de demostración: tabla de
[`references/modelo-datos.md`](../../.claude/skills/pos-jarvis/references/modelo-datos.md). En `seed.SALES`, en ese
orden → ids 1–9. Lo que la referencia no dice (verificado a mano y lo usan las pruebas):

- **16** líneas de detalle (2 + 1 + 2 + 2 + 2 + 1 + 2 + 2 + 2).
- Por producto (unidades / dinero) tras el seed: Gaseosa 400 ml 11 / 27.500; Agua 600 ml 6 / 10.800; Chocolatina
  5 / 7.500; Papas 45 g 4 / 8.800; Café 250 g 3 / 29.400; Galletas 2 / 2.400 (suma 86.400).
- Stock bajo tras el seed: Papas 45 g (6/8) y Galletas (5/10) → `low_stock_count` 2.
- Venta de demostración: `sale_id` 10; líneas `(1, 2, 2500, 5000)`, `(3, 1, 2200, 2200)`, `(4, 3, 1500, 4500)`;
  stocks 24→22, 6→5, 40→37; `low_stock` solo Papas (Chocolatina 37 > 15 y Gaseosa 22 > 10 no entran; Galletas está
  baja pero no se vendió). Día: 98.100 y 10 ventas, efectivo 59.800. Más vendidos después: ver la tabla de
  [`top-products`](#get-apireportstop-productsfromtolimit).
- Horas (003-a): con `ahora` = 09:15:00 → venta 1 a las 00:55:30, venta 9 a las 08:19:30 (paso 55 min 30 s); con
  `ahora` = 00:05:00 → cada 30 s.

### Comando `seed.py`

Amplía el [comando de la 002](../002-productos-inventario/plan.md#comando-seedpy); lo que no se menciona aquí no
cambia.

| Comando | Efecto | Salida | Código |
|---|---|---|---|
| `python seed.py --reset` | Borra todas las tablas del modelo (`products`, `sales`, `sale_items`), las recrea, carga los 6 productos y las 9 ventas | stdout: `Base de datos reiniciada: 6 productos y 9 ventas cargados.` | 0 |
| `python seed.py` u otro argumento | No toca la base | el mensaje de uso de la 002 | 2 |
| `python seed.py --reset` sin `DATABASE_URL` | No toca nada | stderr: `Falta DATABASE_URL` | 1 |

Resultado garantizado:
- Los 6 productos de la 002, ids 1–6, con el stock de la tabla (**no** se descuentan las 9 ventas).
- 9 ventas, ids 1–9, con 16 líneas, `unit_price` = precio del producto y totales 8000, 9800, 9300, 10200, 12200,
  10000, 6300, 12000, 8600 (86.400).
- `created_at` de la venta `i` = `inicio + (ahora − inicio) × i / 10`, truncado a segundos, con `inicio` = 00:00 de
  hoy en Bogotá: todas de hoy, anteriores a la carga y crecientes, a cualquier hora.
- Ningún aviso: no usa el servicio de ventas, ni la API, ni red. Dos ejecuciones dejan lo mismo (ids vuelven a 1).
- Ejecutarlo **el mismo día de la presentación** (las ventas quedan con la fecha del día de la carga).

Interfaz Python:
- `PRODUCTS` (002, sin cambios).
- `SALES: list[dict]` — 9 elementos `{"payment_method": str, "items": [(nombre_producto, cantidad), ...], "total": int}`
  (`total` solo para comprobar).
- `insert_sales(session: Session, now: datetime) -> int` — `now` sin zona → `ValueError("now debe tener zona horaria")`;
  busca los productos por nombre; crea `Sale` + `SaleItem` con el ORM; `assert` de cada total contra `SALES`;
  `session.flush()`; **no** modifica `stock`; **no** hace `commit` (lo hace quien llama); devuelve 9.
- `reset_database(engine, now: datetime | None = None) -> int` — lo de la 002 y, antes del `commit`,
  `insert_sales(session, now or dates.now_bogota())`; devuelve **6** (compatibilidad con `test_seed.py` de la 002).
- `main(argv: list[str]) -> int` — igual que la 002 salvo el texto de éxito.
- `from app import dates` arriba (no exige `DATABASE_URL`); `from app.database import engine` sigue solo dentro de
  `main()`.

## Diseño por componente (todo responsable A)

### `app/dates.py` (N) — único punto que lee el reloj

```python
BOGOTA = ZoneInfo("America/Bogota")
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

class InvalidDateParam(Exception):        # label: "fecha inicial" | "fecha final"
    def __init__(self, label: str) -> None:
        super().__init__(f"Datos inválidos: {label} debe tener el formato AAAA-MM-DD")

class InvalidDateRange(Exception):
    def __init__(self) -> None:
        super().__init__("Datos inválidos: la fecha inicial no puede ser posterior a la final")

def now_bogota() -> datetime: return datetime.now(BOGOTA)          # ÚNICO datetime.now del proyecto
def today_bogota() -> date: return now_bogota().date()
def day_start(d: date) -> datetime: return datetime.combine(d, time.min, tzinfo=BOGOTA)
def range_bounds(start: date, end: date) -> tuple[datetime, datetime]:
    return day_start(start), day_start(end + timedelta(days=1))        # [inicio, fin)
def to_bogota_iso(dt: datetime) -> str: return dt.astimezone(BOGOTA).isoformat(timespec="seconds")
def parse_day(value: str | None, label: str) -> date | None:       # None/"" /"  " → None
    # re.fullmatch(_DATE_RE, value) y date.fromisoformat; si falla → InvalidDateParam(label)
def resolve_range(from_value: str | None, to_value: str | None) -> tuple[date, date]:
    # start = parse_day(from, "fecha inicial") or today; end = parse_day(to, "fecha final") or today
    # start > end → InvalidDateRange. Orden de comprobación: from → to → rango.
```

- Colombia es UTC-5 fijo sin horario de verano: `combine(..., tzinfo=BOGOTA)` no tiene horas ambiguas.
- Prohibido en `app/` y `seed.py` fuera de `dates.py`: `datetime.now(`, `utcnow`, `date.today(`, `time.time(`
  y `func.now()`/`func.date(` en consultas. Lo vigila `test_reloj_unico` (lee los archivos) y el `git grep` de T024.
- `\d` no se usa en la expresión (acepta dígitos no ASCII).

### `app/models.py` (M)

Agregar `Sale` y `SaleItem` exactamente como en [Mapeo SQLAlchemy 2](#mapeo-sqlalchemy-2-backendappmodelspy-debajo-de-product).
`Product` no cambia. `create_all` del lifespan crea las tablas nuevas (mismo `Base`).

### `app/schemas.py` (M)

```python
PaymentMethod = Literal["efectivo", "tarjeta", "transferencia"]
PositiveId = Annotated[int, Field(strict=True, ge=1, le=MAX_INT)]
SaleQuantity = Annotated[int, Field(strict=True, gt=0, le=MAX_INT)]

class SaleItemIn(BaseModel):     product_id: PositiveId; quantity: SaleQuantity
class SaleCreate(BaseModel):     payment_method: PaymentMethod; items: Annotated[list[SaleItemIn], Field(min_length=1)]
class LowStockOut(BaseModel):    id: int; name: str; stock: int; min_stock: int
class SaleCreatedOut(BaseModel): sale_id: int; total: int; created_at: str; low_stock: list[LowStockOut]
class SaleItemOut(BaseModel):    product_id: int; product_name: str; quantity: int; unit_price: int; subtotal: int
class SaleOut(BaseModel):        id: int; created_at: str; total: int; payment_method: str; items: list[SaleItemOut]
class ByPayment(BaseModel):      efectivo: int; tarjeta: int; transferencia: int
class SummaryOut(BaseModel):     date: str; total: int; sales_count: int; low_stock_count: int; by_payment: ByPayment
class TopProductOut(BaseModel):  name: str; units: int; revenue: int
```

- Un campo por línea en el código real. No importar `date` de `datetime` en `schemas.py` (choca con
  `SummaryOut.date`).
- Sin `extra="forbid"`: `total`, `unit_price`, `subtotal` o `price` que mande el cliente se ignoran (US1-5).

### `app/errors.py` (M) — extiende 002-e

Según [Errores](#errores): `LOCATED_LABELS = {("path", "product_id"): "id"}` consultado primero con `(loc[0], campo)`;
`FIELD_LABELS["product_id"]` pasa a `"producto"` y se agregan `payment_method`, `items`, `quantity`, `limit`; motivos
`too_short`, `literal_error`, `list_type`. Los casos de la 002 no cambian.

### `app/services/products.py` (M) — 003-e

`ProductNotFound.__init__(self, product_id: int | None = None)`: sin id → `"Producto no encontrado"` (002, sin
cambios); con id → `"Producto no encontrado (id {product_id})"`. Ningún otro cambio.

### `app/repositories/products.py` (M)

Ninguna hace `commit`.

| Función | Consulta |
|---|---|
| `get_many(db, ids: list[int]) -> dict[int, Product]` | `select(Product).where(Product.id.in_(ids))` → `{p.id: p}` (cualquier estado) |
| `decrement_stock(db, product_id: int, quantity: int) -> Row \| None` | `update(Product).where(Product.id == product_id, Product.active.is_(True), Product.stock >= quantity).values(stock=Product.stock - quantity).returning(Product.id, Product.name, Product.price, Product.stock, Product.min_stock).execution_options(synchronize_session=False)`; `db.execute(stmt).one_or_none()` |
| `get_current(db, product_id: int) -> Row \| None` | `select(Product.name, Product.stock, Product.active).where(Product.id == product_id)`; `.one_or_none()` (columnas: lee la base, no el mapa de identidad) |

### `app/repositories/sales.py` (N)

`<rango>` = `Sale.created_at >= start, Sale.created_at < end` con `start`/`end` aware de `dates.range_bounds`. Nunca
`func.date(...)`.

| Función | Consulta |
|---|---|
| `add_sale(db, sale: Sale) -> Sale` | `db.add(sale)` (líneas en `sale.items`); `db.flush()`; devuelve `sale` |
| `list_between(db, start, end) -> list[Sale]` | `select(Sale).where(<rango>).order_by(Sale.created_at, Sale.id).options(selectinload(Sale.items).selectinload(SaleItem.product))` |
| `totals_by_payment(db, start, end) -> list[Row]` | `select(Sale.payment_method, func.sum(Sale.total).label("total"), func.count().label("count")).where(<rango>).group_by(Sale.payment_method)` |
| `top_products(db, start, end, limit: int) -> list[Row]` | `units = func.sum(SaleItem.quantity)`, `revenue = func.sum(SaleItem.subtotal)`; `select(Product.name, units, revenue).select_from(SaleItem).join(Sale).join(Product).where(<rango>).group_by(Product.id, Product.name).order_by(units.desc(), revenue.desc(), Product.name.asc()).limit(limit)` (003-d) |

### `app/services/sales.py` (N)

```python
class InsufficientStock(Exception):      # → 409
    def __init__(self, name: str, available: int) -> None:
        super().__init__(f"Stock insuficiente: {name} (disponible {available})")

class SaleTotalTooLarge(Exception):      # → 422
    def __init__(self) -> None:
        super().__init__("Datos inválidos: el total de la venta supera el máximo permitido")

@dataclass(frozen=True)
class SaleLine:        product_id: int; name: str; quantity: int; unit_price: int; subtotal: int
@dataclass(frozen=True)
class LowStockProduct: id: int; name: str; stock: int; min_stock: int
@dataclass(frozen=True)
class SaleResult:      sale_id: int; total: int; created_at: datetime; payment_method: str
                       items: list[SaleLine]; low_stock: list[LowStockProduct]
```

| Función | Comportamiento |
|---|---|
| `aggregate_items(items: Iterable[SaleItemIn]) -> dict[int, int]` | Pura. Suma `quantity` por `product_id`; devuelve `dict(sorted(...))` (ids ascendentes). |
| `create_sale(db, data: SaleCreate) -> SaleResult` | Pseudocódigo obligatorio abajo. |
| `list_sales(db, start: date, end: date) -> list[Sale]` | `sale_repo.list_between(db, *dates.range_bounds(start, end))` |

**Pseudocódigo obligatorio de `create_sale`** (regla de oro 2; no se cambia sin el arquitecto):

```python
quantities = aggregate_items(data.items)          # 1. suma ANTES de validar stock
try:
    found = product_repo.get_many(db, list(quantities))
    for pid in quantities:                         # 2. 404 antes de tocar stock (menor id primero)
        p = found.get(pid)
        if p is None or not p.active:
            raise ProductNotFound(pid)
    lines, low = [], []
    for pid, q in quantities.items():              # 3. orden ascendente de id: evita interbloqueos
        row = product_repo.decrement_stock(db, pid, q)   # UPDATE ... AND active AND stock >= :q RETURNING
        if row is None:                            #    0 filas → releer y decidir 404 o 409
            current = product_repo.get_current(db, pid)
            if current is None or not current.active:
                raise ProductNotFound(pid)
            raise InsufficientStock(current.name, current.stock)
        subtotal = row.price * q                   # 4. precio de la base (RETURNING), nunca del cliente
        lines.append(SaleLine(pid, row.name, q, row.price, subtotal))
        if row.stock <= row.min_stock:
            low.append(LowStockProduct(row.id, row.name, row.stock, row.min_stock))
    total = sum(line.subtotal for line in lines)
    if total > MAX_INT:
        raise SaleTotalTooLarge()
    created_at = dates.now_bogota()
    sale = sale_repo.add_sale(db, Sale(created_at=created_at, total=total,
        payment_method=data.payment_method,
        items=[SaleItem(product_id=l.product_id, quantity=l.quantity,
                        unit_price=l.unit_price, subtotal=l.subtotal) for l in lines]))
    sale_id = sale.id                              # leído tras el flush, ANTES del commit
    db.commit()                                    # 5. ÚNICO commit
except Exception:
    db.rollback()                                  # 6. revierte TODOS los descuentos ante cualquier error
    raise
return SaleResult(sale_id, total, created_at, data.payment_method, lines, low)   # low ya va por id (003-g)
```

- Ningún `commit` intermedio, ni aquí ni en los repositorios. `except Exception` (no solo las de dominio) para
  revertir también ante errores de base de datos.
- `SessionLocal` de la 001 **no** usa `expire_on_commit=False` (decisión técnica de la 002): después del `commit` no
  se lee ningún atributo ORM; `sale_id` y `created_at` salen de variables locales.
- Sin llamadas de red, sin `BackgroundTasks`, sin logs con datos de la venta.

### `app/services/reports.py` (N)

| Función | Comportamiento |
|---|---|
| `get_today_summary(db) -> dict` | `today = dates.today_bogota()`; `by_payment = {"efectivo": 0, "tarjeta": 0, "transferencia": 0}`; por fila de `sale_repo.totals_by_payment(db, *dates.range_bounds(today, today))`: `by_payment[r.payment_method] = int(r.total)`, `count += int(r.count)`; devuelve `{"date": today.isoformat(), "total": sum(by_payment.values()), "sales_count": count, "low_stock_count": len(product_repo.list_low_stock(db)), "by_payment": by_payment}` |
| `get_top_products(db, start: date, end: date, limit: int) -> list[dict]` | `[{"name": r.name, "units": int(r.units), "revenue": int(r.revenue)} for r in sale_repo.top_products(db, *dates.range_bounds(start, end), limit)]` |

### `app/routers/sales.py` (N)

```python
router = APIRouter(prefix="/api/sales", tags=["sales"], dependencies=[Depends(require_api_key)])
```

| Decorador | Función | Respuesta |
|---|---|---|
| `@router.post("", response_model=SaleCreatedOut, status_code=201)` | `post_sale(data: SaleCreate, db: Session = Depends(get_db))` | 201; `ProductNotFound` → `HTTPException(404, str(e))`; `InsufficientStock` → 409; `SaleTotalTooLarge` → 422 |
| `@router.get("", response_model=list[SaleOut])` | `get_sales(from_: str \| None = Query(None, alias="from"), to: str \| None = Query(None), db=...)` | 200; `start, end = dates.resolve_range(from_, to)`; `InvalidDateParam`/`InvalidDateRange` → `HTTPException(422, str(e))` |

`post_sale` responde `SaleCreatedOut(sale_id=r.sale_id, total=r.total, created_at=dates.to_bogota_iso(r.created_at),
low_stock=[LowStockOut(**asdict(p)) for p in r.low_stock])`. `get_sales` convierte con `_to_sale_out(sale)`
(`created_at=dates.to_bogota_iso(sale.created_at)`, `product_name=item.product.name`, líneas por `SaleItem.id`).

### Punto de extensión para la 005 (003-i; solo comentario en la 003)

En `post_sale`, **después** de `sale_service.create_sale(...)` (que ya hizo `commit`) y antes del `return`, este
comentario literal y ningún código:

```python
# Punto de extensión (spec 005): con la venta YA confirmada, aquí se agregarán
#   background_tasks.add_task(<envío>, "sale", <datos de result>)
#   y, solo si result.low_stock no está vacío,
#   background_tasks.add_task(<envío>, "low_stock", {"products": [{"name", "stock", "min_stock"} de result.low_stock]})
# Nunca dentro de create_sale ni antes del commit. Un fallo del envío no deshace ni bloquea la venta.
```

- La 003 **no** agrega `BackgroundTasks` a la firma, ni módulo de notificaciones, ni lee `NOTIFIER_URL`.
- `seed.py` no pasa por `post_sale`, así que nunca generará avisos (US6-3).
- Datos disponibles en `SaleResult`: `sale_id`, `total`, `created_at` (aware), `payment_method`,
  `items: [SaleLine(product_id, name, quantity, unit_price, subtotal)]`,
  `low_stock: [LowStockProduct(id, name, stock, min_stock)]`.
- Forma propuesta de los eventos (la 005 la confirma en su spec; `low_stock.data` es literal de
  `references/notificaciones.md` y solo se envía si `result.low_stock` no está vacío):

```json
{ "type": "sale",
  "data": { "sale_id": 10, "created_at": "2026-12-09T09:15:00-05:00", "payment_method": "efectivo", "total": 11700,
            "items": [ {"name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000},
                       {"name": "Papas 45 g", "quantity": 1, "unit_price": 2200, "subtotal": 2200},
                       {"name": "Chocolatina", "quantity": 3, "unit_price": 1500, "subtotal": 4500} ] } }

{ "type": "low_stock",
  "data": { "products": [ {"name": "Papas 45 g", "stock": 5, "min_stock": 8} ] } }
```

### `app/routers/reports.py` (N)

```python
router = APIRouter(tags=["reports"], dependencies=[Depends(require_api_key)])
```

| Decorador | Función | Respuesta |
|---|---|---|
| `@router.get("/api/summary/today", response_model=SummaryOut)` | `get_summary_today(db=Depends(get_db))` | 200 |
| `@router.get("/api/reports/top-products", response_model=list[TopProductOut])` | `get_top_products(from_: str \| None = Query(None, alias="from"), to: str \| None = Query(None), limit: int = Query(5, ge=1, le=50), db=...)` | 200; fechas inválidas o invertidas → 422 |

### `app/main.py` (M)

`from app.routers import products, sales, reports`; `app.include_router(sales.router)`;
`app.include_router(reports.router)`. Lifespan, CORS, `/health` y el manejador 422 sin cambios.

### `seed.py` (M)

Según [Comando `seed.py`](#comando-seedpy): `SALES` (9 ventas por nombre de producto, con su total esperado),
`insert_sales(session, now: datetime) -> int` (ORM directo, **sin** tocar `stock`, sin servicio ni red),
`reset_database(engine, now: datetime | None = None) -> int` (la 002 + `insert_sales(session, now or
dates.now_bogota())` antes del `commit`; sigue devolviendo 6) y `main` con el texto
`Base de datos reiniciada: 6 productos y 9 ventas cargados.` Horas: 003-a.

## Variables por entorno

Sin cambios respecto a la 002. `NOTIFIER_URL` y `WEBHOOK_SECRET` siguen sin usarse hasta la 005.

## Pruebas

Ubicación `backend/tests/`. Comando: desde `backend/`, `.venv\Scripts\Activate.ps1 ; pytest -q` (o
`pytest -q tests/<archivo>.py`). Terminado = **todas pasan (001, 002 y 003), 0 skipped, 0 errors**.

Datos: los 6 productos de `seed.PRODUCTS` (ids 1–6) que recarga `db_session`; las 9 ventas con `sales_seed`.
`DEMO = {"payment_method": "efectivo", "items": [{"product_id": 1, "quantity": 2}, {"product_id": 3, "quantity": 1},
{"product_id": 4, "quantity": 3}]}` (constante al inicio de cada archivo que la use). Reloj:
`FIXED_NOW = datetime(2026, 12, 9, 9, 15, tzinfo=dates.BOGOTA)`. Cifras:
[Datos de prueba y cifras esperadas](#datos-de-prueba-y-cifras-esperadas).
Consultas con fechas: `client.get(url, params={"from": ..., "to": ...}, headers=auth)`.

### Infraestructura (`tests/conftest.py`, cambios sobre la 002)

| Fixture / constante | Alcance | Hace |
|---|---|---|
| `db_session` (M, 003-h) | function | El `TRUNCATE` pasa a `TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE`; el resto igual. |
| `FIXED_NOW` | constante | `datetime(2026, 12, 9, 9, 15, tzinfo=dates.BOGOTA)` |
| `frozen_now` | function | `monkeypatch.setattr(dates, "now_bogota", lambda: FIXED_NOW)`; devuelve `FIXED_NOW`. |
| `set_now` | function | Depende de `frozen_now`; devuelve `set_now(dt)` que hace `monkeypatch.setattr(dates, "now_bogota", lambda: dt)` (exige `dt` con zona). |
| `sales_seed` | function | Depende de `db_session` y `frozen_now`; `seed.insert_sales(db_session, FIXED_NOW)`; `commit`. |
| `add_sale` | function | Devuelve `add_sale(created_at, items, payment_method="efectivo") -> int`, `items = [(product_id, quantity, unit_price)]`: inserta con el ORM `Sale` (total = suma) y líneas en `db_session`, `commit`, devuelve el id. No toca stock. Exige `created_at` con zona. |
| `snapshot` | function | Devuelve `snapshot() -> dict`: `db_session.expire_all()`; `{"sales": COUNT(sales), "sale_items": COUNT(sale_items), "stock": {id: stock}}`. Para «no cambió nada». |

Ninguna `autouse`. Las pruebas de la 002 no piden `sales_seed` y no cambian.

### `tests/test_dates.py` — FR-011, RNF05 (sin base)

| Prueba | Datos | Esperado |
|---|---|---|
| `test_now_bogota_desfase_menos_5` | `dates.now_bogota()` | `utcoffset() == timedelta(hours=-5)`; a < 5 s de `datetime.now(timezone.utc)` (único `datetime.now` permitido fuera de `dates.py`: está en `tests/`) |
| `test_range_bounds_en_utc` | `range_bounds(date(2026,12,9), date(2026,12,9))` | instantes `2026-12-09T05:00Z` y `2026-12-10T05:00Z` |
| `test_1930_bogota_es_otro_dia_en_utc` | `datetime(2026,12,9,19,30,tzinfo=BOGOTA)` | en UTC es `2026-12-10 00:30`; está dentro de `range_bounds(12-09, 12-09)` y fuera de `range_bounds(12-10, 12-10)` (US3-4) |
| `test_today_con_reloj_utc_del_dia_siguiente` | `monkeypatch` `now_bogota` → `datetime(2026,12,10,3,0,tzinfo=timezone.utc).astimezone(BOGOTA)` | `today_bogota() == date(2026,12,9)` |
| `test_to_bogota_iso` | `datetime(2026,12,9,14,15,0,123456,tzinfo=timezone.utc)` | `"2026-12-09T09:15:00-05:00"` |
| `test_parse_day_validas` | `"2026-12-09"`, `None`, `""`, `"  "` | `date(2026,12,9)`, `None`, `None`, `None` |
| `test_parse_day_invalidas` (param.) | `"2026-13-01"`, `"2026-02-30"`, `"09/12/2026"`, `"hoy"`, `"2026-1-5"`, `"2026-12-09T00:00:00"`, `"2026-12-09\n"`, `"٢٠٢٦-١٢-٠٩"` | `InvalidDateParam`; `str(e) == "Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD"` |
| `test_resolve_range_por_defecto_hoy` | reloj en `FIXED_NOW`; `(None, None)`, `("2026-12-01", None)`, `(None, "2026-12-09")`, `("", "")` | `(12-09,12-09)`, `(12-01,12-09)`, `(12-09,12-09)`, `(12-09,12-09)` |
| `test_resolve_range_invertido` | `("2026-12-10", "2026-12-09")` y `(None, "2026-12-08")` | `InvalidDateRange` |
| `test_resolve_range_orden_de_errores` | `("hoy", "mal")` | `InvalidDateParam` de `fecha inicial` |
| `test_reloj_unico` | recorre `app/**/*.py` y `seed.py` buscando `datetime.now(`, `utcnow`, `date.today(`, `time.time(`, `func.now(`, `func.date(` | solo aparecen en `app/dates.py` (`datetime.now(` una vez) |

### `tests/test_errors.py` — 002-e ampliado (sin base)

Agregar a la parametrización de la 002 (que no cambia):

| Error construido a mano | `detail` |
|---|---|
| `{"type": "too_short", "loc": ("body", "items"), "ctx": {"min_length": 1}}` | `Datos inválidos: carrito no puede estar vacío` |
| `{"type": "greater_than", "loc": ("body", "items", 0, "quantity"), "ctx": {"gt": 0}}` | `Datos inválidos: cantidad debe ser mayor que 0` |
| `{"type": "literal_error", "loc": ("body", "payment_method")}` | `Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia` |
| `{"type": "int_type", "loc": ("body", "items", 1, "product_id")}` | `Datos inválidos: producto debe ser un número entero` |
| `{"type": "greater_than_equal", "loc": ("query", "limit"), "ctx": {"ge": 1}}` | `Datos inválidos: límite debe ser mayor o igual que 1` |
| `{"type": "list_type", "loc": ("body", "items")}` | `Datos inválidos: carrito debe ser una lista` |
| `{"type": "int_parsing", "loc": ("path", "product_id")}` (ya existe) | `Datos inválidos: id debe ser un número entero` (sin regresión) |

### `tests/test_auth.py` — FR-001 (M)

- Agregar a `PROTECTED_ROUTES`: `("POST", "/api/sales", DEMO)`, `("GET", "/api/sales", None)`,
  `("GET", "/api/summary/today", None)`, `("GET", "/api/reports/top-products", None)` (quedan 9).
- `test_venta_sin_clave_no_descuenta`: `POST /api/sales` con `DEMO` sin clave → 401 y `snapshot()` igual.
- `test_venta_sin_clave_y_carrito_vacio_401`: sin clave y `items: []` → 401 (no 422).
- `test_top_sin_clave_y_limit_invalido_401`: `top-products?limit=0` sin clave → 401.

### `tests/test_sales.py` — US1 y US2 (P04, P05, P06, P08)

Todas con `client`, `auth`, `frozen_now`; (S) = también `sales_seed`.

| Prueba | Datos | Esperado |
|---|---|---|
| `test_vender_2_gaseosas_p04` | `{"payment_method": "efectivo", "items": [{"product_id": 1, "quantity": 2}]}` | 201; `total == 5000`; `low_stock == []`; stock 1 = 22 (US1-1) |
| `test_venta_demostracion_p08` (S) | `DEMO` | 201; cuerpo **exactamente** `{"sale_id": 10, "total": 11700, "created_at": "2026-12-09T09:15:00-05:00", "low_stock": [{"id": 3, "name": "Papas 45 g", "stock": 5, "min_stock": 8}]}`; stock 1/3/4 = 22/5/37; en la base la venta 10 tiene 3 líneas `(1,2,2500,5000)`, `(3,1,2200,2200)`, `(4,3,1500,4500)` (US1-2) |
| `test_ignora_precios_del_cliente` | `DEMO` + `"total": 1` y en cada línea `"unit_price": 1, "subtotal": 1, "price": 1` | 201; `total == 11700`; `unit_price` guardados 2500/2200/1500 (US1-5) |
| `test_suma_cantidades_repetidas` | líneas `{1,1}` y `{1,1}` | 201; `total == 5000`; stock 1 = 22; **una** línea guardada con `quantity == 2` (US1-4) |
| `test_venta_deja_stock_en_cero` | `{5,5}` | 201; `low_stock == [{"id": 5, "name": "Galletas", "stock": 0, "min_stock": 10}]` |
| `test_stock_igual_al_minimo_cuenta` | `{2,20}` (Agua 30 → 10, mínimo 10) | `low_stock == [{"id": 2, "name": "Agua 600 ml", "stock": 10, "min_stock": 10}]` |
| `test_low_stock_solo_de_la_venta` | `{6,1}` (Café) | 201; `low_stock == []` (Papas y Galletas, ya bajos, no se vendieron) |
| `test_low_stock_ordenado_por_id` | carrito `{5,1}` y luego `{3,1}` | `low_stock` = Papas 45 g (5/8) y luego Galletas (4/10) (003-g) |
| `test_created_at_en_hora_colombia` | `{1,1}` | `created_at == "2026-12-09T09:15:00-05:00"`; en la base es el mismo instante que `FIXED_NOW` |
| `test_sin_stock_409_p05` (S) | `{5,10}` | 409 `{"detail": "Stock insuficiente: Galletas (disponible 5)"}`; `snapshot()` igual; resumen sigue 86400 y 9 (US2-1) |
| `test_venta_mixta_409_no_guarda_nada_p06` (S) | `{1,2}` + `{5,10}` | 409 mensaje de Galletas; `snapshot()` igual (stock 1 = 24, 9 ventas, 16 líneas) (US2-2) |
| `test_repetidos_que_superan_stock_409` | `{5,3}` + `{5,3}` | 409 `Stock insuficiente: Galletas (disponible 5)`; `snapshot()` igual (US2-3) |
| `test_varios_insuficientes_nombra_menor_id` (param. en ambos órdenes) | `{3,7}`+`{5,6}` y `{5,6}`+`{3,7}` | 409 `Stock insuficiente: Papas 45 g (disponible 6)` |
| `test_reintento_tras_409` | `{5,10}` → 409; luego `{5,5}` | 201; stock 5 = 0 (US2-6) |
| `test_producto_inexistente_404` | `{1,2}` + `{999,1}` | 404 `{"detail": "Producto no encontrado (id 999)"}`; `snapshot()` igual (US2-4) |
| `test_producto_inactivo_404` | `deactivate(db_session, 5)`; `{5,1}` | 404 `Producto no encontrado (id 5)`; `snapshot()` igual |
| `test_inexistente_gana_a_insuficiente` | `{5,10}` + `{999,1}` | 404 `(id 999)` |
| `test_desactivado_durante_la_venta_404` | `deactivate(5)`; `monkeypatch` de `product_repo.get_many` → `{5: SimpleNamespace(id=5, active=True)}`; `{5,1}` | 404 `(id 5)` (no 409); stock 5 sin cambios |
| `test_datos_invalidos_venta_422` (param. con las filas de `POST` de [Errores](#errores)) | cada cuerpo | 422 con el `detail` exacto; `detail` es `str`; `snapshot()` igual (US2-5) |
| `test_total_supera_maximo_422` | `PUT /api/products/6` completo con `stock: 1000000`; `{6, 300000}` (9800 × 300000 = 2.940.000.000) | 422 `Datos inválidos: el total de la venta supera el máximo permitido`; stock 6 sigue 1000000; 0 ventas |
| `test_error_inesperado_revierte_todo` | `monkeypatch.setattr(sale_repo, "add_sale", <lanza RuntimeError("fallo simulado")>)`; `sale_service.create_sale(Session(test_engine), SaleCreate(**DEMO))` | `pytest.raises(RuntimeError)`; `snapshot()` igual (stock 24/6/40, 0 ventas) |
| `test_aggregate_items` (sin base) | `[(4,1),(1,2),(4,2)]` | `{1: 2, 4: 3}` con claves en orden ascendente |

### `tests/test_sales_concurrency.py` — FR-008, caso límite «dos ventas simultáneas»

| Prueba | Datos | Esperado |
|---|---|---|
| `test_update_condicional_espera_y_reevalua` | Galletas (id 5, stock 5). Sesión A: `product_repo.decrement_stock(A, 5, 3)` sin `commit` (devuelve stock 2). Hilo `daemon=True` con sesión B: `decrement_stock(B, 5, 3)` y `B.commit()`. `t.join(timeout=1)` → el hilo **sigue vivo** (bloqueado por A). `A.commit()`; `t.join(timeout=10)` | el hilo terminó; B obtuvo `None`; stock final 2. En `finally`: `A.rollback()` si no confirmó, `t.join(5)`, cerrar A y B |
| `test_dos_ventas_simultaneas_del_ultimo_stock` | `frozen_now`; dos hilos, cada uno con su `Session(test_engine)`, `threading.Barrier(2)`, `sale_service.create_sale(s, SaleCreate(payment_method="efectivo", items=[SaleItemIn(product_id=5, quantity=3)]))` | un éxito y un `InsufficientStock` `Stock insuficiente: Galletas (disponible 2)`; stock final 2; 1 venta |

Por qué basta el `UPDATE` condicional: ver [Decisiones técnicas](#decisiones-técnicas) (Read Committed reevalúa el
`WHERE` sobre la fila confirmada).

### `tests/test_summary.py` — US3 (P07, P08)

| Prueba | Datos | Esperado |
|---|---|---|
| `test_resumen_tras_cargar_datos_p07` (S) | `GET /api/summary/today` | 200 **exactamente** `{"date": "2026-12-09", "total": 86400, "sales_count": 9, "low_stock_count": 2, "by_payment": {"efectivo": 48100, "tarjeta": 16100, "transferencia": 22200}}` (US3-1) |
| `test_demo_deja_el_dia_en_98100_p08` (S) | `POST DEMO` y luego el resumen | `{"date": "2026-12-09", "total": 98100, "sales_count": 10, "low_stock_count": 2, "by_payment": {"efectivo": 59800, "tarjeta": 16100, "transferencia": 22200}}` (US3-2) |
| `test_resumen_sin_ventas_en_cero` | `frozen_now`, sin ventas | `{"date": "2026-12-09", "total": 0, "sales_count": 0, "low_stock_count": 2, "by_payment": {"efectivo": 0, "tarjeta": 0, "transferencia": 0}}` (US3-3) |
| `test_resumen_de_otro_dia` (S) | `set_now(2026-12-10 10:00 Bogotá)` | `date == "2026-12-10"`, `total == 0`, `sales_count == 0` |
| `test_bordes_del_dia` | `set_now(2026-12-09 12:00 Bogotá)`; `add_sale` con `[(2, 1, valor)]` en (Bogotá) 12-08 23:59:59 → 1000, 12-09 00:00:00 → 2000, 12-09 19:30:00 → 4000, 12-09 23:59:59 → 8000, 12-10 00:00:00 → 16000 | `total == 14000`, `sales_count == 3` (US3-4, US3-5, US3-6, SC-003) |
| `test_fecha_de_colombia_aunque_utc_sea_otro_dia` | `set_now(datetime(2026,12,10,3,0,tzinfo=timezone.utc).astimezone(BOGOTA))` | `date == "2026-12-09"` |
| `test_low_stock_count_solo_activos` | `deactivate(5)` | `low_stock_count == 1` |
| `test_by_payment_siempre_tres_claves` | `add_sale(FIXED_NOW - 1 h, [(2,1,1800)], "tarjeta")` | `list(by_payment) == ["efectivo", "tarjeta", "transferencia"]`; valores `0, 1800, 0` |

### `tests/test_top_products.py` — US4

| Prueba | Datos | Esperado |
|---|---|---|
| `test_top_limit_1` (S) | `?limit=1` | `[{"name": "Gaseosa 400 ml", "units": 11, "revenue": 27500}]` (US4-1, SC-002) |
| `test_top_por_defecto_5` (S) | sin parámetros | Gaseosa 400 ml 11/27500, Agua 600 ml 6/10800, Chocolatina 5/7500, Papas 45 g 4/8800, Café 250 g 3/29400 (US4-2) |
| `test_top_limit_10_incluye_galletas` (S) | `?limit=10` | 6 elementos; el último `{"name": "Galletas", "units": 2, "revenue": 2400}` |
| `test_top_despues_de_demo` (S) | `POST DEMO`; `?limit=1` y sin parámetros | `[{"name": "Gaseosa 400 ml", "units": 13, "revenue": 32500}]`; lista: Gaseosa 13/32500, Chocolatina 8/12000, Agua 600 ml 6/10800, Papas 45 g 5/11000, Café 250 g 3/29400 (US4-3) |
| `test_top_rango_sin_ventas` (S) | `from=2026-12-08&to=2026-12-08` | 200 `[]` (US4-4) |
| `test_top_desempate` | `add_sale(FIXED_NOW - 1 h, [(1,2,1000), (2,2,1000), (4,2,1500)])` | Chocolatina 2/3000, Agua 600 ml 2/2000, Gaseosa 400 ml 2/2000 (003-d) |
| `test_top_incluye_inactivos` (S) | `deactivate(1)`; `?limit=1` | sigue `Gaseosa 400 ml` 11/27500 (003-d) |
| `test_top_desde_fecha_hasta_hoy` (S) | `from=2026-12-01` | igual que sin parámetros (003-c) |
| `test_top_limit_invalido_422` (param.) | `limit=0`, `limit=51`, `limit=abc` | 422 con los mensajes exactos de [`top-products`](#get-apireportstop-productsfromtolimit) |
| `test_top_fechas_invalidas_422` (param.) | `from=hoy`; `to=09/12/2026`; `from=2026-12-10&to=2026-12-09` | 422 `... fecha inicial debe tener el formato AAAA-MM-DD` / `... fecha final ...` / `... la fecha inicial no puede ser posterior a la final` |

### `tests/test_sales_list.py` — US5 y US1-3

| Prueba | Datos | Esperado |
|---|---|---|
| `test_lista_ventas_de_hoy` (S) | `GET /api/sales` | 9 ventas, `id` 1–9; totales `[8000, 9800, 9300, 10200, 12200, 10000, 6300, 12000, 8600]` (suma 86400); pagos `["efectivo","tarjeta","efectivo","transferencia","efectivo","efectivo","tarjeta","transferencia","efectivo"]`; `created_at` de la 1 = `"2026-12-09T00:55:30-05:00"` y de la 9 = `"2026-12-09T08:19:30-05:00"` (US5-1) |
| `test_detalle_venta_1` (S) | primera venta | `items == [{"product_id": 1, "product_name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000}, {"product_id": 4, "product_name": "Chocolatina", "quantity": 2, "unit_price": 1500, "subtotal": 3000}]` |
| `test_precio_conservado` | vender `{1,2}`; `PUT /api/products/1` completo con `price: 2700`; `GET /api/sales` | línea con `unit_price == 2500`, `subtotal == 5000`; venta `total == 5000` (US1-3) |
| `test_rango_sin_ventas` (S) | `from=2026-12-08&to=2026-12-08` | 200 `[]` (US5-2) |
| `test_fechas_por_defecto` (S, param.) | `from=2026-12-01`; `to=2026-12-09`; `from=&to=` | 9 ventas en los tres |
| `test_solo_to_anterior_a_hoy_422` | `to=2026-12-08` | 422 `Datos inválidos: la fecha inicial no puede ser posterior a la final` |
| `test_fechas_invalidas_422` (param.) | `from=2026-13-01`, `from=2026-02-30`, `from=hoy`, `to=09/12/2026` | 422 `... fecha inicial ...` / `... fecha final debe tener el formato AAAA-MM-DD` |
| `test_rango_un_dia_incluye_1930` | `add_sale(datetime(2026,12,9,19,30,tzinfo=BOGOTA), [(2,1,1800)])` | `from=to=2026-12-09` → 1 venta con `created_at == "2026-12-09T19:30:00-05:00"`; `from=to=2026-12-10` → `[]` |
| `test_nombre_tras_desactivar` | vender `{5,1}`; `DELETE /api/products/5`; `GET /api/sales` | la línea muestra `product_name == "Galletas"`, `unit_price == 1200` |

### `tests/test_seed.py` — US6 (M; las 3 pruebas de la 002 siguen igual)

Usan `test_engine` y su propia `Session(test_engine)`; **no** piden `db_session`, `snapshot` ni `client` (una sesión
abierta bloquearía el `drop_all` de `reset_database`).

| Prueba | Datos | Esperado |
|---|---|---|
| `test_reset_carga_9_ventas` | `seed.reset_database(test_engine, now=FIXED_NOW)` | devuelve 6; 9 ventas ids 1–9 con los totales y pagos de la tabla de `references/modelo-datos.md`; **16 líneas**; suma 86400 (US6-1) |
| `test_reset_no_descuenta_stock` | ídem | stock de cada producto igual al de `seed.PRODUCTS` (US6-1) |
| `test_horas_de_hoy_antes_de_la_carga` | ídem | todas con fecha Bogotá `2026-12-09`, todas `< FIXED_NOW`, estrictamente crecientes; la 1 a las `00:55:30` y la 9 a las `08:19:30` Bogotá |
| `test_carga_a_las_0005` | `now = 2026-12-09 00:05:00 Bogotá` | las 9 en `2026-12-09`, todas `< now`, crecientes (cada 30 s) (US6-2, SC-005) |
| `test_carga_a_las_000030` | `now = 2026-12-09 00:00:30 Bogotá` | las 9 en `2026-12-09`, `< now`, cada 3 s |
| `test_carga_con_now_en_utc` | `now = datetime(2026,12,10,3,0,tzinfo=timezone.utc)` (= 12-09 22:00 Bogotá) | las 9 con fecha Bogotá `2026-12-09` |
| `test_reset_dos_veces_no_duplica_ventas` | dos llamadas | 9 ventas, 16 líneas, ids 1–9 |
| `test_insert_sales_exige_zona_horaria` | `now = datetime(2026, 12, 9, 9, 15)` | `ValueError` |
| `test_seed_no_usa_el_servicio_de_ventas` | `monkeypatch` de `sale_service.create_sale` que falla si se llama; `reset_database(test_engine, now=FIXED_NOW)` | termina sin error (US6-3: nunca pasa por donde la 005 enviará avisos) |
| `test_main_imprime_productos_y_ventas` | `monkeypatch` `seed.reset_database` → `lambda engine, now=None: 6`; `seed.main(["--reset"])` | devuelve 0; `capsys` contiene `Base de datos reiniciada: 6 productos y 9 ventas cargados.` |

## Verificación manual

Comprobación de punta a punta en PowerShell 5.1, en local y en producción (P04–P08). Los pasos que venden cambian los
datos: **respetar el orden** de la tabla B.

### Requisitos previos

- Los de la [verificación manual de la 002](../002-productos-inventario/plan.md#verificación-manual) (`pos-db`
  encendido, `pos_test` creada, `.venv` y `backend/.env`), con la 002 funcionando.
- La clave en una variable de la sesión, sin escribirla en archivos ni en el chat:
  `$env:POS_API_KEY = Read-Host "Clave"` (local: la de `backend/.env`; producción: la de Railway).
- Cuerpos JSON en UTF-8 sin BOM (`Out-File -Encoding utf8` agrega BOM y el servidor lo rechaza). Por ejemplo, la
  venta de demostración:
  ```powershell
  $f = "$env:TEMP\venta.json"
  [IO.File]::WriteAllText($f, '{"payment_method":"efectivo","items":[{"product_id":1,"quantity":2},{"product_id":3,"quantity":1},{"product_id":4,"quantity":3}]}')
  curl.exe -i -X POST -H "X-API-Key: $env:POS_API_KEY" -H "Content-Type: application/json" --data-binary "@$f" <URL>/api/sales
  ```
- «Hoy» = fecha actual en Colombia (`AAAA-MM-DD`); en las pruebas automáticas es `2026-12-09`.

### A. Local

Desde `backend/` con `.venv` activado:
1. `pytest -q` → todas pasan (001, 002 y 003), **0 skipped, 0 errors**.
2. `git grep -nE "datetime\.now\(|utcnow|date\.today\(|time\.time\(|func\.now\(|func\.date\(" -- backend/app backend/seed.py`
   → solo `backend/app/dates.py` (una vez `datetime.now(`).
3. `uvicorn app.main:app --reload --port 8000` y recorrer la tabla B con `<URL>` = `http://localhost:8000` (el seed
   va contra la base local `pos`).

### B. Criterios (local y producción), en este orden

`<H>` = `-H "X-API-Key: $env:POS_API_KEY"`. Venta `V(items)` = `POST <URL>/api/sales` con
`{"payment_method":"efectivo","items":[...]}` escrito como arriba.

| # | Comprobación | Esperado | Criterio |
|---|---|---|---|
| 1 | `python seed.py --reset` (contra la base correspondiente) | `Base de datos reiniciada: 6 productos y 9 ventas cargados.` | US6-1 |
| 2 | `curl.exe -s <H> <URL>/api/summary/today` | `{"date":"<hoy>","total":86400,"sales_count":9,"low_stock_count":2,"by_payment":{"efectivo":48100,"tarjeta":16100,"transferencia":22200}}` | **P07**, US3-1 |
| 3 | `curl.exe -s <H> "<URL>/api/reports/top-products?limit=1"` | `[{"name":"Gaseosa 400 ml","units":11,"revenue":27500}]` | US4-1, SC-002 |
| 4 | `curl.exe -s <H> <URL>/api/sales` | 9 ventas con `created_at` de hoy en `-05:00`; totales suman 86400 | US5-1 |
| 5 | `curl.exe -i -X POST <URL>/api/sales` sin clave, con el cuerpo de la venta de demostración | 401 `{"detail":"Falta la clave o es incorrecta"}` | FR-001 |
| 6 | `V([])` y `V` con `"payment_method":"bitcoin"` | 422 `Datos inválidos: carrito no puede estar vacío` / `Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia` | US2-5 |
| 7 | `V([{"product_id":5,"quantity":10}])` | 409 `{"detail":"Stock insuficiente: Galletas (disponible 5)"}` | **P05**, US2-1 |
| 8 | `curl.exe -s <H> "<URL>/api/products?name=galletas"` y la fila 2 | Galletas `stock` 5; resumen sigue 86400 y 9 | **P05** |
| 9 | `V([{"product_id":1,"quantity":2},{"product_id":5,"quantity":10}])` | 409 `Stock insuficiente: Galletas (disponible 5)` | **P06**, US2-2 |
| 10 | `... "<URL>/api/products?name=gaseosa"`, la fila 2 y la fila 4 | Gaseosa `stock` 24; resumen 86400 y 9; siguen 9 ventas | **P06** |
| 11 | `V([{"product_id":1,"quantity":2}])` | 201 con `"total":5000` y `"low_stock":[]` | **P04**, US1-1 |
| 12 | `... "<URL>/api/products?name=gaseosa"` | Gaseosa `stock` 22 | **P04** |
| 13 | `python seed.py --reset` | mismo mensaje que la fila 1 (vuelve a 86400 y 9) | — |
| 14 | `V` = venta de demostración (1×2, 3×1, 4×3) | 201 `{"sale_id":10,"total":11700,"created_at":"<hoy>T<hora>-05:00","low_stock":[{"id":3,"name":"Papas 45 g","stock":5,"min_stock":8}]}` | **P08**, US1-2 |
| 15 | `curl.exe -s <H> <URL>/api/summary/today` | `total` 98100, `sales_count` 10, `by_payment` `{"efectivo":59800,"tarjeta":16100,"transferencia":22200}`, `low_stock_count` 2 | **P08**, US3-2 |
| 16 | `curl.exe -s <H> <URL>/api/products` y `"<URL>/api/reports/top-products?limit=1"` | stocks Gaseosa 22, Papas 5, Chocolatina 37; `[{"name":"Gaseosa 400 ml","units":13,"revenue":32500}]` | P08, US4-3 |
| 17 | `Measure-Command { curl.exe -s <H> <URL>/api/summary/today }` | < 1 s | meta de rendimiento |
| 18 | `python seed.py --reset` (seed final) | mismo mensaje que la fila 1 | deja los datos de la demo |

### C. Producción (USUARIO)

1. `railway up ./backend --path-as-root --service backend`; `curl.exe -i <URL_BACKEND>/health` → 200. Al arrancar,
   `create_all` crea `sales` y `sale_items`.
2. Las filas de seed (1, 13 y 18) se corren desde `backend/` con
   `$env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; python seed.py --reset ; Remove-Item Env:DATABASE_URL`. La URL
   pública no se pega en ningún documento, chat ni `docs/despliegue.md`.
3. Tabla B completa con `<URL>` = `<URL_BACKEND>` en el orden indicado: seed → P07 → P05 → P06 → P04 → seed → P08 →
   seed final.
4. El miércoles 9, antes de presentar, volver a correr el seed (las ventas quedan con la fecha del día de la carga).
5. Registrar fecha, comandos y resultados en `docs/despliegue.md`, sin clave ni URL de base.

Si alguna ruta de ventas responde 500 en producción, revisar `railway logs --service backend`: lo más probable es que
las tablas no se crearan porque la base no estaba lista al arrancar; `railway redeploy --service backend` y repetir.

## Despliegue (solo lo que cambia)

Requiere la 002 desplegada.

1. **USUARIO** — `railway up ./backend --path-as-root --service backend`; `curl.exe -i <URL_BACKEND>/health` → 200.
   Al arrancar, `create_all` crea `sales` y `sale_items`.
2. **USUARIO** — seed en producción desde `backend/`:
   `$env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; python seed.py --reset ; Remove-Item Env:DATABASE_URL` →
   `Base de datos reiniciada: 6 productos y 9 ventas cargados.`
3. **USUARIO** — [Verificación manual](#verificación-manual), tabla B, contra `<URL_BACKEND>` en el orden indicado
   (seed, P07, P05, P06, P04, seed, P08, seed final).
4. **A** — registrar en `docs/despliegue.md` fecha, comandos y resultados, sin clave ni URL de base.

No cambian frontend, agent ni Worker. B puede avanzar la 004 con respuestas simuladas según
[Contratos de esta spec](#contratos-de-esta-spec).

## Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| Venta parcial guardada si falla algo a mitad | Un único `commit`; `except Exception: rollback`; P06 y `test_error_inesperado_revierte_todo`. |
| Stock negativo con ventas simultáneas | `UPDATE` condicional (ver [Decisiones técnicas](#decisiones-técnicas)), `CHECK (stock >= 0)`, prueba determinista de concurrencia. |
| Interbloqueo entre dos ventas | Descuento por id ascendente (`aggregate_items` ordena). |
| «Hoy» calculado en UTC (Railway) | `dates.now_bogota()` único reloj; límites aware; `test_reloj_unico`; bordes 00:00, 19:30, 23:59. |
| `created_at` devuelto en `+00:00` | `to_bogota_iso` en todas las respuestas; prueba exacta del cuerpo 201. |
| Atributos expirados tras el `commit` (sin `expire_on_commit=False`) | `sale_id` leído antes del `commit`; `created_at` de variable local. |
| El seed deja ventas en el futuro o en el día anterior | 003-a; pruebas a las 00:00:30, 00:05 y con `now` en UTC. |
| `TRUNCATE products CASCADE` no vacía `sales` | 003-h: `TRUNCATE sale_items, sales, products`. |
| Nombres de tipos de error de Pydantic distintos | T003 los imprime con la versión instalada antes de T007. |
| Total que desborda `INTEGER` → 500 | `SaleTotalTooLarge` → 422 antes del `INSERT`. |
| La 005 mete el envío dentro de la transacción | Punto de extensión fijado en el router tras el `commit`; revisión del arquitecto. |
| Seed corrido otro día distinto al de la demo | Correrlo el mismo miércoles 9 antes de presentar ([Verificación manual](#verificación-manual), C). |

## Decisiones abiertas

**Aprobadas por la persona el 2026-12-08 con la opción A (recomendada) en las nueve (003-a a 003-i).** Este plan está
escrito con esa opción. Los cambios a `spec.md` de 003-a, 003-b, 003-c, 003-d, 003-e y 003-g ya están aplicados
(T001); el registro en `.claude/skills/pos-jarvis/references/estado.md`, «Decisiones», lo actualiza la persona.

### 003-a — Horas de las 9 ventas del seed (resuelve el `[NEEDS CLARIFICATION]` de US6-2)
- **A (recomendada)**: repartirlas uniformemente entre las 00:00 de hoy (Bogotá) y el momento de la carga:
  venta `i` (1–9) en `inicio + (ahora − inicio) × i / 10`, truncado a segundos. Siempre hoy, antes de la carga y en
  orden, a cualquier hora (a las 00:05 quedan cada 30 s). A las 09:15 la 1 queda a las 00:55:30 y la 9 a las 08:19:30.
- B: horas fijas (08:00…16:00): una carga antes de las 16:00 deja ventas en el futuro y la venta de la demo quedaría
  «antes» que algunas del seed.
- C: todas un minuto antes de la carga: funciona, pero el listado se ve artificial.
- **Cambio exacto propuesto en spec.md**: US6, escenario 2 → «2. **Given** la carga ejecutada a las 00:05 de Colombia,
  **When** se consulta el resumen del día, **Then** sigue dando 86400 y 9 ventas: la carga reparte las 9 ventas a
  partes iguales entre las 00:00 de hoy en Colombia y el momento de la carga (la venta i en inicio + (ahora − inicio)
  × i / 10), así que ninguna queda en el día anterior ni en el futuro.» (se elimina el `[NEEDS CLARIFICATION]`). En
  `checklists/requirements.md`, marcar «No [NEEDS CLARIFICATION] markers remain».

### 003-b — Qué devuelve `GET /api/sales`
- **A (recomendada)**: cada venta con su detalle,
  `{id, created_at, total, payment_method, items: [{product_id, product_name, quantity, unit_price, subtotal}]}`, en
  orden cronológico (`created_at`, `id` ascendentes). Permite comprobar el precio conservado (US1-3) sin otra ruta;
  incluye productos ya desactivados con su nombre.
- B: sin detalle `{id, created_at, total, payment_method}`, de la más reciente a la más antigua (US1-3 quedaría sin
  forma de verificarse por la API).
- **Cambio exacto propuesto en spec.md**: FR-013 → «El sistema MUST listar las ventas de un periodo, por defecto hoy,
  en orden cronológico, cada una con número, fecha y hora de Colombia, total, método de pago y sus líneas (producto,
  cantidad, precio unitario y subtotal).»

### 003-c — Parámetros `from`, `to` y `limit`
- **A (recomendada)**: `from` y `to` son días de Colombia en formato estricto `AAAA-MM-DD`, ambos incluidos; cada uno
  ausente o vacío = hoy (por separado: `from=2026-12-01` llega hasta hoy); formato o fecha inexistente → 422
  `Datos inválidos: fecha inicial|final debe tener el formato AAAA-MM-DD`; `from` posterior a `to` → 422
  `Datos inválidos: la fecha inicial no puede ser posterior a la final`; `limit` entero de 1 a 50, 5 por defecto, si no
  422 (manejador de la 002). `GET /api/sales` no tiene `limit`.
- B: `to` por defecto igual a `from`; rango invertido se intercambia en silencio; `limit` sin tope.
- **Cambio exacto propuesto en spec.md**: supuesto «Los filtros de fechas ... si no se indican, se usa hoy.» → «Los
  filtros de fechas de la lista de ventas y de más vendidos son fechas de calendario de Colombia en formato
  AAAA-MM-DD, ambas incluidas; cada una que falte se toma como hoy. Una fecha mal escrita o una fecha inicial
  posterior a la final se rechazan con 422. El límite de más vendidos va de 1 a 50.» Y el caso límite «Límite de más
  vendidos en 0, negativo o no numérico: 422» → «... en 0, negativo, mayor que 50 o no numérico: 422.»

### 003-d — Orden de más vendidos y productos desactivados
- **A (recomendada)**: orden por unidades descendente, luego dinero descendente, luego nombre ascendente; incluye
  productos desactivados que tengan ventas en el periodo (lo vendido, vendido está). Orden estable para Jarvis y las
  pruebas.
- B: dejar el empate sin garantizar (como dice hoy el caso límite) y excluir inactivos.
- **Cambio exacto propuesto en spec.md**: caso límite «Empate en unidades entre productos: el orden entre ellos no
  está garantizado (ninguna prueba depende de él).» → «Empate en unidades: primero el que más dinero vendió y, si
  sigue el empate, por nombre en orden alfabético. Un producto desactivado sigue apareciendo en lo más vendido del
  periodo en que se vendió.»

### 003-e — Texto del 404 de producto en la venta
- **A (recomendada)**: `{"detail": "Producto no encontrado (id N)"}` con el id más bajo que falla (inexistente o
  inactivo); se comprueba antes de tocar stock, así que gana a un 409 en la misma venta. Se implementa con la
  `ProductNotFound` de la 002 y un `product_id` opcional (sin id el texto de la 002 no cambia). En un carrito de varios
  productos el cajero sabe cuál quitar.
- B: el texto exacto de la 002 (`Producto no encontrado`).
- Además (sin alternativa razonable): un total que supere 2.147.483.647 → 422
  `Datos inválidos: el total de la venta supera el máximo permitido` (evita un 500 de la base).
- **Cambio exacto propuesto en spec.md**: FR-006 → «Si algún producto no existe o está desactivado, el sistema MUST
  responder 404 con el mensaje «Producto no encontrado (id {id})» del primero que falle y no cambiar nada; este
  rechazo se informa antes que una falta de stock.»

### 003-f — Formato de `created_at`
- **A (recomendada)**: texto ISO 8601 en hora de Colombia con segundos y desfase, `2026-12-09T09:15:00-05:00` (el
  ejemplo de `api.md`), igual en la respuesta 201 y en `GET /api/sales`. La base guarda `TIMESTAMPTZ`; el backend
  convierte al responder.
- B: lo que entregue la base (`+00:00` en Railway) o con microsegundos.
- Sin cambio en spec.md (FR-009 ya dice «fecha y hora en Colombia»).

### 003-g — `low_stock` de la respuesta 201
- **A (recomendada)**: solo productos **de esa venta** que quedaron con `stock <= min_stock`, forma
  `{id, name, stock, min_stock}`, ordenados por `id` (como 002-c). Coincide con el ejemplo de `api.md` (Papas, no
  Galletas) y es lo que la 005 enviará en `low_stock`.
- B: ordenados por stock ascendente; o todos los productos bajos del catálogo.
- **Cambio exacto propuesto en spec.md** (aclaratorio): al final de FR-009 agregar «, ordenados por su
  identificador».

### 003-h — Truncado del conftest (cambio sobre lo aprobado en la 002)
- El `db_session` de la 002 hace `TRUNCATE products RESTART IDENTITY CASCADE`: vacía `sale_items` (referencia a
  `products`) pero **no** `sales`, que no referencia a `products` → ventas de una prueba contaminarían la siguiente y
  `sale_id` no volvería a 1.
- **A (recomendada)**: la 002 no cambia (en la 002 `sales` aún no existe y `TRUNCATE sale_items, ...` fallaría); la
  tarea T009 de la 003 cambia esa línea de `backend/tests/conftest.py` a
  `TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE`.
- B: cambiar ahora el plan y T012 de la 002 a un truncado genérico,
  `TRUNCATE <todas las tablas de Base.metadata.sorted_tables> RESTART IDENTITY CASCADE` (sirve para la 002 y la 003
  sin volver a tocarlo). Exige reabrir la 002 aprobada: cambio exacto en `specs/002-productos-inventario/plan.md`,
  tabla «Infraestructura», fila `db_session`, y en `tasks.md` T012, regla del `TRUNCATE`.
- Sin cambio en spec.md.

### 003-i — Punto de extensión y datos de los eventos para la 005
- **A (recomendada)**: el único lugar de envío será `post_sale` en `app/routers/sales.py`, después de que
  `create_sale` haga `commit` (comentario literal en el código; nada implementado). `SaleResult` ya trae todo. Forma
  propuesta para que la 005 la adopte en su spec: `sale` → `{"sale_id", "created_at", "payment_method", "total",
  "items": [{"name", "quantity", "unit_price", "subtotal"}]}`; `low_stock` → `{"products": [{"name", "stock",
  "min_stock"}]}` (literal de `references/notificaciones.md`), solo si la lista no está vacía.
- B: no fijar nada ahora y que la 005 lo decida (riesgo de que toque el servicio de ventas).
- Sin cambio en spec.md de la 003 (la 005 confirma la forma del evento `sale` en su propia spec).

## Complexity Tracking

Sin violaciones de la constitution que justificar.
