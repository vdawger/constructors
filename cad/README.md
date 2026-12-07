# CAD

**From v0.4.1 the design source is SolidCraft: see [`solidcraft/README.md`](solidcraft/README.md).** The CadQuery scripts below produced v0.4 and are kept as reference only; do not use them for new geometry or exports. `params.py` stays the single parameter source for both (v0.4.1 values are new names at its end, so the v0.4 numbers are unchanged).

Parametric CadQuery sources for the Constructors v0.4 wood skateboard, the front loader and the dump bed.

## Rebuild everything

```bash
python3 -m venv .venv && .venv/bin/pip install -r cad/requirements.txt
```

```bash
bash cad/ci.sh
```

`ci.sh` runs pyflakes and then `build.py`. The build is deterministic and takes about 3 to 4 minutes on the MacBook. It writes:

| Output | Where | Committed |
| --- | --- | --- |
| Per-part laser files (SVG + DXF, kerf-compensated) | `laser/parts/<kit>/` | yes |
| Nested 300 x 300 mm sheets (SVG + DXF) | `laser/sheets/` | yes |
| Print-ready STLs, one per unique printed part | `cad/stl/` | yes |
| Renders (VTK) and the nested-sheet preview (matplotlib) | `cad/renders/` | yes |
| Interference, actuator math, BOM, summary | `cad/reports/` | yes |
| Scene STLs used by the renderer, scratch | `cad/build/` | no |

`build.py --no-render` skips the PNGs. `build.py --no-gaps` skips the slow clearance pass. The build exits non-zero if any part fails the bed size, any flat is an invalid solid, a deck locating hole is missing, or any collision is found.

## Layout

| File | Role |
| --- | --- |
| `params.py` | All dimensions: v0.3 drivetrain values first, then v0.4 wood, actuator, loader, dump and ID values |
| `geom.py` | 2D flats (shapely) → plywood solids, placement helpers, colours |
| `gears.py` | Involute gear, GT2 pulley, LEGO cross and D-shaft profiles |
| `skateboard.py` | Wood skateboard flats and assembly (with reference motors, belts, wheels, battery, PCB) |
| `printed_parts.py` | Skateboard printed parts (pods, spines, pulleys, gears, hubs, tensioner, nut plates, corner blocks, bushing) |
| `actuator.py` | Shared add-on actuator: N20 + M3 leadscrew + carriage + limit switches |
| `linkage.py` | Planar kinematics for both add-ons |
| `loader.py`, `dump_bed.py` | Add-on flats, printed parts and posed assemblies (`bodies(t)`, t = 0 stowed … 1 raised) |
| `interference.py` | Solid intersection checks and clearances |
| `analysis.py` | Virtual-work actuator load, motor current, ID divider, weights |
| `export_laser.py` | Kerf compensation, SVG/DXF writer, MaxRects nesting, sheet preview |
| `bom.py` | Hand-kept hardware lists (part numbers) |
| `renders.py` | VTK renderer, run as a separate process because OCP and VTK ship clashing dylibs on macOS |

Design notes and results are in `../docs/v0.4-wood.md`.
