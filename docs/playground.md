# Playground: platforms, pylons and ramps

The vehicles drive on a building system made of the same flat 3 mm parts as the cars: laser-cut from plywood or printed as plates from the same outlines. No fasteners: pylons slot together, platforms and ramps sit on pylon tabs, and parts lock to each other at fixed steps. Source: [`gen/playground.py`](../cad/solidcraft/gen/playground.py). Stationary remote-controlled pieces come later.

## The grid

- **40 mm grid, 40 mm levels.** 40 mm is 5 LEGO studs, so the playground lines up with the LEGO-compatible deck holes. Every platform edge, ramp end and pylon sits on a 40 mm node line, and every surface is a whole number of levels above the table.
- **Every node of a platform takes a pylon.** A pylon is two identical slotted blades crossed into an X, and each arm ends in a 1.5 mm tab top and bottom. Platforms have angled slots for all four arms at every node, not just along the edges, so a pylon can go anywhere under a platform (or on top of one), on a 40 mm step. Where two or four platforms meet, one pylon catches all of them, which locks them together side by side. Ramp landings carry the same slots along their node line.
- **Straight slots between nodes take walls.** Each 40 mm grid segment has a 16 mm slot at its middle, along the line. On a platform's outer edges these slots sit 5 mm inside the edge, so parts there stay clear of the neighbouring platform.
- **Stacking.** A pylon's top tabs fill the lower half of a slot and the next pylon's bottom tabs fill the upper half, so pylons stack through a platform. A foot (a small slotted square) gives a pylon something to stand in on the table. One- and two-level pylons are cut; taller stacks go through a platform or a foot.

## Parts

- **Platform:** 200 × 160 mm (5 × 4 grid). Every vehicle with its tool lowered fits on one: the loader is the longest at 192 mm, the tracked base the widest at 138 mm. The forklift with forks out (206 mm) overhangs a little.
- **Ramp:** one level up over three grid steps (120 mm), 160 mm wide so it matches the platform's short edge. A 14 mm flat landing at each end sits flush with the surface it meets and carries the node slots, so pylons hold ramps exactly as they hold platforms. Between the landings the deck slopes at 23.5°.
  - It is five glued flats: deck, two landings and two side walls. The walls rise 8 mm above the deck as curbs and carry hazard stripes. The deck has engraved grooves across it for grip.
- **Pylon blades** (1 and 2 levels) and **feet.**
- **Brace:** a solid one-level panel, one or two grid segments long, with 16 mm tabs top and bottom that drop into the straight slots of the platform above and the platform or ground tile below. Pylons only stand on tabs, so on their own a level can rack sideways. A brace is a shear wall: it ties the two decks together along its length, so a brace in each direction stiffens the level. Braces stop 9 mm short of each node, which leaves room for a pylon there, so pylons and braces share a grid line without touching.
- **Fence:** a 14 mm rail, two segments long, with tabs on the bottom only. It drops into the same straight slots on top of a platform as a guard rail, with hazard stripes on both faces. Leave a gap where cars should drive on or off.
- **Starter kit (2 laser sheets):** one platform, two ramps, four one-level pylons, four feet, two braces and two fences: enough for the bridge.

## Why 23.5° and not 30° or 45°

- **45° grounds the cars.** At a crest, the deck's 15 mm ground clearance and 90 mm wheelbase hit the edge once the slope changes by more than about 40°. A 45° ramp meeting a flat platform would leave cars stuck on the crest.
- **Grip.** To climb a slope, the tyre grip coefficient must be at least the slope's tangent: 0.43 at 23.5°, 0.58 at 30° and 1.0 at 45°. TPU on plywood should clear 0.43, but it is untested. On smoother printed ramps, 30° would be marginal.
- **The grid.** 30° gives no whole-grid run for a 40 mm rise. One level over three grid steps (23.5° once the landings are taken off) stays on the grid.

## Builds this makes

- **Bridge:** ramp, platform, ramp, with four pylons on feet (`playground_bridge.png`, with a loader on it).
- **Plateau:** four platforms at level one over four ground tiles, sharing pylons where they meet. Two more pylons sit mid-platform, braces run along the outer edges and across the seams, fences line the top, and a ramp leads up from an approach tile (`playground_plateau.png`). Braces need something below to tab into, so a braced level stands on ground tiles (platforms laid on the table) rather than on feet.
- **Parking garage:** floors two levels apart give 77 mm of headroom; three levels give 117 mm, enough for the loader and forklift. Chain ramps nose to tail to climb more than one level. Not modelled yet.

## Not done yet

- **Fit.** The slot clearance (0.1 mm) and the 1.5 mm tab depth are untested in real parts. Cut a platform corner, a foot and one pylon first, and check that they nest without forcing and don't rock.
- **Floor-level joins.** Ground tiles lock together only where a pylon or brace above spans the seam. A ramp's foot on the table just butts against the next tile.
- **Click.** Parts nest at fixed steps but don't snap. A printed variant could add a small bump on each tab.
