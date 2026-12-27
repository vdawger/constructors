"""Shared parameters for the Constructors vehicle (all mm). The v0.5 values are the V05_* names at the end. Edit here, then rebuild with cad/solidcraft/build.py."""
import math
IN = 25.4
# --- SendCutSend 5052-H32 0.080" bending table (sendcutsend.com/materials/5052-aluminum, bending-calculator) ---
T = 0.080 * IN            # 2.032 sheet thickness
R_IN = 0.038 * IN         # 0.965 effective inside bend radius @90
K = 0.48                  # K factor
BD = 0.116 * IN           # 2.946 bend deduction @90
DIE_W = 0.472 * IN        # 11.99 die width -> keep cut features >= DIE_W/2 from bend line
MIN_FLANGE_FLAT = 0.255 * IN    # 6.477
MIN_FLANGE_FORMED = 0.313 * IN  # 7.95
RELIEF_DEPTH = 0.138 * IN       # 3.505 (calculator table); material page says 0.150"
OSSB = T + R_IN                 # outside setback 2.997
BA = 2 * OSSB - BD              # bend allowance 3.048 (== pi/2*(R_IN+K*T))

# --- chassis (inverted U tray: top plate, side walls and end flanges bent DOWN) ---
L_O = 116.0     # outer length (x)
W_O = 68.0      # outer width (y)
H_O = 24.0      # outer flange height, measured down from top surface
Z_TOP = 30.032  # top surface of plate above ground
WALL_X = 53.0   # side walls span |x| <= WALL_X
END_Y = 29.0    # end flanges span |y| <= END_Y

# --- wheels / drivetrain ---
WHEEL_D = 30.4  # LEGO 56145 rim + 56145c02 tire
WHEEL_W = 20.0
AXLE_Z = WHEEL_D / 2          # 15.2
X_REAR = -32.0                # driven axle
X_FRONT = 48.0                # idler axle; wheelbase 80 = 10 Technic units
PITCH = 8.0                   # LEGO / Technic pitch
TECHNIC_HOLE = 4.9            # alu bearing hole for cross axle (LEGO nominal 4.8)
M3_CLR = 3.4
INSERT_HOLE = 4.0             # M3 heat-set insert pilot (printed parts)

# gear stage (printed, FDM): module 1.0, 10T pinion (x=+0.3, no undercut) : 20T gear (x=0) -> 2:1
G_MOD = 1.0
Z_PIN = 10
Z_GEAR = 20
X_PIN = +0.3
X_GEAR = 0.0
FACE = 7.0
def _inv(a): return math.tan(a) - a
def _op_center(m, z1, z2, x1, x2, alpha=math.radians(20)):
    target = 2 * math.tan(alpha) * (x1 + x2) / (z1 + z2) + _inv(alpha)
    lo, hi = alpha, math.radians(40)
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _inv(mid) < target else (lo, mid)
    return m * (z1 + z2) / 2 * math.cos(alpha) / math.cos(lo)
CENTER_DIST = _op_center(G_MOD, Z_PIN, Z_GEAR, X_PIN, X_GEAR)  # ~15.28 (positive shift on pinion only)
GEAR_Y0, GEAR_Y1 = 24.0, 31.0               # gear plane |y| range (inside wall inner face 31.97)

# N20 gearmotor envelope (generic 12 x 10 mm, gearbox 9 mm, can 15 mm, shaft D3 x 10)
N20_W, N20_H, N20_GB, N20_CAN, N20_SHAFT = 12.0, 10.0, 9.0, 15.0, 10.0
MOTOR_FACE_Y = 23.0   # gearbox front face |y|
X_MOTOR_L = X_REAR + CENTER_DIST   # left motor forward of axle  (~-16.7)
X_MOTOR_R = X_REAR - CENTER_DIST   # right motor behind axle     (-47)

# electronics placement on top plate
PCB_X0, PCB_X1, PCB_Y = -49.0, -9.0, 28.0   # vehicle PCB 40 x 56
STANDOFF_H = 14.0
PCB_T = 1.6
BATT = dict(x0=-8.5, x1=54.2, w=58.0, h=16.0)  # generic 4xAA side-by-side holder (est. envelope, verify)

# deck (printed): 14 x 9 stud grid
STUDS_X, STUDS_Y = 14, 9
DECK_LEN = 111.8
DECK_WID = 69.4
DECK_H = 22.0
STUD_D, STUD_H = 4.8, 1.7

def stud_centers():
    return [(-52 + PITCH * i, -32 + PITCH * j) for i in range(STUDS_X) for j in range(STUDS_Y)]

# --- v0.3 belt link: rear (driven) axle -> front axle, one GT2 loop per side, outboard of the side wall ---
GT2_PITCH, GT2_T = 2.0, 20
GT2_PD = GT2_T * GT2_PITCH / math.pi          # 12.732 pitch diameter
GT2_OD = GT2_PD - 0.508                         # 12.224 tip diameter (GT2 pitch-line offset 0.254)
BELT_W = 6.0
BELT_LEN = 2 * (X_FRONT - X_REAR) + math.pi * GT2_PD   # 200.0 = 100 teeth closed loop (1:1)
BELT_IN_R = GT2_OD / 2 + 0.05                  # belt modelled as a plain band: tooth tips ...
BELT_OUT_R = GT2_PD / 2 + 0.63                 # ... to belt back (~0.63 outside the pitch line)
PUL_HUB = (34.3, 36.6)    # |y| integrated spacer hub (D8) against the wall outer face (34.0)
PUL_FL0 = (36.6, 37.4)    # inner flange D16
PUL_TEETH = (37.4, 43.8)  # 6.4 wide tooth body
PUL_FL1 = (43.8, 44.6)    # outer flange D16
PUL_FL_D = 16.0
BELT_Y = (37.6, 43.6)
WHEEL_Y0 = 45.0           # wheel inner face |y| (was 35.0) -> outer track width 2*(45+20) = 130
# tensioner: printed swing arm pivoting on the existing wall Technic hole x=24 (M3 screw + nut, friction clamp),
# 623ZZ bearing (3x10x4) on an M3 screw at arm radius 8 pushes on the lower belt run
TENS_PIVOT_X, TENS_ARM_R, BRG_D, BRG_W = 24.0, 8.0, 10.0, 4.0
TENS_ARM_Y = (34.2, 36.4)
BRG_Y = (38.6, 42.6)

V04 = "v0.4"
PLY_T = 3.0
KERF = 0.15
SLOT_CLR = 0.10
LASER_BED = 300.0
SHEET_MARGIN = 4.0
PG_PRINT_BED = 180.0
PG_PRINT_MARGIN = 10.0
NEST_GAP = 2.5
BIRCH_G_CM3 = 0.70
PLA_G_CM3 = 1.24
PRINT_SOLIDITY = 0.55
AL5052_G_CM3 = 2.68

HOLE_M3 = 3.4
HOLE_M2 = 2.4
HOLE_M1_6 = 1.8
INSERT_M3 = 4.0
NUT_M3_AF = 5.5
NUT_M3_H = 2.4
BUSHING_OD = 6.0
BUSHING_HOLE = 6.1
BUSHING_FLANGE_D = 9.0
BUSHING_FLANGE_T = 0.5
PIN_D = 3.0
TECHNIC_HOLE_PLY = 4.9
THROUGH_BOSS_D = 6.0
THROUGH_BOSS_HOLE = 6.3
AXLE_BOSS_D = 9.0
AXLE_BOSS_HOLE = 9.4
AXLE_D = 4.8
AXLE_7L = 56.0

LW_Y0 = 28.0
UW_Y0 = LW_Y0 + PLY_T
BODY_HALF_W = UW_Y0 + PLY_T
END_X0 = 56.0
END_X1 = END_X0 + PLY_T
WALL_Z0 = 9.0
BASE_Z0 = 27.0
BASE_Z1 = BASE_Z0 + PLY_T
DECK_Z0 = 50.0
DECK_Z1 = DECK_Z0 + PLY_T
LW_TABS_X = (-46.0, -16.0, 14.0, 44.0)
UW_BASE_TABS_X = (-32.0, -2.0, 28.0)
UW_DECK_TABS_X = (-40.0, 0.0, 40.0)
LW_END_TAB_Z = (12.0, 20.0)
UW_END_TAB_Z = (35.0, 45.0)
BASE_END_TABS_Y = (-20.0, 20.0)
END_DECK_TABS_Y = (-20.0, 20.0)
TAB_LEN = 10.0
BULKHEAD_X = (4.0, 35.0)
BULKHEAD_BASE_TABS_Y = (-12.0, 12.0)
BULKHEAD_SIDE_TAB_Z = (14.0, 22.0)
DECK_GRID_X = tuple(-52.0 + PITCH * i for i in range(14))
DECK_GRID_Y = tuple(-24.0 + PITCH * j for j in range(7))
DECK_SCREWS = ((53.0, 28.0), (53.0, -28.0), (-53.0, 28.0), (-53.0, -28.0))
CORNER_BLOCK = 6.0
CORNER_BLOCK_Z = (46.5, DECK_Z0)

GEAR_Y_V4 = (20.3, 27.3)
MOTOR_FACE_Y_V4 = 19.0
MOTOR_FLANGE_T = 0.8
N20_FACE_HOLE_PITCH = 9.0
SPINE_Y = (UW_Y0, BODY_HALF_W)
SPINE_Z = (9.0, 24.0)
SPINE_X = (-55.5, 54.0)
SPINE_RIB_Y1 = 36.5
SPINE_RIB_X = (-22.0, 18.0)
SPINE_RIB_Z = (11.0, 20.0)
POD_WEB_Y = (15.5, MOTOR_FACE_Y_V4 + MOTOR_FLANGE_T)
POD_X = (-54.0, 0.0)
POD_THROUGH_BOSSES = {1: ((-50.0, 15.0), (-4.0, 15.0)), -1: ((-14.0, 15.0), (-6.0, 15.0), (-52.5, 23.5))}
FRONT_BLOCK_X = (40.0, 51.5)
FRONT_BLOCK_Y = (18.0, LW_Y0)
FRONT_CLAMP_BOSS = (44.0, 23.5)
TENS_PIVOT = (TENS_PIVOT_X, AXLE_Z)
TENS_BRG = (31.9, 14.0)
SHAFT_RELIEF_D = 5.0
WHEEL_HUB_Y = (WHEEL_Y0 + WHEEL_W, WHEEL_Y0 + WHEEL_W + 4.0)
WHEEL_HUB_D = 10.0
AXLE_Y = (13.0, 13.0 + AXLE_7L)

FLANGE_HOLE_DY = 16.0
FLANGE_HOLE_DZ = 4.0
FLANGE_Z = {1: 18.5, -1: 38.0}
PORT_WINDOW = (16.0, 7.0)
PORT_ENVELOPE = (15.0, 6.0, 8.0)
NUT_PLATE_HALF_Y = 20.0
NUT_PLATE_HALF_Z = 8.0
NUT_PLATE_T = 2.5

PCB_STANDOFFS = ((-46.0, 25.0), (-46.0, -25.0), (-12.0, 25.0), (-12.0, -25.0))
PCB_PARTS_H = 3.0
BATT_SCREWS = ((10.0, 0.0), (40.0, 0.0))
WIRE_HOLES = ((-30.0, 0.0, 8.0), (X_REAR + CENTER_DIST, -9.0, 6.0), (X_REAR - CENTER_DIST, 9.0, 6.0))
DECK_UI = dict(switch=(-42.0, 18.0, 10.0, 4.0), button=(-30.0, 18.0, 6.0), leds=((-22.0, 18.0), (-18.0, 18.0), (-14.0, 18.0), (-10.0, 18.0)))


SADDLE_Z0 = DECK_Z1
SADDLE_Z1 = SADDLE_Z0 + PLY_T
DECK_PIN_D = TECHNIC_HOLE_PLY
CSK_M3_D = 6.4

ACT_Z = SADDLE_Z1 + 8.5
ACT_PIN_Z = 62.5
ACT_LEAD = 0.5
ACT_SCREW_D = 3.0
ACT_SCREW_MEAN_D = 2.675
THREAD_MU = 0.20
BRG623_MU = 0.0015
DRIVE_RATIO = 100.0
DRIVE_GB_EFF = 0.55
N20_STALL_KGCM_100 = 1.75
N20_RPM_100 = 120.0
N20_STALL_A = 0.55
N20_NOLOAD_A = 0.06
N20_V_NOM = 6.0
PACK_V_SAG = 4.8
AUX_I_LIMIT = 0.6
PIN_JOINT_EFF = 0.95
ACT_MOTOR_CAN = 15.0
ACT_MOTOR_GB = 9.0
ACT_SHAFT_END = 34.0
ACT_BLOCK_A = (3.0, 42.0)
ACT_FACE_A = (24.0, 26.5)
ACT_COUPLER_A = (26.7, 37.0)
ACT_COUPLER_D = 7.5
ACT_BRG_A = (37.4, 41.4)
ACT_JAM_NUT_A = (41.6, 44.0)
ACT_SCREW_A0 = 34.4
ACT_BLOCK_HALF_W = 7.5
ACT_CAR_HALF_L = 5.5
ACT_CAR_HALF_W = 6.0
ACT_CAR_HALF_H = 4.5
ACT_BOSS_D = 5.6
ACT_KEY_W = 3.0
ACT_SLOT_W = ACT_KEY_W + 0.4
ACT_BOSS_Y1 = 8.3
ACT_LINK_Y = (8.5, 11.5)
ACT_CHEEK_Y = (11.8, 14.8)
ACT_LINK_W = 8.0
ACT_TAIL_LEN = 4.0
SWITCH_BODY = (12.8, 5.8, 6.5)
SWITCH_GAP = 0.6

LOADER_O1 = (44.0, 66.0)
LOADER_O2 = (20.0, 94.0)
LOADER_P_DOWN = (82.0, 16.0)
LOADER_Q_DOWN = (92.0, 30.0)
LOADER_ALPHA_UP_DEG = 28.0
LOADER_HORN_R = 20.0
LOADER_HORN_DEG = 120.0
LOADER_LINK_L = 38.0
LOADER_MOTOR_REAR_X = -58.5
LOADER_TOWER_Y = (30.5, 33.5)
LOADER_HUB_Y = (33.7, 36.7)
LOADER_HUB_IN_Y = 25.5
LOADER_ARM_Y = (36.7, 39.7)
LOADER_BUCKET_Y = (40.2, 43.2)
LOADER_LEVEL_Y = (43.7, 46.7)
LOADER_SADDLE_FRONT_X = (4.0, END_X1 + PLY_T)
LOADER_SADDLE_HALF_Y = 33.5
LOADER_STRIP_HALF_Y = 10.0
LOADER_MOUNT_HALF_Y = 30.0
LOADER_BRACE_X = 8.0
LOADER_BRACE_WINDOW = (17.0, 84.0)
LOADER_TOWER_X = (6.0, 54.0)
LOADER_BUCKET_BACK_OFFSET = 8.5
LOADER_BUCKET_LIP_X = 121.0
LOADER_BUCKET_Z0 = 1.0
LOADER_BUCKET_TOP_Z = 38.0
LOADER_ARM_W = 10.0
LOADER_PAYLOAD_G = 50.0
LOADER_STEPS = 6
LOADER_DECK_PINS = ((20.0, 24.0), (20.0, -24.0), (-52.0, 16.0), (-52.0, -16.0))
LEGO_AXLE_9L = 72.0

DUMP_H = (-66.0, 72.0)
DUMP_FLOOR_ABOVE_H = 6.0
DUMP_BETA_UP_DEG = 50.0
DUMP_B_ALONG = 112.0
DUMP_B_BELOW = 8.0
DUMP_LINK_L = 92.0
DUMP_MOTOR_REAR_X = 44.3
DUMP_BED_LEN = 120.0
DUMP_BED_HALF_W = 45.0
DUMP_SIDE_H = 24.0
DUMP_FRONT_H = 30.0
DUMP_RAIL_Y = (26.5, 29.5)
DUMP_RAIL_X = (-END_X1 - PLY_T, 57.0)
DUMP_FRONT_PLATE_X = 54.0
DUMP_FRONT_PLATE_TOP = 70.0
DUMP_STRIP_HALF_Y = 11.5
DUMP_STRIP_X = (-END_X1 - PLY_T, 57.0)
DUMP_REAR_PLATE = dict(half_y=32.0, z0=28.0, z1=58.0)
DUMP_EAR_Y = (22.0, 25.0)
DUMP_HINGE_LUG_Y = (18.5, 21.5)
DUMP_TAILGATE_PIVOT_UV = (-1.5, 35.0)
DUMP_PAYLOAD_G = 150.0
DUMP_STEPS = 6
DUMP_DECK_PINS = ((-52.0, 16.0), (-52.0, -16.0), (44.0, 8.0), (44.0, -8.0))

ID_PULLUP_OHM = 10_000.0
ID_TABLE = (
    ("short / fault", 0.0),
    ("reserved A", 1_000.0),
    ("reserved B", 2_200.0),
    ("front loader", 4_700.0),
    ("dump bed", 10_000.0),
    ("reserved C", 22_000.0),
    ("reserved D", 47_000.0),
    ("reserved E", 100_000.0),
    ("none (open)", float("inf")),
)
ID_TOL = 0.01

V041 = "v0.4.1"
V041_BULKHEAD_X = (37.0,)
V041_BULKHEAD_BASE_TABS = False
V041_LW_TABS_X = (-46.0, -16.0, 44.0)
V041_UW_BASE_TABS_X = (-40.0, -12.0, 46.0)

UI_WALL_SIDE = 1
UI_PCB_TOP_Z = BASE_Z1 + STANDOFF_H + PCB_T
UI_LED_Z = UI_PCB_TOP_Z + 0.7
UI_ACT_Z = UI_PCB_TOP_Z + 1.4
UI_LED_HOLE = 3.0
UI_LIGHT_PIPE_D = 3.0
UI_LIGHT_PIPE_L = PLY_T + 3.0
UI_POWER_LED_X = -40.0
UI_CH_LED_X = (-36.0, -32.0, -28.0)
UI_BUTTON_X = -23.0
UI_BUTTON_HOLE = 4.2
UI_PLUNGER_D = 4.0
UI_PLUNGER_FLANGE_D = 5.5
UI_SWITCH_X = -15.5
UI_SWITCH_SLOT = (8.0, 3.4)
UI_SWITCH_TRAVEL = 2.0
UI_KEEPOUT = dict(x=(-44.0, -11.5), y=(PCB_Y, UW_Y0), z=(UI_PCB_TOP_Z - 1.6, DECK_Z0))

BATT_CELL_D = 14.5
BATT_CELL_L = 50.5
BATT_CRADLE_X = (3.0, 35.0)
BATT_CRADLE_HALF_Y = 30.5
BATT_CRADLE_Z = (12.0, 42.8)
BATT_CRADLE_WALL = 1.2
BATT_LIP_X = (0.0, 38.0)
BATT_LIP_T = 1.5
BATT_LIP_SCREWS = ((0.0, 24.0), (0.0, -24.0))
BASE_OPENING_CLR = 0.2
LW_WINDOW_Z = (12.0, BASE_Z0)
DOOR_X = (-3.0, 36.5)
DOOR_HALF_Y = LW_Y0 - 0.2
DOOR_Z = (WALL_Z0, WALL_Z0 + PLY_T)
DOOR_TABS_Y = (-15.0, 15.0)
DOOR_TAB = (3.0, 8.0)
DOOR_SCREW = (-0.75, 0.0)
DOOR_SCREW_HEAD_H = 1.65
DOOR_LATCH_X = (-4.0, 2.6)
DOOR_LATCH_HALF_Y = 6.0
DOOR_SLOT_EAR_Z0 = 6.5
DOOR_SLIDE_BACK = 3.0
DOOR_SCREW_OUT = 40.0
DOOR_DROP = 20.0

V05 = "v0.5"
V05_PCB_Z0 = 8.6
V05_PCB_T = 1.6
V05_PCB_Z1 = V05_PCB_Z0 + V05_PCB_T
V05_PCB_CLR = 0.2
V05_WALL_Z0 = 5.6
V05_WIDEN = -3.75   # wall inner Y 31 -> 27.25 = motor face 26.75 + 0.5 (negative = narrower than the v0.5 base)
V05_MOTOR_SHIFT = 2.5
V05_WHEEL_TUCK = 9.0   # wheels this much closer to the wall: wheel inner face 2 mm from the wall outer face, no spacer discs
V05_BODY_HALF_W = BODY_HALF_W + V05_WIDEN
V05_WALL_Y0 = V05_BODY_HALF_W - PLY_T
V05_DECK_Z0 = 27.0
V05_DECK_Z1 = V05_DECK_Z0 + PLY_T
V05_SADDLE_Z0 = V05_DECK_Z1
V05_SADDLE_Z1 = V05_SADDLE_Z0 + PLY_T
V05_DZ = V05_SADDLE_Z0 - SADDLE_Z0
V05_DOCK_X = (-40.0, 48.0)
V05_DOCK_SLIDE = 6.0
V05_DOCK_NECK = 5.0
V05_DOCK_GAP = (0.3, 0.8)
V05_DOCK_HEAD_H = 4.5
V05_DOCK_CORNER = 1.5
V05_DOCK_SIDE_CLR = 0.2
V05_DOCK_DROP_CLR = 0.5
V05_DOCK_PULL_N = 50.0
V05_DOCK_LEAN_N = 20.0
V05_SIDE_DECK_TABS_X = (V05_DOCK_X[0], 0.0, V05_DOCK_X[1])
V05_END_DECK_TABS_Y = (-20.0, 20.0)
V05_SIDE_END_TAB_Z = (12.0, 20.0)
V05_PCB_SIDE_TABS_X = (-4.0, 36.0)
V05_PCB_END_TABS_Y = {1: (-16.0, 16.0), -1: (-16.5,)}

V05_MOTOR_AXIS_Z = V05_PCB_Z1 + N20_H / 2
V05_GEAR_T = 4.0
V05_X_REAR = -46.5
V05_X_FRONT = 43.5
V05_TREAD_LUGS = 18
V05_TRACK_SPANS = 11
V05_TRACK_PITCH = (V05_X_FRONT - V05_X_REAR) / V05_TRACK_SPANS
V05_TRACK_PITCH_R = V05_TREAD_LUGS * V05_TRACK_PITCH / (2 * math.pi)
V05_TRACK_LINKS = 2 * V05_TRACK_SPANS + V05_TREAD_LUGS
V05_TRACK_BAND_T = 2.4
V05_TRACK_WINDOW_CLR = 0.3
V05_TREAD_H = V05_TRACK_BAND_T
V05_TREAD_ROOT_CLR = 0.15
V05_TREAD_LUG_W = 5.0
V05_WHEEL_D = 2 * (V05_TRACK_PITCH_R + V05_TRACK_BAND_T / 2)
V05_LIFT = V05_WHEEL_D / 2 - AXLE_Z
V05_WHEEL_W = 7.0   # was 10
V05_WHEEL_Y0 = WHEEL_Y0 + V05_WIDEN - V05_WHEEL_TUCK
V05_WHEEL_Y = (V05_WHEEL_Y0, V05_WHEEL_Y0 + V05_WHEEL_W)
V05_PUL_HUB = (PUL_HUB[0] + V05_WIDEN, PUL_HUB[1] + V05_WIDEN)
V05_TRACK_BAND_Y = (V05_WHEEL_Y0 - 1.0, V05_WHEEL_Y[1] + 2.0)
V05_WHEEL_AXLE_Y1 = V05_WHEEL_Y[1] + 4.0
V05_RIM_D = V05_WHEEL_D - 5.0
V05_RIM_WEB = (V05_WHEEL_Y[0] + 2.0, V05_WHEEL_Y[1] - 2.0)   # 3 mm web on the 7 mm wheel
V05_TREAD_LUG_FRAC = (0.62, 0.42)
V05_TREAD_RING_T = 3.0
V05_WOOD_WHEEL_FLANGE_D = V05_RIM_D + 2.6
V05_WOOD_WHEEL_DISCS = 4
V05_LOADER_BUCKET_Z0 = LOADER_BUCKET_Z0 - V05_LIFT
V05_DRIVE_MOTOR_FACE_Y = 24.25 + V05_MOTOR_SHIFT
V05_AXLE_BLOCK_Y = {"front": (25.4 + V05_WIDEN, 30.9 + V05_WIDEN)}
V05_AXLE_BLOCK_HALF_X = {"front": 5.0}
V05_AXLE_BLOCK_Z1 = 20.7
V05_AXLE_Y = (21.0 + V05_WIDEN, 21.0 + V05_WIDEN - V05_WHEEL_TUCK + 48.0)
V05_MOTOR_CLIP_Y = {1: (10.0 + V05_MOTOR_SHIFT, 15.0 + V05_MOTOR_SHIFT), -1: (-15.0 - V05_MOTOR_SHIFT, -10.0 - V05_MOTOR_SHIFT)}
V05_CLIP_LEG = 1.8
V05_CLIP_TOP = 1.2
V05_LATCH_DX = 6.05 + V05_CLIP_LEG / 2
V05_LATCH_TINE = 1.4
V05_LATCH_BARB = 0.4
V05_LATCH_SLOT_CLR = 0.1
V05_LATCH_PLAY = 0.1
V05_LATCH_FLAT = 0.2
V05_LATCH_LEAD = 0.8
V05_LATCH_CHAMFER = 0.3
V05_LATCH_ROUTER_R = 0.5
V05_LATCH_ROOT_Z = V05_MOTOR_AXIS_Z + N20_H / 2 - 0.6


def v05_latch_slots():
    hx = V05_CLIP_LEG / 2 + V05_LATCH_SLOT_CLR
    c = V05_LATCH_SLOT_CLR
    return [(xm + sx * V05_LATCH_DX - hx, y0 - c, xm + sx * V05_LATCH_DX + hx, y1 + c)
            for xm in (V05_X_REAR, V05_X_FRONT) for y0, y1 in V05_MOTOR_CLIP_Y.values() for sx in (-1, 1)]


def v05_latch_numbers():
    span = V05_LATCH_ROOT_Z - (V05_PCB_Z0 - V05_LATCH_PLAY)
    deflect = V05_LATCH_BARB - V05_LATCH_SLOT_CLR
    return dict(span=span, deflect=deflect, overlap=deflect, strain=1.5 * V05_LATCH_TINE * deflect / span ** 2,
                barb_h=V05_LATCH_FLAT + V05_LATCH_LEAD)


V05_PTO_X = 4.5
V05_PTO_TEETH = 30
V05_AUX_Y = 0.0
V05_AUX_DECK_GAP = 0.3
V05_PTO_Z = V05_DECK_Z0 - N20_H / 2 - V05_AUX_DECK_GAP
V05_AUX_DIR = 1
V05_AUX_FACE_GAP = 3.0
V05_AUX_FACE_X = V05_PTO_X + V05_AUX_DIR * (V05_GEAR_T / 2 + V05_AUX_FACE_GAP)
# Aux motor lugs sit at PTO height, so its pogos are tall: YIYUAN YTC1P-8535-01 (LCSC C5221289), free 12.0, working 11.0, stroke 3.5, 100 g at 1.0 mm
V05_POGO_BACK = 1.1                  # pogo centre behind the motor end cap
V05_LUG = (0.3, 1.5, 1.7, 6.9)       # N20 lug thickness, height, length behind the cap, pitch (Pololu drawing)
V05_AUX_POGO = dict(lcsc="C5221289", free=12.0, flange_d=2.0, flange_t=0.5, barrel_d=1.5, barrel_top=8.5, plunger_d=0.9, working_drop=1.0)
V05_DRIVE_POGO = dict(lcsc="C2826549", free=5.0, flange_d=2.0, flange_t=0.5, barrel_d=1.5, barrel_top=3.5, plunger_d=0.9, travel=1.5, force_g=75.0, force_at=0.75)
V05_AUX_SHAFT_TIP_X = V05_AUX_FACE_X - V05_AUX_DIR * N20_SHAFT
V05_PTO_HUB_D = 8.0
V05_PTO_HUB_END_X = V05_AUX_SHAFT_TIP_X + V05_AUX_DIR * 0.3
V05_CLUTCH_ARMS = 3
V05_CLUTCH_GROOVES = 12
V05_CLUTCH_R = 9.5
V05_CLUTCH_ARM_W = 3.5
V05_CLUTCH_ARM_T = 1.2
V05_CLUTCH_ARC = 90.0
V05_CLUTCH_SPOKE_W = 3.0
V05_CLUTCH_DEPTH = 0.45
V05_CLUTCH_FLANK = 40.0
V05_CLUTCH_TIP = 0.2
V05_CLUTCH_CLR = 0.05
V05_CLUTCH_GAP = 0.1
V05_CLUTCH_BORE_CLR = 0.1
V05_CLUTCH_RING_IN_R = V05_CLUTCH_R + V05_CLUTCH_ARM_W / 2 + 0.25
V05_CLUTCH_CAP_R = 6.0
V05_CLUTCH_CAP_T = 0.5
V05_CLUTCH_STEP_R = 3.5
V05_CLUTCH_U_CAP = -V05_GEAR_T / 2 - V05_CLUTCH_CLR
V05_CLUTCH_U_WEB = 0.6
V05_CLUTCH_U_ARM0 = V05_CLUTCH_U_WEB + V05_CLUTCH_GAP
V05_CLUTCH_U_ARM1 = V05_CLUTCH_U_ARM0 + V05_CLUTCH_ARM_T
V05_CLUTCH_MU = (0.2, 0.3, 0.4)
V05_CLUTCH_LIFT_MARGIN = 1.5
V05_CLUTCH_MAX_FRAC = 0.8


def v05_clutch_u_tip():
    return V05_CLUTCH_U_WEB - V05_CLUTCH_DEPTH - V05_CLUTCH_CLR


def v05_clutch_angles():
    half = math.degrees(math.asin(V05_CLUTCH_SPOKE_W / 2 / V05_CLUTCH_R))
    out = []
    for k in range(V05_CLUTCH_ARMS):
        a = 90.0 + k * 360.0 / V05_CLUTCH_ARMS
        out.append(dict(spoke=a, root=a + half, nub=a + half + V05_CLUTCH_ARC, end=a + half + V05_CLUTCH_ARC + math.degrees(1.0 / V05_CLUTCH_R)))
    return out
V05_AUX_CRADLE_X = tuple(sorted(V05_PTO_X + V05_AUX_DIR * a for a in (5.0, 25.0)))
V05_PTO_TIP_R = G_MOD * (V05_PTO_TEETH / 2 + 1)
V05_PTO_DECK_SLOT = (3.0, math.sqrt(V05_PTO_TIP_R ** 2 - (V05_DECK_Z0 - V05_PTO_Z) ** 2) + 0.6)
V05_PEG_HOLE = 1.8
V05_PCB_RELIEF = (1.2, 0.7)


def v05_block_pegs():
    hx = V05_AXLE_BLOCK_HALF_X["front"] - 1.5
    yc = 0.5 * sum(V05_AXLE_BLOCK_Y["front"])
    cx0, cx1 = V05_AUX_CRADLE_X
    ya = 6.05 + V05_CLIP_LEG / 2
    return ([(V05_X_FRONT + sx * hx, side * yc) for side in (1, -1) for sx in (-1, 1)]
            + [(x, V05_AUX_Y + sy * ya) for x in (cx0 + 2.0, cx1 - 2.0) for sy in (1, -1)])


def v05_pto_slot():
    drop = V05_PTO_Z - V05_PCB_Z1
    hy = math.sqrt(max(V05_PTO_TIP_R ** 2 - drop ** 2, 0.0)) + 1.0
    hx = V05_GEAR_T / 2 + 1.0
    return (V05_PTO_X - hx, V05_AUX_Y - hy, V05_PTO_X + hx, V05_AUX_Y + hy)


def v05_pcb_rects():
    ex, ey = END_X0 - V05_PCB_CLR, V05_WALL_Y0 - V05_PCB_CLR
    adds, cuts = [(-ex, -ey, ex, ey)], [v05_pto_slot()] + v05_latch_slots()
    w, d = V05_PCB_RELIEF
    h = TAB_LEN / 2
    for x in V05_PCB_SIDE_TABS_X:
        adds.append((x - h, -V05_BODY_HALF_W, x + h, V05_BODY_HALF_W))
        cuts += [(x + sx * h if sx > 0 else x - h - w, y, x + h + w if sx > 0 else x - h, y + d) for sx in (-1, 1) for y in (-ey, ey - d)]
    for end, centres in V05_PCB_END_TABS_Y.items():
        for y in centres:
            adds.append((min(end * (ex - 1.0), end * END_X1), y - h, max(end * (ex - 1.0), end * END_X1), y + h))
            x0 = ex - d if end > 0 else -ex
            cuts += [(x0, y + h, x0 + d, y + h + w), (x0, y - h - w, x0 + d, y - h)]
    return adds, cuts


V05_ADDON_GEAR_T = 13
V05_FORK_CROWN_T = 16
V05_ADDON_CD = G_MOD * (V05_PTO_TEETH + V05_ADDON_GEAR_T) / 2
V05_ACT_Z = V05_PTO_Z + V05_ADDON_CD
V05_ACT_PIN_Z = V05_ACT_Z - 2.0
V05_SADDLE_GEAR_SLOT = (3.5, math.sqrt(V05_PTO_TIP_R ** 2 - (V05_SADDLE_Z0 - V05_PTO_Z) ** 2) + 0.7)
V05_GEAR_BLOCK_A = (3.0, 9.0)
V05_LINK_Y = (14.5, 17.5)
V05_COVER_Y0 = 9.6
V05_COVER_WALL = 1.6
V05_ADDON_HALF_Y = V05_BODY_HALF_W
V05_LOADER_TOWER_Y = (LOADER_TOWER_Y[0] + V05_WIDEN, LOADER_TOWER_Y[1] + V05_WIDEN)
V05_LOADER_STACK_CLR = 0.3
V05_LOADER_ARM_Y = (V05_LOADER_TOWER_Y[0] - V05_LOADER_STACK_CLR - PLY_T, V05_LOADER_TOWER_Y[0] - V05_LOADER_STACK_CLR)
V05_LOADER_BUCKET_Y = (LOADER_BUCKET_Y[0] + V05_WIDEN, LOADER_BUCKET_Y[1] + V05_WIDEN)
V05_LEVEL_Y = (V05_LOADER_TOWER_Y[1] + V05_LOADER_STACK_CLR, V05_LOADER_TOWER_Y[1] + V05_LOADER_STACK_CLR + PLY_T)
V05_LOADER_SADDLE_HALF_Y = V05_LOADER_TOWER_Y[1]
V05_GEAR_CHAIN = V05_ADDON_GEAR_T / V05_PTO_TEETH
V05_GEAR_EFF = 0.9
V05_MOTOR_RATIO = 50.0               # one motor everywhere (Will, 2026-12-13): N20 50:1 for drive, aux and optional front motors
V05_DRIVE_RATIO = V05_MOTOR_RATIO
V05_AUX_RATIO = V05_MOTOR_RATIO
V05_MOTOR_GB_EFF = DRIVE_GB_EFF     # one gearbox efficiency for that one motor (the 0.75 belonged to the old 10:1 aux gearbox)
V05_DRIVE_WHEEL_LOAD_SHARE = 0.25
V05_PACK_V = 4.5
V05_PACK_V_SAG = 3.9

V05_CELL_D = 10.5
V05_CELL_L = 44.5
V05_CELL_PITCH = 13.5
V05_CELL_X = tuple(-32.75 + V05_CELL_PITCH * i for i in range(3))
V05_CELL_Z = V05_PCB_Z1 + 1.2 + V05_CELL_D / 2
V05_CELL_CLIP_HALF_X = 5.5
V05_CELL_CLIP_TOL = 0.4
V05_CELL_CLIP_GAP_MIN = 1.5
V05_CELL_CLR = 0.3
V05_CELL_CLIP_Y1 = 23.6
V05_CELL_CLIP_Z1 = 20.0
V05_CELL_OPENINGS_X = ((-37.75, -1.5),)
V05_CELL_OPENING_HALF_Y = 23.5


V05_UI_LED_Z = V05_PCB_Z1 + 0.3
V05_UI_POWER_LED_Y = 19.6
V05_UI_CH_LED_Y = (5.15, 8.05, 10.95)
V05_UI_BUTTON_Y = 1.1
V05_UI_SWITCH_Y = -5.8
V05_UI_CHANNEL = (-9.7, 22.0, V05_PCB_Z0, 14.5)
V05_UI_FINGER = (9.5, 22.0)
V05_UI_MARGIN = 0.5
V05_UI_BUTTON_DEPTH = 2.6
V05_UI_MOTOR_CLR = 0.2
V05_HITCH_TONGUE_HALF_Y = 6.0
V05_HITCH_PIN_X = -70.0
V05_HITCH_PIN_HOLE = TECHNIC_HOLE_PLY
V05_HITCH_PLATE_CLR = 0.5
V05_HITCH_RAMP_CLR = 1.0
V05_LED_VIEW_ELEV_DEG = (10.0, 30.0)
V05_LED_VIEW_YAW_DEG = (-25.0, 0.0, 25.0)
V05_LED_VIEW_D = 2.0
V05_LED_VIEW_LEN = 100.0
V05_IC_BOXES = ((12.3, 15.0, 18.7, 20.0, 1.2), (28.8, 8.8, 33.8, 15.2, 1.2),
                (0.7, 18.2, 7.3, 24.8, 5.4), (27.3, 19.3, 33.9, 25.9, 5.4), (28.3, -16.4, 34.9, -9.8, 5.4))
V05_RADIO_BOX = (12.0, -30.8 - V05_WIDEN, 22.4, -16.4 - V05_WIDEN, 1.9)
V05_ANTENNA_DEPTH = 2.4
V05_ANTENNA_CLR = 10.0
V05_ANTENNA_TALL = 3.0
V05_PIN_PROTRUDE = 4.8
V05_PIN_MARGIN = 0.5

V05_FORK_COVER_TOP_Z = 62.0
V05_LOADER_PEG_X = (12.4, 43.6)
V05_LOADER_PEG_Z = 48.0
V05_LOADER_PEG_D = 5.9
V05_LOADER_PEG_SLOT = 6.2
V05_LOADER_PEG_BAR = (9.0, 42.7, 50.7)
V05_LOADER_O1 = (28.1, 62.2)
V05_LOADER_O2 = (0.0, 97.5)
V05_LOADER_P_DOWN = (83.5, 2.5)
V05_LOADER_Q_DOWN = (85.5, 31.0)
V05_LOADER_ELBOW = (69.5, 36.5)
V05_LOADER_ARM_R = 5.5
V05_LOADER_HUB_R = 7.5
V05_LOADER_LEG_R = 7.0
V05_LOADER_TOWER_X = (8.0, 36.0)
V05_LOADER_TOWER_TABS_X = (14.0, 30.0)
V05_LOADER_BRACE_X = 1.0
V05_LOADER_BUCKET_X = (91.5, 132.5)
V05_LOADER_BUCKET_TOP_Z = 34.0
V05_LOADER_CARRY_FRAC = 0.85
V05_LOADER_MIN_TRANSMISSION_DEG = 30.0
V05_LOADER_BRACE_WINDOW = (20.0, 84.0)
V05_LOADER_DRIVE_PINS = ((52.0, 8.0), (52.0, -8.0))
V05_FORK_DECK_PINS = ((52.0, 8.0), (52.0, -8.0), (-52.0, 8.0), (-52.0, -8.0))
V05_LOADER_BODY = dict(x0=-55.5, split=-25.0, half_y=25.0, hood_z=60.0, cab_z=88.0)
V05_PIVOT_D = 5.9
V05_PIVOT_HEAD = (9.0, 1.6)
V05_PIVOT_LIP = (6.5, 0.7)
V05_PIVOT_LEAD = (5.0, 1.3)
V05_PIVOT_PLAY = 0.15
V05_PIVOT_SLOT = 1.5
V05_PIVOT_FLEX = 9.0
V05_PIVOT_ROOT = 2.0
V05_PIVOT_FLAT = 2.5
V05_SPINDLE_SCREW_L = 60.0
V05_SPINDLE_CAR_HALF_W = 9.2
V05_SPINDLE_RIDE = 0.2
V05_SPINDLE_ROOF_T = 5.0
V05_SPINDLE_RAIL_W = 3.2
V05_DRIVE_PIN_LIFT = 0.2
V05_DRIVE_FOOT_Y = (11.0, 21.5)
V05_DRIVE_TAIL_FOOT_Y = 19.0
V05_DRIVE_FOOT_H = 2.0
V05_GEAR_LEAD = (0.25, 0.5)
V05_LOCK_PIN_D = 4.7
V05_LOCK_PIN_LIP = 5.3
V05_LOCK_PIN_RAMP = 0.6
V05_LOCK_PIN_FLAT = 1.9
V05_LOCK_PIN_SLOT = 1.4
V05_LOCK_PIN_FLEX = 8.0
V05_LOCK_PIN_COLLAR = (9.0, 1.6)
V05_LOCK_PIN_RING = (13.0, 7.5)
V05_SLIDE_MU = 0.3
V05_DUMP_HINGE = (-58.0, 39.5)
V05_DUMP_HUB_R = 6.1
V05_DUMP_NOSE_UP = 13.5
V05_DUMP_NOSE_R = 3.0
V05_DUMP_POST_L = 8.0
V05_DUMP_LEAN_DEG = 38.0
V05_DUMP_RAISED_X = 12.4
V05_DUMP_SCREW_L = 40.0
V05_DUMP_DRIVE_PINS = ((34.6, 8.0), (34.6, -8.0))
V05_DUMP_BAR_Y = (19.4, 25.4)
V05_DUMP_BAR_TOP = 41.0
V05_DUMP_LEG_Y = (22.45, 25.45)
V05_DUMP_PLATE_T = 3.0
V05_DUMP_PLATE_X1 = -46.0
V05_DUMP_PLATE_NOTCH = (-57.0, 8.0)
V05_DUMP_SIDE_Y = (25.75, 28.75)
V05_DUMP_SADDLE_HALF_Y = 29.75
V05_DUMP_FRAME_TOP = 56.8
V05_DUMP_BED_X = (-63.0, 57.0)
V05_DUMP_BED_Z = (57.0, 83.0)
V05_DUMP_HEAD_TOP = 91.0
V05_DUMP_CAB = dict(x0=59.5, x1=85.0, z0=18.0, z1=84.0)
V05_PEG_D = 4.7
V05_PEG_BELOW = 1.0

V05_COMBO_HINGE_LIFT = 1.0
V05_COMBO_REAR_PLATE_Z0 = 14.5
V05_COMBO_REAR_PLATE_HALF_Y = DUMP_REAR_PLATE["half_y"] + V05_WIDEN
V05_COMBO_O = (42.5, 51.0)
V05_COMBO_SCOOP_DEG = 112.0
V05_COMBO_PIN_R = 6.0
V05_COMBO_SCOOP_C = (70.5, 4.0 - V05_LIFT)
V05_COMBO_SCOOP_LEN = 38.0
V05_COMBO_SCOOP_BACK_H = 22.0 + V05_LIFT
V05_COMBO_RAIL_Y = (V05_WALL_Y0, V05_ADDON_HALF_Y)
V05_COMBO_ARM_Y = (V05_COMBO_RAIL_Y[0] - 0.6 - PLY_T, V05_COMBO_RAIL_Y[0] - 0.6)
V05_COMBO_SCOOP_SIDE_Y = (V05_COMBO_ARM_Y[0] - PLY_T, V05_COMBO_ARM_Y[0])
V05_COMBO_BED_SIDE_Y = (V05_COMBO_ARM_Y[0] - 0.2 - PLY_T, V05_COMBO_ARM_Y[0] - 0.2)
V05_COMBO_BED_LINK_Y = (V05_COVER_Y0 + V05_COVER_WALL + 0.4, V05_COVER_Y0 + V05_COVER_WALL + 0.4 + PLY_T)
V05_COMBO_LUG_Y = (V05_COMBO_BED_LINK_Y[1] + 0.3, V05_COMBO_BED_LINK_Y[1] + 0.3 + PLY_T)
V05_COMBO_EAR_Y = (V05_COMBO_LUG_Y[1] + 0.3, V05_COMBO_LUG_Y[1] + 0.3 + PLY_T)
V05_COMBO_CAB_HALF_Y = V05_COMBO_EAR_Y[0] - 0.5 + PLY_T
V05_COMBO_NOSE_HALF_Y = V05_COMBO_ARM_Y[0] - 0.6
V05_COMBO_NOSE_X0 = 44.0
V05_COMBO_ARM_ELBOW = (64.0, 44.0)
V05_COMBO_EAR_Z = (39.5, 50.8)
V05_COMBO_SADDLE_HALF_Y = V05_ADDON_HALF_Y
V05_COMBO_SADDLE_FRONT_X = 68.5
V05_COMBO_RAIL_X = (-57.0, 40.5)
V05_COMBO_RAIL_TABS_X = (-45.0, -15.0, 15.0)
V05_COMBO_REAR_X = (-46.0, -7.8)
V05_COMBO_FRONT_X0 = 19.3
V05_COMBO_BED_FRONT_X1 = 49.5
V05_COMBO_BED_WING_X = (-50.0, 20.0)
V05_COMBO_RIM_DROP = 2.5
V05_COMBO_LUG = (7.0, 38.5)
V05_COMBO_BED_DWELL = 4.0
V05_COMBO_MIN_BED_DWELL = 3.0
V05_COMBO_CROSSBAR_X = (-1.0, 5.5)
V05_COMBO_DECK_PINS = ((-44.0, 8.0), (-44.0, -8.0), (52.0, 8.0), (52.0, -8.0))

V05_FORK_SCREW_X = 60.0
V05_FORK_LIFT = 60.0
V05_FORK_CROWN_R = (7.5, 9.5)
V05_FORK_CROWN_SLICES = 4
V05_FORK_CROWN_SWEEP_DEG = 45.0
V05_FORK_CROWN_STEP_DEG = 0.25
V05_FORK_GEAR_CLR = 0.1
V05_FORK_CROWN_DISC_T = 3.0
V05_FORK_CROWN_HUB = (9.0, 3.0)
V05_FORK_MESH_CLR = 0.25
V05_FORK_FOOT_D = 10.0
V05_FORK_TAIL_X = (44.0, 48.0)
V05_FORK_RAIL_Y = (9.6, 11.5)
V05_FORK_MAST_X = (47.0, 69.0)
V05_FORK_MAST_Y = (12.0, 15.0)
V05_FORK_MAST_TABS_X = (51.0, 66.0)
V05_FORK_TAB_HALF = 2.5
V05_FORK_BRIDGE = 4.0
V05_FORK_PEG_D = 3.9
V05_FORK_SLOT_W = 4.2
V05_FORK_CAR_X0 = 53.0
V05_FORK_CAR_HALF_Y = 11.4
V05_FORK_CAR_H = 20.0
V05_FORK_PEG_DZ = (4.0, 16.0)
V05_FORK_CAR_CLR = 0.5
V05_FORK_TIE_CLR = 1.0
V05_FORK_BACK_GAP = 0.9
V05_FORK_BACK_HALF_Y = 31.0
V05_FORK_BACK_BOLT = (7.0, 14.0)
V05_FORK_WHEEL_CLR = 1.0
V05_FORK_BACK_Z0 = 1.0 - V05_LIFT
V05_FORK_TINE_Y = (8.0, 11.0)
V05_FORK_TINE_Y_OUTER = (26.5, 29.5)
V05_FORK_TINE_L = 47.0
V05_FORK_TINE_T = 3.0
V05_FORK_SHANK_L = 7.0
V05_FORK_SHANK_Z1 = 40.0

V05_AXLE_AF = 9.0
V05_AXLE_JOURNALS = {"front": ((25.2 + V05_WIDEN, 34.32 + V05_WIDEN, 7.0),)}
V05_DRIVE_HUB_D = 7.0
V05_RIM_HUB_Y0 = V05_WALL_Y0 + PLY_T + 0.62   # shoulder 0.32 off the wall (0.31 after the 0.01 join overlap)
V05_JOURNAL_CLR = 0.7   # 0.35 mm radial: measures 0.34 after hole faceting
V05_WALL_AXLE_HOLE = 7.0 + V05_JOURNAL_CLR
V05_HEX_BORE = V05_AXLE_AF + 0.2
V05_RIM_HUB_D = 17.0
V05_SNAP_W = 2.0
V05_SNAP_Y = V05_WHEEL_AXLE_Y1 - 1.5 - V05_SNAP_W / 2
V05_SNAP_CORE_D = V05_AXLE_AF - 1.0
V05_SNAP_RIDGE_CLR = 0.15
V05_N20_D_BORE = (1.53, 1.03)
V05_LEGO_ADAPTER_STUB = 8.0
V05_RUN_MU = 1.0
V05_DECK_PRESS_N = 50.0
V05_WHEEL_PRESS_N = 12.5
V05_SF_STALL = 1.5
V05_SF_RUN = 4.0
V05_SF_SLIP = 2.0
V05_ETCH_DEPTH = 0.4
V05_ETCH_MARGIN = 1.2
V05_COVER_TOP_Z = 53.0
V05_COVER_CLR = 0.6
V05_COVER_VENTS = 5
V05_BODY_PEG_D = 3.0
V05_BODY_PEG_HOLE = 3.3
