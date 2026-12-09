// Pruebas del manejador HTTP del Worker sin `wrangler dev`: se llama directo a `fetch`
// con peticiones simuladas y se reemplaza el `fetch` global para fingir a Resend.
// (En este equipo Windows bloquea `workerd.exe`, así que el servidor local no arranca.)
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.ts";

const ENV = { WEBHOOK_SECRET: "secreto-de-prueba", RESEND_API_KEY: "clave-falsa", NOTIFY_TO: "tienda@example.com" };
const URL_WORKER = "http://notifier.local/";
const LOW_STOCK = { type: "low_stock", data: { products: [{ name: "Papas 45 g", stock: 5, min_stock: 8 }] } };
const realFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = realFetch;
});

function post(body: string, secret: string | null = ENV.WEBHOOK_SECRET): Request {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (secret !== null) headers["X-Webhook-Secret"] = secret;
  return new Request(URL_WORKER, { method: "POST", headers, body });
}

test("GET responde 405 «Método no permitido»", async () => {
  const r = await worker.fetch(new Request(URL_WORKER), ENV);
  assert.equal(r.status, 405);
  assert.equal(await r.text(), "Método no permitido");
});

test("POST sin secreto responde 401", async () => {
  const r = await worker.fetch(post(JSON.stringify(LOW_STOCK), null), ENV);
  assert.equal(r.status, 401);
  assert.equal(await r.text(), "No autorizado");
});

test("POST con secreto incorrecto responde 401", async () => {
  const r = await worker.fetch(post(JSON.stringify(LOW_STOCK), "otro"), ENV);
  assert.equal(r.status, 401);
});

test("Worker sin WEBHOOK_SECRET configurado rechaza todo con 401", async () => {
  const r = await worker.fetch(post(JSON.stringify(LOW_STOCK), ""), { ...ENV, WEBHOOK_SECRET: "" });
  assert.equal(r.status, 401);
});

test("cuerpo que no es JSON responde 400 «Evento inválido»", async () => {
  const r = await worker.fetch(post("hola"), ENV);
  assert.equal(r.status, 400);
  assert.equal(await r.text(), "Evento inválido");
});

test("tipo de evento desconocido responde 400", async () => {
  const r = await worker.fetch(post(JSON.stringify({ type: "otro", data: {} })), ENV);
  assert.equal(r.status, 400);
});

test("evento válido llama a Resend con remitente, destino y clave, y responde 202", async () => {
  let llamada: { url: string; init: RequestInit } | null = null;
  globalThis.fetch = (async (url: string, init: RequestInit) => {
    llamada = { url, init };
    return new Response("{}", { status: 200 });
  }) as typeof fetch;

  const r = await worker.fetch(post(JSON.stringify(LOW_STOCK)), ENV);
  assert.equal(r.status, 202);
  assert.ok(llamada, "debió llamar a Resend");
  const { url, init } = llamada!;
  assert.equal(url, "https://api.resend.com/emails");
  assert.equal((init.headers as Record<string, string>).Authorization, "Bearer clave-falsa");
  const enviado = JSON.parse(init.body as string);
  assert.equal(enviado.from, "POS Jarvis <onboarding@resend.dev>");
  assert.deepEqual(enviado.to, ["tienda@example.com"]);
  assert.ok(enviado.subject.length > 0);
  assert.match(enviado.text, /Papas 45 g/);
});

test("Resend responde error → 502 «Envío fallido»", async () => {
  globalThis.fetch = (async () => new Response("{}", { status: 403 })) as typeof fetch;
  const r = await worker.fetch(post(JSON.stringify(LOW_STOCK)), ENV);
  assert.equal(r.status, 502);
  assert.equal(await r.text(), "Envío fallido");
});

test("Resend no responde (error de red) → 502", async () => {
  globalThis.fetch = (async () => {
    throw new TypeError("fetch failed");
  }) as typeof fetch;
  const r = await worker.fetch(post(JSON.stringify(LOW_STOCK)), ENV);
  assert.equal(r.status, 502);
});
