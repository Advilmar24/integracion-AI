# Implementation Plan: Esqueleto y despliegue

**Branch**: `001-esqueleto-despliegue` | **Date**: 2026-12-06 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-esqueleto-despliegue/spec.md`

## Summary

Crear los cuatro componentes mínimos (backend FastAPI con conexión a PostgreSQL, agente FastAPI, Worker de Cloudflare y
frontend React + Vite), cada uno con su ruta o pantalla de verificación, ejecutables en local y publicados por CLI en
Railway, Cloudflare y Vercel. Es la base que las specs 002 a 006 amplían sin cambiar la estructura.

## Technical Context

**Language/Version**: Python 3.12 (backend y agent); TypeScript (worker); JavaScript con React (frontend), Node 24.

**Primary Dependencies**: backend: fastapi, uvicorn[standard], sqlalchemy>=2, psycopg[binary], httpx, python-dotenv,
tzdata, pytest. agent (solo en esta spec): fastapi, uvicorn[standard], httpx, python-dotenv, tzdata, pytest; LangChain
y los proveedores de modelo se agregan en la spec 006 para que este despliegue sea liviano. worker: wrangler,
typescript, @cloudflare/workers-types. frontend: react, react-dom, react-router-dom, vite.

**Storage**: PostgreSQL (contenedor `pos-db` en local; servicio Postgres en Railway). Sin tablas de negocio todavía.

**Testing**: pytest con el `TestClient` de FastAPI (backend y agent); `npm run build` (frontend); `npx tsc --noEmit`
(worker).

**Target Platform**: Railway (backend, agent, Postgres), Cloudflare Workers (notifier), Vercel (frontend).

**Project Type**: aplicación web con cuatro componentes desplegables.

**Performance Goals**: la pantalla inicial muestra el estado de los servicios en menos de 10 s.

**Constraints**: solo CLI para desplegar; nada de secretos en el repositorio ni en `VITE_*`; plan gratuito de Railway
(3 servicios).

**Scale/Scope**: un administrador; demostración académica.

## Constitution Check

| Principio | Cómo se cumple | Estado |
|---|---|---|
| I. Simplicidad | Solo salud y estructura; sin funcionalidades de negocio | ✅ |
| II. Spec primero | Esta spec y sus tareas | ✅ |
| III. Capas y contratos | Carpetas `routers/`, `services/`, `repositories/` creadas vacías; contrato de `/health` | ✅ |
| IV. Agente solo lee por API | El agente solo tiene `BACKEND_URL`; no recibe `DATABASE_URL` | ✅ |
| V. Secretos fuera | `.env.example` y `.dev.vars.example` sin valores; `.gitignore` ya excluye `.env` y `.dev.vars` | ✅ |
| VI. Pruebas | Pruebas de `/health` en backend y agent | ✅ |
| VII. Desplegar por CLI | Fase final con `desplegador` y `docs/despliegue.md` | ✅ |
| VIII. Español | Textos de pantalla y mensajes del Worker en español | ✅ |

## Contratos de esta spec

```
GET  {backend}/health   → 200 {"status": "ok"}        (sin X-API-Key)
GET  {agent}/health     → 200 {"status": "ok"}        (sin X-API-Key)
GET  {notifier}/        → 405 "Método no permitido"
POST {notifier}/  sin X-Webhook-Secret correcto → 401 "No autorizado"
POST {notifier}/  con secreto correcto → 202 (en 001 solo registra el evento; el correo llega en 005)
```

CORS en backend y agent: `CORS_ORIGINS` (lista separada por comas, por defecto `http://localhost:5173`), métodos
`GET, POST, PUT, DELETE`, encabezados `Content-Type, X-API-Key`.

## Project Structure

### Documentation (this feature)

```text
specs/001-esqueleto-despliegue/
├── spec.md
├── plan.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI, CORS, /health, create_all al arrancar (lifespan)
│   ├── config.py          # Settings desde variables de entorno (load_dotenv)
│   ├── database.py        # engine y SessionLocal; adapta postgresql:// → postgresql+psycopg://
│   ├── models.py          # Base declarativa (sin tablas aún)
│   ├── routers/__init__.py
│   ├── services/__init__.py
│   └── repositories/__init__.py
├── tests/test_health.py
├── requirements.txt
├── railway.json
├── .python-version        # 3.12
└── .env.example

agent/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI, CORS, /health
│   └── config.py
├── tests/test_health.py
├── requirements.txt
├── railway.json
├── .python-version
└── .env.example

worker/
├── src/index.ts           # 405 / 401 / 202 (solo log en 001)
├── wrangler.toml          # name = "notifier"
├── tsconfig.json
├── package.json
└── .dev.vars.example

frontend/
├── src/
│   ├── main.jsx
│   ├── App.jsx            # rutas
│   ├── api/client.js      # fetch con VITE_API_URL / VITE_AGENT_URL
│   └── pages/Home.jsx     # «Mi Tienda POS» + estado de servicios + Reintentar
├── index.html
├── vercel.json            # rewrites a /index.html
├── package.json
└── .env.example

docs/despliegue.md
README.md
```

**Structure Decision**: estructura del plan maestro (sección 8): cuatro carpetas desplegables en la raíz. Las specs
siguientes agregan archivos dentro de estas carpetas sin moverlas.

## Detalles para el programador

- `database.py`: `url = settings.database_url.replace("postgresql://", "postgresql+psycopg://", 1)`;
  `create_engine(url, pool_pre_ping=True)`. Si `DATABASE_URL` falta, el backend arranca igual y lo registra (las
  pruebas de `/health` no necesitan base).
- `main.py` del backend: en el `lifespan`, `Base.metadata.create_all(engine)` dentro de `try/except` que registra el
  error sin tumbar el servicio.
- `/health` no toca la base y no exige clave.
- Frontend: `Home.jsx` llama `GET {VITE_API_URL}/health` y `GET {VITE_AGENT_URL}/health` con timeout de 8 s
  (`AbortController`); muestra «En línea» / «Sin conexión» y un botón «Reintentar». Letra grande para proyector.
- Worker: tipo `Env` con `WEBHOOK_SECRET`, `RESEND_API_KEY`, `NOTIFY_TO`. En 001, con secreto correcto hace
  `console.log` del evento y responde 202.
- `railway.json`: `{ "deploy": { "startCommand": "uvicorn app.main:app --host 0.0.0.0 --port $PORT" } }`.
- No crear `.env` reales ni escribir claves; solo los `.example`.

## Despliegue (fase final, agente `desplegador`)

Pasos 1 a 5 de `.claude/skills/pos-jarvis/references/despliegue.md`, con dos diferencias: en el paso 3 todavía no se
configuran `LLM_MODEL` ni la clave del modelo, y en el paso 5 no se ejecuta `seed.py` (aún no existe). Los `login` y
los secretos los escribe la persona.

## Complexity Tracking

Sin violaciones de la constitution.
