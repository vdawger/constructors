import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { planScene, sanitizeCart } from "./plan.ts";

describe("planScene", () => {
  it("handles an empty cart", () => {
    const plan = planScene({});
    assert.equal(plan.cartLines.length, 0);
    assert.equal(plan.bases.length, 0);
    assert.equal(plan.remotes.length, 0);
    assert.equal(plan.extraAddons.length, 0);
    assert.equal(plan.extraTracks.length, 0);
    assert.equal(plan.objects.length, 0);
    assert.equal(plan.missing.length, 0);
    assert.equal(plan.canDrive, false);
    assert.equal(plan.readyVehicles, 0);
    assert.equal(plan.statusTone, "empty");
    assert.equal(plan.totals.estimatedUsd, 0);
    assert.equal(plan.totals.itemCount, 0);
    assert.equal(plan.totals.aaaBatteries, 0);
  });

  it("plans 3 motorized base boards with ghosted DIY chassis parts and 1 ghosted remote", () => {
    const plan = planScene({ "base-board": 3 });
    assert.equal(plan.bases.length, 3);
    assert.equal(plan.remotes.length, 1);
    assert.equal(plan.canDrive, false);
    assert.equal(plan.drivableBases, 0);
    assert.equal(plan.readyRemotes, 0);
    assert.match(plan.status, /Can't drive yet/i);
    assert.match(plan.status, /3 bases/);
    assert.match(plan.status, /remote/);

    for (const base of plan.bases) {
      assert.equal(base.kind, "active");
      assert.equal(base.complete, false);
      const boardPart = base.parts.find((p) => p.componentId === "base-board");
      assert.equal(boardPart?.state, "bought");
      const ghostParts = base.parts.filter((p) => p.state === "ghost");
      assert.equal(ghostParts.length, 4);
    }

    const remote = plan.remotes[0];
    assert.ok(remote);
    assert.equal(remote.complete, false);
    assert.equal(remote.hasAnyBought, false);
    assert.equal(
      remote.parts.every((p) => p.state === "ghost"),
      true,
    );

    const missingMap = new Map(plan.missing.map((m) => [m.id, m]));
    assert.equal(missingMap.get("kit-remote")?.qty, 1);
    assert.equal(missingMap.get("kit-remote")?.buyableId, "kit-remote");
    assert.equal(missingMap.get("base-wood")?.qty, 3);
    assert.equal(missingMap.get("base-wood")?.makeable, "laser");
    assert.equal(missingMap.get("base-wood")?.buyableId, null);
    assert.equal(missingMap.get("base-print")?.qty, 3);
    assert.equal(missingMap.get("base-print")?.makeable, "print");
    assert.equal(missingMap.get("base-print")?.buyableId, null);
    assert.equal(missingMap.get("wheels")?.qty, 3);
    assert.equal(missingMap.get("wheels")?.makeable, "print");
    assert.equal(missingMap.get("wheels")?.buyableId, null);
    assert.equal(missingMap.get("base-hardware")?.qty, 3);
    assert.equal(missingMap.get("base-hardware")?.buyableId, null);
    assert.equal(plan.totals.estimatedUsd, 177);
    assert.equal(plan.totals.aaaBatteries, 9);
    assert.deepEqual(plan.players, {
      basesCount: 0,
      remotesCount: 0,
      simultaneousPlayers: 0,
      nudge: null,
    });
  });

  it("plans 3 complete base kits + 5 add-ons with 3 mounted and 2 extra on ghosted bases", () => {
    const plan = planScene({
      "kit-base-wheels": 3,
      "kit-remote": 1,
      loader: 2,
      dump: 1,
      combo: 1,
      forklift: 1,
    });

    const activeBases = plan.bases.filter((b) => b.kind === "active");
    const displayGhostBases = plan.bases.filter((b) => b.kind === "ghost-display");
    assert.equal(activeBases.length, 3);
    assert.equal(displayGhostBases.length, 2);
    assert.equal(plan.extraAddons.length, 2);
    assert.equal(plan.canDrive, true);
    assert.equal(plan.readyVehicles, 3);
    assert.equal(plan.missing.length, 0);
    assert.equal(plan.status, "Ready to drive: 3 vehicles");
    assert.equal(plan.totals.aaaBatteries, 11);

    for (const base of activeBases) {
      assert.equal(base.complete, true);
      assert.ok(base.addon);
      assert.equal(base.addon.placement, "base");
      assert.equal(base.addon.state, "bought");
    }

    for (const extra of plan.extraAddons) {
      assert.equal(extra.placement, "ghost-base");
      assert.equal(extra.state, "bought");
    }

    const baseLine = plan.cartLines.find((l) => l.itemId === "kit-base-wheels");
    assert.equal(baseLine?.qty, 3);
    assert.equal(baseLine?.lineTotal, 357);
    assert.deepEqual(plan.players, {
      basesCount: 3,
      remotesCount: 1,
      simultaneousPlayers: 1,
      nudge: {
        add: "remote",
        nextPlayers: 2,
        message: "Add 1 remote to play with 2 at once",
      },
    });
  });

  it("places large numbers of extra add-ons on the floor", () => {
    const plan = planScene({
      "kit-base-wheels": 1,
      "kit-remote": 1,
      loader: 4,
    });
    assert.equal(plan.extraAddons.length, 3);
    assert.equal(
      plan.extraAddons.every((a) => a.placement === "floor"),
      true,
    );
    assert.equal(plan.bases.filter((b) => b.kind === "ghost-display").length, 0);
  });

  it("plans the starter pack as 1 ready vehicle priced as a single kit line", () => {
    const plan = planScene({ "kit-starter": 1 });
    assert.equal(plan.cartLines.length, 1);
    assert.equal(plan.cartLines[0]?.lineId, "kit-starter");
    assert.equal(plan.cartLines[0]?.lineTotal, 189);
    assert.equal(plan.bases.length, 1);
    assert.equal(plan.bases[0]?.complete, true);
    assert.equal(plan.bases[0]?.addon?.addonId, "loader");
    assert.equal(plan.remotes.length, 1);
    assert.equal(plan.remotes[0]?.complete, true);
    assert.equal(plan.missing.length, 0);
    assert.equal(plan.canDrive, true);
    assert.equal(plan.readyVehicles, 1);
    assert.equal(plan.status, "Ready to drive: 1 vehicle");
    assert.equal(plan.totals.estimatedUsd, 189);
    assert.equal(plan.totals.aaaBatteries, 5);
    assert.deepEqual(plan.players, {
      basesCount: 1,
      remotesCount: 1,
      simultaneousPlayers: 1,
      nudge: null,
    });
  });

  it("attaches track sets to bases and anchors lone track sets on a ghost controllable base", () => {
    const trackedBase = planScene({
      "kit-base-wheels": 1,
      "kit-remote": 1,
      tracks: 1,
    });
    assert.equal(trackedBase.bases.length, 1);
    assert.equal(trackedBase.bases[0]?.complete, true);
    assert.equal(trackedBase.bases[0]?.tracks?.cartLineId, "tracks");
    assert.equal(trackedBase.bases[0]?.tracks?.placement, "base");
    assert.equal(trackedBase.canDrive, true);
    assert.equal(trackedBase.missing.length, 0);
    assert.equal(trackedBase.totals.estimatedUsd, 183);
    assert.equal(trackedBase.totals.aaaBatteries, 5);

    const tracksOnly = planScene({ tracks: 1 });
    assert.equal(tracksOnly.bases.length, 1);
    assert.equal(tracksOnly.bases[0]?.complete, false);
    assert.equal(tracksOnly.bases[0]?.hasAnyBought, false);
    assert.equal(tracksOnly.bases[0]?.tracks?.cartLineId, "tracks");
    assert.equal(tracksOnly.canDrive, false);
    assert.equal(tracksOnly.totals.aaaBatteries, 0);
    assert.deepEqual(
      tracksOnly.missing.map((m) => [m.id, m.qty, m.buyableId]),
      [
        ["kit-base-wheels", 1, "kit-base-wheels"],
        ["kit-remote", 1, "kit-remote"],
      ],
    );

    const extraTrack = planScene({
      "kit-base-wheels": 1,
      "kit-remote": 1,
      tracks: 2,
    });
    assert.equal(extraTrack.bases.filter((b) => b.kind === "active").length, 1);
    assert.equal(extraTrack.bases.filter((b) => b.kind === "ghost-display").length, 1);
    assert.equal(extraTrack.extraTracks.length, 1);
    assert.equal(extraTrack.extraTracks[0]?.placement, "ghost-base");
    assert.equal(extraTrack.canDrive, true);
    assert.equal(extraTrack.missing.length, 0);
  });

  it("ghosts a forklift when a grabber is in the cart without a forklift", () => {
    const withBase = planScene({
      "kit-base-wheels": 1,
      "kit-remote": 1,
      grabber: 1,
    });
    const mounted = withBase.bases[0]?.addon;
    assert.ok(mounted);
    assert.equal(mounted.addonId, "grabber");
    assert.equal(mounted.state, "bought");
    assert.equal(mounted.withForklift?.state, "ghost");
    assert.deepEqual(withBase.missing, [{ id: "forklift", qty: 1, makeable: null, buyableId: "forklift" }]);
    assert.match(withBase.status, /grabber needs a forklift/i);

    const grabberOnly = planScene({ grabber: 1 });
    assert.equal(grabberOnly.canDrive, false);
    assert.equal(grabberOnly.bases.length, 1);
    assert.equal(grabberOnly.bases[0]?.addon?.addonId, "grabber");
    assert.equal(grabberOnly.bases[0]?.addon?.withForklift?.state, "ghost");
    assert.deepEqual(
      grabberOnly.missing.map((m) => [m.id, m.qty, m.buyableId]),
      [
        ["kit-base-wheels", 1, "kit-base-wheels"],
        ["kit-remote", 1, "kit-remote"],
        ["forklift", 1, "forklift"],
      ],
    );

    const paired = planScene({
      "kit-base-wheels": 1,
      "kit-remote": 1,
      forklift: 1,
      grabber: 1,
    });
    assert.equal(paired.bases.length, 1);
    assert.equal(paired.bases[0]?.addon?.addonId, "grabber");
    assert.equal(paired.bases[0]?.addon?.withForklift?.state, "bought");
    assert.equal(paired.missing.length, 0);
  });

  it("computes simultaneous players across packs, bases, remotes, motorized boards, and unbalanced carts", () => {
    const empty = planScene({});
    assert.deepEqual(empty.players, {
      basesCount: 0,
      remotesCount: 0,
      simultaneousPlayers: 0,
      nudge: null,
    });

    const twoStarters = planScene({ "kit-starter": 2 });
    assert.deepEqual(twoStarters.players, {
      basesCount: 2,
      remotesCount: 2,
      simultaneousPlayers: 2,
      nudge: null,
    });

    const moreBases = planScene({ "kit-starter": 1, "kit-base-wheels": 1 });
    assert.deepEqual(moreBases.players, {
      basesCount: 2,
      remotesCount: 1,
      simultaneousPlayers: 1,
      nudge: {
        add: "remote",
        nextPlayers: 2,
        message: "Add 1 remote to play with 2 at once",
      },
    });

    const moreRemotes = planScene({ "kit-starter": 1, "kit-remote": 2 });
    assert.deepEqual(moreRemotes.players, {
      basesCount: 1,
      remotesCount: 3,
      simultaneousPlayers: 1,
      nudge: {
        add: "base",
        nextPlayers: 2,
        message: "Add 1 controllable base to play with 2 at once",
      },
    });

    const baseOnly = planScene({ "kit-base-wheels": 1 });
    assert.deepEqual(baseOnly.players, {
      basesCount: 1,
      remotesCount: 0,
      simultaneousPlayers: 0,
      nudge: {
        add: "remote",
        nextPlayers: 1,
        message: "Add 1 remote to drive",
      },
    });

    const remoteOnly = planScene({ "kit-remote": 1 });
    assert.deepEqual(remoteOnly.players, {
      basesCount: 0,
      remotesCount: 1,
      simultaneousPlayers: 0,
      nudge: {
        add: "base",
        nextPlayers: 1,
        message: "Add 1 controllable base to drive",
      },
    });

    const boardPlusRemote = planScene({ "base-board": 1, "kit-remote": 1 });
    assert.deepEqual(boardPlusRemote.players, {
      basesCount: 0,
      remotesCount: 1,
      simultaneousPlayers: 0,
      nudge: {
        add: "base",
        nextPlayers: 1,
        message: "Add 1 controllable base to drive",
      },
    });

    const addonsOnly = planScene({ loader: 2 });
    assert.deepEqual(addonsOnly.players, {
      basesCount: 0,
      remotesCount: 0,
      simultaneousPlayers: 0,
      nudge: null,
    });
  });

  it("sanitizes invalid and removed cart payloads from storage", () => {
    const clean = sanitizeCart({
      "base-board": 2.8,
      "base-wood": 3,
      "base-motors": 2,
      "kit-base-tracks": 1,
      "remote-board": 1,
      "unknown-part": 5,
      wheels: 1,
      tracks: Number.NaN,
      loader: 0,
      "kit-remote": 1,
    });
    assert.deepEqual(clean, { "base-board": 2, "kit-remote": 1 });
    assert.deepEqual(sanitizeCart("bad"), {});
    assert.deepEqual(sanitizeCart([1, 2, 3]), {});
  });
});

describe("platform and ramp kits", () => {
  it("places each playground kit in the room and labels it by kit", () => {
    const plan = planScene({ playground: 1, "playground-plateau": 2 });
    assert.equal(plan.playgrounds.length, 3);
    assert.deepEqual(
      plan.playgrounds.map((pg) => pg.cartLineId),
      ["playground", "playground-plateau", "playground-plateau"],
    );
    const labels = plan.objects.filter((o) => o.kind === "playground").map((o) => o.label);
    assert.deepEqual(labels, [
      "Ramp & platform starter kit",
      "Multi-level platform kit",
      "Multi-level platform kit",
    ]);
    assert.equal(plan.status, "Playground ready · add a controllable base and remote to drive");
    assert.equal(plan.totals.subtotalCents, 2900 + 2 * 8500);
    assert.equal(plan.totals.aaaBatteries, 0);
    assert.deepEqual(
      plan.cartLines.map((l) => l.sku),
      ["RR-PLAYGROUND-STARTER", "RR-PLAYGROUND-PLATEAU"],
    );
  });

  it("counts a DIY motorized base board toward players only once its chassis is complete", () => {
    const diy = planScene({ "base-board": 1, "kit-remote": 1 });
    assert.equal(diy.players.simultaneousPlayers, 0);
    const complete = planScene({ "kit-base-wheels": 1, "kit-remote": 1 });
    assert.equal(complete.players.simultaneousPlayers, 1);
  });
});
