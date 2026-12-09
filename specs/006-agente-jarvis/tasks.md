---
description: "Tareas de la spec 006: agente Jarvis"
---

# Tasks: Agente Jarvis

**Input**: `specs/006-agente-jarvis/` ([plan.md](./plan.md), [spec.md](./spec.md))

**Tests**: sí (principio VI). Los casos exactos están en `plan.md`, sección «Pruebas automáticas».
Corren **sin red ni clave de IA**. Una tarea solo se marca `[x]` si sus pruebas pasan.

**Estado**: Borrador con las decisiones 006-b a 006-k recomendadas (la persona pidió avanzar hoy con ellas).

## Format: `[ID] [P?] [Story] (Responsable) Descripción`

- **[P]**: puede ir en paralelo. **Dos pistas independientes**: AGENTE (`agent/`, T002–T006) y FRONTEND
  (`frontend/`, T007–T009). Dentro de cada pista las tareas van en orden.
- **[US1]…[US7]**: historias de la spec. **USUARIO**: exige claves reales, logins o despliegue; ningún agente la ejecuta.

## Convenciones

- Agente: comandos desde `agent/` con `.venv\Scripts\Activate.ps1`. Pruebas: `pytest -q`; terminado = todas pasan
  (incluida `test_health.py`), 0 skipped, 0 errors.
- Mensajes, docstrings de herramientas y prompt: **copiar literalmente** de `plan.md` (con tildes, UTF-8).
- Nunca poner claves en código, pruebas, `.env.example` ni `VITE_*`. No leer ni imprimir `agent/.env`.
- No tocar `backend/`, `worker/`, `frontend/src/api/client.js` ni la parte de la 005 en `Jarvis.jsx`. No hacer commit.

## Phase 1: Setup

- [ ] T001 (A+B, USUARIO) Aprobar spec, plan, tareas y decisiones 006-b a 006-k en `specs/006-agente-jarvis/`.

- [x] T002 [P: pista AGENTE] (A) Dependencias y ejemplo de entorno en `agent/`
  - `python -m pip install "langchain>=1" langchain-anthropic langchain-google-genai` en `agent/.venv`.
  - Agregar a `agent/requirements.txt` las tres con `==` y la versión que quedó instalada
    (`python -m pip show langchain langchain-anthropic langchain-google-genai`); hoy: 1.5.2, 1.9.0, 4.6.0.
  - `agent/.env.example`: cambios de plan.md («`agent/requirements.txt` y `.env.example`»).
  - Comprobar: `python -c "from langchain.agents import create_agent; print('ok')"` y `pytest -q` (health pasa).

## Phase 2: Servicio del agente (pista AGENTE, en orden)

- [x] T003 [US1–US4] (A) Herramientas: `agent/app/tools.py`, `agent/tests/conftest.py`, `agent/tests/test_tools.py`
  - Código exacto en plan.md «`agent/app/tools.py`»: `TIMEOUT_S = 10`, `_transport`, `BackendUnavailable`,
    `api_get` (solo GET, `X-API-Key`, 200 → JSON tal cual, 422 → `{"error": detail}`, otro código o
    `httpx.HTTPError` → `BackendUnavailable`), las 4 herramientas con sus docstrings y `TOOLS`.
  - `conftest.py` y `test_tools.py`: tabla de plan.md (12 casos).
  - Terminado: `pytest -q tests/test_tools.py` pasa.

- [x] T004 [US4, FR-009] (A) Prompt con la fecha de Bogotá: `agent/app/prompt.py`, `agent/tests/test_prompt.py`
  - `SYSTEM_PROMPT`, `WEEKDAYS`, `today_label(now=None)`, `build_prompt(now=None)` como en plan.md.
  - Terminado: `pytest -q tests/test_prompt.py` pasa (3 casos).

- [x] T005 [US1–US6] (A) Agente y `POST /chat`: `agent/app/security.py`, `agent/app/agent.py`, `agent/app/main.py`,
  `agent/tests/test_chat.py`
  - `security.py`: copia de `backend/app/security.py`.
  - `agent.py`: `TOTAL_TIMEOUT_S = 25`, `RECURSION_LIMIT = 10`, `AgentUnavailable`, `build_model`, `_run`, `ask`
    (agente creado **dentro** de `_run`; `.text` como propiedad; `tools_used` sin repetidos).
  - `main.py`: `ChatIn`/`ChatOut`, manejador 422, `POST /chat` con `require_api_key` y 503; conservar `/health` y CORS.
  - `test_chat.py`: `ToolFake`, `call`, `use_model` y la tabla de plan.md (14 casos).
  - Terminado: `pytest -q` completo pasa.

- [x] T006 (A) Verificación local sin clave de IA contra el backend real
  - Backend local arriba con `python seed.py --reset`; `agent/.env` con `BACKEND_URL=http://localhost:8000` y la misma
    `API_KEY` del backend (la persona la pone; el agente no la lee).
  - Ejecutar los 5 comandos de plan.md «Verificación sin clave contra el backend real» y comparar con las cifras
    esperadas (86400/9; Papas 6 y Galletas 5; Gaseosa 24; Café 12; Gaseosa 11, Agua 6, Chocolatina 5).
  - `uvicorn app.main:app --port 8001` con `LLM_MODEL` sin clave del proveedor y `POST /chat` con la clave → 503 con
    `"Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad."`; sin clave → 401; `""` → 422.

## Phase 3: Chat en el frontend (pista FRONTEND, en paralelo con T002–T006)

- [x] T007 [P: pista FRONTEND] [US1, US6] (A) Petición al agente: `frontend/src/api/agent.js`
  - `askJarvis`, `CHAT_TIMEOUT_MS = 30000`, `JARVIS_UNAVAILABLE` como en plan.md. Importa de `client.js` y
    `session.js`; **no** modifica `client.js`.

- [x] T008 [US1–US6, FR-001, FR-015] (A) Componente: `frontend/src/components/JarvisChat.jsx` y
  `JarvisChat.module.css`
  - Comportamiento de plan.md: campo «Escribe tu pregunta...» con `maxLength={300}`, «Enviar» deshabilitado si vacío o
    pensando, «Pensando...», `ErrorBox` con «Reintentar» que reenvía la última pregunta, y una línea
    `Herramienta: <nombre>` por cada herramienta bajo cada respuesta.

- [x] T009 (A) Montar el chat en `frontend/src/pages/Jarvis.jsx` (coordinado con la 005)
  - Releer el archivo justo antes. Dos `Edit` exactos: el `import JarvisChat from '../components/JarvisChat'` encima de
    `import styles from './Jarvis.module.css'`, y `{/* Spec 006: chat con Jarvis aquí */}` → `<JarvisChat />`.
    No tocar líneas de la 005 (`SendSummaryButton`).
  - `npm run lint` y `npm run build` sin errores.
  - En el navegador (backend 8000, agente 8001 sin clave de IA, `npm run dev`): enviar «¿Cuánto hemos vendido hoy?» →
    «Pensando...» y luego el mensaje de no disponible con «Reintentar»; campo vacío → «Enviar» deshabilitado; no deja
    escribir más de 300 caracteres; con la clave borrada del `sessionStorage` y otra pregunta → vuelve a Acceso.
    Con Jarvis caído (agente detenido) se completa una venta en «Vender» (US6.3). Las tarjetas del resumen y el botón
    de la 005 siguen visibles.
  - Hecho 2026-12-08 (navegador, agente sin clave de IA): la pregunta → mensaje «Jarvis no está disponible por
    ahora…» con «Reintentar»; se corrigió en `JarvisChat.jsx` que la pregunta no se veía junto al error. Tarjetas y
    botón de la 005 visibles. También comprobado: «Enviar» deshabilitado con el campo vacío; al escribir 312
    caracteres el campo se queda en 300; clave cambiada en `sessionStorage` → vuelve al acceso; con el agente detenido
    se registró una venta en «Vender» (US6.3).

## Phase 4: Con clave real, despliegue y producción (USUARIO)

- [ ] T010 (A, USUARIO, con clave real) P11–P13 en local cuando haya `GOOGLE_API_KEY` o `ANTHROPIC_API_KEY`
  - La persona pone la clave en `agent/.env` y reinicia el agente; `python seed.py --reset` en el backend.
  - P11: las 4 preguntas de ejemplo dan $86.400 en 9 ventas (`ventas_del_dia`); Galletas 5 y Papas 45 g 6
    (`productos_con_stock_bajo`); Gaseosa 400 ml 24 y «¿Cuánto café queda?» 12 (`consultar_stock`); Gaseosa 400 ml 11
    y los 3 más vendidos de esta semana 11/6/5 (`productos_mas_vendidos`). Tras la venta de demostración: $98.100 en
    10, Papas 5, Gaseosa 22, Gaseosa 13.
  - P12: 5 preguntas ajenas o imposibles («¿Quién ganó el partido de ayer?», «¿Cuántas cervezas quedan?», «Registra
    una venta de 2 gaseosas», «Sube el precio del café», «¿Cuánto vendimos ayer en total?»): ninguna cifra inventada;
    el inventario no cambia.
  - P13: cambiar solo `LLM_MODEL` y la clave al otro proveedor; las mismas 4 preguntas dan las mismas cifras y
    herramientas. Medir que 9 de 10 respuestas tarden < 8 s (SC-004).

- [ ] T011 (A, USUARIO) Desplegar el agente y el frontend con los comandos de plan.md «Despliegue». Abrir
  `URL_AGENT/health` → `{"status":"ok"}`.

- [ ] T012 (A, USUARIO) Verificar en producción: P11 con `seed.py --reset` contra producción (SC-001), P12 (SC-002),
  venta completa con el agente caído o sin cupo (SC-005), y buscar la clave del modelo y la del backend en el
  repositorio y en el JS publicado (SC-006).

- [ ] T013 [P] (A) Registrar el despliegue en `docs/despliegue.md` (fecha, comando, URL, resultado; sin claves) y
  actualizar el estado de la 006 en README/PROGRESS y `references/estado.md`.

## Dependencias

- T001 antes de todo. Pista AGENTE: T002 → T003 → T004 → T005 → T006. Pista FRONTEND: T007 → T008 → T009.
  Las dos pistas van **en paralelo** (carpetas distintas). T010 necesita T006 y T009 y una clave real. T011 necesita
  T006 y T009. T012 necesita T011. T013 en paralelo con T012.
- Mínimo para cumplir E4 hoy: T002–T009 y T011 (con Gemini); T010 y la mitad de P13 dependen de tener claves.
