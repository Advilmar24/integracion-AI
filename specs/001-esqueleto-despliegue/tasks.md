---
description: "Tareas de la spec 001: esqueleto y despliegue"
---

# Tasks: Esqueleto y despliegue

**Input**: `specs/001-esqueleto-despliegue/` (spec.md, plan.md)

**Tests**: obligatorias para `/health` de backend y agent (principio VI).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: puede ir en paralelo (otra carpeta, sin dependencias)
- **[Story]**: US1 servicios vivos · US2 web · US3 notificador · US4 README y despliegue

## Phase 1: Setup

- [x] T001 Crear `README.md` con descripción del proyecto, requisitos (Python 3.12, uv, Node LTS, Git, Docker) y la
      sección «Ejecutar en local» (se completa en T016)
- [x] T002 Crear `docs/despliegue.md` con la tabla vacía: fecha, componente, comando, URL, resultado

## Phase 2: User Story 1 - Servicios vivos (P1) 🎯 MVP

**Goal**: backend y agente responden `/health` en local.
**Independent Test**: `pytest` en cada carpeta y `GET /health` → `{"status":"ok"}`.

### Tests

- [x] T003 [P] [US1] `backend/tests/test_health.py`: `GET /health` → 200 `{"status":"ok"}` sin encabezados
- [x] T004 [P] [US1] `agent/tests/test_health.py`: `GET /health` → 200 `{"status":"ok"}` sin encabezados

### Implementation

- [x] T005 [P] [US1] Backend: `requirements.txt`, `.python-version`, `.env.example` (`DATABASE_URL`, `API_KEY`,
      `NOTIFIER_URL`, `WEBHOOK_SECRET`, `CORS_ORIGINS`), `railway.json`
- [x] T006 [US1] Backend: `app/config.py`, `app/database.py`, `app/models.py`, carpetas `routers/`, `services/`,
      `repositories/` y `app/main.py` con CORS, lifespan y `/health` (depende de T005)
- [x] T007 [P] [US1] Agent: `requirements.txt` (sin LangChain), `.python-version`, `.env.example` (`BACKEND_URL`,
      `API_KEY`, `LLM_MODEL`, `GOOGLE_API_KEY`, `ANTHROPIC_API_KEY`, `CORS_ORIGINS`), `railway.json`
- [x] T008 [US1] Agent: `app/config.py` y `app/main.py` con CORS y `/health` (depende de T007)
- [x] T009 [US1] Crear `.venv` con `py -3.12 -m venv .venv` en backend y agent, instalar y correr `python -m pytest`

**Checkpoint**: T003 y T004 pasan; backend conecta a `pos-db` en local sin errores.

## Phase 3: User Story 3 - Notificador (P1)

**Goal**: Worker que responde 405 / 401 / 202.
**Independent Test**: `npx wrangler dev` y tres `curl`.

- [x] T010 [P] [US3] `worker/package.json`, `tsconfig.json`, `wrangler.toml` (`name = "notifier"`,
      `main = "src/index.ts"`, `compatibility_date` reciente), `.dev.vars.example`
- [x] T011 [US3] `worker/src/index.ts` según el contrato del plan (depende de T010); verificar con `npx tsc --noEmit`

## Phase 4: User Story 2 - Aplicación web (P1)

**Goal**: pantalla «Mi Tienda POS» con estado de backend y agente.
**Independent Test**: `npm run dev`, abrir http://localhost:5173 con backend y agent arriba → «En línea» en ambos.

- [x] T012 [P] [US2] Crear proyecto Vite + React en `frontend/`, agregar `react-router-dom`, `.env.example`
      (`VITE_API_URL`, `VITE_AGENT_URL`) y `vercel.json` con rewrites
- [x] T013 [US2] `src/api/client.js`, `src/pages/Home.jsx`, `src/App.jsx` con estados cargando / en línea / sin conexión
      y botón «Reintentar» (depende de T012)
- [x] T014 [US2] `npm run build` sin errores

## Phase 5: User Story 4 - Local completo, README y despliegue (P2)

- [x] T015 [US4] Prueba integrada en local: `pos-db`, backend, agent, worker y frontend juntos; la web muestra
      «En línea» en ambos
- [x] T016 [US4] Completar README con los comandos exactos que funcionaron en T015
- [ ] T017 [US4] Desplegar (agente `desplegador`): Postgres + backend en Railway → worker con Wrangler → agent en
      Railway → frontend en Vercel → `CORS_ORIGINS` con la URL web. La persona hace los `login` y escribe los secretos
- [ ] T018 [US4] Verificar las cuatro URL (criterios de la spec) y registrar todo en `docs/despliegue.md` sin claves
- [ ] T019 Revisión final del `arquitecto` (secretos, CORS, contratos) y actualizar `estado.md`

## Dependencies

- T003–T009, T010–T011 y T012–T014 pueden ir en paralelo (backend/agent, worker, frontend).
- T015 necesita las fases 2 a 4. T017 necesita T015 y las cuentas creadas. T018 necesita T017.
