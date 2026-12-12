import { parseCompactCart } from "./checkout.ts";
import { verifyStripeSignature } from "./crypto.ts";
import type { ChargeMode, Env, OrderStatus, WorkerDeps } from "./types.ts";

type StripeEvent = {
  id: string;
  type: string;
  data: {
    object: Record<string, unknown>;
  };
};

function readString(obj: Record<string, unknown>, key: string): string | null {
  const val = obj[key];
  return typeof val === "string" && val.length > 0 ? val : null;
}

function readNumber(obj: Record<string, unknown>, key: string): number | null {
  const val = obj[key];
  return typeof val === "number" && Number.isFinite(val) ? val : null;
}

function readRecord(obj: Record<string, unknown>, key: string): Record<string, unknown> | null {
  const val = obj[key];
  return typeof val === "object" && val !== null && !Array.isArray(val)
    ? (val as Record<string, unknown>)
    : null;
}

function jsonResponse(body: unknown, status: number): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}

function resolveSessionOrderFields(session: Record<string, unknown>): {
  stripeSessionId: string;
  stripeCustomerId: string | null;
  email: string | null;
  name: string | null;
  shippingJson: string | null;
  itemsJson: string;
  amountTotalCents: number;
  currency: string;
  chargeMode: ChargeMode;
  status: OrderStatus;
} | null {
  const stripeSessionId = readString(session, "id");
  if (!stripeSessionId) return null;

  const mode = readString(session, "mode");
  const metadata = readRecord(session, "metadata") ?? {};
  const chargeMode: ChargeMode =
    mode === "setup" || readString(metadata, "charge_mode") === "later" ? "later" : "now";

  const paymentStatus = readString(session, "payment_status");
  let status: OrderStatus;
  if (chargeMode === "later") {
    status = "card_saved";
  } else if (paymentStatus === "paid") {
    status = "paid";
  } else {
    status = "card_saved";
  }

  const customerDetails = readRecord(session, "customer_details");
  const shippingDetails = readRecord(session, "shipping_details") ?? readRecord(session, "collected_information");
  const email =
    (customerDetails ? readString(customerDetails, "email") : null) ?? readString(session, "customer_email");
  const name =
    (shippingDetails ? readString(shippingDetails, "name") : null) ??
    (customerDetails ? readString(customerDetails, "name") : null);

  const shippingJson = shippingDetails ? JSON.stringify(shippingDetails) : null;
  const compactCart = readString(metadata, "cart");
  const items = parseCompactCart(compactCart);
  const itemsJson = JSON.stringify(items);

  const metaTotalRaw = readString(metadata, "amount_total_cents");
  const metaTotal = metaTotalRaw && /^\d+$/.test(metaTotalRaw) ? Number.parseInt(metaTotalRaw, 10) : null;
  const computedTotal = items.reduce((sum, item) => sum + item.line_total_cents, 0);
  const stripeAmount = readNumber(session, "amount_total");
  const amountTotalCents = stripeAmount !== null && stripeAmount > 0 ? stripeAmount : (metaTotal ?? computedTotal);

  const currency = (readString(session, "currency") ?? "usd").toLowerCase();
  const stripeCustomerId = readString(session, "customer");

  return {
    stripeSessionId,
    stripeCustomerId,
    email,
    name,
    shippingJson,
    itemsJson,
    amountTotalCents,
    currency,
    chargeMode,
    status,
  };
}

export async function handleStripeWebhook(
  request: Request,
  env: Env,
  deps: WorkerDeps,
): Promise<Response> {
  const webhookSecret = env.STRIPE_WEBHOOK_SECRET?.trim() ?? "";
  if (!webhookSecret) {
    return jsonResponse({ error: "Webhook secret is not configured." }, 503);
  }

  const payload = await request.text();
  const verification = await verifyStripeSignature({
    payload,
    header: request.headers.get("Stripe-Signature"),
    secret: webhookSecret,
    nowMs: deps.nowMs(),
  });

  if (!verification.ok) {
    return jsonResponse({ error: verification.reason }, 400);
  }

  let event: StripeEvent;
  try {
    const parsed = JSON.parse(payload) as Record<string, unknown>;
    const id = readString(parsed, "id");
    const type = readString(parsed, "type");
    const data = readRecord(parsed, "data");
    const obj = data ? readRecord(data, "object") : null;
    if (!id || !type || !obj) {
      return jsonResponse({ error: "Invalid Stripe event payload." }, 400);
    }
    event = { id, type, data: { object: obj } };
  } catch {
    return jsonResponse({ error: "Malformed JSON webhook payload." }, 400);
  }

  const nowIso = new Date(deps.nowMs()).toISOString();
  const eventInsert = await env.DB.prepare(
    "INSERT OR IGNORE INTO stripe_events (id, type, created_at) VALUES (?, ?, ?)",
  )
    .bind(event.id, event.type, nowIso)
    .run();

  if ((eventInsert.meta.changes ?? 0) === 0) {
    return jsonResponse({ received: true, duplicate: true }, 200);
  }

  if (event.type === "checkout.session.completed") {
    const fields = resolveSessionOrderFields(event.data.object);
    if (fields) {
      await env.DB.prepare(
        `INSERT INTO orders (
          id, stripe_session_id, stripe_customer_id, email, name, shipping,
          items, amount_total_cents, currency, charge_mode, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(stripe_session_id) DO UPDATE SET
          stripe_customer_id = excluded.stripe_customer_id,
          email = excluded.email,
          name = excluded.name,
          shipping = excluded.shipping,
          items = excluded.items,
          amount_total_cents = excluded.amount_total_cents,
          currency = excluded.currency,
          charge_mode = excluded.charge_mode,
          status = excluded.status,
          updated_at = excluded.updated_at`,
      )
        .bind(
          deps.generateId(),
          fields.stripeSessionId,
          fields.stripeCustomerId,
          fields.email,
          fields.name,
          fields.shippingJson,
          fields.itemsJson,
          fields.amountTotalCents,
          fields.currency,
          fields.chargeMode,
          fields.status,
          nowIso,
          nowIso,
        )
        .run();
    }
  } else if (event.type === "checkout.session.async_payment_succeeded") {
    const stripeSessionId = readString(event.data.object, "id");
    if (stripeSessionId) {
      await env.DB.prepare("UPDATE orders SET status = ?, updated_at = ? WHERE stripe_session_id = ?")
        .bind("paid", nowIso, stripeSessionId)
        .run();
    }
  } else if (
    event.type === "checkout.session.async_payment_failed" ||
    event.type === "checkout.session.expired"
  ) {
    const stripeSessionId = readString(event.data.object, "id");
    if (stripeSessionId) {
      await env.DB.prepare("UPDATE orders SET status = ?, updated_at = ? WHERE stripe_session_id = ?")
        .bind("canceled", nowIso, stripeSessionId)
        .run();
    }
  }

  return jsonResponse({ received: true }, 200);
}
