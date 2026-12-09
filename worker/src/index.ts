import { buildMail } from "./mail.ts";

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

    const event = await req.json().catch(() => null);
    const mail = buildMail(event);
    if (!mail) {
      return new Response("Evento inválido", { status: 400 });
    }

    const type = (event as { type: string }).type;
    let r: Response;
    try {
      r = await fetch("https://api.resend.com/emails", {
        method: "POST",
        headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
        body: JSON.stringify({ from: "POS Jarvis <onboarding@resend.dev>", to: [env.NOTIFY_TO], ...mail }),
      });
    } catch {
      console.log(`Resend no respondió (${type})`);
      return new Response("Envío fallido", { status: 502 });
    }
    if (!r.ok) {
      console.log(`Resend respondió ${r.status} (${type})`);
      return new Response("Envío fallido", { status: 502 });
    }
    return new Response(null, { status: 202 });
  },
};
