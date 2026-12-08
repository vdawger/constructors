import g2
import kin
import params as P
from sc import Script

Z = P.V05_ACT_Z
ZP = P.V05_ACT_PIN_Z
Z0 = P.V05_SADDLE_Z1
PRINTED = "#2f7fc1"
ACCENT = "#f2b705"
STEEL = "#9aa1ab"


class Drive:
    def __init__(self, direction: int, x_lo: float, x_hi: float, prefix: str):
        self.g = P.V05_PTO_X
        self.d = direction
        self.x_lo = x_lo
        self.x_hi = x_hi
        self.p = prefix

    def x(self, a: float) -> float:
        return self.g + self.d * a

    def xs(self, a0: float, a1: float):
        x0, x1 = self.x(a0), self.x(a1)
        return min(x0, x1), max(x0, x1)

    def block_xs(self):
        a0, a1 = P.V05_GEAR_BLOCK_A
        return self.xs(-a1, -a0)

    def tail_xs(self):
        if self.d > 0:
            x0 = self.x_hi + P.ACT_CAR_HALF_L + 1.0
            return x0, x0 + P.ACT_TAIL_LEN
        x1 = self.x_lo - P.ACT_CAR_HALF_L - 1.0
        return x1 - P.ACT_TAIL_LEN, x1

    def emit_fixed(self, s: Script, group: str) -> None:
        p = self.p
        hw = P.ACT_BLOCK_HALF_W
        bx0, bx1 = self.block_xs()
        b = f"{p}_gear_block"
        s.box(b, bx0, -hw, Z0, bx1, hw, Z + 6.5, color=PRINTED, group=group)
        a0, a1 = P.V05_GEAR_BLOCK_A
        c0, c1 = self.xs(-(a0 + 1.0), -(a0 + 1.0 + P.BRG_W))
        s.cyl_x(b, 0, Z, P.BRG_D + 0.1, c0, c1, op="cut")
        s.cyl_x(b, 0, Z, 3.6, bx0 - 0.1, bx1 + 0.1, op="cut")
        s.cyl_z(b, 0.5 * (bx0 + bx1), 0, P.HOLE_M3, Z0 - 0.1, Z - 5.2, op="cut")
        b = f"{p}_bearing623"
        s.cyl_x(b, 0, Z, P.BRG_D, c0 + 0.05, c1 - 0.05, color=STEEL, group=group)
        s.cyl_x(b, 0, Z, 3.0, c0 - 0.1, c1 + 0.1, op="cut")
        gt = P.V05_GEAR_T
        b = f"{p}_gear16"
        prof = [g2.rot(q, (0, 0), kin.addon_rot()) for q in g2.involute_gear(P.G_MOD, P.V05_ADDON_GEAR_T, 0.0)]
        prof = [(gy, Z + gz) for gy, gz in prof]
        s.prism(b, {"origin": [self.g - gt / 2, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [prof], t=gt, color=ACCENT, group=group)
        s.cyl_x(b, 0, Z, 3.2, self.g - gt / 2 - 0.1, self.g + gt / 2 + 0.1, op="cut")
        n0, n1 = self.xs(-gt / 2 - 0.1, -gt / 2 + P.NUT_M3_H + 0.1)
        s.cut_prism(b, {"origin": [n0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(0, Z, P.NUT_M3_AF + 0.15)], t=n1 - n0)
        b = f"{p}_screw_m3"
        sx0, sx1 = self.screw_span()
        s.cyl_x(b, 0, Z, 2.9, sx0, sx1, color=STEEL, group=group)
        for suffix, (tx0, tx1) in self.tails():
            b = f"{p}_tail_block{suffix}"
            s.box(b, tx0, -6.0, Z0, tx1, 6.0, Z + 5.0, color=PRINTED, group=group)
            s.cyl_x(b, 0, Z, 3.4, tx0 - 0.1, tx1 + 0.1, op="cut")
            s.cyl_z(b, 0.5 * (tx0 + tx1), 0, P.HOLE_M3, Z0 - 0.1, Z - 3.0, op="cut")

    def tails(self):
        return [("", self.tail_xs())]

    def screw_span(self):
        bx0, bx1 = self.block_xs()
        tx0, tx1 = self.tail_xs()
        return (bx0, tx1 - 0.5) if self.d > 0 else (tx0 + 0.5, bx1)

    def slot(self):
        hw = P.ACT_SLOT_W / 2
        return (self.x_lo - P.ACT_CAR_HALF_L, -hw, self.x_hi + P.ACT_CAR_HALF_L, hw)

    def gear_slot(self):
        gx, gy = P.V05_SADDLE_GEAR_SLOT
        return (self.g - gx, -gy, self.g + gx, gy)

    def saddle_holes(self):
        bx0, bx1 = self.block_xs()
        return [(0.5 * (bx0 + bx1), 0.0, P.HOLE_M3)] + [(0.5 * (tx0 + tx1), 0.0, P.HOLE_M3) for _, (tx0, tx1) in self.tails()]

    def emit_carriage(self, s: Script, xc: float, group: str) -> None:
        hl, hw, hh = P.ACT_CAR_HALF_L, P.ACT_CAR_HALF_W, P.ACT_CAR_HALF_H
        b = f"{self.p}_carriage"
        s.box(b, xc - hl, -hw, Z - hh, xc + hl, hw, Z + hh, color=ACCENT, group=group)
        for sg in (-1, 1):
            s.cyl_y(b, xc, ZP, P.ACT_BOSS_D, sg * (hw - 0.1), sg * P.V05_BOSS_Y1, op="join")
        kw = P.ACT_KEY_W / 2
        s.box(b, xc - hl + 1.5, -kw, P.V05_SADDLE_Z0 + 0.4, xc + hl - 1.5, kw, Z - hh + 0.01, op="join")
        s.cyl_x(b, 0, Z, 3.4, xc - hl - 0.1, xc + hl + 0.1, op="cut")
        s.cut_prism(b, {"origin": [xc - 1.3, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(0, Z, P.NUT_M3_AF + 0.15)], t=2.6)
        s.cyl_y(b, xc, ZP, 2.5, -P.V05_BOSS_Y1 - 0.1, P.V05_BOSS_Y1 + 0.1, op="cut")

    def gear_gap(self) -> float:
        half = P.V05_GEAR_T / 2
        if self.d > 0:
            return (self.x_lo - P.ACT_CAR_HALF_L) - (self.g + half)
        return (self.g - half) - (self.x_hi + P.ACT_CAR_HALF_L)
