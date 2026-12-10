# Opening video (Blender)

The marketing site opens with this film. It is rendered headless in Blender 5.3 from the real SolidCraft parts, so every vehicle moves about its CAD pivots and its joints follow the CAD motion studies.

## Rebuild

```bash
python3 video/blender/render.py
```

The stages run in this order: `cad` (SolidCraft `designs` stage, then `cad_export.py`), `sheet` (EEVEE keyframe contact sheet), `final` (Cycles 1080p MP4, about 3 h on an M4 Max), `loop` (web hero loop and poster), `clean` (deletes `cache/`). Name stages to run only some of them, for example `render.py cad animatic`. `animatic` is a fast EEVEE pass for checking timing.

Outputs land in `out/` (gitignored): `constructors_opening.mp4`, `constructors_loop.mp4` / `.webm` (a seamless ping-pong drift for the hero), `constructors_poster.jpg`. Frames are deleted once each MP4 is encoded. After using the outputs, delete the SolidCraft outputs too with `bash cad/solidcraft/clean.sh`.

## How it is built

- `cad_export.py` runs in the repo `.venv`. It exports every vehicle, the remote, the construction site and the cargo as GLB. It also drives each add-on's joints through a SolidCraft motion study and saves each moving part's pose per step. The site and cargo are made from the `playground.Builder` pieces (platforms, ramps, portals, pylons, blocks, crate). The grabber study clamps the claws at the angle where they meet the pylon, as `grab.grip_angle` computes it.
- `scene.py` runs inside Blender. It builds the room, rigs each vehicle from the exported poses, drives it over the site (height and pitch come from the ramp geometry), hands the cargo between vehicles and the table, and cuts between shots with timeline markers.
- The remote's CH button steps the channel in Gray code (`docs/architecture.md`). Its three channel LEDs match the selected vehicle's rear light pipes, and a green ring lights up under that vehicle.

## Decisions

- The cargo follows the parts it rests on: blocks ride the loader bucket, the dump and garbage-truck beds, and the crate on the tines. When a bed tips, the blocks slide out and drop under gravity. The crate and the pylon lift only once the tines or the claws reach them.
- Tracks are not animated; only the sprockets turn.
- Cycles at 48 samples with OpenImageDenoise. EEVEE is only for the sheet and animatic.
