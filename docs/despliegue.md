# Despliegue: paso a paso y evidencia

Todo se publica por línea de comandos (requisito E2). Esta guía junta en un solo orden lo que piden las specs 001 a
006. Lo ejecuta la persona (o el agente `desplegador` acompañándola): **los inicios de sesión y los valores secretos los
escribe siempre la persona**, nunca se pegan en el chat, en Git ni en este archivo.

> Preparado el 2026-12-08: código, pruebas, versiones fijadas y archivos de configuración listos. Nada desplegado aún.

## 0. Antes de empezar (una vez)

| ✔ | Qué | Cómo comprobarlo |
|---|---|---|
| ☐ | Rama con todo el trabajo fusionada en `main` y subida | `git status` limpio, `git log origin/main -1` |
| ☐ | Pruebas en verde en local | `backend` (Spring Boot): `mvn -q test` (208) · `contract-tests`: `pytest -q` contra el backend local · `agent`: `.venv\Scripts\python.exe -m pytest -q` (43) · `worker`: `npm test` (15) y `npm run check` · `frontend`: `npm run build` |
| ☐ | Cuentas creadas: Railway, Vercel, Cloudflare, Resend, Google AI Studio (y Anthropic si hay saldo) | Iniciar sesión en cada web |
| ☐ | Java 21 (Temurin) y Maven 3.9 para compilar el backend y correr el seed | `java -version` · `mvn -v` |
| ☐ | Instalar las CLI (aún no están en este equipo) | `npm i -g @railway/cli vercel` · `cd worker; npm ci` (Wrangler va en el proyecto) |
| ☐ | CLI con sesión: `railway login`, `npx wrangler login` (desde `worker/`), `vercel login` | `railway whoami`, `npx wrangler whoami`, `vercel whoami` |
| ☐ | Generar los dos secretos compartidos y guardarlos en un gestor de contraseñas | `py -c "import secrets;print(secrets.token_urlsafe(32))"` dos veces → **API_KEY** y **WEBHOOK_SECRET** |

Antes de un comando nuevo, revisar su sintaxis con `--help` (las CLI cambian). **En especial Railway:** esta guía usa
`railway variable set K=V --service X`; si `railway variable --help` no lo reconoce, usar la forma
`railway variables --set "K=V" --service X` y corregir aquí la que funcione.

## 1. Railway: proyecto, base y backend

```powershell
railway init                                   # nombre: pos-jarvis
railway add --database postgres
railway add --service backend
railway variable set "DATABASE_URL=`${{Postgres.DATABASE_URL}}" --service backend
railway variable set API_KEY=<API_KEY> WEBHOOK_SECRET=<WEBHOOK_SECRET> --service backend
railway up ./backend --path-as-root --service backend   # Railway construye con backend/Dockerfile (railway.json); la 1.ª vez tarda 3–5 min
railway domain --service backend               # anotar URL_BACKEND
curl.exe -i <URL_BACKEND>/health               # 200 {"status":"ok"}
```
`CORS_ORIGINS` y `NOTIFIER_URL` se ponen en los pasos 3 y 4, cuando existan esas URL.
`TEST_DATABASE_URL` **nunca** va en Railway.

**Datos de demostración** (desde `backend/`; la URL pública de la base no se escribe en ningún lado):
```powershell
mvn -q -DskipTests package
$env:DATABASE_URL = Read-Host "DATABASE_PUBLIC_URL de Railway"
java -jar target\pos-backend.jar --seed --reset
Remove-Item Env:DATABASE_URL
```
Verificar (P01–P03): `curl.exe -i <URL_BACKEND>/api/products` → 401; con `-H "X-API-Key: <API_KEY>"` → 6 productos;
`/api/products/low-stock` → Papas 45 g y Galletas; `/api/summary/today` → `total 86400, sales_count 9,
low_stock_count 2`. **Ojo:** el seed crea las 9 ventas con la fecha de *hoy* en Bogotá; si se carga el día 8, el día 9
las cifras de hoy serán 0. Repetir el seed el día de la presentación (paso 5).

## 2. Worker de correos (Cloudflare)

```powershell
cd worker
npx wrangler deploy                            # la 1.ª vez pide registrar el subdominio workers.dev (interactivo); anotar URL_NOTIFIER (https://notifier.<subdominio>.workers.dev)
npx wrangler secret put WEBHOOK_SECRET         # el MISMO valor del paso 1
npx wrangler secret put RESEND_API_KEY         # re_...
npx wrangler secret put NOTIFY_TO              # el correo de la cuenta de Resend
npx wrangler secret list                       # deben salir los 3 nombres
cd ..
curl.exe -i <URL_NOTIFIER>                     # 405
curl.exe -i -X POST <URL_NOTIFIER>             # 401
railway variable set NOTIFIER_URL=<URL_NOTIFIER> --service backend
```
> En este equipo `wrangler dev` no arranca (Windows bloquea `workerd.exe`); el Worker se probó con `npm test`. Su
> prueba HTTP real es la de arriba, ya publicado. `wrangler deploy` no ejecuta `workerd` en local.

## 3. Agente Jarvis (Railway)

```powershell
railway add --service agent
railway variable set BACKEND_URL=<URL_BACKEND> API_KEY=<API_KEY> --service agent
railway variable set LLM_MODEL=google_genai:gemini-3.1-flash-lite GOOGLE_API_KEY=<clave de AI Studio> --service agent
railway up ./agent --path-as-root --service agent
railway domain --service agent                 # anotar URL_AGENT
curl.exe -i <URL_AGENT>/health                 # 200
```
Respaldo para la presentación (P13):
`railway variable set LLM_MODEL=anthropic:claude-haiku-5-5 ANTHROPIC_API_KEY=<clave> --service agent`.
Comprobar antes en AI Studio / Consola de Anthropic que esos nombres de modelo existen.
`BACKEND_URL` con `https://` y sin barra final.

## 4. Frontend (Vercel)

```powershell
cd frontend
vercel link
vercel env add VITE_API_URL production         # <URL_BACKEND>
vercel env add VITE_AGENT_URL production       # <URL_AGENT>
vercel --prod                                  # anotar URL_WEB
cd ..
railway variable set CORS_ORIGINS=<URL_WEB> --service backend
railway variable set CORS_ORIGINS=<URL_WEB> --service agent
```
Solo URL en `VITE_*`: todo lo que empieza por `VITE_` queda visible en el navegador. Vite fija las variables al
compilar: si cambia una URL, volver a correr `vercel --prod`. `CORS_ORIGINS` sin barra final.

## 5. Verificación final en producción (orden de la demo)

| ✔ | Prueba | Esperado |
|---|---|---|
| ☐ | Abrir `<URL_WEB>`, entrar con `API_KEY` | Pantallas Inventario · Vender · Jarvis |
| ☐ | F5 en `/vender`, `/inventario`, `/jarvis` (P14) | Nunca un 404 de Vercel |
| ☐ | Jarvis | `$86.400`, 9 ventas, 2 en stock bajo |
| ☐ | Vender 10 Galletas (P05) | `Stock insuficiente: Galletas (disponible 5)` |
| ☐ | Venta demo 2 Gaseosa + 1 Papas + 3 Chocolatina, efectivo (P08) | `Venta 10`, `$11.700`; Jarvis pasa a `$98.100` y 10 ventas |
| ☐ | Correos (P09) | Llegan «venta» y «stock bajo» en < 2 min |
| ☐ | Botón «Enviar resumen» | «Se pidió el envío del resumen. Revisa el correo (y la carpeta de spam) en unos minutos.»; llega el resumen con Papas y Galletas |
| ☐ | Chat (P11–P13): «¿Cuánto hemos vendido hoy?», «¿Qué se está agotando?», «¿Cuántas gaseosas quedan?», «¿Cuál es el más vendido?» | Cifras correctas y «Herramienta: …» debajo |
| ☐ | DevTools → Sources: buscar la clave en los `.js` | Sin resultados |
| ☐ | **Miércoles 9, justo antes de presentar:** `java -jar target\pos-backend.jar --seed --reset` en producción (paso 1) | Las cifras $86.400 / «Venta 10» solo valen justo después de este reset |

Si algo falla: `railway logs --service backend` / `--service agent`, `npx wrangler tail` (desde `worker/`).
Errores típicos: el backend no arranca y el log dice «Falta DATABASE_URL» → revisar `DATABASE_URL=${{Postgres.DATABASE_URL}}` del servicio; 500 al listar → la base no estaba lista, `railway redeploy --service backend`; correos que no llegan →
`WEBHOOK_SECRET` distinto entre Railway y el Worker (el Worker responde 401, se ve en los logs del backend); error de
CORS → `CORS_ORIGINS` con barra final o sin `https://`; chat 503 → falta la clave del modelo o `LLM_MODEL` mal escrito.

## URL públicas

| Componente | URL | Verificación |
|---|---|---|
| backend | _pendiente_ | `GET /health` → `{"status":"ok"}` |
| agent | _pendiente_ | `GET /health` → `{"status":"ok"}` |
| notifier | _pendiente_ | `GET` → 405 · `POST` sin secreto → 401 |
| frontend | _pendiente_ | Pantalla «Mi Tienda POS» con los servicios «En línea» |

## Registro

| Fecha | Spec | Componente | Comando | Resultado |
|---|---|---|---|---|
| | | | | |

## Capturas

_Se agregan al verificar cada spec._
