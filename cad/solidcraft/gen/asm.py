import math
from typing import Dict, List, Tuple

import addons as A
import linkage as L
import params as P
from sc import Script, r6

Y = (0, 1, 0)
NY = (0, -1, 0)


def skate_group(name: str) -> str:
    side = "left" if name.endswith("left") else ("right" if name.endswith("right") else "")
    wood = ("base_plate", "deck", "lower_wall_left", "lower_wall_right", "upper_wall_left", "upper_wall_right",
            "end_wall_front", "end_wall_rear", "bulkhead_front")
    if name in wood:
        return name
    if name.startswith(("drive_pod_", "n20_", "pinion10_")):
        return "drive_" + side
    if name.startswith(("gear20_", "belt_spine_", "front_bearing_block_")):
        return "spine_" + side
    if name.startswith(("pulley_", "axle_", "belt_", "tensioner_arm_", "bearing623_")):
        return "belt_" + side
    if name.startswith(("wheel_hub_", "wheel_")):
        return "wheels_" + side
    if name.startswith(("flange_nut_plate_", "deck_corner_")):
        return "fixings"
    if name.startswith(("pcb", "standoff_", "jst_port_")):
        return "electronics"
    if name.startswith(("led_", "light_pipe_", "ch_button", "ch_plunger", "power_switch", "switch_knob")):
        return "side_controls"
    if name.startswith(("battery_cradle", "door_latch_block", "cell_")):
        return "battery"
    if name.startswith("door_screw"):
        return "door_screw"
    if name.startswith("battery_door"):
        return "battery_door"
    return "misc"


BUILD_ORDER: List[Tuple[str, Tuple[float, float, float], float]] = [
    ("lower_wall_left", (0, 1, 0), 60), ("lower_wall_right", (0, -1, 0), 60), ("bulkhead_front", (0, 0, -1), 50),
    ("end_wall_front", (1, 0, 0), 60), ("end_wall_rear", (-1, 0, 0), 60),
    ("drive_left", (0, 0, -1), 60), ("drive_right", (0, 0, -1), 60),
    ("spine_left", (0, 1, 0), 60), ("spine_right", (0, -1, 0), 60),
    ("belt_left", (0, 1, 0), 70), ("belt_right", (0, -1, 0), 70),
    ("wheels_left", (0, 1, 0), 70), ("wheels_right", (0, -1, 0), 70),
    ("upper_wall_left", (0, 1, 0), 60), ("upper_wall_right", (0, -1, 0), 60),
    ("fixings", (0, 0, 1), 70), ("electronics", (0, 0, 1), 70), ("side_controls", (0, 1, 0), 40),
    ("battery", (0, 0, -1), 70), ("deck", (0, 0, 1), 60),
]
STEPS_PER_PART = 8


def make_components(s: Script, groups: Dict[str, List[str]]) -> None:
    for comp, bodies in groups.items():
        s.cmd("component.create", name=comp, parent="root", activate=False)
        s.cmd("component.move_bodies", bodies=bodies, component=comp)


def skate_groups(bodies: List[str]) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for b in bodies:
        out.setdefault(skate_group(b), []).append(b)
    return out


def skate_assembly(s: Script, with_build_sliders: bool = True) -> None:
    groups = skate_groups([b for b in s.bodies if not b.startswith(("loader_", "dump_"))])
    make_components(s, groups)
    s.cmd("occurrence.ground", occurrence="base_plate:1", grounded=True)
    org = [18.0, 0, r6(P.DOOR_Z[0])]
    s.cmd("joint.create", type="planar", name="Battery door", flip=True,
          limits=[[-P.DOOR_SLIDE_BACK - 1, 0.5], [-0.5, P.DOOR_DROP + 40], [-0.1, 0.1]],
          a={"occurrence": "base_plate:1", "point": org, "z": [0, 1, 0], "x": [1, 0, 0]},
          b={"occurrence": "battery_door:1", "point": org, "z": [0, 1, 0], "x": [1, 0, 0]}, quiet=True)
    sp = [r6(P.DOOR_SCREW[0]), r6(P.DOOR_SCREW[1]), r6(P.DOOR_Z[0])]
    s.cmd("joint.create", type="slider", name="Door screw", flip=True, limits=[[0, P.DOOR_SCREW_OUT + 40]],
          a={"occurrence": "base_plate:1", "point": sp, "z": [0, 0, -1]},
          b={"occurrence": "door_screw:1", "point": sp, "z": [0, 0, -1]}, quiet=True)
    if with_build_sliders:
        for comp, d, _ in BUILD_ORDER:
            s.cmd("joint.create", type="slider", name=f"in {comp}", flip=True, limits=[[0, 200]],
                  a={"occurrence": "base_plate:1", "point": [0, 0, 0], "z": list(d)},
                  b={"occurrence": f"{comp}:1", "point": [0, 0, 0], "z": list(d)}, quiet=True)
    else:
        for comp in groups:
            if comp not in ("base_plate", "battery_door", "door_screw"):
                s.cmd("joint.as_built", type="rigid", a="base_plate", b=comp, name=f"fix {comp}")


def build_study(s: Script, name: str = "Build skateboard") -> int:
    keys = []
    n = len(BUILD_ORDER)
    total = (n + 3) * STEPS_PER_PART
    for i, (comp, _, dist) in enumerate(BUILD_ORDER):
        t0 = i * STEPS_PER_PART
        t1 = t0 + STEPS_PER_PART
        keys.append({"joint": f"in {comp}", "points": [[0, dist], [t0, dist], [t1, 0], [total, 0]]})
    tdoor = n * STEPS_PER_PART
    sb, dr = -P.DOOR_SLIDE_BACK, P.DOOR_DROP + 30
    keys.append({"joint": "Battery door", "index": 0, "points": [[0, sb], [tdoor + STEPS_PER_PART, sb], [tdoor + 2 * STEPS_PER_PART, 0], [total, 0]]})
    keys.append({"joint": "Battery door", "index": 1, "points": [[0, dr], [tdoor, dr], [tdoor + STEPS_PER_PART, 0], [total, 0]]})
    so = P.DOOR_SCREW_OUT + 30
    keys.append({"joint": "Door screw", "points": [[0, so], [tdoor + 2 * STEPS_PER_PART, so], [tdoor + 3 * STEPS_PER_PART, 0], [total, 0]]})
    s.cmd("motion.study", name=name, steps=total, keys=keys)
    return total


def loader_components(s: Script) -> None:
    groups = {k: v for k, v in s.groups.items() if k.startswith("loader_")}
    make_components(s, groups)


def loader_joints(s: Script, attach: str = "base_plate") -> None:
    def pin(name, a, b, pt, limits=None):
        p = dict(type="revolute", name=name, flip=True,
                 a={"occurrence": f"{a}:1", "point": [r6(pt[0]), 0, r6(pt[1])], "z": list(NY)},
                 b={"occurrence": f"{b}:1", "point": [r6(pt[0]), 0, r6(pt[1])], "z": list(NY)}, quiet=True)
        if limits:
            p["limits"] = limits
        s.cmd("joint.create", **p)
    s.cmd("joint.create", type="slider", name="Loader attach", flip=True, limits=[[0, 200]],
          a={"occurrence": f"{attach}:1", "point": [r6(P.END_X1), 0, 30.0], "z": [1, 0, 0]},
          b={"occurrence": "loader_frame:1", "point": [r6(P.END_X1), 0, 30.0], "z": [1, 0, 0]}, quiet=True)
    travel = math.degrees(L.ALPHA_UP - L.ALPHA_DOWN)
    pin("Loader arm", "loader_frame", "loader_rotor", P.LOADER_O1, [[0, r6(travel)]])
    pin("Bucket pivot", "loader_rotor", "loader_bucket", P.LOADER_P_DOWN)
    pin("Level link root", "loader_frame", "loader_level_links", P.LOADER_O2)
    pin("Level link tip", "loader_level_links", "loader_bucket", P.LOADER_Q_DOWN)
    c = (L.loader_pose(0.0).carriage_x, P.ACT_PIN_Z)
    stroke = abs(L.loader_pose(1.0).carriage_x - c[0])
    s.cmd("joint.create", type="slider", name="Loader carriage", flip=True, limits=[[-1.0, r6(stroke + 1.0)]],
          a={"occurrence": "loader_frame:1", "point": [r6(c[0]), 0, r6(P.ACT_Z)], "z": [-1, 0, 0]},
          b={"occurrence": "loader_carriage:1", "point": [r6(c[0]), 0, r6(P.ACT_Z)], "z": [-1, 0, 0]}, quiet=True)
    pin("Loader link root", "loader_carriage", "loader_act_links", c)
    pin("Loader link tip", "loader_act_links", "loader_rotor", L.loader_pose(0.0).horn)


def dump_components(s: Script) -> None:
    groups = {k: v for k, v in s.groups.items() if k.startswith("dump_")}
    make_components(s, groups)


def dump_joints(s: Script, attach: str = "base_plate") -> None:
    def pin(name, a, b, pt, limits=None):
        p = dict(type="revolute", name=name, flip=True,
                 a={"occurrence": f"{a}:1", "point": [r6(pt[0]), 0, r6(pt[1])], "z": list(NY)},
                 b={"occurrence": f"{b}:1", "point": [r6(pt[0]), 0, r6(pt[1])], "z": list(NY)}, quiet=True)
        if limits:
            p["limits"] = limits
        s.cmd("joint.create", **p)
    s.cmd("joint.create", type="slider", name="Dump attach", flip=True, limits=[[0, 200]],
          a={"occurrence": f"{attach}:1", "point": [0, 0, 60.0], "z": [0, 0, 1]},
          b={"occurrence": "dump_frame:1", "point": [0, 0, 60.0], "z": [0, 0, 1]}, quiet=True)
    pin("Bed hinge", "dump_frame", "dump_bed", P.DUMP_H, [[0, P.DUMP_BETA_UP_DEG]])
    c = (L.dump_pose(0.0).carriage_x, P.ACT_PIN_Z)
    stroke = abs(L.dump_pose(1.0).carriage_x - c[0])
    s.cmd("joint.create", type="slider", name="Dump carriage", flip=True, limits=[[-1.0, r6(stroke + 1.0)]],
          a={"occurrence": "dump_frame:1", "point": [r6(c[0]), 0, r6(P.ACT_Z)], "z": [1, 0, 0]},
          b={"occurrence": "dump_carriage:1", "point": [r6(c[0]), 0, r6(P.ACT_Z)], "z": [1, 0, 0]}, quiet=True)
    pin("Dump link root", "dump_carriage", "dump_act_links", c)
    pin("Dump link tip", "dump_act_links", "dump_bed", L.dump_pose(0.0).b)
    tg = A.TG_PIVOT
    pin("Tailgate pivot", "dump_bed", "dump_tailgate", tg, [[-90, 90]])
    s.cmd("joint.motion_link", a="Bed hinge", b="Tailgate pivot", ratio=-1, quiet=True)
