# POS con Jarvis

Punto de venta web para una tienda (productos, ventas que descuentan inventario, resumen del día) con **Jarvis**, un
agente de IA que responde en español consultando el backend, y correos de notificación desde un Worker de Cloudflare.
Trabajo del SENA en parejas. **Entrega única: miércoles 9 de diciembre de 2026.** Responder en español.

@AGENTS.md

## Stack
- `backend/`: Java 21, Spring Boot 4.2 (Web MVC + JdbcTemplate), PostgreSQL, Maven. Puerto local 8000. Railway
  (Dockerfile). Spec 008; el FastAPI anterior queda como referencia del contrato en `referencia/backend-fastapi/`.
- `agent/`: Python 3.12, FastAPI + LangChain (`create_agent`), 4 herramientas de solo lectura. Puerto 8001. Railway.
- `frontend/`: React + Vite + React Router + CSS Modules, `fetch`. Puerto 5173. Vercel.
- `worker/`: Cloudflare Worker en TypeScript (`notifier`) que envía correos con Resend. Wrangler.
- SDD con GitHub Spec Kit: carpeta `specs/NNN-nombre/` y constitution en `.specify/memory/constitution.md`.

## Reglas de oro (no negociables)
1. **El backend calcula y valida.** El total lo calcula el backend con el precio de la base; el frontend nunca calcula
   totales que se guarden, y la IA nunca calcula ni inventa cifras: usa una herramienta.
2. **Una venta = una transacción.** Descuento condicional `UPDATE ... SET stock = stock - :q WHERE id = :id AND active AND
   stock >= :q`; si alguna fila no se actualiza, se revierte todo y se responde 409. Cantidades repetidas del mismo
   producto se suman antes de validar.
3. **El agente solo lee** y solo a través de la API del backend (nunca a la base). Pregunta de 1 a 300 caracteres,
   `recursion_limit` 10.
4. **Un fallo del correo o de la IA no impide vender.** El aviso al Worker va en segundo plano (hilo aparte) con 5 s
   de espera, después de confirmar la venta.
5. **"Hoy" es America/Bogota**, aunque el servidor use UTC.
6. **Secretos fuera del repositorio y del navegador.** Nada en `VITE_*` salvo URL; `.env` en `.gitignore`; cada carpeta
   desplegable tiene su `.env.example` sin valores reales.
7. **Dinero en pesos colombianos como enteros.** Los productos no se borran: se desactivan.
8. **Despliegue solo por CLI** (Railway CLI, Vercel CLI, Wrangler) y cada despliegue se anota en `docs/despliegue.md`
   sin claves.
9. **Alcance cerrado:** nada de usuarios y roles, facturación, clientes, proveedores, devoluciones ni migraciones. La voz
   (spec 007) solo si 001 a 006 están desplegadas.

## Convenciones
- Código, nombres de tablas y de variables en **inglés**; interfaz, mensajes de error y herramientas del agente en
  **español**.
- Contratos exactos (tablas, endpoints, JSON, eventos, datos de prueba): skill `pos-jarvis`. No inventarlos.
- Una rama por spec. **Solo la persona hace commit y push**; los agentes nunca.

## Contexto detallado
Usa la skill `pos-jarvis` (`.claude/skills/pos-jarvis/`). Estado y siguiente paso: `references/estado.md`.
El plan original está en `docs/plan-maestro-v2.pdf`; no lo leas: todo lo útil está resumido en la skill.

## No leer
`docs/*.pdf`, `node_modules/`, `.venv/`, `dist/`, `.wrangler/`, `__pycache__/`.
