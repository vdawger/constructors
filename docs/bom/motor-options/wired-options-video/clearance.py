from __future__ import annotations

import os
import sys
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "cad", "solidcraft", "gen"))
sys.path.insert(0, os.path.join(ROOT, "cad"))

import params as P

LUG = 25.6 - 9.0 - 15.0
BLOB_OVER = 0.4
WIRE_OD = 1.0
BEND_IN_R = 2.0
PLUG_L = 6.0
CRIMP_LEAD = 2.0
DFROBOT_SOCKET = 5.9
CLEAR = 0.5
POGO_BACK = 1.1
POGO_PAD = 2.4
POGO_FLANGE_R = 1.0
SHIFT_STEP = 0.25

SIDEWAYS = LUG + BLOB_OVER
STRAIGHT = LUG + BLOB_OVER + WIRE_OD
STRAIGHT_WORST = LUG + BLOB_OVER + BEND_IN_R + WIRE_OD
PLUG_INLINE = LUG + BLOB_OVER + CRIMP_LEAD + PLUG_L
DFROBOT = DFROBOT_SOCKET + WIRE_OD + BEND_IN_R + WIRE_OD

LEN = P.N20_GB + P.N20_CAN
FACE = P.V05_DRIVE_MOTOR_FACE_Y
CAP_Y = FACE - LEN
GAP = 2 * CAP_Y
WALL_IN = P.V05_WALL_Y0
CLIP_TOP = P.V05_MOTOR_AXIS_Z + 5.0 + P.V05_CLIP_TOP
CLIP_SIDE_GAP = 6.05 - P.N20_W / 2
HUB_CYL = P.V05_RIM_HUB_Y0 - 0.3 - (FACE + 0.3)
M3_CAP_X = P.V05_AUX_FACE_X + P.V05_AUX_DIR * LEN
M3_LEAD_Z = (P.V05_PTO_Z - 1.0, P.V05_PTO_Z + 1.0)
M4_TOP = P.V05_PCB_Z1 + P.N20_H
M4_X0 = P.V05_X_FRONT - P.N20_W / 2
END_WALL_IN = P.END_X0


def ceil_step(x: float) -> float:
    n = int(x / SHIFT_STEP)
    return n * SHIFT_STEP if abs(n * SHIFT_STEP - x) < 1e-9 else (n + 1) * SHIFT_STEP


@dataclass
class Row:
    name: str
    per_motor: float

    @property
    def needed(self) -> float:
        return 2 * self.per_motor + CLEAR

    @property
    def short(self) -> float:
        return max(0.0, self.needed - GAP)

    @property
    def clearance_now(self) -> float:
        return GAP - 2 * self.per_motor

    @property
    def shift_each(self) -> float:
        return ceil_step(self.short / 2)

    @property
    def face_after(self) -> float:
        return FACE + self.shift_each

    @property
    def wall_gap_after(self) -> float:
        return WALL_IN - self.face_after

    @property
    def fits_by_moving(self) -> bool:
        return self.wall_gap_after >= CLEAR

    @property
    def clearance_after(self) -> float:
        return GAP + 2 * self.shift_each - 2 * self.per_motor


ROWS = [
    Row("Bare lugs (option A tabs, no lead)", LUG),
    Row("Option 1 leads, straight out the back (bend starts at the lug)", STRAIGHT),
    Row("Option 1 leads, straight out, lead leaves the blob before its bend", STRAIGHT_WORST),
    Row("Option 2 leads, straight out the back, plug at a header elsewhere", STRAIGHT),
    Row("Option 2 plug in line right behind the cap", PLUG_INLINE),
    Row("DFRobot 3176 style socket on the motor, plug mated", DFROBOT),
    Row("Fix (b): leads turned sideways right at the cap (both options)", SIDEWAYS),
]
RECOMMENDED = ROWS[-1]
X_STAGGER = P.N20_W + CLEAR


def table() -> str:
    head = "| Exit | Per motor behind cap (mm) | Needed gap (mm) | CAD gap (mm) | Clearance at CAD gap (mm) | Short (mm) | Move each outboard (mm) | Face Y after | Face to wall (mm) | Fits? |"
    rows = [head, "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in ROWS:
        rows.append(f"| {r.name} | {r.per_motor:.1f} | {r.needed:.1f} | {GAP:.1f} | {r.clearance_now:+.1f} | {r.short:.1f} | {r.shift_each:.2f} | "
                    f"{r.face_after:.2f} | {r.wall_gap_after:.2f} | {'yes' if r.fits_by_moving else 'no'} |")
    return "\n".join(rows)


def facts() -> dict[str, float]:
    return {"gap": GAP, "cap_y": CAP_Y, "face": FACE, "wall_in": WALL_IN, "clip_side_gap": CLIP_SIDE_GAP, "clip_top": CLIP_TOP,
            "deck_z0": P.V05_DECK_Z0, "headroom_over_clip": P.V05_DECK_Z0 - CLIP_TOP, "hub_cyl": HUB_CYL,
            "hub_cyl_after": HUB_CYL - RECOMMENDED.shift_each, "m3_cap_x": M3_CAP_X, "m3_to_end_wall": END_WALL_IN - M3_CAP_X,
            "m3_to_m4": M4_X0 - M3_CAP_X, "m3_lead_z0": M3_LEAD_Z[0], "m4_top": M4_TOP, "x_stagger": X_STAGGER,
            "max_shift_each": WALL_IN - CLEAR - FACE, "pogo_pad_gap": 2 * (CAP_Y - POGO_BACK) - POGO_PAD,
            "pogo_flange_to_cap": POGO_BACK - POGO_FLANGE_R, "pogo_min_cap_y": POGO_BACK + POGO_PAD / 2 + CLEAR / 2}


if __name__ == "__main__":
    print(table())
    for k, v in facts().items():
        print(f"{k} = {v:.2f}")
