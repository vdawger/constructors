# Constructors

Constructors is an open-source, modular RC construction-vehicle system inspired by Rokenbok: a shared “skateboard” base, a matching handheld remote, and snap-on tools such as a front loader or dump bed. Vehicles are matched to a remote by channel (up to eight), with no pairing. The default mechanical build is laser-cut 3 mm birch plywood with tab-and-slot glued joints so it can be cut on a home 300 × 300 mm laser; motor mounts, pulleys, the belt tensioner, and wheel hubs stay 3D-printed. Electronics are a u-blox NORA-B226 in the vehicle and a Raytac AN54LQ-P05 in the remote, talking over BLE non-connectable advertising.

## Folders

| Path | What belongs there |
| --- | --- |
| `docs/` | Architecture and design notes |
| `cad/` | Parametric / 3D-printed part sources |
| `pcb/` | KiCad schematics, boards, and fabrication outputs |
| `firmware/` | Zephyr firmware for the vehicle and remote |
| `video/` | Assembly-animation scripts and reference STLs |
| `laser/` | SVG and DXF cut files for 3 mm birch plywood parts |

## Licenses

- **MIT** (`LICENSE`) covers firmware and software (`firmware/`, and scripts under `video/` and `cad/`).
- **CERN-OHL-P v2** (`LICENSE-HARDWARE`) covers the hardware designs in `cad/`, `pcb/`, and `laser/` (permissive, the hardware equivalent of MIT).

## Status

v0.3 electronics are specified and were routed (vehicle: NORA-B226, 2× DRV8833, 6-pin JST-PH add-on port; remote: Raytac AN54LQ-P05, power LED plus three channel LEDs). The mechanical design is moving from a bent SendCutSend aluminum chassis to laser-cut wood; that conversion is not modeled yet. CAD generator scripts, KiCad sources, gerbers, and firmware were not recovered onto this Mac and still need to be regenerated. Nothing has been pushed, ordered, or uploaded.
