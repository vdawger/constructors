# Rocking Rigs assembly guides

A live 3D assembly guide for the board, the skateboard (wheeled and tracked) and every add-on. Each step animates its parts into place over the parts already built. You can orbit and zoom the view, see the parts list for the step or the whole guide, and link to any step.

```bash
npm ci
npm run data
npm run dev
```

## Decisions

- **Vite, React and react-three-fiber, not Expo web.** The guide is a static three.js page served from the VPS. Expo web would add the React Native web layer and a bigger bundle for no gain here, and the marketing site in [`../site`](../site) already uses Vite with three.js. It uses three's own `OrbitControls` and `GLTFLoader` rather than drei, to keep dependencies down.
- **The CAD is the only source.** The step lists are `GUIDES` in [`cad/solidcraft/gen/asm.py`](../cad/solidcraft/gen/asm.py). The skateboard guide reuses `BUILD_ORDER`, the same list that drives the assembly video. [`cad/solidcraft/guide_export.py`](../cad/solidcraft/guide_export.py) builds each design with `make.py`, exports it to GLB with SolidCraft and writes the step JSON. To change a step, edit `asm.py` and run `npm run data`.
- **The exporter fails instead of guessing.** It stops when a selector matches no body, when a body is placed twice, when a complete guide leaves a body out, or when a part in a `proven` guide can't reach its place without passing through one already fitted ([`gen/paths.py`](../cad/solidcraft/gen/paths.py)).
- **Sub-assemblies are shown alone.** Parts that a later step carries onto the vehicle are built in their own steps, and the vehicle is hidden until then.
- **Generated content is not committed.** `npm run data` writes to `public/guides/`, which is gitignored. A full export takes about 3 minutes on an idle MacBook and much longer when the machine is busy.
- **Visual first.** Each step shows an approach arrow in 3D, icons for the action (snap, peg, glue, screw, slide) and one short caption. The parts list uses colour swatches and material icons.

## Use

- Deep links: `#/loader/3` opens step 3 of the loader, and `#/loader/3@0.5` stops halfway through that step's motion. The link button copies the current step's link.
- `#/loader/x` is the exploded view: every piece of the add-on pulled apart, with a slider for how far. `#/loader/x@0.5` stops halfway.
- Keys: ← → or Space to step, R to replay, X for the exploded view, B for the parts list, Esc to deselect, ? for help.
- Click a part to see its name, material and the steps it appears in. Each row in the parts list can be shown, made see-through or hidden.

## Checks

`npm run ci` runs format, lint, typecheck, build, the fixture and the headless smoke check. The smoke check serves `dist/` and drives headless Chrome through every step of every guide. It fails on page errors, a missing caption, an empty 3D view or an empty parts list. It always runs a synthetic fixture. When `public/guides/` has generated content, it runs that too. GitHub Actions ([`.github/workflows/assembly.yml`](../.github/workflows/assembly.yml)) calls the same script. GitHub has no SolidCraft CLI, so it checks only the fixture.

Set `SHOTS=<folder>` to save screenshots, and `CHROME_PATH` to use a Chrome binary other than the installed Google Chrome.

## Deploy (for the Grok bot)

1. On the MacBook: `cd assembly && npm ci && npm run data && npm run ci`. `npm run data` needs `solidcraft-cli` (the path is in [`cad/solidcraft/gen/scx.py`](../cad/solidcraft/gen/scx.py)) and the repo's `.venv`.
2. `npm run build` writes a static site to `assembly/dist/`: `index.html`, `assets/` and `guides/` (the GLB models and step JSON, about 20 MB).
3. Copy `dist/` to the VPS as a plain static site, in its own directory with its own nginx `server` or `location`. It needs no backend, and all paths are relative, so it also works under a subpath.
4. Server config:
   - Serve `.glb` as `model/gltf-binary` and turn on gzip for `.json` and `.js`.
   - Long-cache `assets/*`, which have hashed names. Use `Cache-Control: no-cache` for `index.html` and `guides/*`, because `guides/` keeps its file names across regenerations.
   - The 3D models also carry a version in their URL. After regenerating the guides, change the one value in [`site/src/assetVersion.ts`](../site/src/assetVersion.ts) before building. It is shared with the marketing site, so one change makes every browser fetch new models on both.
   - No rewrites are needed: routing uses the URL hash.
