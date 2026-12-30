import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { CATALOG_BY_SKU, type CatalogItem } from "../../site/src/store/catalog.ts";
import { chargeSavedOrders } from "../scripts/charge-saved.ts";
import { escapeCsvCell, ordersToCsv } from "./admin.ts";
import {
  buildCheckoutSessionParams,
  calculatePricing,
  parseCheckoutRef,
  validateCartPayload,
} from "./checkout.ts";
import { computeStripeHmacHex, verifyStripeSignature } from "./crypto.ts";
import { createStoreWorker } from "./index.ts";
import type {
  D1AllResult,
  D1DatabaseLike,
  D1PreparedStatementLike,
  D1RunResult,
  Env,
  FetchLike,
  OrderRecord,
} from "./types.ts";

type CheckoutSessionRow = {
  stripe_session_id: string;
  checkout_ref: string;
  status: "created" | "completed" | "expired";
  payment_status: string | null;
  items: string | null;
  amount_total_cents: number | null;
  currency: string | null;
  charge_mode: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  expired_at: string | null;
};

class InMemoryD1 implements D1DatabaseLike {
  readonly events = new Map<string, { id: string; type: string; created_at: string }>();
  readonly orders = new Map<string, OrderRecord>();
  readonly checkoutSessions = new Map<string, CheckoutSessionRow>();
  failCheckoutSessionWrites = false;
  failOrderWrites = false;

  async batch(statements: readonly D1PreparedStatementLike[]): Promise<D1RunResult[]> {
    const eventsSnap = new Map(this.events);
    const ordersSnap = new Map(this.orders);
    const sessionsSnap = new Map(this.checkoutSessions);
    try {
      const results: D1RunResult[] = [];
      for (const s of statements) {
        results.push(await s.run());
      }
      return results;
    } catch (err) {
      this.events.clear();
      for (const [k, v] of eventsSnap) this.events.set(k, v);
      this.orders.clear();
      for (const [k, v] of ordersSnap) this.orders.set(k, v);
      this.checkoutSessions.clear();
      for (const [k, v] of sessionsSnap) this.checkoutSessions.set(k, v);
      throw err;
    }
  }

  prepare(query: string): D1PreparedStatementLike {
    const db = this;
    let bindings: unknown[] = [];
    const normalized = query.replace(/\s+/g, " ").trim();

    const stmt: D1PreparedStatementLike = {
      bind(...values: unknown[]): D1PreparedStatementLike {
        bindings = values;
        return stmt;
      },
      async run(): Promise<D1RunResult> {
        if (normalized.startsWith("INSERT OR IGNORE INTO stripe_events")) {
          const [id, type, createdAt] = bindings as [string, string, string];
          if (db.events.has(id)) {
            return { success: true, meta: { changes: 0 } };
          }
          db.events.set(id, { id, type, created_at: createdAt });
          return { success: true, meta: { changes: 1 } };
        }

        if (normalized.startsWith("INSERT INTO stripe_events")) {
          const [id, type, createdAt] = bindings as [string, string, string];
          if (db.events.has(id)) {
            throw new Error("D1_ERROR: UNIQUE constraint failed: stripe_events.id");
          }
          db.events.set(id, { id, type, created_at: createdAt });
          return { success: true, meta: { changes: 1 } };
        }

        if (normalized.startsWith("INSERT INTO orders")) {
          if (db.failOrderWrites) throw new Error("D1 orders write failed");
          const [
            id,
            stripeSessionId,
            stripeCustomerId,
            email,
            name,
            shipping,
            items,
            amountTotalCents,
            currency,
            chargeMode,
            status,
            createdAt,
            updatedAt,
          ] = bindings as [
            string,
            string,
            string | null,
            string | null,
            string | null,
            string | null,
            string,
            number,
            string,
            OrderRecord["charge_mode"],
            OrderRecord["status"],
            string,
            string,
          ];
          const existing = db.orders.get(stripeSessionId);
          db.orders.set(stripeSessionId, {
            id: existing?.id ?? id,
            stripe_session_id: stripeSessionId,
            stripe_customer_id: stripeCustomerId,
            email,
            name,
            shipping,
            items,
            amount_total_cents: amountTotalCents,
            currency,
            charge_mode: chargeMode,
            status,
            created_at: existing?.created_at ?? createdAt,
            updated_at: updatedAt,
          });
          return { success: true, meta: { changes: 1 } };
        }

        if (normalized.startsWith("INSERT INTO checkout_sessions")) {
          if (db.failCheckoutSessionWrites) throw new Error("D1 unavailable");
          const [
            stripeSessionId,
            checkoutRef,
            status,
            paymentStatus,
            items,
            amountTotalCents,
            currency,
            chargeMode,
            createdAt,
            updatedAt,
            completedAt,
            expiredAt,
          ] = bindings as [
            string,
            string,
            CheckoutSessionRow["status"],
            string | null,
            string | null,
            number | null,
            string | null,
            string | null,
            string,
            string,
            string | null,
            string | null,
          ];
          const createdByCheckout = normalized.startsWith("INSERT INTO checkout_sessions ( checkout_ref,");
          if (createdByCheckout) {
            // Checkout binds (checkout_ref, stripe_session_id, items, amount, currency, charge_mode, created, updated).
            const [ref, sid, cart, amount, cur, mode, created, updated] = bindings as [
              string, string, string, number, string, string, string, string,
            ];
            const prior = db.checkoutSessions.get(sid);
            db.checkoutSessions.set(sid, {
              stripe_session_id: sid,
              checkout_ref: ref,
              status: "created",
              payment_status: null,
              items: cart,
              amount_total_cents: amount,
              currency: cur,
              charge_mode: mode,
              created_at: prior?.created_at ?? created,
              updated_at: updated,
              completed_at: null,
              expired_at: null,
            });
            return { success: true, meta: { changes: 1 } };
          }
          const existing = db.checkoutSessions.get(stripeSessionId);
          if (!existing) {
            db.checkoutSessions.set(stripeSessionId, {
              stripe_session_id: stripeSessionId,
              checkout_ref: checkoutRef,
              status,
              payment_status: paymentStatus,
              items,
              amount_total_cents: amountTotalCents,
              currency,
              charge_mode: chargeMode,
              created_at: createdAt,
              updated_at: updatedAt,
              completed_at: completedAt,
              expired_at: expiredAt,
            });
            return { success: true, meta: { changes: 1 } };
          }
          const fromWebhook = normalized.includes("excluded.status");
          db.checkoutSessions.set(stripeSessionId, {
            ...existing,
            checkout_ref:
              fromWebhook && checkoutRef === stripeSessionId ? existing.checkout_ref : checkoutRef,
            status: fromWebhook
              ? existing.status === "completed" && status === "expired"
                ? "completed"
                : status
              : "created",
            payment_status: fromWebhook ? (paymentStatus ?? existing.payment_status) : null,
            items: fromWebhook ? (items ?? existing.items) : items,
            amount_total_cents: fromWebhook
              ? (amountTotalCents ?? existing.amount_total_cents)
              : amountTotalCents,
            currency: fromWebhook ? (currency ?? existing.currency) : currency,
            charge_mode: fromWebhook ? (chargeMode ?? existing.charge_mode) : chargeMode,
            created_at: fromWebhook ? existing.created_at : createdAt,
            updated_at: updatedAt,
            completed_at: fromWebhook ? (existing.completed_at ?? completedAt) : null,
            expired_at: fromWebhook ? (expiredAt ?? existing.expired_at) : null,
          });
          return { success: true, meta: { changes: 1 } };
        }

        if (normalized.startsWith("UPDATE orders SET status = ?")) {
          const [status, updatedAt, stripeSessionId] = bindings as [
            OrderRecord["status"],
            string,
            string,
          ];
          const existing = db.orders.get(stripeSessionId);
          if (!existing) return { success: true, meta: { changes: 0 } };
          db.orders.set(stripeSessionId, {
            ...existing,
            status,
            updated_at: updatedAt,
          });
          return { success: true, meta: { changes: 1 } };
        }

        throw new Error(`Unhandled mock D1 run query: ${normalized}`);
      },
      async all<T = Record<string, unknown>>(): Promise<D1AllResult<T>> {
        if (normalized.startsWith("SELECT id FROM stripe_events")) {
          const [id] = bindings as [string];
          const found = db.events.get(id);
          return { results: (found ? [{ id: found.id }] : []) as unknown as T[], success: true };
        }
        if (normalized.startsWith("SELECT id, stripe_session_id")) {
          const rows = [...db.orders.values()].sort((a, b) =>
            b.created_at.localeCompare(a.created_at),
          );
          return { results: rows as unknown as T[], success: true };
        }
        throw new Error(`Unhandled mock D1 all query: ${normalized}`);
      },
      async first<T = Record<string, unknown>>(): Promise<T | null> {
        const res = await stmt.all<T>();
        return res.results[0] ?? null;
      },
    };
    return stmt;
  }
}

function makeEnv(db: D1DatabaseLike, overrides?: Partial<Env>): Env {
  return {
    DB: db,
    PREORDER_CHARGE_MODE: "now",
    SHIPPING_COUNTRIES: "US",
    AUTOMATIC_TAX: "false",
    SITE_URL: "https://rockingrigs.com",
    STRIPE_SECRET_KEY: "sk_test_mock_key",
    STRIPE_WEBHOOK_SECRET: "whsec_test_secret",
    ADMIN_TOKEN: "admin-secret-token-123",
    ...overrides,
  };
}

describe("cart validation and price math", () => {
  it("rejects unknown SKUs, invalid quantities, duplicates, and line/total caps", () => {
    const unknown = validateCartPayload({ items: [{ sku: "RR-NOPE", qty: 1 }] });
    assert.equal(unknown.ok, false);

    const zeroQty = validateCartPayload({ items: [{ sku: "RR-KIT-STARTER", qty: 0 }] });
    assert.equal(zeroQty.ok, false);

    const floatQty = validateCartPayload({ items: [{ sku: "RR-KIT-STARTER", qty: 1.5 }] });
    assert.equal(floatQty.ok, false);

    const overMaxQty = validateCartPayload({ items: [{ sku: "RR-KIT-STARTER", qty: 21 }] });
    assert.equal(overMaxQty.ok, false);

    const duplicate = validateCartPayload({
      items: [
        { sku: "RR-BASE-BOARD", qty: 1 },
        { sku: "RR-BASE-BOARD", qty: 2 },
      ],
    });
    assert.equal(duplicate.ok, false);

    const overTotalQty = validateCartPayload({
      items: [
        { sku: "RR-BASE-BOARD", qty: 20 },
        { sku: "RR-ADDON-LOADER", qty: 20 },
        { sku: "RR-ADDON-DUMP", qty: 11 },
      ],
    });
    assert.equal(overTotalQty.ok, false);

    for (const removedSku of [
      "RR-BASE-MOTORS",
      "RR-BASE-HARDWARE",
      "RR-BASE-WOOD",
      "RR-BASE-PRINT",
      "RR-DRIVE-WHEELS",
      "RR-REMOTE-BOARD",
      "RR-REMOTE-SHELL",
      "RR-KIT-BASE-TRACKS",
    ]) {
      const removed = validateCartPayload({ items: [{ sku: removedSku, qty: 1 }] });
      assert.equal(removed.ok, false);
    }

    const fakeCatalog: Record<string, CatalogItem> = {};
    const tooManyLines: { sku: string; qty: number }[] = [];
    for (let i = 0; i < 21; i++) {
      const sku = `RR-TEST-${i}`;
      fakeCatalog[sku] = { ...CATALOG_BY_SKU["RR-BASE-BOARD"], sku: sku as CatalogItem["sku"] };
      tooManyLines.push({ sku, qty: 1 });
    }
    const linesErr = validateCartPayload({ items: tooManyLines }, fakeCatalog);
    assert.equal(linesErr.ok, false);
  });

  it("ignores client-supplied prices and calculates authoritative kit & component totals", () => {
    const validated = validateCartPayload({
      items: [
        { sku: "RR-KIT-STARTER", qty: 1, priceCents: 1, price: 0 },
        { sku: "RR-KIT-BASE-WHEELS", qty: 2, unit_amount: 5 },
        { sku: "RR-BASE-BOARD", qty: 1, unit_amount: 10 },
        { sku: "RR-DRIVE-TRACKS", qty: 1 },
        { sku: "RR-ADDON-LOADER", qty: 1 },
      ],
    });
    assert.equal(validated.ok, true);
    if (!validated.ok) return;

    const pricing = calculatePricing(validated.lines);
    assert.equal(pricing.ok, true);
    if (!pricing.ok) return;
    assert.equal(pricing.subtotalCents, 19900 + 2 * 12500 + 7900 + 1900 + 2900);
    assert.equal(pricing.totalQty, 6);
    assert.equal(pricing.sellerAccountId, null);
    assert.equal(pricing.applicationFeeAmount, 0);
  });

  it("computes marketplace Connect fees for single-seller carts and rejects mixed sellers", () => {
    const sellerCatalog: Record<string, CatalogItem> = {
      ...CATALOG_BY_SKU,
      "RR-ADDON-LOADER": {
        ...CATALOG_BY_SKU["RR-ADDON-LOADER"],
        sellerAccountId: "acct_maker_1",
        platformFeeBps: 1250,
      },
      "RR-ADDON-DUMP": {
        ...CATALOG_BY_SKU["RR-ADDON-DUMP"],
        sellerAccountId: "acct_maker_1",
        platformFeeBps: 1000,
      },
      "RR-ADDON-FORKLIFT": {
        ...CATALOG_BY_SKU["RR-ADDON-FORKLIFT"],
        sellerAccountId: "acct_maker_2",
        platformFeeBps: 1000,
      },
    };

    const singleSeller = validateCartPayload(
      {
        items: [
          { sku: "RR-ADDON-LOADER", qty: 2 },
          { sku: "RR-ADDON-DUMP", qty: 1 },
        ],
      },
      sellerCatalog,
    );
    assert.equal(singleSeller.ok, true);
    if (!singleSeller.ok) return;

    const singlePricing = calculatePricing(singleSeller.lines);
    assert.equal(singlePricing.ok, true);
    if (!singlePricing.ok) return;
    assert.equal(singlePricing.sellerAccountId, "acct_maker_1");
    assert.equal(singlePricing.applicationFeeAmount, Math.round((5800 * 1250) / 10000) + Math.round((2900 * 1000) / 10000));

    const params = buildCheckoutSessionParams({
      pricing: singlePricing,
      chargeMode: "now",
      shippingCountries: ["US"],
      automaticTax: false,
      siteUrl: "https://rockingrigs.com",
    });
    assert.equal(params.get("payment_intent_data[transfer_data][destination]"), "acct_maker_1");
    assert.equal(
      params.get("payment_intent_data[application_fee_amount]"),
      String(singlePricing.applicationFeeAmount),
    );

    const mixedSeller = validateCartPayload(
      {
        items: [
          { sku: "RR-ADDON-LOADER", qty: 1 },
          { sku: "RR-ADDON-FORKLIFT", qty: 1 },
        ],
      },
      sellerCatalog,
    );
    assert.equal(mixedSeller.ok, true);
    if (!mixedSeller.ok) return;
    const mixedPricing = calculatePricing(mixedSeller.lines);
    assert.equal(mixedPricing.ok, false);

    const mixedWithPlatform = validateCartPayload(
      {
        items: [
          { sku: "RR-ADDON-LOADER", qty: 1 },
          { sku: "RR-KIT-STARTER", qty: 1 },
        ],
      },
      sellerCatalog,
    );
    assert.equal(mixedWithPlatform.ok, true);
    if (!mixedWithPlatform.ok) return;
    assert.equal(calculatePricing(mixedWithPlatform.lines).ok, false);
  });
});

describe("POST /api/checkout", () => {
  it("builds Stripe payment mode session params and enforces same-origin", async () => {
    const captured: { url: string; body: URLSearchParams; auth: string | null }[] = [];
    const mockFetch: FetchLike = async (input, init) => {
      const headers = new Headers(init?.headers);
      captured.push({
        url: input,
        body: new URLSearchParams(typeof init?.body === "string" ? init.body : ""),
        auth: headers.get("Authorization"),
      });
      return new Response(JSON.stringify({ id: "cs_test_123", url: "https://checkout.stripe.com/c/pay/cs_test_123" }), {
        status: 200,
      });
    };

    const db = new InMemoryD1();
    const env = makeEnv(db, {
      PREORDER_CHARGE_MODE: "now",
      SHIPPING_COUNTRIES: "US,CA",
      AUTOMATIC_TAX: "true",
    });
    const worker = createStoreWorker({ fetchImpl: mockFetch, nowMs: () => 1_700_000_000_000 });

    const crossOrigin = await worker.fetch(
      new Request("https://rockingrigs.com/api/checkout", {
        method: "POST",
        headers: { Origin: "https://evil.example", "Content-Type": "application/json" },
        body: JSON.stringify({ items: [{ sku: "RR-KIT-STARTER", qty: 1 }] }),
      }),
      env,
    );
    assert.equal(crossOrigin.status, 403);

    const okRes = await worker.fetch(
      new Request("https://rockingrigs.com/api/checkout", {
        method: "POST",
        headers: { Origin: "https://rockingrigs.com", "Content-Type": "application/json" },
        body: JSON.stringify({
          items: [
            { sku: "RR-KIT-STARTER", qty: 1, priceCents: 1 },
            { sku: "RR-ADDON-LOADER", qty: 2 },
          ],
        }),
      }),
      env,
    );

    assert.equal(okRes.status, 200);
    const json = (await okRes.json()) as { url: string };
    assert.equal(json.url, "https://checkout.stripe.com/c/pay/cs_test_123");
    const generated = json as { url: string; checkout_ref: string; session_id: string };
    assert.match(generated.checkout_ref, /^[A-Za-z0-9_-]{1,64}$/);
    assert.equal(generated.session_id, "cs_test_123");
    assert.equal(captured.length, 1);

    const sent = captured[0];
    assert.ok(sent);
    assert.equal(sent.url, "https://api.stripe.com/v1/checkout/sessions");
    assert.equal(sent.auth, "Bearer sk_test_mock_key");
    assert.equal(sent.body.get("mode"), "payment");
    assert.equal(sent.body.get("line_items[0][quantity]"), "1");
    assert.equal(sent.body.get("line_items[0][price_data][unit_amount]"), "19900");
    assert.equal(sent.body.get("line_items[0][price_data][product_data][metadata][sku]"), "RR-KIT-STARTER");
    assert.equal(sent.body.get("line_items[1][quantity]"), "2");
    assert.equal(sent.body.get("line_items[1][price_data][unit_amount]"), "2900");
    assert.equal(sent.body.get("shipping_address_collection[allowed_countries][0]"), "US");
    assert.equal(sent.body.get("shipping_address_collection[allowed_countries][1]"), "CA");
    assert.equal(sent.body.get("automatic_tax[enabled]"), "true");
    assert.equal(
      sent.body.get("success_url"),
      "https://rockingrigs.com/store/success/?session_id={CHECKOUT_SESSION_ID}",
    );
    assert.equal(
      sent.body.get("cancel_url"),
      "https://rockingrigs.com/store/cancel/?ref=" + generated.checkout_ref,
    );
    assert.equal(sent.body.get("metadata[checkout_ref]"), generated.checkout_ref);
    assert.equal(sent.body.get("client_reference_id"), generated.checkout_ref);
    const createdRow = db.checkoutSessions.get("cs_test_123");
    assert.ok(createdRow);
    assert.equal(createdRow.status, "created");
    assert.equal(createdRow.checkout_ref, generated.checkout_ref);
    assert.equal(createdRow.items, "RR-KIT-STARTER:1,RR-ADDON-LOADER:2");
    assert.equal(sent.body.get("metadata[cart]"), "RR-KIT-STARTER:1,RR-ADDON-LOADER:2");
    assert.equal(sent.body.get("metadata[preorder]"), "spring-2027");
    assert.equal(sent.body.get("metadata[amount_total_cents]"), String(19900 + 5800));
    assert.equal(
      [...sent.body.keys()].some((k) => k.startsWith("payment_method_types")),
      false,
    );
  });

  it("builds Stripe setup mode session params when PREORDER_CHARGE_MODE is later", async () => {
    const captured: URLSearchParams[] = [];
    const mockFetch: FetchLike = async (_input, init) => {
      captured.push(new URLSearchParams(typeof init?.body === "string" ? init.body : ""));
      return new Response(
        JSON.stringify({ id: "cs_test_setup_1", url: "https://checkout.stripe.com/c/pay/cs_test_setup_1" }),
        { status: 200 },
      );
    };

    const db = new InMemoryD1();
    const env = makeEnv(db, { PREORDER_CHARGE_MODE: "later" });
    const worker = createStoreWorker({ fetchImpl: mockFetch, nowMs: () => 1_700_000_000_000 });

    const res = await worker.fetch(
      new Request("https://rockingrigs.com/api/checkout", {
        method: "POST",
        headers: { Origin: "https://rockingrigs.com", "Content-Type": "application/json" },
        body: JSON.stringify({ items: [{ sku: "RR-KIT-REMOTE", qty: 1 }] }),
      }),
      env,
    );

    assert.equal(res.status, 200);
    const body = captured[0];
    assert.ok(body);
    assert.equal(body.get("mode"), "setup");
    assert.equal(body.get("currency"), "usd");
    assert.equal(body.get("line_items[0][quantity]"), null);
    assert.equal(body.get("metadata[cart]"), "RR-KIT-REMOTE:1");
    assert.equal(body.get("metadata[charge_mode]"), "later");
    assert.equal(body.get("metadata[amount_total_cents]"), "5500");
    assert.equal(body.get("setup_intent_data[metadata][cart]"), "RR-KIT-REMOTE:1");
    assert.equal(
      [...body.keys()].some((k) => k.startsWith("payment_method_types")),
      false,
    );
  });
});

describe("webhook signature verification and idempotent D1 persistence", () => {
  it("verifies valid signatures and rejects tampered or stale timestamps", async () => {
    const secret = "whsec_unit_test";
    const payload = JSON.stringify({ id: "evt_1", type: "checkout.session.completed" });
    const nowMs = 1_700_000_500_000;
    const nowSec = Math.floor(nowMs / 1000);
    const validSig = await computeStripeHmacHex(secret, `${nowSec}.${payload}`);

    const ok = await verifyStripeSignature({
      payload,
      header: `t=${nowSec},v1=${validSig}`,
      secret,
      nowMs,
    });
    assert.equal(ok.ok, true);

    const badSig = await verifyStripeSignature({
      payload,
      header: `t=${nowSec},v1=${"0".repeat(64)}`,
      secret,
      nowMs,
    });
    assert.equal(badSig.ok, false);

    const staleSec = nowSec - 301;
    const staleSig = await computeStripeHmacHex(secret, `${staleSec}.${payload}`);
    const stale = await verifyStripeSignature({
      payload,
      header: `t=${staleSec},v1=${staleSig}`,
      secret,
      nowMs,
    });
    assert.equal(stale.ok, false);
  });

  it("persists completed checkout orders idempotently and handles async payment updates", async () => {
    const db = new InMemoryD1();
    const env = makeEnv(db);
    const nowMs = 1_700_000_500_000;
    const nowSec = Math.floor(nowMs / 1000);
    let idSeq = 1;
    const worker = createStoreWorker({
      nowMs: () => nowMs,
      generateId: () => `ord_${idSeq++}`,
    });

    const eventPayload = JSON.stringify({
      id: "evt_complete_1",
      type: "checkout.session.completed",
      data: {
        object: {
          id: "cs_test_paid_1",
          mode: "payment",
          payment_status: "paid",
          customer: "cus_123",
          amount_total: 19900,
          currency: "usd",
          customer_details: { email: "buyer@example.com", name: "Ada Lovelace" },
          shipping_details: {
            name: "Ada Lovelace",
            address: { line1: "123 Maker Way", city: "Austin", state: "TX", postal_code: "78701", country: "US" },
          },
          metadata: {
            cart: "RR-KIT-STARTER:1",
            preorder: "spring-2027",
            charge_mode: "now",
            amount_total_cents: "19900",
          },
        },
      },
    });
    const sig = await computeStripeHmacHex("whsec_test_secret", `${nowSec}.${eventPayload}`);

    const firstRes = await worker.fetch(
      new Request("https://rockingrigs.com/api/stripe-webhook", {
        method: "POST",
        headers: { "Stripe-Signature": `t=${nowSec},v1=${sig}` },
        body: eventPayload,
      }),
      env,
    );
    assert.equal(firstRes.status, 200);
    assert.equal(db.events.size, 1);
    assert.equal(db.orders.size, 1);
    const saved = db.orders.get("cs_test_paid_1");
    assert.ok(saved);
    assert.equal(saved.status, "paid");
    assert.equal(saved.charge_mode, "now");
    assert.equal(saved.amount_total_cents, 19900);
    assert.equal(saved.email, "buyer@example.com");

    const dupRes = await worker.fetch(
      new Request("https://rockingrigs.com/api/stripe-webhook", {
        method: "POST",
        headers: { "Stripe-Signature": `t=${nowSec},v1=${sig}` },
        body: eventPayload,
      }),
      env,
    );
    assert.equal(dupRes.status, 200);
    const dupBody = (await dupRes.json()) as { duplicate?: boolean };
    assert.equal(dupBody.duplicate, true);
    assert.equal(db.orders.size, 1);

    const setupPayload = JSON.stringify({
      id: "evt_setup_1",
      type: "checkout.session.completed",
      data: {
        object: {
          id: "cs_test_later_1",
          mode: "setup",
          customer: "cus_later_1",
          currency: "usd",
          customer_details: { email: "later@example.com", name: "Grace Hopper" },
          metadata: {
            cart: "RR-KIT-REMOTE:1",
            preorder: "spring-2027",
            charge_mode: "later",
            amount_total_cents: "5500",
          },
        },
      },
    });
    const setupSig = await computeStripeHmacHex("whsec_test_secret", `${nowSec}.${setupPayload}`);
    const setupRes = await worker.fetch(
      new Request("https://rockingrigs.com/api/stripe-webhook", {
        method: "POST",
        headers: { "Stripe-Signature": `t=${nowSec},v1=${setupSig}` },
        body: setupPayload,
      }),
      env,
    );
    assert.equal(setupRes.status, 200);
    assert.equal(db.orders.get("cs_test_later_1")?.status, "card_saved");
    assert.equal(db.orders.get("cs_test_later_1")?.amount_total_cents, 5500);

    const failPayload = JSON.stringify({
      id: "evt_fail_1",
      type: "checkout.session.async_payment_failed",
      data: { object: { id: "cs_test_paid_1" } },
    });
    const failSig = await computeStripeHmacHex("whsec_test_secret", `${nowSec}.${failPayload}`);
    const failRes = await worker.fetch(
      new Request("https://rockingrigs.com/api/stripe-webhook", {
        method: "POST",
        headers: { "Stripe-Signature": `t=${nowSec},v1=${failSig}` },
        body: failPayload,
      }),
      env,
    );
    assert.equal(failRes.status, 200);
    assert.equal(db.orders.get("cs_test_paid_1")?.status, "canceled");
  });
});

describe("checkout funnel correlation (checkout_ref + checkout_sessions)", () => {
  type Captured = { body: URLSearchParams };

  function checkoutRequest(body: unknown): Request {
    return new Request("https://rockingrigs.com/api/checkout", {
      method: "POST",
      headers: { Origin: "https://rockingrigs.com", "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }

  async function signedWebhook(worker: ReturnType<typeof createStoreWorker>, env: Env, event: unknown, nowMs: number) {
    const payload = JSON.stringify(event);
    const nowSec = Math.floor(nowMs / 1000);
    const sig = await computeStripeHmacHex("whsec_test_secret", `${nowSec}.${payload}`);
    return worker.fetch(
      new Request("https://rockingrigs.com/api/stripe-webhook", {
        method: "POST",
        headers: { "Stripe-Signature": `t=${nowSec},v1=${sig}` },
        body: payload,
      }),
      env,
    );
  }

  it("validates checkout_ref format", () => {
    assert.deepEqual(parseCheckoutRef(undefined), { ok: true, ref: null });
    assert.deepEqual(parseCheckoutRef(null), { ok: true, ref: null });
    assert.deepEqual(parseCheckoutRef("3f2b8c1e-6a4d-4e9f-9a1b-0c2d3e4f5a6b"), {
      ok: true,
      ref: "3f2b8c1e-6a4d-4e9f-9a1b-0c2d3e4f5a6b",
    });
    assert.deepEqual(parseCheckoutRef("Click_42-abc"), { ok: true, ref: "Click_42-abc" });
    assert.equal(parseCheckoutRef("a".repeat(64)).ok, true);
    assert.equal(parseCheckoutRef("a".repeat(65)).ok, false);
    assert.equal(parseCheckoutRef("").ok, false);
    assert.equal(parseCheckoutRef("has space").ok, false);
    assert.equal(parseCheckoutRef("ref&x=1").ok, false);
    assert.equal(parseCheckoutRef("<script>").ok, false);
    assert.equal(parseCheckoutRef(42).ok, false);
  });

  it("passes a client checkout_ref to Stripe metadata and the cancel_url, and echoes it back", async () => {
    const captured: Captured[] = [];
    const mockFetch: FetchLike = async (_input, init) => {
      captured.push({ body: new URLSearchParams(typeof init?.body === "string" ? init.body : "") });
      return new Response(JSON.stringify({ id: "cs_test_ref_1", url: "https://checkout.stripe.com/c/pay/cs_test_ref_1" }), {
        status: 200,
      });
    };
    const db = new InMemoryD1();
    const env = makeEnv(db);
    const worker = createStoreWorker({ fetchImpl: mockFetch, nowMs: () => 1_700_000_000_000 });

    const res = await worker.fetch(
      checkoutRequest({ items: [{ sku: "RR-KIT-STARTER", qty: 1 }], checkout_ref: "rr-click-0001" }),
      env,
    );
    assert.equal(res.status, 200);
    assert.deepEqual(await res.json(), {
      url: "https://checkout.stripe.com/c/pay/cs_test_ref_1",
      checkout_ref: "rr-click-0001",
      session_id: "cs_test_ref_1",
    });
    const sent = captured[0]?.body;
    assert.ok(sent);
    assert.equal(sent.get("metadata[checkout_ref]"), "rr-click-0001");
    assert.equal(sent.get("client_reference_id"), "rr-click-0001");
    assert.equal(sent.get("cancel_url"), "https://rockingrigs.com/store/cancel/?ref=rr-click-0001");

    const row = db.checkoutSessions.get("cs_test_ref_1");
    assert.ok(row);
    assert.equal(row.checkout_ref, "rr-click-0001");
    assert.equal(row.status, "created");
    assert.equal(row.amount_total_cents, 19900);
  });

  it("rejects an invalid checkout_ref with 400 before calling Stripe", async () => {
    let calls = 0;
    const mockFetch: FetchLike = async () => {
      calls++;
      return new Response("{}", { status: 200 });
    };
    const worker = createStoreWorker({ fetchImpl: mockFetch });
    const res = await worker.fetch(
      checkoutRequest({ items: [{ sku: "RR-KIT-STARTER", qty: 1 }], checkout_ref: "bad ref!" }),
      makeEnv(new InMemoryD1()),
    );
    assert.equal(res.status, 400);
    assert.equal(calls, 0);
  });

  it("still returns the Stripe URL if recording the checkout session fails", async () => {
    const mockFetch: FetchLike = async () =>
      new Response(JSON.stringify({ id: "cs_test_dberr", url: "https://checkout.stripe.com/c/pay/cs_test_dberr" }), {
        status: 200,
      });
    const db = new InMemoryD1();
    db.failCheckoutSessionWrites = true;
    const worker = createStoreWorker({ fetchImpl: mockFetch });
    const res = await worker.fetch(checkoutRequest({ items: [{ sku: "RR-KIT-STARTER", qty: 1 }] }), makeEnv(db));
    assert.equal(res.status, 200);
  });

  it("records expired (abandoned) checkout sessions, including ones never recorded at creation", async () => {
    const db = new InMemoryD1();
    const env = makeEnv(db);
    const nowMs = 1_700_000_500_000;
    const worker = createStoreWorker({ nowMs: () => nowMs });

    db.checkoutSessions.set("cs_test_abandoned_1", {
      stripe_session_id: "cs_test_abandoned_1",
      checkout_ref: "rr-click-0002",
      status: "created",
      payment_status: null,
      items: "RR-KIT-STARTER:1",
      amount_total_cents: 19900,
      currency: "usd",
      charge_mode: "now",
      created_at: "2023-11-14T00:00:00.000Z",
      updated_at: "2023-11-14T00:00:00.000Z",
      completed_at: null,
      expired_at: null,
    });

    const expired = await signedWebhook(
      worker,
      env,
      {
        id: "evt_expired_1",
        type: "checkout.session.expired",
        data: {
          object: {
            id: "cs_test_abandoned_1",
            mode: "payment",
            payment_status: "unpaid",
            status: "expired",
            amount_total: 19900,
            currency: "usd",
            metadata: { cart: "RR-KIT-STARTER:1", checkout_ref: "rr-click-0002", charge_mode: "now" },
          },
        },
      },
      nowMs,
    );
    assert.equal(expired.status, 200);
    const row = db.checkoutSessions.get("cs_test_abandoned_1");
    assert.ok(row);
    assert.equal(row.status, "expired");
    assert.equal(row.checkout_ref, "rr-click-0002");
    assert.equal(row.created_at, "2023-11-14T00:00:00.000Z");
    assert.ok(row.expired_at);
    assert.equal(db.orders.size, 0);

    // Session that was never recorded at creation (e.g. created before this deploy).
    const unknown = await signedWebhook(
      worker,
      env,
      {
        id: "evt_expired_2",
        type: "checkout.session.expired",
        data: {
          object: {
            id: "cs_test_abandoned_2",
            mode: "payment",
            payment_status: "unpaid",
            metadata: { cart: "RR-KIT-REMOTE:1", amount_total_cents: "5500" },
          },
        },
      },
      nowMs,
    );
    assert.equal(unknown.status, 200);
    const inserted = db.checkoutSessions.get("cs_test_abandoned_2");
    assert.ok(inserted);
    assert.equal(inserted.status, "expired");
    assert.equal(inserted.checkout_ref, "cs_test_abandoned_2");
    assert.equal(inserted.items, "RR-KIT-REMOTE:1");
    assert.equal(inserted.amount_total_cents, 5500);
  });

  it("marks completed sessions and never downgrades them to expired", async () => {
    const db = new InMemoryD1();
    const env = makeEnv(db);
    const nowMs = 1_700_000_500_000;
    const worker = createStoreWorker({ nowMs: () => nowMs });

    const completed = await signedWebhook(
      worker,
      env,
      {
        id: "evt_complete_ref_1",
        type: "checkout.session.completed",
        data: {
          object: {
            id: "cs_test_done_1",
            mode: "payment",
            payment_status: "paid",
            amount_total: 19900,
            currency: "usd",
            client_reference_id: "rr-click-0003",
            metadata: { cart: "RR-KIT-STARTER:1", checkout_ref: "rr-click-0003", charge_mode: "now" },
          },
        },
      },
      nowMs,
    );
    assert.equal(completed.status, 200);
    assert.equal(db.checkoutSessions.get("cs_test_done_1")?.status, "completed");
    assert.equal(db.checkoutSessions.get("cs_test_done_1")?.checkout_ref, "rr-click-0003");
    assert.equal(db.orders.get("cs_test_done_1")?.status, "paid");

    const late = await signedWebhook(
      worker,
      env,
      {
        id: "evt_expired_late_1",
        type: "checkout.session.expired",
        data: { object: { id: "cs_test_done_1", metadata: { checkout_ref: "rr-click-0003" } } },
      },
      nowMs,
    );
    assert.equal(late.status, 200);
    assert.equal(db.checkoutSessions.get("cs_test_done_1")?.status, "completed");
    assert.equal(db.orders.get("cs_test_done_1")?.status, "paid");
  });
});

describe("admin orders CSV export and auth", () => {
  it("escapes CSV cells per RFC 4180 and enforces X-Admin-Token", async () => {
    assert.equal(escapeCsvCell("plain"), "plain");
    assert.equal(escapeCsvCell('a, "b"\nc'), '"a, ""b""\nc"');
    assert.equal(escapeCsvCell(null), "");

    const db = new InMemoryD1();
    db.orders.set("cs_1", {
      id: "ord_1",
      stripe_session_id: "cs_1",
      stripe_customer_id: "cus_1",
      email: "buyer@example.com",
      name: 'Doe, "Jane"',
      shipping: '{"line1":"100 Main, Apt 2"}',
      items: '[{"sku":"RR-KIT-STARTER","qty":1}]',
      amount_total_cents: 19900,
      currency: "usd",
      charge_mode: "now",
      status: "paid",
      created_at: "2026-12-11T00:00:00.000Z",
      updated_at: "2026-12-11T00:00:00.000Z",
    });

    const csvDirect = ordersToCsv([...db.orders.values()]);
    assert.match(csvDirect, /^id,stripe_session_id,/);
    assert.match(csvDirect, /"Doe, ""Jane"""/);

    const env = makeEnv(db);
    const worker = createStoreWorker();

    const noAuth = await worker.fetch(new Request("https://rockingrigs.com/api/admin/orders.csv"), env);
    assert.equal(noAuth.status, 401);

    const badAuth = await worker.fetch(
      new Request("https://rockingrigs.com/api/admin/orders.csv", {
        headers: { "X-Admin-Token": "wrong-token" },
      }),
      env,
    );
    assert.equal(badAuth.status, 401);

    const okRes = await worker.fetch(
      new Request("https://rockingrigs.com/api/admin/orders.csv", {
        headers: { "X-Admin-Token": "admin-secret-token-123" },
      }),
      env,
    );
    assert.equal(okRes.status, 200);
    assert.match(okRes.headers.get("Content-Type") ?? "", /text\/csv/);
    const body = await okRes.text();
    assert.match(body, /ord_1,cs_1,cus_1,buyer@example\.com,"Doe, ""Jane"""/);
  });
});

describe("charge-saved admin script", () => {
  it("defaults to dry-run and sends off-session PaymentIntents with Idempotency-Key on execute", async () => {
    const orders: OrderRecord[] = [
      {
        id: "ord_saved_1",
        stripe_session_id: "cs_saved_1",
        stripe_customer_id: "cus_saved_1",
        email: "saved@example.com",
        name: "Saved Buyer",
        shipping: null,
        items: "[]",
        amount_total_cents: 5500,
        currency: "usd",
        charge_mode: "later",
        status: "card_saved",
        created_at: "2026-12-11T00:00:00.000Z",
        updated_at: "2026-12-11T00:00:00.000Z",
      },
      {
        id: "ord_paid_2",
        stripe_session_id: "cs_paid_2",
        stripe_customer_id: "cus_paid_2",
        email: "paid@example.com",
        name: "Paid Buyer",
        shipping: null,
        items: "[]",
        amount_total_cents: 19900,
        currency: "usd",
        charge_mode: "now",
        status: "paid",
        created_at: "2026-12-11T00:00:00.000Z",
        updated_at: "2026-12-11T00:00:00.000Z",
      },
    ];

    const calls: { url: string; method: string; idempotencyKey: string | null; body: URLSearchParams }[] = [];
    const mockFetch: FetchLike = async (input, init) => {
      const headers = new Headers(init?.headers);
      calls.push({
        url: input,
        method: init?.method ?? "GET",
        idempotencyKey: headers.get("Idempotency-Key"),
        body: new URLSearchParams(typeof init?.body === "string" ? init.body : ""),
      });
      if (input.includes("/payment_methods")) {
        return new Response(JSON.stringify({ data: [{ id: "pm_card_123" }] }), { status: 200 });
      }
      if (input.endsWith("/v1/payment_intents")) {
        return new Response(JSON.stringify({ id: "pi_charged_1", status: "succeeded" }), { status: 200 });
      }
      return new Response("not found", { status: 404 });
    };

    const dryResults = await chargeSavedOrders({
      secretKey: "sk_test_mock",
      orders,
      dryRun: true,
      fetchImpl: mockFetch,
    });
    assert.equal(dryResults[0]?.action, "dry_run");
    assert.equal(dryResults[1]?.action, "skipped");
    assert.equal(calls.length, 0);

    const execResults = await chargeSavedOrders({
      secretKey: "sk_test_mock",
      orders,
      dryRun: false,
      fetchImpl: mockFetch,
    });
    assert.equal(execResults[0]?.action, "charged");
    assert.equal(execResults[0]?.paymentIntentId, "pi_charged_1");
    assert.equal(execResults[1]?.action, "skipped");

    const piCall = calls.find((c) => c.url.endsWith("/v1/payment_intents"));
    assert.ok(piCall);
    assert.equal(piCall.idempotencyKey, "charge-saved-ord_saved_1");
    assert.equal(piCall.body.get("confirm"), "true");
    assert.equal(piCall.body.get("off_session"), "true");
    assert.equal(piCall.body.get("amount"), "5500");
    assert.equal(piCall.body.get("customer"), "cus_saved_1");
    assert.equal(piCall.body.get("payment_method"), "pm_card_123");
    assert.equal(
      [...piCall.body.keys()].some((k) => k.startsWith("payment_method_types")),
      false,
    );

    const pmListCall = calls.find((c) => c.url.includes("/payment_methods"));
    assert.ok(pmListCall);
    assert.equal(pmListCall.url.includes("type=card"), false);
  });

  it("charges Link and other non-card saved payment methods via setup_intent, customer default, or type-agnostic list", async () => {
    const baseOrder: OrderRecord = {
      id: "ord_link_1",
      stripe_session_id: "cs_link_1",
      stripe_customer_id: "cus_link_1",
      email: "link@example.com",
      name: "Link Buyer",
      shipping: null,
      items: "[]",
      amount_total_cents: 12500,
      currency: "usd",
      charge_mode: "later",
      status: "card_saved",
      created_at: "2026-12-11T00:00:00.000Z",
      updated_at: "2026-12-11T00:00:00.000Z",
    };

    const orders: OrderRecord[] = [
      baseOrder,
      { ...baseOrder, id: "ord_default_2", stripe_session_id: "cs_default_2", stripe_customer_id: "cus_default_2" },
      { ...baseOrder, id: "ord_list_3", stripe_session_id: "cs_list_3", stripe_customer_id: "cus_list_3" },
    ];

    const chargedPms: string[] = [];
    const urls: string[] = [];
    const mockFetch: FetchLike = async (input, init) => {
      urls.push(input);
      if (input.includes("/v1/checkout/sessions/cs_link_1")) {
        return new Response(
          JSON.stringify({ id: "cs_link_1", setup_intent: { id: "seti_1", payment_method: "pm_link_from_setup" } }),
          { status: 200 },
        );
      }
      if (input.includes("/v1/checkout/sessions/")) {
        return new Response(JSON.stringify({ id: "cs_other", setup_intent: null }), { status: 200 });
      }
      if (input.endsWith("/v1/customers/cus_default_2")) {
        return new Response(
          JSON.stringify({ id: "cus_default_2", invoice_settings: { default_payment_method: "pm_link_default" } }),
          { status: 200 },
        );
      }
      if (input.endsWith("/v1/customers/cus_list_3")) {
        return new Response(
          JSON.stringify({ id: "cus_list_3", invoice_settings: { default_payment_method: null } }),
          { status: 200 },
        );
      }
      if (input.includes("/v1/customers/cus_list_3/payment_methods")) {
        assert.equal(input.includes("type="), false);
        return new Response(JSON.stringify({ data: [{ id: "pm_link_listed", type: "link" }] }), { status: 200 });
      }
      if (input.endsWith("/v1/payment_intents")) {
        const body = new URLSearchParams(typeof init?.body === "string" ? init.body : "");
        chargedPms.push(body.get("payment_method") ?? "");
        return new Response(JSON.stringify({ id: `pi_${chargedPms.length}`, status: "succeeded" }), { status: 200 });
      }
      return new Response("not found", { status: 404 });
    };

    const results = await chargeSavedOrders({
      secretKey: "sk_test_mock",
      orders,
      dryRun: false,
      fetchImpl: mockFetch,
    });

    assert.deepEqual(
      results.map((r) => r.action),
      ["charged", "charged", "charged"],
    );
    assert.deepEqual(chargedPms, ["pm_link_from_setup", "pm_link_default", "pm_link_listed"]);
    assert.equal(
      urls.some((u) => u.includes("type=card")),
      false,
    );
  });
});

describe("outage and partial-failure resilience", () => {
  it("rolls back stripe_events when orders write fails and succeeds on Stripe retry", async () => {
    const db = new InMemoryD1();
    db.failOrderWrites = true;
    const nowMs = 1_700_000_000_000;
    const nowSec = Math.floor(nowMs / 1000);
    const worker = createStoreWorker({ nowMs: () => nowMs, generateId: () => "ord_retry_1" });
    const env = makeEnv(db);

    const eventPayload = JSON.stringify({
      id: "evt_partial_fail_1",
      type: "checkout.session.completed",
      data: {
        object: {
          id: "cs_retry_1",
          mode: "payment",
          payment_status: "paid",
          customer: "cus_retry_1",
          amount_total: 15900,
          currency: "usd",
          customer_details: { email: "buyer@example.com", name: "Retry Buyer" },
          metadata: {
            cart: "RR-KIT-STARTER:1",
            charge_mode: "now",
            checkout_ref: "ref_retry_1",
            amount_total_cents: "15900",
          },
        },
      },
    });
    const sig = await computeStripeHmacHex("whsec_test_secret", `${nowSec}.${eventPayload}`);

    const makeReq = () =>
      new Request("https://rockingrigs.com/api/stripe-webhook", {
        method: "POST",
        headers: { "Stripe-Signature": `t=${nowSec},v1=${sig}` },
        body: eventPayload,
      });

    // First delivery fails on orders write -> 500 JSON, and stripe_events + checkout_sessions rolled back.
    const first = await worker.fetch(makeReq(), env);
    assert.equal(first.status, 500);
    const firstBody = (await first.json()) as { error?: string };
    assert.ok(typeof firstBody.error === "string" && firstBody.error.length > 0);
    assert.equal(db.events.has("evt_partial_fail_1"), false);
    assert.equal(db.orders.has("cs_retry_1"), false);
    assert.equal(db.checkoutSessions.has("cs_retry_1"), false);

    // D1 recovers -> Stripe retries the same event and the order is saved.
    db.failOrderWrites = false;
    const second = await worker.fetch(makeReq(), env);
    assert.equal(second.status, 200);
    const secondBody = (await second.json()) as { received: boolean; duplicate?: boolean };
    assert.equal(secondBody.received, true);
    assert.equal(secondBody.duplicate, undefined);
    assert.equal(db.events.has("evt_partial_fail_1"), true);
    assert.equal(db.orders.get("cs_retry_1")?.status, "paid");
    assert.equal(db.checkoutSessions.get("cs_retry_1")?.status, "completed");

    // Third delivery is deduplicated cleanly.
    const third = await worker.fetch(makeReq(), env);
    assert.equal(third.status, 200);
    const thirdBody = (await third.json()) as { received: boolean; duplicate?: boolean };
    assert.equal(thirdBody.duplicate, true);
  });

  it("forwards client idempotency_key separately from checkout_ref and rejects invalid keys", async () => {
    const db = new InMemoryD1();
    const seenHeaders: { idem: string | null }[] = [];
    const mockFetch: FetchLike = async (_input, init) => {
      const headers = new Headers(init?.headers);
      seenHeaders.push({ idem: headers.get("Idempotency-Key") });
      return new Response(JSON.stringify({ id: "cs_idem_1", url: "https://checkout.stripe.com/c/pay/cs_idem_1" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };
    const worker = createStoreWorker({ fetchImpl: mockFetch });
    const env = makeEnv(db);

    const bad = await worker.fetch(
      new Request("https://rockingrigs.com/api/checkout", {
        method: "POST",
        headers: { Origin: "https://rockingrigs.com", "Content-Type": "application/json" },
        body: JSON.stringify({ items: [{ sku: "RR-KIT-STARTER", qty: 1 }], idempotency_key: "short" }),
      }),
      env,
    );
    assert.equal(bad.status, 400);

    const ok = await worker.fetch(
      new Request("https://rockingrigs.com/api/checkout", {
        method: "POST",
        headers: { Origin: "https://rockingrigs.com", "Content-Type": "application/json" },
        body: JSON.stringify({
          items: [{ sku: "RR-KIT-STARTER", qty: 1 }],
          checkout_ref: "funnel_ref_1",
          idempotency_key: "attempt-uuid-12345678",
        }),
      }),
      env,
    );
    assert.equal(ok.status, 200);
    assert.equal(seenHeaders[0]?.idem, "attempt-uuid-12345678");
  });

  it("returns structured JSON 503 on Stripe timeout and 502 on Stripe network failure", async () => {
    const db = new InMemoryD1();
    const env = makeEnv(db);

    const timeoutWorker = createStoreWorker({
      stripeTimeoutMs: 20,
      fetchImpl: (_input, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => {
            const err = new Error("aborted");
            err.name = "AbortError";
            reject(err);
          });
        }),
    });
    const timeoutRes = await timeoutWorker.fetch(
      new Request("https://rockingrigs.com/api/checkout", {
        method: "POST",
        headers: { Origin: "https://rockingrigs.com", "Content-Type": "application/json" },
        body: JSON.stringify({ items: [{ sku: "RR-KIT-STARTER", qty: 1 }] }),
      }),
      env,
    );
    assert.equal(timeoutRes.status, 503);
    const timeoutBody = (await timeoutRes.json()) as { error?: string };
    assert.match(timeoutBody.error ?? "", /timed out/i);

    const netWorker = createStoreWorker({
      fetchImpl: async () => {
        throw new TypeError("fetch failed");
      },
    });
    const netRes = await netWorker.fetch(
      new Request("https://rockingrigs.com/api/checkout", {
        method: "POST",
        headers: { Origin: "https://rockingrigs.com", "Content-Type": "application/json" },
        body: JSON.stringify({ items: [{ sku: "RR-KIT-STARTER", qty: 1 }] }),
      }),
      env,
    );
    assert.equal(netRes.status, 502);
    const netBody = (await netRes.json()) as { error?: string };
    assert.match(netBody.error ?? "", /checkout provider/i);
  });
});
