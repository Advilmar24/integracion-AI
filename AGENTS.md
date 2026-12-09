# AGENTS.md

POS con Jarvis: punto de venta con inventario, agente de IA (Jarvis) y notificaciones por correo. Cuatro componentes
desplegados: `frontend` (Vercel), `backend` y `agent` (Railway, con PostgreSQL) y `worker` (Cloudflare).

## Equipo de agentes (`.claude/agents/`)
| Agente | Modelo | Para qué |
|---|---|---|
| `arquitecto` | Opus | Escribe y revisa spec, plan y tareas; decide entre caminos; revisa el diff antes del commit. No programa. |
| `programador` | Sonnet | Implementa las tareas de una spec aprobada, con sus pruebas. No decide diseño. |
| `desplegador` | Sonnet | Despliega por CLI (Railway, Vercel, Wrangler), configura variables y anota en `docs/despliegue.md`. |
| `explore` | Haiku | Lee y busca en el proyecto; responde corto con ruta y línea. Solo lee. |

Reparto sugerido: el hilo principal coordina; `arquitecto` deja listos `plan.md` y `tasks.md`; `programador` hace una
tarea a la vez (pueden ir dos en paralelo si tocan carpetas distintas, por ejemplo `backend/` y `frontend/`);
`desplegador` publica al cerrar cada spec; `arquitecto` revisa el diff al final.

## Flujo de trabajo (SDD con Spec Kit)
1. Sin spec aprobada no se programa. Orden: constitution → specify → clarify → plan → tasks → implement.
2. La spec describe comportamiento; las tecnologías van en el plan.
3. Una tarea a la vez, con sus pruebas; marcarla `[x]` en `tasks.md` solo si pasan.
4. Si cambia el comportamiento, primero se actualiza la spec.
5. Una spec termina cuando sus criterios de aceptación pasan **en el entorno desplegado**.
6. Una rama por spec (`001-esqueleto`, `002-productos`...). La persona hace commit, push y PR; el otro integrante revisa.

## Comandos (PowerShell)
- Base local: `docker run --name pos-db -e POSTGRES_PASSWORD=pos -e POSTGRES_DB=pos -p 5432:5432 -d postgres`
- Backend (Spring Boot, lee `backend/.env`): `cd backend ; mvn -q -DskipTests package ; java -jar target\pos-backend.jar`
  (puerto 8000) · Pruebas: `mvn -q test` (base `pos_test`)
- Datos: `cd backend ; java -jar target\pos-backend.jar --seed --reset`
- Contrato HTTP (caja negra, spec 008): `contract-tests/README.md`; referencia FastAPI en `referencia/backend-fastapi/`
- Agente: `cd agent ; .venv\Scripts\Activate.ps1 ; uvicorn app.main:app --reload --port 8001` · Pruebas: `pytest`
- Worker: `cd worker ; npx wrangler dev` (secretos locales en `.dev.vars`)
- Frontend: `cd frontend ; npm run dev` (http://localhost:5173)

## Reglas
- No agregar dependencias fuera de las del plan sin preguntar.
- Pruebas obligatorias para la venta transaccional y para las herramientas del agente.
- Nunca escribir claves en el repositorio, en una spec ni en `docs/despliegue.md`.
- Verificar en la documentación oficial versiones, comandos de CLI y nombres de modelos antes de usarlos.
