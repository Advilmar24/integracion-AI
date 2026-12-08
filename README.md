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

## Hoja de ruta: las specs

El proyecto se construye en 7 specs, en este orden. Cada una tiene su carpeta en `specs/NNN-nombre/` con `spec.md`
(qué debe hacer y cómo se acepta), `plan.md` (cómo se construye) y `tasks.md` (las tareas, marcadas `[x]` al
terminar). El texto completo de cada spec y sus criterios está en
[`.claude/skills/pos-jarvis/references/specs.md`](.claude/skills/pos-jarvis/references/specs.md).

**Leyenda:** ✅ hecho · 🔄 en curso · 📝 especificada, falta aprobar · ⬜ no iniciado · ❌ cancelado

| Spec | Qué hace | Resp. | Depende de | Especificación | Plan y tareas | Código | Desplegada |
|---|---|---|---|---|---|---|---|
| [001 Esqueleto y despliegue](specs/001-esqueleto-despliegue/spec.md) | Los 4 componentes con su ruta de salud, publicados por CLI | A y B | — | ✅ Aprobada | ✅ | ✅ 16/19 tareas | ⬜ |
| [002 Productos e inventario](specs/002-productos-inventario/spec.md) | Clave de acceso, crear, editar, buscar y desactivar productos, stock bajo | A | 001 | 📝 Borrador | ⬜ | ⬜ | ⬜ |
| [003 Ventas](specs/003-ventas/spec.md) | Venta de varios productos en una transacción, descuento de inventario, resumen del día, más vendidos, datos de prueba | A | 002 | 📝 Borrador | ⬜ | ⬜ | ⬜ |
| [004 Pantallas del POS](specs/004-pantallas-pos/spec.md) | Acceso, inventario, vender con carrito y resumen del día | B | 002 y 003 | 📝 Borrador | ⬜ | ⬜ | ⬜ |
| [005 Correos](specs/005-notificaciones-correo/spec.md) | Correo de venta, de stock bajo y resumen del día | B | 003 y 004 | 📝 Borrador | ⬜ | ⬜ | ⬜ |
| [006 Jarvis](specs/006-agente-jarvis/spec.md) | Agente con 4 consultas de solo lectura y pantalla de chat | A | 003 y 004 | 📝 Borrador | ⬜ | ⬜ | ⬜ |
| [007 Voz (opcional)](specs/007-voz/spec.md) | Preguntar a Jarvis hablando y escuchar la respuesta | B | 006 desplegada | 📝 Borrador | ⬜ | ⬜ | ⬜ |

### Qué está hecho y qué falta

**✅ Hecho**
- [x] Equipo de agentes del proyecto y skill `pos-jarvis` (ver [`docs/agentes.md`](docs/agentes.md)).
- [x] Spec Kit instalado y constitution 1.0.0 ratificada.
- [x] Spec 001: spec, plan y tareas aprobados.
- [x] Spec 001: backend y agente con `/health`, conexión a PostgreSQL, CORS y pruebas.
- [x] Spec 001: Worker `notifier` (rechaza métodos y secretos inválidos).
- [x] Spec 001: frontend «Mi Tienda POS» con el estado de los servicios.
- [x] Spec 001: prueba integrada en local de los 4 componentes y README con los comandos.
- [x] Specs 002 a 007 redactadas como borrador.
- [x] Repositorio en GitHub.

**⬜ Falta**
- [ ] Spec 001, T017–T019: desplegar en Railway, Cloudflare y Vercel, verificar las 4 URL públicas y revisión final.
- [ ] Aprobar las specs 002 a 007 (el otro integrante las revisa y se resuelven sus `[NEEDS CLARIFICATION]`).
- [ ] Specs 002 y 003: plan, tareas, código, pruebas P01–P08 y despliegue.
- [ ] Spec 004: plan, tareas, pantallas, prueba P14 y despliegue.
- [ ] Spec 005: plan, tareas, correos, pruebas P09–P10 y despliegue.
- [ ] Spec 006: plan, tareas, Jarvis, pruebas P11–P13 y despliegue.
- [ ] Spec 007 (opcional): solo si 001 a 006 están desplegadas.
- [ ] Dos ensayos completos, video de respaldo y `docs/despliegue.md` con las URL finales.

### Decisiones que debe tomar la pareja antes de aprobar

Cada spec en borrador deja una pregunta marcada `[NEEDS CLARIFICATION]`, con la recomendación del `arquitecto`:

| Spec | Pregunta | Recomendación |
|---|---|---|
| 002 | ¿La búsqueda de productos ignora tildes y plurales («cafe», «gaseosas»)? | Sí: ignorar tildes y mayúsculas y quitar la «s» o «es» final |
| 003 | ¿Cómo reparten los datos de prueba la hora de las 9 ventas para que siempre caigan hoy? | Repartirlas entre las 00:00 de hoy (Colombia) y el momento de la carga |
| 004 | ¿La pantalla impide agregar más unidades que el stock mostrado? | No: que el sistema rechace la venta (así se demuestra P05) |
| 005 | ¿El correo de resumen lista los productos bajos o solo dice cuántos son? | Listarlos con nombre, stock y mínimo |
| 006 | ¿Jarvis encuentra «gaseosas» aunque el producto se llame «Gaseosa 400 ml»? | Sí, resuelto con la búsqueda de la 002 |
| 007 | ¿La pregunta dictada se envía sola o se pulsa «Enviar»? | Pulsar «Enviar», para corregir la transcripción |

Otros puntos detectados al redactar, que se resuelven en el plan de cada spec:
- Los errores 422 deben llegar como texto en español, no como la lista en inglés que da el framework por defecto (002).
- Faltan los campos exactos de los correos `sale` y `daily_summary` (005), y qué devuelve el listado de ventas (003).
- El resumen del día vive en la pantalla «Jarvis»: la 004 pone las tarjetas, la 005 el botón «Enviar resumen» y la
  006 el chat.
- Fecha de la voz (007): el cronograma despliega Jarvis el martes 8, así que la condición «001 a 006 desplegadas el
  lunes 7» la cancela casi seguro. Hay que decidir si basta con que la 006 esté desplegada.

**Entrega: miércoles 9 de diciembre de 2026.** Cronograma y estado al día en
[`.claude/skills/pos-jarvis/references/estado.md`](.claude/skills/pos-jarvis/references/estado.md).

### Requisitos de la entrega

| ID | Requisito | Se cumple con |
|---|---|---|
| E1 | Backend con base de datos y frontend | Specs 001 a 004 |
| E2 | Despliegue total por CLI | Railway CLI, Vercel CLI y Wrangler en cada spec |
| E3 | Función serverless de Cloudflare que envíe correos | Spec 005 |
| E4 | Agente de IA con al menos 2 herramientas que lean el backend | Spec 006 |
| E5 | Desarrollo guiado por especificaciones (SDD) | Carpeta `specs/` y Spec Kit |
| E6 | Trabajo en parejas | Historial de Git de los dos integrantes |

Pruebas de aceptación P01 a P14: en `references/specs.md`, sección «Pruebas».

### Cómo se trabaja una spec

1. **Rama nueva** desde `main` actualizado: `git checkout main`, `git pull`, `git checkout -b 002-productos`.
2. **Especificar:** `/speckit-specify` con el texto de la spec (está en `references/specs.md`). Si quedan dudas,
   `/speckit-clarify`.
3. **Aprobar:** el otro integrante revisa `spec.md`. Sin aprobación no se programa.
4. **Planear y dividir:** `/speckit-plan` y `/speckit-tasks`.
5. **Implementar:** `/speckit-implement`, una tarea a la vez y con sus pruebas.
6. **Desplegar y verificar** los criterios de aceptación en las URL públicas, y anotarlo en `docs/despliegue.md`.
7. **Pull request** a `main`; el otro integrante lo revisa y lo une.

Reglas que no se rompen: el backend calcula totales (nunca el navegador ni la IA), una venta es una sola transacción,
"hoy" se calcula con la hora de Colombia, el agente solo lee por la API y ninguna clave va en el repositorio. Detalle
en [`CLAUDE.md`](CLAUDE.md) y en la [constitution](.specify/memory/constitution.md).

### Agentes de IA del proyecto

El repositorio trae su propio equipo de subagentes de Claude Code. Son archivos reales que Claude Code carga al abrir
la carpeta y se invocan por su nombre:

| Agente | Archivo | Modelo | Rol |
|---|---|---|---|
| `arquitecto` | [`.claude/agents/arquitecto.md`](.claude/agents/arquitecto.md) | Opus | Specs, planes, tareas y revisión del código |
| `programador` | [`.claude/agents/programador.md`](.claude/agents/programador.md) | Sonnet | Implementa tareas aprobadas con sus pruebas |
| `desplegador` | [`.claude/agents/desplegador.md`](.claude/agents/desplegador.md) | Sonnet | Despliegue por CLI y evidencia |
| `explore` | [`.claude/agents/explore.md`](.claude/agents/explore.md) | Haiku | Búsquedas y lecturas rápidas |

Qué hizo cada agente hasta ahora, y cómo usarlos: [`docs/agentes.md`](docs/agentes.md). Reglas del flujo:
[`AGENTS.md`](AGENTS.md).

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
