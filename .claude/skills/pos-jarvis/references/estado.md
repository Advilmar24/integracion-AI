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

## Decisiones
- Spec 002: decisiones 002-a a 002-g **aprobadas por la persona el 2026-12-08** con la opción recomendada (detalle en
  `specs/002-productos-inventario/plan.md`, «Decisiones»; cambios ya aplicados en `spec.md`). Falta que el otro
  integrante apruebe la spec 002. Código T003–T025 hecho en local el 2026-12-08 (113 pruebas pasan; `pos-db` en
  el puerto 5433 en este equipo); falta commit, despliegue y T030–T032. Resumen:
  - 002-a Búsqueda tolerante: ignorar mayúsculas, tildes y una «s»/«es» final, filtrando en Python. **Recomendada: sí**
    (resuelve el `[NEEDS CLARIFICATION]` de la 002 y FR-011 de la 006).
  - 002-b Nombre repetido: comparar sin mayúsculas ni tildes contra activos e inactivos (409). **Recomendada**; exige
    cambiar el supuesto «se compara tal como se escribe» y FR-003.
  - 002-c Orden de listas: catálogo y stock bajo por `id` (Papas antes que Galletas), objeto completo. **Recomendada.**
  - 002-d `PUT` completo (los cinco campos obligatorios). **Recomendada.**
  - 002-e 422 como `{"detail": "Datos inválidos: ..."}` en español (manejador propio). **Recomendada.**
  - 002-f Pruebas con base `pos_test` en `pos-db` (`TEST_DATABASE_URL`, protegida); respaldo: `pos_test` en Railway.
    **Recomendada.**
  - 002-g Caso límite «clave con espacios»: solo espacios internos (los extremos los quita HTTP). Ajuste de redacción.
- Spec 003: decisiones 003-a a 003-i **aprobadas por la persona el 2026-12-08** con la opción A (detalle en
  `specs/003-ventas/plan.md`, «Decisiones abiertas»; cambios ya aplicados en `spec.md`). Código T003–T024 hecho en local
  el 2026-12-08 (242 pruebas; cifras 86.400/9 y 98.100/10 comprobadas contra la API). Resumen:
  - 003-a Horas de las 9 ventas del seed: repartirlas entre las 00:00 de hoy (Bogotá) y el momento de la carga (venta i
    en inicio + (ahora − inicio) × i / 10). **Recomendada** (resuelve el `[NEEDS CLARIFICATION]` de la 003).
  - 003-b `GET /api/sales`: cada venta con sus líneas (`product_name`, cantidad, precio, subtotal), en orden
    cronológico. **Recomendada**; cambia FR-013.
  - 003-c `from`/`to` días de Colombia `AAAA-MM-DD`, ambos incluidos, cada uno por defecto hoy; fecha mala o rango
    invertido → 422; `limit` 1 a 50 (5). **Recomendada**; cambia un supuesto y un caso límite.
  - 003-d Más vendidos: unidades, luego dinero, luego nombre; incluye desactivados con ventas. **Recomendada**; cambia
    el caso límite del empate.
  - 003-e 404 de la venta: `Producto no encontrado (id N)` del menor id, antes que el 409; total > 2.147.483.647 → 422.
    **Recomendada**; cambia FR-006.
  - 003-f `created_at` como `2026-12-09T09:15:00-05:00` en la 201 y en el listado. **Recomendada.**
  - 003-g `low_stock` de la 201: solo productos de la venta, `{id, name, stock, min_stock}`, por id. **Recomendada.**
  - 003-h Conftest: la 003 cambia el truncado a `TRUNCATE sale_items, sales, products RESTART IDENTITY CASCADE` (la
    002 no se toca). **Recomendada.**
  - 003-i Punto de extensión de la 005: solo un comentario en `post_sale`, después del `commit`; forma propuesta de los
    eventos `sale` y `low_stock`. **Recomendada.**
- Spec 004: plan y 24 tareas del arquitecto; decisiones 004-a a 004-e **aprobadas por la persona el 2026-12-08** (clave
  en `sessionStorage`, buscador en el navegador, `/estado` conserva la página de la 001, sin simulaciones). Pantallas
  hechas en local y revisadas en navegador (T004–T015); faltan T016–T018 y despliegue.
- PostgreSQL local: contenedor `pos-db` aparte (liviano) o apagar Ferrexia mientras se trabaja aquí.
- Verificar plan gratuito de Railway (3 servicios) y nombres de modelos.
