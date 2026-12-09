# Despliegue: paso a paso y evidencia

Todo se publica por línea de comandos (requisito E2): Railway CLI y Vercel CLI, **no** conectando el repositorio desde
la web. Lo ejecuta la persona (o el agente `desplegador` acompañándola): **los inicios de sesión y los valores secretos
los escribe siempre la persona**, nunca se pegan en el chat, en Git ni en este archivo.

> **Decisión del 2026-12-09:** se despliegan solo tres piezas: PostgreSQL, `backend` y `agent` en **Railway**, y
> `frontend` en **Vercel** (Hobby). **No se despliega el Worker de correos (Cloudflare):** no hace falta para la
> entrega. El backend funciona igual sin `NOTIFIER_URL` ni `WEBHOOK_SECRET`; solo deja el aviso «Notificación sin
> enviar» en el registro. Por eso se quitó el botón «Enviar resumen» de la pantalla Jarvis. El código de `worker/` se
> queda en el repositorio.

## 0. Antes de empezar (una vez)

| ✔ | Qué | Cómo comprobarlo |
|---|---|---|
| ☐ | Rama con todo el trabajo fusionada en `main` y subida | `git status` limpio, `git log origin/main -1` |
| ☐ | Pruebas en verde en local | `backend`: `mvn -q test` · `agent`: `.venv\Scripts\python.exe -m pytest -q` (45) · `frontend`: `npm run lint` y `npm run build` |
| ☐ | Cuentas: Railway, Vercel, Google AI Studio | Iniciar sesión en cada web |
| ☐ | Docker Desktop abierto (para cargar los datos de prueba sin instalar Java) | `docker version` |
| ☐ | Instalar las CLI | `npm i -g @railway/cli vercel` |
| ☐ | CLI con sesión: `railway login`, `vercel login` | `railway whoami`, `vercel whoami` |
| ☐ | Generar una **API_KEY de producción** (distinta de la local) y guardarla en un gestor de contraseñas | `py -c "import secrets;print(secrets.token_urlsafe(32))"` |

Antes de un comando nuevo, revisar su sintaxis con `--help` (las CLI cambian). Sintaxis verificada en la documentación
oficial el 2026-12-09: `railway variable set K=V K2=V2 --service X` (la forma `railway variables --set` está obsoleta).
En PowerShell, lo que lleva `${{...}}` va entre **comillas simples** para que no lo interprete.

## 1. Railway: proyecto, base y backend

Desde la carpeta raíz `integracion-AI`:

```powershell
railway init                                   # nombre: pos-jarvis
railway add --database postgres
railway add --service backend
railway variable set 'DATABASE_URL=${{Postgres.DATABASE_URL}}' API_KEY=<API_KEY> --service backend
railway up ./backend --path-as-root --service backend   # construye con backend/Dockerfile (railway.json); la 1.ª vez tarda 3–5 min
railway domain --service backend               # anotar URL_BACKEND
curl.exe -i <URL_BACKEND>/health               # 200 {"status":"ok"}
```
`CORS_ORIGINS` se pone en el paso 4, cuando exista la URL de Vercel. `TEST_DATABASE_URL` **nunca** va en Railway.

## 2. Datos de demostración

En el panel de Railway: Postgres → Variables → copiar `DATABASE_PUBLIC_URL`. La URL no se escribe en ningún archivo.
Desde la raíz del proyecto, con Docker abierto:

```powershell
$env:DB = Read-Host "DATABASE_PUBLIC_URL de Railway"; docker compose run --rm --no-deps -e DATABASE_URL=$env:DB seed; Remove-Item Env:DB
```
Debe decir «Base de datos reiniciada: 6 productos y 9 ventas».

> **Lo que pasó el 2026-12-09:** (1) `DATABASE_PUBLIC_URL` no existe hasta activar Postgres → Settings → Networking →
> **Add Public Access** y luego **Deploy** en la barra «Apply changes». (2) Copiada desde el panel sale la *plantilla*
> `${{PGUSER}}...`; se obtiene el valor real sin verlo con
> `((railway variable list --service Postgres --kv) | Where-Object { $_ -like DATABASE_PUBLIC_URL=* }) -replace ^DATABASE_PUBLIC_URL=, `.
> (3) Si Docker no resuelve nombres, usar `docker run --rm --dns 8.8.8.8 -e DATABASE_URL=$env:DB pos-jarvis-seed java -jar /app/app.jar --seed --reset`. (Alternativa con Java 21 y Maven:
`cd backend; mvn -q -DskipTests package`, poner `$env:DATABASE_URL` igual y `java -jar target\pos-backend.jar --seed --reset`.)

Verificar (P01–P03): `curl.exe -i <URL_BACKEND>/api/products` → 401; con `-H "X-API-Key: <API_KEY>"` → 6 productos;
`/api/products/low-stock` → Papas 45 g y Galletas; `/api/summary/today` → `total 86400, sales_count 9,
low_stock_count 2`. **Ojo:** el seed crea las 9 ventas con la fecha de *hoy* en Bogotá; repetirlo el día de la
presentación (paso 5).

## 3. Agente Jarvis (Railway)

```powershell
railway add --service agent
railway variable set BACKEND_URL=<URL_BACKEND> API_KEY=<API_KEY> --service agent
railway variable set LLM_MODEL=google_genai:gemini-3.1-flash-lite GOOGLE_API_KEY=<clave de AI Studio> --service agent
railway up ./agent --path-as-root --service agent   # Railpack necesita agent/railpack.json (startCommand) porque main.py está en app/
railway domain --service agent                 # anotar URL_AGENT
curl.exe -i <URL_AGENT>/health                 # 200
```
`BACKEND_URL` con `https://` y sin barra final. Respaldo si Gemini falla en la presentación (P13):
`railway variable set LLM_MODEL=anthropic:claude-haiku-5-5 ANTHROPIC_API_KEY=<clave> --service agent`.
Comprobar antes en la consola del proveedor que el nombre del modelo existe.

## 4. Frontend (Vercel) y CORS

```powershell
cd frontend
vercel link                                    # proyecto nuevo: pos-jarvis
vercel env add VITE_API_URL production         # <URL_BACKEND>
vercel env add VITE_AGENT_URL production       # <URL_AGENT>
vercel --prod                                  # anotar URL_WEB
cd ..
railway variable set CORS_ORIGINS=<URL_WEB> --service backend
railway variable set CORS_ORIGINS=<URL_WEB> --service agent
```
Solo URL en `VITE_*`: todo lo que empieza por `VITE_` queda visible en el navegador. Vite fija las variables al
compilar: si cambia una URL, volver a correr `vercel --prod`. `CORS_ORIGINS` con `https://` y sin barra final.
Railway redespliega solo al cambiar variables.

## 5. Verificación final en producción (orden de la demo)

| ✔ | Prueba | Esperado |
|---|---|---|
| ☐ | Abrir `<URL_WEB>`, entrar con la `API_KEY` de producción | Pantallas Inventario · Vender · Jarvis |
| ☐ | F5 en `/vender`, `/inventario`, `/jarvis` (P14) | Nunca un 404 de Vercel |
| ☐ | Jarvis | `$86.400`, 9 ventas, 2 en stock bajo |
| ☐ | Vender 10 Galletas (P05) | `Stock insuficiente: Galletas (disponible 5)` |
| ☐ | Venta demo 2 Gaseosa + 1 Papas + 3 Chocolatina, efectivo (P08) | `Venta 10`, `$11.700`; Jarvis pasa a `$98.100` y 10 ventas |
| ☐ | Chat (P11–P13): «¿Cuánto hemos vendido hoy?», «¿Qué se está agotando?», «¿Cuántas gaseosas quedan?», «¿Cuál es el más vendido?» | Cifras correctas y las herramientas consultadas debajo |
| ☐ | Voz (spec 007): micrófono y «Escuchar» en Chrome o Edge | Dicta, envía solo y lee la respuesta con los pesos en palabras |
| ☐ | DevTools → Sources: buscar la clave en los `.js` | Sin resultados |
| ☐ | **Justo antes de presentar:** repetir el paso 2 (seed) en producción | Las cifras $86.400 / «Venta 10» solo valen justo después de este reset |

Si algo falla: `railway logs --service backend` / `--service agent`.
Errores típicos: el backend no arranca y el log dice «Falta DATABASE_URL» → revisar
`DATABASE_URL=${{Postgres.DATABASE_URL}}` del servicio; 500 al listar → la base no estaba lista,
`railway redeploy --service backend`; error de CORS → `CORS_ORIGINS` con barra final o sin `https://`; chat 503 →
falta la clave del modelo o `LLM_MODEL` mal escrito; «Jarvis no está disponible» de vez en cuando → Gemini saturado
(429/503), reintentar o usar el respaldo del paso 3.

## URL públicas

| Componente | URL | Verificación |
|---|---|---|
| backend | https://backend-production-f7b7c811.up.railway.app | `GET /health` → `{"status":"ok"}` |
| agent | https://agent-production-7a11fda3.up.railway.app | `GET /health` → `{"status":"ok"}` |
| frontend | https://pos-jarvis.vercel.app | Pantalla «Mi Tienda POS» con los servicios «En línea» |

## Registro

| Fecha | Spec | Componente | Comando | Resultado |
|---|---|---|---|---|
| 2026-12-09 | 001–008 | Postgres | `railway init --name pos-jarvis` · `railway add --database postgres` | Online |
| 2026-12-09 | 001–008 | backend | `railway up ./backend --path-as-root --service backend` · `railway domain` | Deploy complete; `/health` 200 |
| 2026-12-09 | 001–008 | Postgres | Seed con la imagen `pos-jarvis-seed` (`docker run --dns 8.8.8.8`) contra `DATABASE_PUBLIC_URL` | 6 productos y 9 ventas cargados |
| 2026-12-09 | 005–006 | agent | `railway up ./agent --path-as-root --service agent` (con `agent/railpack.json`) · `railway domain` | Deploy complete; `/health` 200; `/chat` sin clave 401 |
| 2026-12-09 | 002–007 | frontend | `vercel link` · `vercel env add` ×2 · `vercel --prod` | Ready; `/` y `/jarvis` 200 |
| 2026-12-09 | — | backend, agent | `railway variable set CORS_ORIGINS=https://pos-jarvis.vercel.app` | Preflight 200 con el origen de Vercel; login y Jarvis responden |

## Capturas

_Se agregan al verificar cada spec._
