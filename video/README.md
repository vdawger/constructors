# Assembly video

Seeded from `~/code/rokenbox-video` on this Mac (the `.venv` was not copied).

- `BRIEF.md` — original Neon brief for the v0.3 aluminum-chassis assembly animation
- `NOTES.md` — how to run the renderer and known gaps
- `make_video.py`, `vtkrender.py`, `params.py` — renderer and parameters
- `parts/` — STLs in assembly coordinates from the v0.3 model

v0.5 assembly videos rendered from SolidCraft: `constructors_v05_assembly.mp4` (all chapters) and the six chapter clips `constructors_v05_1_skateboard_assembly.mp4`, `_2_front_loader.mp4`, `_3_dump_bed.mp4`, `_4_garbage_truck.mp4`, `_5_forklift.mp4`, `_6_tracked_loader.mp4`. How they were made: `../docs/v0.4.1-wood.md` (method) and `../docs/v0.5.md` (content); the v0.4.1 clips are in git history; rebuild with `cad/solidcraft/build.py video`.

The older `make_video.py` animation still shows the bent aluminum skateboard. The laser-cut wood frame and the loader and dump add-ons are now modeled in `../cad/` (v0.4), and the animation has not been updated to match. Playground videos: `constructors_playground_connections.mp4` (pylon, portal, platform and ramp, one join at a time) and `constructors_playground_plateau_build.mp4` (the plateau scene, step by step); rebuild them alone with `cad/solidcraft/build.py video_playground`.

Do not commit frame directories or other rendered MP4s; only the seven `constructors_v05_*.mp4` files and the two `constructors_playground_*.mp4` files are tracked (see the root `.gitignore`).
