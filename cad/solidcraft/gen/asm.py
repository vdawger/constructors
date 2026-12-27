import math
from typing import Dict, List, NamedTuple, Optional, Tuple, Union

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

BASE_STEPS = [
    GuideStep(("drive_left/n20_left", "drive_left/motor_clip_left"), UP, 40.0,
              "Left drive motor: rest its two metal tabs on the contacts, then push the clip down over it until both legs click through the board", fan=18.0),
    GuideStep(("drive_right/n20_right", "drive_right/motor_clip_right"), UP, 40.0, "Right drive motor and clip, the same way", fan=18.0),
    GuideStep(("aux_drive/aux_motor_cradle",), UP, 40.0, "Press the pegs of the add-on motor's cradle into the board"),
    GuideStep(("aux_drive/pto_gear30",), CLUTCH_IN, 25.0, "Drop the big gear over the clutch hub, with its grooves toward the hub's three spring arms", hold=("aux_drive/pto_clutch_hub",)),
    GuideStep(("aux_drive/pto_clutch_cap",), CLUTCH_IN, 20.0, "Glue the cap onto the hub's thin end. Keep glue off the gear: it has to slip",
              view=View((CLUTCH_AT[0] - 5.0, 0.0, CLUTCH_AT[2]), 9.0, (-1.0, -0.6, 0.5))),
    GuideStep(("aux_drive/n20_aux",), SHAFT_IN, 30.0, "Glue the hub onto the last motor's shaft", view=View((CLUTCH_AT[0] + 13.0, 0.0, CLUTCH_AT[2]), 23.0, (0.9, -1.0, 0.7))),
    GuideStep((), UP, CLUTCH_LIFT, "Lower the motor and gear into the cradle together. The gear goes down through the slot and the motor's tabs land on the two tall contacts",
              ("aux_drive/n20_aux", "aux_drive/pto_clutch_hub", "aux_drive/pto_gear30", "aux_drive/pto_clutch_cap"), view=PTO_BAY),
    GuideStep(("axle_blocks_left", "axle_blocks_right"), UP, 40.0, "Press the two front axle blocks into the board"),
    GuideStep(("end_wall_front",), FRONT, 50.0, "Front end wall: the board's tabs go into its slots"),
    GuideStep(("end_wall_rear",), REAR, 50.0, "Rear end wall, the one with the big opening: the switch, button and lights show through it"),
    GuideStep(("side_wall_left", "side_wall_right"), LEFT, 50.0, "Glue the side walls into both end walls, hooks up. That closes the box round the board", mirror=True),
    GuideStep(("hubs_left", "hubs_right"), LEFT, 50.0, "Glue a drive hub onto each drive motor's shaft, through the rear holes", mirror=True),
    GuideStep(("front_axle_left", "front_axle_right"), LEFT, 50.0, "Slide the front axles through the walls into their blocks", mirror=True),
    GuideStep(("wheels_left", "wheels_right"), LEFT, 60.0, "Push the four wheels on until they snap", mirror=True),
]
TRACK_STEP = GuideStep(("track_left", "track_right"), LEFT, 60.0, "Stretch a track over the wheels on each side", mirror=True)
CLOSE_STEPS = [
    GuideStep(("battery",), UP, 50.0, "Three AAA cells: match the + and − on the board. The middle one faces the other way", notes=CELL_MARKS),
    GuideStep(("deck",), UP, 50.0, "Press the deck down over the four side hooks until its tabs seat. No glue: it comes off again if you ever need to reach the motors"),
]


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

DB_SADDLE = ("dump_frame/dump_saddle",)
DB_SPINDLE = ("dump_frame/dump_act_screw", "dump_frame/dump_act_bearing", "dump_frame/dump_act_gear")
DB_DRIVE = DB_SPINDLE + ("dump_carriage", "dump_frame/dump_act_housing")
DB_FRAME = DB_SADDLE + DB_DRIVE + ("dump_frame/dump_body_side_", "dump_frame/dump_cab_", "dump_frame/dump_beacon")
DB_BED = ("dump_bed",)
DB_ALL = DB_FRAME + DB_BED + ("dump_frame/dump_snap_",)
DB_HOOK_VIEW = HOOK_VIEW._replace(look=(-0.45, 1.0, 0.3), ghost=HOOK_VIEW.ghost + DB_BED)
DB_GEAR_VIEW = GEAR_VIEW._replace(solid=("dump_frame/dump_act_gear13", "dump_frame/dump_act_screw", "aux_drive"))
DB_HOLD = 80.0
DB_NOSE = (kin.nose_x(0.0) + P.V05_DOCK_SLIDE, P.V05_DUMP_BAR_Y[1], P.V05_DUMP_HINGE[1] + P.V05_DUMP_NOSE_UP + P.V05_LIFT + DB_HOLD)
DB_LEG = (P.V05_DUMP_HINGE[0] + P.V05_DOCK_SLIDE + 3.0, P.V05_DUMP_LEG_Y[1], P.V05_DUMP_HINGE[1] + 12.0 + P.V05_LIFT + DB_HOLD)
DB_LEG_VIEW = View((P.V05_DUMP_HINGE[0] + P.V05_DOCK_SLIDE + 5.0, P.V05_DUMP_LEG_Y[1], P.V05_DUMP_HINGE[1] + 7.0 + P.V05_LIFT + DB_HOLD), 20.0, (-0.3, 1.0, 0.25),
                   ghost=("dump_frame/dump_body_side_left", "dump_frame/dump_snap_hinge_left", "dump_bed/dump_side_left"))

DUMP_STEPS = [
    GuideStep(("dump_frame/dump_act_bearing", "dump_frame/dump_act_gear13", "dump_frame/dump_act_gear_nut"), FRONT, 45.0,
              "On the M3 screw: bearing, gear, nut. Tighten the nut into the gear's pocket", hold=DB_SPINDLE[:1], fan=14.0),
    GuideStep(("dump_carriage/dump_act_carriage_nut",), BELOW, 25.0, "Push an M3 nut up into the carriage", hold=("dump_carriage/dump_act_carriage",)),
    GuideStep((), FRONT, 50.0, "Thread the carriage on, its two long bars pointing back past the gear. Stop when it meets the gear, then back off until it lies flat side down", ("dump_carriage",)),
    GuideStep(("dump_frame/dump_act_housing",), UP, 45.0, "Press the housing down over the spindle until the bearing snaps in"),
    GuideStep((), UP, 60.0, "Glue the drive's four feet to the saddle, its two pegs in their holes and the gear over the long slot", DB_DRIVE, hold=DB_SADDLE),
    GuideStep(("dump_frame/dump_body_side_",), UP, 60.0, "Glue the two sides into the saddle, lettering outward. Each one is the frame and the cab in one piece"),
    GuideStep(("dump_frame/dump_cab_front",), FRONT, 40.0, "Glue the cab front into both sides"),
    GuideStep(("dump_frame/dump_cab_roof", "dump_frame/dump_beacon"), UP, 40.0, "Glue on the roof, then the beacon", fan=15.0),
    GuideStep(("dump_bed/dump_side_",), LEFT, 40.0, "Bed: glue the sides onto the floor, lettering outward", hold=("dump_bed/dump_floor",), mirror=True),
    GuideStep(("dump_bed/dump_front_wall",), FRONT, 40.0, "Glue the front wall into the floor and sides. The back stays open"),
    GuideStep(("dump_bed/dump_hinge_bracket",), BELOW, 35.0, "Turn the bed over and glue the hinge bracket flat inside the engraved frame, its notch at the open back"),
    GuideStep((), UP, 70.0, "Lower the bed onto the frame, the bracket's legs between the two sides", DB_BED),
    GuideStep(("dump_frame/dump_snap_hinge_",), LEFT, 30.0, "Line up the holes and push a snap pin through each side and leg. No glue: the bed has to turn", mirror=True),
    GuideStep((), UP, 0.0, "Check that each bar's round nose sits in front of a leg. The drive pushes the legs back and the bed tips up; its own weight brings it down",
              DB_ALL, view=DB_LEG_VIEW, notes=(Note("Bar", DB_NOSE), Note("Leg", DB_LEG))),
    GuideStep((), UP, DB_HOLD, "Hold the truck over the base with its cab at the front, about 6 mm forward of where it will end up, and set it flat on the deck", DB_ALL),
    GuideStep((), UP, 0.0, "Close up: every hook must stand up through its notch, with the plate lying flat on the deck", DB_ALL, on_car=True, view=DB_HOOK_VIEW,
              notes=(Note("Hook", HOOK_TOP), Note("Notch", HOOK_NOTCH))),
    GuideStep((), FRONT, P.V05_DOCK_SLIDE, "Slide the truck back until it stops. The plate is now under all four hooks and can't lift", DB_ALL, on_car=True, view=DB_HOOK_VIEW,
              notes=(Note("Hook", HOOK_TOP),)),
    GuideStep((), UP, 0.0, "Check the gears, seen here through the walls: the truck's small gear sits in the base's big one. If they stopped tooth to tooth, tap an arm button and push again",
              DB_ALL, on_car=True, view=DB_GEAR_VIEW, notes=(Note("Truck gear", "dump_frame/dump_act_gear13"), Note("Base gear", "aux_drive/pto_gear30"))),
    GuideStep(("dump_frame/dump_lock_pin",), UP, 25.0, "Lock it: push the pin down through the plate and the deck behind it until it clicks", view=PIN_VIEW),
    GuideStep((), UP, 0.0, "Lift it by the cab: the base must come up with it. To take the truck off, pull the pin out by its ring and slide the truck forward", DB_ALL + ("dump_frame/dump_lock_pin",), on_car=True),
]

COMBO_STEPS = [
    GuideStep(("combo_frame/combo_saddle", "combo_frame/combo_rail_", "combo_frame/combo_rear_plate", "combo_frame/combo_peg_"), UP, 60.0,
              "Glue the rails, rear plate and four pegs to the saddle, then drop the frame onto the deck; the pegs locate it"),
    _actuator("combo_frame", "combo_"),
    GuideStep(("combo_front_carriage", "combo_rear_carriage"), UP, 40.0, "Glue the cam ears onto the front carriage. Front and rear carriages thread onto the one screw"),
    _cover("combo_frame", "combo_"),
    GuideStep(("combo_frame/combo_cab_", "combo_frame/combo_beacon"), UP, 60.0, "Glue the cab together and into the saddle, then the beacon on its roof"),
    GuideStep(("combo_scoop", "combo_frame/combo_scoop_pivot_"), FRONT, 60.0, "Glue the scoop's plates and arms together. It pivots on M3 screws; its drive pins sit in the front carriage cams"),
    GuideStep(("combo_bed", "combo_frame/combo_hinge_"), UP, 60.0, "Glue the bed's plates and lugs together, and the two hinge ears to the frame. The bed hinges on the rod at the back"),
    GuideStep(("combo_bed_links",), UP, 50.0, "Bed links join the rear carriage to the bed"),
]

FORK_FRAME_STEPS = [
    GuideStep(("fork_frame/fork_saddle", "fork_frame/fork_mount_plate", "fork_frame/fork_peg_"), UP, 60.0, "Glue the mount plate and four pegs to the saddle, then drop it onto the deck; the pegs locate it"),
    GuideStep(("fork_frame/fork_act_gear", "fork_frame/fork_act_bearing", "fork_frame/fork_act_screw", "fork_frame/fork_pinion",
               "fork_frame/fork_gearbox"), UP, 45.0, "Gearbox: the 13T gear meshes the PTO and turns the 16T pinion"),
    GuideStep(("fork_frame/fork_crown", "fork_frame/fork_screw_m3", "fork_frame/fork_top_bushing", "fork_frame/fork_mast_"), UP, 60.0,
              "Crown gear on the upright M3 screw, between the masts. Glue the masts into the saddle and their tie"),
]

FORK_BODY_STEPS = [
    GuideStep(("fork_frame/fork_act_cover",), UP, 35.0, "Gearbox cover clips on"),
    GuideStep(("fork_frame/fork_body_", "fork_frame/fork_hood_", "fork_frame/fork_cab_", "fork_frame/fork_exhaust",
               "fork_frame/fork_beacon"), UP, 60.0, "Glue the body, hood and cab together and into the saddle, then the exhaust and beacon"),
]

FORKLIFT_STEPS = FORK_FRAME_STEPS + [
    GuideStep(("fork_carriage",), FRONT, 50.0, "Glue the forks into the back plate. The carriage nut threads onto the screw"),
] + FORK_BODY_STEPS

GRABBER_STEPS = FORK_FRAME_STEPS + [
    GuideStep(("grab_carriage/fork_", "grab_carriage/grab_back", "grab_carriage/grab_top", "grab_carriage/grab_guide"), FRONT, 50.0,
              "Claw head: glue the top and guide to the back plate. The carriage nut threads onto the screw"),
    GuideStep(("grab_rod",), UP, 40.0, "Wedge rod drops into the guide"),
    GuideStep(("grab_claw_left", "grab_carriage/grab_pivot_left_", "grab_carriage/grab_spacer_left", "grab_carriage/grab_anchor_left"), LEFT, 40.0,
              "Left claw pivots on an M3 screw; a band to the anchor pulls it shut"),
    GuideStep(("grab_claw_right", "grab_carriage/grab_pivot_right_", "grab_carriage/grab_spacer_right", "grab_carriage/grab_anchor_right"), RIGHT, 40.0,
              "Right claw the same way"),
] + FORK_BODY_STEPS

GUIDES: Dict[str, Guide] = {
    "base": Guide("Controllable base", "chassis", "skateboard", BOARD_STEPS + BASE_STEPS + CLOSE_STEPS, proven=True),
    "tracked": Guide("Controllable base with tracks", "chassis", "skateboard_tracked", BOARD_STEPS + BASE_STEPS + [TRACK_STEP] + CLOSE_STEPS, proven=True),
    "loader": Guide("Front loader", "addon", "loader", LOADER_STEPS, SKATE_BASE, proven=True, lock_pin="loader_lock_pin"),
    "dump": Guide("Dump truck", "addon", "dump", DUMP_STEPS, SKATE_BASE, proven=True, lock_pin="dump_lock_pin"),
    "combo": Guide("Garbage truck", "addon", "combo", COMBO_STEPS, SKATE_BASE),
    "forklift": Guide("Forklift", "addon", "forklift", FORKLIFT_STEPS, SKATE_BASE),
    "grabber": Guide("Grabber", "addon", "grabber", GRABBER_STEPS, SKATE_BASE),
}

SNAP_FITS: Tuple[Tuple[str, str, float], ...] = (
    (r"^motor_clip_", r"^pcb$", 0.35),
    (r"^track_band_", r"^wheel_", 3.15),
    (r"^wheel_", r"^(drive_hub|axle_front)_", 1.15),
    (r"^loader_snap_", r"^loader_(arm|tower|bucket_ear|level_link)_", 0.35),
    (r"^loader_act_housing$", r"^loader_act_bearing623$", 0.35),
    (r"^loader_lock_pin$", r"^(deck|loader_saddle)$", 0.35),
    (r"^dump_snap_", r"^dump_(hinge_bracket$|body_side_)", 0.35),
    (r"^dump_act_housing$", r"^dump_act_bearing623$", 0.35),
    (r"^dump_lock_pin$", r"^(deck|dump_saddle)$", 0.35),
)

GLUED: Tuple[Tuple[str, str], ...] = (
    (r"^side_wall_", r"^end_wall_"),
    (r"^pto_clutch_cap$", r"^pto_clutch_hub$"),
    (r"^pto_clutch_hub$", r"^n20_aux$"),
    (r"^drive_hub_", r"^n20_(left|right)$"),
    (r"_act_housing$", r"_saddle$"),
    (r"_(beacon|exhaust)$", r"_roof$"),
    (r"^dump_hinge_bracket$", r"^dump_floor$"),
    (r"_peg_\d$", r"_saddle$"),
    (r"^combo_cam_ear_", r"^combo_front_carriage$"),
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
    _attach(s, "Dump attach", "dump_frame", attach)
    _pin(s, "Bed hinge", "dump_frame", "dump_bed", kin.HINGE, [[0, P.DUMP_BETA_UP_DEG]])
    x0, x1 = (kin.dump_carriage_x(t) for t in (0.0, 1.0))
    s.cmd("joint.create", type="slider", name="Dump carriage", flip=True, limits=[[r6(x1 - x0 - 1.0), 1.0]],
          a={"occurrence": "dump_frame:1", "point": [r6(x0), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]},
          b={"occurrence": "dump_carriage:1", "point": [r6(x0), 0, r6(P.V05_ACT_Z)], "z": [1, 0, 0]}, quiet=True)
    lean = kin.nose_pressure(0.0)
    at = {"point": [r6(kin.nose_x(0.0)), 0, r6(kin.HINGE[1] + P.V05_DUMP_NOSE_UP)], "z": list(NY), "x": [r6(math.sin(lean)), 0, r6(math.cos(lean))]}
    s.cmd("joint.create", type="pin_slot", name="Dump push", flip=True, a={"occurrence": "dump_bed:1", **at}, b={"occurrence": "dump_carriage:1", **at}, quiet=True)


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
