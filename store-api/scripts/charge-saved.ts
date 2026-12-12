import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import type { FetchLike, OrderRecord } from "../src/types.ts";

export type ChargeSavedResult = {
  orderId: string;
  stripeSessionId: string;
  action: "dry_run" | "charged" | "skipped" | "failed";
  paymentIntentId: string | null;
  detail: string;
};

export type ChargeSavedOptions = {
  secretKey: string;
  orders: readonly OrderRecord[];
  dryRun: boolean;
  apiBase?: string;
  fetchImpl?: FetchLike;
};

const DEFAULT_STRIPE_API_BASE = "https://api.stripe.com";

function encodeForm(entries: Record<string, string>): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(entries)) {
    params.append(key, value);
  }
  return params.toString();
}

function extractId(value: unknown): string | null {
  if (typeof value === "string" && value.length > 0) return value;
  if (typeof value === "object" && value !== null) {
    const id = (value as Record<string, unknown>)["id"];
    if (typeof id === "string" && id.length > 0) return id;
  }
  return null;
}

type PaymentMethodResolution =
  | { readonly ok: true; readonly paymentMethodId: string }
  | { readonly ok: false; readonly detail: string };

async function resolveSavedPaymentMethodId(options: {
  apiBase: string;
  secretKey: string;
  fetchImpl: FetchLike;
  stripeSessionId: string;
  stripeCustomerId: string;
}): Promise<PaymentMethodResolution> {
  const headers = { Authorization: `Bearer ${options.secretKey}` };

  if (options.stripeSessionId) {
    const sessionRes = await options.fetchImpl(
      `${options.apiBase}/v1/checkout/sessions/${encodeURIComponent(options.stripeSessionId)}?expand[]=setup_intent`,
      { method: "GET", headers },
    );
    if (sessionRes.ok) {
      const sessionData = (await sessionRes.json().catch(() => null)) as {
        setup_intent?: { payment_method?: unknown } | string | null;
      } | null;
      const setupIntent = sessionData?.setup_intent;
      if (typeof setupIntent === "object" && setupIntent !== null) {
        const fromSetupIntent = extractId(setupIntent.payment_method);
        if (fromSetupIntent) {
          return { ok: true, paymentMethodId: fromSetupIntent };
        }
      }
    }
  }

  const customerRes = await options.fetchImpl(
    `${options.apiBase}/v1/customers/${encodeURIComponent(options.stripeCustomerId)}`,
    { method: "GET", headers },
  );
  if (customerRes.ok) {
    const customerData = (await customerRes.json().catch(() => null)) as {
      invoice_settings?: { default_payment_method?: unknown } | null;
    } | null;
    const defaultPm = extractId(customerData?.invoice_settings?.default_payment_method);
    if (defaultPm) {
      return { ok: true, paymentMethodId: defaultPm };
    }
  }

  const pmRes = await options.fetchImpl(
    `${options.apiBase}/v1/customers/${encodeURIComponent(options.stripeCustomerId)}/payment_methods?limit=10`,
    { method: "GET", headers },
  );
  if (!pmRes.ok) {
    return { ok: false, detail: `Failed to list payment methods (HTTP ${pmRes.status})` };
  }

  const pmData = (await pmRes.json().catch(() => null)) as {
    data?: Array<{ id?: string; type?: string }>;
  } | null;
  const firstUsable = pmData?.data?.find(
    (entry): entry is { id: string; type?: string } => typeof entry.id === "string" && entry.id.length > 0,
  );
  if (!firstUsable) {
    return { ok: false, detail: "No saved payment method found for customer" };
  }

  return { ok: true, paymentMethodId: firstUsable.id };
}

export async function chargeSavedOrders(options: ChargeSavedOptions): Promise<ChargeSavedResult[]> {
  const secretKey = options.secretKey.trim();
  if (!secretKey) {
    throw new Error("STRIPE_SECRET_KEY is required.");
  }

  const apiBase = (options.apiBase ?? DEFAULT_STRIPE_API_BASE).replace(/\/+$/, "");
  const fetchImpl: FetchLike = options.fetchImpl ?? ((input, init) => fetch(input, init));
  const results: ChargeSavedResult[] = [];

  for (const order of options.orders) {
    if (order.status !== "card_saved") {
      results.push({
        orderId: order.id,
        stripeSessionId: order.stripe_session_id,
        action: "skipped",
        paymentIntentId: null,
        detail: `Status is ${order.status}, not card_saved`,
      });
      continue;
    }

    if (!order.stripe_customer_id) {
      results.push({
        orderId: order.id,
        stripeSessionId: order.stripe_session_id,
        action: "skipped",
        paymentIntentId: null,
        detail: "Missing stripe_customer_id",
      });
      continue;
    }

    if (order.amount_total_cents <= 0) {
      results.push({
        orderId: order.id,
        stripeSessionId: order.stripe_session_id,
        action: "skipped",
        paymentIntentId: null,
        detail: "Non-positive amount_total_cents",
      });
      continue;
    }

    if (options.dryRun) {
      results.push({
        orderId: order.id,
        stripeSessionId: order.stripe_session_id,
        action: "dry_run",
        paymentIntentId: null,
        detail: `Would charge ${order.amount_total_cents} ${order.currency} to customer ${order.stripe_customer_id} with Idempotency-Key charge-saved-${order.id}`,
      });
      continue;
    }

    const resolved = await resolveSavedPaymentMethodId({
      apiBase,
      secretKey,
      fetchImpl,
      stripeSessionId: order.stripe_session_id,
      stripeCustomerId: order.stripe_customer_id,
    });
    if (!resolved.ok) {
      results.push({
        orderId: order.id,
        stripeSessionId: order.stripe_session_id,
        action: "failed",
        paymentIntentId: null,
        detail: resolved.detail,
      });
      continue;
    }
    const paymentMethodId = resolved.paymentMethodId;

    const piRes = await fetchImpl(`${apiBase}/v1/payment_intents`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${secretKey}`,
        "Content-Type": "application/x-www-form-urlencoded",
        "Idempotency-Key": `charge-saved-${order.id}`,
      },
      body: encodeForm({
        amount: String(order.amount_total_cents),
        currency: order.currency,
        customer: order.stripe_customer_id,
        payment_method: paymentMethodId,
        confirm: "true",
        off_session: "true",
        "metadata[order_id]": order.id,
        "metadata[stripe_session_id]": order.stripe_session_id,
        "metadata[preorder]": "spring-2027",
      }),
    });

    const piBody = (await piRes.json().catch(() => null)) as {
      id?: string;
      status?: string;
      error?: { message?: string };
    } | null;

    if (!piRes.ok || !piBody?.id) {
      results.push({
        orderId: order.id,
        stripeSessionId: order.stripe_session_id,
        action: "failed",
        paymentIntentId: null,
        detail: piBody?.error?.message ?? `PaymentIntent failed (HTTP ${piRes.status})`,
      });
      continue;
    }

    results.push({
      orderId: order.id,
      stripeSessionId: order.stripe_session_id,
      action: "charged",
      paymentIntentId: piBody.id,
      detail: `PaymentIntent ${piBody.id} (${piBody.status ?? "unknown"})`,
    });
  }

  return results;
}

function extractOrdersFromJson(parsed: unknown): OrderRecord[] {
  if (Array.isArray(parsed)) {
    const first = parsed[0] as Record<string, unknown> | undefined;
    if (first && Array.isArray(first["results"])) {
      return first["results"] as OrderRecord[];
    }
    return parsed as OrderRecord[];
  }
  return [];
}

async function runCli(): Promise<void> {
  const args = process.argv.slice(2);
  const execute = args.includes("--execute");
  const dryRun = !execute;
  const fileIndex = args.indexOf("--orders");
  const filePath = fileIndex >= 0 ? args[fileIndex + 1] : undefined;

  const secretKey = process.env["STRIPE_SECRET_KEY"] ?? "";
  if (!secretKey.trim()) {
    console.error("Error: STRIPE_SECRET_KEY environment variable is required.");
    process.exitCode = 1;
    return;
  }

  if (!filePath) {
    console.error("Usage: STRIPE_SECRET_KEY=... node scripts/charge-saved.ts --orders <orders.json> [--execute]");
    process.exitCode = 1;
    return;
  }

  const raw = await readFile(filePath, "utf8");
  const orders = extractOrdersFromJson(JSON.parse(raw));
  const results = await chargeSavedOrders({
    secretKey,
    orders,
    dryRun,
    apiBase: process.env["STRIPE_API_BASE"] ?? DEFAULT_STRIPE_API_BASE,
  });

  console.log(dryRun ? "Charge saved pre-orders (DRY RUN — pass --execute to charge)" : "Charge saved pre-orders");
  for (const r of results) {
    console.log(`${r.orderId}  ${r.action.padEnd(8)}  ${r.detail}`);
  }
}

const isEntrypoint =
  process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href;

if (isEntrypoint) {
  runCli().catch((err: unknown) => {
    console.error(err instanceof Error ? err.message : String(err));
    process.exitCode = 1;
  });
}
