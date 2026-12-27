import math
from typing import Dict, List

import addons as A
import body as B
import etch as E
import g2
import kin
import params as P
import skate
import snap
from cartridge import CAR_HL, HOUSING, Cartridge
from flats import Flat, emit_flat
from sc import Script, frame_xy, frame_xz, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
OUT = A.OUT
TAB = P.TAB_LEN
SZ0, SZ1 = P.V05_SADDLE_Z0, P.V05_SADDLE_Z1
HX, HZ = P.V05_DUMP_HINGE
BED_X0, BED_X1 = P.V05_DUMP_BED_X
FLOOR_Z0, SIDE_TOP = P.V05_DUMP_BED_Z
FLOOR_Z1 = FLOOR_Z0 + T
HEAD_X0 = BED_X1 - T
HWB = P.DUMP_BED_HALF_W
BED_YI = HWB - T
SIDE_Y0, SIDE_Y1 = P.V05_DUMP_SIDE_Y
CAB = P.V05_DUMP_CAB
CAB_FRONT_X0 = CAB["x1"] - T
WALL_TOP = CAB["z1"] - T
TOP_TAB = 6.0
FRAME_TABS_X = (-22.0, 8.0, 30.0)
REAR_TAB_X1 = -53.5
ARCH_TOP = SZ1 + P.V05_DOCK_HEAD_H + 0.5
CAB_FRONT_TABS_Z = ((21.0, 31.0), (44.0, 54.0))
CAB_ROOF_TABS_X = (66.0, 78.0)
CAB_WINDOW = (65.0, 60.0, 77.0, 77.0)
BEACON = (71.0, 0.0)
BED_SIDE_TABS_X = (-46.0, -4.0, 38.0)
HEAD_SIDE_TAB_Z = (66.0, 76.0)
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


DRIVE = PushDrive("dump_act", CAR_HIGH, CAR_LOW, NOSE_Z, 2 * P.V05_DUMP_NOSE_R, (2 * CAR_HL, SZ1 + P.V05_SPINDLE_RIDE, P.V05_DUMP_BAR_TOP), P.V05_DUMP_BAR_Y,
                  P.V05_DUMP_DRIVE_PINS, screw_l=P.V05_DUMP_SCREW_L, foot_y=P.V05_DUMP_BAR_Y[0] - 0.4)


def check_layout() -> None:
    DRIVE.check()
    drop = P.V05_DUMP_BED_Z[0] - HZ
    poses = [i / 50 for i in range(51)]
    for t in poses:
        b = math.radians(P.DUMP_BETA_UP_DEG * t)
        up = (HX - kin.nose_x(t)) * math.sin(b) + P.V05_DUMP_NOSE_UP * math.cos(b)
        if up + P.V05_DUMP_NOSE_R > drop - 0.3:
            raise SystemExit(f"the dump truck's push bar reaches the bed floor at {P.DUMP_BETA_UP_DEG * t:.0f} deg: lower V05_DUMP_NOSE_UP")
    if P.V05_DUMP_NOSE_UP - P.V05_DUMP_NOSE_R < P.V05_DUMP_HUB_R + 0.5:
        raise SystemExit("the dump truck's push bar runs into the bed's hinge: raise V05_DUMP_NOSE_UP")
    tabs = [(x - TAB / 2, x + TAB / 2) for x in FRAME_TABS_X] + [(-P.END_X1, REAR_TAB_X1)]
    for x in P.V05_DOCK_X:
        if any(a + P.V05_DOCK_SLIDE < x + TAB / 2 + 0.3 and x - TAB / 2 - 0.3 < b + P.V05_DOCK_SLIDE for a, b in tabs):
            raise SystemExit(f"a tab of the dump truck's side comes down on the base's hook at x {x:.0f}: move FRAME_TABS_X")
    if HZ - SZ1 < P.V05_DUMP_HUB_R + 0.3:
        raise SystemExit("the dump bed's hinge rubs on the saddle: lower V05_DUMP_HUB_R or raise V05_DUMP_HINGE")
    ring = P.V05_LOCK_PIN_RING[0] / 2
    b = math.radians(P.DUMP_BETA_UP_DEG)
    zc = SZ1 + P.V05_LOCK_PIN_COLLAR[1] + ring - 0.8
    if (HX - P.V05_HITCH_PIN_X) * math.sin(b) + (zc - HZ) * math.cos(b) + ring > drop - 0.5:
        raise SystemExit("the tipped dump bed lands on the lock pin's ring: move V05_DUMP_HINGE back")
    reach = HX + (P.V05_HITCH_PIN_X - HX) * math.cos(b) + (zc - HZ) * math.sin(b) + ring
    if P.V05_DUMP_PLATE_NOTCH[0] < reach + 0.5 or P.V05_DUMP_PLATE_NOTCH[1] < P.V05_LOCK_PIN_RING[0] / 2 + 0.5:
        raise SystemExit("the tipped hinge bracket lands on the lock pin's ring: enlarge V05_DUMP_PLATE_NOTCH")


def db_saddle() -> Flat:
    f = Flat("dump_saddle", "DB-SADDLE", kit="dump")
    hy = P.V05_DUMP_SADDLE_HALF_Y
    f.add_rects.append((-P.END_X1, -hy, P.END_X1, hy))
    f.add_hulls.append(skate.lock_tongue())
    f.cut_rects += skate.dock_notches(hy)
    for s in (1, -1):
        a, b = sorted((s * (SIDE_Y0 - C / 2), s * (hy + OUT)))
        f.cut_rects += [(x - (TAB + C) / 2, a, x + (TAB + C) / 2, b) for x in FRAME_TABS_X]
        f.cut_rects.append((-P.END_X1 - OUT, a, REAR_TAB_X1 + C / 2, b))
    f.cut_rects.append(DRIVE.gear_slot())
    f.holes += [(x, y, P.DECK_PIN_D) for x, y in P.V05_DUMP_DRIVE_PINS]
    f.holes.append((P.V05_HITCH_PIN_X, 0.0, P.V05_HITCH_PIN_HOLE))
    return f


def db_side() -> Flat:
    f = Flat("dump_body_side", "DB-BODY", qty=2, kit="dump")
    top, x0, x1 = P.V05_DUMP_FRAME_TOP, CAB["x0"], CAB["x1"]
    f.add_hulls.append(([(HX, HZ, P.V05_DUMP_HUB_R)], [(HX, SZ1), (-51.7, SZ1), (-51.7, top), (HX, top)]))
    f.add_rects += [(-52.5, SZ1, x0 + 1.0, top), (x0, SZ1, x1, WALL_TOP), (P.END_X1 + 1.2, CAB["z0"], x1, SZ1 + 1.0)]
    f.add_rects += [(x - TAB / 2, SZ0, x + TAB / 2, SZ1 + 1.0) for x in FRAME_TABS_X] + [(-P.END_X1, SZ0, REAR_TAB_X1, SZ1 + 1.0)]
    f.add_rects += [(x - TOP_TAB / 2, WALL_TOP - 1.0, x + TOP_TAB / 2, CAB["z1"]) for x in CAB_ROOF_TABS_X]
    for x in P.V05_DOCK_X:
        f.cut_rects.append((x - TAB / 2 - P.V05_DOCK_SLIDE - P.V05_DOCK_DROP_CLR, SZ1 - OUT, x + TAB / 2 + P.V05_DOCK_DROP_CLR, ARCH_TOP))
    f.cut_rects += [(-45.0, 42.5, -5.0, 50.5), (3.0, 38.0, 35.0, 50.5), CAB_WINDOW]
    f.cut_rects += [(CAB_FRONT_X0 - C / 2, a - C / 2, x1 + OUT, b + C / 2) for a, b in CAB_FRONT_TABS_Z]
    f.holes.append((HX, HZ, P.BUSHING_HOLE))
    f.etch += [E.bolts([(x, top - 3.2) for x in range(-46, 56, 8)], 1.2), E.bolt_ring(HX, HZ, 4.8, 6, 0.8), E.frame(61.5, 36.0, 80.5, 79.5, 0.6),
               E.line((74.0, 56.5), (78.0, 56.5), 0.9), E.stripes(62.0, 20.0, 80.0, 26.0, 2.2)]
    f.etch_text.append(("D2", 71.0, 47.0, 6.0))
    f.etch_faces = ("near", "far")
    return f


def db_cab_front() -> Flat:
    f = Flat("dump_cab_front", "DB-FRONT", kit="dump")
    w = SIDE_Y0 - C
    f.add_rects.append((-w, CAB["z0"], w, WALL_TOP))
    f.add_rects += [(-SIDE_Y1, a, SIDE_Y1, b) for a, b in CAB_FRONT_TABS_Z]
    f.add_rects.append((-TAB / 2, WALL_TOP - 1.0, TAB / 2, CAB["z1"]))
    f.cut_rects.append((-19.0, 60.0, 19.0, 77.0))
    f.etch += [E.grille(-15.0, 34.0, 15.0, 54.0, 6, 1.4), E.bolts([(-20.5, 40.0), (20.5, 40.0)], 6.0), E.stripes(-23.0, 20.0, 23.0, 26.0, 2.2)]
    f.etch_faces = ("far",)
    return f


def db_cab_roof() -> Flat:
    f = Flat("dump_cab_roof", "DB-ROOF", kit="dump")
    x0, x1, hy = CAB["x0"] - 1.0, CAB["x1"] + A.LD_ROOF_OV, SIDE_Y1 + A.LD_ROOF_OV
    f.add_rects.append((x0, -hy, x1, hy))
    f.cut_rects += [A._slot(x - TOP_TAB / 2, y, x + TOP_TAB / 2, y + T) for x in CAB_ROOF_TABS_X for y in (SIDE_Y0, -SIDE_Y1)]
    f.cut_rects.append(A._slot(CAB_FRONT_X0, -TAB / 2, CAB["x1"], TAB / 2))
    f.holes.append((BEACON[0], BEACON[1], P.V05_BODY_PEG_HOLE))
    f.etch.append(E.frame(x0 + 1.5, 1.5 - hy, x1 - 1.5, hy - 1.5, 0.6))
    f.etch_faces = ("far",)
    return f


def db_floor() -> Flat:
    f = Flat("dump_floor", "DB-FLOOR", kit="dump")
    f.add_rects.append((BED_X0, -BED_YI + C, HEAD_X0, BED_YI - C))
    f.add_rects += [(x - TAB / 2, -HWB, x + TAB / 2, HWB) for x in BED_SIDE_TABS_X]
    f.add_rects += [(HEAD_X0 - 1.0, y - TAB / 2, BED_X1, y + TAB / 2) for y in HEAD_FLOOR_TABS_Y]
    f.etch.append(E.frame(BED_X0 + 0.5, -P.V05_DUMP_LEG_Y[1] - 0.6, P.V05_DUMP_PLATE_X1 + 0.6, P.V05_DUMP_LEG_Y[1] + 0.6, 0.6))
    f.etch_faces = ("near",)
    return f


def db_bed_side() -> Flat:
    f = Flat("dump_side", "DB-SIDE", qty=2, kit="dump")
    f.add_polys.append([(BED_X0, FLOOR_Z0), (BED_X1, FLOOR_Z0), (BED_X1, SIDE_TOP), (BED_X0 + BED_FLAGS, SIDE_TOP)])
    f.cut_each += [((), g2.rect_pts(*A._slot(x - TAB / 2, FLOOR_Z0 - OUT, x + TAB / 2, FLOOR_Z1))) for x in BED_SIDE_TABS_X]
    a, b = HEAD_SIDE_TAB_Z
    f.cut_each.append(((), g2.rect_pts(*A._slot(HEAD_X0, a, BED_X1 + OUT, b))))
    f.etch += A.body_side_etch(BED_X0 + 9.0, HEAD_X0 - 4.0, FLOOR_Z1 + 2.5, SIDE_TOP - 3.0)
    f.etch_text.append((E.BRAND, 0.0, 0.5 * (FLOOR_Z1 + SIDE_TOP) - 0.5, 7.0))
    f.etch_faces = ("near", "far")
    return f


def db_head() -> Flat:
    f = Flat("dump_front_wall", "DB-HEAD", kit="dump")
    top = P.V05_DUMP_HEAD_TOP
    a, b = HEAD_SIDE_TAB_Z
    f.add_rects += [(-BED_YI + C, FLOOR_Z0, BED_YI - C, top), (-HWB, a, HWB, b)]
    f.cut_rects += [A._slot(y - TAB / 2, FLOOR_Z0 - OUT, y + TAB / 2, FLOOR_Z1) for y in HEAD_FLOOR_TABS_Y]
    return f


def plate_outline() -> List[g2.Pt]:
    y, inner, notch = P.V05_DUMP_LEG_Y[1], P.V05_DUMP_BAR_Y[0] - 0.4, P.V05_DUMP_PLATE_NOTCH
    leg, front = leg_front_x(FLOOR_Z0 - P.V05_DUMP_PLATE_T - HZ), P.V05_DUMP_PLATE_X1
    half = [(notch[0], 0.0), (notch[0], notch[1]), (BED_X0, notch[1]), (BED_X0, y), (leg, y), (leg, inner), (front, inner), (front, 0.0)]
    return half + [(a, -b) for a, b in reversed(half[1:-1])]


def emit_bracket(s: Script, b: str, g: str) -> None:
    under = FLOOR_Z0 - P.V05_DUMP_PLATE_T
    s.prism(b, frame_xy(under), [plate_outline()], t=P.V05_DUMP_PLATE_T, color=HOUSING, group=g)
    y0, y1 = P.V05_DUMP_LEG_Y
    top = under + 0.1 - HZ
    leg = [(BED_X0, HZ + top), (HX - P.V05_DUMP_HUB_R + 0.1, HZ + 1.0), (leg_front_x(1.0), HZ + 1.0), (leg_front_x(top), HZ + top)]
    for a in (y0, -y1):
        s.join_prism(b, frame_xz(a, y1 - y0), [leg], y1 - y0)
        s.cyl_y(b, HX, HZ, 2 * P.V05_DUMP_HUB_R, a, a + y1 - y0, op="join")
        s.cyl_y(b, HX, HZ, P.BUSHING_HOLE, a - OUT, a + y1 - y0 + OUT, op="cut")


def flats() -> List[Flat]:
    return [db_saddle(), db_side(), db_cab_front(), db_cab_roof(), db_floor(), db_bed_side(), db_head()]


def _tag(side: int) -> str:
    return "left" if side > 0 else "right"


def emit(s: Script) -> Dict[str, List[str]]:
    W, WD = A.WOOD, A.WOOD_DARK
    g = "dump_frame"
    emit_flat(s, db_saddle(), frame_xy(SZ0), "dump_saddle", T, WD, g)
    snap.lock_pin(s, "dump_lock_pin", (P.V05_HITCH_PIN_X, 0.0), SZ1, P.V05_DECK_Z0, g)
    DRIVE.emit_spindle(s, g)
    DRIVE.emit_housing(s, g)
    sd = db_side()
    for side, fr in A.pair_frames_xz(SIDE_Y0, SIDE_Y1):
        emit_flat(s, sd, fr, f"dump_body_side_{_tag(side)}", T, W, g, copy=0 if side > 0 else 1)
    emit_flat(s, db_cab_front(), frame_yz(CAB_FRONT_X0), "dump_cab_front", T, W, g)
    emit_flat(s, db_cab_roof(), frame_xy(WALL_TOP), "dump_cab_roof", T, WD, g)
    B.emit_beacon(s, "dump_beacon", BEACON[0], BEACON[1], CAB["z1"], g)
    A.pivot_pins(s, "dump", "hinge", (HX, HZ), SIDE_Y1, P.V05_DUMP_LEG_Y[0], g)
    DRIVE.emit_carriage(s, CAR_LOW, "dump_carriage")
    g = "dump_bed"
    emit_flat(s, db_floor(), frame_xy(FLOOR_Z0), "dump_floor", T, WD, g)
    sd = db_bed_side()
    for side, fr in A.pair_frames_xz(BED_YI, HWB):
        emit_flat(s, sd, fr, f"dump_side_{_tag(side)}", T, WD, g, copy=0 if side > 0 else 1)
    emit_flat(s, db_head(), frame_yz(HEAD_X0), "dump_front_wall", T, WD, g)
    emit_bracket(s, "dump_hinge_bracket", g)
    return s.groups
