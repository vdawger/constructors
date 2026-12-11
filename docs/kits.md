# Kits: how the BOMs are structured

Decided 2026-12-10. Every design file stays open, so anyone with a 3D printer and access to a laser can order the boards from JLCPCB and build everything. We also sell any part of it. Buying in bulk ahead of time and drop shipping lets us price each part below what a one-off build costs ([cost.md](cost.md)).

## The unit of sale is one component

Each component is bought on its own, in any quantity:

- skateboard (wheeled or tracked);
- remote;
- each add-on: loader, dump truck, garbage truck, forklift, grabber head;
- each playground piece: platform, ramp, blades, feet, blocks, crate.

An order can be 2 skateboards, 10 add-ons and 1 remote, or 20 remotes and 1 skateboard. A website shows exactly what the whole order contains.

## Every component splits into the same packs

| Pack | What's in it |
| --- | --- |
| Board | The assembled PCB on its own (skateboard and remote only) |
| Electronics | The board plus every bought part: motors, belts, screws, nuts, threaded rod, bearings, inserts, rubber bands |
| Plastic | Every printed part |
| Wood | Every laser-cut part, already cut |

A buyer picks any combination of packs for each component:

| Option | Packs | The buyer makes |
| --- | --- | --- |
| Full kit | Electronics + plastic + wood | Nothing; ready to assemble |
| Cut your own wood | Electronics + plastic | The wood |
| Print your own | Electronics + wood | The plastic |
| Make both | Electronics | The plastic and the wood |
| Board only | Board | Everything else |

- **No cells:** cells are never included. The buyer supplies their own AAA cells for the skateboard and AA cells for the remote.
- **Components without a board** (add-ons, playground): their bought parts form the electronics pack, called the hardware pack there. Playground pieces have no hardware, only glue.
- **Dependencies, not copies:** the grabber head needs a forklift. A part belongs to exactly one component, and a component that needs another one names it as a requirement instead of carrying its parts.

## What this means for the design files

- **One source per component:** the build should write each component's packs from the model, so the website and the cost sheet read the same list.
- **What the build lists today:**
  - laser parts per component (`reports/laser.json`);
  - pivot hardware per add-on (`reports/hardware.json`);
  - printed STLs per component.
- **Not listed yet:**
  - The rest of the bought parts (motors, belts, leadscrews, bearings, hatch inserts, attach screws) exist only in the model and in [cost.md](cost.md).
  - The skateboard's PCB BOM is still the v0.3 one ([pcb/README.md](../pcb/README.md)).
- **Wood stays first:** every part that can be wood is designed for the laser and printable from the same outline. Gears, pulleys and axles stay printed.
