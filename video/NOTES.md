# Rokenbox v0.3 Assembly Video — Notes

## Requirements

- Python 3.10+ with `vtk` and `numpy` (`pip install vtk numpy`)
- `ffmpeg` on `PATH` (for MP4 encoding; not required for `--still`)
- STL parts in `parts/` (all 28 vehicle parts for `--clip vehicle`, all 12 remote parts for `--clip remote`; missing files fail immediately with a clear list)
- Headless execution uses `SetOffScreenRendering(1)` in [make_video.py](make_video.py)

A local `.venv` with `vtk 9.7.2` and `numpy 2.5.5` is already installed in this folder for testing (system `python3` on this machine did not have `vtk`).

## How to Run

### Vehicle assembly (60 s, default 1280x720 @ 30 fps)

```bash
# macOS (with local venv or any Python environment that has vtk + numpy)
.venv/bin/python3 make_video.py --clip vehicle --out vehicle_assembly.mp4

# Linux headless (X11/Mesa software OpenGL)
xvfb-run -a -s "-screen 0 1280x720x24" python3 make_video.py --clip vehicle --out vehicle_assembly.mp4
```

### Remote assembly (24 s, default 1280x720 @ 30 fps)

```bash
.venv/bin/python3 make_video.py --clip remote --out remote_assembly.mp4
```

### Optional flags

- `--size WxH`: output dimensions (must be positive even integers for `yuv420p`, default `1280x720`)
- `--fps N`: frame rate (default `30`)
- `--frames-dir DIR`: save lossless `frame_000000.png` sequence to `DIR` before invoking `ffmpeg` (omitting streams raw RGB24 frames directly to `ffmpeg` stdin)
- `--still T`: render a single PNG frame at time `T` seconds and exit
- `--parts-dir DIR`: override the STL parts directory (default: `./parts`)

## Step Lists

### Vehicle (`--clip vehicle`, 60.0 s)

0. **0.0–6.5 s** — Title card (`Rokenbox v0.3 — Assembly`) + exploded overview slow orbit of all 28 parts; outer parts fade away to leave the chassis ready.
1. **6.5–11.5 s** — `1/8  Bent 5052 aluminium chassis`: chassis settles center-stage while camera rotates from top 3/4 down toward the open inverted-U underside.
2. **11.5–18.0 s** — `2/8  Drive pods, N20 motors & 10T pinions`: chassis gently ghosts (`0.48` opacity) so internal alignment with side walls is visible; drive pods, N20 motors, and 10T pinions rise cleanly from underneath.
3. **18.0–23.0 s** — `3/8  20T rear gears mesh with pinions`: rear underside close-up showing both 20T gears seating onto the rear axle line in mesh with the 10T pinions.
4. **23.0–27.5 s** — `4/8  Front bearing blocks`: camera glides forward along the underside as both front bearing blocks seat; chassis returns to full opacity.
5. **27.5–37.0 s** — `5/8  GT2 pulleys, belts & tensioners`: low side-quarter view showing rear + front GT2 20T pulleys sliding onto the axles, GT2 belts sliding over them, tensioner arms rising cleanly behind the belts, and 623ZZ bearings seating onto the arms.
6. **37.0–42.5 s** — `6/8  LEGO 56145 wheels`: four wheels slide horizontally onto the outboard axle ends.
7. **42.5–49.0 s** — `7/8  Vehicle PCB & 4xAA battery pack`: elevated 3/4 view as the green PCB drops onto its rear standoffs and the 4xAA battery pack seats on the front top plate.
8. **49.0–60.0 s** — `8/8  Printed 14x9 stud deck`: stud deck drops vertically so its side skirt clears the electronics and chassis; followed by a slow hero orbit (`Rokenbox v0.3 — Assembly complete`).

### Remote (`--clip remote`, 24.0 s)

0. **0.0–3.5 s** — Title card (`Rokenbox v0.3 — Remote`) + landscape-oriented exploded stack orbit of all 12 parts.
1. **3.5–6.0 s** — `1/5  Bottom printed shell`: blue lower shell showing battery ribs and screw bosses.
2. **6.0–9.0 s** — `2/5  2xAA battery pack`: battery envelope drops into the retention ribs.
3. **9.0–13.0 s** — `3/5  Main PCB, radio module & switches`: PCB seats on bosses, followed by radio module and tactile switches.
4. **13.0–17.0 s** — `4/5  D-pad, slider & button caps`: red caps drop staggered onto their switches.
5. **17.0–24.0 s** — `5/5  Top printed shell`: yellow top shell lowers cleanly over the caps so all controls protrude through their cutouts (`PWR`, `CH`, `AUX`, `A`, `B` readable right-side up), followed by a closing hero orbit.

## Design Notes & Trade-offs

- **VTK 9.7 compatibility & fast startup**: uses selective `vtkmodules` imports (instead of `import vtk`) and `renderer.AddViewProp(...)` (since `AddActor2D` was removed in VTK 9.7).
- **Anti-aliasing & depth peeling**: uses FXAA (`UseFXAAOn()`, `SetMultiSamples(0)`) and dynamically enables depth peeling (`SetMaximumNumberOfPeels(4)`) only on frames containing translucent actors. On software OpenGL (Mesa `xvfb-run` or sandboxed macOS), this is ~10x faster than stacking 8x MSAA with always-on 8-peel depth peeling while preserving smooth edges and clean ghosted translucency.
- **Camera continuity**: all camera channels use monotone cubic Hermite interpolation (`MonotoneCubicTrack`) for C1-smooth motion with zero overshoot.

## Verification & Known Weaknesses

### Verified
- Rendered and visually inspected `1280x720` `--still` frames across every step of both `vehicle` (11 timestamps) and `remote` (7 timestamps), refining framing and entry offsets until zero clipping or HUD overlap occurred.
- Verified end-to-end MP4 encoding via both the raw RGB24 stdin pipe (`--clip remote --size 640x360 --fps 2`) and `--frames-dir` PNG sequence (`--clip vehicle --size 640x360 --fps 1`), checking `ffprobe` (`h264`, `yuv420p`, exact frame count & duration) and visually inspecting extracted frames from the encoded MP4s.
- Verified byte-for-byte determinism (`shasum` match on repeated renders), locked-file missing-part error reporting, and missing-`vtk` error reporting.

### Not verified / Known weaknesses
- **Full 30 fps 1280x720 renders were not run to completion here**: inside this sandbox, macOS OpenGL cannot connect to `WindowServer` and falls back to single-threaded `Apple Software Renderer` (~2–4 s/frame at 720p, ~10–12 s/frame when depth peeling is active). Running directly in a normal macOS terminal (Apple GPU) or on a Linux host under `xvfb-run` is recommended for the full 1800-frame / 720-frame renders.
- **Linux `xvfb-run` execution** was not tested on this macOS machine; the script uses standard `SetOffScreenRendering(1)` + `vtkRenderingOpenGL2` + `vtkRenderingFreeType` matching `vtkrender.py`.
- **Small embossed remote text** (`PWR`, `CH`, `AUX`, `A`, `B`) can shimmer slightly under FXAA at lower resolutions (`640x360`); it renders cleanly at `1280x720` and above.
- **No mechanical fasteners/axles** are drawn because the STL set in `parts/` contains only the chassis, printed parts, motors, gears, pulleys, belts, bearings, wheels, electronics envelopes, and remote shells/caps.
