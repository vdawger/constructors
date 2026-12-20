from typing import Tuple

import g2
import kin
import params as P
from sc import PRINTED, Script

Z = P.V05_ACT_Z
ZP = P.V05_ACT_PIN_Z
Z0 = P.V05_SADDLE_Z1
ACCENT = "#f2b705"
STEEL = "#9aa1ab"
COVER = "#3b4046"
TAIL_HALF_W = 6.0


class Drive:
    def __init__(self, direction: int, x_lo: float, x_hi: float, prefix: str, zp: float = ZP, cover_top: float = P.V05_COVER_TOP_Z,
                 link_y: Tuple[float, float] = P.V05_LINK_Y):
        self.link_y = link_y
        self.g = P.V05_PTO_X
        self.zp = zp
        self.cover_top = cover_top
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
        b = f"{p}_gear{P.V05_ADDON_GEAR_T}"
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
            s.box(b, tx0, -TAIL_HALF_W, Z0, tx1, TAIL_HALF_W, Z + 5.0, color=PRINTED, group=group)
            s.cyl_x(b, 0, Z, 3.4, tx0 - 0.1, tx1 + 0.1, op="cut")
            s.cyl_z(b, 0.5 * (tx0 + tx1), 0, P.HOLE_M3, Z0 - 0.1, Z - 3.0, op="cut")

    def tails(self):
        return [("", self.tail_xs())]

    def cover_slots(self):
        r = P.ACT_BOSS_D / 2 + P.V05_COVER_CLR
        return [(self.x_lo - r, self.x_hi + r, min(Z - P.V05_COVER_CLR, self.zp - r), self.zp + r)]

    def pto_slot(self):
        gh = P.V05_GEAR_T / 2 + P.V05_COVER_CLR
        return (self.g - gh, self.g + gh, Z0 - 0.1, P.V05_PTO_Z + P.V05_PTO_TIP_R + P.V05_COVER_CLR)

    def cover_xs(self):
        c = P.V05_COVER_CLR / 3
        ends = [self.block_xs()] + [t for _, t in self.tails()]
        return min(a for a, _ in ends) - c - P.V05_COVER_WALL, max(b for _, b in ends) + c + P.V05_COVER_WALL

    def emit_cover(self, s: Script, group: str) -> None:
        b = f"{self.p}_cover"
        w, y0, zt = P.V05_COVER_WALL, P.V05_COVER_Y0, self.cover_top
        y1 = y0 + w
        x0, x1 = self.cover_xs()
        s.box(b, x0, -y1, Z0, x1, y1, zt + w, color=COVER, group=group)
        s.box(b, x0 + w, -y0, Z0 - 0.1, x1 - w, y0, zt, op="cut")
        for sx0, sx1, sz0, sz1 in self.cover_slots() + [self.pto_slot()]:
            s.box(b, sx0, -y1 - 0.1, sz0, sx1, y1 + 0.1, sz1, op="cut")
        c = P.V05_COVER_CLR / 3
        for (bx0, bx1), hw in [(self.block_xs(), P.ACT_BLOCK_HALF_W)] + [(t, TAIL_HALF_W) for _, t in self.tails()]:
            for sg in (1, -1):
                s.box(b, bx0 + 0.3, sg * (hw + c), Z0 + 1.0, bx1 - 0.3, sg * (y0 + 0.01), zt + 0.01, op="join")
        gx0, gx1 = self.g - y0, self.g + y0
        n = P.V05_COVER_VENTS
        for i in range(n):
            vx = gx0 + (gx1 - gx0) * (i + 0.5) / n
            s.box(b, vx - 0.6, -y0 + 1.0, zt + w - 0.6, vx + 0.6, y0 - 1.0, zt + w + 0.1, op="cut")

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
        y1 = self.link_y[0] - 0.2
        s.box(b, xc - hl, -hw, Z - hh, xc + hl, hw, Z + hh, color=ACCENT, group=group)
        for sg in (-1, 1):
            s.cyl_y(b, xc, self.zp, P.ACT_BOSS_D, sg * (hw - 0.1), sg * y1, op="join")
            if self.zp > ZP:
                r = P.ACT_BOSS_D / 2
                s.box(b, xc - r, sg * (hw - 0.1), Z, xc + r, sg * y1, self.zp, op="join")
        kw = P.ACT_KEY_W / 2
        s.box(b, xc - hl + 1.5, -kw, P.V05_SADDLE_Z0 + 0.4, xc + hl - 1.5, kw, Z - hh + 0.01, op="join")
        s.cyl_x(b, 0, Z, 3.4, xc - hl - 0.1, xc + hl + 0.1, op="cut")
        s.cut_prism(b, {"origin": [xc - 1.3, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(0, Z, P.NUT_M3_AF + 0.15)], t=2.6)
        s.cyl_y(b, xc, self.zp, 2.5, -y1 - 0.1, y1 + 0.1, op="cut")

    def gear_gap(self) -> float:
        half = P.V05_GEAR_T / 2
        if self.d > 0:
            return (self.x_lo - P.ACT_CAR_HALF_L) - (self.g + half)
        return (self.g - half) - (self.x_hi + P.ACT_CAR_HALF_L)
