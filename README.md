# POS con Jarvis

Proyecto final German Angarita · Repositorio: [Advilmar24/integracion-AI](https://github.com/Advilmar24/integracion-AI)

Punto de venta web para una tienda: administra productos, registra ventas que descuentan inventario y muestra el
resumen del día. **Jarvis** es un agente de inteligencia artificial que responde en español preguntas sobre ventas y
existencias consultando el backend, y un Worker de Cloudflare envía correos de notificación.

Trabajo del SENA, en parejas, desarrollado con desarrollo guiado por especificaciones (GitHub Spec Kit).

## Componentes

| Carpeta | Qué es | Tecnología | Dónde se publica |
|---|---|---|---|
| `backend/` | API de productos, ventas y reportes | Java 21, Spring Boot 4.2, PostgreSQL | Railway (con `backend/Dockerfile`) |
| `agent/` | Jarvis, el agente de IA (solo lee datos del backend) | Python 3.12, FastAPI, LangChain | Railway |
| `worker/` | `notifier`, envía los correos | Cloudflare Workers (TypeScript), Resend | Cloudflare |
| `frontend/` | Pantallas de la tienda y chat con Jarvis | React, Vite | Vercel |
| `contract-tests/` | Pruebas de contrato de caja negra del backend (solo HTTP) | Python, pytest, httpx | No se publica |
| `referencia/backend-fastapi/` | Backend original en FastAPI, solo como referencia del contrato | Python 3.12, FastAPI | No se publica |

```
Navegador (React, Vercel) ──X-API-Key──► Backend (Spring Boot, Railway) ──► PostgreSQL (Railway)
        │                                   ▲            │
        └──► Jarvis (FastAPI + LangChain) ──┘ solo GET   └──► Worker notifier (Cloudflare) ──► Resend (correo)
```

**Por qué el backend está en Spring Boot.** El plan maestro proponía FastAPI y así se construyeron las specs 002, 003
y 005. El 2026-12-08 se confirmó que el enunciado del instructor exige el backend en **Spring Boot**. Se rehízo solo
el backend con el mismo método (SDD), como [spec 008](specs/008-backend-springboot/spec.md), manteniendo el contrato
HTTP exacto: el frontend, el agente y el Worker no cambiaron. Una batería de pruebas de caja negra
(`contract-tests/`) pasa igual contra los dos backends. El FastAPI quedó en `referencia/backend-fastapi/`.

Especificaciones en `specs/`, constitution en `.specify/memory/constitution.md` y guía de despliegue paso a paso en
[`docs/despliegue.md`](docs/despliegue.md).

## Hoja de ruta: las specs

El proyecto se construye en 8 specs, en este orden. Cada una tiene su carpeta en `specs/NNN-nombre/` con `spec.md`
(qué debe hacer y cómo se acepta), `plan.md` (cómo se construye) y `tasks.md` (las tareas, marcadas `[x]` al
terminar). El texto completo de cada spec y sus criterios está en
[`.claude/skills/pos-jarvis/references/specs.md`](.claude/skills/pos-jarvis/references/specs.md).

**Leyenda:** ✅ hecho · 🔄 en curso · ⬜ no iniciado / pendiente

**En una línea:** el código de las specs 001 a 006 y de la 008 (backend en Spring Boot) está terminado y probado en
local (2026-12-08). **Nada está desplegado todavía.** El despliegue se hace siguiendo
[`docs/despliegue.md`](docs/despliegue.md).

| Spec | Qué hace | Resp. | Depende de | Especificación | Plan y tareas | Código y pruebas locales | Desplegada |
|---|---|---|---|---|---|---|---|
| [001 Esqueleto y despliegue](specs/001-esqueleto-despliegue/spec.md) | Los 4 componentes con su ruta de salud, publicados por CLI | A y B | — | ✅ Aprobada | ✅ | ✅ 16/19 tareas | ⬜ T017–T019 |
| [002 Productos e inventario](specs/002-productos-inventario/spec.md) | Clave de acceso, crear, editar, buscar y desactivar productos, stock bajo | A | 001 | ✅ Aprobada (falta firma del otro integrante) | ✅ | ✅ | ⬜ |
| [003 Ventas](specs/003-ventas/spec.md) | Venta de varios productos en una transacción, descuento de inventario, resumen del día, más vendidos, datos de prueba | A | 002 | ✅ Aprobada | ✅ | ✅ | ⬜ |
| [004 Pantallas del POS](specs/004-pantallas-pos/spec.md) | Acceso, inventario, vender con carrito y resumen del día | B | 002 y 003 | ✅ Aprobada (falta firma del otro integrante) | ✅ | ✅ (probadas en navegador) | ⬜ |
| [005 Correos](specs/005-notificaciones-correo/spec.md) | Correo de venta, de stock bajo y resumen del día | B | 003 y 004 | ✅ Aprobada (falta revisión del otro integrante) | ✅ | ✅ (sin correo real) | ⬜ |
| [006 Jarvis](specs/006-agente-jarvis/spec.md) | Agente con 4 consultas de solo lectura y pantalla de chat | A | 003 y 004 | ✅ Aprobada (falta revisión del otro integrante) | ✅ | ✅ (sin clave de IA real) | ⬜ |
| [007 Voz (opcional)](specs/007-voz/spec.md) | Preguntar a Jarvis hablando y escuchar la respuesta | B | 006 desplegada | ⬜ Borrador | ⬜ | ⬜ No se hará antes de la entrega | ⬜ |
| [008 Backend en Spring Boot](specs/008-backend-springboot/spec.md) | El mismo backend (002, 003 y 005) reescrito en Spring Boot con el mismo contrato HTTP | A, B y C | 002, 003 y 005 | ✅ Aprobada (falta revisión de Diego en el PR) | ✅ | ✅ 208 JUnit + 217 de contrato | ⬜ |

Pruebas automáticas que pasan hoy (2026-12-08): **backend Spring Boot 205** (JUnit, `mvn test`, PostgreSQL real,
base `pos_test`), **contrato 217/217** (`contract-tests/`, caja negra, igual contra Spring y contra la referencia
FastAPI), **agente 43** (modelo falso, sin red ni clave de IA), **Worker 15/15** y `tsc --noEmit` limpio,
**frontend** `npm run build` y `npm run lint` sin errores. La referencia FastAPI conserva sus 270 pruebas en verde.
Versiones fijadas en `backend/pom.xml` y `agent/requirements.txt`.

### Qué está hecho y qué falta

**✅ Hecho**
- [x] Equipo de agentes del proyecto y skill `pos-jarvis` (ver [`docs/agentes.md`](docs/agentes.md)).
- [x] Spec Kit instalado y constitution 1.0.0 ratificada; repositorio en GitHub.
- [x] Specs 001 a 006: especificación, plan y tareas, con sus decisiones (002-a…g, 003-a…i, 004-a…e, 005-a…i,
      006-a…k) anotadas en cada `plan.md`.
- [x] 001: los 4 componentes con `/health`, CORS y prueba integrada en local.
- [x] 002 y 003: API de productos, ventas y reportes; una transacción por venta, 409 sin cambios si falta stock,
      «hoy» en hora de Colombia, seed de 9 ventas ($86.400). Fusionado en `main` (PR #1) en FastAPI; hoy vive en
      `referencia/backend-fastapi/`.
- [x] 004: pantallas Acceso, Inventario, Vender y Jarvis (resumen del día). Fusionado en `main` (PR #1).
- [x] 005: Worker `notifier` con Resend, eventos `sale` y `low_stock` después de confirmar la venta,
      `POST /api/notifications/daily-summary` y botón «Enviar resumen».
- [x] 006: agente con 4 herramientas de solo lectura, `POST /chat` y chat en la pantalla Jarvis.
- [x] Prueba completa en navegador (1280×720) con backend, agente y frontend en local: acceso con clave; resumen
      $86.400 / 9 / 2; «Enviar resumen»; 10 Galletas → «Stock insuficiente: Galletas (disponible 5)» con el carrito
      intacto; venta de demostración → «Venta 10 registrada», $11.700, Papas 45 g en stock bajo; resumen $98.100 /
      10; backend apagado → «No se pudo conectar…» + «Reintentar» que recupera; F5 mantiene la sesión; chat sin clave
      de IA → «Jarvis no está disponible por ahora…».
- [x] Revisión del diff por el `arquitecto` (sin bloqueantes) y guía de despliegue
      [`docs/despliegue.md`](docs/despliegue.md).
- [x] 008: backend reescrito en Spring Boot 4.2 / Java 21 (`JdbcTemplate`, misma SQL, misma transacción por venta,
      mismo reloj de Bogotá); `mvn test` 205, contrato 217/217 contra Spring y contra FastAPI; prueba de punta a punta
      con frontend y agente sin cambios: $86.400 / 9 → «Venta 10» $11.700 → $98.100 / 10, y las 4 herramientas de
      Jarvis leen bien de Spring. Guion en [`docs/guion-presentacion.md`](docs/guion-presentacion.md).

**⬜ Falta**
- [ ] **Desplegar todo** (Railway, Cloudflare y Vercel) siguiendo [`docs/despliegue.md`](docs/despliegue.md): 001
      T017–T019 y las tareas de despliegue de 002 a 006. Antes: cuentas, `login` de cada CLI y los dos secretos.
- [ ] Probar Jarvis con una clave de IA real (`GOOGLE_API_KEY`): P11–P13 (006 T010).
- [ ] Probar el correo real con una cuenta de Resend: P09–P10 (005 T013).
- [ ] Pruebas P01–P14 en las URL públicas.
- [ ] Aprobación de la spec 008 y de la constitution 1.1.0 por la persona (008 T001), revisión del diff por el
      `arquitecto` (008 T036) y prueba del contenedor (008 T034).
- [ ] Revisión del otro integrante (T001 de 002, 004, 005 y 006) y pull request de esta rama.
- [ ] Sin probar en local: proyector real a 5 m y `wrangler dev` (Windows bloquea `workerd.exe`; el Worker se probó con `npm test`).
- [ ] Miércoles 9, antes de presentar: `java -jar target\pos-backend.jar --seed --reset` contra producción (paso 1
      de [`docs/despliegue.md`](docs/despliegue.md)) y abrir las URL de salud.
- [ ] 007 Voz: opcional, no se hará antes de la entrega.

**Entrega: miércoles 9 de diciembre de 2026.** Cronograma y estado al día en
[`.claude/skills/pos-jarvis/references/estado.md`](.claude/skills/pos-jarvis/references/estado.md).

### Requisitos de la entrega

| ID | Requisito | Se cumple con |
|---|---|---|
| E1 | Backend en Spring Boot con base de datos y frontend | Specs 001 a 004 y 008 |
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

Trabajaron de verdad en este repositorio: el `arquitecto` escribió las specs 002 a 008, los planes y tareas de 005,
006 y 008 (con la API de LangChain comprobada instalándola) y revisó el diff; el `programador` implementó el esqueleto
de la 001, el Worker y los eventos de correo de la 005, el agente y el chat de la 006, y el backend en Spring Boot y
las pruebas de contrato de la 008. El `desplegador`
entra cuando estén las cuentas y los `login`.

Registro fecha a fecha y cómo usarlos: [`docs/agentes.md`](docs/agentes.md). Reglas del flujo:
[`AGENTS.md`](AGENTS.md).

## Requisitos

- Java 21 (Temurin) y Maven 3.9 (backend), Python 3.12 (agente y `contract-tests/`), Node.js LTS (20 o superior),
  Git y Docker Desktop (para PostgreSQL en local).
- Para desplegar: cuentas en GitHub, Railway, Vercel, Cloudflare y Resend, y una clave de Google AI Studio (o de la
  Consola de Claude).

## Ejecutar en local

Abre una terminal de PowerShell por componente, desde la raíz del repositorio. Cada carpeta tiene un `.env.example`:
cópialo como `.env` (o `.dev.vars` en `worker/`) y completa los valores. Nunca subas esos archivos a Git.

Comandos probados el 2026-12-08 en Windows 11 con PowerShell.

**1. Base de datos (una sola vez; después basta `docker start pos-db`)**

```powershell
docker run --name pos-db -e POSTGRES_PASSWORD=pos -e POSTGRES_DB=pos -p 5432:5432 -d postgres:17
docker exec pos-db createdb -U postgres pos_test   # base aparte para las pruebas del backend
```

Si el puerto 5432 ya está ocupado (por ejemplo, un PostgreSQL de Windows), usa `-p 5433:5432` y cambia el puerto en
`DATABASE_URL` y `TEST_DATABASE_URL` de `backend/.env`.

**2. Archivos de variables locales (una sola vez)**

```powershell
Copy-Item backend\.env.example backend\.env       # escribe una API_KEY de prueba
Copy-Item agent\.env.example agent\.env           # la misma API_KEY; GOOGLE_API_KEY si la tienes
Copy-Item frontend\.env.example frontend\.env     # solo URL, nunca claves
Copy-Item worker\.dev.vars.example worker\.dev.vars   # WEBHOOK_SECRET igual al del backend; RESEND_API_KEY y NOTIFY_TO
```

Sin `NOTIFIER_URL` el backend solo anota los correos en el log; sin `GOOGLE_API_KEY` Jarvis responde «no está
disponible por ahora» y el resto del POS funciona igual.

**3. Backend Spring Boot (terminal 1)**: http://localhost:8000/health

```powershell
cd backend
mvn -q test                                    # 208 pruebas JUnit (usa TEST_DATABASE_URL, base pos_test)
mvn -q -DskipTests package                     # genera target\pos-backend.jar
java -jar target\pos-backend.jar --seed --reset   # 6 productos y 9 ventas de hoy: $86.400
java -jar target\pos-backend.jar               # arranca en el puerto 8000 (o PORT)
```

El jar lee `backend\.env` cuando se arranca desde `backend/` (las variables del sistema ganan). Sin `DATABASE_URL`
no arranca. Si no tienes Maven instalado, usa `.\mvnw.cmd` en lugar de `mvn`.

**Pruebas de contrato (opcional)**: `contract-tests/` habla solo HTTP con un backend levantado y reinicia la base
`pos_contract` en cada prueba (217 pruebas, unos minutos). Preparación, variables y comandos para correrla contra
Spring (puerto 8020) o contra la referencia FastAPI (puerto 8010) en
[`contract-tests/README.md`](contract-tests/README.md). Nunca las dos corridas a la vez.

**4. Agente Jarvis (terminal 2)**: http://localhost:8001/health

```powershell
cd agent
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q          # 43 passed (modelo falso: no necesita red ni clave de IA)
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

**5. Worker de notificaciones (terminal 3)**: http://127.0.0.1:8787

```powershell
cd worker
npm install
npm test                                       # 15 pruebas (textos de los correos y 405/401/400/202/502)
npm run check                                  # tsc --noEmit
npx wrangler dev --port 8787
```

En este equipo Windows bloquea `workerd.exe` y `wrangler dev` no arranca; por eso el Worker se prueba con `npm test`,
que llama al manejador directamente.

**6. Frontend (terminal 4)**: http://localhost:5173

```powershell
cd frontend
npm install
npm run lint
npm run build
npm run dev
```

http://localhost:5173/estado (no pide clave) debe mostrar **En línea** en «Backend» y en «Agente Jarvis». Para usar
el POS, entra con la `API_KEY` del backend.

Notas:
- En el agente y en `contract-tests/` se usa `.venv\Scripts\python.exe -m ...` en vez de activar el entorno, porque PowerShell a veces bloquea
  `Activate.ps1` y Windows puede bloquear ejecutables no firmados.
- Para detener el Worker usa `Ctrl+C` en su terminal. Si cierras la terminal sin detenerlo, pueden quedar procesos
  `workerd` ocupando el puerto 8787.

## Despliegue

Nada está desplegado todavía. Solo por línea de comandos (Railway CLI, Vercel CLI y Wrangler), en el orden y con los
comandos de la guía paso a paso [`docs/despliegue.md`](docs/despliegue.md), donde también se anotan las URL y la
evidencia. Railway construye el backend con `backend/Dockerfile` (`backend/railway.json`, builder `DOCKERFILE`). El
guion de la presentación está en [`docs/guion-presentacion.md`](docs/guion-presentacion.md).
