import { constantTimeEqual } from "./crypto.ts";
import type { Env, OrderRecord } from "./types.ts";

const CSV_COLUMNS: readonly (keyof OrderRecord)[] = [
  "id",
  "stripe_session_id",
  "stripe_customer_id",
  "email",
  "name",
  "shipping",
  "items",
  "amount_total_cents",
  "currency",
  "charge_mode",
  "status",
  "created_at",
  "updated_at",
];

export function escapeCsvCell(value: string | number | null | undefined): string {
  if (value === null || value === undefined) return "";
  const str = String(value);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function ordersToCsv(orders: readonly OrderRecord[]): string {
  const lines: string[] = [CSV_COLUMNS.join(",")];
  for (const order of orders) {
    lines.push(CSV_COLUMNS.map((col) => escapeCsvCell(order[col])).join(","));
  }
  return `${lines.join("\r\n")}\r\n`;
}

export async function handleAdminOrdersCsv(request: Request, env: Env): Promise<Response> {
  const expectedToken = env.ADMIN_TOKEN?.trim() ?? "";
  if (!expectedToken) {
    return new Response(JSON.stringify({ error: "Admin token is not configured." }), {
      status: 503,
      headers: { "Content-Type": "application/json; charset=utf-8" },
    });
  }

  const provided = request.headers.get("X-Admin-Token")?.trim() ?? "";
  if (!provided || !constantTimeEqual(provided, expectedToken)) {
    return new Response(JSON.stringify({ error: "Unauthorized." }), {
      status: 401,
      headers: { "Content-Type": "application/json; charset=utf-8" },
    });
  }

  const result = await env.DB.prepare(
    `SELECT id, stripe_session_id, stripe_customer_id, email, name, shipping,
            items, amount_total_cents, currency, charge_mode, status, created_at, updated_at
     FROM orders
     ORDER BY created_at DESC`,
  ).all<OrderRecord>();

  const csv = ordersToCsv(result.results);
  return new Response(csv, {
    status: 200,
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": 'attachment; filename="rockingrigs-orders.csv"',
      "Cache-Control": "no-store",
    },
  });
}
