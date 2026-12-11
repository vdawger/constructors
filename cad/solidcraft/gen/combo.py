import math
from dataclasses import dataclass, replace
from typing import Dict, List, Tuple

import addons as A
import body as B
import etch as E
import g2
import hw
import kin
import linkage as L
import params as P
import skate
from flats import Flat, emit_flat
from sc import Script, frame_xy, frame_yz
from sc_actuator import ACCENT, PRINTED, STEEL, Z, Drive

T = P.PLY_T
C = P.SLOT_CLR
OUT = A.OUT
SZ0, SZ1 = P.V05_SADDLE_Z0, P.V05_SADDLE_Z1
ZP = kin.ZP
H = kin.DUMP_H
O = P.V05_COMBO_O
TH = math.radians(P.V05_COMBO_SCOOP_DEG)
R_PIN = P.V05_COMBO_PIN_R
TH0 = -math.pi / 2 - TH / 2
STROKE_A = 2 * R_PIN * math.sin(TH / 2)
REAR0, REAR1 = P.V05_COMBO_REAR_X
STROKE = REAR1 - REAR0
STROKE_B = STROKE - STROKE_A
FRONT0 = P.V05_COMBO_FRONT_X0
FRONT1 = FRONT0 + STROKE
PIN0 = L.polar(O, R_PIN, TH0)
PIN_TOP_Z = PIN0[1]
PIN_LOW_Z = O[1] - R_PIN
SLOT_R = 1.65
CX, CZ = P.V05_COMBO_SCOOP_C
LS, HB = P.V05_COMBO_SCOOP_LEN, P.V05_COMBO_SCOOP_BACK_H
SY0, SY1 = P.V05_COMBO_SCOOP_SIDE_Y
BY0, BY1 = P.V05_COMBO_BED_SIDE_Y
RAIL_Y1 = P.V05_COMBO_RAIL_Y[1]
EAR_Y0 = P.V05_COMBO_EAR_Y[0]
LUG = P.V05_COMBO_LUG
FLOOR_Z0 = A.FLOOR_Z0
FLOOR_Z1 = FLOOR_Z0 + T
BED_X1 = P.V05_COMBO_BED_FRONT_X1
FRONT_X0 = BED_X1 - T
SIDE_TABS_X = (H[0] + 15.0, H[0] + 60.0, H[0] + 100.0)
FRONT_TABS_Y = (-15.0, 15.0)
FRONT_SIDE_TAB_V = (6.0, 14.0)
SCOOP_FLOOR_TABS_X = (CX + 8.0, CX + LS - 8.0)
SCOOP_BACK_TABS_Z = (CZ + 6.0, CZ + HB - 5.0)
REAR_PLATE_Z = A.REAR_PLATE_Z


def _chute_points() -> List[L.Pt]:
    return [L.rot_about((CX - T, CZ + HB), O, TH), L.rot_about((CX, CZ + HB), O, TH)]


SIDE_TOP = min(p[1] for p in _chute_points()) - P.V05_COMBO_RIM_DROP
TG = (H[0] - 2.0, SIDE_TOP - 4.0)
TG_HALF_Y = BY0 - 0.2
TG_Z = (FLOOR_Z1 + 0.2, TG[1] - 4.0)
BED_S0 = STROKE_A + P.V05_COMBO_BED_DWELL
LINK_LEN = L.norm(L.sub(LUG, (REAR0 + BED_S0, ZP)))
LUG_SLOT0 = (LUG[0] - BED_S0, LUG[1])
LINK_C0 = (REAR0, ZP)
LINK_PSI0 = L.ang(L.sub(LUG_SLOT0, LINK_C0))


class ComboDrive(Drive):
    def tails(self):
        x0 = FRONT1 + P.ACT_CAR_HALF_L + 1.0
        return [("", self.tail_xs()), ("_front", (x0, x0 + P.ACT_TAIL_LEN))]

    def screw_span(self):
        rear = self.tails()[0][1]
        front = self.tails()[1][1]
        return rear[0] + 0.5, front[1] - 0.5

    def front_slot(self):
        hw = P.ACT_SLOT_W / 2
        return (FRONT0 - P.ACT_CAR_HALF_L, -hw, FRONT1 + P.ACT_CAR_HALF_L, hw)

    def cover_slots(self):
        r = P.ACT_BOSS_D / 2 + P.V05_COVER_CLR
        c = P.V05_COVER_CLR
        c0, c1 = P.V05_COMBO_CROSSBAR_X
        return [(self.x_lo - r, self.x_hi + r, ZP - r, ZP + r), (FRONT0 + c0 - c, FRONT1 + c1 + c, ZP - c, Z + P.ACT_CAR_HALF_H + c)]

    def front_gap(self) -> float:
        return (FRONT0 - P.ACT_CAR_HALF_L) - self.block_xs()[1]

    def emit_front_carriage(self, s: Script, xc: float, group: str) -> None:
        hl, hw, hh = P.ACT_CAR_HALF_L, P.ACT_CAR_HALF_W, P.ACT_CAR_HALF_H
        b = "combo_front_carriage"
        s.box(b, xc - hl, -hw, Z - hh, xc + hl, hw, Z + hh, color=ACCENT, group=group)
        kw = P.ACT_KEY_W / 2
        s.box(b, xc - hl + 1.5, -kw, SZ0 + 0.4, xc + hl - 1.5, kw, Z - hh + 0.01, op="join")
        c0, c1 = P.V05_COMBO_CROSSBAR_X
        s.box(b, xc + c0, -EAR_Y0, ZP, xc + c1, EAR_Y0, Z + hh, op="join")
        s.cyl_x(b, 0, Z, 3.4, xc - hl - 0.1, xc + hl + 0.1, op="cut")
        s.cut_prism(b, {"origin": [xc - 1.3, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(0, Z, P.NUT_M3_AF + 0.15)], t=2.6)


DRIVE = ComboDrive(-1, REAR0, REAR1, "combo_act")


@dataclass
class ComboPose:
    s: float
    scoop: float
    bed: float
    link: float


def scoop_angle(s: float) -> float:
    if s >= STROKE_A:
        return TH
    c = max(-1.0, min(1.0, (PIN0[0] + s - O[0]) / R_PIN))
    return -math.acos(c) - TH0


def bed_angle(s: float) -> float:
    if s <= BED_S0:
        return 0.0
    p = (REAR0 + s, ZP)

    def f(b: float) -> float:
        return LINK_LEN - L.norm(L.sub(L.rot_about(LUG, H, b), p))
    lo, hi = 0.0, 1.5
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if f(m) > 0:
            lo = m
        else:
            hi = m
    return lo


def pose(s: float) -> ComboPose:
    b = bed_angle(s)
    top = L.rot_about(LUG, H, b) if s > BED_S0 else (LUG_SLOT0[0] + s, LUG_SLOT0[1])
    psi = L.ang(L.sub(top, (REAR0 + s, ZP)))
    rel = (psi - LINK_PSI0 + math.pi) % (2 * math.pi) - math.pi
    return ComboPose(s, scoop_angle(s), b, rel)


def check_layout(holes) -> None:
    missing = [p for p in P.V05_COMBO_DECK_PINS if p not in holes]
    if missing:
        raise SystemExit(f"combo pegs not on a usable deck hole: {missing}")
    if round(DRIVE.gear_gap(), 6) < 0.3 or round(DRIVE.front_gap(), 6) < 0.3:
        raise SystemExit(f"combo carriages reach the gear block: {DRIVE.gear_gap():.2f} / {DRIVE.front_gap():.2f} mm")
    gap = min(L.norm(L.sub(p, (BED_X1, SIDE_TOP))) for p in _chute_points())
    if BED_X1 >= min(p[0] for p in _chute_points()) or gap < 3.0:
        raise SystemExit(f"bed rim is {gap:.2f} mm from the dumped scoop chute")
    z0, z1 = P.V05_COMBO_EAR_Z
    if PIN_LOW_Z - SLOT_R < z0 + 1.5 or PIN_TOP_Z + SLOT_R > z1 - 1.5:
        raise SystemExit("combo ear wall under 1.5 mm around the cam slot")
    if P.V05_COMBO_BED_DWELL < P.V05_COMBO_MIN_BED_DWELL:
        raise SystemExit(f"combo bed starts {P.V05_COMBO_BED_DWELL:.1f} mm after the scoop parks, under {P.V05_COMBO_MIN_BED_DWELL:.1f} mm")
    if math.degrees(bed_angle(STROKE)) < 30.0:
        raise SystemExit(f"combo bed tips only {math.degrees(bed_angle(STROKE)):.1f} deg")


def _slot(x0, y0, x1, y1):
    return (x0 - C / 2, y0 - C / 2, x1 + C / 2, y1 + C / 2)


def _pair(y0: float, y1: float):
    return A.pair_frames_xz(y0, y1)


def cb_saddle() -> Flat:
    f = Flat("combo_saddle", "CB-SADDLE", kit="combo")
    hy = P.V05_COMBO_SADDLE_HALF_Y
    wx0, wx1 = P.V05_COMBO_WING_X
    f.add_rects += [(-P.END_X1, -hy, P.V05_COMBO_SADDLE_FRONT_X, hy),
                    (P.DUMP_STRIP_X[0], -A.STRIP_TAB_HALF_Y, -P.END_X1 + 1, A.STRIP_TAB_HALF_Y),
                    (wx0, hy - 1, wx1, RAIL_Y1), (wx0, -RAIL_Y1, wx1, -hy + 1)]
    for s in (1, -1):
        a, b = sorted((s * P.V05_COMBO_RAIL_Y[0], s * P.V05_COMBO_RAIL_Y[1]))
        f.cut_rects += [_slot(x - P.TAB_LEN / 2, a, x + P.TAB_LEN / 2, b) for x in P.V05_COMBO_RAIL_TABS_X]
    f.cut_rects += [DRIVE.slot(), DRIVE.front_slot(), DRIVE.gear_slot()]
    f.holes += [(x, y, P.DECK_PIN_D) for x, y in P.V05_COMBO_DECK_PINS]
    f.holes += [(x, y, 7.5) for x, y in P.DECK_SCREWS]
    f.holes += [(x, y, 7.5) for x, y in skate.hatch_screws()]
    f.holes += DRIVE.saddle_holes()
    f.cut_rects += CB_CAB.base_slots()
    return f


def cb_rail() -> Flat:
    f = Flat("combo_rail", "CB-RAIL", qty=2, kit="combo")
    x0, x1 = P.V05_COMBO_RAIL_X
    f.add_rects.append((x0, SZ1, x1, FLOOR_Z0))
    f.add_rects += [(x - P.TAB_LEN / 2, SZ0, x + P.TAB_LEN / 2, SZ1 + 1) for x in P.V05_COMBO_RAIL_TABS_X]
    f.add_hulls.append(([(O[0], O[1], 6.5)], [(x1 - 8.0, SZ1), (x1, SZ1), (x1, FLOOR_Z0), (x1 - 8.0, FLOOR_Z0)]))
    f.holes.append((O[0], O[1], P.HOLE_M3))
    f.etch += [E.bolts([(x, FLOOR_Z0 - 3.0) for x in range(-52, 30, 8)], 1.2), E.bolt_ring(O[0], O[1], 3.8, 6, 1.0)]
    f.etch_text.append(("G3", -45.0, 44.0, 6.0))
    f.etch_faces = ("near", "far")
    return f


def cb_rear_plate() -> Flat:
    rp = P.DUMP_REAR_PLATE
    z0, z1 = REAR_PLATE_Z
    f = Flat("combo_rear_plate", "CB-REAR", kit="combo")
    f.add_rects.append((-rp["half_y"], z0, rp["half_y"], z1))
    for s in (1, -1):
        a, b = sorted((s * P.DUMP_EAR_Y[0], s * P.DUMP_EAR_Y[1]))
        f.cut_rects.append((a - C / 2, A.EAR_TAB_Z[0] - C / 2, b + C / 2, z1 + OUT))
    f.cut_rects.append(_slot(-A.STRIP_TAB_HALF_Y, SZ0, A.STRIP_TAB_HALF_Y, SZ1))
    f.cut_rects.append(skate.hitch_plate_notch(z0))
    f.holes += [(sy * P.V05_END_SCREW_Y, P.V05_END_SCREW_Z, P.HOLE_M3) for sy in (-1, 1)]
    f.etch.append(E.stripes(-30.0, 15.8, 30.0, 23.8, 3.0))
    f.etch_faces = ("near",)
    return f


def cb_ear() -> Flat:
    return replace(A.db_ear(), name="combo_hinge_ear", label="CB-EAR", kit="combo")


def cb_hinge_lug() -> Flat:
    return replace(A.db_hinge_lug(), name="combo_hinge_lug", label="CB-HLUG", kit="combo")


def cb_floor() -> Flat:
    f = Flat("combo_floor", "CB-FLOOR", kit="combo")
    wx0, wx1 = P.V05_COMBO_BED_WING_X
    f.add_rects += [(H[0], -BY1, BED_X1, BY1), (wx0, BY1 - 1, wx1, RAIL_Y1), (wx0, -RAIL_Y1, wx1, -BY1 + 1)]
    for s in (1, -1):
        a, b = sorted((s * BY0, s * BY1))
        f.cut_rects += [_slot(x - 5.0, a, x + 5.0, b) for x in SIDE_TABS_X]
        a, b = sorted((s * P.DUMP_HINGE_LUG_Y[0], s * P.DUMP_HINGE_LUG_Y[1]))
        f.cut_rects.append(_slot(H[0] + 2.0, a, H[0] + 8.0, b))
        a, b = sorted((s * P.V05_COMBO_LUG_Y[0], s * P.V05_COMBO_LUG_Y[1]))
        f.cut_rects.append(_slot(LUG[0] - 4.0, a, LUG[0] + 4.0, b))
    f.cut_rects += [_slot(FRONT_X0, y - 5.0, BED_X1, y + 5.0) for y in FRONT_TABS_Y]
    return f


def cb_side() -> Flat:
    f = Flat("combo_side", "CB-SIDE", qty=2, kit="combo")
    f.add_rects.append((H[0], FLOOR_Z1, BED_X1, SIDE_TOP))
    f.add_rects += [(x - 5.0, FLOOR_Z0, x + 5.0, FLOOR_Z1 + 1.0) for x in SIDE_TABS_X]
    v0, v1 = FRONT_SIDE_TAB_V
    f.cut_rects.append((FRONT_X0 - C / 2, FLOOR_Z1 + v0 - C / 2, BED_X1 + OUT, FLOOR_Z1 + v1 + C / 2))
    f.add_hulls.append(([(TG[0], TG[1], 4.5)], [(H[0], SIDE_TOP - 9.0), (H[0] + 4.0, SIDE_TOP - 9.0), (H[0] + 4.0, SIDE_TOP), (H[0], SIDE_TOP)]))
    f.holes.append((TG[0], TG[1], P.HOLE_M3))
    f.etch += A.body_side_etch(H[0] + 6.0, FRONT_X0 - 4.0, FLOOR_Z1 + 2.5, SIDE_TOP - 3.0)
    f.etch_text.append(("CONSTRUCTORS", -8.0, 0.5 * (FLOOR_Z1 + SIDE_TOP) - 0.5, 6.0))
    f.etch_faces = ("near", "far")
    return f


def cb_front_wall() -> Flat:
    f = Flat("combo_front_wall", "CB-HEAD", kit="combo")
    v0, v1 = FRONT_SIDE_TAB_V
    f.add_rects += [(-BY0 + C, FLOOR_Z1, BY0 - C, SIDE_TOP), (-BY1, FLOOR_Z1 + v0, BY1, FLOOR_Z1 + v1)]
    f.add_rects += [(y - 5.0, FLOOR_Z0, y + 5.0, FLOOR_Z1 + 1.0) for y in FRONT_TABS_Y]
    f.etch.append(E.grille(-27.0, FLOOR_Z1 + 4.0, 27.0, SIDE_TOP - 4.0, 5, 1.4))
    f.etch_faces = ("far",)
    return f


def cb_lift_lug() -> Flat:
    f = Flat("combo_lift_lug", "CB-LLUG", qty=2, kit="combo")
    lx, lz = LUG
    sx, sz = LUG_SLOT0
    f.add_hulls.append(([(lx, lz, 4.5), (sx, sz, 4.5)], [(lx - 6.0, FLOOR_Z0 - 3.0), (lx + 6.0, FLOOR_Z0 - 3.0), (lx + 6.0, FLOOR_Z0), (sx, FLOOR_Z0)]))
    f.add_rects.append((lx - 4.0, FLOOR_Z0 - 1.0, lx + 4.0, FLOOR_Z1))
    f.cut_hulls.append(([(lx, lz, (P.BUSHING_HOLE + 0.2) / 2), (sx, sz, (P.BUSHING_HOLE + 0.2) / 2)], ()))
    return f


def cb_bed_link() -> Flat:
    f = Flat("combo_bed_link", "CB-LINK", qty=2, kit="combo")
    for x, z in (LUG_SLOT0, LINK_C0):
        f.holes.append((x, z, P.BUSHING_HOLE))
    f.add_hulls.append(([(LUG_SLOT0[0], LUG_SLOT0[1], 4.0), (LINK_C0[0], LINK_C0[1], 4.5)], ()))
    return f


def cb_tailgate() -> Flat:
    f = Flat("combo_tailgate", "CB-GATE", kit="combo")
    f.add_rects.append((-TG_HALF_Y, TG_Z[0], TG_HALF_Y, TG_Z[1]))
    f.etch.append(E.chevrons(-TG_HALF_Y + 2.5, TG_Z[0] + 2.0, TG_HALF_Y - 2.5, TG_Z[1] - 2.0, 3.5))
    f.etch_faces = ("near",)
    return f


def cb_scoop_side() -> Flat:
    f = Flat("combo_scoop_side", "CB-SC-SIDE", qty=2, kit="combo")
    f.add_polys.append([(CX - T, CZ - T), (CX + LS, CZ - T), (CX + LS, CZ + 4.0), (CX + 0.55 * LS, CZ + HB), (CX - T, CZ + HB)])
    f.cut_each += [((), g2.rect_pts(*_slot(x - 5.0, CZ - T - OUT, x + 5.0, CZ))) for x in SCOOP_FLOOR_TABS_X]
    f.cut_each += [((), g2.rect_pts(*_slot(CX - T - OUT, z - 4.0, CX, z + 4.0))) for z in SCOOP_BACK_TABS_Z]
    f.etch.append(E.stripes(CX + 6.0, CZ + 1.5, CX + LS - 3.0, CZ + 6.0, 2.2))
    f.etch_text.append(("G3", CX + 14.0, CZ + 14.0, 6.0))
    f.etch_faces = ("near", "far")
    return f


def cb_scoop_floor() -> Flat:
    f = Flat("combo_scoop_floor", "CB-SC-FLOOR", kit="combo")
    f.add_rects.append((CX - T, -SY0 + C, CX + LS, SY0 - C))
    for s in (1, -1):
        a, b = sorted((s * (SY0 - 1.0), s * SY1))
        f.add_rects += [(x - 5.0, a, x + 5.0, b) for x in SCOOP_FLOOR_TABS_X]
    return f


def cb_scoop_back() -> Flat:
    f = Flat("combo_scoop_back", "CB-SC-BACK", kit="combo")
    f.add_rects.append((-SY0 + C, CZ, SY0 - C, CZ + HB))
    for s in (1, -1):
        a, b = sorted((s * (SY0 - 1.0), s * SY1))
        f.add_rects += [(a, z - 4.0, b, z + 4.0) for z in SCOOP_BACK_TABS_Z]
    return f


def cb_arm() -> Flat:
    f = Flat("combo_arm", "CB-ARM", qty=2, kit="combo")
    f.add_hulls.append(([(O[0], O[1], 6.5), (PIN0[0], PIN0[1], 4.5), (CX + 2.0, CZ + HB - 4.0, 3.0), (CX + 24.0, CZ + 2.0, 3.0)], ()))
    f.holes += [(O[0], O[1], P.HOLE_M3), (PIN0[0], PIN0[1], P.HOLE_M3)]
    return f


def cb_ear_cam() -> Flat:
    f = Flat("combo_cam_ear", "CB-CAM", qty=2, kit="combo")
    sx = PIN0[0]
    z0, z1 = P.V05_COMBO_EAR_Z
    f.add_rects.append((sx - STROKE_B - 4.0, z0, sx + 4.5, z1))
    f.cut_each += [([(sx, PIN_LOW_Z, SLOT_R), (sx, PIN_TOP_Z, SLOT_R)], ()),
                   ([(sx - STROKE_B - 0.3, PIN_TOP_Z, SLOT_R), (sx, PIN_TOP_Z, SLOT_R)], ())]
    return f


CB_CAB = B.Shell("combo_cab", "CB-CAB", "combo", 50.5, 64.0, 30.0, SZ1, 70.0, side_z0=51.3, rear=False, roof_x=(50.5, 64.0),
                 end_tab_y=20.0, tab=4.0, windows={"side": [(53.0, 53.0, 59.5, 64.0)], "front": [(-23.0, 57.5, 23.0, 64.5), (-11.8, SZ0 - 1.0, 11.8, 55.2)]})
CB_BEACON = (57.0, 0.0)


def cb_body() -> Dict[str, Flat]:
    cab = CB_CAB.flats()
    cab["front"].etch += [E.bolts([(-20.5, 45.0), (20.5, 45.0)], 5.0), E.stripes(-26.0, 34.5, 26.0, 38.5, 2.0)]
    cab["roof"].holes.append((CB_BEACON[0], CB_BEACON[1], P.V05_BODY_PEG_HOLE))
    return cab


def flats() -> List[Flat]:
    return [cb_saddle(), cb_rail(), cb_rear_plate(), cb_ear(), cb_floor(), cb_side(), cb_front_wall(), cb_hinge_lug(), cb_lift_lug(),
            cb_bed_link(), cb_tailgate(), cb_scoop_side(), cb_scoop_floor(), cb_scoop_back(), cb_arm(), cb_ear_cam(), *cb_body().values()]


def _tag(side: int) -> str:
    return "left" if side > 0 else "right"


def emit(s: Script) -> Dict[str, List[str]]:
    W, WD = A.WOOD, A.WOOD_DARK
    g = "combo_frame"
    emit_flat(s, cb_saddle(), frame_xy(SZ0), "combo_saddle", T, WD, g)
    rl = cb_rail()
    for side, fr in _pair(*P.V05_COMBO_RAIL_Y):
        emit_flat(s, rl, fr, f"combo_rail_{_tag(side)}", T, W, g, copy=0 if side > 0 else 1)
    emit_flat(s, cb_rear_plate(), frame_yz(A.REAR_X0), "combo_rear_plate", T, W, g)
    er = cb_ear()
    for side, fr in _pair(*P.DUMP_EAR_Y):
        emit_flat(s, er, fr, f"combo_hinge_ear_{_tag(side)}", T, W, g, copy=0 if side > 0 else 1)
    hw.rod_nuts(s, "combo_hinge", "y", H, -P.DUMP_EAR_Y[1], P.DUMP_EAR_Y[1], g)
    for side in (1, -1):
        hw.bolt(s, f"combo_scoop_pivot_{_tag(side)}", "y", O, side * P.V05_COMBO_ARM_Y[0], side * RAIL_Y1, g)
    DRIVE.emit_fixed(s, g)
    DRIVE.emit_cover(s, g)
    CB_CAB.emit(s, cb_body(), g)
    B.emit_beacon(s, "combo_beacon", CB_BEACON[0], CB_BEACON[1], CB_CAB.z1, g)
    A.emit_pegs(s, "combo", P.V05_COMBO_DECK_PINS, g)
    g = "combo_scoop"
    sd = cb_scoop_side()
    for side, fr in _pair(SY0, SY1):
        emit_flat(s, sd, fr, f"combo_scoop_side_{_tag(side)}", T, WD, g, copy=0 if side > 0 else 1)
    emit_flat(s, cb_scoop_floor(), frame_xy(CZ - T), "combo_scoop_floor", T, WD, g)
    emit_flat(s, cb_scoop_back(), frame_yz(CX - T), "combo_scoop_back", T, WD, g)
    am = cb_arm()
    for side, fr in _pair(*P.V05_COMBO_ARM_Y):
        emit_flat(s, am, fr, f"combo_arm_{_tag(side)}", T, W, g, copy=0 if side > 0 else 1)
    for side in (1, -1):
        s.cyl_y(f"combo_drive_pin_{_tag(side)}", PIN0[0], PIN0[1], 2.9, side * (EAR_Y0 + 0.15), side * (P.V05_COMBO_ARM_Y[1] - 0.2), color=STEEL, group=g)
    g = "combo_bed"
    emit_flat(s, cb_floor(), frame_xy(FLOOR_Z0), "combo_floor", T, WD, g)
    sd = cb_side()
    for side, fr in _pair(BY0, BY1):
        emit_flat(s, sd, fr, f"combo_side_{_tag(side)}", T, WD, g, copy=0 if side > 0 else 1)
    emit_flat(s, cb_front_wall(), frame_yz(FRONT_X0), "combo_front_wall", T, WD, g)
    for fl, yr in ((cb_hinge_lug(), P.DUMP_HINGE_LUG_Y), (cb_lift_lug(), P.V05_COMBO_LUG_Y)):
        for side, fr in _pair(*yr):
            emit_flat(s, fl, fr, f"{fl.name}_{_tag(side)}", T, WD, g, copy=0 if side > 0 else 1)
    g = "combo_tailgate"
    emit_flat(s, cb_tailgate(), frame_yz(TG[0] - T / 2), "combo_tailgate", T, W, g)
    px, pz = TG
    for side in (1, -1):
        b = f"combo_tailgate_clip_{_tag(side)}"
        y0, y1 = sorted((side * P.V05_COMBO_TG_CLIP_Y[0], side * P.V05_COMBO_TG_CLIP_Y[1]))
        s.box(b, px - 3.5, y0, TG_Z[1] - 3.5, px + 3.5, y1, pz + 3.5, color=PRINTED, group=g)
        s.box(b, px - T / 2 - 0.05, y0 - 0.1, TG_Z[1] - 3.6, px + T / 2 + 0.05, y1 + 0.1, TG_Z[1] + 0.1, op="cut")
        s.cyl_y(b, px, pz, P.HOLE_M3, y0 - 0.1, y1 + 0.1, op="cut")
    hw.rod_nuts(s, "combo_tailgate", "y", TG, -BY1, BY1, g)
    g = "combo_bed_links"
    lk = cb_bed_link()
    for side, fr in _pair(*P.V05_COMBO_BED_LINK_Y):
        emit_flat(s, lk, fr, f"combo_bed_link_{_tag(side)}", T, W, g, copy=0 if side > 0 else 1)
    g = "combo_front_carriage"
    DRIVE.emit_front_carriage(s, FRONT0, g)
    ce = cb_ear_cam()
    for side, fr in _pair(*P.V05_COMBO_EAR_Y):
        emit_flat(s, ce, fr, f"combo_cam_ear_{_tag(side)}", T, W, g, copy=0 if side > 0 else 1)
    DRIVE.emit_carriage(s, REAR0, "combo_rear_carriage")
    A.link_bolt(s, "combo_link_root", LINK_C0, "combo_bed_links", "combo_rear_carriage")
    return s.groups


def keys(steps_up: int, hold: int = 0, attach: int = 0, back: bool = False) -> Tuple[int, List[dict]]:
    seq: List[float] = [0.0] * attach
    seq += [STROKE * i / steps_up for i in range(steps_up + 1)]
    seq += [STROKE] * hold
    if back:
        seq += [STROKE * (steps_up - i) / steps_up for i in range(1, steps_up + 1)]
    names = ("Front carriage", "Rear carriage", "Scoop pivot", "Bed hinge", "Bed link pivot")
    pts: Dict[str, List[List[float]]] = {n: [] for n in names}
    for i, sv in enumerate(seq):
        q = pose(sv)
        vals = (sv, sv, math.degrees(q.scoop), math.degrees(q.bed), math.degrees(q.link))
        for n, v in zip(names, vals):
            pts[n].append([i, round(v, 4)])
    out = [{"joint": n, "points": p} for n, p in pts.items()]
    if attach:
        out.append({"joint": "Combo attach", "points": [[0, 90], [attach, 0], [len(seq) - 1, 0]]})
    return len(seq) - 1, out
