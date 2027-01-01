import { withAssetVersion } from "../assetVersion.ts";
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

export type CatalogGroupId = "kits" | "addons" | "playground" | "diy";

export type SceneBasePartId = "base-board" | "base-wood" | "base-print" | "base-hardware" | "wheels";

export type SceneRemotePartId = "remote-board" | "remote-shell";

export type ScenePartId =
  | SceneBasePartId
  | SceneRemotePartId
  | "tracks"
  | AddonComponentId
  | PlaygroundComponentId;

export type MissingTargetId =
  | "kit-base-wheels"
  | "kit-remote"
  | "forklift"
  | "base-wood"
  | "base-print"
  | "wheels"
  | "base-hardware";

export type MissingTargetMeta = {
  readonly id: MissingTargetId;
  readonly name: string;
  readonly shortName: string;
  readonly description: string;
  readonly makeable: Makeable;
  readonly buyableId: CartItemId | null;
};

export type PartRole =
  | "base-pcb"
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
  components: readonly ScenePartId[];
  icon: string;
  thumb: string;
  badge?: string;
};

export const PRICE_LABEL = PREORDER_SHORT_LABEL;
export const CHECKOUT_PREORDER_NOTICE = PREORDER_NOTICE;
export const BATTERIES_NOTE = "Bring your own: 3×AAA per base (NiMH supported), 2×AAA per remote";
export const GITHUB_URL = "https://github.com/vdawger/constructors";

export const SCENE_BASE_PARTS: readonly SceneBasePartId[] = [
  "base-board",
  "base-wood",
  "base-print",
  "base-hardware",
  "wheels",
];

export const SCENE_DIY_BASE_PARTS: readonly Exclude<SceneBasePartId, "base-board">[] = [
  "base-wood",
  "base-print",
  "wheels",
  "base-hardware",
];

export const SCENE_REMOTE_PARTS: readonly SceneRemotePartId[] = ["remote-board", "remote-shell"];

export const ADDON_COMPONENTS: readonly AddonComponentId[] = [
  "loader",
  "dump",
  "combo",
  "forklift",
  "grabber",
];

export const SCENE_PART_LABELS: Readonly<Record<ScenePartId, string>> = {
  "base-board": "Motorized base board",
  "base-wood": "Base plywood",
  "base-print": "Base printed parts",
  "base-hardware": "Base hardware",
  wheels: "Wheels",
  tracks: "Track set",
  "remote-board": "Remote board",
  "remote-shell": "Remote shell",
  loader: "Loader",
  dump: "Dump truck",
  combo: "Garbage truck",
  forklift: "Forklift",
  grabber: "Grabber head",
  playground: "Ramp & platform starter kit",
  "playground-plateau": "Multi-level platform kit",
};

export const MISSING_TARGET_META: Readonly<Record<MissingTargetId, MissingTargetMeta>> = {
  "kit-base-wheels": {
    id: "kit-base-wheels",
    name: CATALOG_BY_ID["kit-base-wheels"].name,
    shortName: "controllable base",
    description: CATALOG_BY_ID["kit-base-wheels"].description,
    makeable: null,
    buyableId: "kit-base-wheels",
  },
  "kit-remote": {
    id: "kit-remote",
    name: CATALOG_BY_ID["kit-remote"].name,
    shortName: "remote",
    description: CATALOG_BY_ID["kit-remote"].description,
    makeable: null,
    buyableId: "kit-remote",
  },
  forklift: {
    id: "forklift",
    name: CATALOG_BY_ID.forklift.name,
    shortName: "forklift",
    description: CATALOG_BY_ID.forklift.description,
    makeable: null,
    buyableId: "forklift",
  },
  "base-wood": {
    id: "base-wood",
    name: "Base plywood",
    shortName: "wood",
    description: "Laser-cut birch plywood · free open-source files on GitHub",
    makeable: "laser",
    buyableId: null,
  },
  "base-print": {
    id: "base-print",
    name: "Base printed parts",
    shortName: "printed parts",
    description: "PTO gear, wheel hubs, bearings and motor bridge · free files on GitHub",
    makeable: "print",
    buyableId: null,
  },
  wheels: {
    id: "wheels",
    name: "Wheel set",
    shortName: "wheels",
    description: "Printed rims and TPU tyres · free files on GitHub",
    makeable: "print",
    buyableId: null,
  },
  "base-hardware": {
    id: "base-hardware",
    name: "Base hardware",
    shortName: "hardware",
    description: "M3 and M4 screws, washers, lock nuts and wood glue · DIY BOM on GitHub",
    makeable: null,
    buyableId: null,
  },
};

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
  {
    id: "loader",
    shortName: "loader",
    group: "addons",
    makeable: null,
    icon: "i-loader",
    thumb: withAssetVersion("/models/loader.webp"),
  },
  {
    id: "dump",
    shortName: "dump truck",
    group: "addons",
    makeable: null,
    icon: "i-dump",
    thumb: withAssetVersion("/models/dump.webp"),
  },
  {
    id: "combo",
    shortName: "garbage truck",
    group: "addons",
    makeable: null,
    icon: "i-combo",
    thumb: withAssetVersion("/models/combo.webp"),
  },
  {
    id: "forklift",
    shortName: "forklift",
    group: "addons",
    makeable: null,
    icon: "i-forklift",
    thumb: withAssetVersion("/models/forklift.webp"),
  },
  {
    id: "grabber",
    shortName: "grabber",
    group: "addons",
    makeable: null,
    icon: "i-grabber",
    thumb: withAssetVersion("/models/grabber.webp"),
    note: "Needs a forklift",
  },
  {
    id: "tracks",
    shortName: "tracks",
    group: "addons",
    makeable: "print",
    icon: "i-tracks",
    thumb: withAssetVersion("/models/tracks.webp"),
    note: "Slips over wheels",
  },
  {
    id: "base-board",
    shortName: "motorized base board",
    group: "diy",
    makeable: null,
    icon: "i-chip",
    thumb: withAssetVersion("/models/base-board.webp"),
    note: "DIY chassis needed",
  },
  {
    id: "playground",
    shortName: "ramp & platform starter",
    group: "playground",
    makeable: null,
    icon: "i-playground",
    thumb: withAssetVersion("/models/playground.webp"),
  },
  {
    id: "playground-plateau",
    shortName: "multi-level platform",
    group: "playground",
    makeable: null,
    icon: "i-playground",
    thumb: withAssetVersion("/models/playground-plateau.webp"),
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
  components: readonly ScenePartId[];
  icon: string;
  thumb: string;
  badge?: string;
};

const KIT_UI_META: readonly KitUiMeta[] = [
  {
    id: "kit-starter",
    components: [
      "base-board",
      "base-wood",
      "base-print",
      "base-hardware",
      "wheels",
      "remote-board",
      "remote-shell",
      "loader",
    ],
    icon: "i-gift",
    thumb: withAssetVersion("/models/loader.webp"),
    badge: "Best value · Save $10",
  },
  {
    id: "kit-base-wheels",
    components: ["base-board", "base-wood", "base-print", "base-hardware", "wheels"],
    icon: "i-wheels",
    thumb: withAssetVersion("/models/skateboard.webp"),
  },
  {
    id: "kit-remote",
    components: ["remote-board", "remote-shell"],
    icon: "i-signal",
    thumb: withAssetVersion("/models/remote.webp"),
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
  return base;
});

export const COMPONENT_MODELS: Record<ScenePartId, ModelMapping> = {
  "base-board": {
    source: "glb",
    model: "skateboard",
    partRole: "base-pcb",
    fallbackBox: [0.095, 0.014, 0.068],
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
  "playground-plateau": {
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
  {
    id: "kits",
    title: "Kits",
    subtitle: "Complete Ages 14+ open-source RC maker kits · Starter pack saves $10",
  },
  {
    id: "addons",
    title: "Add-ons",
    subtitle: "Snap onto any controllable base, or swap in hook-together tracks",
  },
  {
    id: "playground",
    title: "Platform & ramp kits",
    subtitle: "Buildable plywood playground kits: platforms, ramps, blades and feet that slot together",
  },
  {
    id: "diy",
    title: "DIY bare-bones",
    subtitle:
      "For makers with a laser cutter or 3D printer: the motorized base board with 3× N20 gearmotors, bolted motor bridge and cradle. Cut the birch plywood on your laser, or print the plywood outlines as 3 mm plates, and print the gears, hubs, bearings and wheels from the free open-source files on GitHub. Screws, nuts and glue are yours to supply.",
  },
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
