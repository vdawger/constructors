import os
import sys
from typing import Callable, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
SC = os.path.dirname(HERE)
CAD = os.path.dirname(SC)
sys.path.insert(0, HERE)
sys.path.insert(0, CAD)

import addons  # noqa: E402
import asm  # noqa: E402
import combo  # noqa: E402
import fork  # noqa: E402
import grab  # noqa: E402
import params as P  # noqa: E402
import playground  # noqa: E402
import remote  # noqa: E402
import skate  # noqa: E402
from sc import Script  # noqa: E402

SCRIPTS = os.path.join(SC, "scripts")


def skateboard_script(sliders: bool = True, tracked: bool = False) -> Script:
    s = Script()
    skate.build(s, tracked)
    s.lift(P.V05_LIFT)
    s.finish()
    asm.skate_assembly(s, with_build_sliders=sliders)
    return s


EMIT = {"loader": addons.emit_loader, "dump": addons.emit_dump, "combo": combo.emit, "forklift": fork.emit, "grabber": grab.emit}
PREFIXES = {"loader": ("loader_",), "dump": ("dump_",), "combo": ("combo_",), "forklift": ("loader_", "fork_"), "grabber": ("loader_", "grab_")}
JOINTS = {"loader": asm.loader_joints, "dump": asm.dump_joints, "combo": asm.combo_joints, "forklift": asm.forklift_joints,
          "grabber": asm.grabber_joints}


def vehicle_script(which: str, tracked: bool = False, cargo: Optional[Callable[[Script], None]] = None) -> Script:
    addons.check_layout()
    combo.check_layout(set(skate.lego_holes()))
    fork.check_layout()
    grab.check_layout()
    s = Script()
    skate.build(s, tracked)
    EMIT[which](s)
    if cargo:
        cargo(s)
    s.lift(P.V05_LIFT)
    s.finish()
    asm.skate_assembly(s, with_build_sliders=False)
    asm.addon_components(s, PREFIXES[which])
    JOINTS[which](s)
    return s


def bridge_site_script() -> Script:
    s = vehicle_script("loader")
    s.finish(playground.bridge(s, "wood", 0.0, 25.0))
    return s


BUCKET_FLOOR_Z, BUCKET_BLOCK_X = 4.0, 106.5
BED_FLOOR_Z, BED_X0, BED_PITCH = 68.5, -51.8, 29.0
BLOCK_Y = 15.5


def blocks_script(which: str) -> Script:
    s = vehicle_script(which)
    b = playground.Builder(s, "wood", prefix="blk")
    if which == "loader":
        spots = [(BUCKET_BLOCK_X, y, BUCKET_FLOOR_Z) for y in (-BLOCK_Y, BLOCK_Y)]
    else:
        spots = [(BED_X0 + i * BED_PITCH, y, BED_FLOOR_Z) for i in range(4) for y in (-BLOCK_Y, BLOCK_Y)]
    out: List[str] = []
    for x, y, z in spots:
        out += b.block(x, y, z + playground.TAB_L)
    s.finish(out)
    return s


CRATE_X = P.V05_FORK_SHANK_X1 + 0.5 + playground.CRATE_HW
POCKET_LIFT_DEG = 29.0
POCKET_PYLON_X = 132.5


def forklift_crate_script() -> Script:
    s = vehicle_script("forklift")
    b = playground.Builder(s, "wood", prefix="cargo")
    out = b.crate(CRATE_X, 0.0, 0.0)
    off = playground.CRATE_IN - playground.BLOCK_HW - 0.4
    for x in (-off, off):
        for y in (-off, off):
            out += b.block(CRATE_X + x, y, playground.CRATE_WALL_Z + playground.TAB_L)
    s.finish(out)
    return s


def forklift_pylon_script() -> Script:
    s = vehicle_script("forklift")
    b = playground.Builder(s, "wood", prefix="cargo")
    out = b.foot(POCKET_PYLON_X, 0.0) + b.pylon(POCKET_PYLON_X, 0.0, playground.T)
    s.finish(out)
    s.cmd("joint.drive", joint="Forklift arm", value=POCKET_LIFT_DEG)
    return s


def grabber_pylon_script(carry: bool) -> Script:
    if not carry:
        s = vehicle_script("grabber")
        b = playground.Builder(s, "wood", prefix="cargo")
        s.finish(b.foot(grab.GRAB_X, 0.0) + b.pylon(grab.GRAB_X, 0.0, playground.T))
        return s
    h = grab.grip_h()

    def gripped(s: Script) -> None:
        b = playground.Builder(s, "wood", prefix="cargo")
        x = grab.ROD_X + P.PLY_T + 0.2 + playground.FOOT_HW
        z = h - grab.RISE - P.V05_LIFT
        s.groups["grab_carriage"] += b.foot(x, 0.0, z) + b.pylon(x, 0.0, z + playground.T)

    s = vehicle_script("grabber", cargo=gripped)
    s.cmd("joint.drive", joint="Grab rod", value=round(h - grab.RISE, 4))
    s.cmd("joint.drive", joint="Grabber arm", value=round(grab.TRAVEL, 4))
    return s


def site_script() -> Script:
    s = vehicle_script("loader")
    remote.add_to_site(s, {"pla": (-45.0, -135.0, 0.0), "wood": (95.0, -135.0, 0.0)})
    return s


def main(argv):
    os.makedirs(SCRIPTS, exist_ok=True)
    which = argv[1] if len(argv) > 1 else "skateboard"
    if which in ("skateboard", "all"):
        skateboard_script().dump(os.path.join(SCRIPTS, "skateboard.json"))
    if which in ("loader", "all"):
        vehicle_script("loader").dump(os.path.join(SCRIPTS, "vehicle_loader.json"))
    for name in ("dump", "combo", "forklift", "grabber"):
        if which in (name, "all"):
            vehicle_script(name).dump(os.path.join(SCRIPTS, f"vehicle_{name}.json"))


if __name__ == "__main__":
    main(sys.argv)
