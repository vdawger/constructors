import {
  type AddonComponentId,
  type BaseCoreComponentId,
  CATALOG_BY_ID,
  type CartItemId,
  type ComponentId,
  type DriveComponentId,
  type KitId,
  type PlaygroundComponentId,
  PREORDER_NOTICE,
  PREORDER_SHORT_LABEL,
  type PreorderInfo,
  type RemoteComponentId,
  type Sku,
} from "../store/catalog.ts";
import type { ModelName } from "../three/models.ts";

export type {
  AddonComponentId,
  BaseCoreComponentId,
  CartItemId,
  ComponentId,
  DriveComponentId,
  KitId,
  PlaygroundComponentId,
  PreorderInfo,
  RemoteComponentId,
  Sku,
};

export { CART_STORAGE_KEY } from "../store/cart.ts";
export {
  CATALOG_BY_ID,
  CATALOG_BY_SKU,
  CATALOG_ITEMS,
  formatUsdCents,
  isSku,
  PREORDER_NOTICE,
  PREORDER_SHIPS,
  PREORDER_SHORT_LABEL,
  SUPPORT_EMAIL,
} from "../store/catalog.ts";

export type Makeable = "laser" | "print" | null;

export type CatalogGroupId = "kits" | "base" | "drive" | "remote" | "addons" | "playground";

export type PartRole =
  | "base-pcb"
  | "base-motors"
  | "base-hardware"
  | "base-wood"
  | "base-print"
  | "base-wheels"
  | "tracks"
  | "remote-pcb"
  | "remote-shell"
  | "addon"
  | "grabber-head";

export type ModelMapping =
  | {
      source: "glb";
      model: ModelName;
      partRole: PartRole;
      fallbackBox?: readonly [number, number, number];
    }
  | {
      source: "placeholder";
      shape: "playground";
      size: readonly [number, number, number];
    };

export type ComponentDef = {
  id: ComponentId;
  sku: Sku;
  name: string;
  shortName: string;
  description: string;
  price: number;
  priceCents: number;
  maxQtyPerOrder: number;
  preorder: PreorderInfo;
  group: Exclude<CatalogGroupId, "kits">;
  makeable: Makeable;
  icon: string;
  thumb?: string;
  note?: string;
};

export type KitDef = {
  id: KitId;
  sku: Sku;
  name: string;
  description: string;
  price: number;
  priceCents: number;
  maxQtyPerOrder: number;
  preorder: PreorderInfo;
  components: readonly ComponentId[];
  icon: string;
  thumb: string;
  badge?: string;
  driveVariant?: DriveComponentId;
};

export const PRICE_LABEL = PREORDER_SHORT_LABEL;
export const CHECKOUT_PREORDER_NOTICE = PREORDER_NOTICE;
export const BATTERIES_NOTE = "Bring your own: 3×AAA per base, 2×AA per remote";
export const GITHUB_URL = "https://github.com/vdawger/constructors";

export const BASE_CORE_COMPONENTS: readonly BaseCoreComponentId[] = [
  "base-board",
  "base-motors",
  "base-hardware",
  "base-wood",
  "base-print",
];

export const DRIVE_COMPONENTS: readonly DriveComponentId[] = ["wheels", "tracks"];

export const REMOTE_COMPONENTS: readonly RemoteComponentId[] = ["remote-board", "remote-shell"];

export const ADDON_COMPONENTS: readonly AddonComponentId[] = [
  "loader",
  "dump",
  "combo",
  "forklift",
  "grabber",
];

type ComponentUiMeta = {
  id: ComponentId;
  shortName: string;
  group: Exclude<CatalogGroupId, "kits">;
  makeable: Makeable;
  icon: string;
  thumb?: string;
  note?: string;
};

const COMPONENT_UI_META: readonly ComponentUiMeta[] = [
  { id: "base-board", shortName: "board", group: "base", makeable: null, icon: "i-chip" },
  { id: "base-motors", shortName: "motors", group: "base", makeable: null, icon: "i-bolt" },
  { id: "base-hardware", shortName: "hardware", group: "base", makeable: null, icon: "i-screw" },
  { id: "base-wood", shortName: "wood", group: "base", makeable: "laser", icon: "i-laser" },
  { id: "base-print", shortName: "printed parts", group: "base", makeable: "print", icon: "i-printer" },
  { id: "wheels", shortName: "wheels", group: "drive", makeable: "print", icon: "i-wheels" },
  { id: "tracks", shortName: "tracks", group: "drive", makeable: "print", icon: "i-tracks" },
  { id: "remote-board", shortName: "remote board", group: "remote", makeable: null, icon: "i-chip" },
  { id: "remote-shell", shortName: "remote shell", group: "remote", makeable: "print", icon: "i-signal" },
  {
    id: "loader",
    shortName: "loader",
    group: "addons",
    makeable: null,
    icon: "i-loader",
    thumb: "/models/loader.webp",
  },
  {
    id: "dump",
    shortName: "dump truck",
    group: "addons",
    makeable: null,
    icon: "i-dump",
    thumb: "/models/dump.webp",
  },
  {
    id: "combo",
    shortName: "garbage truck",
    group: "addons",
    makeable: null,
    icon: "i-combo",
    thumb: "/models/combo.webp",
  },
  {
    id: "forklift",
    shortName: "forklift",
    group: "addons",
    makeable: null,
    icon: "i-forklift",
    thumb: "/models/forklift.webp",
  },
  {
    id: "grabber",
    shortName: "grabber",
    group: "addons",
    makeable: null,
    icon: "i-grabber",
    thumb: "/models/grabber.webp",
    note: "Needs a forklift",
  },
  {
    id: "playground",
    shortName: "playground",
    group: "playground",
    makeable: null,
    icon: "i-playground",
  },
];

export const COMPONENTS: readonly ComponentDef[] = COMPONENT_UI_META.map((meta) => {
  const item = CATALOG_BY_ID[meta.id];
  const base: ComponentDef = {
    id: meta.id,
    sku: item.sku,
    name: item.name,
    shortName: meta.shortName,
    description: item.description,
    price: item.priceCents / 100,
    priceCents: item.priceCents,
    maxQtyPerOrder: item.maxQtyPerOrder,
    preorder: item.preorder,
    group: meta.group,
    makeable: meta.makeable,
    icon: meta.icon,
  };
  if (meta.thumb !== undefined) base.thumb = meta.thumb;
  if (meta.note !== undefined) base.note = meta.note;
  return base;
});

type KitUiMeta = {
  id: KitId;
  components: readonly ComponentId[];
  icon: string;
  thumb: string;
  badge?: string;
  driveVariant?: DriveComponentId;
};

const KIT_UI_META: readonly KitUiMeta[] = [
  {
    id: "kit-starter",
    components: [
      "base-board",
      "base-motors",
      "base-hardware",
      "base-wood",
      "base-print",
      "wheels",
      "remote-board",
      "remote-shell",
      "loader",
    ],
    icon: "i-gift",
    thumb: "/models/loader.webp",
    badge: "Best value · Save $18",
  },
  {
    id: "kit-base-wheels",
    components: ["base-board", "base-motors", "base-hardware", "base-wood", "base-print", "wheels"],
    icon: "i-wheels",
    thumb: "/models/skateboard.webp",
    driveVariant: "wheels",
  },
  {
    id: "kit-base-tracks",
    components: ["base-board", "base-motors", "base-hardware", "base-wood", "base-print", "tracks"],
    icon: "i-tracks",
    thumb: "/models/skateboard.webp",
    driveVariant: "tracks",
  },
  {
    id: "kit-remote",
    components: ["remote-board", "remote-shell"],
    icon: "i-signal",
    thumb: "/models/remote.webp",
  },
];

export const KITS: readonly KitDef[] = KIT_UI_META.map((meta) => {
  const item = CATALOG_BY_ID[meta.id];
  const base: KitDef = {
    id: meta.id,
    sku: item.sku,
    name: item.name,
    description: item.description,
    price: item.priceCents / 100,
    priceCents: item.priceCents,
    maxQtyPerOrder: item.maxQtyPerOrder,
    preorder: item.preorder,
    components: meta.components,
    icon: meta.icon,
    thumb: meta.thumb,
  };
  if (meta.badge !== undefined) base.badge = meta.badge;
  if (meta.driveVariant !== undefined) base.driveVariant = meta.driveVariant;
  return base;
});

export const COMPONENT_MODELS: Record<ComponentId, ModelMapping> = {
  "base-board": {
    source: "glb",
    model: "skateboard",
    partRole: "base-pcb",
    fallbackBox: [0.095, 0.014, 0.068],
  },
  "base-motors": {
    source: "glb",
    model: "skateboard",
    partRole: "base-motors",
    fallbackBox: [0.03, 0.016, 0.055],
  },
  "base-hardware": {
    source: "glb",
    model: "skateboard",
    partRole: "base-hardware",
    fallbackBox: [0.06, 0.012, 0.07],
  },
  "base-wood": {
    source: "glb",
    model: "skateboard",
    partRole: "base-wood",
  },
  "base-print": {
    source: "glb",
    model: "skateboard",
    partRole: "base-print",
  },
  wheels: {
    source: "glb",
    model: "skateboard",
    partRole: "base-wheels",
  },
  tracks: {
    source: "glb",
    model: "tracks",
    partRole: "tracks",
  },
  "remote-board": {
    source: "glb",
    model: "remote",
    partRole: "remote-pcb",
    fallbackBox: [0.088, 0.012, 0.048],
  },
  "remote-shell": {
    source: "glb",
    model: "remote",
    partRole: "remote-shell",
  },
  loader: {
    source: "glb",
    model: "loader",
    partRole: "addon",
  },
  dump: {
    source: "glb",
    model: "dump",
    partRole: "addon",
  },
  combo: {
    source: "glb",
    model: "combo",
    partRole: "addon",
  },
  forklift: {
    source: "glb",
    model: "forklift",
    partRole: "addon",
  },
  grabber: {
    source: "glb",
    model: "grabber",
    partRole: "grabber-head",
  },
  playground: {
    source: "placeholder",
    shape: "playground",
    size: [0.34, 0.082, 0.22],
  },
};

export const COMPONENT_BY_ID: Record<ComponentId, ComponentDef> = Object.fromEntries(
  COMPONENTS.map((c) => [c.id, c]),
) as Record<ComponentId, ComponentDef>;

export const KIT_BY_ID: Record<KitId, KitDef> = Object.fromEntries(KITS.map((k) => [k.id, k])) as Record<
  KitId,
  KitDef
>;

export const CATALOG_GROUPS: readonly { id: CatalogGroupId; title: string; subtitle: string }[] = [
  { id: "kits", title: "Kits", subtitle: "Complete bundles priced below individual parts" },
  { id: "base", title: "Controllable base", subtitle: "Every part inside the chassis" },
  { id: "drive", title: "Wheels & tracks", subtitle: "Choose one drive set per base" },
  { id: "remote", title: "Remote", subtitle: "One remote drives up to 8 bases" },
  { id: "addons", title: "Add-ons", subtitle: "Snap onto any controllable base" },
  { id: "playground", title: "Playground", subtitle: "Optional yard pieces for the floor" },
];

export function isComponentId(value: string): value is ComponentId {
  return Object.hasOwn(COMPONENT_BY_ID, value);
}

export function isKitId(value: string): value is KitId {
  return Object.hasOwn(KIT_BY_ID, value);
}

export function isCartItemId(value: string): value is CartItemId {
  return isComponentId(value) || isKitId(value);
}

export function itemName(id: CartItemId): string {
  return isKitId(id) ? KIT_BY_ID[id].name : COMPONENT_BY_ID[id].name;
}

export function itemPrice(id: CartItemId): number {
  return isKitId(id) ? KIT_BY_ID[id].price : COMPONENT_BY_ID[id].price;
}
