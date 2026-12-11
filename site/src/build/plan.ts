import {
  ADDON_COMPONENTS,
  type AddonComponentId,
  BASE_CORE_COMPONENTS,
  type BaseCoreComponentId,
  type CartItemId,
  COMPONENT_BY_ID,
  type ComponentId,
  type DriveComponentId,
  isCartItemId,
  isKitId,
  KIT_BY_ID,
  type KitId,
  type Makeable,
  REMOTE_COMPONENTS,
  type RemoteComponentId,
} from "./catalog.ts";

export type Cart = Partial<Record<CartItemId, number>>;

export type ObjectState = "bought" | "ghost";

export type PositionSlot = {
  zone: "base" | "extra-addon" | "remote" | "playground";
  index: number;
  x: number;
  y: number;
  z: number;
  yaw: number;
};

export type SceneObjectKind = "base-part" | "addon" | "remote-part" | "playground";

export type SceneObject = {
  id: string;
  kind: SceneObjectKind;
  slotIndex: number;
  componentIds: ComponentId[];
  cartLineIds: CartItemId[];
  state: ObjectState;
  optionalGhost: boolean;
  label: string;
  position: PositionSlot;
};

export type CartLine = {
  lineId: CartItemId;
  itemId: CartItemId;
  kind: "kit" | "component";
  name: string;
  unitPrice: number;
  qty: number;
  lineTotal: number;
};

export type BasePartStatus = {
  componentId: BaseCoreComponentId | DriveComponentId;
  state: ObjectState;
  cartLineId: CartItemId | null;
  objectId: string;
};

export type MountedAddonPlan = {
  addonId: AddonComponentId;
  state: ObjectState;
  cartLineId: CartItemId | null;
  objectId: string;
  withForklift: {
    state: ObjectState;
    cartLineId: CartItemId | null;
    objectId: string;
  } | null;
  placement: "base" | "ghost-base" | "floor";
  position: PositionSlot;
};

export type BaseSlotPlan = {
  index: number;
  kind: "active" | "ghost-display";
  drive: DriveComponentId;
  parts: BasePartStatus[];
  complete: boolean;
  hasAnyBought: boolean;
  addon: MountedAddonPlan | null;
  position: PositionSlot;
};

export type RemotePartStatus = {
  componentId: RemoteComponentId;
  state: ObjectState;
  cartLineId: CartItemId | null;
  objectId: string;
};

export type RemoteSlotPlan = {
  index: number;
  parts: RemotePartStatus[];
  complete: boolean;
  hasAnyBought: boolean;
  position: PositionSlot;
};

export type PlaygroundPlan = {
  index: number;
  objectId: string;
  cartLineId: CartItemId;
  position: PositionSlot;
};

export type MissingItem = {
  componentId: ComponentId;
  qty: number;
  makeable: Makeable;
};

export type StatusTone = "empty" | "ready" | "warning" | "info";

export type ScenePlan = {
  cartLines: CartLine[];
  bases: BaseSlotPlan[];
  extraAddons: MountedAddonPlan[];
  remotes: RemoteSlotPlan[];
  playgrounds: PlaygroundPlan[];
  objects: SceneObject[];
  missing: MissingItem[];
  drivableBases: number;
  readyRemotes: number;
  readyVehicles: number;
  canDrive: boolean;
  status: string;
  statusTone: StatusTone;
  totals: {
    itemCount: number;
    estimatedUsd: number;
    aaaBatteries: number;
    aaBatteries: number;
  };
};

type AddonAssembly = {
  addonId: AddonComponentId;
  cartLineId: CartItemId;
  forklift: { state: ObjectState; cartLineId: CartItemId | null } | null;
};

const MAX_EXTRA_GHOST_BASES = 2;
const MAX_QTY = 99;

const KIT_ORDER: readonly KitId[] = ["kit-starter", "kit-base-wheels", "kit-base-tracks", "kit-remote"];

const ALL_ITEM_ORDER: readonly CartItemId[] = [
  ...KIT_ORDER,
  ...BASE_CORE_COMPONENTS,
  "wheels",
  "tracks",
  ...REMOTE_COMPONENTS,
  ...ADDON_COMPONENTS,
  "playground",
];

const MISSING_ORDER: readonly ComponentId[] = [
  "base-board",
  "base-motors",
  "base-hardware",
  "base-wood",
  "base-print",
  "wheels",
  "tracks",
  "remote-board",
  "remote-shell",
  "forklift",
  "loader",
  "dump",
  "combo",
  "grabber",
  "playground",
];

export function sanitizeCart(raw: unknown): Cart {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) return {};
  const result: Cart = {};
  for (const [key, value] of Object.entries(raw)) {
    if (!isCartItemId(key)) continue;
    if (typeof value !== "number" || !Number.isFinite(value)) continue;
    const qty = Math.min(MAX_QTY, Math.floor(value));
    if (qty > 0) result[key] = qty;
  }
  return result;
}

function slotPosition(zone: PositionSlot["zone"], index: number, total: number): PositionSlot {
  if (zone === "base") {
    const cols = Math.min(Math.max(total, 1), 4);
    const rows = Math.ceil(Math.max(total, 1) / cols);
    const row = Math.floor(index / cols);
    const col = index % cols;
    const rowCount = row === rows - 1 ? total - row * cols : cols;
    const spacingX = 0.255;
    const spacingZ = 0.235;
    const x = (col - (rowCount - 1) / 2) * spacingX;
    const z = (row - (rows - 1) / 2) * spacingZ - 0.03;
    const yaw = ((index % 3) - 1) * 0.14 + 0.22;
    return { zone, index, x, y: 0, z, yaw };
  }
  if (zone === "extra-addon") {
    const spacingX = 0.225;
    const x = (index - (total - 1) / 2) * spacingX;
    const z = 0.285;
    const yaw = ((index % 2) * 2 - 1) * 0.18 + 0.12;
    return { zone, index, x, y: 0, z, yaw };
  }
  if (zone === "remote") {
    const spacingX = 0.145;
    const x = 0.34 + (index - (total - 1) / 2) * spacingX;
    const z = 0.36;
    const yaw = -0.35 + (index % 2) * 0.12;
    return { zone, index, x, y: 0, z, yaw };
  }
  const spacingX = 0.42;
  const x = -0.28 + index * spacingX;
  const z = -0.34;
  return { zone, index, x, y: 0, z, yaw: 0.08 };
}

function formatList(items: readonly string[]): string {
  if (items.length === 0) return "";
  if (items.length === 1) return items[0] ?? "";
  if (items.length === 2) return `${items[0]} and ${items[1]}`;
  return `${items.slice(0, -1).join(", ")}, and ${items[items.length - 1]}`;
}

function plural(count: number, singular: string, pluralWord = `${singular}s`): string {
  return `${count} ${count === 1 ? singular : pluralWord}`;
}

function buildStatus(params: {
  itemCount: number;
  activeBases: BaseSlotPlan[];
  drivableBases: number;
  remotes: RemoteSlotPlan[];
  readyRemotes: number;
  missingForklifts: number;
  addonCount: number;
  playgroundCount: number;
}): { status: string; statusTone: StatusTone } {
  const {
    itemCount,
    activeBases,
    drivableBases,
    remotes,
    readyRemotes,
    missingForklifts,
    addonCount,
    playgroundCount,
  } = params;

  if (itemCount === 0) {
    return {
      status: "Your room is empty · pick a kit or parts to start building",
      statusTone: "empty",
    };
  }

  const boughtBases = activeBases.filter((b) => b.hasAnyBought);
  const incompleteBases = boughtBases.filter((b) => !b.complete);
  const missingBasePartNames = new Set<string>();
  for (const base of incompleteBases) {
    for (const part of base.parts) {
      if (part.state === "ghost") missingBasePartNames.add(COMPONENT_BY_ID[part.componentId].shortName);
    }
  }

  const remoteNeed = (): string | null => {
    if (readyRemotes > 0) return null;
    const partial = remotes.find((r) => r.hasAnyBought && !r.complete);
    if (!partial) return "a remote";
    const missingParts = partial.parts
      .filter((p) => p.state === "ghost")
      .map((p) => COMPONENT_BY_ID[p.componentId].shortName);
    return formatList(missingParts);
  };

  if (boughtBases.length === 0 && addonCount === 0 && remotes.every((r) => !r.hasAnyBought)) {
    if (playgroundCount > 0) {
      return {
        status: "Playground ready · add a controllable base and remote to drive",
        statusTone: "info",
      };
    }
  }

  if (drivableBases > 0 && readyRemotes > 0) {
    const notes: string[] = [];
    if (incompleteBases.length > 0) {
      notes.push(
        `${plural(incompleteBases.length, "base")} need${incompleteBases.length === 1 ? "s" : ""} ${formatList([...missingBasePartNames])}`,
      );
    }
    if (missingForklifts > 0) {
      notes.push(
        missingForklifts === 1 ? "grabber needs a forklift" : `${missingForklifts} grabbers need forklifts`,
      );
    }
    const baseText = `Ready to drive: ${plural(drivableBases, "vehicle")}`;
    return {
      status: notes.length > 0 ? `${baseText} · ${notes.join(" · ")}` : baseText,
      statusTone: "ready",
    };
  }

  const reasons: string[] = [];
  if (boughtBases.length === 0) {
    if (missingForklifts > 0) {
      reasons.push(
        missingForklifts === 1 ? "grabber needs a forklift" : `${missingForklifts} grabbers need forklifts`,
      );
    }
    reasons.push("needs a controllable base");
    const rNeed = remoteNeed();
    if (rNeed) reasons.push(`needs ${rNeed}`);
  } else if (drivableBases > 0 && readyRemotes === 0) {
    const rNeed = remoteNeed();
    if (rNeed) reasons.push(`needs ${rNeed}`);
    if (incompleteBases.length > 0) {
      reasons.push(
        `${plural(incompleteBases.length, "other base")} need${incompleteBases.length === 1 ? "s" : ""} ${formatList([...missingBasePartNames])}`,
      );
    }
    if (missingForklifts > 0) {
      reasons.push(
        missingForklifts === 1 ? "grabber needs a forklift" : `${missingForklifts} grabbers need forklifts`,
      );
    }
  } else {
    if (incompleteBases.length > 0) {
      reasons.push(
        `${plural(incompleteBases.length, "base")} need${incompleteBases.length === 1 ? "s" : ""} ${formatList([...missingBasePartNames])}`,
      );
    }
    const rNeed = remoteNeed();
    if (rNeed) reasons.push(`needs ${rNeed}`);
    if (missingForklifts > 0) {
      reasons.push(
        missingForklifts === 1 ? "grabber needs a forklift" : `${missingForklifts} grabbers need forklifts`,
      );
    }
  }

  return {
    status: `Can't drive yet: ${reasons.join(" · ")}`,
    statusTone: "warning",
  };
}

export function planScene(inputCart: Cart): ScenePlan {
  const cart = sanitizeCart(inputCart);
  const cartLines: CartLine[] = [];
  let itemCount = 0;
  let estimatedUsd = 0;

  for (const id of ALL_ITEM_ORDER) {
    const qty = cart[id] ?? 0;
    if (qty <= 0) continue;
    const kind = isKitId(id) ? "kit" : "component";
    const name = isKitId(id) ? KIT_BY_ID[id].name : COMPONENT_BY_ID[id].name;
    const unitPrice = isKitId(id) ? KIT_BY_ID[id].price : COMPONENT_BY_ID[id].price;
    cartLines.push({
      lineId: id,
      itemId: id,
      kind,
      name,
      unitPrice,
      qty,
      lineTotal: unitPrice * qty,
    });
    itemCount += qty;
    estimatedUsd += unitPrice * qty;
  }

  const kitBaseEntries: { cartLineId: KitId; drive: DriveComponentId }[] = [];
  const kitRemoteEntries: KitId[] = [];
  const addonPools: Record<AddonComponentId, CartItemId[]> = {
    loader: [],
    dump: [],
    combo: [],
    forklift: [],
    grabber: [],
  };
  const loosePools: Record<BaseCoreComponentId | DriveComponentId | RemoteComponentId, CartItemId[]> = {
    "base-board": [],
    "base-motors": [],
    "base-hardware": [],
    "base-wood": [],
    "base-print": [],
    wheels: [],
    tracks: [],
    "remote-board": [],
    "remote-shell": [],
  };
  const playgroundSources: CartItemId[] = [];

  for (const line of cartLines) {
    if (isKitId(line.itemId)) {
      const kit = KIT_BY_ID[line.itemId];
      for (let i = 0; i < line.qty; i++) {
        if (line.itemId === "kit-starter") {
          kitBaseEntries.push({ cartLineId: line.itemId, drive: "wheels" });
          kitRemoteEntries.push(line.itemId);
          addonPools.loader.push(line.itemId);
        } else if (line.itemId === "kit-base-wheels" || line.itemId === "kit-base-tracks") {
          kitBaseEntries.push({ cartLineId: line.itemId, drive: kit.driveVariant ?? "wheels" });
        } else if (line.itemId === "kit-remote") {
          kitRemoteEntries.push(line.itemId);
        }
      }
    } else if (line.itemId === "playground") {
      for (let i = 0; i < line.qty; i++) playgroundSources.push(line.itemId);
    } else if (
      line.itemId === "loader" ||
      line.itemId === "dump" ||
      line.itemId === "combo" ||
      line.itemId === "forklift" ||
      line.itemId === "grabber"
    ) {
      for (let i = 0; i < line.qty; i++) addonPools[line.itemId].push(line.itemId);
    } else {
      for (let i = 0; i < line.qty; i++) loosePools[line.itemId].push(line.itemId);
    }
  }

  const addonAssemblies: AddonAssembly[] = [];
  const forkliftPool = [...addonPools.forklift];
  const grabberPool = [...addonPools.grabber];

  for (const id of ["loader", "dump", "combo"] as const) {
    for (const source of addonPools[id]) {
      addonAssemblies.push({ addonId: id, cartLineId: source, forklift: null });
    }
  }

  let missingForklifts = 0;
  for (const grabberSource of grabberPool) {
    const pairedForklift = forkliftPool.shift() ?? null;
    if (!pairedForklift) missingForklifts += 1;
    addonAssemblies.push({
      addonId: "grabber",
      cartLineId: grabberSource,
      forklift: {
        state: pairedForklift ? "bought" : "ghost",
        cartLineId: pairedForklift,
      },
    });
  }
  for (const forkSource of forkliftPool) {
    addonAssemblies.push({ addonId: "forklift", cartLineId: forkSource, forklift: null });
  }

  const looseBaseCount = Math.max(
    loosePools["base-board"].length,
    loosePools["base-motors"].length,
    loosePools["base-hardware"].length,
    loosePools["base-wood"].length,
    loosePools["base-print"].length,
    loosePools.wheels.length + loosePools.tracks.length,
  );

  const boughtBaseSlotCount = kitBaseEntries.length + looseBaseCount;
  const needsAnchorGhostBase = boughtBaseSlotCount === 0 && addonAssemblies.length > 0;
  const activeBaseSlotCount = boughtBaseSlotCount + (needsAnchorGhostBase ? 1 : 0);

  const objects: SceneObject[] = [];
  const missingCounts = new Map<ComponentId, number>();
  const addMissing = (id: ComponentId, qty = 1): void => {
    missingCounts.set(id, (missingCounts.get(id) ?? 0) + qty);
  };

  const bases: BaseSlotPlan[] = [];

  for (let i = 0; i < activeBaseSlotCount; i++) {
    const position = slotPosition("base", i, activeBaseSlotCount);
    const parts: BasePartStatus[] = [];
    let drive: DriveComponentId = "wheels";

    if (i < kitBaseEntries.length) {
      const entry = kitBaseEntries[i];
      if (!entry) continue;
      drive = entry.drive;
      const allPartIds: (BaseCoreComponentId | DriveComponentId)[] = [...BASE_CORE_COMPONENTS, drive];
      for (const compId of allPartIds) {
        const objectId = `base-${i}-${compId}`;
        parts.push({ componentId: compId, state: "bought", cartLineId: entry.cartLineId, objectId });
        objects.push({
          id: objectId,
          kind: "base-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: [entry.cartLineId],
          state: "bought",
          optionalGhost: false,
          label: COMPONENT_BY_ID[compId].name,
          position,
        });
      }
    } else {
      const boughtTrack = loosePools.tracks.length > 0 && loosePools.wheels.length === 0;
      const wheelSource = boughtTrack ? null : (loosePools.wheels.shift() ?? null);
      const trackSource = wheelSource ? null : (loosePools.tracks.shift() ?? null);
      drive = trackSource ? "tracks" : "wheels";
      const driveSource = trackSource ?? wheelSource;

      for (const compId of BASE_CORE_COMPONENTS) {
        const source = loosePools[compId].shift() ?? null;
        const state: ObjectState = source ? "bought" : "ghost";
        const objectId = `base-${i}-${compId}`;
        parts.push({ componentId: compId, state, cartLineId: source, objectId });
        objects.push({
          id: objectId,
          kind: "base-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: source ? [source] : [],
          state,
          optionalGhost: false,
          label: COMPONENT_BY_ID[compId].name,
          position,
        });
        if (state === "ghost") addMissing(compId);
      }

      const driveState: ObjectState = driveSource ? "bought" : "ghost";
      const driveObjectId = `base-${i}-${drive}`;
      parts.push({
        componentId: drive,
        state: driveState,
        cartLineId: driveSource,
        objectId: driveObjectId,
      });
      objects.push({
        id: driveObjectId,
        kind: "base-part",
        slotIndex: i,
        componentIds: [drive],
        cartLineIds: driveSource ? [driveSource] : [],
        state: driveState,
        optionalGhost: false,
        label: COMPONENT_BY_ID[drive].name,
        position,
      });
      if (driveState === "ghost") addMissing(drive);
    }

    const complete = parts.every((p) => p.state === "bought");
    const hasAnyBought = parts.some((p) => p.state === "bought");
    bases.push({
      index: i,
      kind: "active",
      drive,
      parts,
      complete,
      hasAnyBought,
      addon: null,
      position,
    });
  }

  const attachAddonObjects = (
    assembly: AddonAssembly,
    slotIndex: number,
    placement: MountedAddonPlan["placement"],
    position: PositionSlot,
    idPrefix: string,
  ): MountedAddonPlan => {
    const objectId = `${idPrefix}-${assembly.addonId}`;
    let withForklift: MountedAddonPlan["withForklift"] = null;

    if (assembly.forklift) {
      const forkObjectId = `${idPrefix}-forklift`;
      withForklift = {
        state: assembly.forklift.state,
        cartLineId: assembly.forklift.cartLineId,
        objectId: forkObjectId,
      };
      objects.push({
        id: forkObjectId,
        kind: "addon",
        slotIndex,
        componentIds: ["forklift"],
        cartLineIds: assembly.forklift.cartLineId ? [assembly.forklift.cartLineId] : [],
        state: assembly.forklift.state,
        optionalGhost: false,
        label: COMPONENT_BY_ID.forklift.name,
        position,
      });
      if (assembly.forklift.state === "ghost") addMissing("forklift");
    }

    objects.push({
      id: objectId,
      kind: "addon",
      slotIndex,
      componentIds: [assembly.addonId],
      cartLineIds: [assembly.cartLineId],
      state: "bought",
      optionalGhost: false,
      label: COMPONENT_BY_ID[assembly.addonId].name,
      position,
    });

    return {
      addonId: assembly.addonId,
      state: "bought",
      cartLineId: assembly.cartLineId,
      objectId,
      withForklift,
      placement,
      position,
    };
  };

  const extraAddons: MountedAddonPlan[] = [];
  const extraAssemblies = addonAssemblies.slice(bases.length);
  const useGhostBasesForExtras =
    extraAssemblies.length > 0 && extraAssemblies.length <= MAX_EXTRA_GHOST_BASES;

  for (let i = 0; i < bases.length && i < addonAssemblies.length; i++) {
    const base = bases[i];
    const assembly = addonAssemblies[i];
    if (!base || !assembly) continue;
    base.addon = attachAddonObjects(assembly, i, "base", base.position, `base-${i}-addon`);
  }

  for (let i = 0; i < extraAssemblies.length; i++) {
    const assembly = extraAssemblies[i];
    if (!assembly) continue;
    const position = slotPosition("extra-addon", i, extraAssemblies.length);
    const placement: MountedAddonPlan["placement"] = useGhostBasesForExtras ? "ghost-base" : "floor";
    const mounted = attachAddonObjects(assembly, i, placement, position, `extra-${i}`);
    extraAddons.push(mounted);

    if (useGhostBasesForExtras) {
      const ghostBaseIndex = bases.length;
      const ghostParts: BasePartStatus[] = [];
      const ghostPartIds: (BaseCoreComponentId | DriveComponentId)[] = [...BASE_CORE_COMPONENTS, "wheels"];
      for (const compId of ghostPartIds) {
        const objectId = `extra-base-${i}-${compId}`;
        ghostParts.push({ componentId: compId, state: "ghost", cartLineId: null, objectId });
        objects.push({
          id: objectId,
          kind: "base-part",
          slotIndex: ghostBaseIndex,
          componentIds: [compId],
          cartLineIds: [],
          state: "ghost",
          optionalGhost: true,
          label: `${COMPONENT_BY_ID[compId].name} (optional extra base)`,
          position,
        });
      }
      bases.push({
        index: ghostBaseIndex,
        kind: "ghost-display",
        drive: "wheels",
        parts: ghostParts,
        complete: false,
        hasAnyBought: false,
        addon: mounted,
        position,
      });
    }
  }

  const looseRemoteCount = Math.max(loosePools["remote-board"].length, loosePools["remote-shell"].length);
  const boughtRemoteSlotCount = kitRemoteEntries.length + looseRemoteCount;
  const needGhostRemote = boughtRemoteSlotCount === 0 && activeBaseSlotCount > 0;
  const remoteSlotCount = boughtRemoteSlotCount + (needGhostRemote ? 1 : 0);

  const remotes: RemoteSlotPlan[] = [];
  for (let i = 0; i < remoteSlotCount; i++) {
    const position = slotPosition("remote", i, remoteSlotCount);
    const parts: RemotePartStatus[] = [];

    if (i < kitRemoteEntries.length) {
      const source = kitRemoteEntries[i] ?? null;
      for (const compId of REMOTE_COMPONENTS) {
        const objectId = `remote-${i}-${compId}`;
        parts.push({ componentId: compId, state: "bought", cartLineId: source, objectId });
        objects.push({
          id: objectId,
          kind: "remote-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: source ? [source] : [],
          state: "bought",
          optionalGhost: false,
          label: COMPONENT_BY_ID[compId].name,
          position,
        });
      }
    } else {
      for (const compId of REMOTE_COMPONENTS) {
        const source = loosePools[compId].shift() ?? null;
        const state: ObjectState = source ? "bought" : "ghost";
        const objectId = `remote-${i}-${compId}`;
        parts.push({ componentId: compId, state, cartLineId: source, objectId });
        objects.push({
          id: objectId,
          kind: "remote-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: source ? [source] : [],
          state,
          optionalGhost: false,
          label: COMPONENT_BY_ID[compId].name,
          position,
        });
        if (state === "ghost") addMissing(compId);
      }
    }

    remotes.push({
      index: i,
      parts,
      complete: parts.every((p) => p.state === "bought"),
      hasAnyBought: parts.some((p) => p.state === "bought"),
      position,
    });
  }

  if (activeBaseSlotCount === 0 && boughtRemoteSlotCount > 0) {
    for (const compId of [...BASE_CORE_COMPONENTS, "wheels"] as const) {
      addMissing(compId);
    }
  }

  const playgrounds: PlaygroundPlan[] = [];
  for (let i = 0; i < playgroundSources.length; i++) {
    const source = playgroundSources[i];
    if (!source) continue;
    const position = slotPosition("playground", i, playgroundSources.length);
    const objectId = `playground-${i}`;
    playgrounds.push({ index: i, objectId, cartLineId: source, position });
    objects.push({
      id: objectId,
      kind: "playground",
      slotIndex: i,
      componentIds: ["playground"],
      cartLineIds: [source],
      state: "bought",
      optionalGhost: false,
      label: COMPONENT_BY_ID.playground.name,
      position,
    });
  }

  const activeBases = bases.filter((b) => b.kind === "active");
  const drivableBases = activeBases.filter((b) => b.complete).length;
  const readyRemotes = remotes.filter((r) => r.complete).length;
  const canDrive = drivableBases > 0 && readyRemotes > 0;
  const readyVehicles = canDrive ? drivableBases : 0;

  const missing: MissingItem[] = [];
  for (const id of MISSING_ORDER) {
    const qty = missingCounts.get(id) ?? 0;
    if (qty > 0) {
      missing.push({ componentId: id, qty, makeable: COMPONENT_BY_ID[id].makeable });
    }
  }

  const { status, statusTone } = buildStatus({
    itemCount,
    activeBases,
    drivableBases,
    remotes,
    readyRemotes,
    missingForklifts,
    addonCount: addonAssemblies.length,
    playgroundCount: playgrounds.length,
  });

  const boughtBaseCount = activeBases.filter((b) => b.hasAnyBought).length;
  const boughtRemoteCount = remotes.filter((r) => r.hasAnyBought).length;

  return {
    cartLines,
    bases,
    extraAddons,
    remotes,
    playgrounds,
    objects,
    missing,
    drivableBases,
    readyRemotes,
    readyVehicles,
    canDrive,
    status,
    statusTone,
    totals: {
      itemCount,
      estimatedUsd,
      aaaBatteries: boughtBaseCount * 3,
      aaBatteries: boughtRemoteCount * 2,
    },
  };
}
