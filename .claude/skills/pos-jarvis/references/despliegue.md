# Configuración, ejecución local y despliegue por CLI

## Herramientas
Cuentas: GitHub, Railway, Vercel, Cloudflare, Resend, Google AI Studio (y platform.claude.com si se usa Claude).
Local: Java 21 (Temurin) y Maven 3.9 (backend), Python 3.12 y uv (agente), Node.js LTS, Git, Docker (PostgreSQL).

## Variables
| Componente | Variable | Contenido |
|---|---|---|
| backend | `DATABASE_URL` | Conexión a PostgreSQL |
| backend | `API_KEY` | Clave de administrador (larga y aleatoria) |
| backend | `NOTIFIER_URL` | URL del Worker (vacía = solo log) |
| backend | `WEBHOOK_SECRET` | Secreto compartido con el Worker |
| backend | `CORS_ORIGINS` | Orígenes permitidos, separados por coma |
| agent | `BACKEND_URL` | URL del backend, sin barra final |
| agent | `API_KEY` | La misma del backend |
| agent | `LLM_MODEL` | Ver `agente.md` |
| agent | `GOOGLE_API_KEY` / `ANTHROPIC_API_KEY` | Clave del proveedor |
| agent | `CORS_ORIGINS` | Orígenes permitidos |
| worker | `WEBHOOK_SECRET` | El mismo del backend |
| worker | `RESEND_API_KEY` | Clave de Resend |
| worker | `NOTIFY_TO` | Correo de la cuenta de Resend |
| frontend | `VITE_API_URL` | URL del backend |
| frontend | `VITE_AGENT_URL` | URL del agente |

Railway entrega `postgresql://usuario:clave@host:puerto/base`; el backend Spring la convierte a JDBC en `DatabaseUrl`
(spec 008). Spring lee `backend/.env` con `spring.config.import`; las variables del sistema ganan.

## Local (PowerShell, una terminal por componente)
```
docker run --name pos-db -e POSTGRES_PASSWORD=pos -e POSTGRES_DB=pos -p 5432:5432 -d postgres
# backend/.env → DATABASE_URL=postgresql://postgres:pos@localhost:5432/pos
cd backend ; mvn -q -DskipTests package
java -jar target\pos-backend.jar --seed --reset ; java -jar target\pos-backend.jar   # puerto 8000

cd agent ; uv venv --python 3.12 ; .venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001

cd worker ; npm install ; npx wrangler dev        # secretos locales en .dev.vars
cd frontend ; npm install ; npm run dev           # http://localhost:5173
```
Local: `BACKEND_URL=http://localhost:8000` en agent; `VITE_API_URL=http://localhost:8000` y
`VITE_AGENT_URL=http://localhost:8001` en frontend. `load_dotenv()` (agente) y Spring (backend) no pisan variables
ya definidas.

## Despliegue (el orden importa; desde la raíz salvo donde se indique)
**Verificar cada comando con `--help` antes de usarlo: la sintaxis de las CLI cambia entre versiones.**

`agent/railway.json`:
```json
{ "deploy": { "startCommand": "uvicorn app.main:app --host 0.0.0.0 --port $PORT" } }
```
`backend/railway.json` (spec 008; construye con `backend/Dockerfile`, Spring lee `PORT`):
```json
{ "build": { "builder": "DOCKERFILE", "dockerfilePath": "Dockerfile" },
  "deploy": { "healthcheckPath": "/health", "restartPolicyType": "ON_FAILURE" } }
```
```
npm install -g @railway/cli vercel
```
Paso 1. Base de datos y backend
```
railway login
railway init
railway add --database postgres
railway add --service backend
railway variable set 'DATABASE_URL=${{Postgres.DATABASE_URL}}' --service backend
railway variable set API_KEY=<clave> WEBHOOK_SECRET=<secreto> --service backend
railway up ./backend --path-as-root --service backend
railway domain --service backend              # anotar URL_BACKEND
```
Paso 2. Worker
```
cd worker
npx wrangler login
npx wrangler deploy                           # anotar URL_NOTIFIER
npx wrangler secret put WEBHOOK_SECRET
npx wrangler secret put RESEND_API_KEY
npx wrangler secret put NOTIFY_TO
cd ..
railway variable set NOTIFIER_URL=<URL_NOTIFIER> --service backend
```
Paso 3. Agente
```
railway add --service agent
railway variable set BACKEND_URL=<URL_BACKEND> API_KEY=<clave> --service agent
railway variable set LLM_MODEL=google_genai:gemini-3.1-flash-lite GOOGLE_API_KEY=<key> --service agent
railway up ./agent --path-as-root --service agent
railway domain --service agent                # anotar URL_AGENT
```
Paso 4. Frontend
```
cd frontend
vercel login
vercel link
vercel env add VITE_API_URL production        # URL_BACKEND
vercel env add VITE_AGENT_URL production      # URL_AGENT
vercel --prod                                 # anotar URL_WEB
cd ..
```
Paso 5. CORS y datos
```
railway variable set CORS_ORIGINS=<URL_WEB> --service backend
railway variable set CORS_ORIGINS=<URL_WEB> --service agent
# desde backend/, con la DATABASE_PUBLIC_URL del servicio Postgres:
mvn -q -DskipTests package
$env:DATABASE_URL="<DATABASE_PUBLIC_URL>" ; java -jar target\pos-backend.jar --seed --reset ; Remove-Item Env:DATABASE_URL
```
Verificación: `/health` de backend y agent responden ok; la web permite ingresar y vender; llega el correo; Jarvis
responde con las cifras correctas. Registrar comandos, fecha, URL y capturas en `docs/despliegue.md`, sin claves.

## Día de la presentación
- [ ] `java -jar target\pos-backend.jar --seed --reset` contra producción.
- [ ] Abrir las URL de salud para despertar los servicios (10 min antes).
- [ ] Ingresar y probar una pregunta (sin registrar ventas).
- [ ] Abrir la bandeja del correo.
- [ ] Cerrar archivos y pantallas con claves.
- [ ] Tener el video de respaldo.
