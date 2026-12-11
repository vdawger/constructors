import type { AddonId, ModelName } from "../three/models.ts";

export type Makeable = "laser" | "print" | null;

export type BaseCoreComponentId = "base-board" | "base-motors" | "base-hardware" | "base-wood" | "base-print";

export type DriveComponentId = "wheels" | "tracks";

export type RemoteComponentId = "remote-board" | "remote-shell";

export type AddonComponentId = AddonId;

export type PlaygroundComponentId = "playground";

export type ComponentId =
  | BaseCoreComponentId
  | DriveComponentId
  | RemoteComponentId
  | AddonComponentId
  | PlaygroundComponentId;

export type KitId = "kit-starter" | "kit-base-wheels" | "kit-base-tracks" | "kit-remote";

export type CartItemId = ComponentId | KitId;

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
  name: string;
  shortName: string;
  description: string;
  price: number;
  group: Exclude<CatalogGroupId, "kits">;
  makeable: Makeable;
  icon: string;
  thumb?: string;
  note?: string;
};

export type KitDef = {
  id: KitId;
  name: string;
  description: string;
  price: number;
  components: readonly ComponentId[];
  icon: string;
  thumb: string;
  badge?: string;
  driveVariant?: DriveComponentId;
};

export const PRICE_LABEL = "Estimated · Coming soon";
export const BATTERIES_NOTE = "Bring your own: 3×AAA per base, 2×AA per remote";
export const CART_STORAGE_KEY = "rigmote-cart-v1";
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

export const COMPONENTS: readonly ComponentDef[] = [
  {
    id: "base-board",
    name: "Base board",
    shortName: "board",
    description: "Assembled PCB with radio and motor drivers",
    price: 75,
    group: "base",
    makeable: null,
    icon: "i-chip",
  },
  {
    id: "base-motors",
    name: "Drive motors",
    shortName: "motors",
    description: "3× N20 gearmotors",
    price: 25,
    group: "base",
    makeable: null,
    icon: "i-bolt",
  },
  {
    id: "base-hardware",
    name: "Base hardware pack",
    shortName: "hardware",
    description: "Belts, screws, nuts, bearings",
    price: 15,
    group: "base",
    makeable: null,
    icon: "i-screw",
  },
  {
    id: "base-wood",
    name: "Base wood kit",
    shortName: "wood",
    description: "Pre-cut birch plywood",
    price: 15,
    group: "base",
    makeable: "laser",
    icon: "i-laser",
  },
  {
    id: "base-print",
    name: "Base printed parts",
    shortName: "printed parts",
    description: "Gears, axles, pulleys",
    price: 15,
    group: "base",
    makeable: "print",
    icon: "i-printer",
  },
  {
    id: "wheels",
    name: "Wheel set",
    shortName: "wheels",
    description: "Printed rims + TPU tyres",
    price: 15,
    group: "drive",
    makeable: "print",
    icon: "i-wheels",
  },
  {
    id: "tracks",
    name: "Track set",
    shortName: "tracks",
    description: "Printed sprockets + TPU tracks",
    price: 15,
    group: "drive",
    makeable: "print",
    icon: "i-tracks",
  },
  {
    id: "remote-board",
    name: "Remote board",
    shortName: "remote board",
    description: "Assembled PCB, 8 buttons",
    price: 79,
    group: "remote",
    makeable: null,
    icon: "i-chip",
  },
  {
    id: "remote-shell",
    name: "Remote shell",
    shortName: "remote shell",
    description: "Printed housing and standoffs",
    price: 25,
    group: "remote",
    makeable: "print",
    icon: "i-signal",
  },
  {
    id: "loader",
    name: "Loader",
    shortName: "loader",
    description: "Front scoop add-on",
    price: 29,
    group: "addons",
    makeable: null,
    icon: "i-loader",
    thumb: "/models/loader.webp",
  },
  {
    id: "dump",
    name: "Dump truck",
    shortName: "dump truck",
    description: "Tipping hopper bed add-on",
    price: 25,
    group: "addons",
    makeable: null,
    icon: "i-dump",
    thumb: "/models/dump.webp",
  },
  {
    id: "combo",
    name: "Garbage truck",
    shortName: "garbage truck",
    description: "Rear-loader compactor add-on",
    price: 25,
    group: "addons",
    makeable: null,
    icon: "i-combo",
    thumb: "/models/combo.webp",
  },
  {
    id: "forklift",
    name: "Forklift",
    shortName: "forklift",
    description: "Vertical mast and forks add-on",
    price: 25,
    group: "addons",
    makeable: null,
    icon: "i-forklift",
    thumb: "/models/forklift.webp",
  },
  {
    id: "grabber",
    name: "Grabber head",
    shortName: "grabber",
    description: "Claw head · requires a forklift",
    price: 15,
    group: "addons",
    makeable: null,
    icon: "i-grabber",
    thumb: "/models/grabber.webp",
    note: "Needs a forklift",
  },
  {
    id: "playground",
    name: "Playground starter",
    shortName: "playground",
    description: "Platform, ramps, pylons, crate",
    price: 29,
    group: "playground",
    makeable: null,
    icon: "i-playground",
  },
];

export const KITS: readonly KitDef[] = [
  {
    id: "kit-starter",
    name: "Starter bundle",
    description: "Controllable base + remote + loader",
    price: 269,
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
    name: "Controllable base kit (wheeled)",
    description: "Board, 3 motors, hardware, plywood, printed parts + wheels",
    price: 159,
    components: ["base-board", "base-motors", "base-hardware", "base-wood", "base-print", "wheels"],
    icon: "i-wheels",
    thumb: "/models/skateboard.webp",
    driveVariant: "wheels",
  },
  {
    id: "kit-base-tracks",
    name: "Controllable base kit (tracked)",
    description: "Board, 3 motors, hardware, plywood, printed parts + tracks",
    price: 159,
    components: ["base-board", "base-motors", "base-hardware", "base-wood", "base-print", "tracks"],
    icon: "i-tracks",
    thumb: "/models/skateboard.webp",
    driveVariant: "tracks",
  },
  {
    id: "kit-remote",
    name: "Remote kit",
    description: "Assembled board, 8 buttons, printed shell",
    price: 99,
    components: ["remote-board", "remote-shell"],
    icon: "i-signal",
    thumb: "/models/remote.webp",
  },
];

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
  return value in COMPONENT_BY_ID;
}

export function isKitId(value: string): value is KitId {
  return value in KIT_BY_ID;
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
