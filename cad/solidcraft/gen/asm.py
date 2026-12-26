import math
from typing import Dict, List, NamedTuple, Tuple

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
    ("deck", (0, 0, 1), 60, "The deck goes down over the four side hooks and tabs in; add-ons slide under the hooks"),
]
STEPS_PER_PART = 8
GROUND = "pcb"
ADDON_PREFIXES = ("loader_", "dump_", "combo_", "fork_", "grab_")

Vec3 = Tuple[float, float, float]
UP = (0.0, 0.0, 1.0)
BELOW = (0.0, 0.0, -1.0)
LEFT = (0.0, 1.0, 0.0)
RIGHT = (0.0, -1.0, 0.0)
FRONT = (1.0, 0.0, 0.0)
REAR = (-1.0, 0.0, 0.0)
CLUTCH_IN = (-float(P.V05_AUX_DIR), 0.0, 0.0)
SHAFT_IN = (float(P.V05_AUX_DIR), 0.0, 0.0)


class GuideStep(NamedTuple):
    parts: Tuple[str, ...]
    approach: Vec3
    dist: float
    caption: str
    carry: Tuple[str, ...] = ()
    hold: Tuple[str, ...] = ()
    fan: float = 0.0
    mirror: bool = False
    on_car: bool = False

    def offset(self, body: str, stage: int) -> Vec3:
        reach = self.dist + stage * self.fan
        x, y, z = (v * reach for v in self.approach)
        return (x, -y if self.mirror and "_right" in body else y, z)


class Guide(NamedTuple):
    title: str
    kind: str
    design: str
    steps: List[GuideStep]
    base: Tuple[str, ...] = ()
    complete: bool = True
    proven: bool = False
    lock_pin: str = ""


def _from_build_order(order) -> List[GuideStep]:
    return [GuideStep((comp,), tuple(float(v) for v in d), float(dist), text) for comp, d, dist, text in order]


SKATE_BASE = (GROUND,) + tuple(comp for comp, _, _, _ in BUILD_ORDER)

PCB_STEPS = [
    GuideStep(("pcb", "pcb_parts/pcb_ic_", "pcb_parts/pcb_radio"), UP, 0.0, "The board is the floor: radio module, motor drivers and capacitors come soldered on"),
    GuideStep(("pcb_parts/pogo_",), UP, 25.0, "Pogo contacts, two per motor, come placed: the motor lugs rest on them, so no motor solder"),
    GuideStep(("pcb_parts/power_switch", "pcb_parts/ch_button", "pcb_parts/led_"), UP, 25.0, "Rear edge: power switch, CH button, power and channel LEDs"),
    GuideStep(("pcb_parts/cell_clip_",), UP, 25.0, "Cell clips for three AAA cells"),
    GuideStep(("drive_left",), UP, 50.0, "Left drive motor: lugs on the pogos, the clip snaps through the PCB slots"),
    GuideStep(("drive_right",), UP, 50.0, "Right drive motor and clip snap in the same way"),
    GuideStep(("aux_drive/aux_motor_cradle",), UP, 50.0, "Aux motor cradle pegs into the PCB"),
    GuideStep(("aux_drive/pto_clutch_hub",), CLUTCH_IN, 25.0, "Clutch hub: three spring arms with a bump each"),
    GuideStep(("aux_drive/pto_gear30",), CLUTCH_IN, 25.0, "30T gear ring drops over the hub, grooves toward the arms"),
    GuideStep(("aux_drive/pto_clutch_cap",), CLUTCH_IN, 20.0, "Cap pushes onto the hub's thin end; glue it, keep glue off the ring"),
    GuideStep(("aux_drive/n20_aux",), SHAFT_IN, 30.0, "Glue the hub onto the aux motor's D shaft"),
    GuideStep((), UP, 60.0, "Motor and gear drop into the cradle together; the gear passes down through the PCB slot",
              ("aux_drive/n20_aux", "aux_drive/pto_clutch_hub", "aux_drive/pto_gear30", "aux_drive/pto_clutch_cap")),
]

TRACK_STEPS = [
    GuideStep(("track_left",), LEFT, 60.0, "TPU band slips over the left wheels: the tread lugs are the sprocket teeth"),
    GuideStep(("track_right",), RIGHT, 60.0, "TPU band slips over the right wheels"),
]


def _tracked_order() -> List[GuideStep]:
    steps = _from_build_order(BUILD_ORDER)
    i = next(k for k, st in enumerate(steps) if st.parts == ("wheels_right",)) + 1
    return steps[:i] + TRACK_STEPS + steps[i:]


def _actuator(group: str, pre: str, extra: Tuple[str, ...] = ()) -> GuideStep:
    sel = tuple(f"{group}/{pre}act_{p}" for p in ("gear", "bearing", "screw", "tail")) + extra
    return GuideStep(sel, UP, 45.0, "Actuator: the 13T gear meshes the PTO gear and turns the M3 lead screw in its 623 bearing")


def _cover(group: str, pre: str) -> GuideStep:
    return GuideStep((f"{group}/{pre}act_cover",), UP, 35.0, "Actuator cover clips over the screw")


LD_SADDLE = ("loader_frame/loader_saddle",)
LD_SPINDLE = ("loader_frame/loader_act_screw", "loader_frame/loader_act_bearing", "loader_frame/loader_act_gear")
LD_FRAME = ("loader_frame/loader_brace", "loader_frame/loader_tower_")
LD_DRIVE = LD_SPINDLE + ("loader_carriage", "loader_frame/loader_act_housing")
LD_SCOOP = ("loader_bucket/loader_bucket_",)
LD_ALL = LD_SADDLE + LD_DRIVE + LD_FRAME + LD_SCOOP + (
    "loader_rotor", "loader_level_links", "loader_frame/loader_snap_", "loader_bucket/loader_snap_", "loader_frame/loader_body_side_",
    "loader_frame/loader_hood_", "loader_frame/loader_cab_roof", "loader_frame/loader_beacon")

LOADER_STEPS = [
    GuideStep(("loader_frame/loader_act_bearing", "loader_frame/loader_act_gear13", "loader_frame/loader_act_gear_nut"), FRONT, 65.0,
              "On the M3 screw: bearing, gear, nut. Tighten the nut into the gear's pocket", hold=LD_SPINDLE[:1], fan=14.0),
    GuideStep(("loader_carriage/loader_act_carriage_nut",), BELOW, 25.0, "Push an M3 nut up into the carriage", hold=("loader_carriage/loader_act_carriage",)),
    GuideStep((), FRONT, 70.0, "Thread the carriage on until it meets the gear, then back off until its open side faces down", ("loader_carriage",)),
    GuideStep(("loader_frame/loader_act_housing",), UP, 45.0, "Press the housing down over the spindle until the bearing snaps in"),
    GuideStep((), UP, 60.0, "Glue the drive's four feet to the saddle, its two pegs in their holes and the gear over the long slot", LD_DRIVE, hold=LD_SADDLE),
    GuideStep(LD_FRAME[1:], LEFT, 40.0, "Glue a tower onto each end of the brace, lettering to the front", hold=LD_FRAME[:1], mirror=True),
    GuideStep(("loader_rotor/loader_arm_",), LEFT, 50.0, "Work at a table edge so the arms can hang. Put a lower arm on each drive peg, short leg to the back", mirror=True),
    GuideStep((), UP, 80.0, "Lower the frame over the arms and glue its tabs into the saddle", LD_FRAME),
    GuideStep(("loader_frame/loader_snap_apex_",), LEFT, 35.0, "Line up the holes and push a snap pin through each tower and arm", mirror=True),
    GuideStep(("loader_frame/loader_body_side_", "loader_frame/loader_hood_rear"), UP, 60.0, "Glue the two body sides and the hood grille into the saddle, behind the brace"),
    GuideStep(("loader_frame/loader_hood_roof", "loader_frame/loader_cab_roof", "loader_frame/loader_beacon"), UP, 40.0, "Glue on both roofs, then the beacon", fan=15.0),
    GuideStep(("loader_bucket/loader_bucket_side_",), LEFT, 30.0, "Scoop: glue the sides onto the floor and back",
              hold=("loader_bucket/loader_bucket_floor", "loader_bucket/loader_bucket_back"), mirror=True),
    GuideStep(("loader_bucket/loader_bucket_ear_",), REAR, 35.0, "Glue the two ears through the back"),
    GuideStep((), FRONT, 70.0, "Slide the scoop in: its ears go outside the arms", LD_SCOOP),
    GuideStep(("loader_bucket/loader_snap_scoop_",), LEFT, 35.0, "Push a snap pin through each ear and arm", mirror=True),
    GuideStep(("loader_level_links/loader_level_link_", "loader_bucket/loader_snap_level_", "loader_frame/loader_snap_upper_"), LEFT, 25.0,
              "Upper arms go on the outside: one snap pin at each end", fan=15.0, mirror=True),
    GuideStep((), UP, 70.0, "Set the loader flat on the deck, a little forward, so the four hooks come up through its notches", LD_ALL),
    GuideStep((), FRONT, P.V05_DOCK_SLIDE, "Slide it back until it stops under the hooks. If the gears meet tooth to tooth, tap an arm button", LD_ALL, on_car=True),
    GuideStep(("loader_frame/loader_lock_pin",), UP, 40.0, "Push the lock pin through both holes at the back. Pull it out to take the loader off"),
]

DUMP_STEPS = [
    GuideStep(("dump_frame/dump_strip", "dump_frame/dump_rail_", "dump_frame/dump_front_plate", "dump_frame/dump_rear_plate",
               "dump_frame/dump_peg_"), UP, 60.0, "Frame drops onto the deck; the pegs locate it"),
    _actuator("dump_frame", "dump_"),
    GuideStep(("dump_carriage",), UP, 40.0, "Carriage threads onto the lead screw"),
    _cover("dump_frame", "dump_"),
    GuideStep(("dump_frame/dump_deck", "dump_frame/dump_cab_", "dump_frame/dump_beacon", "dump_frame/dump_exhaust"), UP, 60.0, "Cab tabs on at the front"),
    GuideStep(("dump_bed", "dump_frame/dump_hinge_"), UP, 60.0, "Bed hinges on the rod at the back, a lock nut on each end"),
    GuideStep(("dump_act_links",), UP, 50.0, "Lift links join the carriage to the bed lugs"),
    GuideStep(("dump_tailgate",), REAR, 50.0, "Tailgate rod clips into the bed"),
]

COMBO_STEPS = [
    GuideStep(("combo_frame/combo_saddle", "combo_frame/combo_rail_", "combo_frame/combo_rear_plate", "combo_frame/combo_peg_"), UP, 60.0,
              "Frame drops onto the deck; the pegs locate it"),
    _actuator("combo_frame", "combo_"),
    GuideStep(("combo_front_carriage", "combo_rear_carriage"), UP, 40.0, "Front and rear carriages thread onto the one screw"),
    _cover("combo_frame", "combo_"),
    GuideStep(("combo_frame/combo_cab_", "combo_frame/combo_beacon"), UP, 60.0, "Cab tabs on"),
    GuideStep(("combo_scoop", "combo_frame/combo_scoop_pivot_"), FRONT, 60.0, "Scoop pivots on M3 screws; its drive pins sit in the front carriage cams"),
    GuideStep(("combo_bed", "combo_frame/combo_hinge_"), UP, 60.0, "Bed hinges on the rod at the back"),
    GuideStep(("combo_bed_links",), UP, 50.0, "Bed links join the rear carriage to the bed"),
]

FORK_FRAME_STEPS = [
    GuideStep(("fork_frame/fork_saddle", "fork_frame/fork_mount_plate", "fork_frame/fork_peg_"), UP, 60.0, "Saddle drops onto the deck; the pegs locate it"),
    GuideStep(("fork_frame/fork_act_gear", "fork_frame/fork_act_bearing", "fork_frame/fork_act_screw", "fork_frame/fork_pinion",
               "fork_frame/fork_gearbox"), UP, 45.0, "Gearbox: the 13T gear meshes the PTO and turns the 16T pinion"),
    GuideStep(("fork_frame/fork_crown", "fork_frame/fork_screw_m3", "fork_frame/fork_top_bushing", "fork_frame/fork_mast_"), UP, 60.0,
              "Crown gear on the upright M3 screw, between the masts"),
]

FORK_BODY_STEPS = [
    GuideStep(("fork_frame/fork_act_cover",), UP, 35.0, "Gearbox cover clips on"),
    GuideStep(("fork_frame/fork_body_", "fork_frame/fork_hood_", "fork_frame/fork_cab_", "fork_frame/fork_exhaust",
               "fork_frame/fork_beacon"), UP, 60.0, "Body, hood and cab tab together on top"),
]

FORKLIFT_STEPS = FORK_FRAME_STEPS + [
    GuideStep(("fork_carriage",), FRONT, 50.0, "Carriage nut threads onto the screw; the forks bolt to its back plate"),
] + FORK_BODY_STEPS

GRABBER_STEPS = FORK_FRAME_STEPS + [
    GuideStep(("grab_carriage/fork_", "grab_carriage/grab_back", "grab_carriage/grab_top", "grab_carriage/grab_guide"), FRONT, 50.0,
              "Claw head: the carriage nut threads onto the screw"),
    GuideStep(("grab_rod",), UP, 40.0, "Wedge rod drops into the guide"),
    GuideStep(("grab_claw_left", "grab_carriage/grab_pivot_left_", "grab_carriage/grab_spacer_left", "grab_carriage/grab_anchor_left"), LEFT, 40.0,
              "Left claw pivots on an M3 screw; a band to the anchor pulls it shut"),
    GuideStep(("grab_claw_right", "grab_carriage/grab_pivot_right_", "grab_carriage/grab_spacer_right", "grab_carriage/grab_anchor_right"), RIGHT, 40.0,
              "Right claw the same way"),
] + FORK_BODY_STEPS

GUIDES: Dict[str, Guide] = {
    "pcb": Guide("PCB and motors", "board", "skateboard", PCB_STEPS, complete=False),
    "skateboard": Guide("Skateboard", "chassis", "skateboard", _from_build_order(BUILD_ORDER), (GROUND,)),
    "tracked": Guide("Tracked skateboard", "chassis", "skateboard_tracked", _tracked_order(), (GROUND,)),
    "loader": Guide("Front loader", "addon", "loader", LOADER_STEPS, SKATE_BASE, proven=True, lock_pin="loader_lock_pin"),
    "dump": Guide("Dump truck", "addon", "dump", DUMP_STEPS, SKATE_BASE),
    "combo": Guide("Garbage truck", "addon", "combo", COMBO_STEPS, SKATE_BASE),
    "forklift": Guide("Forklift", "addon", "forklift", FORKLIFT_STEPS, SKATE_BASE),
    "grabber": Guide("Grabber", "addon", "grabber", GRABBER_STEPS, SKATE_BASE),
}

SNAP_FITS: Tuple[Tuple[str, str, float], ...] = (
    (r"^loader_snap_", r"^loader_(arm|tower|bucket_ear|level_link)_", 0.35),
    (r"^loader_act_housing$", r"^loader_act_bearing623$", 0.35),
    (r"^loader_lock_pin$", r"^(deck|loader_saddle)$", 0.35),
)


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
    pin("Bucket pivot", "loader_rotor", "loader_bucket", kin.P0)
    pin("Level link root", "loader_frame", "loader_level_links", kin.O2)
    pin("Level link tip", "loader_level_links", "loader_bucket", kin.Q0)
    _loader_drive(s)


def _loader_drive(s: Script) -> None:
    c = (kin.loader_pose(0.0).carriage_x, kin.PEG_Z)
    stroke = abs(kin.loader_pose(1.0).carriage_x - c[0])
    s.cmd("joint.create", type="slider", name="Loader carriage", flip=True, limits=[[-1.0, r6(stroke + 1.0)]],
          a={"occurrence": "loader_frame:1", "point": [r6(c[0]), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]},
          b={"occurrence": "loader_carriage:1", "point": [r6(c[0]), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]}, quiet=True)
    slot = [r6(math.cos(kin.LEG_DOWN)), 0, r6(math.sin(kin.LEG_DOWN))]
    at = {"point": [r6(c[0]), 0, r6(c[1])], "z": list(NY), "x": slot}
    s.cmd("joint.create", type="pin_slot", name="Loader peg in slot", flip=True, a={"occurrence": "loader_rotor:1", **at}, b={"occurrence": "loader_carriage:1", **at}, quiet=True)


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
