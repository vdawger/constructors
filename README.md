# Constructors

Constructors is an open-source, modular RC construction-vehicle system inspired by Rokenbok: a shared “skateboard” base, a matching handheld remote, and snap-on tools such as a front loader, dump bed, garbage truck or forklift. Vehicles are matched to a remote by channel (up to eight), with no pairing. The default mechanical build is laser-cut 3 mm birch plywood with tab-and-slot glued joints so it can be cut on a home 300 × 300 mm laser; motor mounts, pulleys, the belt tensioner, and wheel hubs stay 3D-printed. Electronics are a u-blox NORA-B226 in the vehicle and a Raytac AN54LQ-P05 in the remote, talking over BLE non-connectable advertising.

## Folders

| Path | What belongs there |
| --- | --- |
| `docs/` | Architecture and design notes |
| `cad/` | `cad/solidcraft/`: SolidCraft design source (v0.4.1 on, now v0.5), exports, renders, reports; `cad/*.py`: v0.4 CadQuery reference |
| `pcb/` | KiCad schematics, boards, and fabrication outputs |
| `firmware/` | Zephyr firmware for the vehicle and remote |
| `video/` | Assembly-animation scripts and reference STLs |
| `laser/` | v0.4 CadQuery cut files (reference); current v0.5 cut files are in `cad/solidcraft/laser/` |

## Licenses

- **MIT** (`LICENSE`) covers firmware and software (`firmware/`, and scripts under `video/` and `cad/`).
- **CERN-OHL-P v2** (`LICENSE-HARDWARE`) covers the hardware designs in `cad/`, `pcb/`, and `laser/` (permissive, the hardware equivalent of MIT).

## Status

- **Mechanical v0.5 (2026-12-08, current):** one layer: the PCB is the floor with all three N20s on it. Gears, hex axles, pulleys and wheels (with TPU tyres) are printed, and every plywood part can be laser-cut or printed, so apart from the board, cells, belts and screws the car can be made on a laser cutter and an ordinary printer (PLA or ABS). A central 24T PTO gear stands above the deck, and the loader and dump have no motor of their own: their gear meshes with it as they drop on. 3×AAA sit under a deck hatch, the controls are on the rear wall, and the deck is 23 mm lower. Two more motorless add-ons: a garbage truck (one screw lifts a front scoop into the bed, then tips the bed) and a forklift. A tracked version swaps the belts and wheels for printed TPU tracks on printed sprockets; every add-on fits it. The printed wheels are 49 mm across and 10 mm wide. Each add-on carries a body (cab, hood or cab-over) with laser-engraved construction-site artwork, so it reads as a whole machine, and printed covers hide the gears. The remote's PCB is its top face: tall tactile switches you press directly, silkscreen labels and artwork, and slots that the flat walls tab into. Only the base and walls are laser-cut from plywood or printed. Summary: [`docs/v0.5.md`](docs/v0.5.md).
- **Playground (2026-12-09, first pass):** platforms, pylons and ramps on a 40 mm grid, made from the same flat parts and slotted together without fasteners: [`docs/playground.md`](docs/playground.md).
- **Mechanical v0.4.1 (2026-12-07):** SolidCraft is now the CAD tool. Power switch, CH button and LEDs moved to the left side wall; a battery door in the bottom lets you swap the 4×AA cells without removing an add-on or the deck. Designs, checks, laser files, STLs, renders and assembly videos come from SolidCraft under `cad/solidcraft/` and `video/`. Summary: [`docs/v0.4.1-wood.md`](docs/v0.4.1-wood.md). Rebuild with `bash cad/solidcraft/ci.sh` (see [`cad/solidcraft/README.md`](cad/solidcraft/README.md)).
- **Mechanical v0.4 (modeled 2026-12-06, CadQuery, now reference only):** laser-cut birch skateboard, front loader and dump bed, all parametric CadQuery under `cad/`, with laser files in `laser/` (one 300 × 300 sheet per kit), renders in `cad/renders/`, and interference, actuator-current and BOM reports in `cad/reports/`. Summary and open risks: [`docs/v0.4-wood.md`](docs/v0.4-wood.md). Rebuild everything with `bash cad/ci.sh` (see [`cad/README.md`](cad/README.md)). Nothing has been cut or printed yet.
- **Electronics v0.3:** specified and routed (vehicle: NORA-B226, 2× DRV8833, 6-pin JST-PH add-on ports; remote: Raytac AN54LQ-P05, power LED plus three channel LEDs). KiCad sources, gerbers and firmware were not recovered onto this Mac and still need to be regenerated.
- Nothing has been pushed, ordered, or uploaded.
