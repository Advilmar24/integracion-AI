# PROGRESS — POS con Jarvis

Dónde mirar el detalle:

- **Estado, decisiones y siguiente paso:**
  [`.claude/skills/pos-jarvis/references/estado.md`](.claude/skills/pos-jarvis/references/estado.md)
- **Tablero de specs y lista Hecho / Falta:** [`README.md`](README.md#hoja-de-ruta-las-specs)
- **Guía de despliegue paso a paso:** [`docs/despliegue.md`](docs/despliegue.md)
- **Qué hizo cada agente:** [`docs/agentes.md`](docs/agentes.md)

## Estado al 2026-12-09 (día de entrega)

Todo funciona en local con Docker (`docker compose up -d`, proyecto `pos-jarvis`). **Nada desplegado todavía** y
**nada de lo de hoy tiene commit** (unos 38 archivos cambiados).

### Hecho
- **Specs 001 a 006 y 008:** código y pruebas locales listos. Backend en **Spring Boot 4.2 / Java 21**; el FastAPI
  quedó como referencia en `referencia/backend-fastapi/`.
- **Docker Compose** para levantar base, backend, agente y frontend (nginx en 5173) en local, con servicio `seed`.
- **Rediseño completo del frontend:** Login, Vender, Inventario y Layout. El `Dialog` ahora se monta con
  `createPortal` para no quedar detrás de la página.
- **Pantalla Jarvis inmersiva:** fondo espacial negro con estrellas y nebulosa, y un reactor 3D en canvas
  (`JarvisCore`: malla geodésica, núcleo con resplandor, rayos, 3 cintas orbitales y 2.000 partículas) que reacciona a
  los estados En espera, Escuchando, Consultando datos y Hablando. Resumen del día como franja HUD arriba.
- **Voz (spec 007, excepción aprobada por la persona el 2026-12-09):** solo con el navegador. Se dicta con el micrófono
  (es-CO, envío automático) y Jarvis responde en voz alta con una voz masculina en español. Las cifras se leen en
  pesos con palabras (`frontend/src/speechText.js`). La voz de Gemini se probó y **se quitó por completo** porque
  fallaba y volvía lenta la respuesta.
- **Agente más rápido:** modelo en caché y precalentado al arrancar, plazo de 8 s por llamada al LLM con 1 reintento.
  La primera pregunta pasó de agotar los 25 s a responder en ~2 s. 45 pruebas del agente en verde.

### Decisiones de despliegue (2026-12-09)
- **Railway:** PostgreSQL + `backend` + `agent` (prueba gratuita de $5 / 30 días; alcanza para la entrega).
- **Vercel (Hobby, gratis):** `frontend`, como proyecto nuevo `pos-jarvis`.
- **Sin Cloudflare ni correos:** no se despliega el `worker`. El backend sigue funcionando sin `NOTIFIER_URL`
  (solo deja un aviso en el registro).
- **Por CLI, no conectando el repo desde la web** (regla 8 y requisito E2): `railway up` y `vercel --prod`.

## Siguiente paso: desplegar

0. **Preparar:**
   1. Commit, push y PR con todo lo de hoy; Martin revisa y fusiona.
   2. `git checkout main; git pull`.
   3. Instalar las CLI: `npm i -g @railway/cli vercel`.
   4. `railway login` y `vercel login`. Las sesiones las inicia la persona.
   5. Generar una `API_KEY` nueva para producción y guardarla fuera del chat y del repo.
1. **Railway, base y backend:**
   1. `railway init` (pos-jarvis).
   2. `railway add --database postgres` y `railway add --service backend`.
   3. Variables `DATABASE_URL=${{Postgres.DATABASE_URL}}` y `API_KEY`.
   4. `railway up ./backend --path-as-root --service backend`.
   5. `railway domain --service backend`.
   6. Comprobar que `/health` responde ok.
2. **Datos de prueba** contra la base de Railway, con el servicio `seed` de Docker y `DATABASE_PUBLIC_URL`.
   Repetirlo el día de la presentación, porque las ventas quedan con la fecha de hoy.
3. **Railway, agente:**
   1. `railway add --service agent`.
   2. Variables `BACKEND_URL`, `API_KEY`, `LLM_MODEL=google_genai:gemini-3.1-flash-lite` y `GOOGLE_API_KEY`.
   3. `railway up ./agent --path-as-root --service agent`.
   4. `railway domain --service agent`.
   5. Comprobar `/health`.
4. **Vercel, frontend** (desde `frontend/`):
   1. `vercel link`.
   2. `vercel env add VITE_API_URL production` y `vercel env add VITE_AGENT_URL production`, con las URL de Railway sin
      barra final.
   3. `vercel --prod`.
5. **CORS:** `CORS_ORIGINS=<URL de Vercel>` en `backend` y en `agent`.
6. **Probar en la URL pública:** login, una venta, inventario y «¿Cuánto vendí hoy?» a Jarvis. Luego anotar URLs y
   resultados en `docs/despliegue.md`, sin claves.

Ya hecho para el despliegue sin correos: se quitó el botón «Enviar resumen» de la pantalla Jarvis y
`docs/despliegue.md` ya no tiene el paso de Cloudflare. El código de `worker/` sigue en el repositorio, sin usarse.
