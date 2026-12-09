---
description: "Tareas de la spec 008: backend en Spring Boot con el mismo contrato"
---

# Tasks: Backend en Spring Boot con el mismo contrato

**Input**: `specs/008-backend-springboot/` ([plan.md](./plan.md), [spec.md](./spec.md))

**Tests**: sí. La fuente de verdad es el [inventario del contrato](./plan.md#inventario-del-contrato-http-fuente-de-verdad).
Cada tarea escribe sus pruebas con el código y se marca `[x]` solo si pasan.

**Estado**: Aprobado (T001, aprobada por Advilmar24 el 2026-12-08; falta la revisión de DiegoA-01 en el PR).

## Format: `[ID] [P?] (Pista) Descripción`

- **[P]**: puede ir en paralelo con otra pista (archivos distintos).
- **Pistas**: **0** esqueleto común (un programador, antes de A y B) · **A** productos, búsqueda, seed, despliegue ·
  **B** ventas, reportes, notificador · **C** `contract-tests/` (independiente desde T002) · **USUARIO** /
  **ORQ** (orquestador).

## Orden

```
T001 (USUARIO) → T002 (ORQ) ─┬─ Fase 0: T003…T010 (programador 1) ─┬─ Pista A: T020…T024 (programador 1)
                             │                                      └─ Pista B: T025…T030 (programador 2)
                             └─ Pista C: T011…T019 (programador 3, o el 2 mientras espera la Fase 0)
                                         ↓ (A, B y C terminadas)
                             Final: T031…T038
```
Con dos programadores: el 1 hace Fase 0 y luego A; el 2 hace C mientras tanto y luego B.

## Convenciones para todas las tareas

- Copiar **literalmente** textos, SQL, nombres de campos y cifras del plan (con tildes; archivos en UTF-8). Si algo
  del plan no compila (p. ej. una clase de Boot 4 / Jackson 3 que no existe), **parar y avisar**; no inventar.
- Comandos desde `backend/` (PowerShell). Pista 0 y A: `mvn -q test` (base `pos_test`). Pista B:
  `$env:TEST_DATABASE_URL="postgresql://postgres:pos@localhost:5432/pos_b_test"; mvn -q "-DbuildDir=target-b" test`.
  Para correr solo lo propio: `-Dtest="Sale*Test,Report*Test"` (B) o `-Dtest="Product*Test,..."` (A).
- **No dejar el árbol sin compilar**: escribir cada archivo completo y correr `mvn -q compile` (B con `-DbuildDir=target-b`)
  enseguida. Si falla por un archivo de la otra pista, esperar y reintentar; **nunca** editar archivos de otra pista.
- Reloj: solo `Dates` lee la hora (`Clock` inyectado). Prohibido `now()` de `java.time` fuera de `Dates`,
  `System.currentTimeMillis`, `now()`/`CURRENT_DATE` en SQL.
- SQL siempre con parámetros nombrados (`:id`); nunca concatenar valores.
- No agregar dependencias, rutas, campos ni reglas. No tocar `frontend/`, `agent/`, `worker/` ni
  `referencia/backend-fastapi/` (salvo moverlo en T002).
- Ningún agente hace commit ni push.

---

## Phase 1: Preparación

- [x] T001 (USUARIO) Aprobar spec, plan, decisiones 008-a…o y la enmienda 1.1.0 de la constitution (o pedir cambios).
- [x] T002 (ORQ) Mover la referencia y preparar bases (PowerShell, desde la raíz):
  - Hecho 2026-12-08: `git mv` archivo por archivo (la carpeta `backend/` estaba en uso y no se podía renombrar; queda vacía salvo `.env`). Referencia: 270 passed.
  ```powershell
  git mv backend referencia/backend-fastapi
  Move-Item backend\.venv referencia\backend-fastapi\.venv
  Copy-Item backend\.env referencia\backend-fastapi\.env
  Remove-Item -Recurse -Force backend\.pytest_cache   # backend\ queda solo con .env
  docker exec pos-db createdb -U postgres pos_b_test
  docker exec pos-db createdb -U postgres pos_contract
  ```
  Añadir a `.gitignore` (raíz) la sección `# Java` con `target/` y `target-b/`. Verificar la referencia:
  `cd referencia\backend-fastapi ; .venv\Scripts\python.exe -m pytest -q` → **270 passed** (usar siempre
  `python.exe -m …`: los `.exe` de `Scripts` quedaron con la ruta vieja).

## Phase 2: Fase 0 — esqueleto común (pista 0, bloquea A y B)

- [x] T003 (0) `backend/pom.xml` y `src/main/resources/application.properties` literales del plan;
  `PosBackendApplication` (solo `SpringApplication.run`); wrapper: `mvn -N wrapper:wrapper "-Dmaven=3.9.15"`.
  Verificar: `mvn -q -DskipTests package` crea `target/pos-backend.jar`.
- [x] T004 (0) `config/AppProperties`, `config/DatabaseUrl`, `config/DatabaseConfig`, `config/SchemaInitializer`,
  `resources/schema.sql` (literal) + `DatabaseUrlTest` (sin base).
- [x] T005 (0) `time/Dates` + `DatesTest` (sin base; `Dates` con `Clock.fixed`).
- [x] T006 (0) `web/ApiException`, `web/ApiExceptionHandler`, `web/ApiKeyInterceptor`, `web/HealthController`,
  `config/WebConfig` (Clock, CorsFilter, interceptor).
- [x] T007 (0) `web/JsonInput` + `JsonInputTest` (sin base): todos los mensajes de V-cuerpo, TEXTO, ENTERO_ESTRICTO,
  ENTERO_LAXO del plan.
- [x] T008 (0) `seed/SeedData` (productos, ventas, `insertProducts`, `insertSales`).
- [x] T009 (0) Soporte de pruebas: `src/test/resources/application-test.properties`, `support/MutableClock`,
  `support/TestClockConfig`, `support/ApiTestBase`, `support/FakeNotifierServer`; `HealthTest` (extiende
  `ApiTestBase`).
- [x] T010 (0) Checkpoint: `mvn -q test` verde; `java -jar target\pos-backend.jar` arranca en 8000 con
  `backend/.env`, crea las tablas y `curl.exe -i http://localhost:8000/health` → 200 `{"status":"ok"}`;
  `curl.exe -i http://localhost:8000/api/no-existe` → 404 `{"detail":"Not Found"}`. Avisar «Fase 0 lista».
  - **Fase 0 lista** (2026-12-08): `mvn test` 24 pruebas verdes; `/health` 200, `/api/no-existe` 404, preflight CORS 200. Extra: `JsonInput.strictInt(JsonNode, label, min, exclusive)` (sobrecarga para los campos de `items[i]`, pista B).

## Phase 3: Pista C — pruebas de contrato (independiente desde T002) [P]

- [x] T011 [P] (C) `contract-tests/requirements.txt`, `pytest.ini`, `README.md` (comandos del plan, «Cómo se corre»).
- [x] T012 [P] (C) `contract-tests/conftest.py` (guardias, `fake_notifier`, `fresh`, `api`, `anon`, `snapshot`,
  `today`, `wait_events`) según el plan.
- [x] T013 [P] (C) `test_health_auth_cors.py`.
- [x] T014 [P] (C) `test_products.py` y `test_search.py`.
- [x] T015 [P] (C) `test_sales.py` (incluida la concurrencia con `threading.Barrier`).
- [x] T016 [P] (C) `test_reports.py`.
- [x] T017 [P] (C) `test_notifications.py` (el caso «Worker lento» al final).
- [x] T018 [P] (C) `test_seed_command.py`.
- [x] T019 (C) Correr la batería contra la **referencia FastAPI** en el puerto 8010 (comandos del plan, con
  `SEED_CMD`): **0 failed, 0 skipped**. Si una prueba falla, se corrige la prueba (la referencia es la verdad); si se
  sospecha un error de la referencia, avisar al arquitecto sin tocarla. Anotar el número de pruebas.
  - **T019 hecha** (2026-12-08): 217 pruebas, 0 failed, 0 skipped contra FastAPI (8010) en 146 s. Diferencias plan/referencia (la batería no las fija): `POST /api/products` con cuerpo solo espacios y `application/json` responde «no es un JSON válido», y con `text/plain` no lee el cuerpo.

## Phase 4: Pista A — productos, búsqueda, seed, despliegue (después de T010) [P con B]

- [x] T020 (A) `product/SearchText` + `SearchTextTest`.
- [x] T021 (A) `product/Product`, `ProductInput`, `ProductRepository`, `ProductService`, `ProductController` +
  `ProductApiTest` (casos de `test_products.py`, `test_search.py`, `test_low_stock.py` de la referencia).
- [x] T022 (A) `AuthCorsTest` (401 y CORS sobre rutas de productos).
- [x] T023 (A) `seed/Seeder` + modo `--seed --reset` en `PosBackendApplication.main` + `SeederTest`. Verificar a mano:
  `java -jar target\pos-backend.jar --seed --reset` imprime el mensaje y `GET /api/summary/today` (cuando exista)
  da 86400; `java -jar target\pos-backend.jar --seed` imprime el uso y sale con 2.
- [x] T024 (A) `Dockerfile`, `.dockerignore`, `railway.json`, `.env.example` (literales del plan). Verificar:
  `docker build -t pos-backend .` termina sin errores (desde `backend/`).
  - Hecho 2026-12-08 (pista A): `mvn test` 101 pruebas verdes (pos_test); `AuthCorsNoServerKeyTest` aparte para el servidor sin clave; seed a mano OK (86400/9, 16 líneas; `--seed` solo → uso y código 2); `docker build` OK (imagen `pos-backend`, sin ejecutarla). `mvnw` ya generado en T003. El salto de la verificación `GET /api/summary/today` queda para la pista B.

## Phase 5: Pista B — ventas, reportes, notificador (después de T010) [P con A]

- [x] T025 (B) `notification/Notifier` + `NotifierTest` (con `FakeNotifierServer`).
- [x] T026 (B) `sale/SaleInput`, `sale/SaleRecords`, `sale/SaleRepository`, `sale/SaleService` (venta:
  `TransactionTemplate`, algoritmo exacto del plan, `notifier.saleConfirmed` **después** de `tx.execute`) y
  `SaleController` (`POST`) + `SaleApiTest`.
- [x] T027 (B) `SaleConcurrencyTest`.
- [x] T028 (B) `GET /api/sales` (`listBetween`, `SaleService.list`) + `SaleListTest`.
- [x] T029 (B) `report/ReportRecords`, `ReportRepository`, `ReportService`, `ReportController` + `ReportApiTest`.
- [x] T030 (B) `notification/NotificationController` + `DailySummaryTest` + `SaleEventsTest`.
  - Hecho 2026-12-08 (pista B, retomada): el código y las pruebas de T025–T030 ya existían (commit wip); revisados contra el plan, `mvn test` completo en `pos_test`: 205 pruebas, 0 fallos, 0 errores. Sin desviaciones.

## Phase 6: Cierre

- [x] T031 (A o B) `mvn -q test` completo en `pos_test` (sin `-Dtest`): **0 failures, 0 errors**. Anotar el número.
- [x] T032 (C) Batería contra **Spring** en el puerto 8020 (comandos del plan, con `SEED_CMD` del jar): **0 failed,
  0 skipped**. Si algo falla se corrige **Spring**, nunca la batería (salvo que T019 haya pasado por casualidad;
  avisar al arquitecto).
  - Hecho 2026-12-08 (orquestador): **217 pruebas, 0 failed, 0 skipped** contra Spring (8020), con `SEED_CMD` del jar;
    las mismas 217 que pasaron contra FastAPI en T019. No hubo que corregir la batería.
- [x] T033 (ORQ) Prueba de punta a punta en local: Spring en 8000 con `backend/.env`, `java -jar … --seed --reset`,
  agente y frontend sin cambios → repetir la prueba del 2026-12-08 de `references/estado.md` ($86.400 / 9 / 2, 10
  Galletas → 409 con carrito intacto, venta demo → «Venta 10 registrada», $11.700, Papas (5), $98.100 / 10, «Enviar
  resumen», Inventario «Bajo», backend apagado → «Reintentar»). `git diff --stat main -- frontend agent worker` vacío.
  - Hecho 2026-12-08 (orquestador): Spring en 8000 con el seed del jar; frontend y agente sin cambios. Jarvis
    $86.400 / 9 → venta 10 por $11.700 → $98.100 / 10; las 4 herramientas del agente leen bien de Spring.
- [x] T034 (ORQ) `docker run --rm -p 8030:8000 -e DATABASE_URL=postgresql://postgres:pos@host.docker.internal:5432/pos -e API_KEY=x pos-backend`
  → `curl.exe -i http://localhost:8030/health` 200.
  - Hecho 2026-12-08: `docker build` y `docker run -e PORT=8030 …` → `/health` 200 y `/api/summary/today` con 86400 / 9 contra la base `pos` del equipo (PORT se lee de verdad).
- [x] T035 (ORQ) Aplicar en `docs/despliegue.md`, `README.md` y `.claude/agents/{arquitecto,programador}.md` la lista
  «Cambios exactos» del plan; actualizar `references/estado.md`.
  - Hecho 2026-12-08: `docs/despliegue.md` y `docs/guion-presentacion.md` (orquestador); `README.md`,
    `.claude/agents/{arquitecto,programador}.md`, `references/estado.md`, `PROGRESS.md` y `docs/agentes.md`
    (arquitecto).
- [x] T036 (arquitecto) Revisión del diff (transacción, reloj, CORS, secretos, contrato, cifras).
  - Hecho 2026-12-08 (arquitecto): sin bloqueantes. Corregido: `DatabaseUrl` ya no muestra la contraseña en errores ni acepta host inválido (+3 pruebas; `mvn test` 208), `--seed --seed` muestra el uso (código 2), Dockerfile con `-Dmaven.test.skip=true`; diferencia de T019 documentada en 008-o.
- [ ] T037 (USUARIO) Commit, push y PR de `008-backend-springboot`; revisión del otro integrante.
- [ ] T038 (desplegador, después) Desplegar con `docs/despliegue.md` (mismo `railway up ./backend …`) y seed en
  producción con el jar.

## Si no alcanza el tiempo (en este orden se recorta)

1. Se mantienen siempre: Fase 0, T021, T023, T026, T028, T029, T030 y T032 (contrato completo verde contra Spring).
2. Se pueden posponer: T022 y parte de `ProductApiTest`/`ReportApiTest` (la batería C ya los cubre), T027 (la batería
   C tiene concurrencia), `mvnw` de T003, T034.
3. No se pospone nunca: `SaleApiTest` (P05/P06 con base y rollback), `SaleEventsTest` y los días de Bogotá de
   `DatesTest` (constitution VI).
