import {
  CATALOG_BY_ID,
  CATALOG_BY_SKU,
  type CartItemId,
  isCatalogItemId,
  isSku,
  type Sku,
  skuForItemId,
} from "./catalog.ts";

export type Cart = Partial<Record<CartItemId, number>>;

export type CheckoutRequestItem = {
  readonly sku: Sku;
  readonly qty: number;
};

export type StorageLike = Pick<Storage, "getItem" | "setItem" | "removeItem">;

export const CART_STORAGE_KEY = "rockingrigs-cart-v2";
export const LEGACY_CART_STORAGE_KEY = "rigmote-cart-v1";

export function sanitizeCart(raw: unknown): Cart {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) return {};
  const result: Cart = {};
  for (const [key, value] of Object.entries(raw)) {
    let itemId: CartItemId | null = null;
    if (isCatalogItemId(key)) {
      itemId = key;
    } else if (isSku(key)) {
      itemId = CATALOG_BY_SKU[key].id;
    }
    if (!itemId) continue;
    if (typeof value !== "number" || !Number.isFinite(value)) continue;
    const maxQty = CATALOG_BY_ID[itemId].maxQtyPerOrder;
    const prev = result[itemId] ?? 0;
    const added = Math.floor(value);
    if (added <= 0) continue;
    const qty = Math.min(maxQty, prev + added);
    if (qty > 0) result[itemId] = qty;
  }
  return result;
}

function serializeV2(cart: Cart): string {
  const bySku: Partial<Record<Sku, number>> = {};
  for (const [key, qty] of Object.entries(cart)) {
    if (!isCatalogItemId(key) || typeof qty !== "number" || qty <= 0) continue;
    const item = CATALOG_BY_ID[key];
    bySku[item.sku] = Math.min(item.maxQtyPerOrder, Math.floor(qty));
  }
  return JSON.stringify(bySku);
}

export function readCartFromStorage(storage: StorageLike): Cart {
  try {
    const rawV2 = storage.getItem(CART_STORAGE_KEY);
    if (rawV2 !== null) {
      return sanitizeCart(JSON.parse(rawV2));
    }
    const rawLegacy = storage.getItem(LEGACY_CART_STORAGE_KEY);
    if (rawLegacy !== null) {
      const migrated = sanitizeCart(JSON.parse(rawLegacy));
      if (Object.keys(migrated).length > 0) {
        storage.setItem(CART_STORAGE_KEY, serializeV2(migrated));
      }
      storage.removeItem(LEGACY_CART_STORAGE_KEY);
      return migrated;
    }
    return {};
  } catch {
    return {};
  }
}

export function writeCartToStorage(storage: StorageLike, cart: Cart): void {
  try {
    const clean = sanitizeCart(cart);
    if (Object.keys(clean).length === 0) {
      storage.removeItem(CART_STORAGE_KEY);
    } else {
      storage.setItem(CART_STORAGE_KEY, serializeV2(clean));
    }
    storage.removeItem(LEGACY_CART_STORAGE_KEY);
  } catch {
    return;
  }
}

function safeLocalStorage(): StorageLike | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function readStoredCart(): Cart {
  const storage = safeLocalStorage();
  return storage ? readCartFromStorage(storage) : {};
}

export function writeStoredCart(cart: Cart): void {
  const storage = safeLocalStorage();
  if (storage) writeCartToStorage(storage, cart);
  syncHeaderCartBadges(cart);
}

export function clearStoredCart(): void {
  writeStoredCart({});
}

export function addToStoredCart(id: CartItemId, delta = 1): Cart {
  const cart = readStoredCart();
  const maxQty = CATALOG_BY_ID[id].maxQtyPerOrder;
  const next = Math.max(0, Math.min(maxQty, (cart[id] ?? 0) + Math.floor(delta)));
  if (next === 0) delete cart[id];
  else cart[id] = next;
  writeStoredCart(cart);
  return cart;
}

export function cartItemCount(cart: Cart): number {
  let total = 0;
  for (const qty of Object.values(cart)) {
    if (typeof qty === "number" && Number.isFinite(qty) && qty > 0) {
      total += Math.floor(qty);
    }
  }
  return total;
}

export function cartToCheckoutItems(cart: Cart): CheckoutRequestItem[] {
  const clean = sanitizeCart(cart);
  const items: CheckoutRequestItem[] = [];
  for (const [key, qty] of Object.entries(clean)) {
    if (!isCatalogItemId(key) || typeof qty !== "number" || qty <= 0) continue;
    items.push({ sku: skuForItemId(key), qty });
  }
  return items;
}

export function syncHeaderCartBadges(cart: Cart = readStoredCart()): void {
  const count = cartItemCount(cart);
  for (const badge of document.querySelectorAll("[data-header-cart-badge]")) {
    if (!(badge instanceof HTMLElement)) continue;
    badge.textContent = String(count);
    badge.hidden = count === 0;
  }
}

export function initHeaderCartBadgeSync(): void {
  syncHeaderCartBadges();
  window.addEventListener("storage", (event) => {
    if (event.key === null || event.key === CART_STORAGE_KEY || event.key === LEGACY_CART_STORAGE_KEY) {
      syncHeaderCartBadges();
    }
  });
}
