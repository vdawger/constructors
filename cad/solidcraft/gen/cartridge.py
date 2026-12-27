import math
from typing import List, Tuple

import hw
import kin
import params as P
from flats import Rect
from sc import Script

Z = P.V05_ACT_Z
Z0 = P.V05_SADDLE_Z1
G = P.V05_PTO_X
ACCENT = "#f2b705"
STEEL = "#9aa1ab"
HOUSING = "#3b4046"
HEAD_D, HEAD_H = 5.6, 1.8
BORE = 6.2
BRG_BORE = P.BRG_D + 0.1
BRG_MOUTH = P.BRG_D - 0.3
SCREW_BORE = 3.4
SCREW_MOUTH = 3.2
BLOCK_X = (G - 10.0, G - 3.0)
BRG_X = (G - 8.0, G - 8.0 + P.BRG_W)
BRG_CLR = 0.05
GEAR_X = (G - P.V05_GEAR_T / 2, G + P.V05_GEAR_T / 2)
GEAR_TOP = Z + P.G_MOD * (P.V05_ADDON_GEAR_T / 2 + 1)
ROOF_Z = (GEAR_TOP + P.V05_COVER_CLR, GEAR_TOP + P.V05_COVER_CLR + P.V05_SPINDLE_ROOF_T)
Y0 = P.V05_COVER_Y0
Y1 = Y0 + P.V05_COVER_WALL
CAR_HL = P.ACT_CAR_HALF_L
CAR_TOP = Z + P.ACT_CAR_HALF_H
CAR_NOTCH = (3.2, 5.2)
TAIL_GAP = 0.5
PAD_Y = 5.6
PAD_TOP = Z0 + 6.0
SLOT_CLR = 0.6
NUT_AF = P.NUT_M3_AF + 0.15


def _nut_yz(af: float) -> List[Tuple[float, float]]:
    r = af / math.sqrt(3)
    return [(r * math.cos(math.radians(60 * k)), Z + r * math.sin(math.radians(60 * k))) for k in range(6)]


def _yz(x: float):
    return {"origin": [x, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}


def _nut(s: Script, body: str, x0: float, group: str) -> None:
    s.prism(body, _yz(x0), [_nut_yz(P.NUT_M3_AF)], t=P.NUT_M3_H, color=STEEL, group=group)
    s.cyl_x(body, 0, Z, 3.0, x0 - 0.1, x0 + P.NUT_M3_H + 0.1, op="cut")


class Cartridge:
    def __init__(self, prefix: str, x_lo: float, x_hi: float, peg_z: float, peg_d: float, bar: Tuple[float, float, float],
                 reach: Tuple[float, float], pins: Tuple[Tuple[float, float], ...], screw_l: float = P.V05_SPINDLE_SCREW_L,
                 foot_y: float = P.V05_DRIVE_FOOT_Y[1]):
        self.p = prefix
        self.x_lo = x_lo
        self.x_hi = x_hi
        self.peg_z = peg_z
        self.peg_d = peg_d
        self.bar = bar
        self.reach = reach
        self.pins = pins
        self.screw_l = screw_l
        self.foot_y = foot_y
        self.tail = (x_hi + CAR_HL + TAIL_GAP, BRG_X[0] + screw_l + 0.4)

    def check(self) -> None:
        gap = self.x_lo - CAR_HL - GEAR_X[1]
        if gap < 0.3:
            raise SystemExit(f"{self.p} carriage reaches the gear: gap {gap:.2f} mm")
        if self.tail[1] - self.tail[0] < P.ACT_TAIL_LEN:
            raise SystemExit(f"{self.p} tail is only {self.tail[1] - self.tail[0]:.2f} mm long: use a longer spindle screw")
        if self.bar[2] > ROOF_Z[0] - 0.4:
            raise SystemExit(f"{self.p} peg bar rubs on the housing roof")
        for x, _ in self.pins:
            if x < self.tail[0] - P.V05_PEG_D / 2:
                raise SystemExit(f"{self.p} pin at x {x} is not under the tail block")

    def gear_slot(self) -> Rect:
        gx, gy = P.V05_SADDLE_GEAR_SLOT
        return (G - gx - P.V05_DOCK_SLIDE, -gy, G + gx, gy)

    def emit_spindle(self, s: Script, group: str) -> None:
        p = self.p
        b = f"{p}_bearing623"
        s.cyl_x(b, 0, Z, P.BRG_D, *BRG_X, color=STEEL, group=group)
        s.cyl_x(b, 0, Z, 3.0, BRG_X[0] - 0.1, BRG_X[1] + 0.1, op="cut")
        b = f"{p}_gear{P.V05_ADDON_GEAR_T}"
        hw.lead_gear_x(s, b, P.V05_ADDON_GEAR_T, (0.0, Z), kin.addon_rot(), *GEAR_X, ACCENT, group)
        s.cyl_x(b, 0, Z, 5.2, BRG_X[1], GEAR_X[0] + 0.01, op="join")
        s.cyl_x(b, 0, Z, 3.2, BRG_X[1] - 0.1, GEAR_X[1] + 0.1, op="cut")
        s.cut_prism(b, _yz(GEAR_X[1] - P.NUT_M3_H - 0.1), [_nut_yz(NUT_AF)], t=P.NUT_M3_H + 0.2)
        _nut(s, f"{p}_gear_nut", GEAR_X[1] - P.NUT_M3_H - 0.1, group)
        b = f"{p}_screw_m3"
        s.cyl_x(b, 0, Z, HEAD_D, BRG_X[0] - HEAD_H, BRG_X[0], color=STEEL, group=group)
        s.cyl_x(b, 0, Z, 2.9, BRG_X[0] - 0.01, BRG_X[0] + self.screw_l, op="join")

    def emit_carriage(self, s: Script, xc: float, group: str) -> None:
        b = f"{self.p}_carriage"
        hw = P.V05_SPINDLE_CAR_HALF_W
        z0 = Z0 + P.V05_SPINDLE_RIDE
        nx, ny = CAR_NOTCH
        s.box(b, xc - CAR_HL, -hw, z0, xc + nx, hw, CAR_TOP, color=ACCENT, group=group)
        s.box(b, xc + nx - 0.01, -ny, z0, xc + CAR_HL, ny, CAR_TOP, op="join")
        self._reach(s, b, xc)
        s.cyl_x(b, 0, Z, SCREW_BORE, xc - CAR_HL - 0.1, xc + CAR_HL + 0.1, op="cut")
        t = P.NUT_M3_H + 0.2
        s.cut_prism(b, _yz(xc - t / 2), [_nut_yz(NUT_AF)], t=t)
        half = NUT_AF / math.sqrt(3)
        s.box(b, xc - t / 2, -half, Z0 - 0.1, xc + t / 2, half, Z, op="cut")
        _nut(s, f"{self.p}_carriage_nut", xc - P.NUT_M3_H / 2, group)

    def _reach(self, s: Script, b: str, xc: float) -> None:
        w, bz0, bz1 = self.bar
        y0, y1 = self.reach
        s.box(b, xc - w / 2, -y0, bz0, xc + w / 2, y0, bz1, op="join")
        s.cyl_y(b, xc, self.peg_z, self.peg_d, -y1, y1, op="join")

    def emit_housing(self, s: Script, group: str) -> None:
        b = f"{self.p}_housing"
        tx0, tx1 = self.tail
        zi, zt = ROOF_Z
        s.box(b, BLOCK_X[0], -Y1, Z0, tx1, Y1, zt, color=HOUSING, group=group)
        s.box(b, BLOCK_X[1], -Y0, Z0 - 0.1, tx0, Y0, zi, op="cut")
        w, bz0, _ = self.bar
        open_x0 = self.x_lo - w / 2 - SLOT_CLR
        window = Y1 - P.V05_SPINDLE_RAIL_W
        s.box(b, open_x0, -Y1 - 0.1, bz0 - SLOT_CLR, tx0, Y1 + 0.1, zi, op="cut")
        s.box(b, GEAR_X[1], -Y1 - 0.1, Z0 - 0.1, tx0, Y1 + 0.1, bz0, op="cut")
        s.box(b, open_x0, -window, zi - 0.1, tx0, window, zt + 0.1, op="cut")
        for sg in (1, -1):
            s.box(b, tx0 - 2.4, sg * PAD_Y, Z0, tx0 + 0.01, sg * (Y0 + 0.01), PAD_TOP, op="join")
        self._drop_in(s, b, BORE, BORE, BLOCK_X[0] - 0.1, BLOCK_X[1] + 0.1)
        self._drop_in(s, b, BRG_BORE, BRG_MOUTH, BRG_X[0] - BRG_CLR, BRG_X[1] + BRG_CLR)
        self._drop_in(s, b, SCREW_BORE, SCREW_MOUTH, tx0 - 0.1, tx1 + 0.1)
        half = math.sqrt(P.V05_PTO_TIP_R ** 2 - Y0 ** 2)
        gh = P.V05_GEAR_T / 2 + P.V05_COVER_CLR
        s.box(b, G - gh, -Y1 - 0.1, Z0 - 0.1, G + gh, Y1 + 0.1, P.V05_PTO_Z + half + P.V05_COVER_CLR, op="cut")
        self._feet(s, b, BLOCK_X[0], G - P.V05_GEAR_T / 2 - 1.7, self.foot_y)
        self._feet(s, b, tx0, tx1, P.V05_DRIVE_TAIL_FOOT_Y)
        s.cyl_x(b, 0, P.V05_PTO_Z, 2 * (P.V05_PTO_TIP_R + P.V05_COVER_CLR), BLOCK_X[0] - 0.1, G - gh + 0.01, op="cut")
        for x, y in self.pins:
            s.cyl_z(b, x, y, P.V05_PEG_D, P.V05_SADDLE_Z0 + P.V05_DRIVE_PIN_LIFT, Z0 + 0.01, op="join")

    def _feet(self, s: Script, b: str, x0: float, x1: float, y1: float) -> None:
        y0, h = P.V05_DRIVE_FOOT_Y[0], P.V05_DRIVE_FOOT_H
        for sg in (1, -1):
            s.join_prism(b, _yz(x0), [[(sg * y, z) for y, z in ((y0, Z0), (y1, Z0), (y1, Z0 + h), (y0, Z0 + h + y1 - y0))]], t=x1 - x0)

    def _drop_in(self, s: Script, b: str, bore: float, mouth: float, x0: float, x1: float) -> None:
        s.cyl_x(b, 0, Z, bore, x0, x1, op="cut")
        s.box(b, x0, -mouth / 2, Z0 - 0.1, x1, mouth / 2, Z, op="cut")

