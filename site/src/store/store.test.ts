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
import {
  CATALOG_BY_SKU,
  CATALOG_ITEMS,
  type CatalogItem,
  formatUsdCents,
  isCatalogItemId,
  isSku,
} from "./catalog.ts";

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
  it("contains exactly 12 sellable items with unique uppercase SKUs and expected prices", () => {
    assert.equal(CATALOG_ITEMS.length, 12);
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
      assert.doesNotMatch(item.description, /\b(belts?|pulleys?|tensioners?|skateboard|AA)\b/i);
    }

    assert.equal(CATALOG_BY_SKU["RR-KIT-STARTER"].name, "Starter pack");
    assert.equal(CATALOG_BY_SKU["RR-KIT-STARTER"].priceCents, 18900);
    assert.equal(CATALOG_BY_SKU["RR-KIT-BASE-WHEELS"].name, "Controllable base");
    assert.equal(CATALOG_BY_SKU["RR-KIT-BASE-WHEELS"].priceCents, 11900);
    assert.equal(CATALOG_BY_SKU["RR-KIT-REMOTE"].name, "Remote");
    assert.equal(CATALOG_BY_SKU["RR-KIT-REMOTE"].priceCents, 4900);
    assert.equal(CATALOG_BY_SKU["RR-BASE-BOARD"].name, "Motorized base board");
    assert.equal(CATALOG_BY_SKU["RR-BASE-BOARD"].priceCents, 5900);
    assert.equal(CATALOG_BY_SKU["RR-DRIVE-TRACKS"].name, "Track set");
    assert.equal(CATALOG_BY_SKU["RR-DRIVE-TRACKS"].priceCents, 1500);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-LOADER"].priceCents, 2900);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-DUMP"].priceCents, 2500);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-GARBAGE"].priceCents, 2500);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-FORKLIFT"].priceCents, 2500);
    assert.equal(CATALOG_BY_SKU["RR-ADDON-GRABBER"].priceCents, 1500);
    assert.equal(CATALOG_BY_SKU["RR-PLAYGROUND-STARTER"].name, "Ramp & platform starter kit");
    assert.equal(CATALOG_BY_SKU["RR-PLAYGROUND-STARTER"].priceCents, 2900);
    assert.equal(CATALOG_BY_SKU["RR-PLAYGROUND-PLATEAU"].name, "Multi-level platform kit");
    assert.equal(CATALOG_BY_SKU["RR-PLAYGROUND-PLATEAU"].priceCents, 8500);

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
      assert.equal(isSku(removedSku), false);
    }

    for (const removedId of [
      "base-motors",
      "base-hardware",
      "base-wood",
      "base-print",
      "wheels",
      "remote-board",
      "remote-shell",
      "kit-base-tracks",
    ]) {
      assert.equal(isCatalogItemId(removedId), false);
    }

    assert.equal(formatUsdCents(18900), "$189");
    assert.equal(formatUsdCents(18950), "$189.50");
  });
});

describe("cart storage and migration", () => {
  it("migrates legacy rigmote-cart-v1 once to rockingrigs-cart-v2 and drops removed or invalid items", () => {
    const storage = new MemoryStorage();
    storage.setItem(
      LEGACY_CART_STORAGE_KEY,
      JSON.stringify({
        "kit-starter": 2,
        loader: 99,
        "kit-base-tracks": 1,
        "base-wood": 3,
        "remote-board": 1,
        bogus: 5,
      }),
    );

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

  it("drops removed v2 SKUs gracefully when reading saved carts", () => {
    const storage = new MemoryStorage();
    storage.setItem(
      CART_STORAGE_KEY,
      JSON.stringify({
        "RR-KIT-BASE-TRACKS": 1,
        "RR-BASE-MOTORS": 2,
        "RR-REMOTE-SHELL": 1,
        "RR-DRIVE-TRACKS": 1,
        "RR-BASE-BOARD": 2,
      }),
    );

    const loaded = readCartFromStorage(storage);
    assert.deepEqual(loaded, { tracks: 1, "base-board": 2 });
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
      { ...CATALOG_BY_SKU["RR-KIT-STARTER"], priceCents: 17900 },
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
