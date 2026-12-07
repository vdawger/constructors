# Task (agent: antigravity / Neon): author an assembly animation for the Rokenbox v0.3 RC vehicle

Will (owner) asked: "have claude or neon generate the manufacture or assembly video from parts/components." You are the author.
Work ONLY inside this folder (not a git repo; touch nothing else on this machine). No git, no network uploads, no orders.

## Deliverable
`make_video.py` — one self-contained, deterministic script (Python 3, only `vtk` + `numpy` + stdlib; call `ffmpeg` via subprocess) that
loads the STLs in `parts/` and renders an assembly video:
- `python3 make_video.py --clip vehicle --out vehicle_assembly.mp4 [--size 1280x720] [--fps 30] [--frames-dir frames]`
- `--clip remote` for an optional second clip (remote controller, see below)
- `--still T` writes a single PNG at time T seconds (for previewing) and exits
- vehicle clip: 45-90 s, remote clip: 15-30 s. Default 1280x720, H.264 yuv420p, via ffmpeg reading PNG frames from a pipe or frames dir.
- Must work headless: use VTK offscreen rendering (`SetOffScreenRendering(1)`); the script must not require a display (it will be run under `xvfb-run` on Linux, and may be run directly on macOS). If `vtk` is missing, say so clearly; you may create a venv inside this folder and `pip install vtk numpy` to test, but also keep the script pure vtk+numpy.
- Lock the file list: if a part file is missing, fail with a clear error.
- Also write `NOTES.md`: how to run, the step list, anything you couldn't verify.

## Geometry facts (all mm; STL files are ALREADY in assembly coordinates)
Every STL in `parts/` is positioned in the final assembled pose: x = forward, y = left(+)/right(-), z = up, ground = z 0. Do NOT re-position parts;
animate by translating each actor from an exploded offset back to (0,0,0). `vtkrender.py` shows how the original static renders load/colour them (reuse its lighting/material approach). `params.py` has the design parameters (comments explain parts).
Vehicle parts (see bboxes with vtk if needed):
- `chassis_formed.stl` bent 5052 aluminium tray (SendCutSend) — silver
- `drive_pod_left/right.stl`, `front_bearing_block_left/right.stl`, `belt_tensioner_arm_left/right.stl` — printed grey
- `_ref_n20_1/-1.stl` N20 gearmotors (red), `_ref_pinion_1/-1.stl` 10T pinion (yellow), `_ref_gear_1/-1.stl` 20T gear (yellow)
- `_ref_pulley_{1,-1}_{-32.0,48.0}.stl` four GT2 20T pulleys (yellow; x=-32 rear driven axle, x=48 front idler axle)
- `_ref_belt_1/-1.stl` GT2 belts (black), `_ref_bearing623_1/-1.stl` tensioner bearings (grey)
- `_ref_wheel_{1,-1}_{-32.0,48.0}.stl` four LEGO 56145 wheels (black), outboard
- `_ref_pcb.stl` PCB (green, on standoffs, over the rear half of the top plate), `_ref_battery.stl` 4xAA holder (dark blue-grey, front half of top plate)
- `deck_14x9.stl` printed LEGO-stud deck (yellow) – the last piece, drops on from above
(the suffix 1 = +y/left side, -1 = -y/right side)
Remote parts: `remote_shell_bottom.stl`, `remote_shell_top.stl` (z 17..30 above the bottom shell), `_rref_battery.stl` (2xAA), `_rref_pcb.stl`, `_rref_module.stl`, `_rref_switches.stl`, `_rcap_*.stl` button caps (red).

## Suggested vehicle step order (adjust if the geometry says otherwise; keep it logical)
0. Title card "Rokenbox v0.3 – assembly" + parts exploded overview slow orbit
1. Aluminium chassis tray (flip/rotate to show underside is OK)
2. Drive pods + N20 motors + 10T pinions
3. 20T gears on the rear axle line mesh with the pinions
4. Front bearing blocks
5. GT2 pulleys (rear + front), then the belts, then the tensioner arms + 623 bearings
6. Four wheels slide on from the sides
7. PCB onto standoffs, then the 4xAA battery holder on the top plate
8. Deck drops on from above; final slow orbit of the finished vehicle
Each step: parts fly in from an exploded offset (smooth ease-in-out, staggered), assembled parts stay in place, new parts highlighted (e.g. a bright tint that fades to normal colour when placed). Camera moves smoothly between steps (azimuth/elevation/zoom) so the newly-placed parts are visible (e.g. underside views for motors/gears/belts). Optional: the already-assembled parts go slightly transparent while a hidden detail is being shown.
Captions: short on-screen text per step ("1/8  Bent aluminium chassis", "2/8  Motor pods + N20 motors + pinions" ...), bottom-left, readable on the gradient background, with a progress bar. Use vtkTextActor (or draw text with PIL if available but do not require it).
Styling: light gradient background as in vtkrender.py, soft lighting, anti-aliasing (SetMultiSamples(8) or FXAA), smooth shading with feature-angle normals.
Be careful with: deck overlapping chassis (deck bbox is z 10..54 because it has a skirt), the gear/pinion pair meshing positions, parts hidden inside others; ensure each step's camera shows what is added.

## Verification you should do if you can run it
Render `--still` frames at a few times and look at them (or check non-empty/non-blank by pixel statistics). If you cannot run python/shell in this mode, say so in your final answer; we will run it elsewhere. Keep the script small and readable.

Final answer: list files created, how to run, and known weaknesses.
