# SolidCraft (design source from v0.4.1)

SolidCraft is the CAD tool for Constructors from v0.4.1. Everything here is generated from `../params.py` by the scripts in `gen/`, then built, checked, exported and animated by `solidcraft-cli`. `../linkage.py` supplies the shared linkage maths. Current design: [`../../docs/v0.5.md`](../../docs/v0.5.md); SolidCraft method and gaps: [`../../docs/v0.4.1-wood.md`](../../docs/v0.4.1-wood.md).

## Rebuild

`solidcraft-cli` comes from the SolidCraft checkout (pinned toolchain from its `rust-toolchain.toml`):

```bash
cargo +1.99.1 build --release -p solidcraft-cli --manifest-path /Users/willviana/code/solidcraft/Cargo.toml
```

```bash
bash cad/solidcraft/ci.sh
```

`ci.sh` runs pyflakes on the generator, then `build.py`, about 12 minutes. You can name stages instead of running all of them, for example `build.py designs checks`.

Only the generator is committed. Every output below is rebuilt, gitignored, and emptied by its own stage before it writes, so nothing from an earlier run is left behind. Once you have used the outputs (checked them, sent them, cut or printed from them), delete them all with `bash cad/solidcraft/clean.sh`. That also removes the 2 GB `build/` scratch folder.

The stages are:

| Stage | What SolidCraft does | Output |
| --- | --- | --- |
| `designs` | `run` the generated command scripts | `scripts/*.json`, `designs/*.sc`, `build/` scratch |
| `checks` | `inspect.interference` in 21 static states (12 wheeled, 6 tracked, the remote, and the playground bridge with a loader and the plateau), `motion.interference` over the loader, dump, garbage truck, forklift studies, plus each add-on against the tracks, `inspect.clearance` for gear meshes and near pairs, `eval` for ground clearance, the solved fork angle against the computed one, plus the LEGO deck-hole count. The run fails if anything overlaps | `reports/checks.json` |
| `loads` | `eval` (volumes, centres of mass) and `motion.export` poses, then virtual work for the actuator force and current | `reports/loads.json` |
| `strength` | `eval` for the heaviest vehicle's mass (wheeled or tracked), then hand checks of every load-bearing printed and wood part at motor stall and in normal driving, in PLA, ABS, TPU and birch. The run fails if a PLA or birch part is under its safety factor | `reports/strength.json` |
| `laser` | builds every flat part kerf-compensated, then `file.export_view_dxf` (top, orthographic, arcs) per part and per nested sheet, and adds the artwork as filled loops on an `ENGRAVE` layer | `laser/parts/<kit>/*.dxf|svg`, `laser/sheets/*.dxf|svg`, `reports/laser.json`, `reports/hardware.json` (pivot screws, nuts, rods and bushings per add-on) |
| `stl` | `file.export` for each printed part (chord 0.02 mm), each plywood part as a printable plate, and each assembly pose (chord 0.15 mm) | `stl/printed/`, `stl/flats/<kit>/`, `stl/assemblies/` (about 12 MB each) |
| `renders` | `snapshot` with explicit cameras | `renders/*.png` |
| `video` | `motion.export_animation` to PNG frames, then ffmpeg | `../../video/constructors_v05_*.mp4`, `../../video/constructors_playground_*.mp4`, `reports/video.json` |

## Layout

| File | Role |
| --- | --- |
| `gen/sc.py` | Command-script builder: sketch frames, prisms, boxes, cylinders, colours |
| `gen/g2.py` | 2D maths: rectilinear tab-and-slot outlines, convex hulls of discs, involute gear points |
| `gen/flats.py` | Flat plywood part description; emits a part in place or flat, nominal or kerf-compensated |
| `gen/skate.py` | Skateboard: PCB floor, plywood walls and deck, direct-drive rear wheels, free front wheels, optional TPU track bands, PTO, printed blocks and clips, AAA cells, rear controls behind a finger opening |
| `gen/kin.py` | v0.5 loader and dump poses and gear phasing, shared by the parts, joints and loads |
| `gen/addons.py`, `gen/sc_actuator.py` | Front loader parts and shared add-on helpers, and the older motorless leadscrew actuator driven from the PTO gear |
| `gen/cartridge.py` | The simpler drive: one spindle (screw, bearing, gear), one carriage and one housing glued to the saddle. The loader and the dump truck use it |
| `gen/dump.py` | Dump truck: the push drive, frame and cab, bed and hinge bracket |
| `gen/glue.py` | Finds the faces where glued parts meet, for the glue marks in the guides |
| `gen/snap.py` | Printed snap pins and the add-on lock pin |
| `gen/lumps.py` | Counts the separate solids in each exported body, so a part that would print in loose pieces fails the checks |
| `gen/combo.py` | Garbage truck: scoop on a cam slot, bed on slotted lift lugs, both from one screw with two carriages |
| `gen/hw.py` | Pivot hardware: M3 screws, nylon lock nuts, threaded rods, printed bushings, and the per-add-on count |
| `gen/fork.py` | Forklift: crown-driven upright screw, mast and fork carriage, and its body |
| `gen/grab.py` | Grabber: flat claws that a floor-pushed wedge opens and bands close, with a stop clip for a short lift |
| `gen/asm.py` | Components, joints (build-in sliders, loader, forklift, dump and garbage truck), motion studies |
| `gen/laser.py`, `gen/nest.py`, `gen/dxf2svg.py` | Laser scripts, MaxRects placement, DXF→SVG conversion (SolidCraft has no SVG export) |
| `gen/etch.py` | Engraving artwork (pixel font, stripes, chevrons, bolts, grilles, tread plate) as shapely shapes on each flat |
| `gen/playground.py` | Playground parts on a 40 mm grid: platform, short and long blades (pylons, portals, fences), feet, ramps and blocks (cargo), plus the bridge and plateau scenes |
| `gen/pg_video.py` | Playground assembly clips: each piece slides in on its own joint, one captioned step at a time (`build.py video_playground`) |
| `gen/remote.py` | Remote from `pcb/gen.py`: the PCB is the top face (switches, silkscreen and wall slots from the board), plus a base, four open-corner walls and printed standoffs; wood or print |
| `gen/body.py` | Decorative body boxes (sides, ends, roof, tab-and-slot) and the printed beacon and exhaust stack |
| `gen/load05.py` | Actuator load from SolidCraft masses and poses, through the aux motor and gear chain |
| `gen/strength.py` | Material allowables (PLA, ABS, TPU, birch) and the stall, running and abuse strength checks |
| `gen/scx.py` | Thin wrapper around `solidcraft-cli run`, `exec` and `snapshot` |
| `gen/cmddoc.py` | Prints a command's parameter notes from the CLI registry |
