import {
  CATALOG_BY_SKU,
  type CatalogItem,
  isSku,
  MAX_DISTINCT_LINES,
  MAX_TOTAL_QTY,
} from "../../site/src/store/catalog.ts";
import type { ChargeMode, Env, OrderItemSnapshot, WorkerDeps } from "./types.ts";

export type ValidatedCartLine = {
  readonly item: CatalogItem;
  readonly qty: number;
  readonly lineTotalCents: number;
};

export type CartValidationResult =
  | { readonly ok: true; readonly lines: readonly ValidatedCartLine[] }
  | { readonly ok: false; readonly error: string };

export type PricingSummary =
  | {
      readonly ok: true;
      readonly lines: readonly ValidatedCartLine[];
      readonly subtotalCents: number;
      readonly totalQty: number;
      readonly currency: "usd";
      readonly sellerAccountId: string | null;
      readonly applicationFeeAmount: number;
    }
  | { readonly ok: false; readonly error: string };

export function validateCartPayload(
  raw: unknown,
  catalog: Readonly<Record<string, CatalogItem>> = CATALOG_BY_SKU,
): CartValidationResult {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) {
    return { ok: false, error: "Request body must be a JSON object." };
  }

  const itemsRaw = (raw as Record<string, unknown>)["items"];
  if (!Array.isArray(itemsRaw) || itemsRaw.length === 0) {
    return { ok: false, error: "Cart must contain at least one item." };
  }

  if (itemsRaw.length > MAX_DISTINCT_LINES) {
    return { ok: false, error: `Cart exceeds maximum of ${MAX_DISTINCT_LINES} distinct items.` };
  }

  const seenSkus = new Set<string>();
  const lines: ValidatedCartLine[] = [];
  let totalQty = 0;

  for (const entry of itemsRaw) {
    if (typeof entry !== "object" || entry === null || Array.isArray(entry)) {
      return { ok: false, error: "Each cart line must be an object with sku and qty." };
    }
    const record = entry as Record<string, unknown>;
    const skuRaw = record["sku"];
    const qtyRaw = record["qty"];

    if (typeof skuRaw !== "string" || !Object.hasOwn(catalog, skuRaw)) {
      return { ok: false, error: `Unknown SKU: ${typeof skuRaw === "string" ? skuRaw : "invalid"}.` };
    }

    const item = catalog[skuRaw];
    if (!item) {
      return { ok: false, error: `Unknown SKU: ${skuRaw}.` };
    }

    if (seenSkus.has(item.sku)) {
      return { ok: false, error: `Duplicate SKU in cart: ${item.sku}.` };
    }
    seenSkus.add(item.sku);

    if (typeof qtyRaw !== "number" || !Number.isInteger(qtyRaw)) {
      return { ok: false, error: `Quantity for ${item.sku} must be a whole integer.` };
    }

    if (qtyRaw < 1 || qtyRaw > item.maxQtyPerOrder) {
      return {
        ok: false,
        error: `Quantity for ${item.sku} must be between 1 and ${item.maxQtyPerOrder}.`,
      };
    }

    totalQty += qtyRaw;
    if (totalQty > MAX_TOTAL_QTY) {
      return { ok: false, error: `Total quantity cannot exceed ${MAX_TOTAL_QTY} units per order.` };
    }

    lines.push({
      item,
      qty: qtyRaw,
      lineTotalCents: item.priceCents * qtyRaw,
    });
  }

  return { ok: true, lines };
}

export function calculatePricing(lines: readonly ValidatedCartLine[]): PricingSummary {
  if (lines.length === 0) {
    return { ok: false, error: "Cart must contain at least one item." };
  }

  let subtotalCents = 0;
  let totalQty = 0;
  const distinctSellers = new Set<string | null>();

  for (const line of lines) {
    subtotalCents += line.lineTotalCents;
    totalQty += line.qty;
    const seller = line.item.sellerAccountId?.trim() || null;
    distinctSellers.add(seller);
  }

  if (distinctSellers.size > 1) {
    return {
      ok: false,
      error: "Items from multiple sellers cannot be checked out in one order yet. Please check out per seller.",
    };
  }

  const [onlySeller] = [...distinctSellers];
  const sellerAccountId = onlySeller ?? null;
  let applicationFeeAmount = 0;

  if (sellerAccountId) {
    for (const line of lines) {
      const feeBps = line.item.platformFeeBps ?? 0;
      if (feeBps > 0) {
        applicationFeeAmount += Math.round((line.lineTotalCents * feeBps) / 10000);
      }
    }
  }

  return {
    ok: true,
    lines,
    subtotalCents,
    totalQty,
    currency: "usd",
    sellerAccountId,
    applicationFeeAmount,
  };
}

export function formatCompactCart(lines: readonly ValidatedCartLine[]): string {
  return lines.map((line) => `${line.item.sku}:${line.qty}`).join(",");
}

export function parseCompactCart(
  compact: string | undefined | null,
  catalog: Readonly<Record<string, CatalogItem>> = CATALOG_BY_SKU,
): OrderItemSnapshot[] {
  if (!compact) return [];
  const snapshots: OrderItemSnapshot[] = [];
  for (const token of compact.split(",")) {
    const trimmed = token.trim();
    if (!trimmed) continue;
    const [skuPart, qtyPart] = trimmed.split(":");
    if (!skuPart || !qtyPart) continue;
    const qty = Number.parseInt(qtyPart, 10);
    if (!Number.isInteger(qty) || qty <= 0) continue;
    if (isSku(skuPart) && catalog[skuPart]) {
      const item = catalog[skuPart];
      snapshots.push({
        sku: item.sku,
        name: item.name,
        qty,
        unit_amount_cents: item.priceCents,
        line_total_cents: item.priceCents * qty,
      });
    } else if (Object.hasOwn(catalog, skuPart) && catalog[skuPart]) {
      const item = catalog[skuPart];
      snapshots.push({
        sku: item.sku,
        name: item.name,
        qty,
        unit_amount_cents: item.priceCents,
        line_total_cents: item.priceCents * qty,
      });
    }
  }
  return snapshots;
}

export function parseChargeMode(raw: string | undefined): ChargeMode {
  return raw?.trim().toLowerCase() === "later" ? "later" : "now";
}

export function parseShippingCountries(raw: string | undefined): string[] {
  const parsed = (raw ?? "US")
    .split(",")
    .map((code) => code.trim().toUpperCase())
    .filter((code) => /^[A-Z]{2}$/.test(code));
  return parsed.length > 0 ? parsed : ["US"];
}

export function buildCheckoutSessionParams(options: {
  pricing: Extract<PricingSummary, { ok: true }>;
  chargeMode: ChargeMode;
  shippingCountries: readonly string[];
  automaticTax: boolean;
  siteUrl: string;
  checkoutRef?: string;
}): URLSearchParams {
  const { pricing, chargeMode, shippingCountries, automaticTax } = options;
  const siteOrigin = options.siteUrl.replace(/\/+$/, "");
  const compactCart = formatCompactCart(pricing.lines);
  const params = new URLSearchParams();

  params.set("mode", chargeMode === "later" ? "setup" : "payment");
  params.set("success_url", `${siteOrigin}/store/success/?session_id={CHECKOUT_SESSION_ID}`);
  params.set(
    "cancel_url",
    options.checkoutRef
      ? `${siteOrigin}/store/cancel/?ref=${encodeURIComponent(options.checkoutRef)}`
      : `${siteOrigin}/store/cancel/`,
  );
  params.set("customer_creation", "always");

  shippingCountries.forEach((country, idx) => {
    params.set(`shipping_address_collection[allowed_countries][${idx}]`, country);
  });

  params.set("metadata[cart]", compactCart);
  params.set("metadata[preorder]", "spring-2027");
  params.set("metadata[charge_mode]", chargeMode);
  params.set("metadata[amount_total_cents]", String(pricing.subtotalCents));
  if (options.checkoutRef) {
    params.set("metadata[checkout_ref]", options.checkoutRef);
    params.set("client_reference_id", options.checkoutRef);
  }

  if (chargeMode === "now") {
    params.set("automatic_tax[enabled]", automaticTax ? "true" : "false");
    params.set("payment_intent_data[metadata][cart]", compactCart);
    params.set("payment_intent_data[metadata][preorder]", "spring-2027");

    pricing.lines.forEach((line, idx) => {
      const prefix = `line_items[${idx}]`;
      params.set(`${prefix}[quantity]`, String(line.qty));
      params.set(`${prefix}[price_data][currency]`, line.item.currency);
      params.set(`${prefix}[price_data][unit_amount]`, String(line.item.priceCents));
      params.set(`${prefix}[price_data][product_data][name]`, line.item.name);
      params.set(
        `${prefix}[price_data][product_data][description]`,
        `${line.item.description} · Pre-order (estimated delivery ${line.item.preorder.ships})`,
      );
      params.set(`${prefix}[price_data][product_data][images][0]`, `${siteOrigin}${line.item.imagePath}`);
      params.set(`${prefix}[price_data][product_data][metadata][sku]`, line.item.sku);
    });

    if (pricing.sellerAccountId) {
      params.set("payment_intent_data[transfer_data][destination]", pricing.sellerAccountId);
      params.set("payment_intent_data[application_fee_amount]", String(pricing.applicationFeeAmount));
    }
  } else {
    params.set("currency", pricing.currency);
    params.set("setup_intent_data[metadata][cart]", compactCart);
    params.set("setup_intent_data[metadata][preorder]", "spring-2027");
    params.set("setup_intent_data[metadata][amount_total_cents]", String(pricing.subtotalCents));
    const dollars = (pricing.subtotalCents / 100).toFixed(pricing.subtotalCents % 100 === 0 ? 0 : 2);
    params.set(
      "custom_text[submit][message]",
      `Pre-order total $${dollars} USD (estimated delivery Spring 2027). Your payment method will be saved and charged before shipment.`,
    );
  }

  return params;
}

function jsonResponse(body: unknown, status: number): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}

export function isAllowedOrigin(originHeader: string | null, siteUrl: string): boolean {
  if (!originHeader) return false;
  try {
    return new URL(originHeader).origin === new URL(siteUrl).origin;
  } catch {
    return false;
  }
}

export const CHECKOUT_REF_PATTERN = /^[A-Za-z0-9_-]{1,64}$/;
export const IDEMPOTENCY_KEY_PATTERN = /^[A-Za-z0-9_-]{8,128}$/;

export type CheckoutRefResult =
  | { readonly ok: true; readonly ref: string | null }
  | { readonly ok: false; readonly error: string };

/** Optional client-supplied funnel correlation id: letters, digits, "_" or "-", max 64 chars. */
export function parseCheckoutRef(raw: unknown): CheckoutRefResult {
  if (raw === undefined || raw === null) {
    return { ok: true, ref: null };
  }
  if (typeof raw !== "string" || !CHECKOUT_REF_PATTERN.test(raw)) {
    return {
      ok: false,
      error: "checkout_ref must be 1-64 characters of letters, digits, hyphens, or underscores.",
    };
  }
  return { ok: true, ref: raw };
}

export type IdempotencyKeyResult =
  | { readonly ok: true; readonly key: string | null }
  | { readonly ok: false; readonly error: string };

/** Optional client-supplied checkout attempt idempotency key (independent of telemetry). */
export function parseIdempotencyKey(raw: unknown): IdempotencyKeyResult {
  if (raw === undefined || raw === null) {
    return { ok: true, key: null };
  }
  if (typeof raw !== "string" || !IDEMPOTENCY_KEY_PATTERN.test(raw)) {
    return {
      ok: false,
      error: "idempotency_key must be 8-128 characters of letters, digits, hyphens, or underscores.",
    };
  }
  return { ok: true, key: raw };
}

export async function handleCheckout(
  request: Request,
  env: Env,
  deps: WorkerDeps,
  rateLimiter: Map<string, number[]>,
): Promise<Response> {
  if (!isAllowedOrigin(request.headers.get("Origin"), env.SITE_URL)) {
    return jsonResponse({ error: "Cross-origin checkout requests are not allowed." }, 403);
  }

  const clientIp = request.headers.get("CF-Connecting-IP") ?? "unknown";
  const now = deps.nowMs();
  const windowStart = now - 60_000;
  const recent = (rateLimiter.get(clientIp) ?? []).filter((ts) => ts > windowStart);
  if (recent.length >= deps.rateLimitMaxPerMinute) {
    return jsonResponse({ error: "Too many checkout requests. Please wait a moment and try again." }, 429);
  }
  recent.push(now);
  rateLimiter.set(clientIp, recent);

  const secretKey = env.STRIPE_SECRET_KEY?.trim() ?? "";
  if (!secretKey) {
    return jsonResponse({ error: "Store checkout is not configured yet." }, 503);
  }

  let parsedBody: unknown;
  try {
    parsedBody = await request.json();
  } catch {
    return jsonResponse({ error: "Invalid JSON body." }, 400);
  }

  const validation = validateCartPayload(parsedBody);
  if (!validation.ok) {
    return jsonResponse({ error: validation.error }, 400);
  }

  const pricing = calculatePricing(validation.lines);
  if (!pricing.ok) {
    return jsonResponse({ error: pricing.error }, 400);
  }

  const refResult = parseCheckoutRef((parsedBody as Record<string, unknown>)["checkout_ref"]);
  if (!refResult.ok) {
    return jsonResponse({ error: refResult.error }, 400);
  }
  const checkoutRef = refResult.ref ?? deps.generateId();

  const idemResult = parseIdempotencyKey((parsedBody as Record<string, unknown>)["idempotency_key"]);
  if (!idemResult.ok) {
    return jsonResponse({ error: idemResult.error }, 400);
  }
  const idempotencyKey = idemResult.key;

  const chargeMode = parseChargeMode(env.PREORDER_CHARGE_MODE);
  const shippingCountries = parseShippingCountries(env.SHIPPING_COUNTRIES);
  const automaticTax = env.AUTOMATIC_TAX.trim().toLowerCase() === "true";

  const params = buildCheckoutSessionParams({
    pricing,
    chargeMode,
    shippingCountries,
    automaticTax,
    siteUrl: env.SITE_URL,
    checkoutRef,
  });

  const headers: Record<string, string> = {
    Authorization: `Bearer ${secretKey}`,
    "Content-Type": "application/x-www-form-urlencoded",
  };
  if (idempotencyKey) {
    headers["Idempotency-Key"] = idempotencyKey;
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), deps.stripeTimeoutMs);
  let stripeRes: Response;
  try {
    stripeRes = await deps.fetchImpl(`${deps.stripeApiBase}/v1/checkout/sessions`, {
      method: "POST",
      headers,
      body: params.toString(),
      signal: controller.signal,
    });
  } catch (err) {
    const isAbort =
      controller.signal.aborted ||
      (err instanceof Error && (err.name === "AbortError" || err.name === "TimeoutError"));
    return jsonResponse(
      {
        error: isAbort
          ? "Checkout provider timed out. Your cart is saved — please try again."
          : "Unable to reach checkout provider. Your cart is saved — please try again.",
      },
      isAbort ? 503 : 502,
    );
  } finally {
    clearTimeout(timeoutId);
  }

  let stripeData: unknown = null;
  try {
    stripeData = await stripeRes.json();
  } catch {
    stripeData = null;
  }

  if (!stripeRes.ok) {
    return jsonResponse({ error: "Unable to create checkout session. Please try again." }, 502);
  }

  const url =
    typeof stripeData === "object" && stripeData !== null
      ? (stripeData as Record<string, unknown>)["url"]
      : null;

  if (typeof url !== "string" || !url.startsWith("https://")) {
    return jsonResponse({ error: "Checkout provider did not return a valid session URL." }, 502);
  }

  const sessionIdRaw =
    typeof stripeData === "object" && stripeData !== null
      ? (stripeData as Record<string, unknown>)["id"]
      : null;
  const sessionId = typeof sessionIdRaw === "string" && sessionIdRaw.length > 0 ? sessionIdRaw : null;

  if (sessionId) {
    // Best effort: a logging failure must never block the customer from reaching Stripe.
    try {
      const nowIso = new Date(deps.nowMs()).toISOString();
      await env.DB.prepare(
        `INSERT INTO checkout_sessions (
          checkout_ref, stripe_session_id, status, payment_status, items,
          amount_total_cents, currency, charge_mode, created_at, updated_at
        ) VALUES (?, ?, 'created', NULL, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(stripe_session_id) DO UPDATE SET
          checkout_ref = excluded.checkout_ref,
          status = 'created',
          payment_status = NULL,
          items = excluded.items,
          amount_total_cents = excluded.amount_total_cents,
          currency = excluded.currency,
          charge_mode = excluded.charge_mode,
          created_at = excluded.created_at,
          updated_at = excluded.updated_at,
          completed_at = NULL,
          expired_at = NULL`,
      )
        .bind(
          checkoutRef,
          sessionId,
          formatCompactCart(pricing.lines),
          pricing.subtotalCents,
          pricing.currency,
          chargeMode,
          nowIso,
          nowIso,
        )
        .run();
    } catch {
      // Ignore: funnel logging is secondary to checkout itself.
    }
  }

  return jsonResponse(
    sessionId ? { url, checkout_ref: checkoutRef, session_id: sessionId } : { url, checkout_ref: checkoutRef },
    200,
  );
}
