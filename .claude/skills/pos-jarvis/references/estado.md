# Estado del proyecto

## Cronograma comprimido (se arrancó desde cero el domingo 6 de diciembre de 2026)
| Día | Meta al cierre | Si no se cumple |
|---|---|---|
| Dom 6 | Repositorio, agentes, constitution y spec 001; esqueleto funcionando en local; cuentas creadas | Lunes temprano: solo despliegue 001 |
| Lun 7 | 001 desplegada; 002 + 003 (backend) y 004 (frontend) en producción; 005 correos | Correos pasan al martes en la mañana |
| Mar 8 | 006 Jarvis desplegado; P01 a P14; README; dos ensayos; video de respaldo | 007 (voz) cancelada; simplificar diseño |
| Mié 9 | Seed, verificar, presentar | — |

La spec 007 (voz) queda **cancelada** salvo que 001 a 006 estén desplegadas el lunes en la noche.

## Hecho
- 2026-12-06: equipo de agentes (`.claude/agents/`), skill `pos-jarvis`, `CLAUDE.md` y `AGENTS.md`.

- 2026-12-06: uv 0.13 y Spec Kit 1.4.9 instalados (Spec Kit corre como módulo de Python 3.12 porque Windows bloquea
  `specify.exe`; uv está en `%APPDATA%\Python\Python312\Scripts`, fuera del PATH). `specify init` hecho; constitution
  1.0.0; spec 001 con spec, checklist, plan y tasks en `specs/001-esqueleto-despliegue/` (Draft, falta aprobación).

- 2026-12-06: spec 001 aprobada; T001 a T016 hechas y probadas en local (pos-db en Docker con PostgreSQL 17, backend
  y agent `/health`, CORS solo para 5173, worker 405/401/400/202, web «En línea» en los dos servicios).
  Versiones: fastapi 0.165.2, uvicorn 0.55.0, sqlalchemy 2.1.10, psycopg 3.3.9, httpx 0.29.0, react 19.3.1,
  vite 8.4.1, react-router-dom 7.18.7, wrangler 4.171.0, typescript 7.0.2.
  Aviso: detener `wrangler dev` desde un proceso en segundo plano deja `workerd` huérfanos en el puerto 8787;
  cerrarlos por PID antes de volver a arrancarlo.

- 2026-12-07: repositorio en GitHub `Advilmar24/integracion-AI` (rama `main`). Tres `arquitecto` redactaron las
  specs 002 a 007 (`spec.md` + checklist, estado Borrador, una `[NEEDS CLARIFICATION]` cada una; listado y
  recomendaciones en el README). README con tablero de estado y `docs/agentes.md` con el registro de agentes.

## Siguiente
- T017 a T019: desplegar la 001 con el agente `desplegador`. Faltan las cuentas y los `login` de la persona, e
  instalar Railway CLI y Vercel CLI.
- La persona: crear cuentas en Railway, Vercel, Cloudflare, Resend y Google AI Studio, y hacer los `login` de cada CLI.

## Decisiones pendientes
- Búsqueda tolerante en `GET /api/products?name=` (sin tildes ni plural): recomendada.
- `seed.py`: horas de las 9 ventas sin pasar al día anterior.
- PostgreSQL local: contenedor `pos-db` aparte (liviano) o apagar Ferrexia mientras se trabaja aquí.
- Verificar plan gratuito de Railway (3 servicios) y nombres de modelos.
