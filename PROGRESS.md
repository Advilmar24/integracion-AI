# PROGRESS — POS con Jarvis

Resumen de qué se construye, qué está hecho y qué falta. Última actualización: **martes 8 de diciembre de 2026**.
**Entrega y presentación: miércoles 9 de diciembre de 2026.**

El detalle operativo (cronograma, decisiones, avisos técnicos) vive en
[`.claude/skills/pos-jarvis/references/estado.md`](.claude/skills/pos-jarvis/references/estado.md). Este archivo es
la vista general para la pareja.

---

## 1. Qué necesitamos construir

**POS con Jarvis**: un punto de venta web para una tienda que administra productos, registra ventas que descuentan
inventario y muestra el resumen del día. **Jarvis** es un agente de IA que responde en español preguntas sobre ventas
y existencias consultando el backend. El sistema envía correos de notificación y queda publicado en internet.

### Requisitos de la entrega (E1–E6)

| ID | Requisito | Cómo se cumple | Specs |
|---|---|---|---|
| E1 | Backend con base de datos y frontend | FastAPI + PostgreSQL + React | 001–004 |
| E2 | Despliegue total por CLI | Railway CLI, Vercel CLI y Wrangler | Todas |
| E3 | Serverless de Cloudflare que envíe correos | Worker `notifier` + Resend | 005 |
| E4 | Agente de IA con mínimo 2 herramientas que lean el backend | Servicio `agent` con LangChain y 4 herramientas | 006 |
| E5 | Desarrollo guiado por especificaciones (SDD) | GitHub Spec Kit, carpeta `specs/` | Todas |
| E6 | Trabajo en parejas | Historial de Git de los dos integrantes | Todas |

### Componentes

| Componente | Tecnología | Dónde se publica | Qué hace |
|---|---|---|---|
| `frontend/` | React + Vite | Vercel | Pantallas de acceso, inventario, venta, resumen y chat |
| `backend/` | FastAPI + SQLAlchemy | Railway | Reglas de negocio, datos y eventos de correo |
| PostgreSQL | — | Railway | Productos, ventas y detalle de ventas |
| `agent/` | FastAPI + LangChain | Railway | Jarvis: entiende la pregunta, usa herramientas de solo lectura y redacta |
| `worker/` | Cloudflare Worker (TypeScript) | Cloudflare | Valida el secreto y envía el correo con Resend |

### Reglas que no se rompen

Ver [`CLAUDE.md`](CLAUDE.md): el backend calcula los totales; una venta es una sola transacción (409 sin cambios si
falta stock); Jarvis solo lee a través de la API; un fallo del correo o de la IA no impide vender; «hoy» es la hora
de Colombia; ningún secreto en el repositorio ni en el navegador; despliegue solo por CLI.

---

## 2. Tablero de specs

| Spec | Nombre | Resp. | spec.md | plan.md | tasks.md | Código | Desplegada |
|---|---|---|---|---|---|---|---|
| 001 | Esqueleto y despliegue | A y B | ✅ Aprobada | ✅ | ✅ 16/19 | ✅ En local | ⬜ Falta T017–T019 |
| 002 | Productos e inventario | A | 🟡 Borrador (decisiones aprobadas) | ✅ | ✅ 23/32 tareas | ✅ local (113 pruebas) | ⬜ |
| 003 | Ventas | A | 🟡 Borrador (decisiones aprobadas) | ✅ | ✅ 24/30 tareas | ✅ local (242 pruebas) | ⬜ |
| 004 | Pantallas del POS | B | 🟡 Borrador (decisiones aprobadas) | ✅ | ✅ 12/24 tareas | ✅ local (revisado en navegador) | ⬜ |
| 005 | Notificaciones por correo | B | 🟡 Borrador | ⬜ | ⬜ | ⬜ | ⬜ |
| 006 | Agente Jarvis | A | 🟡 Borrador | ⬜ | ⬜ | ⬜ | ⬜ |
| 007 | Voz (opcional) | B | 🟡 Borrador | ⬜ | ⬜ | ⬜ | ⬜ Probablemente cancelada |

Cada spec tiene la misma estructura: `spec.md`, `plan.md`, `tasks.md` y `checklists/requirements.md`.

---

## 3. Lo que ya está hecho

### Preparación (domingo 6)
- Equipo de agentes en `.claude/agents/`: `arquitecto` (Opus), `programador` (Sonnet), `desplegador` (Sonnet) y
  `explore` (Haiku).
- Skill `pos-jarvis` con los contratos del plan maestro (API, modelo de datos, agente, notificaciones, frontend,
  despliegue, specs y estado). `CLAUDE.md`, `AGENTS.md` y `.claude/settings.json`.
- uv y Spec Kit instalados; constitution 1.0.0.

### Spec 001 — Esqueleto (domingo 6)
- Spec, plan y tareas aprobados. Tareas T001–T016 hechas y probadas **en local**:
  - PostgreSQL 17 en Docker (`pos-db`).
  - Backend y agent con `GET /health` → `{"status":"ok"}` y CORS para `http://localhost:5173`.
  - Worker `notifier` que responde 405 / 401 / 400 / 202.
  - Frontend «Mi Tienda POS» que muestra los dos servicios «En línea».
  - README con los comandos que funcionaron.

### Repositorio y specs en borrador (lunes 7)
- Repositorio en GitHub: `Advilmar24/integracion-AI`, rama `main`.
- Specs 002 a 007 redactadas como borrador (`spec.md` + checklist).
- README con tablero y `docs/agentes.md`.

### Planes y tareas (martes 8)
- **Spec 002**: `plan.md` y `tasks.md` (32 tareas) ajustados al código real de la 001.
  - Decisiones **aprobadas** 002-a a 002-g, ya aplicadas en `spec.md`: búsqueda que ignora mayúsculas, tildes y
    plurales; nombre repetido sin distinguir mayúsculas ni tildes (409); listas por id; `PUT` completo; errores 422
    en español; pruebas en la base `pos_test`; clave con espacios internos = 401.
- **Spec 003**: `plan.md` y `tasks.md` (30 tareas). Cifras comprobadas contra la API local: tras `seed.py --reset` el día queda en
  **$86.400 en 9 ventas**; tras la venta de demostración, **$98.100 en 10 ventas**.
- Las specs 001, 002 y 003 quedaron con la misma estructura (sin archivos extra).
- **Código de la 002 (T003–T025)** en local: modelo `Product`, `/api/products` (listar, buscar, crear, editar,
  desactivar, `/low-stock`) con `X-API-Key`, errores en español y `seed.py --reset` (6 productos). `pytest -q`: 113 passed.
  Base local en Docker `pos-db` por el **puerto 5433** (el 5432 lo usa un PostgreSQL de Windows).

---

## 4. Lo que falta

### Decisiones de la pareja
- [x] Decisiones **003-a a 003-i** aprobadas el 2026-12-08 (opción A) y aplicadas en `spec.md`.
- [ ] Que el otro integrante apruebe las specs 002 y 003 (pull request).
- [ ] Resolver el `[NEEDS CLARIFICATION]` de las specs 005 a 007 (la 004 quedó resuelta con 004-a a 004-e el 2026-12-08).
- [ ] Decidir si la 007 (voz) se cancela definitivamente.

### Cuentas y accesos (solo la persona puede hacerlo)
- [ ] Crear cuentas en Railway, Vercel, Cloudflare, Resend y Google AI Studio (o Claude).
- [ ] Instalar Railway CLI y Vercel CLI.
- [ ] Hacer `railway login`, `vercel login` y `npx wrangler login`.
- [ ] Generar `API_KEY` y `WEBHOOK_SECRET`; cargar claves de Resend y del modelo.

### Despliegue de la 001
- [ ] T017: desplegar PostgreSQL + backend (Railway) → worker (Wrangler) → agent (Railway) → frontend (Vercel).
- [ ] T018: verificar las cuatro URL y anotarlas en `docs/despliegue.md` (sin claves).
- [ ] T019: revisión final del `arquitecto`.

### Specs por implementar
- [ ] **002 Productos**: código y pruebas listos en local; falta commit, despliegue (T027–T029) y registro (T030–T031).
- [ ] **003 Ventas**: código y pruebas listos en local (T001, T003–T024); falta commit, despliegue (T025–T029) y T030.
- [ ] **004 Pantallas**: pantallas Acceso, Vender, Jarvis (resumen) e Inventario hechas y revisadas en navegador local (venta demo, 409, sesión, buscador, nombre repetido). Falta probar Desactivar y el proyector (T016–T018), Vercel y producción (T019–T024).
- [ ] **005 Correos**: plan, tareas, Worker con Resend, envío desde el backend, botón «Enviar resumen», P09–P10.
- [ ] **006 Jarvis**: plan, tareas, servicio `agent` con 4 herramientas, `POST /chat`, pantalla de chat, P11–P13.
- [ ] **007 Voz** (opcional): solo si 001 a 006 están desplegadas.

### Cierre
- [ ] Pruebas P01 a P14 aprobadas en las URL públicas.
- [ ] Dos ensayos completos de la presentación y video de respaldo.
- [ ] README, `docs/despliegue.md` y `specs/` al día.
- [ ] Día de la presentación: `seed.py --reset` contra producción, abrir las URL de salud 10 minutos antes, probar
      una pregunta a Jarvis y tener abierta la bandeja de correo.

---

## 5. Riesgos actuales

| Riesgo | Mitigación |
|---|---|
| Nada está desplegado y la entrega es mañana | Desplegar la 001 antes de seguir programando; recortar 007 y, si hace falta, simplificar 004 |
| Cuentas o `login` sin hacer | Es lo primero de la lista; bloquea todo el despliegue |
| Cupo del modelo de IA agotado | Probar Gemini y Claude antes de presentar; cambiar con `LLM_MODEL` |
| Correo en spam o con retraso | Probar antes y dejar uno recibido a la vista |
| Servicios dormidos en el plan gratuito | Abrir las URL de salud 10 minutos antes de presentar |
