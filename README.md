# POS con Jarvis

Proyecto final German Angarita · Repositorio: [Advilmar24/integracion-AI](https://github.com/Advilmar24/integracion-AI)

Punto de venta web para una tienda: administra productos, registra ventas que descuentan inventario y muestra el
resumen del día. **Jarvis** es un agente de inteligencia artificial que responde en español preguntas sobre ventas y
existencias consultando el backend, y un Worker de Cloudflare envía correos de notificación.

Trabajo del SENA, en parejas, desarrollado con desarrollo guiado por especificaciones (GitHub Spec Kit).

## Componentes

| Carpeta | Qué es | Tecnología | Dónde se publica |
|---|---|---|---|
| `backend/` | API de productos, ventas y reportes | Python 3.12, FastAPI, PostgreSQL | Railway |
| `agent/` | Jarvis, el agente de IA (solo lee datos del backend) | Python 3.12, FastAPI, LangChain | Railway |
| `worker/` | `notifier`, envía los correos | Cloudflare Workers (TypeScript), Resend | Cloudflare |
| `frontend/` | Pantallas de la tienda y chat con Jarvis | React, Vite | Vercel |

Especificaciones en `specs/`, constitution en `.specify/memory/constitution.md` y evidencia de despliegue en
`docs/despliegue.md`.

## Requisitos

- Python 3.12, Node.js LTS (20 o superior), Git y Docker Desktop (para PostgreSQL en local).
- Para desplegar: cuentas en GitHub, Railway, Vercel, Cloudflare y Resend, y una clave de Google AI Studio (o de la
  Consola de Claude).

## Ejecutar en local

Abre una terminal de PowerShell por componente, desde la raíz del repositorio. Cada carpeta tiene un `.env.example`:
cópialo como `.env` (o `.dev.vars` en `worker/`) y completa los valores. Nunca subas esos archivos a Git.

Comandos probados el 2026-12-06 en Windows 11 con PowerShell.

**1. Base de datos (una sola vez; después basta `docker start pos-db`)**

```powershell
docker run --name pos-db -e POSTGRES_PASSWORD=pos -e POSTGRES_DB=pos -p 5432:5432 -d postgres:17
```

**2. Archivos de variables locales (una sola vez)**

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item agent\.env.example agent\.env
Copy-Item frontend\.env.example frontend\.env
Copy-Item worker\.dev.vars.example worker\.dev.vars   # y escribe un WEBHOOK_SECRET de prueba
```

**3. Backend (terminal 1)**: http://localhost:8000/health

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**4. Agente (terminal 2)**: http://localhost:8001/health

```powershell
cd agent
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

**5. Worker de notificaciones (terminal 3)**: http://127.0.0.1:8787

```powershell
cd worker
npm install
npx wrangler dev --port 8787
```

**6. Frontend (terminal 4)**: http://localhost:5173

```powershell
cd frontend
npm install
npm run dev
```

La pantalla «Mi Tienda POS» debe mostrar **En línea** en «Backend» y en «Agente Jarvis».

Notas:
- Se usa `.venv\Scripts\python.exe -m ...` en vez de activar el entorno, porque PowerShell a veces bloquea
  `Activate.ps1` y Windows puede bloquear ejecutables no firmados.
- Para detener el Worker usa `Ctrl+C` en su terminal. Si cierras la terminal sin detenerlo, pueden quedar procesos
  `workerd` ocupando el puerto 8787.

## Despliegue

Solo por línea de comandos (Railway CLI, Vercel CLI y Wrangler). Pasos y evidencia en
[`docs/despliegue.md`](docs/despliegue.md).
