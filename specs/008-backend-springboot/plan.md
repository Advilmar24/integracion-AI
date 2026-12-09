# Implementation Plan: Backend en Spring Boot con el mismo contrato

**Branch**: `008-backend-springboot` | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Estado**: Aprobado con la opción recomendada en cada decisión 008-a a 008-o (aprobada por Advilmar24 el 2026-12-08; falta la revisión de DiegoA-01 en el PR).

## Summary

Reemplazar `backend/` (FastAPI) por un proyecto Spring Boot 4.2 / Java 21 que reproduce **byte a byte el contrato
HTTP** que hoy consumen `frontend/src/api/client.js`, `agent/app/tools.py` y el Worker. El FastAPI se mueve con
`git mv` a `referencia/backend-fastapi/` (referencia ejecutable). SQL con `NamedParameterJdbcTemplate` (el mismo SQL
del original, incluido el `UPDATE … RETURNING` condicional), validación manual sobre `JsonNode` para copiar los
mensajes de Pydantic, clave en un `HandlerInterceptor`, CORS con `CorsFilter`, un único reloj (`Clock` + `Dates`),
notificador con `java.net.http.HttpClient` en un hilo aparte después del commit, esquema `schema.sql` al arrancar y
seed dentro del jar (`--seed --reset`). Una batería de **pruebas de contrato de caja negra** (`contract-tests/`, pytest
+ httpx) se valida primero contra FastAPI y luego contra Spring. Despliegue preparado con `Dockerfile` + `railway.json`.

## Technical Context

**Language/Version**: Java 21 (Temurin 21.0.11; Maven corre hoy sobre el JDK 25, compila con `release 21`).
**Build**: Maven 3.9.15 (`mvn` en el PATH) + wrapper `mvnw` generado.
**Primary Dependencies** (verificadas en `~/.m2`, todas 4.2.0 salvo el driver): `spring-boot-starter-parent` 4.2.0,
`spring-boot-starter-webmvc`, `spring-boot-starter-jdbc` (trae HikariCP y `spring-tx`), `org.postgresql:postgresql`
(versión del BOM: 42.7.14; se descarga, hay red), test: `spring-boot-starter-test` (JUnit 6.1.3, AssertJ) y
`spring-boot-starter-webmvc-test` (MockMvc). Jackson 3.1.8 (paquete `tools.jackson.*`) viene con webmvc.
**No se usan**: JPA/Hibernate, Bean Validation, Lombok, Flyway, Actuator, Testcontainers, RestClient/RestTemplate.
**Storage**: PostgreSQL (mismo esquema que el original).
**Testing**: JUnit + `@SpringBootTest` + MockMvc contra `pos_test` (pista A) y `pos_b_test` (pista B);
`contract-tests/` con pytest 9.2 + httpx 0.29 + psycopg 3.3 contra `pos_contract`.
**Target Platform**: Railway (servicio `backend`, build por `Dockerfile`).
**Constraints**: contrato idéntico (inventario abajo); reglas de oro 1, 2, 4, 5, 6, 7; sin dependencias fuera de esta
lista; sin rutas nuevas; ningún cambio en `frontend/`, `agent/`, `worker/`.

## Constitution Check

| Principio | Cumple | Cómo |
|---|---|---|
| I Simplicidad | ✅ | Mismo alcance; JdbcTemplate en vez de ORM; sin dependencias extra. |
| II Spec antes | ✅ | Esta spec; no se implementa sin T001. |
| III Capas y contratos | ✅ | controlador → servicio → repositorio; contrato congelado por la batería de caja negra. Requiere la enmienda 1.1.0 (stack). |
| IV Agente solo lee | ✅ | El agente no cambia. |
| V Secretos | ✅ | Variables de entorno; `.env` ignorado; `.env.example` sin valores; el secreto nunca va al log. |
| VI Pruebas | ✅ | JUnit para venta, concurrencia, fechas, búsqueda, notificador; contrato completo en caja negra. |
| VII CLI | ✅ | `railway up ./backend --path-as-root --service backend` (mismo comando). |
| VIII Español | ✅ | Mismos mensajes literales. |

**Enmienda**: constitution 1.0.0 → 1.1.0 (stack del backend: Java 21 + Spring Boot; capas «controlador → servicio →
repositorio»). Aplicada en `.specify/memory/constitution.md` (aprobada por Advilmar24 el 2026-12-08; falta la revisión de DiegoA-01 en el PR).

## Decisiones (008-a a 008-o, recomendación aplicada; pendientes de la persona)

| ID | Decisión | Motivo |
|---|---|---|
| 008-a | Spring Boot **4.2.0**, Java **21**, Maven 3.9.15, dependencias de la lista de arriba y nada más. | Están en `~/.m2`; Java 21 es LTS y el de la imagen Docker. |
| 008-b | **`NamedParameterJdbcTemplate`** para todo el SQL (sin JPA). | El SQL del original se copia literal (`RETURNING`, rangos de fecha, agregados); sin sorpresas de ORM ni de `ddl-auto`. |
| 008-c | `git mv backend referencia/backend-fastapi`; Spring en `backend/`. | Despliegue, docs y README siguen diciendo `backend/`; la referencia queda ejecutable para validar la batería. |
| 008-d | Validación **manual sobre `JsonNode`** (clase `JsonInput`), campo por campo en el orden del modelo Pydantic, error en el primer fallo. | Bean Validation no reproduce el orden ni la «estrictez» de Pydantic (`"2"`, `2.0`, `true` → «debe ser un número entero»). |
| 008-e | `ApiException(status, detail)` + `@RestControllerAdvice` → `{"detail": "..."}`; 404 `Not Found` y 405 `Method Not Allowed` como FastAPI; 500 «Error interno del servidor». | Una sola forma de error. |
| 008-f | Clave en un **`HandlerInterceptor`** sobre `/api/**` (corre antes de leer cuerpo, ruta y parámetros → 401 gana a 422); CORS con un **`CorsFilter`** (filtro de servlet, responde el preflight y pone cabeceras también en los 401). | Mismo orden que FastAPI (dependencia del router antes de validar). |
| 008-g | Un `Clock` (bean) y una clase `Dates`, único lugar que lee la hora; pruebas con `MutableClock`. | Regla de oro 5 y pruebas con hora fija. |
| 008-h | Notificador con `java.net.http.HttpClient` (HTTP/1.1, 5 s de conexión y de respuesta) en un `ExecutorService` de un hilo, invocado **después** de que la transacción confirmó. | Equivale a `BackgroundTasks`: la respuesta no espera, conserva el orden `sale` → `low_stock`, nunca revierte. |
| 008-i | `schema.sql` con `CREATE TABLE IF NOT EXISTS` ejecutado al arrancar por `SchemaInitializer` (`ResourceDatabasePopulator`); mismo DDL que el `create_all` de SQLAlchemy. | Sin migraciones (alcance), compatible con bases ya creadas por FastAPI. |
| 008-j | Variables iguales. `DATABASE_URL` `postgresql://u:p@h:port/db` se convierte a JDBC en `DatabaseUrl`; `PORT` por defecto 8000; `backend/.env` se lee con `spring.config.import=optional:file:.env[.properties]` (las variables del sistema ganan). Sin `DATABASE_URL` la app **no arranca** («Falta DATABASE_URL»). | Mismo `.env` y mismas variables en Railway; fallar rápido es más simple que el 503 de FastAPI (Railway reinicia). |
| 008-k | Seed dentro del jar: `java -jar target/pos-backend.jar --seed --reset` (contexto sin servidor web, imprime y sale). Producción: igual que hoy, desde la máquina local con `DATABASE_URL=<DATABASE_PUBLIC_URL>`. | Un solo comando local y en producción; no abre otro puerto. |
| 008-l | Railway con **`Dockerfile`** multietapa (Maven + Temurin 21 → JRE 21) y `railway.json` con `builder: DOCKERFILE` y `healthcheckPath: /health`. Además se genera `mvnw`. | Determinista; no depende de cómo Railpack detecte Java. |
| 008-m | Pruebas: `contract-tests/` (caja negra, reinicio por SQL a `pos_contract`, notificador falso en 127.0.0.1:8799) + JUnit propias (`*Test.java`, corren con `mvn test`). | La misma batería valida FastAPI y Spring. |
| 008-n | Trabajo en paralelo dentro del mismo Maven: pista B compila en `target-b` (`-DbuildDir=target-b`) y prueba contra `pos_b_test`; nadie deja el árbol sin compilar; nadie edita archivos de la otra pista. | Evita que dos `mvn` se pisen. |
| 008-o | Diferencias aceptadas (fuera del contrato que se consume): preflight de origen no permitido 403 (FastAPI 400); petición simple con `Origin` no permitido 403 (FastAPI la atiende sin cabecera CORS); id de ruta fuera de rango entero → 404 (FastAPI 500); sin `DATABASE_URL` no arranca (FastAPI 503). Cuerpo de solo espacios con `application/json`: FastAPI «no es un JSON válido», Spring «debe ser un objeto JSON»; con `text/plain` FastAPI no lee el cuerpo (422 siempre) y Spring lo parsea (anotado en la revisión T036, 2026-12-08). | Ningún cliente real depende de esos casos. |

## Project Structure

```text
referencia/backend-fastapi/        # git mv del backend actual (sin cambios de código)
backend/
├── pom.xml
├── mvnw, mvnw.cmd, .mvn/wrapper/maven-wrapper.properties
├── Dockerfile
├── .dockerignore
├── railway.json
├── .env.example
└── src/
    ├── main/java/com/posjarvis/backend/
    │   ├── PosBackendApplication.java          # main + modo --seed
    │   ├── config/  AppProperties.java  DatabaseUrl.java  DatabaseConfig.java  SchemaInitializer.java  WebConfig.java
    │   ├── web/     ApiException.java  ApiExceptionHandler.java  ApiKeyInterceptor.java  HealthController.java  JsonInput.java
    │   ├── time/    Dates.java
    │   ├── seed/    SeedData.java  Seeder.java
    │   ├── product/ Product.java  ProductInput.java  ProductRepository.java  ProductService.java  ProductController.java  SearchText.java
    │   ├── sale/    SaleInput.java  SaleRecords.java  SaleRepository.java  SaleService.java  SaleController.java
    │   ├── report/  ReportRecords.java  ReportRepository.java  ReportService.java  ReportController.java
    │   └── notification/ Notifier.java  NotificationController.java
    ├── main/resources/  application.properties  schema.sql
    └── test/
        ├── java/com/posjarvis/backend/
        │   ├── support/ ApiTestBase.java  MutableClock.java  TestClockConfig.java  FakeNotifierServer.java
        │   ├── config/DatabaseUrlTest.java  time/DatesTest.java  web/JsonInputTest.java  web/HealthTest.java
        │   ├── product/ SearchTextTest.java  ProductApiTest.java  AuthCorsTest.java
        │   ├── seed/SeederTest.java
        │   ├── sale/ SaleApiTest.java  SaleConcurrencyTest.java  SaleListTest.java  SaleEventsTest.java
        │   ├── report/ ReportApiTest.java
        │   └── notification/ NotifierTest.java  DailySummaryTest.java
        └── resources/application-test.properties
contract-tests/
├── requirements.txt  pytest.ini  README.md  conftest.py
└── test_health_auth_cors.py  test_products.py  test_search.py  test_sales.py  test_reports.py  test_notifications.py  test_seed_command.py
```

## Inventario del contrato HTTP (fuente de verdad)

Leído de `backend/app/` y `backend/tests/` (270 pruebas) y comprobado en vivo con `TestClient` el 2026-12-08.
Todo el JSON en **snake_case**, `Content-Type: application/json`, UTF-8. Todos los errores: `{"detail": "<texto>"}`.

### Rutas

| # | Método y ruta | Clave | Entrada | Éxito | Errores (en este orden de prioridad) |
|---|---|---|---|---|---|
| R1 | `GET /health` | No | — | 200 `{"status":"ok"}` (no toca la base) | — |
| R2 | `GET /api/products?name=` | Sí | `name` opcional (texto) | 200 `[Product]` activos, por `id` asc, filtrados con la búsqueda tolerante; `name` ausente, vacío o solo espacios → todos | 401 |
| R3 | `GET /api/products/low-stock` | Sí | — | 200 `[Product]` activos con `stock <= min_stock`, por `id` | 401 |
| R4 | `POST /api/products` | Sí | cuerpo `ProductCreate` | 201 `Product` (`active: true`; ignora `id` y `active` del cuerpo) | 401 · 422 (V-cuerpo, V-producto) · 409 nombre |
| R5 | `PUT /api/products/{id}` | Sí | id + cuerpo `ProductUpdate` | 200 `Product` (no cambia `active`) | 401 · 422 id · 422 cuerpo · 404 «Producto no encontrado» (inexistente o inactivo) · 409 nombre |
| R6 | `DELETE /api/products/{id}` | Sí | id | 204 sin cuerpo; pone `active=false` | 401 · 422 id · 404 «Producto no encontrado» (inexistente o ya inactivo) |
| R7 | `POST /api/sales` | Sí | cuerpo `SaleCreate` | 201 `SaleCreated` | 401 · 422 (V-cuerpo, V-venta) · 404 «Producto no encontrado (id N)» · 409 «Stock insuficiente: {name} (disponible {stock})» · 422 total |
| R8 | `GET /api/sales?from=&to=` | Sí | fechas opcionales | 200 `[Sale]` del rango, por `created_at`, `id` | 401 · 422 fechas |
| R9 | `GET /api/summary/today` | Sí | — | 200 `Summary` | 401 |
| R10 | `GET /api/reports/top-products?from=&to=&limit=` | Sí | fechas y `limit` opcionales (5) | 200 `[TopProduct]` | 401 · 422 límite · 422 fechas |
| R11 | `POST /api/notifications/daily-summary` | Sí | cuerpo ignorado | 202 `{"detail":"Resumen aceptado para envío"}` siempre (aunque falte o falle el Worker) | 401 |
| R12 | Cualquier ruta inexistente | No | — | — | 404 `{"detail":"Not Found"}` (sin pedir clave) |
| R13 | Método no permitido en ruta existente (p. ej. `PATCH /api/products/1`, `PUT /api/products`) | No | — | — | 405 `{"detail":"Method Not Allowed"}` |

`PUT` y `DELETE /api/products/low-stock` caen en R5/R6 y responden 422 «Datos inválidos: id debe ser un número entero».

### Formas JSON (orden de claves como aquí)

| Nombre | JSON |
|---|---|
| `Product` | `{"id":1,"name":"Gaseosa 400 ml","category":"Bebidas","price":2500,"stock":24,"min_stock":10,"active":true}` |
| `SaleCreated` | `{"sale_id":10,"total":11700,"created_at":"2026-12-09T09:15:00-05:00","low_stock":[{"id":3,"name":"Papas 45 g","stock":5,"min_stock":8}]}` — `low_stock`: solo productos **de esta venta** con `stock <= min_stock` tras descontar, por `id`; `[]` si ninguno |
| `Sale` | `{"id":1,"created_at":"2026-12-09T00:55:30-05:00","total":8000,"payment_method":"efectivo","items":[{"product_id":1,"product_name":"Gaseosa 400 ml","quantity":2,"unit_price":2500,"subtotal":5000}, …]}` — líneas por `sale_items.id`; `product_name` aunque el producto esté inactivo; `unit_price` del momento de la venta |
| `Summary` | `{"date":"2026-12-09","total":86400,"sales_count":9,"low_stock_count":2,"by_payment":{"efectivo":48100,"tarjeta":16100,"transferencia":22200}}` — `by_payment` siempre con las 3 claves en ese orden (0 si no hay); `low_stock_count` = activos con `stock <= min_stock` |
| `TopProduct` | `{"name":"Gaseosa 400 ml","units":11,"revenue":27500}` — orden `units` desc, `revenue` desc, `name` asc; incluye productos inactivos |

Fechas y horas: `created_at` en hora de Bogotá con segundos y desfase: patrón `uuuu-MM-dd'T'HH:mm:ssxxx` (se trunca a
segundos: `2026-12-09T09:15:00-05:00`). `date` = `uuuu-MM-dd`.

### Clave (R2–R11)

- Cabecera `X-API-Key` (sin distinguir mayúsculas en el nombre). 401 `{"detail":"Falta la clave o es incorrecta"}` si
  falta, si `API_KEY` del servidor está vacía o sin definir, o si no es **idéntica** (comparar bytes UTF-8 con
  `MessageDigest.isEqual`; `CLAVE-DE-PRUEBA`, `clave de-prueba`, `cláve` → 401).
- La clave se valida **antes** que todo lo demás: sin clave + cuerpo inválido → 401; sin clave + `limit=0` → 401;
  sin clave → nada se modifica.
- Los preflight `OPTIONS` nunca piden clave.

### CORS

- `CORS_ORIGINS`: lista separada por comas, se recortan espacios y se descartan vacíos; si queda vacía o no está →
  `http://localhost:5173`. Métodos `GET, POST, PUT, DELETE`; cabeceras `Content-Type, X-API-Key`; sin credenciales;
  `max-age` 600.
- Preflight de origen permitido → 200 con `Access-Control-Allow-Origin: <origen>`. Respuesta normal (incluido un 401)
  con `Origin` permitido → lleva `Access-Control-Allow-Origin: <origen>`. Origen no permitido → sin esa cabecera.

### V-cuerpo (R4, R5, R7): lectura del cuerpo

| Caso | 422 `detail` |
|---|---|
| Sin cuerpo, cuerpo vacío o solo espacios (cualquier `Content-Type`) | `Datos inválidos: el cuerpo debe ser un objeto JSON` |
| No es JSON válido (incluye basura al final: `{} x`) | `Datos inválidos: el cuerpo no es un JSON válido` |
| JSON válido que no es objeto (`[]`, `null`, `5`, `"x"`) | `Datos inválidos: el cuerpo debe ser un objeto JSON` |

El cuerpo se lee como bytes sin importar el `Content-Type` (FastAPI no: con `text/plain` responde siempre «el cuerpo debe ser un objeto JSON»; ver 008-o).

### Reglas de campo (V-producto, V-venta)

Mensaje: `Datos inválidos: <etiqueta> <razón>`. Se valida **en el orden de la tabla** y se responde el **primer** error.

| Regla | Ausente | Tipo incorrecto | Rango |
|---|---|---|---|
| TEXTO(max) | `es obligatorio` | no es string JSON (incluye `null`, número, booleano) → `debe ser un texto` | se recorta con `strip()`; longitud en code points 0 → `no puede estar vacío`; > max → `admite máximo {max} caracteres` |
| ENTERO_ESTRICTO | `es obligatorio` (o valor por defecto si lo hay) | no es número entero JSON (`null`, `"5"`, `2500.5`, `1000.0`, `true`, `1e3`) → `debe ser un número entero` | ver columna de cada campo; > 2147483647 → `debe ser menor o igual que 2147483647` (los enteros enormes también) |

**V-producto** (R4 `ProductCreate`, R5 `ProductUpdate`), campos en este orden; otras claves se ignoran:

| Campo | Etiqueta | Regla | Límite inferior → razón |
|---|---|---|---|
| `name` | `nombre` | TEXTO(80) | — |
| `category` | `categoría` | TEXTO(40) | — |
| `price` | `precio` | ENTERO_ESTRICTO | `<= 0` → `debe ser mayor que 0` |
| `stock` | `stock` | ENTERO_ESTRICTO | `< 0` → `debe ser mayor o igual que 0` |
| `min_stock` | `stock mínimo` | ENTERO_ESTRICTO; **R4: ausente → 5**; R5: obligatorio | `< 0` → `debe ser mayor o igual que 0` |

**V-venta** (R7 `SaleCreate`), en este orden; otras claves (`total`, `unit_price`, `price`…) se ignoran:

| Campo | Etiqueta | Regla |
|---|---|---|
| `payment_method` | `método de pago` | ausente → `es obligatorio`; cualquier cosa distinta de los strings exactos `efectivo`, `tarjeta`, `transferencia` (incluye `null`, `1`, `Efectivo`) → `debe ser efectivo, tarjeta o transferencia` |
| `items` | `carrito` | ausente → `es obligatorio`; no es array (incluye `null`, objeto, string) → `debe ser una lista`; array vacío → `no puede estar vacío` |
| `items[i]` (en orden) | `carrito` | no es objeto → `tiene un valor inválido` |
| `items[i].product_id` | `producto` | ENTERO_ESTRICTO; `< 1` → `debe ser mayor o igual que 1` |
| `items[i].quantity` | `cantidad` | ENTERO_ESTRICTO; `<= 0` → `debe ser mayor que 0` |

### Parámetros de ruta y consulta

| Parámetro | Regla | 422 `detail` |
|---|---|---|
| `{id}` (R5, R6) | ENTERO_LAXO; se valida **antes** que el cuerpo | `Datos inválidos: id debe ser un número entero` |
| `limit` (R10) | ausente → 5; ENTERO_LAXO; `< 1` / `> 50`; se valida **antes** que las fechas | `Datos inválidos: límite debe ser un número entero` · `… límite debe ser mayor o igual que 1` · `… límite debe ser menor o igual que 50` |
| `from` (R8, R10) | ausente, vacío o solo espacios → hoy (Bogotá); si no, debe cumplir `[0-9]{4}-[0-9]{2}-[0-9]{2}` completo **y** ser fecha real (`2026-02-30` falla) | `Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD` |
| `to` | igual que `from`, se valida después de `from` | `Datos inválidos: fecha final debe tener el formato AAAA-MM-DD` |
| rango | `from > to` (p. ej. solo `to` anterior a hoy) | `Datos inválidos: la fecha inicial no puede ser posterior a la final` |

**ENTERO_LAXO** (como Pydantic en modo laxo sobre texto): se recorta; válido si cumple
`[+-]?[0-9]+(\.0*)?` (`" 5"`, `"+3"`, `"01"`, `"1.0"` valen; `""`, `"abc"`, `"1.5"` → error). Para `{id}`, un valor
fuera de `int` o `< 1` se trata como «no existe» (404 en R5/R6).
Rango del día: `[día 00:00 Bogotá, día siguiente 00:00 Bogotá)`; un rango `from..to` incluye ambos días.

### Búsqueda tolerante (decisión 002-a)

`normalize(s)`: Unicode NFKD → quitar marcas combinantes (`\p{M}`) → minúsculas (`toLowerCase(Locale.ROOT)`) →
colapsar espacios (`trim` + `\s+` → un espacio, con `(?U)`). `variants(term)`: `t = normalize(term)`; vacío → `[]`
(= sin filtro); si no `[t]`, más `t` sin «es» final si termina en `es` y quedan ≥ 3 caracteres, más `t` sin «s» final
si termina en `s` y quedan ≥ 3. Coincide si `normalize(name)` **contiene** alguna variante. Se filtra en Java sobre
los activos por id. Ejemplos obligatorios: `gase`, `AGUA`, `400`, `ga` → [Gaseosa, Galletas], `gas` → [Gaseosa],
`cafe`/`CAFÉ`/`café`/`cafes` → [Café 250 g], `galleta`, `gaseosas`; `xyz`, `%`, `_`, `'`, `"` → `[]`;
`limones` → `["limones","limon","limone"]`; `Ñame` → `name`.

### Nombre repetido (R4, R5) — 409

Se compara `normalize(nombre nuevo)` con `normalize(name)` de **todos** los productos (activos e inactivos) por id,
excluyendo el propio en R5; el primero que coincida decide el mensaje, con el nombre **guardado** de ese producto:
- activo → `Ya existe un producto con el nombre «{name}»`
- inactivo → `Ya existe un producto inactivo con el nombre «{name}»`
Si aun así la base lanza violación de unicidad (`DuplicateKeyException`) → 409 `Ya existe un producto con el nombre
«{nombre enviado}»`. Orden en R5: 404 (no existe o inactivo) antes que 409.

### Venta (R7) — algoritmo exacto

1. Sumar cantidades por `product_id` (en `long`) y ordenar por id ascendente.
2. Una transacción. Leer `id, name, stock, active` de todos los ids; recorrer en orden ascendente: si falta o está
   inactivo → 404 `Producto no encontrado (id N)` (gana a 409 aunque otro producto no alcance).
3. Por cada id ascendente: `UPDATE products SET stock = stock - :q WHERE id = :id AND active AND stock >= :q RETURNING
   id, name, price, stock, min_stock`. 0 filas → releer `name, stock, active`: falta o inactivo → 404 `Producto no
   encontrado (id N)`; si no → 409 `Stock insuficiente: {name} (disponible {stock})`. Así, con varios insuficientes se
   nombra el de **menor id**.
4. Subtotal = `price` de RETURNING × q (en `long`); total = suma. Si total > 2147483647 → 422 `Datos inválidos: el
   total de la venta supera el máximo permitido`.
5. `created_at = dates.nowBogota()`; insertar `sales` y una línea por producto (orden de id) con `unit_price` y
   `subtotal`; commit. Cualquier excepción → rollback de todo.
6. Después del commit: aviso en segundo plano (`sale` y, si hay, `low_stock`). Responde 201.

### Aviso al Worker (005)

- Solo si `NOTIFIER_URL` y `WEBHOOK_SECRET` no están vacías; si falta alguna → `WARN` «Notificación sin enviar (falta
  NOTIFIER_URL o WEBHOOK_SECRET): {type}» y nada más.
- `POST {NOTIFIER_URL}` con cabeceras `Content-Type: application/json` y `X-Webhook-Secret: {WEBHOOK_SECRET}`, cuerpo
  `{"type": …, "data": …}`, 5 s de espera, sin reintentos. Excepción → `WARN` «No se pudo avisar al notificador
  ({type}): {SimpleNameDeLaExcepción}». Estado ≠ 202 → `WARN` «El notificador respondió {status} para {type}». Nunca
  se registra el secreto; nunca lanza.
- `data` exacta (copiada de `references/notificaciones.md`):
  - `sale`: `{"sale_id","created_at","payment_method","total","items":[{"name","quantity","unit_price","subtotal"}]}`
    (líneas por id de producto, `created_at` igual al de la respuesta 201).
  - `low_stock`: `{"products":[{"name","stock","min_stock"}]}` — solo si la venta dejó alguno; mismo orden que
    `low_stock` de la 201. Se envía **después** de `sale`.
  - `daily_summary`: `{"date","total","sales_count","low_stock":[{"name","stock","min_stock"}]}` — calculado **en la
    petición** (no en segundo plano) con los mismos datos de R9 y la lista de R3.
- 409, 404 y 422 no envían nada.

### Cifras de prueba (no cambiar)

Seed: 86400 · 9 ventas · efectivo 48100, tarjeta 16100, transferencia 22200 · `low_stock_count` 2 (Papas 6/8, Galletas
5/10) · top 5: Gaseosa 11/27500, Agua 6/10800, Chocolatina 5/7500, Papas 4/8800, Café 3/29400 (limit 10 añade
Galletas 2/2400). Totales por venta: 8000, 9800, 9300, 10200, 12200, 10000, 6300, 12000, 8600; 16 líneas. Con hora
fija 2026-12-09 09:15 Bogotá, la venta 1 es `00:55:30` y la 9 `08:19:30`. Venta demo (efectivo; 1×2, 3×1, 4×3) →
`sale_id` 10, 11700, stocks 22/5/37, `low_stock` Papas 5/8; día 98100 / 10, efectivo 59800; top Gaseosa 13/32500 y
top 5 [Gaseosa 13/32500, Chocolatina 8/12000, Agua 6/10800, Papas 5/11000, Café 3/29400]. Resumen por correo tras la
demo: low_stock [Papas 5/8, Galletas 5/10].

## Esquema (`backend/src/main/resources/schema.sql`, literal)

```sql
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    category VARCHAR(40) NOT NULL,
    price INTEGER NOT NULL CONSTRAINT ck_products_price_positive CHECK (price > 0),
    stock INTEGER NOT NULL CONSTRAINT ck_products_stock_non_negative CHECK (stock >= 0),
    min_stock INTEGER NOT NULL DEFAULT 5 CONSTRAINT ck_products_min_stock_non_negative CHECK (min_stock >= 0),
    active BOOLEAN NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS sales (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    total INTEGER NOT NULL CONSTRAINT ck_sales_total_positive CHECK (total > 0),
    payment_method VARCHAR(20) NOT NULL
        CONSTRAINT ck_sales_payment_method CHECK (payment_method IN ('efectivo','tarjeta','transferencia'))
);
CREATE TABLE IF NOT EXISTS sale_items (
    id SERIAL PRIMARY KEY,
    sale_id INTEGER NOT NULL REFERENCES sales (id),
    product_id INTEGER NOT NULL REFERENCES products (id),
    quantity INTEGER NOT NULL CONSTRAINT ck_sale_items_quantity_positive CHECK (quantity > 0),
    unit_price INTEGER NOT NULL,
    subtotal INTEGER NOT NULL
);
```
`DEFAULT now()` existe solo por compatibilidad: el código **siempre** inserta `created_at` desde `Dates`.

## Diseño por archivo

Paquete raíz `com.posjarvis.backend`. Inyección por constructor, sin `@Autowired` en campos (salvo en pruebas).

### Fase 0 (esqueleto común; ver tasks T003–T010)

**`pom.xml`**: `groupId` `com.posjarvis`, `artifactId` `pos-backend`, `version` `0.0.1`; parent
`org.springframework.boot:spring-boot-starter-parent:4.2.0`; `<java.version>21</java.version>`;
`<buildDir>${project.basedir}/target</buildDir>` en `<properties>` y `<build><directory>${buildDir}</directory>
<finalName>pos-backend</finalName>`; dependencias: `spring-boot-starter-webmvc`, `spring-boot-starter-jdbc`,
`org.postgresql:postgresql` (`runtime`), `spring-boot-starter-test` (`test`), `spring-boot-starter-webmvc-test`
(`test`); plugin `spring-boot-maven-plugin`. Nada más.

**`application.properties`** (literal):
```properties
spring.application.name=pos-backend
spring.config.import=optional:file:.env[.properties]
spring.main.banner-mode=off
server.port=${PORT:8000}
spring.web.resources.add-mappings=false
spring.sql.init.mode=never
app.database-url=${DATABASE_URL:}
app.api-key=${API_KEY:}
app.notifier-url=${NOTIFIER_URL:}
app.webhook-secret=${WEBHOOK_SECRET:}
app.cors-origins=${CORS_ORIGINS:}
```
**`src/test/resources/application-test.properties`** (literal):
```properties
app.database-url=${TEST_DATABASE_URL:postgresql://postgres:pos@localhost:5432/pos_test}
app.api-key=clave-de-prueba
app.notifier-url=
app.webhook-secret=
app.cors-origins=http://localhost:5173
```

**`PosBackendApplication`**: `@SpringBootApplication @ConfigurationPropertiesScan`. En Fase 0 el `main` solo hace
`SpringApplication.run(PosBackendApplication.class, args)`; la pista A le agrega el modo seed (T021).

**`config/AppProperties`**: `@ConfigurationProperties(prefix = "app") public record AppProperties(String databaseUrl,
String apiKey, String notifierUrl, String webhookSecret, String corsOrigins)` + método
`List<String> corsOriginList()` (split por `,`, `strip`, descarta vacíos; vacío → `List.of("http://localhost:5173")`)
y `static boolean isBlank(String)`.

**`config/DatabaseUrl`**: `public record DatabaseUrl(String jdbcUrl, String username, String password)` con
`static DatabaseUrl parse(String url)`: en blanco → `IllegalStateException("Falta DATABASE_URL")`; si empieza por
`jdbc:` → `(url, null, null)`; si no, `URI.create(url)`; esquema `postgresql` o `postgres` (si no,
`IllegalStateException("DATABASE_URL debe empezar por postgresql://")`); `rawUserInfo` partido en el primer `:`,
cada parte con `URLDecoder.decode(s.replace("+", "%2B"), UTF_8)`; puerto `-1` → 5432; `jdbcUrl =
"jdbc:postgresql://" + host + ":" + port + rawPath + (rawQuery != null ? "?" + rawQuery : "")`.
**`config/DatabaseConfig`**: `@Bean DataSource dataSource(AppProperties p)`: `HikariDataSource` con los tres valores de
`DatabaseUrl.parse(p.databaseUrl())` y `setMaximumPoolSize(5)`. (Así Spring no autoconfigura otro.)
**`config/SchemaInitializer`**: `@Component`, constructor `(DataSource ds)`; método `public void createTables()` que
ejecuta `new ResourceDatabasePopulator(new ClassPathResource("schema.sql")).execute(ds)`; se llama desde un
`@PostConstruct` (o `InitializingBean.afterPropertiesSet`). Si falla, la excepción tumba el arranque (008-j).
**`config/WebConfig`** `implements WebMvcConfigurer`: `@Bean Clock clock()` → `Clock.systemUTC()`;
`@Bean CorsFilter corsFilter(AppProperties p)` con `CorsConfiguration` (orígenes de `corsOriginList()`, métodos
`GET,POST,PUT,DELETE`, cabeceras `Content-Type, X-API-Key`, `setAllowCredentials(false)`, `setMaxAge(600L)`)
registrada en `UrlBasedCorsConfigurationSource` para `/**`; `addInterceptors`:
`registry.addInterceptor(apiKeyInterceptor).addPathPatterns("/api/**")`. **No** usar `addCorsMappings`.
**`web/ApiException`** `extends RuntimeException` con `int status` y `detail` (= `getMessage()`); fábricas
`static ApiException invalid(String label, String reason)` → 422 `"Datos inválidos: " + label + " " + reason`,
`static ApiException invalid(String fullDetail)` → 422 con el texto tal cual, `notFound(String)`, `conflict(String)`.
**`web/ApiExceptionHandler`** `@RestControllerAdvice` (sin extender `ResponseEntityExceptionHandler`):
`ApiException` → su estado y `Map.of("detail", detail)`; `NoHandlerFoundException` y `NoResourceFoundException` → 404
`{"detail":"Not Found"}`; `HttpRequestMethodNotSupportedException` → 405 `{"detail":"Method Not Allowed"}`;
`Exception` → log `ERROR` con la traza y 500 `{"detail":"Error interno del servidor"}`.
**`web/ApiKeyInterceptor`** `@Component implements HandlerInterceptor`: `preHandle`: si
`CorsUtils.isPreFlightRequest(request)` → `true`; `expected = props.apiKey()`; `given = request.getHeader("X-API-Key")`;
si `expected` en blanco, `given == null` o `!MessageDigest.isEqual(given.getBytes(UTF_8), expected.getBytes(UTF_8))`
→ `throw new ApiException(401, "Falta la clave o es incorrecta")` (la excepción llega al advice).
**`web/HealthController`**: `@GetMapping("/health") Map<String,String>` → `Map.of("status","ok")`.
**`web/JsonInput`** (final, métodos estáticos; recibe `JsonMapper` donde haga falta). Constante `MAX_INT = 2147483647L`.
- `static ObjectNode parseObject(byte[] body, JsonMapper mapper)`: aplica V-cuerpo. Parseo:
  `mapper.readerFor(JsonNode.class).with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readValue(body)` dentro de
  `try/catch (JacksonException e)` → «no es un JSON válido». Vacío/espacios se detecta **antes** de parsear.
- `static String text(ObjectNode o, String field, String label, int max)` (TEXTO).
- `static int strictInt(ObjectNode o, String field, String label, Integer defaultValue, long min, boolean exclusive)`
  (ENTERO_ESTRICTO; usa `node.isIntegralNumber()` y `node.bigIntegerValue()`; razones: exclusivo → `debe ser mayor
  que {min}`, inclusivo → `debe ser mayor o igual que {min}`).
- `static Long laxInt(String raw)` → `null` si no cumple ENTERO_LAXO; si cumple, el valor (si no cabe en `long`,
  `Long.MAX_VALUE`/`MIN_VALUE` según el signo).
- `static long pathId(String raw)` → `laxInt` o `throw ApiException.invalid("id", "debe ser un número entero")`.
Imports Jackson 3: `tools.jackson.databind.JsonNode`, `tools.jackson.databind.node.ObjectNode`,
`tools.jackson.databind.json.JsonMapper`, `tools.jackson.databind.DeserializationFeature`,
`tools.jackson.core.JacksonException`. Strings: `node.isString()` y `node.stringValue()`.
**`time/Dates`** `@Component` con `Clock`: `public static final ZoneId BOGOTA = ZoneId.of("America/Bogota")`;
`ZonedDateTime nowBogota()` = `ZonedDateTime.now(clock).withZoneSameInstant(BOGOTA)`; `LocalDate todayBogota()`;
`static OffsetDateTime dayStart(LocalDate d)` = `d.atStartOfDay(BOGOTA).toOffsetDateTime()`;
`record Bounds(OffsetDateTime start, OffsetDateTime end)`; `static Bounds bounds(LocalDate from, LocalDate to)` =
`(dayStart(from), dayStart(to.plusDays(1)))`; `static String toBogotaIso(OffsetDateTime t)` con el patrón del
inventario tras `atZoneSameInstant(BOGOTA)` y `truncatedTo(SECONDS)`; `static LocalDate parseDay(String v, String
label)` (null/blanco → null; regex `[0-9]{4}-[0-9]{2}-[0-9]{2}` con `matches()`; `LocalDate.parse` con
`DateTimeFormatter.ISO_LOCAL_DATE` (estricto) dentro de `try`; fallo → `ApiException.invalid(label, "debe tener el
formato AAAA-MM-DD")`); `record Range(LocalDate from, LocalDate to)`; `Range resolveRange(String from, String to)`
(parsea `from` con «fecha inicial», luego `to` con «fecha final», ausentes = hoy, `from.isAfter(to)` →
`ApiException.invalid("Datos inválidos: la fecha inicial no puede ser posterior a la final")`).
**Regla**: ninguna otra clase llama `now()`, `LocalDate.now`, `System.currentTimeMillis` ni usa `now()`/`CURRENT_DATE`
en SQL.
**`seed/SeedData`** (final): `record SeedProduct(String name, String category, int price, int stock, int minStock)`;
`List<SeedProduct> PRODUCTS` (6, mismos valores y orden que `modelo-datos.md`); `record SeedSale(String
paymentMethod, List<Map.Entry<String,Integer>> items, int total)`; `List<SeedSale> SALES` (9, mismo orden y totales);
`static void insertProducts(JdbcTemplate jdbc)`; `static int insertSales(JdbcTemplate jdbc, ZonedDateTime now)`:
`now` en Bogotá, `start = now.toLocalDate().atStartOfDay(BOGOTA)`, `span = Duration.between(start, now)`; venta `i`
(1..9): `created_at = start.plus(span.multipliedBy(i).dividedBy(10)).truncatedTo(SECONDS)`; precios leídos de la base
por nombre; inserta `sales` (`RETURNING id`) y sus `sale_items`; verifica que el total calculado sea el de la tabla
(si no, `IllegalStateException`); **no** toca stock; devuelve 9.

**Soporte de pruebas (Fase 0)**: `support/MutableClock extends Clock` (`volatile Instant`, `set(ZonedDateTime)`,
zona UTC); `support/TestClockConfig` `@TestConfiguration` con `@Bean @Primary MutableClock testClock()`;
`support/ApiTestBase` (abstracta): `@SpringBootTest @AutoConfigureMockMvc @ActiveProfiles("test")
@Import(TestClockConfig.class)`; `FIXED_NOW = ZonedDateTime.of(2026,12,9,9,15,0,0,Dates.BOGOTA)`; `@BeforeEach`:
comprueba `select current_database()` termina en `_test` (si no, `fail`), `TRUNCATE sale_items, sales, products
RESTART IDENTITY CASCADE`, `SeedData.insertProducts`, `clock.set(FIXED_NOW)`; ayudantes `seedSales()`,
`get(url)`, `get(url, Map params)`, `post(url, String json)`, `put`, `delete`, todos con `X-API-Key: clave-de-prueba`,
y `String body(MvcResult r)` = `r.getResponse().getContentAsString(StandardCharsets.UTF_8)` (**obligatorio**: sin
UTF-8 las tildes salen rotas). Import de MockMvc: `org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc`.
`support/FakeNotifierServer`: `com.sun.net.httpserver.HttpServer` en `127.0.0.1:0`, guarda `(headers, body)` de cada
POST en una `CopyOnWriteArrayList`, responde 202 (o el estado/demora configurados); `url()`, `awaitCount(n, Duration)`.

### Pista A (productos, búsqueda, seed, despliegue)

- `product/Product`: `record Product(int id, String name, String category, int price, int stock, int min_stock,
  boolean active)` (componentes en snake_case a propósito: Jackson los serializa tal cual y en ese orden).
- `product/ProductInput`: `record ProductInput(String name, String category, int price, int stock, int minStock)` +
  `static ProductInput fromCreate(ObjectNode)` (min_stock por defecto 5) y `fromUpdate(ObjectNode)` (V-producto).
- `product/SearchText`: `static String normalize(String)`, `static List<String> variants(String)`,
  `static boolean matches(String name, List<String> variants)`.
- `product/ProductRepository` (`NamedParameterJdbcTemplate`, `RowMapper<Product>`; columnas
  `id, name, category, price, stock, min_stock, active`): `listActive()` (`WHERE active ORDER BY id`), `listAll()`
  (`ORDER BY id`), `listLowStock()` (`WHERE active AND stock <= min_stock ORDER BY id`), `findById(long)`,
  `insert(ProductInput)` (`INSERT … VALUES (…, true) RETURNING …`), `update(long id, ProductInput)`
  (`UPDATE … SET name, category, price, stock, min_stock WHERE id = :id RETURNING …`), `deactivate(long id)`
  (`UPDATE products SET active = false WHERE id = :id AND active`, devuelve filas).
- `product/ProductService` (`@Transactional` en los métodos públicos de escritura): `list(String name)`,
  `lowStock()`, `create(ProductInput)`, `update(long id, ProductInput)`, `deactivate(long id)`, con las reglas de
  «Nombre repetido» y 404 `Producto no encontrado` (ids `< 1` o `> MAX_INT` → 404 sin consultar).
- `product/ProductController` `@RestController @RequestMapping("/api/products")`:
  `@GetMapping("/low-stock")`, `@GetMapping` (`@RequestParam(required=false) String name`),
  `@PostMapping` → `ResponseEntity.status(201)`, `@PutMapping("/{id}")` y `@DeleteMapping("/{id}")` con
  `@PathVariable String id` (→ `JsonInput.pathId` **antes** de leer el cuerpo) y cuerpo
  `@RequestBody(required = false) byte[] body` → `JsonInput.parseObject`. DELETE → `ResponseEntity.noContent()`.
- `seed/Seeder` `@Component`: `int reset(ZonedDateTime now)` en una transacción (`TransactionTemplate`):
  `DROP TABLE IF EXISTS sale_items, sales, products CASCADE`, `schemaInitializer.createTables()`,
  `SeedData.insertProducts`, `SeedData.insertSales(jdbc, now)`; devuelve 6.
- `PosBackendApplication.main`: si `args` contiene `--seed`: si el conjunto de args no es exactamente
  `{--seed, --reset}` → imprime `Uso: java -jar pos-backend.jar --seed --reset  (borra todos los datos y carga los
  datos de prueba)` y `System.exit(2)`; si sí → `new SpringApplicationBuilder(PosBackendApplication.class)
  .web(WebApplicationType.NONE).run(args)`, `seeder.reset(dates.nowBogota())`, imprime `Base de datos reiniciada: 6
  productos y 9 ventas cargados.`, cierra el contexto y `System.exit(0)`. Si no hay `--seed`, arranque normal.
- Despliegue: `Dockerfile`, `.dockerignore`, `railway.json`, `.env.example`, `mvnw` (ver «Despliegue»).

### Pista B (ventas, reportes, notificador)

- `sale/SaleInput`: `record Line(long productId, long quantity)`; `record SaleInput(String paymentMethod, List<Line>
  items)` + `static SaleInput from(ObjectNode)` (V-venta) + `SortedMap<Long,Long> aggregated()` (`TreeMap`, suma).
- `sale/SaleRecords` (records con componentes snake_case, Jackson los serializa así): `LowStockItem(int id, String
  name, int stock, int min_stock)`, `SaleCreated(int sale_id, long total, String created_at, List<LowStockItem>
  low_stock)`, `SaleItemOut(int product_id, String product_name, int quantity, int unit_price, int subtotal)`,
  `SaleOut(int id, String created_at, int total, String payment_method, List<SaleItemOut> items)`, y los internos
  `SoldLine(int productId, String name, int quantity, int unitPrice, long subtotal)` y `SaleResult(int saleId, long
  total, OffsetDateTime createdAt, String paymentMethod, List<SoldLine> lines, List<LowStockItem> lowStock)`.
- `sale/SaleRepository` (`NamedParameterJdbcTemplate`), SQL literal:
  ```sql
  -- findStates(ids)
  SELECT id, name, stock, active FROM products WHERE id IN (:ids)
  -- decrementStock(id, q): lista vacía = 0 filas
  UPDATE products SET stock = stock - :q
  WHERE id = :id AND active AND stock >= :q
  RETURNING id, name, price, stock, min_stock
  -- findCurrent(id)
  SELECT name, stock, active FROM products WHERE id = :id
  -- insertSale
  INSERT INTO sales (created_at, total, payment_method) VALUES (:created_at, :total, :payment_method) RETURNING id
  -- insertItem
  INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, subtotal)
  VALUES (:sale_id, :product_id, :quantity, :unit_price, :subtotal)
  -- listBetween(start, end)
  SELECT s.id, s.created_at, s.total, s.payment_method, si.product_id, p.name AS product_name,
         si.quantity, si.unit_price, si.subtotal
  FROM sales s JOIN sale_items si ON si.sale_id = s.id JOIN products p ON p.id = si.product_id
  WHERE s.created_at >= :start AND s.created_at < :end
  ORDER BY s.created_at, s.id, si.id
  ```
  `:q` e ids como `long`; `:created_at`, `:start`, `:end` como `OffsetDateTime`; leer con
  `rs.getObject("created_at", OffsetDateTime.class)`. `listBetween` agrupa filas consecutivas por `s.id` en `SaleOut`
  conservando el orden.
- `sale/SaleService`: constructor `(SaleRepository, Dates, PlatformTransactionManager, Notifier)`; campo
  `TransactionTemplate tx = new TransactionTemplate(txManager)`. `SaleResult create(SaleInput in)`:
  `SaleResult r = tx.execute(status -> doCreate(in));` (las `ApiException` dentro revierten todo) y **después**
  `notifier.saleConfirmed(r)`; devuelve `r`. `doCreate` sigue «Venta — algoritmo exacto». `List<SaleOut>
  list(String from, String to)` con `dates.resolveRange` y `Dates.bounds`.
- `sale/SaleController` `@RequestMapping("/api/sales")`: `@PostMapping` (cuerpo `byte[]`) → 201
  `SaleCreated(r.saleId(), r.total(), Dates.toBogotaIso(r.createdAt()), r.lowStock())`; `@GetMapping` con
  `@RequestParam(name="from", required=false)` y `@RequestParam(name="to", required=false)`.
- `report/ReportRecords`: `@JsonPropertyOrder({"efectivo","tarjeta","transferencia"}) ByPayment(long efectivo, long
  tarjeta, long transferencia)`, `Summary(String date, long total, long sales_count, int low_stock_count, ByPayment
  by_payment)`, `TopProduct(String name, long units, long revenue)`, `LowStockRow(int id, String name, int stock, int
  min_stock)`.
- `report/ReportRepository` SQL literal:
  ```sql
  -- totalsByPayment(start, end)
  SELECT payment_method, SUM(total) AS total, COUNT(*) AS count
  FROM sales WHERE created_at >= :start AND created_at < :end GROUP BY payment_method
  -- topProducts(start, end, limit)
  SELECT p.name, SUM(si.quantity) AS units, SUM(si.subtotal) AS revenue
  FROM sale_items si JOIN sales s ON si.sale_id = s.id JOIN products p ON si.product_id = p.id
  WHERE s.created_at >= :start AND s.created_at < :end
  GROUP BY p.id, p.name
  ORDER BY units DESC, revenue DESC, p.name ASC
  LIMIT :limit
  -- lowStock()
  SELECT id, name, stock, min_stock FROM products WHERE active AND stock <= min_stock ORDER BY id
  ```
- `report/ReportService`: `Summary today()`; `Map<String,Object> dailySummaryData()` (`LinkedHashMap` con `date`,
  `total`, `sales_count`, `low_stock` = lista de `{name, stock, min_stock}`); `List<TopProduct> top(String from,
  String to, String limit)` — **primero** `limit` (ausente → 5; `JsonInput.laxInt`; null → `invalid("límite", "debe
  ser un número entero")`; `< 1`/`> 50`), **después** `dates.resolveRange`.
- `report/ReportController`: `@GetMapping("/api/summary/today")`, `@GetMapping("/api/reports/top-products")` con
  `from`, `to`, `limit` como `String` opcionales.
- `notification/Notifier` `@Component`: constructor `(AppProperties, JsonMapper)`; `HttpClient` con
  `version(HTTP_1_1)` y `connectTimeout(5 s)`; `ExecutorService executor = Executors.newSingleThreadExecutor()` y
  `@PreDestroy` que lo apaga. `public void send(String type, Object data)` (síncrono, nunca lanza; reglas de «Aviso al
  Worker»; `HttpRequest` con `.timeout(5 s)`, `BodyPublishers.ofString(json, UTF_8)`); `public void
  sendAsync(String type, Object data)` → `executor.submit(() -> send(type, data))`; `public void
  saleConfirmed(SaleResult r)` → una sola tarea que envía `sale` y luego, si `lowStock` no está vacía, `low_stock`.
  `data` como `LinkedHashMap` con las claves exactas del inventario.
- `notification/NotificationController`: `@PostMapping("/api/notifications/daily-summary")` → calcula
  `reportService.dailySummaryData()` en la petición, `notifier.sendAsync("daily_summary", data)` y responde 202
  `Map.of("detail", "Resumen aceptado para envío")`.

## Despliegue (preparado, no ejecutado)

**`backend/Dockerfile`** (literal):
```dockerfile
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /src
COPY pom.xml .
COPY src ./src
RUN mvn -B -q -DskipTests package

FROM eclipse-temurin:21-jre
WORKDIR /app
COPY --from=build /src/target/pos-backend.jar app.jar
CMD ["java", "-XX:MaxRAMPercentage=75", "-jar", "/app/app.jar"]
```
**`backend/.dockerignore`**: `target/`, `target-b/`, `.env`, `.mvn/wrapper/*.jar`, `*.iml`, `.idea/`.
**`backend/railway.json`** (literal):
```json
{
  "$schema": "https://railway.com/railway.schema.json",
  "build": { "builder": "DOCKERFILE", "dockerfilePath": "Dockerfile" },
  "deploy": { "healthcheckPath": "/health", "restartPolicyType": "ON_FAILURE" }
}
```
**`backend/.env.example`**: el mismo de hoy (`DATABASE_URL`, `API_KEY`, `NOTIFIER_URL`, `WEBHOOK_SECRET`,
`CORS_ORIGINS`, `TEST_DATABASE_URL`) más un comentario «Spring lo lee desde backend/ con spring.config.import; las
variables del sistema ganan». Sin valores reales.
**Raíz `.gitignore`**: añadir `target/` y `target-b/` (sección `# Java`).

### Cambios exactos que el orquestador debe hacer en `docs/despliegue.md` (no los hace esta spec)

1. Línea 14 (pruebas en verde): `backend`: `.venv\Scripts\python.exe -m pytest -q` (270) → `backend`: `mvn -q test`
   (N pruebas, anotar el número) y `contract-tests`: `pytest -q` contra el backend local (anotar el número).
2. Paso 1: el comando `railway up ./backend --path-as-root --service backend` **no cambia**; agregar debajo «Railway
   construye con `backend/Dockerfile` (`railway.json`, `builder: DOCKERFILE`); la primera construcción tarda 3–5 min».
3. Líneas 39–42 (datos de demostración): reemplazar `.venv\Scripts\python.exe seed.py --reset` por
   `mvn -q -DskipTests package ; $env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; java -jar target\pos-backend.jar --seed --reset ; Remove-Item Env:DATABASE_URL`
   (desde `backend/`).
4. Línea 110 (día de la presentación): `seed.py --reset` → `java -jar target\pos-backend.jar --seed --reset`.
5. Requisitos previos: agregar Java 21 (Temurin) y Maven 3.9 (o `mvnw`).
6. Errores típicos (línea 113): agregar «El backend no arranca y el log dice "Falta DATABASE_URL" → revisar la variable
  `DATABASE_URL=${{Postgres.DATABASE_URL}}` del servicio».

También para el orquestador: `README.md` (tabla de componentes línea 15: «Java 21, Spring Boot 4.2, PostgreSQL»;
pruebas línea 45; comandos locales del backend líneas 150–175) y `.claude/agents/arquitecto.md`/`programador.md` (dicen
FastAPI/SQLAlchemy para el backend).

## Pruebas

### Pruebas de contrato de caja negra (`contract-tests/`, pista C)

**Requisitos**: `requirements.txt` = `pytest==9.2.0`, `httpx==0.29.0`, `psycopg[binary]==3.3.9`, `tzdata==2026.6`
(las mismas versiones del backend de referencia; se puede usar su `.venv`). `pytest.ini`: `[pytest]` +
`testpaths = .`.

**Variables** (con estos valores por defecto en `conftest.py`): `BASE_URL=http://localhost:8010`,
`API_KEY=clave-contrato`, `WEBHOOK_SECRET=secreto-contrato`, `NOTIFIER_PORT=8799`,
`CONTRACT_DATABASE_URL=postgresql://postgres:pos@localhost:5432/pos_contract`, `SEED_CMD` y `SEED_CWD` (opcionales).

**`conftest.py`**:
- Guardia (sesión): `CONTRACT_DATABASE_URL` debe tener host `localhost` o `127.0.0.1` y base terminada en `_contract`;
  si no, `pytest.exit`. `GET {BASE_URL}/health` debe responder 200 o `pytest.exit("Backend apagado en BASE_URL")`.
- `fake_notifier` (sesión): `http.server.ThreadingHTTPServer(("127.0.0.1", NOTIFIER_PORT), Handler)` en un hilo;
  guarda `{"headers": dict, "json": cuerpo}` de cada POST en una lista; atributo `delay` (0 por defecto) que el
  manejador duerme antes de responder 202.
- `fresh` (autouse, función): vacía la lista del notificador falso, `delay = 0`, y reinicia la base por SQL:
  `TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE`, inserta los 6 productos y las 9 ventas con la misma
  fórmula del seed (`now = datetime.now(ZoneInfo("America/Bogota"))`, `inicio` = medianoche de hoy, venta `i` en
  `(inicio + (now - inicio) * i / 10).replace(microsecond=0)`), precios y totales de la tabla.
- `api` (cliente `httpx.Client(base_url=BASE_URL, headers={"X-API-Key": API_KEY}, timeout=10)`), `anon` (sin clave),
  `snapshot()` (conteo de `sales`, `sale_items` y stock por id leídos por SQL), `today()` (fecha de Bogotá ISO),
  `wait_events(n, timeout=8)` (sondea la lista cada 0,1 s).

**Casos** (todos con las cifras del inventario; ninguno congela la hora):
- `test_health_auth_cors.py`: R1 sin clave; las 10 rutas protegidas sin clave y con `otra`, `CLAVE-DE-PRUEBA` →
  401 + mensaje exacto; sin clave + precio 0 → 401; sin clave + carrito vacío → 401; sin clave + `limit=0` → 401;
  `DELETE` sin clave no desactiva; R12 (`/api/no-existe`, `/foo` → 404 `Not Found`); R13 (`PATCH /api/products/1`,
  `PUT /api/products` → 405); preflight `OPTIONS /api/products` con `Origin: http://localhost:5173`,
  `Access-Control-Request-Method: GET`, `Access-Control-Request-Headers: x-api-key` → 200 y
  `access-control-allow-origin` = origen; `GET /api/products` sin clave con ese `Origin` → 401 **con**
  `access-control-allow-origin`; preflight con `Origin: http://evil.test` → **sin** esa cabecera (no se mira el código).
- `test_products.py`: los casos HTTP de `referencia/backend-fastapi/tests/test_products.py` y `test_low_stock.py`
  (crear Jugo → id 7; `min_stock` por defecto 5; recorte de espacios; ignora `id`/`active`; stock 0; los 3 nombres
  repetidos y el inactivo; la tabla `INVALID_CREATE` completa; cuerpo `[]`, `'{"name": '`, vacío, `null`, `{} x`,
  `text/plain`; editar precio, propio nombre, nombre de otro, editar inválido (3), 404 inexistente/inactivo, no
  cambia `active`, id `abc` en PUT y DELETE; `PUT /api/products/1.5` con `{}` → 422 de id; desactivar 204 sin cuerpo y
  fila intacta con `active=false`; 404 dos veces; low-stock de datos de prueba, igual al mínimo, stock 0, reponer,
  inactivo, `PUT /api/products/low-stock` → 422 de id). Tipos: `name` 123 y `null` → «debe ser un texto»; `price`
  `true`, `1000.0` y `"5"` → «debe ser un número entero».
- `test_search.py`: los de `test_search.py` de la referencia (catálogo 6 en orden, los 17 términos, vacío y espacios,
  inactivo no aparece).
- `test_sales.py`: los HTTP de `test_sales.py`: P04; P08 (igual salvo `created_at`: regex
  `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-05:00$` y fecha = `today()`); líneas guardadas por SQL; ignora precios del
  cliente; repetidos; stock a 0; igual al mínimo; `low_stock` solo de la venta y por id; P05 y P06 con `snapshot()`
  igual y resumen 86400/9; repetidos que superan; varios insuficientes nombra Papas (ambos órdenes); reintento tras
  409; 404 inexistente, inactivo e inexistente gana a insuficiente; la tabla `INVALIDOS` completa más `items: [1]` →
  «carrito tiene un valor inválido», `payment_method: null`, `product_id: true`, `quantity: 3000000000`; total que
  supera el máximo (PUT Café a stock 1000000 y vender 300000) → 422 y nada cambia; **concurrencia**: dos hilos
  `POST` 3 Galletas a la vez (con `threading.Barrier`) → códigos {201, 409} y stock final 2.
- `test_reports.py`: resumen tras el seed (date = `today()`); tras la demo 98100/10/59800; top limit 1, por defecto,
  limit 10, tras la demo, rango sin ventas (ayer), desde una fecha anterior, `limit` `0`, `-3`, `51`, `abc`, `""` y
  `limit=0&from=x` → mensaje de límite; `limit` `" 5"`, `"+3"`, `"1.0"` → 200; fechas inválidas (`hoy`, `09/12/2026`,
  `2026-13-01`, `2026-02-30`), `from` > `to`, solo `to` = ayer → 422; `GET /api/sales` (ids 1..9, totales, métodos,
  detalle de la venta 1, precio conservado tras cambiar el precio, rango de ayer vacío, fechas por defecto con
  `from` anterior, `to` = hoy, ambos vacíos; nombre tras desactivar).
- `test_notifications.py`: venta demo → exactamente 2 eventos en orden `sale`, `low_stock`, cabecera
  `X-Webhook-Secret` = `WEBHOOK_SECRET`, `data` exacta (el `created_at` del evento = el de la 201); Café → solo `sale`;
  409 y 404 → 0 eventos (esperar 1 s); `POST /api/notifications/daily-summary` → 202 + mensaje y evento
  `daily_summary` con `{date: today(), total: 86400, sales_count: 9, low_stock: [Papas 6/8, Galletas 5/10]}`; tras la
  demo → 98100/10 y Papas 5/8; sin clave → 401 y 0 eventos; **Worker lento**: `delay = 6`, la venta demo responde 201
  en menos de 3 s y el resumen sigue en 98100 (va al final del archivo).
- `test_seed_command.py` (se omite si no hay `SEED_CMD`): ejecuta `SEED_CMD` con `cwd=SEED_CWD`,
  `env = os.environ | {"DATABASE_URL": CONTRACT_DATABASE_URL}`, `shell=True`, `timeout=180`; espera código 0 y
  «Base de datos reiniciada: 6 productos y 9 ventas cargados.» en la salida; luego resumen 86400/9/48100/16100/22200/2,
  6 productos, top Gaseosa 11/27500, 9 ventas con 16 líneas (SQL).

**Cómo se corre** (`contract-tests/README.md`, PowerShell):
```powershell
docker exec pos-db createdb -U postgres pos_contract          # una vez
# Terminal 1 — referencia FastAPI en 8010
cd referencia\backend-fastapi
$env:DATABASE_URL="postgresql://postgres:pos@localhost:5432/pos_contract"; $env:API_KEY="clave-contrato"
$env:NOTIFIER_URL="http://127.0.0.1:8799/"; $env:WEBHOOK_SECRET="secreto-contrato"; $env:CORS_ORIGINS="http://localhost:5173"
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8010
# Terminal 2 — la batería
cd contract-tests
$env:BASE_URL="http://localhost:8010"
$env:SEED_CMD=".venv\Scripts\python.exe seed.py --reset"; $env:SEED_CWD="..\referencia\backend-fastapi"
..\referencia\backend-fastapi\.venv\Scripts\python.exe -m pytest -q
```
Contra Spring: mismas variables en la terminal 1, `cd backend ; mvn -q -DskipTests package ; java -jar
target\pos-backend.jar --server.port=8020`; en la terminal 2 `BASE_URL=http://localhost:8020`,
`SEED_CMD="java -jar target\pos-backend.jar --seed --reset"`, `SEED_CWD="..\backend"`. **Nunca** las dos corridas a
la vez (comparten `pos_contract` y el puerto 8799).

### Pruebas JUnit propias (`mvn test`; pista A en `pos_test`, pista B en `pos_b_test`)

| Clase | Pista | Qué prueba (cifras del inventario, `FIXED_NOW` 2026-12-09 09:15 Bogotá) |
|---|---|---|
| `DatabaseUrlTest` | 0 | `postgresql://postgres:pos@localhost:5432/pos` → `jdbc:postgresql://localhost:5432/pos` + usuario/clave; `postgres://u:p%40x@h/db?sslmode=require` → puerto 5432, clave `p@x`, query conservada; vacía → «Falta DATABASE_URL»; `jdbc:` tal cual. |
| `DatesTest` | 0 | `bounds(9-dic, 9-dic)` = 05:00Z..05:00Z del 10; 19:30 Bogotá cae en el 9; reloj en 2026-12-10T03:00Z → hoy = 9-dic; `toBogotaIso(2026-12-09T14:15:00.123456Z)` = `2026-12-09T09:15:00-05:00`; `parseDay` válidas/ inválidas (`2026-13-01`, `2026-02-30`, `09/12/2026`, `hoy`, `2026-1-5`, `2026-12-09T00:00:00`, `"2026-12-09\n"`, dígitos árabes `٢٠٢٦-١٢-٠٩`); `resolveRange` por defecto, invertido y orden de errores. |
| `JsonInputTest` | 0 | V-cuerpo (5 casos) y cada razón de TEXTO, ENTERO_ESTRICTO y ENTERO_LAXO con su mensaje exacto. |
| `HealthTest` | 0 | `/health` sin clave 200 `{"status":"ok"}`; `/api/no-existe` → 404 `{"detail":"Not Found"}`. |
| `SearchTextTest` | A | `normalize`, `variants` y `matches` con los ejemplos del inventario. |
| `ProductApiTest` | A | Los casos de `test_products.py`, `test_search.py` y `test_low_stock.py` de la referencia. |
| `AuthCorsTest` | A | 401 en las 5 rutas de productos sin clave/clave incorrecta/clave no ASCII/servidor sin clave (`@TestPropertySource(properties="app.api-key=")` en una clase anidada o aparte); preflight 200 con `Access-Control-Allow-Origin`; 401 con esa cabecera. |
| `SeederTest` | A | `reset(FIXED_NOW)` dos veces → 6 productos, ventas 1..9, totales, 16 líneas, horas `00:55:30` y `08:19:30`, stock sin descontar; a las 00:05 → intervalos de 30 s; a las 00:00:30 → 3 s. |
| `SaleApiTest` | B | Los de `test_sales.py` (P04, P08 exacto con `created_at` `2026-12-09T09:15:00-05:00`, P05, P06, repetidos, 404/409/422, total máximo, `low_stock`) + 401 de R7–R11. |
| `SaleConcurrencyTest` | B | Dos hilos con `CountDownLatch` llaman `saleService.create` (3 Galletas) → un resultado y una `ApiException` 409; stock 2; 1 venta. Repetir 5 veces en la misma prueba. |
| `SaleListTest` | B | Los de `test_sales_list.py`, incluida la venta de las 19:30 en el rango del 9 y no en el del 10. |
| `ReportApiTest` | B | Los de `test_summary.py` (incluye bordes del día 23:59:59/00:00:00 → 14000 y 3 ventas, y reloj 2026-12-10T03:00Z → `date` 2026-12-09) y `test_top_products.py` (incluye desempate e inactivos). |
| `NotifierTest` | B | Con `FakeNotifierServer`: envía con `X-Webhook-Secret` y JSON exacto; sin URL o sin secreto no llama; servidor caído (puerto cerrado), 502 y demora de 6 s → no lanza y vuelve en ≤ 6 s; el log no contiene el secreto. |
| `SaleEventsTest` | B | `@DynamicPropertySource` con `app.notifier-url` = `FakeNotifierServer.url()` y `app.webhook-secret`: venta demo → `sale` y `low_stock` exactos y en orden; Café → solo `sale`; 409/404 → nada; notificador caído → 201 y venta guardada. |
| `DailySummaryTest` | B | 202 + mensaje; evento con los datos del seed, tras la demo, sin ventas, después de medianoche (00:05 del 10 → 0/0); sin URL → 202. |

## Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| Dos programadores compilan el mismo árbol | 008-n: `target-b`, bases distintas, compilar tras cada archivo, no tocar archivos ajenos. |
| Mensajes con tildes rotos | Archivos UTF-8 (Maven usa UTF-8 por defecto con el parent); en pruebas `getContentAsString(UTF_8)`. |
| La batería no es fiel a FastAPI | Se valida primero contra la referencia (T030) antes de usarla con Spring. |
| Jackson 3 / Boot 4 cambian nombres | Imports exactos en este plan; si una clase no existe, el programador para y avisa (no inventa). |
| Tiempo | Prioridad: Fase 0 → contrato (pistas A/B) → batería verde → JUnit restantes → Docker. |
