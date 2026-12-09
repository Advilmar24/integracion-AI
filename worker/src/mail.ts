// Arma el asunto y el texto de los correos (spec 005). Archivo puro: sin imports ni acceso a red.

export interface Mail {
  subject: string;
  text: string;
}

interface LowProduct {
  name: string;
  stock: number;
  min_stock: number;
}

type Rec = Record<string, unknown>;

const PAYMENT_LABELS: Record<string, string> = {
  efectivo: "Efectivo",
  tarjeta: "Tarjeta",
  transferencia: "Transferencia",
};

export function formatCOP(n: number): string {
  return "$" + String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

function isObject(v: unknown): v is Rec {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

function isInt(v: unknown, min: number): v is number {
  return typeof v === "number" && Number.isInteger(v) && v >= min;
}

function isName(v: unknown): v is string {
  return typeof v === "string" && v.length > 0;
}

function isProduct(v: unknown): v is LowProduct {
  return isObject(v) && isName(v.name) && isInt(v.stock, 0) && isInt(v.min_stock, 0);
}

function isSaleItem(v: unknown): boolean {
  return (
    isObject(v) &&
    isName(v.name) &&
    isInt(v.quantity, 1) &&
    isInt(v.unit_price, 0) &&
    isInt(v.subtotal, 0)
  );
}

function productLines(products: LowProduct[]): string[] {
  return products.map((p) => `- ${p.name}: stock ${p.stock}, mínimo ${p.min_stock}`);
}

function saleMail(d: Rec): Mail | null {
  if (
    !isInt(d.sale_id, 1) ||
    typeof d.created_at !== "string" ||
    d.created_at.length < 16 ||
    typeof d.payment_method !== "string" ||
    !Object.prototype.hasOwnProperty.call(PAYMENT_LABELS, d.payment_method) ||
    !isInt(d.total, 0) ||
    !Array.isArray(d.items) ||
    d.items.length === 0 ||
    !d.items.every(isSaleItem)
  ) {
    return null;
  }
  const items = d.items as { name: string; quantity: number; subtotal: number }[];
  const lines = [
    `Se registró la venta #${d.sale_id}.`,
    `Fecha: ${d.created_at.slice(0, 10)} ${d.created_at.slice(11, 16)}`,
    `Pago: ${PAYMENT_LABELS[d.payment_method]}`,
    "",
    "Productos:",
    ...items.map((i) => `- ${i.name} x ${i.quantity}: ${formatCOP(i.subtotal)}`),
    "",
    `Total: ${formatCOP(d.total)}`,
  ];
  return { subject: `Venta #${d.sale_id} por ${formatCOP(d.total)}`, text: lines.join("\n") };
}

function lowStockMail(d: Rec): Mail | null {
  if (!Array.isArray(d.products) || d.products.length === 0 || !d.products.every(isProduct)) {
    return null;
  }
  const products = d.products as LowProduct[];
  const n = products.length;
  const lines = [
    "Estos productos quedaron en su stock mínimo o por debajo después de una venta:",
    ...productLines(products),
  ];
  return {
    subject: `Stock bajo: ${n} ${n === 1 ? "producto" : "productos"}`,
    text: lines.join("\n"),
  };
}

function dailySummaryMail(d: Rec): Mail | null {
  if (
    typeof d.date !== "string" ||
    !/^\d{4}-\d{2}-\d{2}$/.test(d.date) ||
    !isInt(d.total, 0) ||
    !isInt(d.sales_count, 0) ||
    !Array.isArray(d.low_stock) ||
    !d.low_stock.every(isProduct)
  ) {
    return null;
  }
  const low = d.low_stock as LowProduct[];
  const lines = [
    `Resumen del día ${d.date} (hora de Colombia)`,
    `Total vendido: ${formatCOP(d.total)}`,
    `Número de ventas: ${d.sales_count}`,
    `Productos en stock bajo: ${low.length}`,
    ...productLines(low),
  ];
  return {
    subject: `Resumen del día ${d.date}: ${formatCOP(d.total)} en ${d.sales_count} ${
      d.sales_count === 1 ? "venta" : "ventas"
    }`,
    text: lines.join("\n"),
  };
}

export function buildMail(event: unknown): Mail | null {
  if (!isObject(event) || !isObject(event.data)) return null;
  switch (event.type) {
    case "sale":
      return saleMail(event.data);
    case "low_stock":
      return lowStockMail(event.data);
    case "daily_summary":
      return dailySummaryMail(event.data);
    default:
      return null;
  }
}
