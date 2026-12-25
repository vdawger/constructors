import { type Cart, sanitizeCart } from "../store/cart.ts";
import {
  ADDON_COMPONENTS,
  type AddonComponentId,
  CATALOG_BY_ID,
  type CartItemId,
  isKitId,
  type KitId,
  MISSING_TARGET_META,
  type MissingTargetId,
  type Makeable,
  SCENE_BASE_PARTS,
  SCENE_DIY_BASE_PARTS,
  SCENE_PART_LABELS,
  SCENE_REMOTE_PARTS,
  type SceneBasePartId,
  type ScenePartId,
  type SceneRemotePartId,
  type Sku,
} from "./catalog.ts";

export { type Cart, sanitizeCart };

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
  componentIds: ScenePartId[];
  cartLineIds: CartItemId[];
  state: ObjectState;
  optionalGhost: boolean;
  label: string;
  position: PositionSlot;
};

export type CartLine = {
  lineId: CartItemId;
  itemId: CartItemId;
  sku: Sku;
  kind: "kit" | "component";
  name: string;
  unitPrice: number;
  unitPriceCents: number;
  qty: number;
  lineTotal: number;
  lineTotalCents: number;
};

export type BasePartStatus = {
  componentId: SceneBasePartId;
  state: ObjectState;
  cartLineId: CartItemId | null;
  missingTargetId: MissingTargetId | null;
  objectId: string;
};

export type MountedTracksPlan = {
  state: "bought";
  cartLineId: CartItemId;
  objectId: string;
  placement: "base" | "ghost-base" | "floor";
  position: PositionSlot;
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
  parts: BasePartStatus[];
  complete: boolean;
  hasAnyBought: boolean;
  tracks: MountedTracksPlan | null;
  addon: MountedAddonPlan | null;
  position: PositionSlot;
};

export type RemotePartStatus = {
  componentId: SceneRemotePartId;
  state: ObjectState;
  cartLineId: CartItemId | null;
  missingTargetId: MissingTargetId | null;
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
  id: MissingTargetId;
  qty: number;
  makeable: Makeable;
  buyableId: CartItemId | null;
};

export type StatusTone = "empty" | "ready" | "warning" | "info";

export type PlayerNudge = {
  readonly add: "base" | "remote";
  readonly nextPlayers: number;
  readonly message: string;
};

export type PlayerSummary = {
  readonly basesCount: number;
  readonly remotesCount: number;
  readonly simultaneousPlayers: number;
  readonly nudge: PlayerNudge | null;
};

export type ScenePlan = {
  cartLines: CartLine[];
  bases: BaseSlotPlan[];
  extraAddons: MountedAddonPlan[];
  extraTracks: MountedTracksPlan[];
  remotes: RemoteSlotPlan[];
  playgrounds: PlaygroundPlan[];
  objects: SceneObject[];
  missing: MissingItem[];
  drivableBases: number;
  readyRemotes: number;
  readyVehicles: number;
  canDrive: boolean;
  players: PlayerSummary;
  status: string;
  statusTone: StatusTone;
  totals: {
    itemCount: number;
    estimatedUsd: number;
    subtotalCents: number;
    aaaBatteries: number;
  };
};

type AddonAssembly = {
  addonId: AddonComponentId;
  cartLineId: CartItemId;
  forklift: { state: ObjectState; cartLineId: CartItemId | null } | null;
};

const MAX_EXTRA_GHOST_BASES = 2;

const KIT_ORDER: readonly KitId[] = ["kit-starter", "kit-base-wheels", "kit-remote"];

const ALL_ITEM_ORDER: readonly CartItemId[] = [
  ...KIT_ORDER,
  "base-board",
  "tracks",
  ...ADDON_COMPONENTS,
  "playground",
  "playground-plateau",
];

const MISSING_ORDER: readonly MissingTargetId[] = [
  "kit-base-wheels",
  "kit-remote",
  "forklift",
  "base-wood",
  "base-print",
  "wheels",
  "base-hardware",
];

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

function computePlayers(basesCount: number, remotesCount: number): PlayerSummary {
  const simultaneousPlayers = Math.min(basesCount, remotesCount);
  let nudge: PlayerNudge | null = null;
  if (basesCount > remotesCount) {
    const nextPlayers = simultaneousPlayers + 1;
    nudge = {
      add: "remote",
      nextPlayers,
      message:
        nextPlayers === 1 ? "Add 1 remote to drive" : `Add 1 remote to play with ${nextPlayers} at once`,
    };
  } else if (remotesCount > basesCount) {
    const nextPlayers = simultaneousPlayers + 1;
    nudge = {
      add: "base",
      nextPlayers,
      message:
        nextPlayers === 1
          ? "Add 1 controllable base to drive"
          : `Add 1 controllable base to play with ${nextPlayers} at once`,
    };
  }
  return { basesCount, remotesCount, simultaneousPlayers, nudge };
}

function buildStatus(params: {
  itemCount: number;
  activeBases: BaseSlotPlan[];
  drivableBases: number;
  remotes: RemoteSlotPlan[];
  readyRemotes: number;
  missingForklifts: number;
  addonCount: number;
  tracksCount: number;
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
    tracksCount,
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
      if (part.state === "ghost" && part.missingTargetId) {
        missingBasePartNames.add(MISSING_TARGET_META[part.missingTargetId].shortName);
      }
    }
  }

  const remoteNeed = (): string | null => {
    if (readyRemotes > 0) return null;
    return "a remote";
  };

  if (
    boughtBases.length === 0 &&
    addonCount === 0 &&
    tracksCount === 0 &&
    remotes.every((r) => !r.hasAnyBought)
  ) {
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
  let subtotalCents = 0;

  for (const id of ALL_ITEM_ORDER) {
    const qty = cart[id] ?? 0;
    if (qty <= 0) continue;
    const catalogItem = CATALOG_BY_ID[id];
    const kind = isKitId(id) ? "kit" : "component";
    const unitPrice = catalogItem.priceCents / 100;
    const lineTotalCents = catalogItem.priceCents * qty;
    cartLines.push({
      lineId: id,
      itemId: id,
      sku: catalogItem.sku,
      kind,
      name: catalogItem.name,
      unitPrice,
      unitPriceCents: catalogItem.priceCents,
      qty,
      lineTotal: lineTotalCents / 100,
      lineTotalCents,
    });
    itemCount += qty;
    subtotalCents += lineTotalCents;
  }

  const kitBaseEntries: KitId[] = [];
  const kitRemoteEntries: KitId[] = [];
  const motorizedBoardEntries: CartItemId[] = [];
  const trackSources: CartItemId[] = [];
  const addonPools: Record<AddonComponentId, CartItemId[]> = {
    loader: [],
    dump: [],
    combo: [],
    forklift: [],
    grabber: [],
  };
  const playgroundSources: CartItemId[] = [];

  for (const line of cartLines) {
    if (isKitId(line.itemId)) {
      for (let i = 0; i < line.qty; i++) {
        if (line.itemId === "kit-starter") {
          kitBaseEntries.push(line.itemId);
          kitRemoteEntries.push(line.itemId);
          addonPools.loader.push(line.itemId);
        } else if (line.itemId === "kit-base-wheels") {
          kitBaseEntries.push(line.itemId);
        } else if (line.itemId === "kit-remote") {
          kitRemoteEntries.push(line.itemId);
        }
      }
    } else if (line.itemId === "playground" || line.itemId === "playground-plateau") {
      for (let i = 0; i < line.qty; i++) playgroundSources.push(line.itemId);
    } else if (line.itemId === "base-board") {
      for (let i = 0; i < line.qty; i++) motorizedBoardEntries.push(line.itemId);
    } else if (line.itemId === "tracks") {
      for (let i = 0; i < line.qty; i++) trackSources.push(line.itemId);
    } else {
      for (let i = 0; i < line.qty; i++) addonPools[line.itemId].push(line.itemId);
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

  const boughtBaseSlotCount = kitBaseEntries.length + motorizedBoardEntries.length;
  const needsAnchorGhostBase =
    boughtBaseSlotCount === 0 && (addonAssemblies.length > 0 || trackSources.length > 0);
  const activeBaseSlotCount = boughtBaseSlotCount + (needsAnchorGhostBase ? 1 : 0);

  const objects: SceneObject[] = [];
  const missingCounts = new Map<MissingTargetId, number>();
  const addMissing = (id: MissingTargetId, qty = 1): void => {
    missingCounts.set(id, (missingCounts.get(id) ?? 0) + qty);
  };

  const bases: BaseSlotPlan[] = [];

  for (let i = 0; i < activeBaseSlotCount; i++) {
    const position = slotPosition("base", i, activeBaseSlotCount);
    const parts: BasePartStatus[] = [];

    if (i < kitBaseEntries.length) {
      const entry = kitBaseEntries[i];
      if (!entry) continue;
      for (const compId of SCENE_BASE_PARTS) {
        const objectId = `base-${i}-${compId}`;
        parts.push({
          componentId: compId,
          state: "bought",
          cartLineId: entry,
          missingTargetId: null,
          objectId,
        });
        objects.push({
          id: objectId,
          kind: "base-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: [entry],
          state: "bought",
          optionalGhost: false,
          label: SCENE_PART_LABELS[compId],
          position,
        });
      }
    } else if (i < boughtBaseSlotCount) {
      const boardSource = motorizedBoardEntries[i - kitBaseEntries.length] ?? "base-board";
      const boardObjectId = `base-${i}-base-board`;
      parts.push({
        componentId: "base-board",
        state: "bought",
        cartLineId: boardSource,
        missingTargetId: null,
        objectId: boardObjectId,
      });
      objects.push({
        id: boardObjectId,
        kind: "base-part",
        slotIndex: i,
        componentIds: ["base-board"],
        cartLineIds: [boardSource],
        state: "bought",
        optionalGhost: false,
        label: SCENE_PART_LABELS["base-board"],
        position,
      });

      for (const compId of SCENE_DIY_BASE_PARTS) {
        const objectId = `base-${i}-${compId}`;
        parts.push({
          componentId: compId,
          state: "ghost",
          cartLineId: null,
          missingTargetId: compId,
          objectId,
        });
        objects.push({
          id: objectId,
          kind: "base-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: [],
          state: "ghost",
          optionalGhost: false,
          label: SCENE_PART_LABELS[compId],
          position,
        });
        addMissing(compId);
      }
    } else {
      for (const compId of SCENE_BASE_PARTS) {
        const objectId = `base-${i}-${compId}`;
        parts.push({
          componentId: compId,
          state: "ghost",
          cartLineId: null,
          missingTargetId: "kit-base-wheels",
          objectId,
        });
        objects.push({
          id: objectId,
          kind: "base-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: [],
          state: "ghost",
          optionalGhost: false,
          label: MISSING_TARGET_META["kit-base-wheels"].name,
          position,
        });
      }
      addMissing("kit-base-wheels");
    }

    const complete = parts.every((p) => p.state === "bought");
    const hasAnyBought = parts.some((p) => p.state === "bought");
    bases.push({
      index: i,
      kind: "active",
      parts,
      complete,
      hasAnyBought,
      tracks: null,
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
        label: SCENE_PART_LABELS.forklift,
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
      label: SCENE_PART_LABELS[assembly.addonId],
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

  const makeGhostDisplayBase = (position: PositionSlot, idPrefix: string): BaseSlotPlan => {
    const ghostBaseIndex = bases.length;
    const ghostParts: BasePartStatus[] = [];
    for (const compId of SCENE_BASE_PARTS) {
      const objectId = `${idPrefix}-${compId}`;
      ghostParts.push({
        componentId: compId,
        state: "ghost",
        cartLineId: null,
        missingTargetId: null,
        objectId,
      });
      objects.push({
        id: objectId,
        kind: "base-part",
        slotIndex: ghostBaseIndex,
        componentIds: [compId],
        cartLineIds: [],
        state: "ghost",
        optionalGhost: true,
        label: `${SCENE_PART_LABELS[compId]} (optional extra base)`,
        position,
      });
    }
    const slot: BaseSlotPlan = {
      index: ghostBaseIndex,
      kind: "ghost-display",
      parts: ghostParts,
      complete: false,
      hasAnyBought: false,
      tracks: null,
      addon: null,
      position,
    };
    bases.push(slot);
    return slot;
  };

  const extraAddons: MountedAddonPlan[] = [];
  const extraAssemblies = addonAssemblies.slice(activeBaseSlotCount);
  const useGhostBasesForExtras =
    extraAssemblies.length > 0 && extraAssemblies.length <= MAX_EXTRA_GHOST_BASES;

  for (let i = 0; i < activeBaseSlotCount && i < addonAssemblies.length; i++) {
    const base = bases[i];
    const assembly = addonAssemblies[i];
    if (!base || !assembly) continue;
    base.addon = attachAddonObjects(assembly, i, "base", base.position, `base-${i}-addon`);
  }

  const ghostDisplayBases: BaseSlotPlan[] = [];
  for (let i = 0; i < extraAssemblies.length; i++) {
    const assembly = extraAssemblies[i];
    if (!assembly) continue;
    const position = slotPosition("extra-addon", i, extraAssemblies.length);
    const placement: MountedAddonPlan["placement"] = useGhostBasesForExtras ? "ghost-base" : "floor";
    const mounted = attachAddonObjects(assembly, i, placement, position, `extra-${i}`);
    extraAddons.push(mounted);

    if (useGhostBasesForExtras) {
      const ghostBase = makeGhostDisplayBase(position, `extra-base-${i}`);
      ghostBase.addon = mounted;
      ghostDisplayBases.push(ghostBase);
    }
  }

  const attachTracksObject = (
    source: CartItemId,
    slotIndex: number,
    placement: MountedTracksPlan["placement"],
    position: PositionSlot,
    objectId: string,
  ): MountedTracksPlan => {
    objects.push({
      id: objectId,
      kind: "base-part",
      slotIndex,
      componentIds: ["tracks"],
      cartLineIds: [source],
      state: "bought",
      optionalGhost: false,
      label: SCENE_PART_LABELS.tracks,
      position,
    });
    return {
      state: "bought",
      cartLineId: source,
      objectId,
      placement,
      position,
    };
  };

  const extraTracks: MountedTracksPlan[] = [];
  let trackCursor = 0;

  for (let i = 0; i < activeBaseSlotCount && trackCursor < trackSources.length; i++) {
    const base = bases[i];
    const source = trackSources[trackCursor];
    if (!base || !source) continue;
    base.tracks = attachTracksObject(source, i, "base", base.position, `base-${i}-tracks`);
    trackCursor += 1;
  }

  for (const ghostBase of ghostDisplayBases) {
    if (trackCursor >= trackSources.length) break;
    const source = trackSources[trackCursor];
    if (!source) continue;
    const mounted = attachTracksObject(
      source,
      ghostBase.index,
      "ghost-base",
      ghostBase.position,
      `extra-tracks-${trackCursor}`,
    );
    ghostBase.tracks = mounted;
    extraTracks.push(mounted);
    trackCursor += 1;
  }

  const remainingTrackCount = trackSources.length - trackCursor;
  if (remainingTrackCount > 0) {
    const canAddGhostBases = ghostDisplayBases.length + remainingTrackCount <= MAX_EXTRA_GHOST_BASES;
    const baseOffset = extraAssemblies.length;
    const totalExtraSlots = baseOffset + remainingTrackCount;

    for (let i = 0; i < remainingTrackCount; i++) {
      const source = trackSources[trackCursor + i];
      if (!source) continue;
      const position = slotPosition("extra-addon", baseOffset + i, totalExtraSlots);
      if (canAddGhostBases) {
        const ghostBase = makeGhostDisplayBase(position, `extra-track-base-${i}`);
        const mounted = attachTracksObject(
          source,
          ghostBase.index,
          "ghost-base",
          position,
          `extra-tracks-${trackCursor + i}`,
        );
        ghostBase.tracks = mounted;
        extraTracks.push(mounted);
      } else {
        const mounted = attachTracksObject(source, i, "floor", position, `extra-tracks-${trackCursor + i}`);
        extraTracks.push(mounted);
      }
    }
  }

  const boughtRemoteSlotCount = kitRemoteEntries.length;
  const needGhostRemote = boughtRemoteSlotCount === 0 && activeBaseSlotCount > 0;
  const remoteSlotCount = boughtRemoteSlotCount + (needGhostRemote ? 1 : 0);

  const remotes: RemoteSlotPlan[] = [];
  for (let i = 0; i < remoteSlotCount; i++) {
    const position = slotPosition("remote", i, remoteSlotCount);
    const parts: RemotePartStatus[] = [];

    if (i < kitRemoteEntries.length) {
      const source = kitRemoteEntries[i] ?? null;
      for (const compId of SCENE_REMOTE_PARTS) {
        const objectId = `remote-${i}-${compId}`;
        parts.push({
          componentId: compId,
          state: "bought",
          cartLineId: source,
          missingTargetId: null,
          objectId,
        });
        objects.push({
          id: objectId,
          kind: "remote-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: source ? [source] : [],
          state: "bought",
          optionalGhost: false,
          label: SCENE_PART_LABELS[compId],
          position,
        });
      }
    } else {
      for (const compId of SCENE_REMOTE_PARTS) {
        const objectId = `remote-${i}-${compId}`;
        parts.push({
          componentId: compId,
          state: "ghost",
          cartLineId: null,
          missingTargetId: "kit-remote",
          objectId,
        });
        objects.push({
          id: objectId,
          kind: "remote-part",
          slotIndex: i,
          componentIds: [compId],
          cartLineIds: [],
          state: "ghost",
          optionalGhost: false,
          label: MISSING_TARGET_META["kit-remote"].name,
          position,
        });
      }
      addMissing("kit-remote");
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
    addMissing("kit-base-wheels");
  }

  const playgrounds: PlaygroundPlan[] = [];
  for (let i = 0; i < playgroundSources.length; i++) {
    const source = playgroundSources[i];
    if (source !== "playground" && source !== "playground-plateau") continue;
    const position = slotPosition("playground", i, playgroundSources.length);
    const objectId = `playground-${i}`;
    playgrounds.push({ index: i, objectId, cartLineId: source, position });
    objects.push({
      id: objectId,
      kind: "playground",
      slotIndex: i,
      componentIds: [source],
      cartLineIds: [source],
      state: "bought",
      optionalGhost: false,
      label: SCENE_PART_LABELS[source],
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
      const meta = MISSING_TARGET_META[id];
      missing.push({ id, qty, makeable: meta.makeable, buyableId: meta.buyableId });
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
    tracksCount: trackSources.length,
    playgroundCount: playgrounds.length,
  });

  const boughtBaseCount = activeBases.filter((b) => b.hasAnyBought).length;
  const boughtRemoteCount = remotes.filter((r) => r.hasAnyBought).length;
  const players = computePlayers(drivableBases, readyRemotes);

  return {
    cartLines,
    bases,
    extraAddons,
    extraTracks,
    remotes,
    playgrounds,
    objects,
    missing,
    drivableBases,
    readyRemotes,
    readyVehicles,
    canDrive,
    players,
    status,
    statusTone,
    totals: {
      itemCount,
      estimatedUsd: subtotalCents / 100,
      subtotalCents,
      aaaBatteries: boughtBaseCount * 3 + boughtRemoteCount * 2,
    },
  };
}
