import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { type StripePrice, type StripeProduct, syncCatalogToStripe } from "../../scripts/stripe-sync.ts";
import {
  CART_STORAGE_KEY,
  cartItemCount,
  cartToCheckoutItems,
  LEGACY_CART_STORAGE_KEY,
  readCartFromStorage,
  type StorageLike,
  sanitizeCart,
  writeCartToStorage,
} from "./cart.ts";
import { CATALOG_BY_SKU, CATALOG_ITEMS, type CatalogItem, formatUsdCents } from "./catalog.ts";

class MemoryStorage implements StorageLike {
  readonly data = new Map<string, string>();
  getItem(key: string): string | null {
    return this.data.get(key) ?? null;
  }
  setItem(key: string, value: string): void {
    this.data.set(key, value);
  }
  removeItem(key: string): void {
    this.data.delete(key);
  }
}

describe("catalog", () => {
  it("contains all 19 sellable items with unique uppercase SKUs and expected prices", () => {
    assert.equal(CATALOG_ITEMS.length, 19);
    const seenSkus = new Set<string>();
    const seenIds = new Set<string>();
    for (const item of CATALOG_ITEMS) {
      assert.match(item.sku, /^RR-[A-Z0-9-]+$/);
      assert.equal(seenSkus.has(item.sku), false);
      assert.equal(seenIds.has(item.id), false);
      seenSkus.add(item.sku);
      seenIds.add(item.id);
      assert.equal(item.preorder.ships, "Spring 2027");
      assert.equal(item.currency, "usd");
      assert.ok(item.priceCents > 0);
      assert.equal(item.maxQtyPerOrder, 20);
      assert.doesNotMatch(item.name, /skateboard/i);
      assert.doesNotMatch(item.description, /\b(belts?|pulleys?|tensioners?|skateboard)\b/i);
    }

    assert.equal(CATALOG_BY_SKU["RR-BASE-HARDWARE"].description, "M3 screws, lock nuts, threaded rod, epoxy");
    assert.equal(CATALOG_BY_SKU["RR-BASE-PRINT"].description, "PTO gear, drive hubs, front axles, clips");

    assert.equal(CATALOG_BY_SKU["RR-BASE-BOARD"].priceCents, 7500);
    assert.equal(CATALOG_BY_SKU["RR-BASE-MOTORS"].priceCents, 2500);
    assert.equal(CATALOG_BY_SKU["RR-BASE-HARDWARE"].priceCents, 1500);
    assert.equal(CATALOG_BY_SKU["RR-BASE-WOOD"].priceCents, 1500);
    assert.equal(CATALOG_BY_SKU["RR-BASE-PRINT"].priceCents, 1500);
    assert.equal(CATALOG_BY_SKU["RR-DRIVE-WHEELS"].priceCents, 1500);
    assert.equal(CATALOG_BY_SKU["RR-DRIVE-TRACKS"].priceCents, 1500);
    assert.equal(CATALOG_BY_SKU["RR-REMOTE-BOARD"].priceCents, 7900);
    assert.equal(CATALOG_BY_SKU["RR-REMOTE-SHELL"].priceCents, 2500);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-LOADER"].priceCents, 2900);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-DUMP"].priceCents, 2500);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-GARBAGE"].priceCents, 2500);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-FORKLIFT"].priceCents, 2500);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-GRABBER"].priceCents, 1500);
    assert.equal(CATALOG_BY_SKU["RR-PLAYGROUND-STARTER"].priceCents, 2900);
    assert.equal(CATALOG_BY_SKU["RR-KIT-BASE-WHEELS"].priceCents, 15900);
    assert.equal(CATALOG_BY_SKU["RR-KIT-BASE-TRACKS"].priceCents, 15900);
    assert.equal(CATALOG_BY_SKU["RR-KIT-REMOTE"].priceCents, 9900);
    assert.equal(CATALOG_BY_SKU["RR-KIT-STARTER"].priceCents, 26900);
    assert.equal(formatUsdCents(26900), "$269");
    assert.equal(formatUsdCents(26950), "$269.50");
  });
});

describe("cart storage and migration", () => {
  it("migrates legacy rigmote-cart-v1 once to rockingrigs-cart-v2 and clamps quantities", () => {
    const storage = new MemoryStorage();
    storage.setItem(LEGACY_CART_STORAGE_KEY, JSON.stringify({ "kit-starter": 2, loader: 99, bogus: 5 }));

    const migrated = readCartFromStorage(storage);
    assert.deepEqual(migrated, { "kit-starter": 2, loader: 20 });
    assert.equal(storage.getItem(LEGACY_CART_STORAGE_KEY), null);
    assert.equal(
      storage.getItem(CART_STORAGE_KEY),
      JSON.stringify({ "RR-KIT-STARTER": 2, "RR-ADDON-LOADER": 20 }),
    );

    const again = readCartFromStorage(storage);
    assert.deepEqual(again, { "kit-starter": 2, loader: 20 });
    assert.equal(cartItemCount(again), 22);
    assert.deepEqual(cartToCheckoutItems(again), [
      { sku: "RR-KIT-STARTER", qty: 2 },
      { sku: "RR-ADDON-LOADER", qty: 20 },
    ]);
  });

  it("removes storage key when writing an empty cart", () => {
    const storage = new MemoryStorage();
    writeCartToStorage(storage, { "kit-remote": 1 });
    assert.ok(storage.getItem(CART_STORAGE_KEY));
    writeCartToStorage(storage, {});
    assert.equal(storage.getItem(CART_STORAGE_KEY), null);
  });

  it("clamps quantities at maxQtyPerOrder in sanitizeCart", () => {
    assert.deepEqual(sanitizeCart({ "RR-BASE-BOARD": 25 }), { "base-board": 20 });
  });
});

describe("stripe-sync", () => {
  it("refuses to run without STRIPE_SECRET_KEY", async () => {
    await assert.rejects(
      syncCatalogToStripe({ secretKey: "", dryRun: true }),
      /STRIPE_SECRET_KEY is required/,
    );
  });

  it("supports dry-run without issuing POST mutations and rotates prices when amount changes", async () => {
    const products = new Map<string, StripeProduct>();
    const prices = new Map<string, StripePrice>();
    let seq = 1;
    const calls: { method: string; path: string }[] = [];

    const mockFetch: typeof fetch = async (input, init) => {
      const url = new URL(typeof input === "string" ? input : input.toString());
      const method = init?.method ?? "GET";
      const path = `${url.pathname}${url.search}`;
      calls.push({ method, path });
      const bodyParams = new URLSearchParams(typeof init?.body === "string" ? init.body : "");

      if (method === "GET" && url.pathname === "/v1/products/search") {
        const query = url.searchParams.get("query") ?? "";
        const match = /metadata\['sku'\]:'([^']+)'/.exec(query);
        const sku = match?.[1] ?? "";
        const found = [...products.values()].filter((p) => p.metadata["sku"] === sku);
        return new Response(JSON.stringify({ data: found }), { status: 200 });
      }

      if (method === "POST" && url.pathname === "/v1/products") {
        const id = `prod_${seq++}`;
        const product: StripeProduct = {
          id,
          name: bodyParams.get("name") ?? "",
          description: bodyParams.get("description"),
          active: bodyParams.get("active") === "true",
          images: bodyParams.get("images[0]") ? [bodyParams.get("images[0]") ?? ""] : [],
          default_price: null,
          metadata: {
            sku: bodyParams.get("metadata[sku]") ?? "",
            preorder_ships: bodyParams.get("metadata[preorder_ships]") ?? "",
            kind: bodyParams.get("metadata[kind]") ?? "",
          },
        };
        products.set(id, product);
        return new Response(JSON.stringify(product), { status: 200 });
      }

      if (method === "POST" && url.pathname.startsWith("/v1/products/")) {
        const id = decodeURIComponent(url.pathname.slice("/v1/products/".length));
        const existing = products.get(id);
        if (!existing)
          return new Response(JSON.stringify({ error: { message: "not found" } }), { status: 404 });
        if (bodyParams.has("name")) existing.name = bodyParams.get("name") ?? existing.name;
        if (bodyParams.has("description")) existing.description = bodyParams.get("description");
        if (bodyParams.has("active")) existing.active = bodyParams.get("active") === "true";
        if (bodyParams.has("images[0]")) existing.images = [bodyParams.get("images[0]") ?? ""];
        if (bodyParams.has("default_price")) existing.default_price = bodyParams.get("default_price");
        return new Response(JSON.stringify(existing), { status: 200 });
      }

      if (method === "GET" && url.pathname === "/v1/prices") {
        const productId = url.searchParams.get("product") ?? "";
        const found = [...prices.values()].filter((p) => p.product === productId && p.active);
        return new Response(JSON.stringify({ data: found }), { status: 200 });
      }

      if (method === "POST" && url.pathname === "/v1/prices") {
        const id = `price_${seq++}`;
        const price: StripePrice = {
          id,
          product: bodyParams.get("product") ?? "",
          active: true,
          currency: bodyParams.get("currency") ?? "usd",
          unit_amount: Number(bodyParams.get("unit_amount")),
          lookup_key: bodyParams.get("lookup_key"),
        };
        prices.set(id, price);
        return new Response(JSON.stringify(price), { status: 200 });
      }

      if (method === "POST" && url.pathname.startsWith("/v1/prices/")) {
        const id = decodeURIComponent(url.pathname.slice("/v1/prices/".length));
        const existing = prices.get(id);
        if (!existing)
          return new Response(JSON.stringify({ error: { message: "not found" } }), { status: 404 });
        if (bodyParams.has("active")) existing.active = bodyParams.get("active") === "true";
        return new Response(JSON.stringify(existing), { status: 200 });
      }

      return new Response(JSON.stringify({ error: { message: `Unhandled ${method} ${path}` } }), {
        status: 500,
      });
    };

    const subset: readonly CatalogItem[] = [
      CATALOG_BY_SKU["RR-KIT-STARTER"],
      CATALOG_BY_SKU["RR-BASE-BOARD"],
    ];

    const dry = await syncCatalogToStripe({
      secretKey: "sk_test_mock",
      dryRun: true,
      items: subset,
      fetchImpl: mockFetch,
    });
    assert.equal(dry.productsCreated, 2);
    assert.equal(dry.pricesCreated, 2);
    assert.equal(
      calls.some((c) => c.method === "POST"),
      false,
    );

    const created = await syncCatalogToStripe({
      secretKey: "sk_test_mock",
      dryRun: false,
      items: subset,
      fetchImpl: mockFetch,
    });
    assert.equal(created.productsCreated, 2);
    assert.equal(created.pricesCreated, 2);

    const idempotent = await syncCatalogToStripe({
      secretKey: "sk_test_mock",
      dryRun: false,
      items: subset,
      fetchImpl: mockFetch,
    });
    assert.equal(idempotent.productsUnchanged, 2);
    assert.equal(idempotent.pricesUnchanged, 2);

    const repriced: readonly CatalogItem[] = [
      { ...CATALOG_BY_SKU["RR-KIT-STARTER"], priceCents: 24900 },
      CATALOG_BY_SKU["RR-BASE-BOARD"],
    ];
    const rotated = await syncCatalogToStripe({
      secretKey: "sk_test_mock",
      dryRun: false,
      items: repriced,
      fetchImpl: mockFetch,
    });
    assert.equal(rotated.pricesRotated, 1);
    assert.equal(rotated.pricesUnchanged, 1);
    const starterResult = rotated.items[0];
    assert.ok(starterResult);
    assert.equal(starterResult.archivedPriceIds.length, 1);
    const oldPriceId = starterResult.archivedPriceIds[0];
    assert.ok(oldPriceId);
    assert.equal(prices.get(oldPriceId)?.active, false);
  });
});
