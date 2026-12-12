import { pathToFileURL } from "node:url";
import { CATALOG_ITEMS, type CatalogItem, SITE_ORIGIN } from "../src/store/catalog.ts";

export type StripeProduct = {
  id: string;
  name: string;
  description: string | null;
  active: boolean;
  images: string[];
  default_price: string | { id: string } | null;
  metadata: Record<string, string>;
};

export type StripePrice = {
  id: string;
  product: string;
  active: boolean;
  currency: string;
  unit_amount: number | null;
  lookup_key: string | null;
};

export type SyncItemResult = {
  sku: string;
  productAction: "create" | "update" | "unchanged";
  priceAction: "create" | "rotate" | "unchanged";
  productId: string | null;
  priceId: string | null;
  archivedPriceIds: string[];
};

export type SyncSummary = {
  dryRun: boolean;
  items: SyncItemResult[];
  productsCreated: number;
  productsUpdated: number;
  productsUnchanged: number;
  pricesCreated: number;
  pricesRotated: number;
  pricesUnchanged: number;
};

export type SyncOptions = {
  secretKey: string;
  dryRun: boolean;
  items?: readonly CatalogItem[];
  siteOrigin?: string;
  apiBase?: string;
  fetchImpl?: typeof fetch;
};

const DEFAULT_STRIPE_API_BASE = "https://api.stripe.com";

function encodeForm(entries: Record<string, string>): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(entries)) {
    params.append(key, value);
  }
  return params.toString();
}

function defaultPriceId(product: StripeProduct): string | null {
  if (typeof product.default_price === "string") return product.default_price;
  if (product.default_price && typeof product.default_price.id === "string") {
    return product.default_price.id;
  }
  return null;
}

function buildProductDescription(item: CatalogItem): string {
  return `${item.description} · Pre-order (estimated delivery ${item.preorder.ships})`;
}

function productNeedsUpdate(
  existing: StripeProduct,
  expectedName: string,
  expectedDescription: string,
  expectedImage: string,
  item: CatalogItem,
): boolean {
  if (existing.name !== expectedName) return true;
  if ((existing.description ?? "") !== expectedDescription) return true;
  if (!existing.active) return true;
  if (existing.images.length !== 1 || existing.images[0] !== expectedImage) return true;
  if (existing.metadata["sku"] !== item.sku) return true;
  if (existing.metadata["preorder_ships"] !== item.preorder.ships) return true;
  if (existing.metadata["kind"] !== item.kind) return true;
  return false;
}

async function stripeRequest<T>(
  fetchImpl: typeof fetch,
  apiBase: string,
  secretKey: string,
  method: "GET" | "POST",
  path: string,
  form?: Record<string, string>,
): Promise<T> {
  const headers: Record<string, string> = {
    Authorization: `Bearer ${secretKey}`,
  };
  const init: RequestInit = { method, headers };
  if (method === "POST" && form) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    init.body = encodeForm(form);
  }
  const response = await fetchImpl(`${apiBase}${path}`, init);
  const text = await response.text();
  let parsed: unknown = null;
  try {
    parsed = JSON.parse(text);
  } catch {
    parsed = null;
  }
  if (!response.ok) {
    const message =
      typeof parsed === "object" &&
      parsed !== null &&
      "error" in parsed &&
      typeof (parsed as { error?: { message?: unknown } }).error?.message === "string"
        ? String((parsed as { error: { message: string } }).error.message)
        : `HTTP ${response.status}: ${text.slice(0, 200)}`;
    throw new Error(`Stripe API ${method} ${path} failed: ${message}`);
  }
  return parsed as T;
}

export async function syncCatalogToStripe(options: SyncOptions): Promise<SyncSummary> {
  const secretKey = options.secretKey.trim();
  if (!secretKey) {
    throw new Error("STRIPE_SECRET_KEY is required.");
  }

  const fetchImpl = options.fetchImpl ?? fetch;
  const apiBase = (options.apiBase ?? DEFAULT_STRIPE_API_BASE).replace(/\/+$/, "");
  const siteOrigin = (options.siteOrigin ?? SITE_ORIGIN).replace(/\/+$/, "");
  const catalog = options.items ?? CATALOG_ITEMS;
  const results: SyncItemResult[] = [];

  for (const item of catalog) {
    const expectedImage = `${siteOrigin}${item.imagePath}`;
    const expectedDescription = buildProductDescription(item);
    const searchQuery = `metadata['sku']:'${item.sku}'`;
    const searchPath = `/v1/products/search?query=${encodeURIComponent(searchQuery)}&limit=5`;
    const searchResult = await stripeRequest<{ data: StripeProduct[] }>(
      fetchImpl,
      apiBase,
      secretKey,
      "GET",
      searchPath,
    );
    const existing = searchResult.data.find((p) => p.metadata["sku"] === item.sku) ?? null;

    let productId: string | null = existing?.id ?? null;
    let productAction: SyncItemResult["productAction"] = "unchanged";

    if (!existing) {
      productAction = "create";
      if (!options.dryRun) {
        const created = await stripeRequest<StripeProduct>(
          fetchImpl,
          apiBase,
          secretKey,
          "POST",
          "/v1/products",
          {
            name: item.name,
            description: expectedDescription,
            active: "true",
            "images[0]": expectedImage,
            "metadata[sku]": item.sku,
            "metadata[preorder_ships]": item.preorder.ships,
            "metadata[kind]": item.kind,
          },
        );
        productId = created.id;
      }
    } else if (productNeedsUpdate(existing, item.name, expectedDescription, expectedImage, item)) {
      productAction = "update";
      if (!options.dryRun) {
        await stripeRequest<StripeProduct>(
          fetchImpl,
          apiBase,
          secretKey,
          "POST",
          `/v1/products/${encodeURIComponent(existing.id)}`,
          {
            name: item.name,
            description: expectedDescription,
            active: "true",
            "images[0]": expectedImage,
            "metadata[sku]": item.sku,
            "metadata[preorder_ships]": item.preorder.ships,
            "metadata[kind]": item.kind,
          },
        );
      }
    }

    let priceAction: SyncItemResult["priceAction"] = "unchanged";
    let priceId: string | null = null;
    const archivedPriceIds: string[] = [];

    if (!existing) {
      priceAction = "create";
      if (!options.dryRun && productId) {
        const createdPrice = await stripeRequest<StripePrice>(
          fetchImpl,
          apiBase,
          secretKey,
          "POST",
          "/v1/prices",
          {
            product: productId,
            currency: item.currency,
            unit_amount: String(item.priceCents),
            lookup_key: item.sku,
            transfer_lookup_key: "true",
            "metadata[sku]": item.sku,
          },
        );
        priceId = createdPrice.id;
        await stripeRequest<StripeProduct>(
          fetchImpl,
          apiBase,
          secretKey,
          "POST",
          `/v1/products/${encodeURIComponent(productId)}`,
          { default_price: createdPrice.id },
        );
      }
    } else {
      const priceList = await stripeRequest<{ data: StripePrice[] }>(
        fetchImpl,
        apiBase,
        secretKey,
        "GET",
        `/v1/prices?product=${encodeURIComponent(existing.id)}&active=true&limit=100`,
      );
      const matchingPrice =
        priceList.data.find(
          (p) =>
            p.active &&
            p.unit_amount === item.priceCents &&
            p.currency.toLowerCase() === item.currency &&
            p.lookup_key === item.sku,
        ) ?? null;

      if (matchingPrice) {
        priceId = matchingPrice.id;
        priceAction = "unchanged";
        if (defaultPriceId(existing) !== matchingPrice.id) {
          if (productAction === "unchanged") productAction = "update";
          if (!options.dryRun) {
            await stripeRequest<StripeProduct>(
              fetchImpl,
              apiBase,
              secretKey,
              "POST",
              `/v1/products/${encodeURIComponent(existing.id)}`,
              { default_price: matchingPrice.id },
            );
          }
        }
      } else {
        const stalePrices = priceList.data.filter((p) => p.active);
        priceAction = stalePrices.length > 0 ? "rotate" : "create";
        for (const stale of stalePrices) archivedPriceIds.push(stale.id);

        if (!options.dryRun) {
          const newPrice = await stripeRequest<StripePrice>(
            fetchImpl,
            apiBase,
            secretKey,
            "POST",
            "/v1/prices",
            {
              product: existing.id,
              currency: item.currency,
              unit_amount: String(item.priceCents),
              lookup_key: item.sku,
              transfer_lookup_key: "true",
              "metadata[sku]": item.sku,
            },
          );
          priceId = newPrice.id;
          await stripeRequest<StripeProduct>(
            fetchImpl,
            apiBase,
            secretKey,
            "POST",
            `/v1/products/${encodeURIComponent(existing.id)}`,
            { default_price: newPrice.id },
          );
          for (const stale of stalePrices) {
            await stripeRequest<StripePrice>(
              fetchImpl,
              apiBase,
              secretKey,
              "POST",
              `/v1/prices/${encodeURIComponent(stale.id)}`,
              { active: "false" },
            );
          }
        }
      }
    }

    results.push({
      sku: item.sku,
      productAction,
      priceAction,
      productId,
      priceId,
      archivedPriceIds,
    });
  }

  return {
    dryRun: options.dryRun,
    items: results,
    productsCreated: results.filter((r) => r.productAction === "create").length,
    productsUpdated: results.filter((r) => r.productAction === "update").length,
    productsUnchanged: results.filter((r) => r.productAction === "unchanged").length,
    pricesCreated: results.filter((r) => r.priceAction === "create").length,
    pricesRotated: results.filter((r) => r.priceAction === "rotate").length,
    pricesUnchanged: results.filter((r) => r.priceAction === "unchanged").length,
  };
}

export function formatSyncSummary(summary: SyncSummary): string {
  const lines: string[] = [
    summary.dryRun ? "Stripe catalog sync (DRY RUN)" : "Stripe catalog sync",
    "------------------------------------------------------------",
  ];
  for (const item of summary.items) {
    const archiveNote =
      item.archivedPriceIds.length > 0 ? ` archive=[${item.archivedPriceIds.join(",")}]` : "";
    lines.push(
      `${item.sku.padEnd(24)} product=${item.productAction.padEnd(9)} price=${item.priceAction.padEnd(9)}${archiveNote}`,
    );
  }
  lines.push("------------------------------------------------------------");
  lines.push(
    `Products: ${summary.productsCreated} created, ${summary.productsUpdated} updated, ${summary.productsUnchanged} unchanged`,
  );
  lines.push(
    `Prices:   ${summary.pricesCreated} created, ${summary.pricesRotated} rotated, ${summary.pricesUnchanged} unchanged`,
  );
  return lines.join("\n");
}

async function runCli(): Promise<void> {
  const args = new Set(process.argv.slice(2));
  const dryRun = args.has("--dry-run");
  const secretKey = process.env["STRIPE_SECRET_KEY"] ?? "";
  if (!secretKey.trim()) {
    console.error("Error: STRIPE_SECRET_KEY environment variable is required.");
    process.exitCode = 1;
    return;
  }
  const summary = await syncCatalogToStripe({
    secretKey,
    dryRun,
    apiBase: process.env["STRIPE_API_BASE"] ?? DEFAULT_STRIPE_API_BASE,
  });
  console.log(formatSyncSummary(summary));
}

const isEntrypoint = process.argv[1] !== undefined && import.meta.url === pathToFileURL(process.argv[1]).href;

if (isEntrypoint) {
  runCli().catch((err: unknown) => {
    console.error(err instanceof Error ? err.message : String(err));
    process.exitCode = 1;
  });
}
