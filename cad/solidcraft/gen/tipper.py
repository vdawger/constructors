import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import addons as A
import body as B
import etch as E
import g2
import kin
import params as P
import skate
import snap
from cartridge import CAR_HL, HOUSING, Cartridge
from flats import Flat, Rect, emit_flat
from sc import Script, frame_custom, frame_xy, frame_xz, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
OUT = A.OUT
TAB = P.TAB_LEN
SZ0, SZ1 = P.V05_SADDLE_Z0, P.V05_SADDLE_Z1
HX, HZ = P.V05_DUMP_HINGE
BED_X0 = P.V05_DUMP_BED_X0
FLOOR_Z0 = P.V05_DUMP_BED_Z0
FLOOR_Z1 = FLOOR_Z0 + T
HWB = P.DUMP_BED_HALF_W
BED_YI = HWB - T
SIDE_Y0, SIDE_Y1 = P.V05_DUMP_SIDE_Y
FRAME_TOP = P.V05_DUMP_FRAME_TOP
TOP_TAB = 6.0
REAR_TAB_X1 = -53.5
HEAD_FLOOR_TABS_Y = (-25.0, 25.0)
BED_FLAGS = 6.0
NOSE_Z = HZ + P.V05_DUMP_NOSE_UP
CAR_LOW, CAR_HIGH = kin.dump_carriage_x(0.0), kin.dump_carriage_x(1.0)


def leg_front_x(up: float) -> float:
    lean = math.radians(P.V05_DUMP_LEAN_DEG)
    return HX + up * math.tan(lean) - P.V05_DUMP_NOSE_R / math.cos(lean)


class PushDrive(Cartridge):
    def bar_outline(self, xc: float) -> List[g2.Pt]:
        r, top, low = P.V05_DUMP_NOSE_R, P.V05_DUMP_BAR_TOP, SZ1 + P.V05_SPINDLE_RIDE
        nose = xc + kin.nose_x(0.0) - CAR_LOW
        under = nose + kin.nose_undercut()
        knee = under + NOSE_Z - r - top
        return [(nose, NOSE_Z - r), (under, NOSE_Z - r), (knee, top), (knee, low), (xc - CAR_HL + 0.1, low), (xc - CAR_HL + 0.1, top),
                (nose + P.V05_DUMP_POST_L + NOSE_Z + r - top, top), (nose + P.V05_DUMP_POST_L, NOSE_Z + r), (nose, NOSE_Z + r)]

    def _reach(self, s: Script, b: str, xc: float) -> None:
        y0, y1 = P.V05_DUMP_BAR_Y
        low, top = SZ1 + P.V05_SPINDLE_RIDE, P.V05_DUMP_BAR_TOP
        s.box(b, xc - CAR_HL, -y1, low, xc + 3.0, y1, top, op="join")
        nose = xc + kin.nose_x(0.0) - CAR_LOW
        for a in (y0, -y1):
            s.join_prism(b, frame_xz(a, y1 - y0), [self.bar_outline(xc)], y1 - y0)
            s.cyl_y(b, nose, NOSE_Z, 2 * P.V05_DUMP_NOSE_R, a, a + y1 - y0, op="join")


def push_drive(prefix: str) -> PushDrive:
    return PushDrive(prefix, CAR_HIGH, CAR_LOW, NOSE_Z, 2 * P.V05_DUMP_NOSE_R, (2 * CAR_HL, SZ1 + P.V05_SPINDLE_RIDE, P.V05_DUMP_BAR_TOP), P.V05_DUMP_BAR_Y,
                     P.V05_DUMP_DRIVE_PINS, screw_l=P.V05_DUMP_SCREW_L, foot_y=P.V05_DUMP_BAR_Y[0] - 0.4)


def plate_outline() -> List[g2.Pt]:
    y, inner, notch = P.V05_DUMP_LEG_Y[1], P.V05_DUMP_BAR_Y[0] - 0.4, P.V05_DUMP_PLATE_NOTCH
    leg, front = leg_front_x(FLOOR_Z0 - P.V05_DUMP_PLATE_T - HZ), P.V05_DUMP_PLATE_X1
    half = [(notch[0], 0.0), (notch[0], notch[1]), (BED_X0, notch[1]), (BED_X0, y), (leg, y), (leg, inner), (front, inner), (front, 0.0)]
    return half + [(a, -b) for a, b in reversed(half[1:-1])]


def _tag(side: int) -> str:
    return "left" if side > 0 else "right"


@dataclass(frozen=True)
class Tipper:
    name: str
    code: str
    drive: Cartridge
    bed_x1: float
    side_top: float
    head_top: float
    bed_tabs_x: Tuple[float, ...]
    head_tab_z: Tuple[float, float]
    brand: Tuple[float, float]
    cab: Dict[str, float]
    frame_tabs_x: Tuple[float, ...]
    roof_tabs_x: Tuple[float, ...]
    front_tabs_z: Tuple[Tuple[float, float], ...]
    beacon: Tuple[float, float]
    roof_ov: float
    windows: Tuple[Rect, ...] = field(default=())
    rake: float = 0.0

    @property
    def head_x0(self) -> float:
        return self.bed_x1 - T

    @property
    def wall_top(self) -> float:
        return self.cab["z1"] - T

    def front_v(self, z: float) -> float:
        return self.cab["z0"] + (z - self.cab["z0"]) / math.cos(self.rake)

    def front_x(self, z: float) -> float:
        return self.cab["x1"] - max(0.0, z - self.cab["z0"]) * math.tan(self.rake)

    def front_point(self, v: float, out: float) -> g2.Pt:
        up, sn, cs = v - self.cab["z0"], math.sin(self.rake), math.cos(self.rake)
        return (self.cab["x1"] - up * sn + (out - T) * cs, self.cab["z0"] + up * cs + (out - T) * sn)

    def front_slot(self, v0: float, v1: float) -> List[g2.Pt]:
        c = C / 2
        return [self.front_point(v, out) for v, out in ((v0 - c, -c), (v0 - c, T + OUT), (v1 + c, T + OUT), (v1 + c, -c))]

    def front_frame(self) -> Dict[str, List[float]]:
        x, z = self.front_point(0.0, 0.0)
        return frame_custom((x, 0.0, z), (0.0, 1.0, 0.0), (-math.sin(self.rake), 0.0, math.cos(self.rake)))

    @property
    def group(self) -> str:
        return f"{self.name}_frame"

    def check(self) -> None:
        n = self.name
        self.drive.check()
        drop = FLOOR_Z0 - HZ
        for t in (i / 50 for i in range(51)):
            b = math.radians(P.DUMP_BETA_UP_DEG * t)
            up = (HX - kin.nose_x(t)) * math.sin(b) + P.V05_DUMP_NOSE_UP * math.cos(b)
            if up + P.V05_DUMP_NOSE_R > drop - 0.3:
                raise SystemExit(f"{n}: the push bar reaches the bed floor at {P.DUMP_BETA_UP_DEG * t:.0f} deg: lower V05_DUMP_NOSE_UP")
        if P.V05_DUMP_NOSE_UP - P.V05_DUMP_NOSE_R < P.V05_DUMP_HUB_R + 0.5:
            raise SystemExit(f"{n}: the push bar runs into the bed's hinge: raise V05_DUMP_NOSE_UP")
        tabs = [(x - TAB / 2, x + TAB / 2) for x in self.frame_tabs_x] + [(-P.END_X1, REAR_TAB_X1)]
        skate.check_dock_tabs(n, tabs)
        if HZ - SZ1 < P.V05_DUMP_HUB_R + 0.3:
            raise SystemExit(f"{n}: the bed's hinge rubs on the saddle: lower V05_DUMP_HUB_R or raise V05_DUMP_HINGE")
        ring = P.V05_LOCK_PIN_RING[0] / 2
        b = math.radians(P.DUMP_BETA_UP_DEG)
        zc = SZ1 + P.V05_LOCK_PIN_COLLAR[1] + ring - 0.8
        if (HX - P.V05_HITCH_PIN_X) * math.sin(b) + (zc - HZ) * math.cos(b) + ring > drop - 0.5:
            raise SystemExit(f"{n}: the tipped bed lands on the lock pin's ring: move V05_DUMP_HINGE back")
        reach = HX + (P.V05_HITCH_PIN_X - HX) * math.cos(b) + (zc - HZ) * math.sin(b) + ring
        if P.V05_DUMP_PLATE_NOTCH[0] < reach + 0.5 or P.V05_DUMP_PLATE_NOTCH[1] < P.V05_LOCK_PIN_RING[0] / 2 + 0.5:
            raise SystemExit(f"{n}: the tipped hinge bracket lands on the lock pin's ring: enlarge V05_DUMP_PLATE_NOTCH")

    def flat(self, part: str, code: str, qty: int = 1) -> Flat:
        return Flat(f"{self.name}_{part}", f"{self.code}-{code}", qty=qty, kit=self.name)

    def saddle(self) -> Flat:
        f = self.flat("saddle", "SADDLE")
        hy = P.V05_DUMP_SADDLE_HALF_Y
        f.add_rects.append((-P.END_X1, -hy, P.END_X1, hy))
        f.add_hulls.append(skate.lock_tongue())
        f.cut_rects += skate.dock_notches(hy)
        for s in (1, -1):
            a, b = sorted((s * (SIDE_Y0 - C / 2), s * (hy + OUT)))
            f.cut_rects += [(x - (TAB + C) / 2, a, x + (TAB + C) / 2, b) for x in self.frame_tabs_x]
            f.cut_rects.append((-P.END_X1 - OUT, a, REAR_TAB_X1 + C / 2, b))
        f.cut_rects.append(self.drive.gear_slot())
        f.holes += [(x, y, P.DECK_PIN_D) for x, y in self.drive.pins]
        f.holes.append((P.V05_HITCH_PIN_X, 0.0, P.V05_HITCH_PIN_HOLE))
        return f

    def side(self) -> Flat:
        f = self.flat("body_side", "BODY", qty=2)
        x0, x1, z0 = self.cab["x0"], self.cab["x1"], max(SZ1, self.cab["z0"])
        f.add_hulls.append(([(HX, HZ, P.V05_DUMP_HUB_R)], [(HX, SZ1), (-51.7, SZ1), (-51.7, FRAME_TOP), (HX, FRAME_TOP)]))
        f.add_rects += [(-52.5, SZ1, x0 + 1.0, FRAME_TOP), (x0, SZ1, x1, z0 + 0.01)]
        f.add_polys.append([(x0, z0), (x1, z0), (self.front_x(self.wall_top), self.wall_top), (x0, self.wall_top)])
        f.add_rects += [(x - TAB / 2, SZ0, x + TAB / 2, SZ1 + 1.0) for x in self.frame_tabs_x] + [(-P.END_X1, SZ0, REAR_TAB_X1, SZ1 + 1.0)]
        f.add_rects += [(x - TOP_TAB / 2, self.wall_top - 1.0, x + TOP_TAB / 2, self.cab["z1"]) for x in self.roof_tabs_x]
        f.cut_rects += skate.dock_arches()
        f.cut_each += [((), g2.rect_pts(*w)) for w in self.windows]
        f.cut_each += [((), self.front_slot(self.front_v(a), self.front_v(b))) for a, b in self.front_tabs_z]
        f.holes.append((HX, HZ, P.BUSHING_HOLE))
        f.etch.append(E.bolt_ring(HX, HZ, 4.8, 6, 0.8))
        f.etch_faces = ("near", "far")
        return f

    def cab_front(self) -> Flat:
        f = self.flat("cab_front", "FRONT")
        w = SIDE_Y0 - C
        f.add_rects.append((-w, self.cab["z0"], w, self.front_v(self.wall_top)))
        f.add_rects += [(-SIDE_Y1, self.front_v(a), SIDE_Y1, self.front_v(b)) for a, b in self.front_tabs_z]
        if not self.rake:
            f.add_rects.append((-TAB / 2, self.wall_top - 1.0, TAB / 2, self.cab["z1"]))
        f.etch_faces = ("far",)
        return f

    def cab_roof(self) -> Flat:
        f = self.flat("cab_roof", "ROOF")
        x0, x1, hy = self.cab["x0"] - min(1.0, self.roof_ov), self.front_x(self.wall_top) + self.roof_ov, SIDE_Y1 + self.roof_ov
        f.add_rects.append((x0, -hy, x1, hy))
        f.cut_rects += [A._slot(x - TOP_TAB / 2, y, x + TOP_TAB / 2, y + T) for x in self.roof_tabs_x for y in (SIDE_Y0, -SIDE_Y1)]
        if not self.rake:
            f.cut_rects.append(A._slot(self.cab["x1"] - T, -TAB / 2, self.cab["x1"], TAB / 2))
        f.holes.append((self.beacon[0], self.beacon[1], P.V05_BODY_PEG_HOLE))
        f.etch.append(E.frame(x0 + 1.5, 1.5 - hy, x1 - 1.5, hy - 1.5, 0.6))
        f.etch_faces = ("far",)
        return f

    def floor(self) -> Flat:
        f = self.flat("floor", "FLOOR")
        f.add_rects.append((BED_X0, -BED_YI + C, self.head_x0, BED_YI - C))
        f.add_rects += [(x - TAB / 2, -HWB, x + TAB / 2, HWB) for x in self.bed_tabs_x]
        f.add_rects += [(self.head_x0 - 1.0, y - TAB / 2, self.bed_x1, y + TAB / 2) for y in HEAD_FLOOR_TABS_Y]
        f.etch.append(E.frame(BED_X0 + 0.5, -P.V05_DUMP_LEG_Y[1] - 0.6, P.V05_DUMP_PLATE_X1 + 0.6, P.V05_DUMP_LEG_Y[1] + 0.6, 0.6))
        f.etch_faces = ("near",)
        return f

    def bed_side(self) -> Flat:
        f = self.flat("side", "SIDE", qty=2)
        f.add_polys.append([(BED_X0, FLOOR_Z0), (self.bed_x1, FLOOR_Z0), (self.bed_x1, self.side_top), (BED_X0 + BED_FLAGS, self.side_top)])
        f.cut_each += [((), g2.rect_pts(*A._slot(x - TAB / 2, FLOOR_Z0 - OUT, x + TAB / 2, FLOOR_Z1))) for x in self.bed_tabs_x]
        a, b = self.head_tab_z
        f.cut_each.append(((), g2.rect_pts(*A._slot(self.head_x0, a, self.bed_x1 + OUT, b))))
        f.etch += A.body_side_etch(BED_X0 + 9.0, self.head_x0 - 4.0, FLOOR_Z1 + 2.5, self.side_top - 3.0)
        f.etch_text.append((E.BRAND, self.brand[0], 0.5 * (FLOOR_Z1 + self.side_top) - 0.5, self.brand[1]))
        f.etch_faces = ("near", "far")
        return f

    def head(self) -> Flat:
        f = self.flat("front_wall", "HEAD")
        a, b = self.head_tab_z
        f.add_rects += [(-BED_YI + C, FLOOR_Z0, BED_YI - C, self.head_top), (-HWB, a, HWB, b)]
        f.cut_rects += [A._slot(y - TAB / 2, FLOOR_Z0 - OUT, y + TAB / 2, FLOOR_Z1) for y in HEAD_FLOOR_TABS_Y]
        return f

    def emit_bracket(self, s: Script, g: str) -> None:
        b = f"{self.name}_hinge_bracket"
        under = FLOOR_Z0 - P.V05_DUMP_PLATE_T
        s.prism(b, frame_xy(under), [plate_outline()], t=P.V05_DUMP_PLATE_T, color=HOUSING, group=g)
        y0, y1 = P.V05_DUMP_LEG_Y
        top = under + 0.1 - HZ
        leg = [(BED_X0, HZ + top), (HX - P.V05_DUMP_HUB_R + 0.1, HZ + 1.0), (leg_front_x(1.0), HZ + 1.0), (leg_front_x(top), HZ + top)]
        for a in (y0, -y1):
            s.join_prism(b, frame_xz(a, y1 - y0), [leg], y1 - y0)
            s.cyl_y(b, HX, HZ, 2 * P.V05_DUMP_HUB_R, a, a + y1 - y0, op="join")
            s.cyl_y(b, HX, HZ, P.BUSHING_HOLE, a - OUT, a + y1 - y0 + OUT, op="cut")

    def emit_frame(self, s: Script, saddle: Flat, side: Flat, front: Flat, roof: Flat) -> None:
        n, g = self.name, self.group
        emit_flat(s, saddle, frame_xy(SZ0), saddle.name, T, A.WOOD_DARK, g)
        snap.lock_pin(s, f"{n}_lock_pin", (P.V05_HITCH_PIN_X, 0.0), SZ1, P.V05_DECK_Z0, g)
        self.drive.emit_spindle(s, g)
        self.drive.emit_housing(s, g)
        for sd, fr in A.pair_frames_xz(SIDE_Y0, SIDE_Y1):
            emit_flat(s, side, fr, f"{side.name}_{_tag(sd)}", T, A.WOOD, g, copy=0 if sd > 0 else 1)
        emit_flat(s, front, self.front_frame(), front.name, T, A.WOOD, g)
        emit_flat(s, roof, frame_xy(self.wall_top), roof.name, T, A.WOOD_DARK, g)
        B.emit_beacon(s, f"{n}_beacon", self.beacon[0], self.beacon[1], self.cab["z1"], g)
        A.pivot_pins(s, n, "hinge", (HX, HZ), SIDE_Y1, P.V05_DUMP_LEG_Y[0], g)
        self.drive.emit_carriage(s, CAR_LOW, f"{n}_carriage")

    def emit_bed(self, s: Script) -> None:
        g = f"{self.name}_bed"
        fl, sd, hd = self.floor(), self.bed_side(), self.head()
        emit_flat(s, fl, frame_xy(FLOOR_Z0), fl.name, T, A.WOOD_DARK, g)
        for side, fr in A.pair_frames_xz(BED_YI, HWB):
            emit_flat(s, sd, fr, f"{sd.name}_{_tag(side)}", T, A.WOOD_DARK, g, copy=0 if side > 0 else 1)
        emit_flat(s, hd, frame_yz(self.head_x0), hd.name, T, A.WOOD_DARK, g)
        self.emit_bracket(s, g)
