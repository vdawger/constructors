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
    assert.equal(plan.objects.length, 0);
    assert.equal(plan.missing.length, 0);
    assert.equal(plan.canDrive, false);
    assert.equal(plan.readyVehicles, 0);
    assert.equal(plan.statusTone, "empty");
    assert.equal(plan.totals.estimatedUsd, 0);
    assert.equal(plan.totals.itemCount, 0);
  });

  it("plans 3 base boards only with 3 ghosted bases and 1 ghosted remote", () => {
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
      assert.equal(ghostParts.length, 5);
    }

    const remote = plan.remotes[0];
    assert.ok(remote);
    assert.equal(remote.complete, false);
    assert.equal(remote.hasAnyBought, false);
    assert.equal(
      remote.parts.every((p) => p.state === "ghost"),
      true,
    );

    const missingMap = new Map(plan.missing.map((m) => [m.componentId, m]));
    assert.equal(missingMap.get("base-motors")?.qty, 3);
    assert.equal(missingMap.get("base-hardware")?.qty, 3);
    assert.equal(missingMap.get("base-wood")?.qty, 3);
    assert.equal(missingMap.get("base-wood")?.makeable, "laser");
    assert.equal(missingMap.get("base-print")?.qty, 3);
    assert.equal(missingMap.get("base-print")?.makeable, "print");
    assert.equal(missingMap.get("wheels")?.qty, 3);
    assert.equal(missingMap.get("wheels")?.makeable, "print");
    assert.equal(missingMap.get("remote-board")?.qty, 1);
    assert.equal(missingMap.get("remote-shell")?.qty, 1);
    assert.equal(missingMap.get("remote-shell")?.makeable, "print");
    assert.equal(plan.totals.estimatedUsd, 225);
    assert.equal(plan.totals.aaaBatteries, 9);
    assert.equal(plan.totals.aaBatteries, 0);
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
    assert.equal(baseLine?.lineTotal, 477);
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

  it("plans the starter bundle as 1 ready vehicle priced as a single kit line", () => {
    const plan = planScene({ "kit-starter": 1 });
    assert.equal(plan.cartLines.length, 1);
    assert.equal(plan.cartLines[0]?.lineId, "kit-starter");
    assert.equal(plan.cartLines[0]?.lineTotal, 269);
    assert.equal(plan.bases.length, 1);
    assert.equal(plan.bases[0]?.complete, true);
    assert.equal(plan.bases[0]?.addon?.addonId, "loader");
    assert.equal(plan.remotes.length, 1);
    assert.equal(plan.remotes[0]?.complete, true);
    assert.equal(plan.missing.length, 0);
    assert.equal(plan.canDrive, true);
    assert.equal(plan.readyVehicles, 1);
    assert.equal(plan.status, "Ready to drive: 1 vehicle");
    assert.equal(plan.totals.estimatedUsd, 269);
    assert.equal(plan.totals.aaaBatteries, 3);
    assert.equal(plan.totals.aaBatteries, 2);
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
    assert.deepEqual(withBase.missing, [{ componentId: "forklift", qty: 1, makeable: null }]);
    assert.match(withBase.status, /grabber needs a forklift/i);

    const grabberOnly = planScene({ grabber: 1 });
    assert.equal(grabberOnly.canDrive, false);
    assert.equal(grabberOnly.bases.length, 1);
    assert.equal(grabberOnly.bases[0]?.addon?.addonId, "grabber");
    assert.equal(grabberOnly.bases[0]?.addon?.withForklift?.state, "ghost");
    assert.ok(grabberOnly.missing.some((m) => m.componentId === "forklift" && m.qty === 1));
    assert.ok(grabberOnly.missing.some((m) => m.componentId === "base-board" && m.qty === 1));
    assert.ok(grabberOnly.missing.some((m) => m.componentId === "remote-board" && m.qty === 1));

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

  it("creates a base slot for a lone wood kit with a ghosted board inside", () => {
    const plan = planScene({ "base-wood": 1 });
    assert.equal(plan.bases.length, 1);
    assert.equal(plan.bases[0]?.parts.find((p) => p.componentId === "base-wood")?.state, "bought");
    assert.equal(plan.bases[0]?.parts.find((p) => p.componentId === "base-board")?.state, "ghost");
    assert.equal(plan.canDrive, false);
  });

  it("sanitizes invalid cart payloads from storage", () => {
    const clean = sanitizeCart({
      "base-board": 2.8,
      "unknown-part": 5,
      wheels: -1,
      tracks: Number.NaN,
      loader: 0,
      "kit-remote": 1,
    });
    assert.deepEqual(clean, { "base-board": 2, "kit-remote": 1 });
    assert.deepEqual(sanitizeCart("bad"), {});
    assert.deepEqual(sanitizeCart([1, 2, 3]), {});
  });
});
