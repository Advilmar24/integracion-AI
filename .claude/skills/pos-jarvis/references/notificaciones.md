# Notificaciones con Cloudflare (Worker `notifier` + Resend)

El backend envía el evento al Worker con `BackgroundTasks` y timeout de 5 s. Si `NOTIFIER_URL` está vacía, solo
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
