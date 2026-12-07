# CAD

Parametric sources and 3D-printed parts for Constructors.

Recovered here:

- `params.py` — v0.3 design parameters (mm), including the SendCutSend 5052 bend table, drivetrain, belt link, and deck. Copied from the assembly-video bundle. `make_video.py` in `../video/` has its own copy so that script stays self-contained.

Missing (these lived on the frozen bot box at `/workspace/rokenbox` and were not on this Mac):

- Generator scripts such as `chassis.py` (referenced by `params.py`)
- Other scripted CAD for pods, pulleys, tensioner, deck, and remote shell
- Exportable source models beyond the assembly-coordinate STLs in `../video/parts/`

The mechanical default is moving from a bent aluminum tray to laser-cut 3 mm birch plywood; see `../docs/architecture.md` and `../laser/`. Printed parts remain for motor mounts, GT2 pulleys, the belt tensioner, and wheel hubs.
