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


BUILD_ORDER: List[Tuple[str, Tuple[float, float, float], float]] = [
    ("pcb_parts", (0, 0, 1), 50), ("drive_left", (0, 0, 1), 60), ("drive_right", (0, 0, 1), 60), ("aux_drive", (0, 0, 1), 60),
    ("axles_left", (0, 0, 1), 60), ("axles_right", (0, 0, 1), 60), ("pto", (0, 0, 1), 60), ("controls", (0, 0, 1), 40),
    ("end_wall_front", (1, 0, 0), 60), ("end_wall_rear", (-1, 0, 0), 60),
    ("side_wall_left", (0, 1, 0), 60), ("side_wall_right", (0, -1, 0), 60),
    ("belt_left", (0, 1, 0), 70), ("belt_right", (0, -1, 0), 70),
    ("wheels_left", (0, 1, 0), 70), ("wheels_right", (0, -1, 0), 70),
    ("fixings", (0, 0, 1), 70), ("battery", (0, 0, 1), 60), ("deck", (0, 0, 1), 60), ("hitch", (-1, 0, 0), 50),
]
STEPS_PER_PART = 8
GROUND = "pcb"
HATCH = "hatch"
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
    hp = [r6(0.5 * sum(P.V05_HATCH_X)), 0, r6(P.V05_DECK_Z0)]
    s.cmd("joint.create", type="slider", name="Battery hatch", flip=True, limits=[[0, P.V05_HATCH_LIFT + 160]],
          a={"occurrence": f"{GROUND}:1", "point": hp, "z": [0, 0, 1]},
          b={"occurrence": f"{HATCH}:1", "point": hp, "z": [0, 0, 1]}, quiet=True)
    if with_build_sliders:
        for comp, d, _ in BUILD_ORDER:
            s.cmd("joint.create", type="slider", name=f"in {comp}", flip=True, limits=[[0, 200]],
                  a={"occurrence": f"{GROUND}:1", "point": [0, 0, 0], "z": list(d)},
                  b={"occurrence": f"{comp}:1", "point": [0, 0, 0], "z": list(d)}, quiet=True)
    else:
        for comp in groups:
            if comp not in (GROUND, HATCH):
                s.cmd("joint.as_built", type="rigid", a=GROUND, b=comp, name=f"fix {comp}")


def build_study(s: Script, name: str = "Build skateboard") -> int:
    keys = []
    n = len(BUILD_ORDER)
    total = (n + 2) * STEPS_PER_PART
    for i, (comp, _, dist) in enumerate(BUILD_ORDER):
        t0 = i * STEPS_PER_PART
        t1 = t0 + STEPS_PER_PART
        keys.append({"joint": f"in {comp}", "points": [[0, dist], [t0, dist], [t1, 0], [total, 0]]})
    th = n * STEPS_PER_PART
    lift = P.V05_HATCH_LIFT + 30
    keys.append({"joint": "Battery hatch", "points": [[0, lift], [th, lift], [th + STEPS_PER_PART, 0], [total, 0]]})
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


def loader_joints(s: Script, attach: str = GROUND, tool: str = "loader_bucket", level: str = "loader_level_links",
                  q=kin.Q0, arm: str = "Loader arm", attach_name: str = "Loader attach") -> None:
    def pin(name, a, b, pt, limits=None):
        _pin(s, name, a, b, pt, limits)
    _attach(s, attach_name, "loader_frame", attach)
    pin(arm, "loader_frame", "loader_rotor", kin.O1, [[0, r6(math.degrees(kin.TRAVEL))]])
    pin("Bucket pivot", "loader_rotor", tool, P.LOADER_P_DOWN)
    pin("Level link root", "loader_frame", level, kin.O2)
    pin("Level link tip", level, tool, q)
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


def forklift_joints(s: Script, attach: str = GROUND) -> None:
    _attach(s, "Forklift attach", "loader_frame", attach)
    _pin(s, "Forklift arm", "loader_frame", "loader_rotor", kin.O1, [[0, r6(math.degrees(kin.TRAVEL))]])
    _pin(s, "Fork pin", "loader_rotor", "fork_p_pin", F.P0)
    p0 = [r6(F.P0[0]), 0, r6(F.P0[1])]
    s.cmd("joint.create", type="slider", name="Fork slot", flip=True, limits=[[r6(F.SLOT_X[0] - F.P0[0]), r6(F.SLOT_X[1] - F.P0[0])]],
          a={"occurrence": "fork_carriage:1", "point": p0, "z": [1, 0, 0]},
          b={"occurrence": "fork_p_pin:1", "point": p0, "z": [1, 0, 0]}, quiet=True)
    g0 = [r6(F.MX), 0, r6(F.GZ[0])]
    s.cmd("joint.create", type="slider", name="Fork lift", flip=True, limits=[[-0.5, r6(F.LIFT_MAX + 0.5)]],
          a={"occurrence": "loader_frame:1", "point": g0, "z": [0, 0, 1]},
          b={"occurrence": "fork_carriage:1", "point": g0, "z": [0, 0, 1]}, quiet=True)
    _loader_drive(s)


def grabber_joints(s: Script, attach: str = GROUND) -> None:
    loader_joints(s, attach, "grab_carriage", "grab_level_links", G.Q0, "Grabber arm", "Grabber attach")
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
    _pin(s, "Tailgate pivot", "combo_bed", "combo_tailgate", K.TG, [[-90, 90]])
    s.cmd("joint.motion_link", a="Bed hinge", b="Tailgate pivot", ratio=-1, quiet=True)
