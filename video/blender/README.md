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
- `scene.py` runs inside Blender. It builds the room and a floor-to-table ramp, rigs each vehicle from the exported poses, drives it over the ramps and the site (height and pitch come from the ramp geometry), and cuts between shots with timeline markers.
- `physics.py` runs the loose blocks as Bullet rigid bodies against the real vehicle meshes, which move as kinematic colliders. It simulates in a copy of the scene scaled ×10 with gravity scaled to match, because Bullet is unstable at 16 mm. The result is cached in `cache/phys_<hash>.npy`; the hash covers every input, so any change to choreography or settings re-simulates.
- The remote's CH button steps the channel in Gray code (`docs/architecture.md`). Its three channel LEDs match the selected vehicle's rear light pipes, and a green ring lights up under that vehicle.

## Decisions

- Blocks are never scripted along a path. They are pushed, scooped, poured and tipped by the vehicle geometry under gravity, so how many land where comes from the simulation. Only the crate and the pylon are carried rigidly, lifting once the tines or claws reach them.
- Each scoop gets an invisible 20 mm cutting lip under its floor edge in the simulation only, standing in for the sharpened edge a real bucket has.
- The opening starts with a bare skateboard that gets the dump body lowered onto it, to show every vehicle is a top on the same chassis. The dump truck keeps channel 1 and is selected twice.
- The table is a low 315 mm coffee table. A plywood ramp climbs to it from the floor in three legs on two book-stack landings, so the vehicles work their way up from the floor to the site.
- The loader can't reach over the dump bed on level ground: its bucket's underside tops out at about 60 mm, below the 99 mm bed walls. It dumps from the first landing into the truck parked below.
- The garbage truck scoops and pours into its own bed but does not tip in the film. The CAD scoop's chute ends on top of the bed's front wall, and the 16.6 mm gap under the tailgate rod is lower than a 17.5 mm block, so blocks can't leave the bed. Its scoop surface uses 0.2 friction so the blocks slide over the wall.
- Tracks are not animated; only the sprockets turn.
- Cycles at 48 samples with OpenImageDenoise. EEVEE is only for the sheet and animatic.
