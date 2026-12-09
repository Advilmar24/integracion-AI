---
description: "Tareas de la spec 005: notificaciones por correo"
---

# Tasks: Notificaciones por correo

**Input**: `specs/005-notificaciones-correo/` ([plan.md](./plan.md), [spec.md](./spec.md))

**Tests**: sí. Cada caso, con sus datos y resultado, está en [plan.md «Pruebas»](./plan.md#pruebas-backend-base-pos_test-sin-red-real)
y en «Worker — `worker/test/mail.test.ts`». Una tarea solo se marca `[x]` si sus pruebas pasan.

**Estado**: listo para implementar hoy (2026-12-08). Decisiones 005-a a 005-i aplicadas con la recomendación por
instrucción de la persona; pendientes de revisión del otro integrante (T001, no bloquea).

## Format: `[ID] [P?] [Story] (Responsable) Descripción`

- **[P]**: puede ir en paralelo (carpeta o archivos distintos, sin dependencias pendientes).
- **[US1]…[US5]**: US1 correo de venta · US2 la venta no depende del correo · US3 stock bajo · US4 resumen del día ·
  US5 solo el sistema pide correos.
- **Pistas**: **W** = `worker/` · **B** = `backend/` · **F** = `frontend/`. Las tres pistas van en paralelo entre sí.
- **USUARIO**: exige claves reales, logins o despliegue; ningún agente ve esos valores.

## Convenciones para todas las tareas

- Rama `005-006-correos-jarvis` (ya creada; no cambiar). Sin commits: los hace la persona.
- Textos (asuntos, cuerpos, mensajes, logs): copiar **literalmente** de [plan.md «Contratos de esta spec»](./plan.md#contratos-de-esta-spec),
  con tildes, en UTF-8.
- Backend: desde `backend/` con `.venv\Scripts\Activate.ps1`; `pytest -q` completo al cerrar la pista, **0 skipped,
  0 errors**. Reloj solo con `dates`. No tocar `create_sale`, CORS, lifespan ni el manejador 422.
- Worker: desde `worker/`. Sin dependencias nuevas. No registrar secretos ni `NOTIFY_TO`.
- Frontend: desde `frontend/`. Nada nuevo en `VITE_*`. En `Jarvis.jsx` solo las 2 líneas de [plan.md
  «Coordinación»](./plan.md#coordinación-con-la-006-y-la-004-005-i); no tocar `Inventory.jsx` (004) ni el chat (006).
- No editar `.dev.vars` ni `.env` reales (los maneja la persona); solo los `*.example`.

---

## Phase 1: Setup

- [ ] T001 (A+B, USUARIO) Revisar las decisiones 005-a a 005-i (plan.md «Decisiones») y aprobar la spec
  - Ya aplicadas en `spec.md` y `references/notificaciones.md`. Si el otro integrante cambia alguna, el arquitecto
    ajusta plan y tareas. **No bloquea** T002–T012.

- [x] T002 (programador) Comprobar la base antes de tocar nada
  - `git branch --show-current` → `005-006-correos-jarvis`.
  - `docker start pos-db` ; en `backend/`: `pytest -q` → todo verde (001–003).
  - En `worker/`: `npm run check` → 0 errores. `node --version` ≥ 22.18 (aquí v24.16.0).
  - Si algo no está en verde, **parar** y avisar: la 005 no empieza sobre una base rota.

---

## Phase 2: Pista W — Worker (US1, US3, US4, US5)

- [x] T003 [P] [US1][US3][US4] (W) `worker/src/mail.ts` + `worker/test/mail.test.ts` + script `test`
  - Crear `mail.ts` según plan.md «Worker — `worker/src/mail.ts`» (exporta `Mail`, `formatCOP`, `buildMail`; sin
    `import`, sin `enum`). Textos y validación de plan.md «Correos que arma `buildMail`» y «Validación».
  - `package.json`: agregar `"test": "node --test test/mail.test.ts"` en `scripts`.
  - Pruebas: los 6 grupos de casos de plan.md «Worker — `worker/test/mail.test.ts`».
  - Terminado cuando: `npm test` pasa y `npm run check` da 0 errores.

- [x] T004 [US1][US5] (W) `worker/src/index.ts`: armar y enviar con Resend (después de T003)
  - Código de plan.md «Worker — `worker/src/index.ts`»: conservar `Env`, 405 y 401; `buildMail` → 400; `fetch` a
    Resend con `from: "POS Jarvis <onboarding@resend.dev>"`, `to: [env.NOTIFY_TO]`; 502 `Envío fallido` si no-2xx o
    excepción; 202 sin cuerpo si ok. Quitar el `console.log("Evento recibido")` y el comentario «Spec 005».
  - Terminado cuando: `npm run check` y `npm test` pasan.

- [x] T005 [US5] (W) Verificar el Worker con `wrangler dev` (después de T004) — **Cambio 2026-12-08:** Windows (Control de aplicaciones) bloquea `workerd.exe`, así que `wrangler dev` no arranca en este equipo. Se verificó con `test/handler.test.ts` (`npm test`: 405, 401 ×3, 400 ×2, 202 con la llamada a Resend, 502 ×2; 15/15 con las de `mail.ts`), `tsc --noEmit` y `wrangler deploy --dry-run` (4,83 KiB). La prueba HTTP real queda para producción (T015).
  - Pasos de plan.md «Verificación manual» punto 1: 405, 401, 400 obligatorios; el último `curl` da 202 (clave real)
    o 502 (clave inválida); cualquiera de los dos vale. El secreto se lee de `.dev.vars` sin imprimirlo.
  - Si `.dev.vars` no existe o está vacío, pedir a la persona que lo complete (no inventar valores).
  - Al terminar, cerrar `workerd` por PID (puerto 8787 libre).

- [x] T006 [P] [US5] (W) `worker/.dev.vars.example`: solo comentarios
  - Dejar las 3 variables vacías y agregar una línea de comentario encima de cada una: `WEBHOOK_SECRET` («igual al
    WEBHOOK_SECRET del backend»), `RESEND_API_KEY` («clave de Resend, empieza por re_»), `NOTIFY_TO` («correo de la
    cuenta de Resend: con onboarding@resend.dev solo se entrega a ese correo»).

---

## Phase 3: Pista B — Backend (US1, US2, US3, US4)

- [x] T007 [P] [US2] (B) Servicio `app/services/notifier.py` + fixture autouse + `tests/test_notifier.py`
  - Código de plan.md «Backend — `app/services/notifier.py`» (`send_event`, `sale_event_data`,
    `low_stock_event_data`) con la forma exacta de los eventos de plan.md «`data` por tipo».
  - `tests/conftest.py`: agregar al final la fixture `no_notifier` de plan.md (005-h). No cambiar nada más.
  - `tests/test_notifier.py`: fixture `sent` y los 7 casos de plan.md. Agregar también
    `test_sale_event_data` y `test_low_stock_event_data` construyendo un `SaleResult` a mano con la venta de
    demostración y comparando con los JSON literales del contrato.
  - Terminado cuando: `pytest -q tests/test_notifier.py` pasa y `pytest -q` completo sigue verde.

- [x] T008 [US1][US2][US3] (B) Avisos tras la venta en `app/routers/sales.py` + `tests/test_sale_events.py` (después de T007)
  - Cambio de plan.md «Backend — `app/routers/sales.py`»: parámetro `background_tasks: BackgroundTasks`; las dos
    `add_task` **después** del `try/except`, en lugar del comentario del punto de extensión.
  - `tests/test_sale_events.py`: fixture `sent` (copia de plan.md) y los 6 casos de plan.md (incluye P10
    parametrizado con `ConnectError`, `ReadTimeout` y `RuntimeError`).
  - Terminado cuando: `pytest -q tests/test_sale_events.py tests/test_sales.py` pasa.

- [x] T009 [P] [US4] (B) Ruta `POST /api/notifications/daily-summary` + `tests/test_daily_summary_mail.py` (después de T007; en paralelo con T008)
  - `app/services/reports.py`: agregar `get_daily_summary_data` (plan.md).
  - `app/routers/notifications.py` (N) y `app/main.py` (import + `include_router`), según plan.md.
  - `tests/test_auth.py`: agregar `("POST", "/api/notifications/daily-summary", None)` a `PROTECTED_ROUTES`.
  - `tests/test_daily_summary_mail.py`: fixture `sent` y los 7 casos de plan.md (86.400/9, 98.100/10, sin ventas,
    medianoche, sin URL, notificador caído, 401).
  - Terminado cuando: `pytest -q` completo pasa, 0 skipped, 0 errors.

- [x] T010 [P] (B) `backend/.env.example`: solo comentarios
  - `NOTIFIER_URL=` sigue vacío; comentario: «URL del Worker notificador. Local: http://localhost:8787 (wrangler
    dev). Vacía = los correos solo se anotan en el log».
  - `WEBHOOK_SECRET=` sigue vacío; comentario: «Debe ser idéntico al WEBHOOK_SECRET del Worker».

---

## Phase 4: Pista F — Frontend (US4)

- [x] T011 [P] [US4] (F) `sendDailySummary` + `SendSummaryButton.jsx` + `.module.css`
  - `src/api/client.js`: la línea de plan.md **justo debajo** de `getSummaryToday` (no al final del archivo).
  - `src/components/SendSummaryButton.jsx` y `SendSummaryButton.module.css`: código y CSS de plan.md.
  - Funciona aunque T009 no esté: antes de T009 el botón muestra el error del 404; después, el aviso.

- [x] T012 [US4] (F) Montar el botón en `src/pages/Jarvis.jsx` (después de T011)
  - Solo las 2 líneas de plan.md «Coordinación»: el `import` debajo de `import { formatCOP } from '../format'` y
    `<SendSummaryButton />` en lugar de `{/* Spec 005: botón «Enviar resumen» aquí */}`.
  - Si el programador de la 006 ya cambió `Jarvis.jsx`, leer el archivo actual y hacer igual solo esas 2 líneas.
  - Verificar: `npm run lint` y `npm run build` sin errores. Con backend local (T009 hecho, `NOTIFIER_URL` vacía):
    pulsar → «Enviando...» y botón deshabilitado → aviso `Se pidió el envío del resumen...`; con el backend apagado →
    mensaje de conexión; con clave mala en `sessionStorage` → vuelve al acceso.

---

## Phase 5: Integración, seguridad y despliegue preparado

- [ ] T013 [US1][US2][US3][US4] (USUARIO + programador) Prueba extremo a extremo local con Resend real (después de T005, T009, T012)
  - plan.md «Verificación manual» puntos 2 y 3: dos correos tras la venta de demostración, el resumen con
    $98.100 y 10 ventas, y P10 con el Worker detenido. Revisar spam.

- [x] T014 (programador) Búsqueda de secretos (SC-005)
  - Desde la raíz: `git grep -nE "re_[A-Za-z0-9]{8,}"` y `git grep -n "WEBHOOK_SECRET=."` → sin resultados (el
    segundo puede mostrar solo líneas de documentación con `<secreto>`). `git status --short` no muestra `.env` ni
    `.dev.vars`. En `frontend/dist` (tras `npm run build`): `grep -r "WEBHOOK\|RESEND\|re_" dist` → nada.

- [ ] T015 (desplegador + USUARIO) Desplegar con los comandos de plan.md «Despliegue» (después de T013 y del commit de la persona)
  - No se ejecuta hoy por el programador. Requiere 001 desplegada y los logins hechos.
  - Verificar en producción: 405/401 del Worker, P09 y, si la persona quiere, P10. Anotar en `docs/despliegue.md`.

- [ ] T016 (arquitecto) Cierre de documentos (después de T015)
  - `spec.md` → **Implementación** ✅ con fecha; `references/estado.md` → 005 hecha y desplegada.

---

## Dependencies & Execution Order

- T002 → pistas W, B y F **en paralelo** (carpetas distintas).
- W: T003 → T004 → T005; T006 en cualquier momento.
- B: T007 → (T008 ∥ T009); T010 en cualquier momento. T008 y T009 tocan archivos distintos (`routers/sales.py` vs
  `routers/notifications.py`, `reports.py`, `main.py`, `test_auth.py`) y cada uno su archivo de pruebas.
- F: T011 → T012. No depende de B para programar; su verificación final sí necesita T009.
- T013 necesita T005, T009 y T012. T014 después de T013. T015 → T016.
- Hoy también trabajan: la 006 (`agent/` y el chat de `Jarvis.jsx`) y la 004 (`Inventory.jsx`). La 005 no toca
  `agent/` ni `Inventory.jsx`; en `Jarvis.jsx` y `client.js` solo las líneas indicadas.

## Parallel Example

```text
Tras T002:  W: T003 (mail.ts + test)  |  B: T007 (notifier.py + conftest)  |  F: T011 (SendSummaryButton)  |  T006, T010
Tras T007:  B: T008 (routers/sales.py) | B: T009 (routers/notifications.py)
Tras T003:  W: T004 → T005           |  F: T012 (Jarvis.jsx, 2 líneas)
```

## Implementation Strategy

1. MVP (P09 y P10 en local): T003–T005 (Worker) + T007–T008 (venta) → correo de venta y stock bajo; P10 probado.
2. T009 + T011–T012 → «Enviar resumen».
3. T013–T014 → validación local; la persona hace commit.
4. T015–T016 → producción. La spec termina cuando P09/P10 pasan desplegadas.
