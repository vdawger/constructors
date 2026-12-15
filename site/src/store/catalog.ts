export type BaseCoreComponentId = "base-board" | "base-motors" | "base-hardware" | "base-wood" | "base-print";

export type DriveComponentId = "wheels" | "tracks";

export type RemoteComponentId = "remote-board" | "remote-shell";

export type AddonComponentId = "loader" | "dump" | "combo" | "forklift" | "grabber";

export type PlaygroundComponentId = "playground";

export type ComponentId =
  | BaseCoreComponentId
  | DriveComponentId
  | RemoteComponentId
  | AddonComponentId
  | PlaygroundComponentId;

export type KitId = "kit-starter" | "kit-base-wheels" | "kit-base-tracks" | "kit-remote";

export type CartItemId = ComponentId | KitId;

export type Sku =
  | "RR-BASE-BOARD"
  | "RR-BASE-MOTORS"
  | "RR-BASE-HARDWARE"
  | "RR-BASE-WOOD"
  | "RR-BASE-PRINT"
  | "RR-DRIVE-WHEELS"
  | "RR-DRIVE-TRACKS"
  | "RR-REMOTE-BOARD"
  | "RR-REMOTE-SHELL"
  | "RR-ADDON-LOADER"
  | "RR-ADDON-DUMP"
  | "RR-ADDON-GARBAGE"
  | "RR-ADDON-FORKLIFT"
  | "RR-ADDON-GRABBER"
  | "RR-PLAYGROUND-STARTER"
  | "RR-KIT-BASE-WHEELS"
  | "RR-KIT-BASE-TRACKS"
  | "RR-KIT-REMOTE"
  | "RR-KIT-STARTER";

export type PreorderInfo = {
  readonly ships: "Spring 2027";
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
export const PREORDER_SHIPS: PreorderInfo["ships"] = "Spring 2027";
export const PREORDER_SHORT_LABEL = "Pre-order · ships Spring 2027";
export const PREORDER_NOTICE = "Pre-order · estimated delivery Spring 2027";
export const DEFAULT_MAX_QTY_PER_ORDER = 20;
export const MAX_DISTINCT_LINES = 20;
export const MAX_TOTAL_QTY = 50;

const PREORDER: PreorderInfo = { ships: PREORDER_SHIPS };

export const CATALOG_ITEMS: readonly CatalogItem[] = [
  {
    sku: "RR-BASE-BOARD",
    id: "base-board",
    kind: "component",
    name: "Base board",
    priceCents: 7500,
    currency: "usd",
    description: "Assembled PCB with radio and motor drivers",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/skateboard.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-BASE-MOTORS",
    id: "base-motors",
    kind: "component",
    name: "Drive motors",
    priceCents: 2500,
    currency: "usd",
    description: "3× N20 gearmotors",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/skateboard.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-BASE-HARDWARE",
    id: "base-hardware",
    kind: "component",
    name: "Base hardware pack",
    priceCents: 1500,
    currency: "usd",
    description: "M3 screws, lock nuts, threaded rod, epoxy",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/skateboard.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-BASE-WOOD",
    id: "base-wood",
    kind: "component",
    name: "Base wood kit",
    priceCents: 1500,
    currency: "usd",
    description: "Pre-cut birch plywood",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/skateboard.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-BASE-PRINT",
    id: "base-print",
    kind: "component",
    name: "Base printed parts",
    priceCents: 1500,
    currency: "usd",
    description: "PTO gear, drive hubs, front axles, clips",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/skateboard.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-DRIVE-WHEELS",
    id: "wheels",
    kind: "component",
    name: "Wheel set",
    priceCents: 1500,
    currency: "usd",
    description: "Printed rims + TPU tyres",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/skateboard.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-DRIVE-TRACKS",
    id: "tracks",
    kind: "component",
    name: "Track set",
    priceCents: 1500,
    currency: "usd",
    description: "TPU tracks that slip over the standard wheels",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/tracks.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-REMOTE-BOARD",
    id: "remote-board",
    kind: "component",
    name: "Remote board",
    priceCents: 7900,
    currency: "usd",
    description: "Assembled PCB, 8 buttons",
    imagePath: "/models/remote.webp",
    modelPath: "/models/remote.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-REMOTE-SHELL",
    id: "remote-shell",
    kind: "component",
    name: "Remote shell",
    priceCents: 2500,
    currency: "usd",
    description: "Printed housing and standoffs",
    imagePath: "/models/remote.webp",
    modelPath: "/models/remote.glb",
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
    imagePath: "/models/loader.webp",
    modelPath: "/models/loader.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-DUMP",
    id: "dump",
    kind: "component",
    name: "Dump truck",
    priceCents: 2500,
    currency: "usd",
    description: "Tipping hopper bed add-on",
    imagePath: "/models/dump.webp",
    modelPath: "/models/dump.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-GARBAGE",
    id: "combo",
    kind: "component",
    name: "Garbage truck",
    priceCents: 2500,
    currency: "usd",
    description: "Rear-loader compactor add-on",
    imagePath: "/models/combo.webp",
    modelPath: "/models/combo.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-FORKLIFT",
    id: "forklift",
    kind: "component",
    name: "Forklift",
    priceCents: 2500,
    currency: "usd",
    description: "Vertical mast and forks add-on",
    imagePath: "/models/forklift.webp",
    modelPath: "/models/forklift.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-ADDON-GRABBER",
    id: "grabber",
    kind: "component",
    name: "Grabber head",
    priceCents: 1500,
    currency: "usd",
    description: "Claw head · requires a forklift",
    imagePath: "/models/grabber.webp",
    modelPath: "/models/grabber.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-PLAYGROUND-STARTER",
    id: "playground",
    kind: "component",
    name: "Playground starter",
    priceCents: 2900,
    currency: "usd",
    description: "Platform, ramps, pylons, crate",
    imagePath: "/models/loader.webp",
    modelPath: null,
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-KIT-BASE-WHEELS",
    id: "kit-base-wheels",
    kind: "kit",
    name: "Controllable base kit (wheeled)",
    priceCents: 15900,
    currency: "usd",
    description: "Board, 3 motors, hardware, plywood, printed parts + wheels",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/skateboard.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-KIT-BASE-TRACKS",
    id: "kit-base-tracks",
    kind: "kit",
    name: "Controllable base kit (tracked)",
    priceCents: 15900,
    currency: "usd",
    description: "Board, 3 motors, hardware, plywood, printed parts + tracks",
    imagePath: "/models/skateboard.webp",
    modelPath: "/models/tracks.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-KIT-REMOTE",
    id: "kit-remote",
    kind: "kit",
    name: "Remote kit",
    priceCents: 9900,
    currency: "usd",
    description: "Assembled board, 8 buttons, printed shell",
    imagePath: "/models/remote.webp",
    modelPath: "/models/remote.glb",
    preorder: PREORDER,
    maxQtyPerOrder: DEFAULT_MAX_QTY_PER_ORDER,
  },
  {
    sku: "RR-KIT-STARTER",
    id: "kit-starter",
    kind: "kit",
    name: "Starter bundle",
    priceCents: 26900,
    currency: "usd",
    description: "Controllable base + remote + loader",
    imagePath: "/models/loader.webp",
    modelPath: "/models/loader.glb",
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
