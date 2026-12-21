import math
from typing import Dict, List, Tuple

import addons as A
import combo as K
import fork as F
import grab as G
import kin
import params as P
from sc import Script, r6

Y = (0, 1, 0)
NY = (0, -1, 0)


BUILD_ORDER: List[Tuple[str, Tuple[float, float, float], float, str]] = [
    ("pcb_parts", (0, 0, 1), 50, "The PCB is the floor: switch, button, LEDs and cell clips come soldered on"),
    ("aux_drive", (0, 0, 1), 60, "PTO motor, with its clutch gear already glued on, drops into its cradle; the gear passes through the PCB slot and the cradle pegs into the PCB"),
    ("drive_left", (0, 0, 1), 60, "Left drive motor and clip peg into the PCB"),
    ("drive_right", (0, 0, 1), 60, "Right drive motor and clip"),
    ("axle_blocks_left", (0, 0, 1), 50, "Front axle blocks peg in"),
    ("axle_blocks_right", (0, 0, 1), 50, "Front axle blocks peg in"),
    ("end_wall_front", (1, 0, 0), 60, "End walls: the PCB tabs lock into their slots"),
    ("end_wall_rear", (-1, 0, 0), 60, "Rear wall: the finger opening lines up with the switch, button and LEDs"),
    ("side_wall_left", (0, 1, 0), 60, "Side walls close the box"),
    ("side_wall_right", (0, -1, 0), 60, "Side walls close the box"),
    ("hubs_left", (0, 1, 0), 60, "Drive hub goes through the wall onto the motor shaft (glued)"),
    ("hubs_right", (0, -1, 0), 60, "Drive hub goes through the wall onto the motor shaft (glued)"),
    ("front_axle_left", (0, 1, 0), 60, "Front axles slide through the wall into their blocks"),
    ("front_axle_right", (0, -1, 0), 60, "Front axles slide through the wall into their blocks"),
    ("wheels_left", (0, 1, 0), 70, "TPU wheels snap onto the hex ends"),
    ("wheels_right", (0, -1, 0), 70, "TPU wheels snap onto the hex ends"),
    ("battery", (0, 0, 1), 60, "Three AAA cells press into the clips"),
    ("deck", (0, 0, 1), 60, "The deck tabs in on top; an add-on drops on over it"),
]
STEPS_PER_PART = 8
GROUND = "pcb"
ADDON_PREFIXES = ("loader_", "dump_", "combo_", "fork_", "grab_")


def make_components(s: Script, groups: Dict[str, List[str]]) -> None:
    for comp, bodies in groups.items():
        s.cmd("component.create", name=comp, parent="root", activate=False)
        s.cmd("component.move_bodies", bodies=bodies, component=comp)


def skate_groups(s: Script) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    grouped = set()
    for g, bodies in s.groups.items():
        if g.startswith(ADDON_PREFIXES):
            continue
        out[g] = list(bodies)
        grouped.update(bodies)
    for b in s.bodies:
        if b not in grouped and not b.startswith(ADDON_PREFIXES):
            out[b] = [b]
    return {k: out[k] for k in sorted(out, key=lambda k: k != GROUND)}


def skate_assembly(s: Script, with_build_sliders: bool = True) -> None:
    groups = skate_groups(s)
    make_components(s, groups)
    s.cmd("occurrence.ground", occurrence=f"{GROUND}:1", grounded=True)
    if with_build_sliders:
        for comp, d, _, _ in BUILD_ORDER:
            s.cmd("joint.create", type="slider", name=f"in {comp}", flip=True, limits=[[0, 200]],
                  a={"occurrence": f"{GROUND}:1", "point": [0, 0, 0], "z": list(d)},
                  b={"occurrence": f"{comp}:1", "point": [0, 0, 0], "z": list(d)}, quiet=True)
    else:
        for comp in groups:
            if comp != GROUND:
                s.cmd("joint.as_built", type="rigid", a=GROUND, b=comp, name=f"fix {comp}")


def build_study(s: Script, name: str = "Build skateboard") -> int:
    keys = []
    n = len(BUILD_ORDER)
    total = (n + 1) * STEPS_PER_PART
    for i, (comp, _, dist, _) in enumerate(BUILD_ORDER):
        t0 = i * STEPS_PER_PART
        t1 = t0 + STEPS_PER_PART
        keys.append({"joint": f"in {comp}", "points": [[0, dist], [t0, dist], [t1, 0], [total, 0]]})
    s.cmd("motion.study", name=name, steps=total, keys=keys)
    return total


def addon_components(s: Script, prefixes: Tuple[str, ...]) -> None:
    groups = {k: v for k, v in s.groups.items() if k.startswith(prefixes)}
    make_components(s, groups)


def _pin(s: Script, name: str, a: str, b: str, pt, limits=None) -> None:
    p = dict(type="revolute", name=name, flip=True,
             a={"occurrence": f"{a}:1", "point": [r6(pt[0]), 0, r6(pt[1])], "z": list(NY)},
             b={"occurrence": f"{b}:1", "point": [r6(pt[0]), 0, r6(pt[1])], "z": list(NY)}, quiet=True)
    if limits:
        p["limits"] = limits
    s.cmd("joint.create", **p)


def _x_slider(s: Script, name: str, a: str, b: str, x: float, stroke: float) -> None:
    s.cmd("joint.create", type="slider", name=name, flip=True, limits=[[-1.0, r6(stroke + 1.0)]],
          a={"occurrence": f"{a}:1", "point": [r6(x), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]},
          b={"occurrence": f"{b}:1", "point": [r6(x), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]}, quiet=True)


def _attach(s: Script, name: str, frame: str, attach: str) -> None:
    s.cmd("joint.create", type="slider", name=name, flip=True, limits=[[0, 200]],
          a={"occurrence": f"{attach}:1", "point": [0, 0, 60.0], "z": [0, 0, 1]},
          b={"occurrence": f"{frame}:1", "point": [0, 0, 60.0], "z": [0, 0, 1]}, quiet=True)


def loader_joints(s: Script, attach: str = GROUND) -> None:
    def pin(name, a, b, pt, limits=None):
        _pin(s, name, a, b, pt, limits)
    _attach(s, "Loader attach", "loader_frame", attach)
    pin("Loader arm", "loader_frame", "loader_rotor", kin.O1, [[0, r6(math.degrees(kin.TRAVEL))]])
    pin("Bucket pivot", "loader_rotor", "loader_bucket", P.LOADER_P_DOWN)
    pin("Level link root", "loader_frame", "loader_level_links", kin.O2)
    pin("Level link tip", "loader_level_links", "loader_bucket", kin.Q0)
    _loader_drive(s)


def _loader_drive(s: Script) -> None:
    def pin(name, a, b, pt, limits=None):
        _pin(s, name, a, b, pt, limits)
    c = (kin.loader_pose(0.0).carriage_x, kin.LD_ZP)
    stroke = abs(kin.loader_pose(1.0).carriage_x - c[0])
    s.cmd("joint.create", type="slider", name="Loader carriage", flip=True, limits=[[-1.0, r6(stroke + 1.0)]],
          a={"occurrence": "loader_frame:1", "point": [r6(c[0]), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]},
          b={"occurrence": "loader_carriage:1", "point": [r6(c[0]), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]}, quiet=True)
    pin("Loader link root", "loader_carriage", "loader_act_links", c)
    pin("Loader link tip", "loader_act_links", "loader_rotor", kin.loader_pose(0.0).horn)


def dump_joints(s: Script, attach: str = GROUND) -> None:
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
    pin("Bed hinge", "dump_frame", "dump_bed", kin.DUMP_H, [[0, P.DUMP_BETA_UP_DEG]])
    c = (kin.dump_pose(0.0).carriage_x, kin.ZP)
    stroke = abs(kin.dump_pose(1.0).carriage_x - c[0])
    s.cmd("joint.create", type="slider", name="Dump carriage", flip=True, limits=[[-1.0, r6(stroke + 1.0)]],
          a={"occurrence": "dump_frame:1", "point": [r6(c[0]), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]},
          b={"occurrence": "dump_carriage:1", "point": [r6(c[0]), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]}, quiet=True)
    pin("Dump link root", "dump_carriage", "dump_act_links", c)
    pin("Dump link tip", "dump_act_links", "dump_bed", kin.dump_pose(0.0).b)
    tg = A.TG_PIVOT
    pin("Tailgate pivot", "dump_bed", "dump_tailgate", tg, [[-90, 90]])
    s.cmd("joint.motion_link", a="Bed hinge", b="Tailgate pivot", ratio=-1, quiet=True)


def screw_lift_joints(s: Script, attach: str, attach_name: str, carriage: str, lift: str) -> None:
    _attach(s, attach_name, F.FRAME, attach)
    p = [r6(F.SX), 0, r6(F.CAR_Z0)]
    s.cmd("joint.create", type="slider", name=lift, flip=True, limits=[[-0.5, r6(F.LIFT_MAX + 0.5)]],
          a={"occurrence": f"{F.FRAME}:1", "point": p, "z": [0, 0, 1]},
          b={"occurrence": f"{carriage}:1", "point": p, "z": [0, 0, 1]}, quiet=True)


def forklift_joints(s: Script, attach: str = GROUND) -> None:
    screw_lift_joints(s, attach, "Forklift attach", F.CARRIAGE, "Fork lift")


def grabber_joints(s: Script, attach: str = GROUND) -> None:
    screw_lift_joints(s, attach, "Grabber attach", G.CARRIAGE, G.LIFT_JOINT)
    x, z = G.WEDGE_X, G.pre(G.GUIDE_Z)
    s.cmd("joint.create", type="slider", name="Grab rod", flip=True, limits=[[r6(-G.RISE - 0.5), 0.5]],
          a={"occurrence": "grab_carriage:1", "point": [r6(x), 0, r6(z)], "z": [0, 0, 1]},
          b={"occurrence": "grab_rod:1", "point": [r6(x), 0, r6(z)], "z": [0, 0, 1]}, quiet=True)
    span = r6(G.OPEN_DEG + 1.0)
    for sg, tag in ((1, "left"), (-1, "right")):
        pt = [r6(G.PIVOT[0]), r6(sg * G.PIVOT[1]), r6(G.pre(G.CLAW_Z))]
        s.cmd("joint.create", type="revolute", name=f"Claw {tag}", flip=True, limits=[[-span, 1.0] if sg > 0 else [-1.0, span]],
              a={"occurrence": "grab_carriage:1", "point": pt, "z": [0, 0, 1]},
              b={"occurrence": f"grab_claw_{tag}:1", "point": pt, "z": [0, 0, 1]}, quiet=True)


def combo_joints(s: Script, attach: str = GROUND) -> None:
    _attach(s, "Combo attach", "combo_frame", attach)
    _pin(s, "Scoop pivot", "combo_frame", "combo_scoop", K.O, [[0, r6(P.V05_COMBO_SCOOP_DEG)]])
    _pin(s, "Bed hinge", "combo_frame", "combo_bed", K.H, [[0, 60]])
    _pin(s, "Bed link pivot", "combo_rear_carriage", "combo_bed_links", K.LINK_C0, [[-120, 120]])
    _x_slider(s, "Front carriage", "combo_frame", "combo_front_carriage", K.FRONT0, K.STROKE)
    _x_slider(s, "Rear carriage", "combo_frame", "combo_rear_carriage", K.REAR0, K.STROKE)
