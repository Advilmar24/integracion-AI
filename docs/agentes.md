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
| — | `desplegador` | Spec 001, T017–T018: despliegue por CLI | ⬜ Pendiente (faltan cuentas y `login`) |
| — | `arquitecto` | Spec 001, T019: revisión final | ⬜ Pendiente |

Nota: los tres `programador` del 2026-12-06 se lanzaron con las instrucciones de `programador.md` antes de que Claude
Code registrara los agentes del repositorio, que se cargan al abrir una sesión nueva. Desde el 2026-12-07 se invocan
directamente por su nombre.
