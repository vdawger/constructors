# Playground: platforms, pylons and ramps

The vehicles drive on a building system made of the same flat 3 mm parts as the cars: laser-cut from plywood or printed as plates from the same outlines. No fasteners: pylons slot together, platforms and ramps sit on pylon tabs, and parts lock to each other at fixed steps. Source: [`gen/playground.py`](../cad/solidcraft/gen/playground.py). Stationary remote-controlled pieces come later.

## The grid

- **40 mm grid, 40 mm levels.** 40 mm is 5 LEGO studs, so the playground lines up with the LEGO-compatible deck holes. Every platform edge, ramp end and pylon sits on a 40 mm node line, and every surface is a whole number of levels above the table.
- **Pylons sit on nodes, and one pylon can serve up to four parts.** A pylon is two identical slotted blades crossed into an X. Each arm ends in a 1.5 mm tab top and bottom. Platforms and ramp landings have angled slots wherever an arm lands, so one pylon placed where two platforms meet holds both. That is how platforms lock to each other side by side with nothing else.
- **Stacking.** A pylon's top tabs fill the lower half of a slot and the next pylon's bottom tabs fill the upper half, so pylons stack through a platform. A foot (a small slotted square) gives a pylon something to stand in on the table. One- and two-level pylons are cut; taller stacks go through a platform or a foot.

## Parts

- **Platform:** 200 × 160 mm (5 × 4 grid). Every vehicle with its tool lowered fits on one: the loader is the longest at 192 mm, the tracked base the widest at 138 mm. The forklift with forks out (206 mm) overhangs a little.
- **Ramp:** one level up over three grid steps (120 mm), 160 mm wide so it matches the platform's short edge. A 14 mm flat landing at each end sits flush with the surface it meets and carries the node slots, so pylons hold ramps exactly as they hold platforms. Between the landings the deck slopes at 23.5°.
  - It is five glued flats: deck, two landings and two side walls. The walls rise 8 mm above the deck as curbs and carry hazard stripes. The deck has engraved grooves across it for grip.
- **Pylon blades** (1 and 2 levels) and **feet.**
- **Starter kit (2 laser sheets):** one platform, two ramps, four one-level pylons and four feet, enough for the bridge.

## Why 23.5° and not 30° or 45°

- **45° grounds the cars.** At a crest, the deck's 15 mm ground clearance and 90 mm wheelbase hit the edge once the slope changes by more than about 40°. A 45° ramp meeting a flat platform would leave cars stuck on the crest.
- **Grip.** To climb a slope, the tyre grip coefficient must be at least the slope's tangent: 0.43 at 23.5°, 0.58 at 30° and 1.0 at 45°. TPU on plywood should clear 0.43, but it is untested. On smoother printed ramps, 30° would be marginal.
- **The grid.** 30° gives no whole-grid run for a 40 mm rise. One level over three grid steps (23.5° once the landings are taken off) stays on the grid.

## Builds this makes

- **Bridge:** ramp, platform, ramp, with four pylons on feet (`playground_bridge.png`, with a loader on it).
- **Plateau:** platforms side by side, sharing pylons at the corners where they meet (`playground_plateau.png`).
- **Parking garage:** floors two levels apart give 77 mm of headroom; three levels give 117 mm, enough for the loader and forklift. Chain ramps nose to tail to climb more than one level. Not modelled yet.

## Not done yet

- **Fit.** The slot clearance (0.1 mm) and the 1.5 mm tab depth are untested in real parts. Cut a platform corner, a foot and one pylon first, and check that they nest without forcing and don't rock.
- **Floor-level joins.** Platforms used as ground tiles, and a ramp's foot on the table, only butt together. Nothing locks them yet.
