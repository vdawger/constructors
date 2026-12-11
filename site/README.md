# Rocking Rigs site

Marketing site: Vite, TypeScript and three.js. The 3D models are the real CAD, not stand-ins.

```bash
npm ci
npm run dev
```

```bash
npm run ci
```

## Where the models come from

- `npm run models` ([`scripts/models.ts`](scripts/models.ts)) exports each SolidCraft design to GLB, bakes the design's motion studies (the add-on actions and the skateboard build order) into glTF animations, tags every body as plywood, printed, PCB or bought, and compresses the result with meshopt. It also renders the poster images and copies the laser sheet.
- `npm run media` ([`scripts/media.ts`](scripts/media.ts)) copies the hero loop, poster, and skateboard assembly video from `../video/` into `public/media/` with `rigmote_*` filenames. Run it on a fresh clone after rendering videos to populate `public/media/`.
- It needs `solidcraft-cli` and the designs from `python3 cad/solidcraft/build.py designs laser`. It fails and names the fix when either is missing.
- Everything they write goes to `public/models/` and `public/media/`, which are gitignored. `npm run dev` and `npm run build` run both first and skip files that are already up to date.
- Because it needs the SolidCraft CLI, `npm run ci` runs on the MacBook. A GitHub Actions run would need the CLI and the designs first.

## Swapping in videos

- Hero: `HERO_VIDEO` in [`src/config.ts`](src/config.ts) points at `/media/rigmote_loop.mp4`, copied from `video/blender/out/constructors_loop.mp4` by `npm run media` (along with `rigmote_poster.jpg`). If the file is missing or fails to load, the hero falls back to the live 3D scene; set `HERO_VIDEO` to `null` to always use the scene.
- Build video: `BUILD_VIDEO` in [`src/config.ts`](src/config.ts) points at `/media/rigmote_build.mp4`, copied from `video/constructors_v05_1_skateboard_assembly.mp4` by `npm run media`. Set it to `null` to show the placeholder next to the 3D build animation.

## Not wired yet

- The marketplace is a teaser. The notify form validates the email and tells the visitor sign-ups are not open; it sends nothing anywhere.
- Nothing is deployed.
