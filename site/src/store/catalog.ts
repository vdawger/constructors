import { withAssetVersion } from "../assetVersion.ts";

export type BaseCoreComponentId = "base-board";

export type DriveComponentId = "tracks";

export type AddonComponentId = "loader" | "dump" | "combo" | "forklift" | "grabber";

export type PlaygroundComponentId = "playground" | "playground-plateau";

export type ComponentId = BaseCoreComponentId | DriveComponentId | AddonComponentId | PlaygroundComponentId;

export type KitId = "kit-starter" | "kit-base-wheels" | "kit-remote";

export type CartItemId = ComponentId | KitId;

export type Sku =
  | "RR-KIT-STARTER"
  | "RR-KIT-BASE-WHEELS"
  | "RR-KIT-REMOTE"
  | "RR-BASE-BOARD"
  | "RR-DRIVE-TRACKS"
  | "RR-ADDON-LOADER"
  | "RR-ADDON-DUMP"
  | "RR-ADDON-GARBAGE"
  | "RR-ADDON-FORKLIFT"
  | "RR-ADDON-GRABBER"
  | "RR-PLAYGROUND-STARTER"
  | "RR-PLAYGROUND-PLATEAU";

export type PreorderInfo = {
  readonly ships: "Fall 2027";
};

export type CatalogItem = {
  readonly sku: Sku;
  readonly id: CartItemId;
  readonly kind: "kit" | "component";
  readonly name: string;
  readonly priceCents: number;
  readonly currency: "usd";
  readonly description: string;
  readonly imagePath: string;
  readonly modelPath: string | null;
  readonly preorder: PreorderInfo;
  readonly maxQtyPerOrder: number;
  readonly sellerAccountId?: string;
  readonly platformFeeBps?: number;
};

export const SITE_ORIGIN = "https://rockingrigs.com";
export const SUPPORT_EMAIL = "support@rockingrigs.com";
export const PREORDER_SHIPS: PreorderInfo["ships"] = "Fall 2027";
export const PREORDER_SHORT_LABEL = "Pre-order · ships Fall 2027";
export const PREORDER_NOTICE = "Pre-order · estimated delivery Fall 2027";
export const DEFAULT_MAX_QTY_PER_ORDER = 20;
export const MAX_DISTINCT_LINES = 20;
export const MAX_TOTAL_QTY = 50;

const PREORDER: PreorderInfo = { ships: PREORDER_SHIPS };

export const CATALOG_ITEMS: readonly CatalogItem[] = [
  {
    sku: "RR-KIT-STARTER",
    id: "kit-starter",
    kind: "kit",
    name: "Starter pack",
    priceCents: 19900,
    currency: "usd",
    description: "Controllable base + remote + loader · Ages 14+ open-source RC maker kit",
    imagePath: withAssetVersion("/models/loader.webp"),
    modelPath: withAssetVersion("/models/loader.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-KIT-BASE-WHEELS",
    id: "kit-base-wheels",
    kind: "kit",
    name: "Controllable base",
    priceCents: 12500,
    currency: "usd",
    description:
      "Motorized board with 3× N20 gearmotors, bolted motor bridge and cradle, birch plywood, M3/M4 hardware, printed parts and wheels",
    imagePath: withAssetVersion("/models/skateboard.webp"),
    modelPath: withAssetVersion("/models/skateboard.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-KIT-REMOTE",
    id: "kit-remote",
    kind: "kit",
    name: "Remote",
    priceCents: 5500,
    currency: "usd",
    description: "Assembled nRF54L05 board, 8 buttons and printed shell (2×AAA)",
    imagePath: withAssetVersion("/models/remote.webp"),
    modelPath: withAssetVersion("/models/remote.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-BASE-BOARD",
    id: "base-board",
    kind: "component",
    name: "Motorized base board",
    priceCents: 7900,
    currency: "usd",
    description:
      "Controllable base PCB with nRF54L05 radio, 3.0 V LDO, 3× N20 50:1 gearmotors and a printed motor bridge",
    imagePath: withAssetVersion("/models/base-board.webp"),
    modelPath: withAssetVersion("/models/skateboard.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-DRIVE-TRACKS",
    id: "tracks",
    kind: "component",
    name: "Track set",
    priceCents: 1900,
    currency: "usd",
    description: "Click-together printed track links and four track wheels",
    imagePath: withAssetVersion("/models/tracks.webp"),
    modelPath: withAssetVersion("/models/tracks.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-LOADER",
    id: "loader",
    kind: "component",
    name: "Loader",
    priceCents: 2900,
    currency: "usd",
    description: "Front scoop add-on",
    imagePath: withAssetVersion("/models/loader.webp"),
    modelPath: withAssetVersion("/models/loader.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-DUMP",
    id: "dump",
    kind: "component",
    name: "Dump truck",
    priceCents: 2900,
    currency: "usd",
    description: "Tipping hopper bed add-on",
    imagePath: withAssetVersion("/models/dump.webp"),
    modelPath: withAssetVersion("/models/dump.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-GARBAGE",
    id: "combo",
    kind: "component",
    name: "Garbage truck",
    priceCents: 2900,
    currency: "usd",
    description: "Front scoop and tipping bed add-on",
    imagePath: withAssetVersion("/models/combo.webp"),
    modelPath: withAssetVersion("/models/combo.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-FORKLIFT",
    id: "forklift",
    kind: "component",
    name: "Forklift",
    priceCents: 2900,
    currency: "usd",
    description: "Vertical mast and forks add-on",
    imagePath: withAssetVersion("/models/forklift.webp"),
    modelPath: withAssetVersion("/models/forklift.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-GRABBER",
    id: "grabber",
    kind: "component",
    name: "Grabber head",
    priceCents: 1900,
    currency: "usd",
    description: "Claw head · requires a forklift",
    imagePath: withAssetVersion("/models/grabber.webp"),
    modelPath: withAssetVersion("/models/grabber.glb"),
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-PLAYGROUND-STARTER",
    id: "playground",
    kind: "component",
    name: "Ramp & platform starter kit",
    priceCents: 3500,
    currency: "usd",
    description:
      "Build the bridge: 1 platform, 2 glued ramps, 8 short blades, 4 long blades, 8 feet, 8 blocks and a crate, laser-cut from 3 mm birch (3 sheets)",
    imagePath: withAssetVersion("/models/playground.webp"),
    modelPath: null,
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-PLAYGROUND-PLATEAU",
    id: "playground-plateau",
    kind: "component",
    name: "Multi-level platform kit",
    priceCents: 8900,
    currency: "usd",
    description:
      "Build the plateau: 9 platforms (4 on the table, 4 raised one level, 1 approach tile), 1 glued ramp, 22 short blades, 14 long blades and 2 feet, laser-cut from 3 mm birch (9 sheets)",
    imagePath: withAssetVersion("/models/playground-plateau.webp"),
    modelPath: null,
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
];

export const CATALOG_BY_SKU: Readonly<Record<Sku, CatalogItem>> = Object.fromEntries(
  CATALOG_ITEMS.map((item) => [item.sku, item]),
) as Readonly<Record<Sku, CatalogItem>>;

export const CATALOG_BY_ID: Readonly<Record<CartItemId, CatalogItem>> = Object.fromEntries(
  CATALOG_ITEMS.map((item) => [item.id, item]),
) as Readonly<Record<CartItemId, CatalogItem>>;

export function isSku(value: string): value is Sku {
  return Object.hasOwn(CATALOG_BY_SKU, value);
}

export function isCatalogItemId(value: string): value is CartItemId {
  return Object.hasOwn(CATALOG_BY_ID, value);
}

export function skuForItemId(id: CartItemId): Sku {
  return CATALOG_BY_ID[id].sku;
}

export function itemIdForSku(sku: Sku): CartItemId {
  return CATALOG_BY_SKU[sku].id;
}

export function formatUsdCents(cents: number): string {
  const whole = cents % 100 === 0;
  const dollars = cents / 100;
  return whole ? `$${dollars.toFixed(0)}` : `$${dollars.toFixed(2)}`;
}
