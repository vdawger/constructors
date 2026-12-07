"""Shared parameters for the Rokenbox v0 vehicle (all mm). Edit here, re-run chassis.py."""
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
