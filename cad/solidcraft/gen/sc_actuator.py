import g2
import params as P
from sc import Script

Z = P.ACT_Z
ZP = P.ACT_PIN_Z
Z0 = P.SADDLE_Z1
PRINTED = "#2f7fc1"
ACCENT = "#f2b705"
STEEL = "#9aa1ab"
MOTOR = "#c0392b"


class Drive:
    def __init__(self, motor_rear_x: float, direction: int, tail_a: float, prefix: str):
        self.m = motor_rear_x
        self.d = direction
        self.tail_a = tail_a
        self.p = prefix

    def x(self, a: float) -> float:
        return self.m + self.d * a

    def xs(self, a0: float, a1: float):
        x0, x1 = self.x(a0), self.x(a1)
        return min(x0, x1), max(x0, x1)

    def a_of(self, x: float) -> float:
        return (x - self.m) * self.d

    def box(self, s: Script, body, a0, a1, y0, y1, z0, z1, op="new", color=PRINTED, group=None):
        x0, x1 = self.xs(a0, a1)
        s.box(body, x0, y0, z0, x1, y1, z1, op=op, color=color, group=group)

    def cylx(self, s: Script, body, a0, a1, d, y=0.0, z=Z, op="new", color=PRINTED, group=None):
        x0, x1 = self.xs(a0, a1)
        s.cyl_x(body, y, z, d, x0, x1, op=op, color=color, group=group)

    def nut_a(self):
        return (9.0, 19.0, P.ACT_BRG_A[0] + 1.5)

    def emit_fixed(self, s: Script, group: str) -> None:
        p = self.p
        b0, b1 = P.ACT_BLOCK_A
        hw = P.ACT_BLOCK_HALF_W
        f0, f1 = P.ACT_FACE_A
        b = f"{p}_drive_block"
        self.box(s, b, b0, b1, -hw, hw, Z0, Z - 5, group=group)
        for sg in (-1, 1):
            ya, yb = sorted((sg * 6.15, sg * hw))
            self.box(s, b, b0, f0 + 0.01, ya, yb, Z - 5 - 0.01, Z + 2, op="join")
            ya, yb = sorted((sg * 5.2, sg * hw))
            self.box(s, b, f1 - 0.01, P.ACT_BRG_A[0] - 0.5 + 0.01, ya, yb, Z - 5 - 0.01, Z + 4, op="join")
        self.box(s, b, f0, f1, -hw, hw, Z0, Z + 6, op="join")
        self.box(s, b, P.ACT_BRG_A[0] - 0.5, b1, -hw, hw, Z0, Z + 6.5, op="join")
        self.box(s, b, b0 - 0.1, f0 + 0.05, -6.1, 6.1, Z - 5.05, Z + 5.05, op="cut")
        self.cylx(s, b, f0 - 0.1, f1 + 0.1, 4.4, op="cut")
        for dy in (-P.N20_FACE_HOLE_PITCH / 2, P.N20_FACE_HOLE_PITCH / 2):
            self.cylx(s, b, f0 - 0.1, f1 + 0.1, P.HOLE_M1_6, y=dy, op="cut")
        self.cylx(s, b, P.ACT_BRG_A[0] - 0.6, P.ACT_BRG_A[1], P.BRG_D + 0.1, op="cut")
        self.cylx(s, b, P.ACT_BRG_A[0] - 1, b1 + 0.1, 3.6, op="cut")
        self.cylx(s, b, P.ACT_JAM_NUT_A[0] - 0.1, b1 + 0.1, 7.0, op="cut")
        for a in self.nut_a():
            s.cyl_z(b, self.x(a), 0, P.HOLE_M3, Z0 - 0.1, Z - 4.9, op="cut")
        a0, a1 = P.ACT_COUPLER_A
        b = f"{p}_coupler"
        self.cylx(s, b, a0, a1, P.ACT_COUPLER_D, color=ACCENT, group=group)
        self.cylx(s, b, a0 - 0.1, a1 + 0.1, 3.2, op="cut")
        b = f"{p}_screw_m3"
        self.cylx(s, b, P.ACT_SCREW_A0, self.tail_a + P.ACT_TAIL_LEN - 0.5, 2.9, color=STEEL, group=group)
        a0, a1 = P.ACT_BRG_A
        b = f"{p}_bearing623"
        self.cylx(s, b, a0, a1, P.BRG_D, color=STEEL, group=group)
        self.cylx(s, b, a0 - 0.1, a1 + 0.1, 3.0, op="cut")
        b = f"{p}_n20_aux"
        self.box(s, b, 0, P.ACT_MOTOR_CAN + P.ACT_MOTOR_GB, -6, 6, Z - 5, Z + 5, color=MOTOR, group=group)
        self.cylx(s, b, P.ACT_MOTOR_CAN + P.ACT_MOTOR_GB - 0.01, P.ACT_SHAFT_END, 2.9, op="join")
        t0 = self.tail_a
        b = f"{p}_tail_block"
        self.box(s, b, t0, t0 + P.ACT_TAIL_LEN, -6, 6, Z0, Z + 5, group=group)
        self.cylx(s, b, t0 - 0.1, t0 + P.ACT_TAIL_LEN + 0.1, 3.4, op="cut")
        s.cyl_z(b, self.x(t0 + P.ACT_TAIL_LEN / 2), 0, P.HOLE_M3, Z0 - 0.1, Z - 3, op="cut")

    def switch_x(self, carriage_x: float, toward_block: bool) -> float:
        k = P.SWITCH_BODY[0] / 2 - P.ACT_CAR_HALF_L - 0.5
        return carriage_x + self.d * k if toward_block else carriage_x - self.d * k

    def emit_switches(self, s: Script, x_lo: float, x_hi: float, group: str) -> None:
        lo_toward = self.d > 0
        for name, xm in ((f"{self.p}_limit_sw_a", self.switch_x(x_lo, lo_toward)), (f"{self.p}_limit_sw_b", self.switch_x(x_hi, not lo_toward))):
            l, w, h = P.SWITCH_BODY
            s.box(name, xm - l / 2, 1.9, P.SADDLE_Z0 + 0.1, xm + l / 2, 1.9 + w, P.SADDLE_Z0 + 0.1 + h, color="#222222", group=group)

    def switch_window(self, xm: float):
        l, w, _ = P.SWITCH_BODY
        return (xm - l / 2 - 0.3, 1.6, xm + l / 2 + 0.3, 1.9 + w + 0.3)

    def slot(self, x_lo: float, x_hi: float):
        hw = P.ACT_SLOT_W / 2
        return (x_lo - P.ACT_CAR_HALF_L, -hw, x_hi + P.ACT_CAR_HALF_L, hw)

    def saddle_holes(self):
        out = [(self.x(a), 0.0, P.HOLE_M3) for a in self.nut_a()]
        out.append((self.x(self.tail_a + P.ACT_TAIL_LEN / 2), 0.0, P.HOLE_M3))
        return out

    def emit_carriage(self, s: Script, xc: float, group: str) -> None:
        hl, hw, hh = P.ACT_CAR_HALF_L, P.ACT_CAR_HALF_W, P.ACT_CAR_HALF_H
        b = f"{self.p}_carriage"
        s.box(b, xc - hl, -hw, Z - hh, xc + hl, hw, Z + hh, color=ACCENT, group=group)
        for sg in (-1, 1):
            s.cyl_y(b, xc, ZP, P.ACT_BOSS_D, sg * (hw - 0.1), sg * P.ACT_BOSS_Y1, op="join")
        kw = P.ACT_KEY_W / 2
        s.box(b, xc - hl + 1.5, -kw, P.SADDLE_Z0 + 0.4, xc + hl - 1.5, kw, Z - hh + 0.01, op="join")
        s.cyl_x(b, 0, Z, 3.4, xc - hl - 0.1, xc + hl + 0.1, op="cut")
        s.cut_prism(b, {"origin": [xc - 1.3, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(0, Z, P.NUT_M3_AF + 0.15)], t=2.6)
        s.cyl_y(b, xc, ZP, 2.5, -P.ACT_BOSS_Y1 - 0.1, P.ACT_BOSS_Y1 + 0.1, op="cut")
