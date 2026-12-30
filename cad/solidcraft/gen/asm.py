import math
from typing import Dict, List, NamedTuple, Optional, Tuple, Union

import fork as F
import grab as G
import kin
import params as P
from sc import Script, r6

Y = (0, 1, 0)
NY = (0, -1, 0)


BUILD_ORDER: List[Tuple[str, Tuple[float, float, float], float, str]] = [
    ("pcb_parts", (0, 0, 1), 50, "The PCB is the floor: switch, button, LEDs and cell clips come soldered on"),
    ("aux_mount", (0, 0, 1), 60, "The add-on motor's cradle stands on the PCB"),
    ("board_screws", (0, 0, -1), 40, "Two screws come up through the PCB into the cradle"),
    ("aux_drive", (0, 0, 1), 60, "PTO motor, with its clutch gear already glued on, drops into its cradle; the gear passes through the PCB slot"),
    ("drive_left", (0, 0, 1), 60, "Left drive motor"),
    ("drive_right", (0, 0, 1), 60, "Right drive motor"),
    ("motor_bridge_rear", (0, 0, 1), 60, "One bridge drops over both drive motors"),
    ("front_beam", (0, 0, 1), 60, "The front beam carries the front axles' lock nuts"),
    ("end_wall_front", (1, 0, 0), 60, "End walls: the PCB tabs lock into their slots"),
    ("end_wall_rear", (-1, 0, 0), 60, "Rear wall: the finger opening lines up with the switch, button and LEDs"),
    ("hubs_left", (0, 1, 0), 40, "Drive hub slips onto the motor shaft, no glue"),
    ("hubs_right", (0, -1, 0), 40, "Drive hub slips onto the motor shaft, no glue"),
    ("side_wall_left", (0, 1, 0), 80, "Side walls close the box; the hubs' collars sit inside them"),
    ("side_wall_right", (0, -1, 0), 80, "Side walls close the box; the hubs' collars sit inside them"),
    ("bearings_left", (0, 1, 0), 120, "Bearing tube and axle post, bolted through the wall into the bridge and the beam"),
    ("bearings_right", (0, -1, 0), 120, "Bearing tube and axle post, bolted through the wall into the bridge and the beam"),
    ("front_axle_left", (0, 1, 0), 130, "Front hub"),
    ("front_axle_right", (0, -1, 0), 130, "Front hub"),
    ("wheels_left", (0, 1, 0), 170, "Wheels slide onto the hubs' hex ends"),
    ("wheels_right", (0, -1, 0), 170, "Wheels slide onto the hubs' hex ends"),
    ("axle_screws_left", (0, 1, 0), 210, "One washer and one M4 screw hold each wheel; the front ones turn on theirs"),
    ("axle_screws_right", (0, -1, 0), 210, "One washer and one M4 screw hold each wheel; the front ones turn on theirs"),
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


class View(NamedTuple):
    at: Vec3
    r: float
    look: Vec3
    solid: Tuple[str, ...] = ()
    ghost: Tuple[str, ...] = ()
    glow: Tuple[str, ...] = ()


class Note(NamedTuple):
    text: str
    on: Union[str, Vec3]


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
    demo: Tuple[str, ...] = ()
    demo_out: bool = False
    view: Optional[View] = None
    notes: Tuple[Note, ...] = ()
    extra: Tuple[str, ...] = ()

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


SKATE_BASE = (GROUND,) + tuple(comp for comp, _, _, _ in BUILD_ORDER)

CELL_MARKS = tuple(Note(t, (x, y, P.V05_PCB_Z1 + P.V05_LIFT)) for i, x in enumerate(P.V05_CELL_X)
                   for t, y in (("+", 28.0 if i != 1 else -28.0), ("−", -28.0 if i != 1 else 28.0)))
BACK_EDGE = View((-P.END_X0 + 12.0, 5.0, P.V05_PCB_Z1 + P.V05_LIFT), 20.0, (-1.0, 0.0, 1.0))
PTO_BAY = View((P.V05_PTO_X + 12.0, 0.0, 12.0 + P.V05_LIFT), 42.0, (0.7, -1.0, 0.8))
CLUTCH_LIFT = 50.0
CLUTCH_AT = (P.V05_PTO_X, 0.0, P.V05_PTO_Z + P.V05_LIFT + CLUTCH_LIFT)

BOARD_STEPS = [
    GuideStep(("pcb", "pcb_parts"), UP, 0.0, "Take the circuit board out of its bag. It comes fully assembled, so there is nothing to solder"),
    GuideStep((), UP, 0.0, "Lay it with the parts facing up. The edge with the switch and lights is the back of the car", carry=("pcb", "pcb_parts"), view=BACK_EDGE,
              notes=(Note("Power switch", "pcb_parts/power_switch"), Note("Channel button", "pcb_parts/ch_button"), Note("Channel lights", "pcb_parts/led_2"),
                     Note("Power light", "pcb_parts/led_0"))),
    GuideStep((), UP, 0.0, "Look it over: six battery clips and six gold motor contacts, all standing straight. The motors rest on the contacts, so they need no wires",
              carry=("pcb", "pcb_parts"),
              notes=(Note("Four motor contacts", "pcb_parts/pogo_left_"), Note("Two tall motor contacts", "pcb_parts/pogo_aux_"),
                     Note("Battery clips", "pcb_parts/cell_clip_1_left"), Note("Radio", "pcb_parts/pcb_radio"))),
    GuideStep((), UP, 40.0, "Test it before you build. Press in three AAA cells to match the + and − on the board: the middle one faces the other way. "
              "Slide the switch across and the green light comes on", demo=("battery",), notes=CELL_MARKS + (Note("Green light", "pcb_parts/led_0"),)),
    GuideStep((), UP, 40.0, "Switch it off and take the cells out again. No light? Turn every cell to match its marks and try once more", demo=("battery",), demo_out=True),
]

REAR_AXLE = (P.V05_X_REAR, P.V05_BODY_HALF_W + P.V05_CORNER_FLANGE_T, P.AXLE_Z + P.V05_LIFT)
FRONT_AXLE = (P.V05_X_FRONT, P.V05_CORNER_Y0, P.AXLE_Z + P.V05_LIFT)
AXLE_LOOK = (-0.5, 1.0, 0.5)

BASE_STEPS = [
    GuideStep(("aux_mount",), UP, 40.0, "Stand the add-on motor's cradle on the board, its slotted end toward the batteries"),
    GuideStep(("board_screws",), BELOW, 40.0, "Turn the board over and drive two M3 × 6 screws up into the cradle"),
    GuideStep(("aux_drive/pto_gear30",), CLUTCH_IN, 25.0, "Drop the big gear over the clutch hub, with its grooves toward the hub's three spring arms", hold=("aux_drive/pto_clutch_hub",)),
    GuideStep(("aux_drive/pto_clutch_cap",), CLUTCH_IN, 20.0, "Glue the cap onto the hub's thin end. Keep glue off the gear: it has to slip",
              view=View((CLUTCH_AT[0] - 5.0, 0.0, CLUTCH_AT[2]), 9.0, (-1.0, -0.6, 0.5))),
    GuideStep(("aux_drive/n20_aux",), SHAFT_IN, 30.0, "Glue the hub onto one motor's shaft", view=View((CLUTCH_AT[0] + 13.0, 0.0, CLUTCH_AT[2]), 23.0, (0.9, -1.0, 0.7))),
    GuideStep((), UP, CLUTCH_LIFT, "Lower the motor and gear into the cradle together. The gear goes down through the slot and the motor's tabs land on the two tall contacts",
              ("aux_drive/n20_aux", "aux_drive/pto_clutch_hub", "aux_drive/pto_gear30", "aux_drive/pto_clutch_cap"), view=PTO_BAY),
    GuideStep(("drive_left/n20_left", "drive_right/n20_right"), UP, 40.0, "Lay the two drive motors on the board, back to back, with their metal tabs on the contacts"),
    GuideStep(("motor_bridge_rear",), UP, 40.0, "Drop the bridge over both motors, its long legs toward the back of the car"),
    GuideStep(("front_beam/axle_nut_left", "front_beam/axle_nut_right"), RIGHT, 25.0, "Press an M4 lock nut into the pocket at each end of the front beam", hold=("front_beam/front_beam",), mirror=True,
              view=View((FRONT_AXLE[0], 0.0, FRONT_AXLE[2]), 34.0, (0.8, -0.7, 0.7))),
    GuideStep((), UP, 40.0, "Stand the beam on the front of the board", ("front_beam",)),
    GuideStep(("end_wall_front",), FRONT, 50.0, "Front end wall: the board's tabs go into its slots"),
    GuideStep(("end_wall_rear",), REAR, 50.0, "Rear end wall, the one with the big opening: the switch, button and lights show through it"),
    GuideStep(("hubs_left", "hubs_right"), LEFT, 50.0, "Slip a drive hub onto each drive motor's shaft, wide end first. No glue: the wall will hold it in", mirror=True),
    GuideStep(("side_wall_left", "side_wall_right"), LEFT, 80.0, "Glue the side walls into both end walls, hooks up. That closes the box round the board", mirror=True),
    GuideStep(("bearings_left/wheel_bearing", "bearings_right/wheel_bearing", "bearings_left/axle_post", "bearings_right/axle_post"), LEFT, 50.0,
              "Slide the bearing tubes over the drive hubs, and set the solid posts in the front holes", mirror=True),
    GuideStep(("bearings_left/wall_screw", "bearings_right/wall_screw"), LEFT, 40.0, "Bolt all four on with two M3 × 16 screws each. They pass through the wall into the bridge and the beam", mirror=True),
]
WHEEL_STEPS = [
    GuideStep(("front_axle_left", "front_axle_right"), LEFT, 40.0, "Hold a front hub against each front post", mirror=True),
    GuideStep(("wheels_left", "wheels_right"), LEFT, 60.0, "Slide the four wheels onto the hubs, flat side out", mirror=True),
]
TRACK_STEPS = [
    GuideStep(("front_axle_left", "front_axle_right"), LEFT, 40.0, "Hold a front hub against each front post", mirror=True),
    GuideStep(("track_left", "track_right"), UP, 70.0, "Hook 28 links into a loop for each side: hold two links square to each other, drop the peg into the hook, then fold them flat to lock"),
    GuideStep(("wheels_left/sprocket_rear", "wheels_right/sprocket_rear"), FRONT, 30.0, "Lay a track wheel inside one end of each loop, its teeth in the links"),
    GuideStep(("wheels_left/sprocket_front", "wheels_right/sprocket_front"), REAR, 30.0, "Lay another in the other end, and pull the two apart until every tooth sits in a link"),
    GuideStep((), LEFT, 70.0, "Slide each loop on as one piece, both wheels onto their hubs together", ("track_left", "track_right", "wheels_left", "wheels_right"), mirror=True),
]
AXLE_STEP = GuideStep(("axle_screws_left", "axle_screws_right"), LEFT, 60.0,
                      "A wide washer and an M4 screw hold each wheel: the short screws at the back, done up tight, and the long ones at the front. Tighten those until the wheel stops wobbling but still spins freely", mirror=True)
CLOSE_STEPS = [
    GuideStep(("battery",), UP, 50.0, "Three AAA cells: match the + and − on the board. The middle one faces the other way", notes=CELL_MARKS),
    GuideStep(("deck",), UP, 50.0, "Press the deck down over the four side hooks until its tabs seat. No glue: it comes off again if you ever need to reach the motors"),
]


LD_SADDLE = ("loader_frame/loader_saddle",)
LD_SPINDLE = ("loader_frame/loader_act_screw", "loader_frame/loader_act_bearing", "loader_frame/loader_act_gear")
LD_FRAME = ("loader_frame/loader_brace", "loader_frame/loader_tower_")
LD_DRIVE = LD_SPINDLE + ("loader_carriage", "loader_frame/loader_act_housing")
LD_SCOOP = ("loader_bucket/loader_bucket_",)
LD_ALL = LD_SADDLE + LD_DRIVE + LD_FRAME + LD_SCOOP + (
    "loader_rotor", "loader_level_links", "loader_frame/loader_snap_", "loader_bucket/loader_snap_", "loader_frame/loader_body_side_",
    "loader_frame/loader_hood_", "loader_frame/loader_cab_roof", "loader_frame/loader_beacon")

HOOK_TOP = (P.V05_DOCK_X[0], P.V05_WALL_Y0 + P.PLY_T / 2, P.V05_SADDLE_Z1 + P.V05_DOCK_HEAD_H + P.V05_LIFT)
HOOK_NOTCH = (P.V05_DOCK_X[0] - 6.0, P.V05_WALL_Y0, P.V05_SADDLE_Z1 + P.V05_LIFT)
HOOK_VIEW = View((P.V05_DOCK_X[0] - 1.0, P.V05_WALL_Y0, P.V05_SADDLE_Z1 + P.V05_LIFT), 9.0, (-0.45, 1.0, 0.7), ghost=("wheels_left", "hubs_left"), glow=("side_wall_left",))
GEAR_VIEW = View((P.V05_PTO_X, 0.0, P.V05_SADDLE_Z0 + P.V05_LIFT), 24.0, (0.55, 1.0, 0.35), ("loader_frame/loader_act_gear13", "loader_frame/loader_act_screw", "aux_drive"))
PIN_VIEW = View((P.V05_HITCH_PIN_X, 0.0, P.V05_SADDLE_Z1 + P.V05_LIFT + 4.0), 20.0, (-1.0, 0.7, 0.7))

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
    GuideStep((), UP, 70.0, "Hold the loader over the base with its scoop at the front, about 6 mm forward of where it will end up, and set it flat on the deck", LD_ALL),
    GuideStep((), UP, 0.0, "Close up: every hook must stand up through its notch, with the plate lying flat on the deck", LD_ALL, on_car=True, view=HOOK_VIEW,
              notes=(Note("Hook", HOOK_TOP), Note("Notch", HOOK_NOTCH))),
    GuideStep((), FRONT, P.V05_DOCK_SLIDE, "Slide the loader back until it stops. The plate is now under all four hooks and can't lift", LD_ALL, on_car=True, view=HOOK_VIEW,
              notes=(Note("Hook", HOOK_TOP),)),
    GuideStep((), UP, 0.0, "Check the gears, seen here through the walls: the loader's small gear sits in the base's big one. If they stopped tooth to tooth, tap an arm button and push again",
              LD_ALL, on_car=True, view=GEAR_VIEW, notes=(Note("Loader gear", "loader_frame/loader_act_gear13"), Note("Base gear", "aux_drive/pto_gear30"))),
    GuideStep(("loader_frame/loader_lock_pin",), UP, 25.0, "Lock it: push the pin down through the plate and the deck behind it until it clicks", view=PIN_VIEW),
    GuideStep((), UP, 0.0, "Lift the scoop end: the base must come up with it. To take the loader off, pull the pin out by its ring and slide the loader forward", LD_ALL + ("loader_frame/loader_lock_pin",), on_car=True),
]

DOCK_HOLD = 80.0


def push_view(pre: str) -> Tuple[View, Tuple[Note, ...]]:
    x, z = P.V05_DUMP_HINGE[0] + P.V05_DOCK_SLIDE, P.V05_DUMP_HINGE[1] + P.V05_LIFT + DOCK_HOLD
    y = P.V05_DUMP_LEG_Y[1]
    view = View((x + 5.0, y, z + 7.0), 20.0, (-0.3, 1.0, 0.25), ghost=(f"{pre}_frame/{pre}_body_side_left", f"{pre}_frame/{pre}_snap_hinge_left", f"{pre}_bed/{pre}_side_left"))
    return view, (Note("Bar", (kin.nose_x(0.0) + P.V05_DOCK_SLIDE, P.V05_DUMP_BAR_Y[1], z + P.V05_DUMP_NOSE_UP)), Note("Leg", (x + 3.0, y, z + 12.0)))


def drive_steps(pre: str, comp: str, dist: float, bars: str) -> List[GuideStep]:
    act = f"{comp}/{pre}_act"
    spindle = (f"{act}_screw", f"{act}_bearing", f"{act}_gear")
    drive = spindle + (f"{pre}_carriage", f"{act}_housing")
    return [
        GuideStep((f"{act}_bearing", f"{act}_gear13", f"{act}_gear_nut"), FRONT, dist, "On the M3 screw: bearing, gear, nut. Tighten the nut into the gear's pocket", hold=spindle[:1], fan=14.0),
        GuideStep((f"{pre}_carriage/{pre}_act_carriage_nut",), BELOW, 25.0, "Push an M3 nut up into the carriage", hold=(f"{pre}_carriage/{pre}_act_carriage",)),
        GuideStep((), FRONT, dist + 5.0, bars, (f"{pre}_carriage",)),
        GuideStep((f"{act}_housing",), UP, 45.0, "Press the housing down over the spindle until the bearing snaps in"),
        GuideStep((), UP, 60.0, "Glue the drive's four feet to the saddle, its two pegs in their holes and the gear over the long slot", drive, hold=(f"{comp}/{pre}_saddle",)),
    ]


def dock_steps(pre: str, comp: str, noun: str, small_gear: str, front: str, grip: str, parts: Tuple[str, ...], hook_view: View) -> List[GuideStep]:
    pin = f"{comp}/{pre}_lock_pin"
    gear = f"{comp}/{pre}_act_gear13"
    return [
        GuideStep((), UP, DOCK_HOLD, f"Hold the {noun} over the base with its {front} at the front, about 6 mm forward of where it will end up, and set it flat on the deck", parts),
        GuideStep((), UP, 0.0, "Close up: every hook must stand up through its notch, with the plate lying flat on the deck", parts, on_car=True, view=hook_view,
                  notes=(Note("Hook", HOOK_TOP), Note("Notch", HOOK_NOTCH))),
        GuideStep((), FRONT, P.V05_DOCK_SLIDE, f"Slide the {noun} back until it stops. The plate is now under all four hooks and can't lift", parts, on_car=True, view=hook_view,
                  notes=(Note("Hook", HOOK_TOP),)),
        GuideStep((), UP, 0.0, f"Check the gears, seen here through the walls: the {noun}'s small gear sits in the base's big one. If they stopped tooth to tooth, tap an arm button and push again",
                  parts, on_car=True, view=GEAR_VIEW._replace(solid=(gear, f"{comp}/{pre}_act_screw", "aux_drive")),
                  notes=(Note(small_gear, gear), Note("Base gear", "aux_drive/pto_gear30"))),
        GuideStep((pin,), UP, 25.0, "Lock it: push the pin down through the plate and the deck behind it until it clicks", view=PIN_VIEW),
        GuideStep((), UP, 0.0, f"Lift it by the {grip}: the base must come up with it. To take the {noun} off, pull the pin out by its ring and slide the {noun} forward", parts + (pin,), on_car=True),
    ]


def bed_steps(pre: str) -> List[GuideStep]:
    bed = f"{pre}_bed/{pre}"
    return [
        GuideStep((f"{bed}_side_",), LEFT, 40.0, "Bed: glue the sides onto the floor, lettering outward", hold=(f"{bed}_floor",), mirror=True),
        GuideStep((f"{bed}_front_wall",), FRONT, 40.0, "Glue the front wall into the floor and sides. The back stays open"),
        GuideStep((f"{bed}_hinge_bracket",), BELOW, 35.0, "Turn the bed over and glue the hinge bracket flat inside the engraved frame, its notch at the open back"),
        GuideStep((), UP, 70.0, "Lower the bed onto the frame, the bracket's legs between the two sides", (f"{pre}_bed",)),
        GuideStep((f"{pre}_frame/{pre}_snap_hinge_",), LEFT, 30.0, "Line up the holes and push a snap pin through each side and leg. No glue: the bed has to turn", mirror=True),
    ]


BARS = "Thread the carriage on, its two long bars pointing back past the gear. Stop when it meets the gear, then back off until it lies flat side down"
DB_FRAME = ("dump_frame/dump_saddle", "dump_frame/dump_act_", "dump_carriage", "dump_frame/dump_body_side_", "dump_frame/dump_cab_", "dump_frame/dump_beacon")
DB_ALL = DB_FRAME + ("dump_bed", "dump_frame/dump_snap_")
DB_HOOK_VIEW = HOOK_VIEW._replace(look=(-0.45, 1.0, 0.3), ghost=HOOK_VIEW.ghost + ("dump_bed",))
DB_LEG_VIEW, DB_LEG_NOTES = push_view("dump")

DUMP_STEPS = drive_steps("dump", "dump_frame", 45.0, BARS) + [
    GuideStep(("dump_frame/dump_body_side_",), UP, 60.0, "Glue the two sides into the saddle, lettering outward. Each one is the frame and the cab in one piece"),
    GuideStep(("dump_frame/dump_cab_front",), FRONT, 40.0, "Glue the cab front into both sides"),
    GuideStep(("dump_frame/dump_cab_roof", "dump_frame/dump_beacon"), UP, 40.0, "Glue on the roof, then the beacon", fan=15.0),
] + bed_steps("dump") + [
    GuideStep((), UP, 0.0, "Check that each bar's round nose sits in front of a leg. The drive pushes the legs back and the bed tips up; its own weight brings it down",
              DB_ALL, view=DB_LEG_VIEW, notes=DB_LEG_NOTES),
] + dock_steps("dump", "dump_frame", "truck", "Truck gear", "cab", "cab", DB_ALL, DB_HOOK_VIEW)

CB_FRAME = ("combo_frame/combo_saddle", "combo_frame/combo_act_", "combo_carriage", "combo_frame/combo_body_side_", "combo_frame/combo_cab_", "combo_frame/combo_beacon")
CB_ALL = CB_FRAME + ("combo_bed", "combo_scoop", "combo_frame/combo_snap_")
CB_HOOK_VIEW = DB_HOOK_VIEW._replace(ghost=HOOK_VIEW.ghost + ("combo_bed",))
CB_LEG_VIEW, CB_LEG_NOTES = push_view("combo")
CB_PEG_AT = (kin.dump_carriage_x(0.0) + P.V05_DOCK_SLIDE, P.V05_COMBO_ARM_Y[1], P.V05_COMBO_PEG_Z + P.V05_LIFT + DOCK_HOLD)
CB_PEG_VIEW = View((CB_PEG_AT[0] + 8.0, CB_PEG_AT[1], CB_PEG_AT[2] + 3.0), 20.0, (0.2, 1.0, 0.3), ghost=("combo_bed",))

CB_RAKE = math.radians(P.V05_COMBO_CAB_RAKE_DEG)
CB_FRONT_IN = (math.cos(CB_RAKE), 0.0, math.sin(CB_RAKE))

COMBO_STEPS = drive_steps("combo", "combo_frame", 75.0, BARS) + [
    GuideStep(("combo_frame/combo_body_side_",), LEFT, 50.0, "Glue the two sides into the saddle, lettering outward. Slide each one in from its side, so the drive's round peg comes out through the long window", mirror=True),
    GuideStep(("combo_frame/combo_cab_front",), CB_FRONT_IN, 40.0, "Glue the cab front into both sides, leaning back, its arch over the end of the drive"),
    GuideStep(("combo_frame/combo_cab_roof", "combo_frame/combo_beacon"), UP, 40.0, "Glue on the roof, then the beacon", fan=15.0),
] + bed_steps("combo") + [
    GuideStep(("combo_scoop/combo_scoop_side_",), LEFT, 40.0, "Scoop: glue the sides onto the back and floor, lettering outward", hold=("combo_scoop/combo_scoop_back", "combo_scoop/combo_scoop_floor"), mirror=True),
    GuideStep((), FRONT, 80.0, "Slide the scoop on from the front, one arm outside each side of the cab, until it rests on the front bumper", ("combo_scoop",)),
    GuideStep(("combo_frame/combo_snap_scoop_",), LEFT, 30.0, "Line up the holes and push a snap pin through each arm and side. No glue: the scoop has to swing", mirror=True),
    GuideStep((), UP, 0.0, "At the front, each arm's short leg hangs just ahead of a round peg. Driven forward, the pegs push the legs and the scoop swings up over the cab",
              CB_ALL, view=CB_PEG_VIEW, notes=(Note("Peg", CB_PEG_AT), Note("Leg", (CB_PEG_AT[0] + 9.0, CB_PEG_AT[1], CB_PEG_AT[2] + 5.0)))),
    GuideStep((), UP, 0.0, "At the back, each long bar's round nose sits in front of a leg. Driven backward, the bars push the legs and the bed tips. Weight brings both back down",
              CB_ALL, view=CB_LEG_VIEW, notes=CB_LEG_NOTES),
] + dock_steps("combo", "combo_frame", "truck", "Truck gear", "scoop", "cab", CB_ALL, CB_HOOK_VIEW)

FK_BASE = ("fork_frame/fork_saddle", "fork_frame/fork_act_", "fork_carriage", "fork_arms", "fork_frame/fork_body_side_", "fork_frame/fork_hood_", "fork_frame/fork_cab_roof",
           "fork_frame/fork_mast_tie", "fork_frame/fork_beacon", "fork_frame/fork_snap_")
FK_ALL = FK_BASE + ("fork_head",)
GB_ALL = FK_BASE + ("grab_head", "grab_rod", "grab_claw_left", "grab_claw_right")
FK_AT = (F.PIN[0] + P.V05_DOCK_SLIDE, F.SIDE_Y1, F.PIN[1] + P.V05_LIFT + DOCK_HOLD)
FK_PIN_VIEW = View((FK_AT[0] - 4.0, FK_AT[1], FK_AT[2] - 6.0), 26.0, (0.45, 1.0, 0.25))
FK_PIN_NOTES = (Note("Lift pin", FK_AT), Note("Guide pin", (FK_AT[0], FK_AT[1], FK_AT[2] - P.V05_FORK_GUIDE_DOWN)))


HEAD_OUT = 80.0


def mast_steps() -> List[GuideStep]:
    return drive_steps("fork", "fork_frame", 65.0, "Thread the carriage on until it meets the gear, then back off until its open side faces down") + [
        GuideStep(("fork_arms/fork_arm_",), LEFT, 50.0, "Hang an arm on each drive peg by its closed slot, the open slot pointing forward and down", mirror=True),
        GuideStep(("fork_frame/fork_body_side_",), LEFT, 60.0,
                  "Work at a table edge so the masts can hang over it. Glue the two sides into the saddle, sliding each one in from its side. Each is the hood, cab and mast in one piece", mirror=True),
        GuideStep(("fork_frame/fork_snap_pivot_",), LEFT, 35.0, "Line up the holes and push a short snap pin through each side and arm. No glue: the arms have to swing", mirror=True),
        GuideStep(("fork_frame/fork_hood_rear",), UP, 60.0, "Glue the hood grille into the saddle, between the sides"),
        GuideStep(("fork_frame/fork_hood_roof", "fork_frame/fork_cab_roof", "fork_frame/fork_beacon"), UP, 40.0, "Glue on both roofs, then the beacon", fan=15.0),
        GuideStep(("fork_frame/fork_mast_tie",), UP, 40.0, "Glue the tie across the top of the two masts"),
    ]


def head_steps(head: str, noun: str, parts: Tuple[str, ...]) -> List[GuideStep]:
    return [
        GuideStep((), FRONT, HEAD_OUT, f"Slide the {noun} in from the front, between the two arms, until the holes line up with the slots in the masts", parts),
        GuideStep((f"{head}/fork_snap_lift_",), LEFT, 35.0, "Push a long snap pin through each mast, the arm's open slot and the top hole. No glue: this pin rides up the mast",
                  mirror=True, view=FK_PIN_VIEW, notes=FK_PIN_NOTES[:1]),
        GuideStep((f"{head}/fork_snap_guide_",), LEFT, 35.0, f"Push one more long snap pin through each mast and the lower hole. No glue: it keeps the {noun} upright as it rises", mirror=True, view=FK_PIN_VIEW, notes=FK_PIN_NOTES),
    ]


FORKLIFT_STEPS = mast_steps() + [
    GuideStep(("fork_head/fork_head_side_",), LEFT, 40.0, "Forks: glue the two sides onto the back plate, lettering to the front", hold=("fork_head/fork_back",), mirror=True),
    GuideStep(("fork_head/fork_plate",), BELOW, 40.0, "Glue the fork plate up into both sides, under the back plate"),
] + head_steps("fork_head", "forks", ("fork_head/fork_head_side_", "fork_head/fork_back", "fork_head/fork_plate")) + dock_steps("fork", "fork_frame", "forklift", "Forklift gear", "forks", "cab", FK_ALL, HOOK_VIEW)

GB_AT = (P.V05_DOCK_SLIDE, P.V05_LIFT + DOCK_HOLD)


def knob(sg: int) -> Vec3:
    x, y = G.knob_at(sg)
    return (x + GB_AT[0] + HEAD_OUT, y, G.pre(G.CLAW_Z) + GB_AT[1])


GB_BAND_VIEW = View((G.PIVOT[0] + 14.0 + GB_AT[0] + HEAD_OUT, 0.0, G.pre(G.CLAW_Z) + GB_AT[1]), 30.0, (0.5, 0.25, -1.0))
GB_SHELF_VIEW = View((G.PIVOT[0] - 10.0 + GB_AT[0] + HEAD_OUT, 0.0, G.pre(G.GUIDE_Z) + GB_AT[1]), 38.0, (0.5, -1.0, 0.8))
GB_WEDGE_VIEW = View((G.WEDGE_X + GB_AT[0], 0.0, G.pre(14.0) + GB_AT[1]), 38.0, (1.0, 0.35, 0.3))
GB_WEDGE_FOOT = (G.WEDGE_X + P.PLY_T + GB_AT[0], 0.0, G.pre(4.0) + GB_AT[1])

GRABBER_STEPS = mast_steps() + [
    GuideStep(("grab_rod",), BELOW, 60.0, "Claw head: push the wedge's narrow end up through the slot in the lower shelf. No glue: the wedge has to slide", hold=("grab_head/grab_shelf",)),
    GuideStep(("grab_claw_left", "grab_claw_right"), LEFT, 40.0, "Set a claw under each hole, teeth facing in, one on each side of the wedge", mirror=True),
    GuideStep(("grab_head/grab_snap_claw_",), UP, 35.0, "Push a fat pin down through the shelf into each claw until it clicks. No glue: the claws have to swing"),
    GuideStep((), UP, 0.0, "Turn it over and loop a rubber band round the knobs on both claws. It pulls them shut", ("grab_head/grab_shelf", "grab_head/grab_snap_claw_", "grab_rod", "grab_claw_left", "grab_claw_right"),
              view=GB_BAND_VIEW, notes=(Note("Knob", knob(1)), Note("Knob", knob(-1))), extra=("Rubber band",)),
    GuideStep(("grab_head/grab_guide",), REAR, 60.0, "Slide the upper shelf onto the wedge's neck from behind, lettering up, below the wide top", view=GB_SHELF_VIEW),
    GuideStep(("grab_head/grab_side_",), LEFT, 40.0, "Glue a side onto both shelves at each end", mirror=True),
] + head_steps("grab_head", "claw head", ("grab_head/grab_", "grab_rod", "grab_claw_left", "grab_claw_right")) + [
    GuideStep((), UP, 0.0, "How it grabs: on the ground the wedge stands on its foot and holds the claws open. Lift, and the claws ride up onto its narrow part, so the band closes them",
              GB_ALL, view=GB_WEDGE_VIEW, notes=(Note("Wedge", GB_WEDGE_FOOT),)),
] + dock_steps("fork", "fork_frame", "grabber", "Grabber gear", "claws", "cab", GB_ALL, HOOK_VIEW)

GUIDES: Dict[str, Guide] = {
    "base": Guide("Controllable base", "chassis", "skateboard", BOARD_STEPS + BASE_STEPS + WHEEL_STEPS + [AXLE_STEP] + CLOSE_STEPS, proven=True),
    "tracked": Guide("Controllable base with tracks", "chassis", "skateboard_tracked", BOARD_STEPS + BASE_STEPS + TRACK_STEPS + [AXLE_STEP] + CLOSE_STEPS, proven=True),
    "loader": Guide("Front loader", "addon", "loader", LOADER_STEPS, SKATE_BASE, proven=True, lock_pin="loader_lock_pin"),
    "dump": Guide("Dump truck", "addon", "dump", DUMP_STEPS, SKATE_BASE, proven=True, lock_pin="dump_lock_pin"),
    "combo": Guide("Garbage truck", "addon", "combo", COMBO_STEPS, SKATE_BASE, proven=True, lock_pin="combo_lock_pin"),
    "forklift": Guide("Forklift", "addon", "forklift", FORKLIFT_STEPS, SKATE_BASE, proven=True, lock_pin="fork_lock_pin"),
    "grabber": Guide("Grabber", "addon", "grabber", GRABBER_STEPS, SKATE_BASE, proven=True, lock_pin="fork_lock_pin"),
}

SNAP_FITS: Tuple[Tuple[str, str, float], ...] = (
    (r"^sprocket_", r"^track_link_", 10.0),
    (r"^track_link_", r"^track_link_", 100.0),
    (r"^loader_snap_", r"^loader_(arm|tower|bucket_ear|level_link)_", 0.35),
    (r"^loader_act_housing$", r"^loader_act_bearing623$", 0.35),
    (r"^loader_lock_pin$", r"^(deck|loader_saddle)$", 0.35),
    (r"^(dump|combo)_snap_", r"^(dump|combo)_(hinge_bracket$|body_side_|scoop_side_)", 0.35),
    (r"^fork_snap_", r"^(fork_(arm|body_side|head_side)|grab_side)_", 0.35),
    (r"^grab_snap_claw_", r"^grab_claw_", 0.35),
    (r"^(dump|combo|fork)_act_housing$", r"^(dump|combo|fork)_act_bearing623$", 0.35),
    (r"^(dump|combo|fork)_lock_pin$", r"^(deck|(dump|combo|fork)_saddle)$", 0.35),
)

GLUED: Tuple[Tuple[str, str], ...] = (
    (r"^side_wall_", r"^end_wall_"),
    (r"^pto_clutch_cap$", r"^pto_clutch_hub$"),
    (r"^pto_clutch_hub$", r"^n20_aux$"),
    (r"_act_housing$", r"_saddle$"),
    (r"_beacon$", r"_roof$"),
    (r"_hinge_bracket$", r"_floor$"),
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
    _slide_x(s, "Loader carriage", "loader", c[0], (-1.0, stroke + 1.0))
    slot = [r6(math.cos(kin.LEG_DOWN)), 0, r6(math.sin(kin.LEG_DOWN))]
    at = {"point": [r6(c[0]), 0, r6(c[1])], "z": list(NY), "x": slot}
    s.cmd("joint.create", type="pin_slot", name="Loader peg in slot", flip=True, a={"occurrence": "loader_rotor:1", **at}, b={"occurrence": "loader_carriage:1", **at}, quiet=True)


def tipper_joints(s: Script, pre: str, attach_name: str, attach: str) -> None:
    _attach(s, attach_name, f"{pre}_frame", attach)
    _pin(s, "Bed hinge", f"{pre}_frame", f"{pre}_bed", kin.HINGE, [[0, P.DUMP_BETA_UP_DEG]])


def _slide_x(s: Script, name: str, pre: str, x0: float, limits: Tuple[float, float]) -> None:
    s.cmd("joint.create", type="slider", name=name, flip=True, limits=[[r6(v) for v in limits]],
          a={"occurrence": f"{pre}_frame:1", "point": [r6(x0), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]},
          b={"occurrence": f"{pre}_carriage:1", "point": [r6(x0), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]}, quiet=True)


def _carriage(s: Script, name: str, pre: str, forward: float) -> None:
    x0, x1 = (kin.dump_carriage_x(t) for t in (0.0, 1.0))
    _slide_x(s, name, pre, x0, (x1 - x0 - 1.0, forward + 1.0))


def dump_joints(s: Script, attach: str = GROUND) -> None:
    tipper_joints(s, "dump", "Dump attach", attach)
    _carriage(s, "Dump carriage", "dump", 0.0)
    lean = kin.nose_pressure(0.0)
    at = {"point": [r6(kin.nose_x(0.0)), 0, r6(kin.HINGE[1] + P.V05_DUMP_NOSE_UP)], "z": list(NY), "x": [r6(math.sin(lean)), 0, r6(math.cos(lean))]}
    s.cmd("joint.create", type="pin_slot", name="Dump push", flip=True, a={"occurrence": "dump_bed:1", **at}, b={"occurrence": "dump_carriage:1", **at}, quiet=True)


def combo_joints(s: Script, attach: str = GROUND) -> None:
    tipper_joints(s, "combo", "Combo attach", attach)
    _carriage(s, "Combo carriage", "combo", kin.COMBO_X1 - kin.dump_carriage_x(0.0))
    _pin(s, "Scoop pivot", "combo_frame", "combo_scoop", kin.COMBO_O, [[0, r6(math.degrees(kin.SCOOP_UP))]])


def mast_joints(s: Script, attach: str, attach_name: str, head: str, lift: str) -> None:
    _attach(s, attach_name, F.FRAME, attach)
    _slide_x(s, "Fork carriage", "fork", F.DRIVE_X0, (-1.0, F.DRIVE_X1 - F.DRIVE_X0 + 1.0))
    _pin(s, "Fork arms", F.FRAME, F.ARMS, F.PIVOT, [[-1.0, r6(2 * math.degrees(F.SWING) + 1.0)]])
    p = [r6(F.PIN[0]), 0, r6(F.PIN[1])]
    s.cmd("joint.create", type="slider", name=lift, flip=True, limits=[[-0.5, r6(F.LIFT_MAX + 0.5)]],
          a={"occurrence": f"{F.FRAME}:1", "point": p, "z": [0, 0, 1]},
          b={"occurrence": f"{head}:1", "point": p, "z": [0, 0, 1]}, quiet=True)


def forklift_joints(s: Script, attach: str = GROUND) -> None:
    mast_joints(s, attach, "Forklift attach", F.HEAD, F.LIFT_JOINT)


def grabber_joints(s: Script, attach: str = GROUND) -> None:
    mast_joints(s, attach, "Grabber attach", G.HEAD, G.LIFT_JOINT)
    x, z = G.WEDGE_X, G.pre(G.GUIDE_Z)
    s.cmd("joint.create", type="slider", name="Grab rod", flip=True, limits=[[r6(-G.RISE - 0.5), 0.5]],
          a={"occurrence": f"{G.HEAD}:1", "point": [r6(x), 0, r6(z)], "z": [0, 0, 1]},
          b={"occurrence": "grab_rod:1", "point": [r6(x), 0, r6(z)], "z": [0, 0, 1]}, quiet=True)
    span = r6(G.OPEN_DEG + 1.0)
    for sg, tag in ((1, "left"), (-1, "right")):
        pt = [r6(G.PIVOT[0]), r6(sg * G.PIVOT[1]), r6(G.pre(G.CLAW_Z))]
        s.cmd("joint.create", type="revolute", name=f"Claw {tag}", flip=True, limits=[[-span, 1.0] if sg > 0 else [-1.0, span]],
              a={"occurrence": f"{G.HEAD}:1", "point": pt, "z": [0, 0, 1]},
              b={"occurrence": f"grab_claw_{tag}:1", "point": pt, "z": [0, 0, 1]}, quiet=True)
