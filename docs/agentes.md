# Equipo de agentes de IA

El proyecto se desarrolla con Claude Code y un equipo de **subagentes definidos en el propio repositorio**. No son una
propuesta: son archivos que Claude Code carga al abrir esta carpeta y que se invocan por su nombre.

## Dónde están

| Archivo | Agente | Modelo | Puede | No puede |
|---|---|---|---|---|
| [`.claude/agents/arquitecto.md`](../.claude/agents/arquitecto.md) | `arquitecto` | Opus | Redactar y revisar `spec.md`, `plan.md`, `tasks.md`; revisar el diff antes del commit | Escribir código de la aplicación |
| [`.claude/agents/programador.md`](../.claude/agents/programador.md) | `programador` | Sonnet | Implementar tareas de una spec aprobada, con sus pruebas | Tomar decisiones de diseño |
| [`.claude/agents/desplegador.md`](../.claude/agents/desplegador.md) | `desplegador` | Sonnet | Desplegar por CLI (Railway, Vercel, Wrangler) y anotar en `docs/despliegue.md` | Escribir o ver claves; hacer los `login` |
| [`.claude/agents/explore.md`](../.claude/agents/explore.md) | `explore` | Haiku | Buscar y leer en el proyecto | Editar o decidir |

Contexto compartido que todos leen:

- [`CLAUDE.md`](../CLAUDE.md) y [`AGENTS.md`](../AGENTS.md): reglas de oro, convenciones y flujo.
- Skill [`pos-jarvis`](../.claude/skills/pos-jarvis/SKILL.md) con 8 referencias (contratos de datos, API, agente,
  correo, pantallas, despliegue, specs y estado), para que ningún agente tenga que leer el PDF del plan.
- Skills de Spec Kit en `.claude/skills/speckit-*` (`/speckit-specify`, `/speckit-plan`, `/speckit-tasks`,
  `/speckit-implement`, etc.).
- [`.claude/settings.json`](../.claude/settings.json): impide leer `node_modules`, `.venv`, `dist` y el PDF.

## Cómo se usan

Desde Claude Code, en la carpeta del repositorio, se piden por su nombre. Por ejemplo:

- «Usa el `arquitecto` para escribir el plan y las tareas de la spec 002».
- «Lanza dos `programador` en paralelo: uno con las tareas de `backend/` y otro con las de `frontend/`».
- «Que el `desplegador` publique la spec 001».

Reglas comunes: ninguno hace commit ni push (eso lo hacen las personas), ninguno escribe claves, y si algo no está en
la spec o el plan, lo preguntan en vez de inventarlo.

## Registro de trabajo

| Fecha | Agente | Tarea | Resultado |
|---|---|---|---|
| 2026-12-06 | `programador` (Sonnet) | Spec 001, T003–T009: `backend/` y `agent/` con `/health`, configuración, conexión a PostgreSQL y pruebas | ✅ Pruebas `1 passed` en cada servicio |
| 2026-12-06 | `programador` (Sonnet) | Spec 001, T010–T011: Worker `notifier` (405 / 401 / 400 / 202) | ✅ `tsc` sin errores y prueba local |
| 2026-12-06 | `programador` (Sonnet) | Spec 001, T012–T014: frontend React «Mi Tienda POS» con estado de los servicios | ✅ `npm run build` sin errores |
| 2026-12-06 | Hilo principal | Spec 001, T015–T016: prueba integrada de los 4 componentes y README | ✅ Todo «En línea» en local |
| 2026-12-07 | `arquitecto` (Opus) | Specs 002 y 003: `spec.md` y checklist; cifras de prueba verificadas contra los datos del plan | ✅ 12 historias, 28 requisitos, 1 duda abierta por spec |
| 2026-12-07 | `arquitecto` (Opus) | Specs 004 y 005: `spec.md` y checklist | ✅ 10 historias, 29 requisitos, 1 duda abierta por spec |
| 2026-12-07 | `arquitecto` (Opus) | Specs 006 y 007: `spec.md` y checklist | ✅ 10 historias, 26 requisitos, 1 duda abierta por spec |
| 2026-12-08 | Diego (DiegoA-01) | Specs 002, 003 y 004: plan, tareas y decisiones 002-a–g, 003-a–i, 004-a–e; backend de productos, ventas y reportes con pruebas; pantallas Acceso, Inventario, Vender y Jarvis | ✅ PR #1 fusionado en `main` |
| 2026-12-08 | `arquitecto` (Opus) | Spec 005: plan y tareas, decisiones 005-a–i | ✅ 16 tareas, contratos de los correos fijados |
| 2026-12-08 | `arquitecto` (Opus) | Spec 006: plan y tareas, decisiones 006-a–k; API de `create_agent` comprobada instalando langchain 1.5.2 | ✅ 13 tareas |
| 2026-12-08 | `programador` (Sonnet) | Spec 005, Worker: `mail.ts`, `index.ts` con Resend y pruebas | ✅ `npm test` y `tsc --noEmit` limpios |
| 2026-12-08 | `programador` (Sonnet) | Spec 005, backend: `notifier.py`, `POST /api/notifications/daily-summary`, eventos `sale` y `low_stock` después del `commit`; botón `SendSummaryButton` | ✅ 28 pruebas nuevas |
| 2026-12-08 | `programador` (Sonnet) | Spec 006: `tools.py`, `prompt.py`, `agent.py`, `POST /chat`; `JarvisChat.jsx` y `api/agent.js` | ✅ 43 pruebas del agente (modelo falso) |
| 2026-12-08 | `programador` (Sonnet) | Spec 004, T016: «Desactivar» comprobado por API | ✅ |
| 2026-12-08 | `arquitecto` (Opus) | Revisión del diff de 005 y 006 (transacciones, zona horaria, CORS, secretos, contratos) | ✅ Sin bloqueantes; correcciones aplicadas (versiones del agente, guía de despliegue) |
| 2026-12-08 | Hilo principal (orquestador) | Prueba en navegador de 004–006 (1280×720), `test/handler.test.ts` del Worker (405/401/400/202/502), corrección de `JarvisChat.jsx` y guía [`despliegue.md`](despliegue.md) | ✅ Backend 270, agente 43, Worker 15/15, frontend `build` y `lint` limpios |
| 2026-12-08 | `arquitecto` (Opus) | Spec 008 (backend en Spring Boot): `spec.md`, `plan.md` con decisiones 008-a–o y el inventario del contrato HTTP, `tasks.md` en tres pistas; enmienda 1.1.0 de la constitution | ✅ 38 tareas; enmienda pendiente de aprobación |
| 2026-12-08 | `programador` (Sonnet) | Spec 008, Fase 0 + pista A: proyecto Spring Boot 4.2 / Java 21, configuración, reloj de Bogotá, errores, clave y CORS; productos, búsqueda, seed por jar, `Dockerfile` y `railway.json` | ✅ `mvn test` verde; `docker build` OK |
| 2026-12-08 | `programador` (Sonnet) | Spec 008, pista B: ventas en una transacción, listado, reportes, notificador después del commit y resumen diario | ✅ `mvn test` 205 en verde |
| 2026-12-08 | `programador` (Sonnet) | Spec 008, pista C: batería de contrato de caja negra `contract-tests/` contra la referencia FastAPI | ✅ 217/217, 0 omitidas |
| 2026-12-08 | Hilo principal (orquestador) | Spec 008: mover el FastAPI a `referencia/backend-fastapi/`, contrato contra Spring, prueba de punta a punta con frontend y agente sin cambios, [`despliegue.md`](despliegue.md) y [`guion-presentacion.md`](guion-presentacion.md) | ✅ 217/217 contra Spring; $86.400 / 9 → venta 10 $11.700 → $98.100 / 10; 4 herramientas de Jarvis OK |
| 2026-12-08 | `arquitecto` (Opus) | Spec 008, T035: README, agentes, `estado.md`, `PROGRESS.md` y este registro | ✅ |
| — | `arquitecto` | Spec 008, T036: revisión del diff de Spring Boot | ⬜ Pendiente |
| — | `desplegador` | Despliegue de 001 a 006 y 008 por CLI siguiendo [`despliegue.md`](despliegue.md) | ⬜ Pendiente (faltan cuentas y `login`) |
| — | `arquitecto` | Spec 001, T019 y cierre de 002–006: revisión final en producción | ⬜ Pendiente |

Nota: los tres `programador` del 2026-12-06 se lanzaron con las instrucciones de `programador.md` antes de que Claude
Code registrara los agentes del repositorio, que se cargan al abrir una sesión nueva. Desde el 2026-12-07 se invocan
directamente por su nombre.
