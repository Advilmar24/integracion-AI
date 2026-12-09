# Notificaciones con Cloudflare (Worker `notifier` + Resend)

El backend envía el evento al Worker en segundo plano (hilo aparte, después del commit) y timeout de 5 s. Si `NOTIFIER_URL` está vacía, solo
registra el evento en el log (útil en local y en pruebas).

## Eventos
| type | Cuándo | Contenido (`data`) |
|---|---|---|
| `sale` | Cada venta confirmada | número de venta, productos, total y pago |
| `low_stock` | Una venta deja uno o más productos en su mínimo o por debajo | `products: [{name, stock, min_stock}]` |
| `daily_summary` | Botón «Enviar resumen» (`POST /api/notifications/daily-summary`) | fecha, total, número de ventas, stock bajo |

## Contrato
```
POST {NOTIFIER_URL}
X-Webhook-Secret: <WEBHOOK_SECRET>
{ "type": "low_stock",
  "data": { "products": [ {"name": "Papas 45 g", "stock": 5, "min_stock": 8} ] } }
```
Respuestas: 202 enviado · 400 evento inválido · 401 secreto incorrecto · 405 método · 502 falló Resend.

## `data` exacta por tipo (spec 005, decisiones 005-a a 005-d)
Aplicadas el 2026-12-08 con la recomendación, por instrucción de la persona; pendientes de revisión del otro
integrante. Detalle y textos de los correos en `specs/005-notificaciones-correo/plan.md`.
```json
{ "type": "sale", "data": {
    "sale_id": 10, "created_at": "2026-12-09T09:15:00-05:00", "payment_method": "efectivo", "total": 11700,
    "items": [ {"name": "Gaseosa 400 ml", "quantity": 2, "unit_price": 2500, "subtotal": 5000},
               {"name": "Papas 45 g", "quantity": 1, "unit_price": 2200, "subtotal": 2200},
               {"name": "Chocolatina", "quantity": 3, "unit_price": 1500, "subtotal": 4500} ] } }
{ "type": "low_stock", "data": { "products": [ {"name": "Papas 45 g", "stock": 5, "min_stock": 8} ] } }
{ "type": "daily_summary", "data": { "date": "2026-12-09", "total": 86400, "sales_count": 9,
    "low_stock": [ {"name": "Papas 45 g", "stock": 6, "min_stock": 8}, {"name": "Galletas", "stock": 5, "min_stock": 10} ] } }
```
- 005-b `sale`: `payment_method` es el código; el Worker lo muestra como `Efectivo`/`Tarjeta`/`Transferencia`.
- `low_stock` de una venta: solo productos de esa venta que quedaron con `stock <= min_stock`; solo si hay alguno.
- 005-a / 005-c `daily_summary`: el correo **lista** todos los productos activos en stock bajo (nombre, stock y
  mínimo, por id; misma fuente que `low_stock_count`). "Hoy" en America/Bogota. Se calcula en la petición; en segundo
  plano solo se envía.
- 005-d `POST /api/notifications/daily-summary` → 202 `{"detail": "Resumen aceptado para envío"}`, aunque el Worker
  falle o `NOTIFIER_URL` esté vacía. 401 sin clave.
- 005-e El backend envía solo si `NOTIFIER_URL` y `WEBHOOK_SECRET` están definidas; fallos y estados ≠ 202 van al log
  como WARNING, sin reintentos y sin el secreto.
- 005-f Cuerpo del 502: `Envío fallido` (también si Resend no responde). Correo en texto plano.

## Worker de referencia (`worker/src/index.ts`)
```ts
export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    if (req.method !== "POST") return new Response("Método no permitido", { status: 405 });
    if (req.headers.get("X-Webhook-Secret") !== env.WEBHOOK_SECRET)
      return new Response("No autorizado", { status: 401 });
    const event = await req.json().catch(() => null);
    const mail = buildMail(event);        // devuelve {subject, text} o null
    if (!mail) return new Response("Evento inválido", { status: 400 });
    const r = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
      body: JSON.stringify({ from: "POS Jarvis <onboarding@resend.dev>", to: [env.NOTIFY_TO], ...mail }),
    });
    return new Response(null, { status: r.ok ? 202 : 502 });
  },
};
```
`buildMail` arma asunto y texto en español con valores en pesos (formato `$86.400`).

## Avisos
- Con el remitente de prueba `onboarding@resend.dev`, Resend **solo entrega al correo de la cuenta de Resend**:
  `NOTIFY_TO` debe ser ese correo. Revisar spam.
- Secretos del Worker con `npx wrangler secret put` (producción) y `.dev.vars` (local, fuera de Git).
- `wrangler.toml`: `name = "notifier"`, `main = "src/index.ts"`, `compatibility_date` reciente.
