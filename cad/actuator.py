import math
from dataclasses import dataclass
from typing import List

import cadquery as cq
from shapely.geometry import Polygon

import geom as G
import params as P

Z = P.ACT_Z
ZP = P.ACT_PIN_Z
Z0 = P.SADDLE_Z1


def _hex_xy(x: float, y: float, af: float) -> Polygon:
    r = af / math.sqrt(3)
    return Polygon([(x + r * math.cos(math.radians(60 * k)), y + r * math.sin(math.radians(60 * k))) for k in range(6)])


@dataclass
class ScrewDrive:
    motor_rear_x: float
    direction: int
    tail_a: float
    prefix: str

    def x(self, a: float) -> float:
        return self.motor_rear_x + self.direction * a

    def xs(self, a0: float, a1: float):
        x0, x1 = self.x(a0), self.x(a1)
        return min(x0, x1), max(x0, x1)

    def box(self, a0, a1, y0, y1, z0, z1) -> cq.Shape:
        x0, x1 = self.xs(a0, a1)
        return G.box3(x0, y0, z0, x1, y1, z1)

    def cylx(self, a0, a1, d, y=0.0, z=Z) -> cq.Shape:
        x0, x1 = self.xs(a0, a1)
        return G.cyl_x(y, z, d, x0, x1)

    def a_of(self, x: float) -> float:
        return (x - self.motor_rear_x) * self.direction

    def drive_block(self) -> cq.Shape:
        b0, b1 = P.ACT_BLOCK_A
        hw = P.ACT_BLOCK_HALF_W
        f0, f1 = P.ACT_FACE_A
        body = self.box(b0, b1, -hw, hw, Z0, Z - 5)
        for s in (-1, 1):
            body = body.fuse(self.box(b0, f0 + 0.01, *sorted((s * 6.15, s * hw)), Z - 5 - 0.01, Z + 2))
            body = body.fuse(self.box(f1 - 0.01, P.ACT_BRG_A[0] - 0.5 + 0.01, *sorted((s * 5.2, s * hw)), Z - 5 - 0.01, Z + 4))
        body = body.fuse(self.box(f0, f1, -hw, hw, Z0, Z + 6))
        body = body.fuse(self.box(P.ACT_BRG_A[0] - 0.5, b1, -hw, hw, Z0, Z + 6.5))
        body = body.cut(self.box(b0 - 0.1, f0 + 0.05, -6.1, 6.1, Z - 5.05, Z + 5.05))
        body = body.cut(self.cylx(f0 - 0.1, f1 + 0.1, 4.4))
        for dy in (-P.N20_FACE_HOLE_PITCH / 2, P.N20_FACE_HOLE_PITCH / 2):
            body = body.cut(self.cylx(f0 - 0.1, f1 + 0.1, P.HOLE_M1_6, y=dy))
        body = body.cut(self.cylx(P.ACT_BRG_A[0] - 0.6, P.ACT_BRG_A[1], P.BRG_D + 0.1))
        body = body.cut(self.cylx(P.ACT_BRG_A[0] - 1, b1 + 0.1, 3.6))
        body = body.cut(self.cylx(P.ACT_JAM_NUT_A[0] - 0.1, b1 + 0.1, 7.0))
        for a in self.nut_a():
            xa = self.x(a)
            body = body.cut(G.cyl_z(xa, 0, P.HOLE_M3, Z0 - 0.1, Z - 4.9))
            body = body.cut(G.xy_prism(_hex_xy(xa, 0, P.NUT_M3_AF + 0.15), Z0 + 0.6, Z - 4.9))
        return body

    def nut_a(self):
        return (9.0, 19.0, P.ACT_BRG_A[0] + 1.5)

    def coupler(self) -> cq.Shape:
        a0, a1 = P.ACT_COUPLER_A
        return self.cylx(a0, a1, P.ACT_COUPLER_D).cut(self.cylx(a0 - 0.1, a1 + 0.1, 3.2))

    def jam_nut(self) -> cq.Shape:
        a0, a1 = P.ACT_JAM_NUT_A
        x0, x1 = self.xs(a0, a1)
        return G.yz_prism(_hex_xy(0, Z, P.NUT_M3_AF).buffer(0), x0, x1).cut(self.cylx(a0 - 0.1, a1 + 0.1, 3.0))

    def screw(self) -> cq.Shape:
        return self.cylx(P.ACT_SCREW_A0, self.tail_a + P.ACT_TAIL_LEN - 0.5, 2.9)

    def bearing(self) -> cq.Shape:
        a0, a1 = P.ACT_BRG_A
        return self.cylx(a0, a1, P.BRG_D).cut(self.cylx(a0 - 0.1, a1 + 0.1, 3.0))

    def motor(self) -> cq.Shape:
        can = self.box(0, P.ACT_MOTOR_CAN, -6, 6, Z - 5, Z + 5).intersect(self.cylx(-0.1, P.ACT_MOTOR_CAN + 0.1, 12.0))
        gb = self.box(P.ACT_MOTOR_CAN - 0.01, P.ACT_MOTOR_CAN + P.ACT_MOTOR_GB, -6, 6, Z - 5, Z + 5)
        shaft = self.cylx(P.ACT_MOTOR_CAN + P.ACT_MOTOR_GB - 0.01, P.ACT_SHAFT_END, 2.9)
        return can.fuse(gb).fuse(shaft)

    def tail_block(self) -> cq.Shape:
        t0 = self.tail_a
        body = self.box(t0, t0 + P.ACT_TAIL_LEN, -6, 6, Z0, Z + 5)
        body = body.cut(self.cylx(t0 - 0.1, t0 + P.ACT_TAIL_LEN + 0.1, 3.4))
        xa = self.x(t0 + P.ACT_TAIL_LEN / 2)
        body = body.cut(G.cyl_z(xa, 0, P.HOLE_M3, Z0 - 0.1, Z - 3))
        body = body.cut(G.xy_prism(_hex_xy(xa, 0, P.NUT_M3_AF + 0.15), Z0 + 0.6, Z0 + 3.2))
        return body

    def carriage(self, xc: float) -> cq.Shape:
        hl, hw, hh = P.ACT_CAR_HALF_L, P.ACT_CAR_HALF_W, P.ACT_CAR_HALF_H
        body = G.box3(xc - hl, -hw, Z - hh, xc + hl, hw, Z + hh)
        for s in (-1, 1):
            y0, y1 = sorted((s * (hw - 0.1), s * P.ACT_BOSS_Y1))
            body = body.fuse(G.cyl_y(xc, ZP, P.ACT_BOSS_D, y0, y1))
        kw = P.ACT_KEY_W / 2
        body = body.fuse(G.box3(xc - hl + 1.5, -kw, P.SADDLE_Z0 + 0.4, xc + hl - 1.5, kw, Z - hh + 0.01))
        body = body.cut(G.cyl_x(0, Z, 3.4, xc - hl - 0.1, xc + hl + 0.1))
        body = body.cut(G.yz_prism(_hex_xy(0, Z, P.NUT_M3_AF + 0.15).buffer(0), xc - 1.3, xc + 1.3))
        body = body.cut(G.cyl_y(xc, ZP, 2.5, -P.ACT_BOSS_Y1 - 0.1, P.ACT_BOSS_Y1 + 0.1))
        return body

    def switch_x(self, carriage_x: float, toward_block: bool) -> float:
        l = P.SWITCH_BODY[0]
        hl = P.ACT_CAR_HALF_L
        k = l / 2 - hl - 0.5
        if toward_block:
            return carriage_x + self.direction * k
        return carriage_x - self.direction * k

    def switch(self, xmid: float) -> cq.Shape:
        l, w, h = P.SWITCH_BODY
        return G.box3(xmid - l / 2, 1.9, P.SADDLE_Z0 + 0.1, xmid + l / 2, 1.9 + w, P.SADDLE_Z0 + 0.1 + h)

    def switch_window(self, xmid: float):
        l, w, _ = P.SWITCH_BODY
        return G.rect(xmid - l / 2 - 0.3, 1.6, xmid + l / 2 + 0.3, 1.9 + w + 0.3)

    def slot(self, x_lo: float, x_hi: float):
        hw = P.ACT_SLOT_W / 2
        return G.rect(x_lo - P.ACT_CAR_HALF_L, -hw, x_hi + P.ACT_CAR_HALF_L, hw)

    def saddle_holes(self):
        out = [(self.x(a), 0.0, P.HOLE_M3) for a in self.nut_a()]
        out.append((self.x(self.tail_a + P.ACT_TAIL_LEN / 2), 0.0, P.HOLE_M3))
        return out

    def bodies(self, xc: float, x_lo: float, x_hi: float) -> List[G.Body]:
        p = self.prefix
        out = [
            G.Body(f"{p}_drive_block", self.drive_block(), "printed", G.PRINTED, group=p, print_name="act_drive_block"),
            G.Body(f"{p}_coupler", self.coupler(), "printed", G.PRINTED_ACCENT, group=p, print_name="act_coupler_d3_m3"),
            G.Body(f"{p}_tail_block", self.tail_block(), "printed", G.PRINTED, group=p, print_name="act_tail_block"),
            G.Body(f"{p}_carriage", self.carriage(xc), "printed", G.PRINTED_ACCENT, group=p, moving=True, print_name="act_carriage"),
            G.Body(f"{p}_screw_m3", self.screw(), "ref", G.STEEL, group=p),
            G.Body(f"{p}_bearing623", self.bearing(), "ref", G.STEEL, group=p),
            G.Body(f"{p}_jam_nut_m3", self.jam_nut(), "ref", G.STEEL, group=p),
            G.Body(f"{p}_n20_aux", self.motor(), "ref", G.MOTOR, group=p),
        ]
        lo_toward = self.direction > 0
        out.append(G.Body(f"{p}_limit_sw_a", self.switch(self.switch_x(x_lo, lo_toward)), "ref", "#222222", group=p))
        out.append(G.Body(f"{p}_limit_sw_b", self.switch(self.switch_x(x_hi, not lo_toward)), "ref", "#222222", group=p))
        return out
