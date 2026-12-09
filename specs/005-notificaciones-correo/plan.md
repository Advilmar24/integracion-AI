# Implementation Plan: Notificaciones por correo

**Branch**: `005-006-correos-jarvis` (compartida con la 006; ya creada) | **Date**: 2026-12-08 |
**Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/005-notificaciones-correo/spec.md`

**Estado**: Plan listo. Decisiones 005-a a 005-i **aplicadas el 2026-12-08 con la recomendación, por instrucción de la
persona; pendientes de revisión del otro integrante** (ver [Decisiones](#decisiones)). Entrega mañana: lo mínimo que
cumple E3 y P09/P10.

## Summary

El Worker `notifier` deja de responder 202 sin hacer nada: arma con `buildMail` (archivo puro `worker/src/mail.ts`) el
asunto y el texto en español de los eventos `sale`, `low_stock` y `daily_summary` y los envía con Resend
(`onboarding@resend.dev` → `NOTIFY_TO`). El backend agrega `app/services/notifier.py` (`httpx.post`, timeout 5 s,
nunca lanza excepciones), lo llama con `BackgroundTasks` en `post_sale` **después** del commit (punto de extensión
003-i) y en la nueva ruta `POST /api/notifications/daily-summary` (202). El frontend agrega el componente
`SendSummaryButton.jsx` en la pantalla Jarvis. Despliegue solo preparado (comandos exactos para el `desplegador`).

## Technical Context

- **Worker**: TypeScript 7, Wrangler 4.171, `@cloudflare/workers-types`. Sin dependencias nuevas. Pruebas de
  `mail.ts` con `node --test` (Node 24.16 ejecuta `.ts` quitando tipos; verificado `node --version` = v24.16.0).
- **Backend**: Python 3.12, FastAPI, `httpx` (ya en `requirements.txt`), pytest contra `pos_test` (002-f). Sin
  dependencias nuevas.
- **Frontend**: React 19 + Vite, `apiFetch` de `src/api/client.js`, `Notice`/`ErrorBox` de `StatusMessage.jsx`.
- **Constraints**: reglas de oro 1, 4, 5 y 6 de `CLAUDE.md`; contrato de `references/notificaciones.md` (ampliado
  aquí con 005-b a 005-d); `references/api.md` (`POST /api/notifications/daily-summary` → 202).
- **Base existente verificada** (leída hoy): `worker/src/index.ts` ya responde 405/401/400/202 con los textos del
  contrato; `config.py` ya lee `NOTIFIER_URL` y `WEBHOOK_SECRET`; `routers/sales.py` tiene el comentario del punto de
  extensión; `create_sale` hace el único `commit` y devuelve `SaleResult` con `items` y `low_stock`;
  `reports.get_today_summary` y `product_repo.list_low_stock` existen; `Jarvis.jsx` tiene la línea
  `{/* Spec 005: botón «Enviar resumen» aquí */}`; `backend/.env.example` y `worker/.dev.vars.example` ya listan las
  variables.

## Constitution Check

| Principio | Cómo lo cumple | Estado |
|---|---|---|
| I. Simplicidad | Texto plano (sin HTML), sin reintentos ni cola, sin dependencias nuevas, una ruta nueva. | ✅ |
| II. Spec primero | Spec 005 con criterios; 005-a resuelve la única marca. | ✅ (falta revisión del otro integrante) |
| III. Capas y contratos | router → servicio (`notifier`, `reports`) → repositorio; eventos con forma fija (005-b, 005-c). El total del correo viene del backend. | ✅ |
| IV. El correo no impide vender | Envío en `BackgroundTasks` tras el commit; `send_event` atrapa todo; pruebas P10. | ✅ |
| V. Secretos fuera | `WEBHOOK_SECRET`, `RESEND_API_KEY`, `NOTIFY_TO` solo en `.dev.vars`/Wrangler secrets/Railway; nada en `VITE_*`; nunca en logs. | ✅ |
| VI. Pruebas | pytest de eventos, P10 y endpoint; `node --test` de `buildMail`; `tsc --noEmit`. | ✅ |
| VII. CLI | `wrangler deploy`, `wrangler secret put`, `railway variable set`, `railway up`, `vercel --prod` (preparado). | ✅ |
| VIII. Español | Asuntos, textos, mensajes del botón y de log en español. | ✅ |

## Project Structure

```text
worker/
├── src/mail.ts                 (N) buildMail + formatCOP, sin imports (puro)
├── src/index.ts                (M) usa buildMail y llama a Resend
├── test/mail.test.ts           (N) node:test
├── package.json                (M) script "test"
└── .dev.vars.example           (M) solo comentarios
backend/
├── app/services/notifier.py    (N) send_event + sale_event_data + low_stock_event_data
├── app/services/reports.py     (M) get_daily_summary_data
├── app/routers/sales.py        (M) BackgroundTasks en post_sale
├── app/routers/notifications.py(N) POST /api/notifications/daily-summary
├── app/main.py                 (M) include_router(notifications.router)
├── .env.example                (M) solo comentarios
└── tests/
    ├── conftest.py             (M) fixture autouse que apaga el notificador
    ├── test_notifier.py        (N) unidad del servicio
    ├── test_sale_events.py     (N) eventos tras la venta y P10
    ├── test_daily_summary_mail.py (N) ruta 202/401
    └── test_auth.py            (M) una fila en PROTECTED_ROUTES
frontend/src/
├── api/client.js               (M) una línea: sendDailySummary
├── components/SendSummaryButton.jsx        (N)
├── components/SendSummaryButton.module.css (N)
└── pages/Jarvis.jsx            (M) exactamente 2 líneas (ver «Coordinación»)
```

## Contratos de esta spec

### Evento al Worker (todos)
```
POST {NOTIFIER_URL}
X-Webhook-Secret: <WEBHOOK_SECRET>
Content-Type: application/json
{ "type": "sale" | "low_stock" | "daily_summary", "data": { ... } }
```
Respuestas del Worker (cuerpo texto plano): **202** sin cuerpo (Resend aceptó) · **400** `Evento inválido` ·
**401** `No autorizado` · **405** `Método no permitido` · **502** `Envío fallido` (Resend respondió no-2xx o no
respondió). El orden de comprobación es 405 → 401 → 400 → Resend.

### `data` por tipo (005-b, 005-c; venta de demostración sobre el seed, reloj 2026-12-09 09:15)
```json
{ "type": "sale", "data": {
    "sale_id": 10, "created_at": "2026-12-09T09:15:00-05:00", "payment_method": "efectivo", "total": 11700,
    "items": [ {"name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000},
               {"name": "Papas 45 g", "quantity": 1, "unit_price": 2200, "subtotal": 2200},
               {"name": "Chocolatina", "quantity": 3, "unit_price": 1500, "subtotal": 4500} ] } }

{ "type": "low_stock", "data": { "products": [ {"name": "Papas 45 g", "stock": 5, "min_stock": 8} ] } }

{ "type": "daily_summary", "data": {
    "date": "2026-12-09", "total": 86400, "sales_count": 9,
    "low_stock": [ {"name": "Papas 45 g", "stock": 6, "min_stock": 8},
                   {"name": "Galletas", "stock": 5, "min_stock": 10} ] } }
```
- `items` en el orden de `SaleResult.items` (id ascendente). `payment_method` es el código (`efectivo`, `tarjeta`,
  `transferencia`); el Worker lo traduce a `Efectivo`, `Tarjeta`, `Transferencia`.
- `low_stock` del evento de venta: solo productos de esa venta con `stock <= min_stock` después de la venta (lo que ya
  trae `SaleResult.low_stock`), sin `id`. Se envía solo si la lista no está vacía.
- `daily_summary.low_stock`: **todos** los productos activos con `stock <= min_stock`, por id
  (`product_repo.list_low_stock`); su longitud es igual a `low_stock_count` de `GET /api/summary/today`. Puede ser `[]`.

### `POST /api/notifications/daily-summary` (005-d)
- Exige `X-API-Key` (dependencia `require_api_key`). Sin cuerpo de entrada.
- **202** → `{"detail": "Resumen aceptado para envío"}` siempre que la clave sea válida y la base responda, aunque
  `NOTIFIER_URL` esté vacía o el Worker esté caído.
- **401** → `{"detail": "Falta la clave o es incorrecta"}` (el de siempre). **503** si no hay base (el de `get_db`).
- Los datos se calculan **dentro de la petición** (con la sesión abierta y "hoy" de `dates.today_bogota()`); en
  segundo plano solo se hace el `httpx.post`.

### Correos que arma `buildMail` (texto literal; `\n` como salto de línea)

`sale` — asunto `Venta #10 por $11.700`
```
Se registró la venta #10.
Fecha: 2026-12-09 09:15
Pago: Efectivo

Productos:
- Gaseosa 400 ml x 2: $5.000
- Papas 45 g x 1: $2.200
- Chocolatina x 3: $4.500

Total: $11.700
```
`Fecha` = `created_at.slice(0, 10) + " " + created_at.slice(11, 16)` (sin convertir zonas en el Worker: el backend ya
manda hora de Bogotá).

`low_stock` — asunto `Stock bajo: 1 producto` (con 2 o más: `Stock bajo: 2 productos`)
```
Estos productos quedaron en su stock mínimo o por debajo después de una venta:
- Papas 45 g: stock 5, mínimo 8
```

`daily_summary` — asunto `Resumen del día 2026-12-09: $86.400 en 9 ventas` (con 1: `en 1 venta`)
```
Resumen del día 2026-12-09 (hora de Colombia)
Total vendido: $86.400
Número de ventas: 9
Productos en stock bajo: 2
- Papas 45 g: stock 6, mínimo 8
- Galletas: stock 5, mínimo 10
```
Sin productos bajos la línea es `Productos en stock bajo: 0` y no hay lista. Sin ventas: `$0` y `0 ventas`.

`formatCOP(n)` = `"$" + String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".")` → `0`→`$0`, `11700`→`$11.700`,
`1234567`→`$1.234.567`. No usar `Intl` (resultado distinto según el runtime).

### Validación en `buildMail` (devuelve `null` → 400)
- `event` no es objeto, o `type` no es uno de los tres, o `data` no es objeto → `null`.
- `sale`: `sale_id` entero > 0; `created_at` string de largo ≥ 16; `payment_method` en el mapa; `total` entero ≥ 0;
  `items` arreglo **no vacío** de `{name: string no vacío, quantity: entero > 0, unit_price: entero ≥ 0, subtotal:
  entero ≥ 0}`.
- `low_stock`: `products` arreglo **no vacío** de `{name: string no vacío, stock: entero ≥ 0, min_stock: entero ≥ 0}`.
- `daily_summary`: `date` que cumple `/^\d{4}-\d{2}-\d{2}$/`; `total` y `sales_count` enteros ≥ 0; `low_stock`
  arreglo (puede estar vacío) de productos como en `low_stock`.
- Enteros con `Number.isInteger`. Campos extra se ignoran.

## Diseño por componente

### Worker — `worker/src/mail.ts` (N)
Sin `import`. Solo sintaxis que Node puede quitar (`type`/`interface`/anotaciones; **sin** `enum`, `namespace` ni
propiedades de parámetro). Exporta:
```ts
export interface Mail { subject: string; text: string }
export function formatCOP(n: number): string
export function buildMail(event: unknown): Mail | null
```
Internos: `PAYMENT_LABELS: Record<string, string> = { efectivo: "Efectivo", tarjeta: "Tarjeta", transferencia:
"Transferencia" }`, `isInt(v, min)`, `isProduct(v)`, y una función por tipo que arma el texto de arriba con
`lines.join("\n")`.

### Worker — `worker/src/index.ts` (M)
Conserva `Env`, el 405 y el 401 tal como están. Luego:
```ts
import { buildMail } from "./mail";
// ...
const event = await req.json().catch(() => null);
const mail = buildMail(event);
if (!mail) return new Response("Evento inválido", { status: 400 });
let r: Response;
try {
  r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: "POS Jarvis <onboarding@resend.dev>", to: [env.NOTIFY_TO], ...mail }),
  });
} catch {
  console.log(`Resend no respondió (${(event as { type: string }).type})`);
  return new Response("Envío fallido", { status: 502 });
}
if (!r.ok) {
  console.log(`Resend respondió ${r.status} (${(event as { type: string }).type})`);
  return new Response("Envío fallido", { status: 502 });
}
return new Response(null, { status: 202 });
```
Nunca registrar `RESEND_API_KEY`, `WEBHOOK_SECRET` ni `NOTIFY_TO`.

### Worker — `worker/test/mail.test.ts` (N) y `package.json` (M)
`import { test } from "node:test"; import assert from "node:assert/strict"; import { buildMail, formatCOP } from
"../src/mail.ts";` (con extensión `.ts`; el archivo no entra en `tsc` porque `tsconfig` incluye solo `src`).
Script nuevo en `package.json`: `"test": "node --test test/mail.test.ts"`. Casos:
1. `formatCOP`: 0 → `$0`; 1500 → `$1.500`; 11700 → `$11.700`; 86400 → `$86.400`; 1234567 → `$1.234.567`.
2. `sale` del contrato → asunto y texto **idénticos** a los de arriba.
3. `low_stock` con 1 producto → asunto singular y texto literal; con 2 → `Stock bajo: 2 productos`.
4. `daily_summary` del contrato → literal; con `low_stock: []`, total 0, 0 ventas → `...: $0 en 0 ventas` y
   `Productos en stock bajo: 0` sin lista; con 1 venta → `en 1 venta`.
5. `null` para: `null`, `{}`, `{type: "otro", data: {}}`, `sale` con `items: []`, `sale` con `payment_method: "bitcoin"`,
   `sale` con `total: "11700"`, `low_stock` con `products: []`, `daily_summary` con `date: "9/12/2026"`.
6. Tildes: un producto `Café 250 g` y `Piña` aparecen tal cual en el texto.

### Backend — `app/services/notifier.py` (N)
```python
"""Aviso al Worker notificador (spec 005). send_event nunca lanza excepciones."""
import logging
from collections.abc import Iterable

import httpx

from app import dates
from app.config import settings
from app.services.sales import LowStockProduct, SaleResult

logger = logging.getLogger(__name__)
TIMEOUT_SECONDS = 5.0


def sale_event_data(result: SaleResult) -> dict: ...      # forma exacta de 005-b; created_at con dates.to_bogota_iso
def low_stock_event_data(products: Iterable[LowStockProduct]) -> dict: ...  # {"products": [{"name","stock","min_stock"}]}


def send_event(event_type: str, data: dict) -> None:
    url = settings.notifier_url        # se leen en cada llamada (las pruebas usan monkeypatch)
    secret = settings.webhook_secret
    if not url or not secret:
        logger.warning("Notificación sin enviar (falta NOTIFIER_URL o WEBHOOK_SECRET): %s %s", event_type, data)
        return
    try:
        response = httpx.post(url, json={"type": event_type, "data": data},
                              headers={"X-Webhook-Secret": secret}, timeout=TIMEOUT_SECONDS)
    except Exception as exc:  # incluye httpx.TimeoutException y httpx.ConnectError
        logger.warning("No se pudo avisar al notificador (%s): %s", event_type, type(exc).__name__)
        return
    if response.status_code != 202:
        logger.warning("El notificador respondió %s para %s", response.status_code, event_type)
```
- Llamar como `httpx.post(...)` (no `from httpx import post`) para que las pruebas lo reemplacen.
- Nunca poner `secret` ni el `url` completo en el log (el texto de la excepción podría traer la URL: solo el nombre
  de la clase).

### Backend — `app/routers/sales.py` (M)
`post_sale(data: SaleCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db))` (importar
`BackgroundTasks` de `fastapi` y `from app.services import notifier`). Reemplazar el comentario del punto de extensión
por:
```python
    # Venta YA confirmada (commit dentro de create_sale): avisos en segundo plano (spec 005)
    background_tasks.add_task(notifier.send_event, "sale", notifier.sale_event_data(r))
    if r.low_stock:
        background_tasks.add_task(notifier.send_event, "low_stock", notifier.low_stock_event_data(r.low_stock))
```
Debe ir **después** del bloque `try/except` (así 404/409/422 nunca agregan tareas). `create_sale` no se toca.

### Backend — `app/services/reports.py` (M)
```python
def get_daily_summary_data(db: Session) -> dict:
    summary = get_today_summary(db)
    return {"date": summary["date"], "total": summary["total"], "sales_count": summary["sales_count"],
            "low_stock": [{"name": p.name, "stock": p.stock, "min_stock": p.min_stock}
                          for p in product_repo.list_low_stock(db)]}
```

### Backend — `app/routers/notifications.py` (N) y `app/main.py` (M)
```python
router = APIRouter(prefix="/api/notifications", tags=["notifications"], dependencies=[Depends(require_api_key)])
ACCEPTED = {"detail": "Resumen aceptado para envío"}

@router.post("/daily-summary", status_code=202)
def post_daily_summary(background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> dict:
    data = report_service.get_daily_summary_data(db)
    background_tasks.add_task(notifier.send_event, "daily_summary", data)
    return ACCEPTED
```
En `main.py`: `from app.routers import notifications, products, reports, sales` y
`app.include_router(notifications.router)` después de `reports`. No tocar CORS (ya permite `POST` y `X-API-Key`).

### Backend — `tests/conftest.py` (M, 005-h)
Agregar al final:
```python
@pytest.fixture(autouse=True)
def no_notifier(monkeypatch):
    """Ninguna prueba llama al Worker real aunque backend/.env tenga NOTIFIER_URL."""
    monkeypatch.setattr(settings, "notifier_url", None)
    monkeypatch.setattr(settings, "webhook_secret", None)
```

### Frontend — `src/api/client.js` (M)
Insertar **justo debajo** de `export const getSummaryToday = ...` (no al final del archivo, donde la 004/006 agregan):
```js
export const sendDailySummary = () => apiFetch('/api/notifications/daily-summary', { method: 'POST' })
```

### Frontend — `src/components/SendSummaryButton.jsx` (N)
```jsx
import { useState } from 'react'
import { sendDailySummary } from '../api/client'
import { ErrorBox, Notice } from './StatusMessage'
import styles from './SendSummaryButton.module.css'

export const SUMMARY_REQUESTED =
  'Se pidió el envío del resumen. Revisa el correo (y la carpeta de spam) en unos minutos.'

export default function SendSummaryButton() {
  const [sending, setSending] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState(null)

  async function handleClick() {
    if (sending) return
    setSending(true)
    setDone(false)
    setError(null)
    try {
      await sendDailySummary()
      setDone(true)
    } catch (err) {
      setError(err)
    } finally {
      setSending(false)
    }
  }

  return (
    <section className={styles.box}>
      <button type="button" className={styles.button} onClick={handleClick} disabled={sending}>
        {sending ? 'Enviando...' : 'Enviar resumen'}
      </button>
      {done && <Notice>{SUMMARY_REQUESTED}</Notice>}
      {error && <ErrorBox message={error.message} />}
    </section>
  )
}
```
Estados: inicial (botón activo) · enviando (deshabilitado, «Enviando...») · aceptado (aviso; no promete que el correo
llegó) · error (mensaje en español de `apiFetch`: red, 503, etc.) · 401 (`apiFetch` llama a `notifyUnauthorized` y la
app vuelve al acceso, comportamiento de la 004). CSS: `.box { margin-top: 1.5rem; }`, `.button { font-size: 1.3rem;
padding: 0.75rem 1.5rem; }` (legible en proyector).

### Coordinación con la 006 y la 004 (005-i)
- `Jarvis.jsx`: la 005 cambia **exactamente dos líneas**: (1) agrega
  `import SendSummaryButton from '../components/SendSummaryButton'` justo debajo de `import { formatCOP } from
  '../format'`; (2) reemplaza la línea `{/* Spec 005: botón «Enviar resumen» aquí */}` por `<SendSummaryButton />`.
  La 006 no toca esas dos líneas: pone su `import` debajo de `import { useApi } from '../hooks/useApi'` y su chat en
  la línea `{/* Spec 006: ... */}`. Si aun así hay conflicto, se conservan las dos líneas de cada spec.
- `client.js`: la 005 inserta su línea debajo de `getSummaryToday`; la 006 agrega las suyas al final.
- `Inventory.jsx` (004) y `agent/` (006): la 005 no los toca.

## Pruebas (backend; base `pos_test`, sin red real)

Fixture común en cada archivo nuevo (no en conftest, para no chocar):
```python
@pytest.fixture
def sent(monkeypatch):
    calls = []
    def fake_post(url, *, json, headers, timeout):
        calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return httpx.Response(202)
    monkeypatch.setattr(settings, "notifier_url", "http://notifier.test")
    monkeypatch.setattr(settings, "webhook_secret", "secreto-de-prueba")
    monkeypatch.setattr(notifier.httpx, "post", fake_post)
    return calls
```
`TestClient` ejecuta las `BackgroundTasks` antes de devolver la respuesta y **propaga** sus excepciones: si
`send_event` dejara escapar un error, la prueba P10 fallaría. `DEMO` = 2 × id 1 + 1 × id 3 + 3 × id 4 en efectivo.

`tests/test_notifier.py` (unidad, sin `client`):
- `test_sin_url_solo_log` (url `None`): `fake_post` no se llama; `caplog` (nivel WARNING) contiene `low_stock`.
- `test_sin_secreto_solo_log` (url puesta, secreto `None`): no se llama.
- `test_envia_con_secreto_y_timeout`: una llamada con url `http://notifier.test`, `headers == {"X-Webhook-Secret":
  "secreto-de-prueba"}`, `timeout == 5.0`, `json == {"type": "low_stock", "data": {...}}`.
- `test_error_de_conexion_no_lanza` (`httpx.ConnectError("x")`), `test_timeout_no_lanza`
  (`httpx.ReadTimeout("x")`), `test_excepcion_cualquiera_no_lanza` (`RuntimeError`): `send_event` retorna `None` y
  hay un WARNING; el texto del log **no** contiene `secreto-de-prueba`.
- `test_respuesta_502_se_registra`: `fake_post` devuelve `httpx.Response(502)` → WARNING con `502`.

`tests/test_sale_events.py` (con `client`, `auth`, `sales_seed`, `frozen_now`, `sent`, `snapshot`):
- `test_demo_envia_sale_y_low_stock`: 201; `[c["json"] for c in sent]` es **exactamente** la lista `[evento sale,
  evento low_stock]` del contrato (sale_id 10, total 11700, Papas stock 5 mínimo 8; Galletas no aparece).
- `test_cafe_solo_sale`: 1 × id 6 (Café 250 g, 12 → 11, mínimo 4) → una sola llamada, `type == "sale"`.
- `test_409_no_envia`: 6 × id 5 (Galletas, stock 5) → 409 y `sent == []`.
- `test_404_no_envia`: id 999 → 404 y `sent == []`.
- `test_p10_notificador_caido` (parametrizado con `httpx.ConnectError("x")`, `httpx.ReadTimeout("x")`,
  `RuntimeError("x")`; reemplaza `notifier.httpx.post` por uno que lanza): 201 con total 11700; `snapshot()` muestra
  10 ventas y Papas en 5; `GET /api/summary/today` → total 98100 y `sales_count` 10.
- `test_p10_sin_url`: sin `sent` (fixture autouse deja url `None`) → 201 y resumen 98100/10.

`tests/test_daily_summary_mail.py`:
- `test_resumen_seed_202` (`sales_seed`, `frozen_now`, `sent`): 202, cuerpo `{"detail": "Resumen aceptado para
  envío"}`, una llamada con el `daily_summary` literal del contrato (86400, 9, Papas 6/8 y Galletas 5/10).
- `test_resumen_tras_demo`: venta `DEMO` y luego resumen → `total` 98100, `sales_count` 10, Papas 5/8 y Galletas 5/10
  (`sent[-1]`).
- `test_resumen_sin_ventas` (`frozen_now`, sin `sales_seed`): `date` `2026-12-09`, total 0, `sales_count` 0,
  `low_stock` Papas 6/8 y Galletas 5/10.
- `test_resumen_despues_de_medianoche` (`sales_seed`, luego `set_now(datetime(2026, 12, 10, 0, 5,
  tzinfo=dates.BOGOTA))`): `date` `2026-12-10`, total 0, `sales_count` 0.
- `test_resumen_sin_url_202`: sin `sent` → 202 con el mismo cuerpo.
- `test_resumen_notificador_caido_202`: `post` que lanza `httpx.ConnectError` → 202.
- `test_resumen_sin_clave_401`: sin `X-API-Key` y con clave `otra` → 401 y `sent == []`.

`tests/test_auth.py` (M): agregar `("POST", "/api/notifications/daily-summary", None)` a `PROTECTED_ROUTES`.

## Verificación manual (local)

1. Worker: `cd worker ; npm run check ; npm test` → 0 errores. `npm run dev` (puerto 8787) y en otra terminal
   (Git Bash, el secreto se lee sin imprimirlo):
   ```bash
   S=$(grep '^WEBHOOK_SECRET=' .dev.vars | cut -d= -f2-)
   curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8787                                   # 405
   curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost:8787 -d '{}'                    # 401
   curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost:8787 -H "X-Webhook-Secret: $S" \
        -H "Content-Type: application/json" -d '{"type":"otro","data":{}}'                           # 400
   curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost:8787 -H "X-Webhook-Secret: $S" \
        -H "Content-Type: application/json" \
        -d '{"type":"low_stock","data":{"products":[{"name":"Papas 45 g","stock":5,"min_stock":8}]}}'  # 202 (o 502)
   ```
   El último da 202 y llega el correo si `.dev.vars` tiene la clave real de Resend y `NOTIFY_TO` = correo de la
   cuenta; 502 si la clave es inválida (también válido como prueba del 502). Al terminar, cerrar `workerd` por PID
   (aviso de `estado.md`).
2. Extremo a extremo (USUARIO, con Resend real): `backend/.env` con `NOTIFIER_URL=http://localhost:8787` y el
   **mismo** `WEBHOOK_SECRET` que `worker/.dev.vars`; `python seed.py --reset`; venta de demostración en la web →
   llegan «Venta #10 por $11.700» y «Stock bajo: 1 producto» (Papas 5/8); «Enviar resumen» → «Resumen del día …:
   $98.100 en 10 ventas». Revisar spam.
3. P10 local: detener `wrangler dev`, vender 1 × Café → la venta se confirma igual de rápido; en la consola del
   backend aparece `No se pudo avisar al notificador (sale): ConnectError`.

## Despliegue (solo preparado; lo ejecuta el `desplegador` con la persona)

Requisito: 001 desplegada (servicio `backend` en Railway, frontend en Vercel). Antes de cada comando nuevo,
`--help` (regla 2 del `desplegador`). Los valores secretos los escribe la persona; nunca se imprimen ni se anotan.
```text
cd worker
npx wrangler deploy                              # anotar URL_NOTIFIER (https://notifier.<subdominio>.workers.dev)
npx wrangler secret put WEBHOOK_SECRET           # la persona escribe el MISMO valor que WEBHOOK_SECRET de Railway
npx wrangler secret put RESEND_API_KEY           # clave de Resend (re_...)
npx wrangler secret put NOTIFY_TO                # correo de la cuenta de Resend
npx wrangler secret list                         # solo nombres: deben salir los 3
cd ..
railway variable set NOTIFIER_URL=<URL_NOTIFIER> --service backend
railway variable set WEBHOOK_SECRET=<secreto> --service backend   # solo si no se puso en el paso 1 de la 001
railway up ./backend --path-as-root --service backend
cd frontend ; vercel --prod ; cd ..
```
Verificación en producción: `curl` 405 y 401 contra `URL_NOTIFIER` (sin secreto); P09 (venta de demostración + «Enviar
resumen», 3 correos en < 2 min); P10 opcional: `railway variable set NOTIFIER_URL=https://notifier-caido.invalid
--service backend`, vender, comprobar resumen, y restaurar `NOTIFIER_URL=<URL_NOTIFIER>`. Anotar en
`docs/despliegue.md` (fecha, comando, URL, resultado; sin claves). Si en Railway falta `WEBHOOK_SECRET` o difiere del
Worker, todos los envíos dan 401 en el Worker y solo se ven en `railway logs --service backend`.

## Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| `NOTIFY_TO` distinto del correo de la cuenta de Resend → 502 siempre | Avisado en la spec y en los pasos; probar con `curl` antes de la demo. |
| `WEBHOOK_SECRET` distinto entre Railway y Worker → 401 silencioso | Paso explícito «el MISMO valor»; mirar `railway logs` tras la primera venta. |
| Pruebas del backend llaman al Worker real por `backend/.env` | Fixture autouse `no_notifier` (005-h). |
| Choque en `Jarvis.jsx`/`client.js` con la 006 y la 004 | Componente propio y líneas fijas (005-i). |
| Correo en spam | Revisar spam antes de declarar fallo. |

## Decisiones

Todas **aplicadas el 2026-12-08 con la recomendación, por instrucción de la persona; pendientes de revisión del otro
integrante**. Copiadas a `references/notificaciones.md`.

- **005-a** — El correo de resumen **lista** los productos en stock bajo con nombre, stock y mínimo (resuelve el
  `[NEEDS CLARIFICATION]` de FR-008).
- **005-b** — `data` del evento `sale`: `{sale_id, created_at, payment_method, total, items: [{name, quantity,
  unit_price, subtotal}]}` (forma propuesta en 003-i); `payment_method` en código y el Worker lo traduce.
- **005-c** — `data` de `daily_summary`: `{date, total, sales_count, low_stock: [{name, stock, min_stock}]}`, calculado
  en la petición con `get_today_summary` + `product_repo.list_low_stock` (todos los activos bajos, por id).
- **005-d** — `POST /api/notifications/daily-summary` responde 202 `{"detail": "Resumen aceptado para envío"}` aunque
  el notificador falte o falle.
- **005-e** — El backend envía solo si `NOTIFIER_URL` **y** `WEBHOOK_SECRET` están definidas; si no, WARNING con el
  evento. Todo fallo (excepción o estado ≠ 202) es WARNING con el tipo y el estado o el nombre de la excepción; sin
  reintentos; nunca el secreto en el log.
- **005-f** — Correos en texto plano con los textos literales de este plan; dinero con `formatCOP` propio (no
  `Intl`); fecha tomada del texto de `created_at`; 502 `Envío fallido` también si Resend no responde.
- **005-g** — Pruebas del Worker con `node --test` sobre `src/mail.ts` (sin dependencias nuevas) + `tsc --noEmit` +
  `curl` a `wrangler dev`.
- **005-h** — `conftest.py` apaga el notificador por defecto (fixture autouse).
- **005-i** — Botón en `SendSummaryButton.jsx`; `Jarvis.jsx` y `client.js` con líneas fijas para no chocar.

## Complexity Tracking

Sin violaciones de la constitution que justificar.
