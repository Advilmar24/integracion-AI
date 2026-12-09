# Estado del proyecto

Última actualización: **martes 8 de diciembre de 2026**. Entrega: **miércoles 9**. Tablero de specs en el
[`README.md`](../../../../README.md); guía de despliegue en [`docs/despliegue.md`](../../../../docs/despliegue.md).

## Resumen
- **Hecho:** código y pruebas locales de las specs 001 a 006. Backend 270 passed (PostgreSQL real, base `pos_test`);
  agent 43 passed (modelo falso, sin red ni clave de IA); worker 15/15 (`npm test`) y `tsc --noEmit` limpio;
  frontend `npm run build` y `npm run lint` sin errores. Versiones fijadas en `backend/requirements.txt` y
  `agent/requirements.txt`.
- **Falta:** desplegar todo (nada está desplegado), probar Jarvis con clave de IA real (P11–P13), probar el correo real
  con Resend (P09–P10), P01–P14 en producción y la revisión formal del otro integrante (T001 de 002, 004, 005 y 006).
- **007 (voz):** opcional; no se hará antes de la entrega.
- **008 (backend en Spring Boot):** el enunciado real exige Spring Boot (E1). Rama `008-backend-springboot`; spec,
  plan y tareas redactados por el `arquitecto` el 2026-12-08, **pendientes de aprobación** (T001). Constitution 1.1.0
  propuesta. El FastAPI pasa a `referencia/backend-fastapi/`; contrato HTTP idéntico verificado por `contract-tests/`.

## Cronograma (arranque desde cero el domingo 6 de diciembre de 2026)
| Día | Meta al cierre | Resultado |
|---|---|---|
| Dom 6 | Repositorio, agentes, constitution y spec 001; esqueleto en local | ✅ |
| Lun 7 | 001 desplegada; 002–004; 005 correos | Specs 002–007 redactadas; despliegue no hecho (sin cuentas) |
| Mar 8 | 006 Jarvis; P01–P14; README; ensayos | ✅ Código 002–006 en local; ⬜ despliegue, ensayos y video |
| Mié 9 | Desplegar si falta, seed, verificar, presentar | — |

## Hecho
- 2026-12-06: equipo de agentes (`.claude/agents/`), skill `pos-jarvis`, `CLAUDE.md` y `AGENTS.md`. uv 0.13 y Spec
  Kit 1.4.9 (corre como módulo de Python 3.12 porque Windows bloquea `specify.exe`; uv en
  `%APPDATA%\Python\Python312\Scripts`, fuera del PATH). Constitution 1.0.0.
- 2026-12-06: spec 001 aprobada; T001–T016 hechas y probadas en local (pos-db con PostgreSQL 17, `/health` del
  backend y del agent, CORS solo para 5173, worker 405/401/400/202, web «En línea»).
  Aviso: detener `wrangler dev` desde un proceso en segundo plano deja `workerd` huérfanos en el puerto 8787.
- 2026-12-07: repositorio `Advilmar24/integracion-AI`; el `arquitecto` redactó las specs 002 a 007.
- 2026-12-08, Diego (DiegoA-01, PR #1 fusionado): plan, tareas e implementación de 002, 003 y 004 (backend de
  productos, ventas y reportes con pruebas; pantallas Acceso, Inventario, Vender y Jarvis).
- 2026-12-08, rama `005-006-correos-jarvis` (sin commit; lo hace la persona):
  - `arquitecto`: plan y tareas de 005 y 006 (API de `create_agent` verificada instalando langchain 1.5.2); revisión
    del diff sin bloqueantes (correcciones aplicadas: versiones del agente y guía de despliegue).
  - `programador`: 005 Worker (`mail.ts`, `index.ts`, pruebas), 005 backend (`notifier.py`,
    `POST /api/notifications/daily-summary`, eventos tras la venta, 28 pruebas) y `SendSummaryButton`; 006 agent
    (`tools.py`, `prompt.py`, `agent.py`, `POST /chat`, 43 pruebas), `JarvisChat.jsx` y `api/agent.js`; 004 T016
    verificada por API.
  - Orquestador: `worker/test/handler.test.ts` (405/401/400/202/502, llamando al manejador porque Windows bloquea
    `workerd.exe`), guía `docs/despliegue.md` y prueba en navegador a 1280×720: acceso con clave; $86.400 / 9 / 2;
    «Enviar resumen» → «Se pidió el envío del resumen…»; 10 Galletas → «Stock insuficiente: Galletas (disponible 5)»
    con carrito intacto; venta demo → «Venta 10 registrada», $11.700, «Quedaron en stock bajo: Papas 45 g (5)», stock
    22/5/37; $98.100 / 10; Inventario Papas y Galletas «Bajo»; backend apagado → «No se pudo conectar…» +
    «Reintentar» que recupera; F5 mantiene la sesión; chat sin clave de IA → «Jarvis no está disponible por ahora…»
    con «Reintentar» (se corrigió en `JarvisChat.jsx` que la pregunta no se veía junto al error).
  - Probado también (2026-12-08, 2.ª ronda): «Desactivar» por clic y refresco tras 404, clave falsa → acceso, tope de
    300 caracteres, venta con el agente apagado.
  - No probado: proyector real a 5 m, respuestas reales de
    IA (falta `GOOGLE_API_KEY`), correo real (falta cuenta de Resend), `wrangler dev`.

## Siguiente
0. **Spec 008 primero** (hoy, 2026-12-08): la persona aprueba T001; ORQ hace T002; programador 1 Fase 0 → pista A;
   programador 2 pista C (contrato contra FastAPI) → pista B; cierre T031–T036. Luego se despliega con el jar.
1. La persona: commit de esta rama, pull request y que el otro integrante revise (T001 de 002, 004, 005 y 006).
2. Cuentas (Railway, Vercel, Cloudflare, Resend, Google AI Studio), CLI instaladas, `login` y los dos secretos.
3. Desplegar **siguiendo `docs/despliegue.md`** (agente `desplegador`): backend + PostgreSQL → worker → agent →
   frontend; anotar URL y evidencia en esa guía. Cierra 001 T017–T019 y el despliegue de 002–006.
4. Con las claves reales: P09–P10 (correo) y P11–P13 (Jarvis), luego P01–P14 en producción.
5. **Miércoles 9, antes de presentar:** `seed.py --reset` contra producción, abrir las URL de salud 10 minutos antes,
   una pregunta a Jarvis y la bandeja de correo abierta.

## Decisiones (detalle en el `plan.md` de cada spec)
- **002-a…g** (aprobadas 2026-12-08): búsqueda que ignora mayúsculas, tildes y una «s»/«es» final; nombre repetido sin
  distinguir mayúsculas ni tildes → 409; listas por id; `PUT` completo; 422 en español; pruebas en `pos_test`; clave
  con espacios internos → 401.
- **003-a…i** (aprobadas 2026-12-08): 9 ventas del seed repartidas entre las 00:00 de Bogotá y la carga; listado de
  ventas con líneas; `from`/`to` como días de Colombia; más vendidos por unidades, dinero y nombre; 404 antes que 409;
  `created_at` con `-05:00`; `low_stock` de la 201 solo con productos de la venta; truncado con `sale_items`; punto
  de extensión de la 005 después del `commit`.
- **004-a…e** (aprobadas 2026-12-08): clave en `sessionStorage`; buscador en el navegador; `/estado` conserva la
  página de la 001; sin simulaciones.
- **005** (aprobadas por la persona para avanzar el 2026-12-08; falta revisión del otro integrante):
  - 005-a El resumen lista los productos en stock bajo con nombre, stock y mínimo.
  - 005-b `data` de `sale`: `{sale_id, created_at, payment_method, total, items[]}`; el Worker traduce el método.
  - 005-c `data` de `daily_summary`: `{date, total, sales_count, low_stock[]}`, calculado en la petición.
  - 005-d `POST /api/notifications/daily-summary` → 202 aunque el notificador falte o falle.
  - 005-e El backend envía solo con `NOTIFIER_URL` y `WEBHOOK_SECRET`; fallos como WARNING, sin reintentos ni secreto.
  - 005-f Correos en texto plano con textos literales del plan; `formatCOP` propio; 502 si Resend falla.
  - 005-g Pruebas del Worker con `node --test` + `tsc --noEmit` (el `curl` a `wrangler dev` se cambió por
    `handler.test.ts` porque Windows bloquea `workerd.exe`).
  - 005-h `conftest.py` apaga el notificador por defecto.
  - 005-i Botón en `SendSummaryButton.jsx`; `Jarvis.jsx` y `client.js` con líneas fijas para no chocar con la 006.
- **006** (aprobadas por la persona para avanzar el 2026-12-08; falta revisión del otro integrante):
  - 006-a Búsqueda tolerante resuelta por 002-a; `consultar_stock` pasa el nombre tal cual.
  - 006-b `create_agent` con `LLM_MODEL` «proveedor:modelo», creado dentro de cada petición y dentro del `try`.
  - 006-c Cualquier fallo del agente o del modelo → 503 «Jarvis no está disponible por ahora…»; log solo el tipo.
  - 006-d Herramientas: 200 tal cual; 422 → `{"error": ...}` al modelo; otro código o error de red → 503.
  - 006-e Pregunta de 1 a 300 caracteres (tras quitar espacios) o 422; la clave se valida antes (401).
  - 006-f `timeout=10` por llamada al backend, 25 s por pregunta, `recursion_limit` 10; el frontend corta a 30 s.
  - 006-g `tools_used`: nombres de las herramientas usadas, sin repetidos y en orden.
  - 006-h Fecha del prompt: día en español + fecha ISO de America/Bogota, calculada en cada petición.
  - 006-i Prompt de `references/agente.md` más dos líneas (solo consultar; formato `$86.400`).
  - 006-j Parámetros sin `Optional` (texto vacío = no enviar); `consultar_stock` con nombre vacío no llama al backend.
  - 006-k Chat en `JarvisChat.jsx` y `api/agent.js`; en `Jarvis.jsx` solo un `import` y una línea.

- **008** (propuestas por el arquitecto el 2026-12-08, pendientes de la persona; detalle en su `plan.md`):
  - 008-a Spring Boot 4.2.0, Java 21, Maven 3.9.15; webmvc + jdbc + postgresql; sin JPA ni Bean Validation.
  - 008-b `NamedParameterJdbcTemplate` con el SQL del original (UPDATE condicional con RETURNING).
  - 008-c `git mv backend referencia/backend-fastapi`; Spring en `backend/`.
  - 008-d Validación manual sobre `JsonNode` para copiar los 422 de Pydantic (orden y estrictez).
  - 008-e/f `ApiException` + advice; clave en `HandlerInterceptor` (401 antes que 422); CORS con `CorsFilter`.
  - 008-g/h Un solo reloj (`Clock` + `Dates`); notificador con `HttpClient` en un hilo, después del commit, 5 s.
  - 008-i/j `schema.sql` al arrancar; mismas variables; `DATABASE_URL` → JDBC; sin ella no arranca.
  - 008-k/l Seed `java -jar target/pos-backend.jar --seed --reset`; Railway con `Dockerfile` + `railway.json`.
  - 008-m/n `contract-tests/` (caja negra, base `pos_contract`) + JUnit; pista B en `target-b` y `pos_b_test`.
  - 008-o Diferencias aceptadas fuera del contrato consumido (CORS de origen no permitido, id fuera de rango).

## Avisos técnicos
- PostgreSQL local: en este equipo `pos-db` usa el puerto 5433 (el 5432 lo ocupa un PostgreSQL de Windows).
- Verificar el plan gratuito de Railway (3 servicios) y los nombres de modelos antes de desplegar.
