export interface Env {
  WEBHOOK_SECRET: string;
  RESEND_API_KEY: string;
  NOTIFY_TO: string;
}

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    if (req.method !== "POST") {
      return new Response("Método no permitido", { status: 405 });
    }

    const secret = req.headers.get("X-Webhook-Secret");
    if (!env.WEBHOOK_SECRET || secret !== env.WEBHOOK_SECRET) {
      return new Response("No autorizado", { status: 401 });
    }

    const event = (await req.json().catch(() => null)) as { type?: unknown } | null;
    if (!event || typeof event.type !== "string") {
      return new Response("Evento inválido", { status: 400 });
    }

    console.log(`Evento recibido: ${event.type}`);
    // Spec 005: aquí se arma y envía el correo con Resend
    return new Response(null, { status: 202 });
  },
};
