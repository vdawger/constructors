# Opening video (Blender)

The marketing site opens with this film. It is rendered headless in Blender 5.3 from the real SolidCraft parts, so every vehicle moves about its CAD pivots and its joints follow the CAD motion studies.

## Rebuild

```bash
python3 video/blender/render.py
```

The stages run in this order: `cad` (SolidCraft `designs` stage, then `cad_export.py`), `sheet` (EEVEE keyframe contact sheet), `final_portrait` (Cycles 1080×1920 MP4 with the soundtrack, about 6 h on an M4 Max), `loop` (web hero loop and poster), `clean` (deletes `cache/`). Name stages to run only some of them, for example `render.py cad animatic`. `animatic` is a fast EEVEE pass for checking timing; `animatic_portrait` is its portrait twin, and `final` is the landscape film. Portrait has its own framing per shot (`PORTRAIT` in `scene.py`): closer and looking down more, so the vehicles fill the tall frame.

Every stage renders PNG frames into `out/<name>_frames/` and only then encodes them, and the frames stay. A run skips frames that already exist, so a stopped render resumes where it left off. After a scene change, re-render only the frames it touches and re-encode:

```bash
python3 video/blender/render.py final_portrait --redo 1055-1116,1151-1315
```

`--redo main` renders every frame again. Stale frames are never detected automatically: after a change, either name the frames it affects or redo all of them.

Outputs land in `out/` (gitignored): `rockingrigs_intro_portrait.mp4`, `constructors_loop.mp4` / `.webm` (a seamless ping-pong drift for the hero), `constructors_poster.jpg`. After using the outputs, delete the frame folders and the SolidCraft outputs (`bash cad/solidcraft/clean.sh`).

## Build-idea stills

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b -P video/blender/dioramas.py -- --scene spiral
```

Scenes: `spiral`, `layers`, `bunks`, `lotr`, `kitchen`. Each writes `out/dioramas/<scene>.png` (Cycles, 1080p, about 20 s). Add `--engine EEVEE --samples 16 --pct 50` for a quick layout check. They need only `cache/kit.glb` and the vehicle GLBs from the `cad` stage.

A scene is a list of grid cells in `dioramas.py`: platforms (`deck`) and ramps (`ramp`/`run`) at whole levels. `diorama_kit.Grid` adds what holds them up the way the kit does: feet, pylons at the platform's corner nodes, and an extra platform every two levels, because a pylon is at most two levels tall and pylons only stand on platforms. A ramp can't sit above another ramp in the same cell, since its pylons would have to stand on a slope. `Grid.validate` prints a `WARN` for every ramp end that doesn't meet a surface at its height. `Grid.battlements` lines a platform's edge nodes with long blades (fences) alternating with two-level pylons (parapets), leaving gate cells open where a ramp arrives.

## Rocking Rigs shorts

```bash
python3 video/blender/render.py shorts_preview --only kitchen
python3 video/blender/render.py shorts --samples 48
```

Five 15 s portrait (1080×1920) shorts, one per build-idea scene: `layers`, `spiral`, `bunks`, `lotr`, `kitchen`. Each one opens on a remote picking a channel, follows that vehicle, cuts to a second remote and the vehicle it works with, then pulls out wide with every vehicle moving, and ends on the Rocking Rigs card (`endcard.py`). `shorts_preview` is a quick EEVEE pass that writes `out/rockingrigs_<name>_preview.mp4`. `shorts` renders in Cycles (about 8 s a frame, 313 frames a short) and writes `out/rockingrigs_<name>.mp4`.

Frames are kept in `out/short_<name>_frames/`, and a rerun renders only missing frames. To redo part of a short after a change, pass `--redo 120-200`.

Each short starts on a different vehicle, and its choreography, camera moves, tagline and music offset all live in its function in `shorts.py`. The music offset puts a remote-press sound from the opening soundtrack right on the first tap, so every short uses a different part of the track. Vehicles drive at no more than 85 mm/s on average (about 130 mm/s at the peak of the ease) and turn at no more than 80°/s, close to the real car's 12–16 cm/s. Faster driving looked unsafe, so a short shows a shorter drive instead. `Rig.move` and `Rig.turn` raise an error naming the longest allowed distance or the shortest allowed time. The combo can't hand blocks on, since they can't leave its bed, so in the kitchen it scoops its own pile while the forklift carries the crate past.

## How it is built

- `cad_export.py` runs in the repo `.venv`. It exports every vehicle, the remote, the construction site and the cargo as GLB. It also drives each add-on's joints through a SolidCraft motion study and saves each moving part's pose per step. The site and cargo are made from the `playground.Builder` pieces (platforms, ramps, portals, pylons, blocks, crate). The grabber study clamps the claws at the angle where they meet the pylon, as `grab.grip_angle` computes it.
- `render.py` gives Blender its own user folder in `cache/`. The scene resets Blender to factory settings, which would otherwise unload the libraries of the user's installed add-ons.
- `scene.py` runs inside Blender. It builds the room and the floor-to-table climb, rigs each vehicle from the exported poses, drives it over the ramps and the site (height and pitch come from the ramp geometry), and cuts between shots with timeline markers.
- `physics.py` runs the loose blocks as Bullet rigid bodies against the real vehicle meshes, which move as kinematic colliders. It simulates in a copy of the scene scaled ×10 with gravity scaled to match, because Bullet is unstable at 16 mm. The result is cached in `cache/phys_<hash>.npy`; the hash covers every input, so any change to choreography or settings re-simulates.
- The remote's CH button steps the channel in Gray code (`docs/architecture.md`). Its three channel LEDs match the selected vehicle's rear light pipes, and a green ring lights up under that vehicle.

## Decisions

- Blocks are never scripted along a path. They are pushed, scooped, poured and tipped by the vehicle geometry under gravity, so how many land where comes from the simulation. Only the crate and the pylon are carried rigidly, lifting once the tines or claws reach them.
- Each scoop gets an invisible, slippery lip under its floor edge in the simulation only, standing in for the sharpened edge a real bucket has. It tucks away as the scoop lifts, or blocks would slide along it and miss the truck.
- The opening starts with a bare controllable base. The dump body is lowered onto it, slides back under the hooks and gets its lock pin, as in the assembly guide, to show every vehicle is a top on the same base. The dump truck keeps channel 1 and is selected twice.
- The climb from the floor to the table uses only kit pieces: eight standard ramps, two corner platforms and an entry platform, held up by feet, pylons, portals and platform tiers, with book stacks under the tall towers. `cad_export.py` exports one of each piece and `scene.py` places copies. The table top sits exactly eight levels (320 mm) above the rug so the last ramp meets the site flush.
- The blocks travel the whole way: the loader scoops them from a floor heap into the dump truck, the truck climbs to the table and tips them onto the yard, and the garbage truck scoops those same blocks.
- The loader carries level, stops short of the truck, rises so the bucket clears the bed wall, creeps in until the tracks touch, then lifts fully. It reverses out of the heap on a wide arc because a tighter turn throws the heaped blocks out of its shallow bucket.
- Bullet multiplies the two friction values. The loader's bucket tips only 24°, so its friction has to be low enough for blocks to slide out. The dump truck's bed is open at the back and the ramps are 24° steep, so its friction has to be at the high end for plywood (about 0.6 against a block) or the load slides out on the climb.
- The garbage truck's one drive lifts the scoop in one direction and tips the bed in the other, so its motion runs from scoop up, through rest, to bed tipped, and the scoop always comes down before the bed tips.
- The level-1 tile under the upper ramp is exported but not rendered (`collider_only`). The ramp's low landing sits in the same plane, and rendering both made the surface flicker. The tile stays in the export because the physics hash covers the site mesh, and removing it would re-simulate and move every block away from the approved run.
- Cycles at 48 samples with OpenImageDenoise. EEVEE is only for the sheet and animatic.
