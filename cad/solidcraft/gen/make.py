import math
import os
import sys
from typing import Callable, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
SC = os.path.dirname(HERE)
CAD = os.path.dirname(SC)
sys.path.insert(0, HERE)
sys.path.insert(0, CAD)

import addons  # noqa: E402
import asm  # noqa: E402
import combo  # noqa: E402
import dump  # noqa: E402
import fork  # noqa: E402
import grab  # noqa: E402
import kin  # noqa: E402
import params as P  # noqa: E402
import playground  # noqa: E402
import remote  # noqa: E402
import skate  # noqa: E402
import tipper  # noqa: E402
from sc import Script  # noqa: E402

SCRIPTS = os.path.join(SC, "scripts")


def skateboard_script(sliders: bool = True, tracked: bool = False, awd: bool = False) -> Script:
    skate.check_hitch(playground.SLOPE)
    skate.check_ui()
    skate.check_cells()
    skate.check_latch()
    skate.check_dock()
    skate.check_clutch()
    skate.check_antenna()
    s = Script()
    skate.check_grousers()
    skate.build(s, tracked, awd)
    s.lift(P.V05_TRACK_LIFT if tracked else P.V05_LIFT)
    s.finish()
    asm.skate_assembly(s, with_build_sliders=sliders)
    return s


EMIT = {"loader": addons.emit_loader, "dump": dump.emit, "combo": combo.emit, "forklift": fork.emit, "grabber": grab.emit}
PREFIXES = {"loader": ("loader_",), "dump": ("dump_",), "combo": ("combo_",), "forklift": ("fork_",), "grabber": ("fork_", "grab_")}
JOINTS = {"loader": asm.loader_joints, "dump": asm.dump_joints, "combo": asm.combo_joints, "forklift": asm.forklift_joints,
          "grabber": asm.grabber_joints}


def vehicle_script(which: str, tracked: bool = False, cargo: Optional[Callable[[Script], None]] = None) -> Script:
    addons.check_layout()
    dump.check_layout()
    combo.check_layout()
    fork.check_layout()
    grab.check_layout()
    playground.check_print_fit()
    skate.check_hitch(playground.SLOPE)
    skate.check_ui()
    skate.check_cells()
    skate.check_latch()
    skate.check_dock()
    skate.check_clutch()
    s = Script()
    skate.build(s, tracked)
    EMIT[which](s)
    if cargo:
        cargo(s)
    s.lift(P.V05_TRACK_LIFT if tracked else P.V05_LIFT)
    s.finish()
    asm.skate_assembly(s, with_build_sliders=False)
    asm.addon_components(s, PREFIXES[which])
    JOINTS[which](s)
    return s


def bridge_site_script() -> Script:
    s = vehicle_script("loader")
    s.finish(playground.bridge(s, "wood", 0.0, 25.0))
    return s


BUCKET_FLOOR_Z, BUCKET_BLOCK_X = 4.0, 111.0
BED_FLOOR_Z = round(tipper.FLOOR_Z1 + P.V05_LIFT, 1) + 0.1
BED_X0, BED_PITCH = tipper.BED_X0 + playground.BLOCK_HW + 0.3, 29.0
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


CRATE_X = fork.SHANK_X1 + 0.5 + playground.CRATE_HW
POCKET_PYLON_X = fork.SHANK_X1 + 3.5 + playground.SHORT_HW
POCKET_TINE_Z = playground.T + playground.LEVEL - playground.T - playground.POCKET_V - P.V05_FORK_TINE_T / 2
PLATFORM_EDGE_X = fork.SHANK_X1 + 0.5
PLATFORM_TOP = playground.LEVEL + playground.T
PLATFORM_TINE_GAP = 2.0


def tine_lift(world_z: float) -> float:
    return world_z - (fork.BZ0 + P.V05_LIFT)


def drive_joints(s: Script, values: Dict[str, float]) -> None:
    for joint, value in values.items():
        s.cmd("joint.drive", joint=joint, value=value)


def lift_forks(s: Script, lift: float) -> None:
    drive_joints(s, fork.lift_drives(lift))


def crate_cargo(b: "playground.Builder", z: float) -> List[str]:
    out = b.crate(CRATE_X, 0.0, z)
    off = playground.CRATE_IN - playground.BLOCK_HW - 0.4
    for x in (-off, off):
        for y in (-off, off):
            out += b.block(CRATE_X + x, y, z + playground.CRATE_WALL_Z + playground.TAB_L)
    return out


def forklift_crate_script() -> Script:
    s = vehicle_script("forklift")
    b = playground.Builder(s, "wood", prefix="cargo")
    s.finish(crate_cargo(b, 0.0))
    return s


def platform_place_lift() -> float:
    return tine_lift(PLATFORM_TOP + PLATFORM_TINE_GAP)


def forklift_platform_script() -> Script:
    s = vehicle_script("forklift")
    b = playground.Builder(s, "wood", prefix="cargo")
    xc = PLATFORM_EDGE_X + playground.DECK_L / 2
    out = b.deck(xc, 0.0, PLATFORM_TOP)
    g = playground.GRID
    for x in (PLATFORM_EDGE_X + g / 2, PLATFORM_EDGE_X + playground.DECK_L - g / 2):
        for dy in (-g / 2, g / 2):
            out += b.foot(x, dy)
        out += b.portal(x, 0.0, "y", playground.T)
    out += crate_cargo(b, PLATFORM_TOP)
    s.finish(out)
    lift_forks(s, platform_place_lift())
    return s


def forklift_pylon_script(fence: bool = False) -> Script:
    s = vehicle_script("forklift")
    b = playground.Builder(s, "wood", prefix="cargo")
    if fence:
        y = playground.GRID / 2
        out = b.foot(POCKET_PYLON_X, y) + b.foot(POCKET_PYLON_X, -y) + b.blade("pg_long_1", POCKET_PYLON_X, 0.0, "y", playground.T)
    else:
        out = b.foot(POCKET_PYLON_X, 0.0) + b.pylon(POCKET_PYLON_X, 0.0, playground.T)
    s.finish(out)
    lift_forks(s, tine_lift(POCKET_TINE_Z))
    return s


def grabber_script(kind: str, carry: bool) -> Script:
    xc, ob = grab.obstacle(kind)
    a = grab.grip_angle(ob)
    dz = -grab.grip_drop(a) if carry else 0.0

    def place(s: Script, z: float) -> List[str]:
        b = playground.Builder(s, "wood", prefix="cargo")
        if kind == "pylon":
            return b.foot(xc, 0.0, z) + b.pylon(xc, 0.0, z + playground.T)
        return b.block(xc, 0.0, z + playground.TAB_L)

    def cargo(s: Script) -> None:
        out = place(s, dz - P.V05_LIFT)
        s.groups.pop("playground")
        s.groups[grab.HEAD] += out

    if not carry:
        s = vehicle_script("grabber")
        s.finish(place(s, 0.0))
        return s
    s = vehicle_script("grabber", cargo=cargo)
    claw = round(math.degrees(a - grab.open_a()), 4)
    drive_joints(s, {**grab.head_drives(grab.CARRY), "Claw left": claw, "Claw right": -claw})
    return s


PAIR_GAP = 0.5


def loader_dump_script(dump_boxes, bed_x: float, front_x: float, sweep: bool = True) -> Script:
    s = vehicle_script("loader")
    half = max(hi[1] for _, hi in dump_boxes)
    x0 = front_x + PAIR_GAP
    names: List[str] = []
    for i, (lo, hi) in enumerate(dump_boxes):
        n = f"dump_ghost_{i}"
        s.box(n, x0 + half - hi[1], lo[0] - bed_x, lo[2], x0 + half - lo[1] + (2 * half if sweep else 0.0), hi[0] - bed_x, hi[2], color="#9a9a9a")
        names.append(n)
    s.cmd("component.create", name="dump_ghost", parent="root", activate=False)
    s.cmd("component.move_bodies", bodies=names, component="dump_ghost")
    s.cmd("occurrence.ground", occurrence="dump_ghost:1", grounded=True)
    travel = math.degrees(kin.TRAVEL)
    s.cmd("motion.study", name="Dump", steps=24, keys=[{"joint": "Loader arm", "points": [[0, round(travel * P.V05_LOADER_CARRY_FRAC, 4)], [24, round(travel, 4)]]}])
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
