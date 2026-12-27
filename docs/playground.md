# Playground: platforms, blades and ramps

The vehicles drive on a building system made of the same flat 3 mm parts as the cars: laser-cut from plywood or printed as plates from the same outlines. There are no fasteners, snaps or glue between pieces: blades slot into each other and into platforms, and the friction of a snug slot holds them, so parts lock together at fixed 40 mm steps and pull apart again. Only the ramp's five flats are glued, into one piece. Source: [`gen/playground.py`](../cad/solidcraft/gen/playground.py). Stationary remote-controlled pieces come later.

## The grid

- **40 mm grid, 40 mm levels.** 40 mm is 5 LEGO studs, so the playground lines up with the LEGO-compatible deck holes. Every surface is a whole number of levels above the table.
- **Nodes sit at cell centres, 20 mm in from every edge.** Each node has four straight slots in a "+" (along both grid lines, 11 mm from the node). A 160 × 160 platform has 16 nodes, so a part can stand anywhere under it or on top of it, on a 40 mm step. Because nodes are inside the edges, nothing straddles the seam between two platforms. The grid carries straight on across the seam, 40 mm from the last node of one platform to the first of the next.

## One piece for pylons, ties and fences

There is one kind of piece: a blade. A blade has 1.5 mm tabs top and bottom at 11 mm either side of each node it spans, and a half-height slot at each node so blades can cross. It comes in two lengths.

- **Short blade (32 mm, one node; one or two levels tall).**
  - On its own it is a fence post or a small wall.
  - Two crossed at a node make a pylon.
- **Long blade (72 mm, two nodes; one level tall).**
  - On top of a platform it is a fence.
  - Underneath, with a short blade crossed at each end, it is a portal: two pylons tied together. A portal across a seam holds the platforms on both sides, locks them together, and acts as a shear wall, so the level can't rack sideways along it. Use portals in both directions.
- **Crossing rule.** Where two blades cross, one has its slot open at the top and the other has its slot open at the bottom. Flipping a blade swaps which end the slot is at, and since the tabs are the same at both ends, any blade can be flipped.
- **Fork pockets.** Every blade has two 7 × 6 mm holes 9.5 mm either side of its centre, near both its top and bottom edges, so the pattern is the same when a blade is flipped. They match the forklift's inner tines (19 mm apart). Long blades also have outer pockets 28 mm either side of centre, for the outer tines (56 mm apart). These leave a 3 mm wall beside each halving slot. The forks slide through the pockets of the blade facing them, while the crossed blade sits between the tines. Lifting by the top pockets keeps the load hanging below the forks. At 25° of arm lift the tines line up with a one-level pylon's top pockets (`forklift_pylon.png`). A fence (a long blade on two feet) lifts the same way, on all four tines (`forklift_fence.png`). On a pylon, the outer tines pass beside it.
- **Grabber.** The grabber's flat claws pinch a pylon on its foot by the ends of its crossed blade, just above the foot. They pinch a block the same way ([v0.5 grabber](v0.5.md#grabber)).
- **Stacking.** A blade's top tabs fill the lower half of a platform slot and the next blade's bottom tabs fill the upper half, so pylons stack through a platform. A foot (a 34 mm slotted square) gives blades something to stand in on the table.

## Blocks

Blocks are the loose cargo the trucks push, scoop and haul, and a builder can also plug them into the playground.

- **Shape:** a one-node pylon: two crossed 28 mm blades, 16 mm tall, with 1.5 mm tabs underneath. 28 mm is the smallest size that reaches a node's four slots, which sit 8 to 14 mm from its centre. The blades are the block's whole body, so it is a "+" in plan rather than a solid cube.
- **Plugging in:** the tabs drop into any node's slots on a platform or a foot, so a block stands anywhere on the grid.
- **Stacking:** the top of each blade has a 1.5 mm notch where the block below's tabs land, so blocks stack straight up, either way round.
- **Why 16 mm:** that was the tallest block that sat square in the loader's first bucket without touching its sloped back plate. The back is now upright (v0.5 B15), so taller blocks would fit there, but the size stays.
- **Capacity:** two in the loader bucket, side by side; eight in the dump bed, two across and four along, one layer below the rim (`blocks_loader.png`, `blocks_dump.png`).
- **Kit:** eight blocks, 16 blades in two outlines: PG-BA has its crossing slot at the top, PG-BB at the bottom. Each block weighs about 2 g in plywood and 3.5 g in PLA, far below the rated payloads (50 g for the loader, 150 g for the dump).

## Crate

An open crate for the forklift: 72 × 72 mm, 34 mm tall, holding four blocks (`forklift_crate.png`).

- **Build:** eight flats glued tab-and-slot: a floor, two sides, two ends and three runners underneath. The walls and runners tab into notches round the floor's edge, and the ends tab into the sides.
- **Fork channels:** the runners stand 7 mm tall, at the centre and under each side. That leaves two channels between them, each wide enough for an inner and an outer tine, which sit 1–4 mm off the floor when lowered. The forks go in from either end.
- **Load:** four blocks, 2 × 2, inside the 66 mm interior. The forks stay level, so the forklift can set the crate down on a platform and back away (`forklift_platform.png`).

## Parts

- **Platform:** 160 × 160 mm (4 × 4 grid). It is square so platforms and ramps can face any way, and it prints on a 180 × 180 mm bed (Bambu A1 mini) with 10 mm to spare on every side. 180 would not work: platform sizes must be whole 40 mm grid steps.
  - The tracked base (122.5 mm wide) fits on one platform. The loader (209 mm with the hitch) and the forklift (193 mm) overhang a lone platform; on a layout of two or more they don't.
- **Ramp:** one level up over one platform length (160 mm, four grid steps), 160 mm wide. Its footprint is exactly one platform, so a ramp drops into any platform's spot in a layout with no gap at either end. A 36 mm flat landing at each end sits flush with the surface it meets and carries a row of nodes, so a portal can hold a ramp landing and a platform together. Between the landings the deck slopes at 24.4°.
  - It is five glued flats: deck, two landings and two side walls. The walls rise 8 mm above the deck as curbs and carry hazard stripes. The deck has engraved grooves across it for grip.
- **Blades:** short (one and two levels) and long (one level). **Feet.**
- **Starter kit (3 laser sheets):** one platform, two ramps, eight short blades, four long blades, eight feet, eight blocks and a crate: enough for the bridge and a load of cargo.

## Why 24° and not 17°, 30° or 45°

- **The ramp follows the platform.** A ramp climbs one level over one platform length, so its footprint is exactly one platform and every layout stays on whole platforms. With 160 mm platforms that makes 24.4°. The earlier 200 mm platform gave 17.4°.
- **45° grounds the cars.** At a crest, the deck's 15 mm ground clearance and 90 mm wheelbase hit the edge once the slope changes by more than about 40°. A 45° ramp meeting a flat platform would leave cars stuck on the crest.
- **Grip.** To climb a slope, the tyre grip coefficient must be at least the slope's tangent: 0.31 at 17.4°, 0.45 at 24.4°, 0.58 at 30° and 1.0 at 45°. The deck's engraved grooves help. Whether TPU on plywood or on a printed deck clears 0.45 is untested.
- **Fallback:** if cars slip, a gentler ramp has to span two platforms (about 9°). It would be glued from more pieces so each still prints on a 180 mm bed.

## Videos

- [`constructors_playground_connections.mp4`](../video/constructors_playground_connections.mp4): how each piece joins: pylon, portal, platform with a stacked pylon and a fence, and the glued ramp.
- [`constructors_playground_plateau_build.mp4`](../video/constructors_playground_plateau_build.mp4): the plateau, built step by step.

## Builds this makes

- **Bridge:** ramp, platform, ramp. Each ramp joins the platform through two portals standing on feet (`playground_bridge.png`, with a loader on it).
- **Plateau:** four platforms at level one over four ground tiles (platforms laid on the table) (`playground_plateau.png`).
  - Portals cross both seams. Pylons stand at three corners and at two mid-platform nodes.
  - Long-blade fences run along two outer edges, crossing at the corner.
  - A ramp leads up from an approach tile, joined by two portals.
- **Parking garage:** floors two levels apart give 77 mm of headroom; three levels give 117 mm, enough for the loader. The forklift's mast (120 mm) needs four (157 mm). Chain ramps nose to tail to climb more than one level. Not modelled yet.

## Not done yet

- **Fit.** The slot clearance (0.1 mm) and the 1.5 mm tab depth are untested in real parts. Cut a platform corner, a foot and two blades first: they should press together by hand, hold without rocking, and pull apart again. Tune the clearance to the test cut, and expect printed parts to need a different value from plywood.
- **Fence height.** A fence is a one-level blade, 37 mm tall: more a wall than a rail. A lower blade would need its own height step.
