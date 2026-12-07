# SolidCraft (design source from v0.4.1)

SolidCraft is the CAD tool for Constructors from v0.4.1. Everything here is generated from `../params.py` by the scripts in `gen/`, then built, checked, exported and animated by `solidcraft-cli`. The CadQuery pipeline one level up is kept as reference only. Design notes and results: [`../../docs/v0.4.1-wood.md`](../../docs/v0.4.1-wood.md).

## Rebuild

`solidcraft-cli` comes from the SolidCraft checkout (pinned toolchain from its `rust-toolchain.toml`):

```bash
cargo +1.99.1 build --release -p solidcraft-cli --manifest-path /Users/willviana/code/solidcraft/Cargo.toml
```

```bash
bash cad/solidcraft/ci.sh
```

`ci.sh` runs pyflakes on the generator, then `build.py`, about 1.5 minutes. You can name stages instead of running all of them, for example `build.py designs checks`. The stages are:

| Stage | What SolidCraft does | Output |
| --- | --- | --- |
| `designs` | `run` the generated command scripts | `scripts/*.json` (source, committed), `designs/*.sc` |
| `checks` | `inspect.interference` in 6 static states, `motion.interference` over the loader, dump and battery-door studies, `inspect.clearance`, `eval` for ground clearance. The run fails if anything overlaps | `reports/checks.json` |
| `loads` | `eval` (volumes, centres of mass) and `motion.export` poses, then virtual work for the actuator force and current | `reports/loads.json` |
| `laser` | builds every flat part kerf-compensated, then `file.export_view_dxf` (top, orthographic, arcs) per part and per nested sheet | `laser/parts/<kit>/*.dxf|svg`, `laser/sheets/*.dxf|svg`, `reports/laser.json` |
| `stl` | `file.export` for each printed part (chord 0.02 mm) and each assembly pose (chord 0.15 mm) | `stl/printed/` (committed), `stl/assemblies/` (gitignored, about 12 MB each) |
| `renders` | `snapshot` with explicit cameras | `renders/*.png` |
| `video` | `motion.export_animation` to PNG frames, then ffmpeg | `../../video/constructors_v041_*.mp4`, `reports/video.json` |

## Layout

| File | Role |
| --- | --- |
| `gen/sc.py` | Command-script builder: sketch frames, prisms, boxes, cylinders, colours |
| `gen/g2.py` | 2D maths: rectilinear tab-and-slot outlines, convex hulls of discs, involute gear points |
| `gen/flats.py` | Flat plywood part description; emits a part in place or flat, nominal or kerf-compensated |
| `gen/skate.py` | Skateboard: plywood parts, printed drivetrain, battery cradle, door, side controls, reference parts |
| `gen/addons.py`, `gen/sc_actuator.py` | Front loader and dump bed parts, and the shared leadscrew actuator |
| `gen/asm.py` | Components, joints (door, build-in sliders, loader and dump loops), motion studies |
| `gen/laser.py`, `gen/nest.py`, `gen/dxf2svg.py` | Laser scripts, MaxRects placement, DXF→SVG conversion (SolidCraft has no SVG export) |
| `gen/load041.py` | Actuator load from SolidCraft masses and poses |
| `gen/scx.py` | Thin wrapper around `solidcraft-cli run`, `exec` and `snapshot` |
| `gen/cmddoc.py` | Prints a command's parameter notes from the CLI registry |
