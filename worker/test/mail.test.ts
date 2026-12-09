import { test } from "node:test";
import assert from "node:assert/strict";
import { buildMail, formatCOP } from "../src/mail.ts";

const SALE = {
  type: "sale",
  data: {
    sale_id: 10,
    created_at: "2026-12-09T09:15:00-05:00",
    payment_method: "efectivo",
    total: 11700,
    items: [
      { name: "Gaseosa 400 ml", quantity: 2, unit_price: 2500, subtotal: 5000 },
      { name: "Papas 45 g", quantity: 1, unit_price: 2200, subtotal: 2200 },
      { name: "Chocolatina", quantity: 3, unit_price: 1500, subtotal: 4500 },
    ],
  },
};

const PAPAS5 = { name: "Papas 45 g", stock: 5, min_stock: 8 };

test("formatCOP", () => {
  assert.equal(formatCOP(0), "$0");
  assert.equal(formatCOP(1500), "$1.500");
  assert.equal(formatCOP(11700), "$11.700");
  assert.equal(formatCOP(86400), "$86.400");
  assert.equal(formatCOP(1234567), "$1.234.567");
});

test("sale del contrato", () => {
  const mail = buildMail(SALE);
  assert.deepEqual(mail, {
    subject: "Venta #10 por $11.700",
    text: [
      "Se registró la venta #10.",
      "Fecha: 2026-12-09 09:15",
      "Pago: Efectivo",
      "",
      "Productos:",
      "- Gaseosa 400 ml x 2: $5.000",
      "- Papas 45 g x 1: $2.200",
      "- Chocolatina x 3: $4.500",
      "",
      "Total: $11.700",
    ].join("\n"),
  });
});

test("low_stock singular y plural", () => {
  assert.deepEqual(buildMail({ type: "low_stock", data: { products: [PAPAS5] } }), {
    subject: "Stock bajo: 1 producto",
    text:
      "Estos productos quedaron en su stock mínimo o por debajo después de una venta:\n" +
      "- Papas 45 g: stock 5, mínimo 8",
  });
  const two = buildMail({
    type: "low_stock",
    data: { products: [PAPAS5, { name: "Galletas", stock: 5, min_stock: 10 }] },
  });
  assert.equal(two?.subject, "Stock bajo: 2 productos");
});

test("daily_summary", () => {
  const full = buildMail({
    type: "daily_summary",
    data: {
      date: "2026-12-09",
      total: 86400,
      sales_count: 9,
      low_stock: [
        { name: "Papas 45 g", stock: 6, min_stock: 8 },
        { name: "Galletas", stock: 5, min_stock: 10 },
      ],
    },
  });
  assert.deepEqual(full, {
    subject: "Resumen del día 2026-12-09: $86.400 en 9 ventas",
    text: [
      "Resumen del día 2026-12-09 (hora de Colombia)",
      "Total vendido: $86.400",
      "Número de ventas: 9",
      "Productos en stock bajo: 2",
      "- Papas 45 g: stock 6, mínimo 8",
      "- Galletas: stock 5, mínimo 10",
    ].join("\n"),
  });

  const empty = buildMail({
    type: "daily_summary",
    data: { date: "2026-12-09", total: 0, sales_count: 0, low_stock: [] },
  });
  assert.equal(empty?.subject, "Resumen del día 2026-12-09: $0 en 0 ventas");
  assert.equal(
    empty?.text,
    [
      "Resumen del día 2026-12-09 (hora de Colombia)",
      "Total vendido: $0",
      "Número de ventas: 0",
      "Productos en stock bajo: 0",
    ].join("\n"),
  );

  const one = buildMail({
    type: "daily_summary",
    data: { date: "2026-12-09", total: 1500, sales_count: 1, low_stock: [] },
  });
  assert.equal(one?.subject, "Resumen del día 2026-12-09: $1.500 en 1 venta");
});

test("eventos inválidos devuelven null", () => {
  const withData = (patch: object) => ({ ...SALE, data: { ...SALE.data, ...patch } });
  assert.equal(buildMail(null), null);
  assert.equal(buildMail({}), null);
  assert.equal(buildMail({ type: "otro", data: {} }), null);
  assert.equal(buildMail(withData({ items: [] })), null);
  assert.equal(buildMail(withData({ payment_method: "bitcoin" })), null);
  assert.equal(buildMail(withData({ total: "11700" })), null);
  assert.equal(buildMail({ type: "low_stock", data: { products: [] } }), null);
  assert.equal(
    buildMail({
      type: "daily_summary",
      data: { date: "9/12/2026", total: 0, sales_count: 0, low_stock: [] },
    }),
    null,
  );
});

test("tildes se conservan", () => {
  const mail = buildMail({
    type: "low_stock",
    data: {
      products: [
        { name: "Café 250 g", stock: 3, min_stock: 4 },
        { name: "Piña", stock: 1, min_stock: 2 },
      ],
    },
  });
  assert.ok(mail?.text.includes("- Café 250 g: stock 3, mínimo 4"));
  assert.ok(mail?.text.includes("- Piña: stock 1, mínimo 2"));
});
