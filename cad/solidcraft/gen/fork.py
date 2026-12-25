import functools
import math
from typing import Dict, List, Tuple

from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import addons as A
import body as B
import etch as E
import g2
import hw
import params as P
from flats import Flat, emit_flat
from sc import Script, frame_xy, frame_yz
from sc_actuator import Drive

T = P.PLY_T
C = P.SLOT_CLR
SZ0, SZ1 = P.V05_SADDLE_Z0, P.V05_SADDLE_Z1
Z = P.V05_ACT_Z
GW = P.V05_GEAR_T
TEETH = P.V05_FORK_CROWN_T
SX = P.V05_FORK_SCREW_X
PITCH_R = P.G_MOD * TEETH / 2
TIP_R = PITCH_R + P.G_MOD
ROOT_R = PITCH_R - 1.25 * P.G_MOD
CR0, CR1 = P.V05_FORK_CROWN_R
PINION_X = SX - 0.5 * (CR0 + CR1)
ZC = Z + PITCH_R
TOOTH_Z = (ZC - P.G_MOD, ZC + 1.25 * P.G_MOD)
DISC_Z = (TOOTH_Z[1], TOOTH_Z[1] + P.V05_FORK_CROWN_DISC_T)
HUB_D, HUB_H = P.V05_FORK_CROWN_HUB
HUB_TOP = DISC_Z[1] + HUB_H
STEP = 2 * math.pi / TEETH
LIFT_MAX = P.V05_FORK_LIFT
CAR_Z0 = HUB_TOP + P.V05_FORK_CAR_CLR
CAR_H = P.V05_FORK_CAR_H
CAR_X0 = P.V05_FORK_CAR_X0
CAR_HY = P.V05_FORK_CAR_HALF_Y
PEG_R = P.V05_FORK_PEG_D / 2
SLOT_R = P.V05_FORK_SLOT_W / 2
SLOT_TOP = CAR_Z0 + LIFT_MAX + P.V05_FORK_PEG_DZ[1] + SLOT_R + 0.3
MX0, MX1 = P.V05_FORK_MAST_X
MY0, MY1 = P.V05_FORK_MAST_Y
TAB = P.V05_FORK_TAB_HALF
TIE_Z0 = SLOT_TOP + P.V05_FORK_BRIDGE
TIE_Z1 = TIE_Z0 + T
BX = SX + CR1 + P.V05_FORK_BACK_GAP
BZ0 = P.V05_FORK_BACK_Z0
BZ1 = CAR_Z0 + CAR_H
BHY = P.V05_FORK_BACK_HALF_Y
TINE_TAB_Z = (BZ0 + 12.0, BZ0 + 30.0)
TINE_PAIRS = (P.V05_FORK_TINE_Y, P.V05_FORK_TINE_Y_OUTER)
SHANK_X1 = BX + T + P.V05_FORK_SHANK_L
TIP_X = BX + P.V05_FORK_TINE_L
BOLT_Y, BOLT_DZ = P.V05_FORK_BACK_BOLT
NUT_FACE = BX - 6.0
NUT_AF = P.NUT_M3_AF + 0.15
FRAME, CARRIAGE = "fork_frame", "fork_carriage"


class ForkDrive(Drive):
    def tails(self):
        return []

    def cover_slots(self):
        return []

    def cover_xs(self):
        c = P.V05_COVER_CLR / 3
        bx0, _ = self.block_xs()
        return bx0 - c - P.V05_COVER_WALL, self.g + GW / 2 + 1.0 + c + P.V05_COVER_WALL

    def screw_span(self):
        bx0, _ = self.block_xs()
        return bx0, PINION_X + GW / 2 + 1.0

    def emit_cover(self, s: Script, group: str) -> None:
        super().emit_cover(s, group)
        _, x1 = self.cover_xs()
        s.cyl_x(f"{self.p}_cover", 0, Z, 4.0, x1 - P.V05_COVER_WALL - 0.1, x1 + 0.1, op="cut")


DRIVE = ForkDrive(1, 0.0, 0.0, "fork_act", Z, P.V05_FORK_COVER_TOP_Z)


def _pinion_shadow(r: float, phi: float) -> Polygon:
    cx, cy = SX + r * math.cos(phi), r * math.sin(phi)
    et = (-math.sin(phi), math.cos(phi))
    x0, x1 = PINION_X - GW / 2, PINION_X + GW / 2
    prof = Polygon(g2.involute_gear(P.G_MOD, TEETH, 0.0))
    n = int(P.V05_FORK_CROWN_SWEEP_DEG / P.V05_FORK_CROWN_STEP_DEG)
    out = []
    for i in range(-n, n + 1):
        a = math.radians(i * P.V05_FORK_CROWN_STEP_DEG)
        ca, sa = math.cos(a), math.sin(a)
        ax, ay = SX + ca * (cx - SX) - sa * cy, sa * (cx - SX) + ca * cy
        bx, by = ca * et[0] - sa * et[1], sa * et[0] + ca * et[1]
        q = affinity.affine_transform(affinity.rotate(prof, a, origin=(0, 0), use_radians=True), [1 / by, 0, 0, 1, -ay / by, Z])
        if abs(bx) < 1e-9:
            if x0 <= ax <= x1:
                out.append(q)
            continue
        u0, u1 = sorted(((x0 - ax) / bx, (x1 - ax) / bx))
        out.append(q.intersection(box(max(u0, -50.0), 0.0, min(u1, 50.0), 100.0)))
    return unary_union([g for g in out if not g.is_empty])


@functools.lru_cache(maxsize=None)
def crown_slices() -> Tuple[Tuple[float, float, Tuple[Tuple[float, float], ...]], ...]:
    phi = math.pi + STEP / 2
    n = P.V05_FORK_CROWN_SLICES
    rs = [CR0 + (CR1 - CR0) * i / n for i in range(n + 1)]
    out = []
    for r0, r1 in zip(rs, rs[1:]):
        shadow = unary_union([_pinion_shadow(r, phi) for r in (r0, 0.5 * (r0 + r1), r1)]).buffer(P.V05_FORK_GEAR_CLR)
        w = r1 * math.sin(STEP / 2) + 0.5
        free = box(-w, TOOTH_Z[0], w, TOOTH_Z[1] + 0.01).difference(shadow)
        tooth = next(g for g in getattr(free, "geoms", [free]) if g.contains(Point(0.0, ZC)))
        tooth = tooth.simplify(0.01)
        out.append((r0, r1, tuple(tooth.exterior.coords[:-1])))
    return tuple(out)


def crown_min_width() -> float:
    return min(Polygon(pts).intersection(box(-5.0, ZC - 0.01, 5.0, ZC + 0.01)).bounds[2] * 2 for _, _, pts in crown_slices())


def check_layout() -> None:
    if TIP_R + Z > DISC_Z[0] - P.V05_FORK_MESH_CLR + 1e-6:
        raise SystemExit("fork pinion tips reach the crown disc")
    if TOOTH_Z[0] < Z + ROOT_R + P.V05_FORK_MESH_CLR - 1e-6:
        raise SystemExit("crown teeth reach the pinion roots")
    if PINION_X - GW / 2 < P.V05_FORK_TAIL_X[1] + 1.0:
        raise SystemExit("fork pinion runs into the shaft tail block")
    if SX - P.V05_FORK_FOOT_D / 2 < PINION_X + GW / 2 + 1.0:
        raise SystemExit("fork pinion runs into the screw foot")
    if CR1 > MY0 - 1.0 or CAR_HY > MY0 - 0.5:
        raise SystemExit("crown or carriage reaches the mast plates")
    if crown_min_width() < 0.8:
        raise SystemExit(f"crown teeth only {crown_min_width():.2f} mm thick at the pitch line")
    wheel_x = P.V05_X_FRONT + P.V05_WHEEL_D / 2
    if BX < wheel_x + P.V05_FORK_WHEEL_CLR:
        raise SystemExit(f"fork backplate at x {BX:.1f} is within {P.V05_FORK_WHEEL_CLR} mm of the front tyres at {wheel_x:.1f}")
    if CAR_Z0 + LIFT_MAX + CAR_H + P.V05_FORK_TIE_CLR > TIE_Z0:
        raise SystemExit("raised fork carriage reaches the mast tie")
    if any(abs(x - SX) < SLOT_R + TAB + 1.0 for x in P.V05_FORK_MAST_TABS_X):
        raise SystemExit("mast tab runs into the carriage slot")


def _tab_slots() -> List[Tuple[float, float, float, float]]:
    out = []
    for sg in (1, -1):
        a, b = sorted((sg * MY0, sg * MY1))
        out += [A._slot(x - TAB, a, x + TAB, b) for x in P.V05_FORK_MAST_TABS_X]
    return out


def fk_saddle() -> Flat:
    f = Flat("fork_saddle", "FK-SADDLE", kit="forklift")
    hy = P.V05_LOADER_SADDLE_HALF_Y
    f.add_rects.append((-P.END_X1, -hy, MX1, hy))
    f.cut_rects += [(P.END_X1 - C / 2, y - (P.TAB_LEN + C) / 2, P.END_X1 + T + C / 2, y + (P.TAB_LEN + C) / 2) for y in A.MOUNT_TABS_Y]
    f.cut_rects += _tab_slots()
    f.cut_rects.append(DRIVE.gear_slot())
    f.holes += [(x, y, P.DECK_PIN_D) for x, y in P.V05_FORK_DECK_PINS]
    f.holes += DRIVE.saddle_holes() + [(0.5 * sum(P.V05_FORK_TAIL_X), 0.0, P.HOLE_M3)]
    f.etch.append(E.diamond_plate(12.5, -26.0, 40.0, 26.0, 5.0, 3.4, 1.1))
    f.etch_faces = ("far",)
    return f


BODY_Z = SZ1 + T
HOOD = B.Shell("fork_hood", "FK-HOOD", "forklift", -62.0, -25.2, 27.0, BODY_Z, 60.0, front=False, roof_x=(-63.0, -25.2))
CAB = B.Shell("fork_cab", "FK-CAB", "forklift", -25.0, 1.0, 24.0, BODY_Z, 88.0, roof_ov=1.5, end_tab_y=16.5, tab=6.0,
                 windows={"side": [(-20.5, 59.0, -4.5, 81.0)], "front": [(-17.0, 59.0, 17.0, 81.0), (-11.8, SZ0, 11.8, P.V05_FORK_COVER_TOP_Z + P.V05_COVER_WALL + 0.6)],
                          "rear": [(-15.0, 62.0, 15.0, 81.0)]})
STACK = (-33.0, -16.0)
BEACON = (-12.0, 0.0)


def fk_body_floor() -> Flat:
    f = Flat("fork_body_floor", "FK-FLOOR", kit="forklift")
    hy = P.V05_BODY_HALF_W
    f.add_rects.append((-63.0, -hy, 4.0, hy))
    f.cut_rects.append((-11.4, -11.8, 4.0 + A.OUT, 11.8))
    f.cut_rects += HOOD.base_slots() + CAB.base_slots()
    f.etch += [E.stripes(-24.0, s0, 0.0, s0 + 7.5, 2.5) for s0 in (25.0, -32.5)]
    f.etch_faces = ("far",)
    return f


def fk_body() -> Dict[str, Flat]:
    hood = HOOD.flats()
    hood["side"].etch += [E.grille(-56.0, 42.0, -36.0, 53.0, 4, 1.2), E.frame(-60.0, 38.5, -27.5, 55.0, 0.6)]
    hood["rear"].etch += [E.grille(-17.0, 41.0, 17.0, 54.0, 6, 1.2), E.bolts([(-20.5, 51.0), (20.5, 51.0)], 3.5), E.stripes(-21.0, 37.5, 21.0, 39.8, 1.6)]
    hood["roof"].etch += [E.grille(-58.0, -10.0, -42.0, 10.0, 5, 1.2)]
    hood["roof"].holes.append((STACK[0], STACK[1], P.V05_BODY_PEG_HOLE))
    cab = CAB.flats()
    cab["side"].etch += [E.frame(-22.0, 38.5, -3.0, 83.0, 0.6), E.line((-8.0, 55.0), (-4.5, 55.0), 0.9), E.stripes(-21.0, 39.5, -4.0, 43.5, 2.0)]
    cab["roof"].etch.append(E.frame(-24.5, -23.5, 0.5, 23.5, 0.6))
    cab["roof"].holes.append((BEACON[0], BEACON[1], P.V05_BODY_PEG_HOLE))
    return {**{f"hood_{k}": v for k, v in hood.items()}, **{f"cab_{k}": v for k, v in cab.items()}}


def emit_body(s: Script, g: str) -> None:
    emit_flat(s, fk_body_floor(), frame_xy(SZ1), "fork_body_floor", T, A.WOOD_DARK, g)
    parts = fk_body()
    HOOD.emit(s, {k[5:]: v for k, v in parts.items() if k.startswith("hood_")}, g)
    CAB.emit(s, {k[4:]: v for k, v in parts.items() if k.startswith("cab_")}, g)
    B.emit_stack(s, "fork_exhaust", STACK[0], STACK[1], HOOD.z1, 20.0, g)
    B.emit_beacon(s, "fork_beacon", BEACON[0], BEACON[1], CAB.z1, g)


def fk_mast() -> Flat:
    f = Flat("fork_mast", "FK-MAST", qty=2, kit="forklift")
    f.add_rects.append((MX0, SZ1, MX1, TIE_Z0))
    f.add_rects += [(x - TAB, SZ0, x + TAB, SZ1 + 1.0) for x in P.V05_FORK_MAST_TABS_X]
    f.add_rects += [(x - TAB, TIE_Z0 - 1.0, x + TAB, TIE_Z1) for x in P.V05_FORK_MAST_TABS_X]
    f.cut_rects.append((SX - SLOT_R, SZ1 - 1.0, SX + SLOT_R, SLOT_TOP))
    f.etch.append(E.stripes(MX0 + 2.0, SZ1 + 26.0, SX - SLOT_R - 2.0, SZ1 + 38.0, 2.5))
    f.etch_text.append(("F4", 0.5 * (MX0 + SX - SLOT_R), SZ1 + 50.0, 4.0))
    f.etch_faces = ("near", "far")
    return f


def fk_tie() -> Flat:
    f = Flat("fork_mast_tie", "FK-TIE", kit="forklift")
    f.add_rects.append((MX0, -MY1 - 1.0, MX1, MY1 + 1.0))
    f.cut_rects += _tab_slots()
    f.holes.append((SX, 0.0, P.BUSHING_HOLE))
    return f


def fk_back() -> Flat:
    f = Flat("fork_back", "FK-BACK", kit="forklift")
    f.add_rects.append((-BHY, BZ0, BHY, BZ1))
    for sg, (t0, t1) in ((sg, p) for sg in (1, -1) for p in TINE_PAIRS):
        a, b = sorted((sg * t0, sg * t1))
        f.cut_rects.append((a - C / 2, TINE_TAB_Z[0] - C / 2, b + C / 2, TINE_TAB_Z[1] + C / 2))
    f.holes += [(sg * BOLT_Y, CAR_Z0 + BOLT_DZ, P.HOLE_M3) for sg in (1, -1)]
    f.etch.append(E.stripes(-BHY + 3.0, BZ1 - 6.0, BHY - 3.0, BZ1 - 2.0, 3.0))
    f.etch_text.append((f"MAX {P.LOADER_PAYLOAD_G:.0f}G", 0.0, P.V05_FORK_SHANK_Z1 + 6.0, 2.6))
    f.etch_faces = ("far",)
    return f


def fk_tine() -> Flat:
    f = Flat("fork_tine", "FK-TINE", qty=4, kit="forklift")
    x1 = BX + T
    f.add_rects += [(x1, BZ0, SHANK_X1, P.V05_FORK_SHANK_Z1), (x1, BZ0, TIP_X, BZ0 + P.V05_FORK_TINE_T),
                    (BX, TINE_TAB_Z[0], x1 + 1.0, TINE_TAB_Z[1])]
    return f


def base_flats() -> List[Flat]:
    return [fk_saddle(), A.ld_mount(), fk_body_floor(), *fk_body().values(), fk_mast(), fk_tie()]


def flats() -> List[Flat]:
    return base_flats() + [fk_back(), fk_tine()]


def _tag(side: int) -> str:
    return "left" if side > 0 else "right"


def _pinion(s: Script, g: str) -> None:
    b = "fork_pinion16"
    x0 = PINION_X - GW / 2
    fr = {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}
    s.prism(b, fr, [[(gy, Z + gz) for gy, gz in g2.involute_gear(P.G_MOD, TEETH, 0.0)]], t=GW, color=A.ACCENT, group=g)
    s.cyl_x(b, 0, Z, 3.2, x0 - 0.1, x0 + GW + 0.1, op="cut")
    s.cut_prism(b, {"origin": [x0 + GW - P.NUT_M3_H - 0.1, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(0, Z, NUT_AF)], t=P.NUT_M3_H + 0.2)


def _crown(s: Script, g: str) -> None:
    b = "fork_crown"
    s.cyl_z(b, SX, 0, 2 * CR1, *DISC_Z, color=A.ACCENT, group=g)
    s.cyl_z(b, SX, 0, HUB_D, DISC_Z[1] - 0.01, HUB_TOP, op="join")
    for k in range(TEETH):
        phi = math.pi + STEP / 2 + k * STEP
        er, et = (math.cos(phi), math.sin(phi)), (-math.sin(phi), math.cos(phi))
        for r0, r1, pts in crown_slices():
            fr = {"origin": [SX + r0 * er[0], r0 * er[1], 0], "x_dir": [et[0], et[1], 0], "y_dir": [0, 0, 1]}
            s.join_prism(b, fr, [list(pts)], t=r1 - r0 + 0.01)
    s.cyl_z(b, SX, 0, 3.2, TOOTH_Z[0] - 0.1, HUB_TOP + 0.1, op="cut")
    s.cut_prism(b, frame_xy(HUB_TOP - P.NUT_M3_H - 0.1), [g2.hexagon(SX, 0, NUT_AF)], t=P.NUT_M3_H + 0.2)


def _gearbox(s: Script, g: str) -> None:
    b = "fork_gearbox"
    tx0, tx1 = P.V05_FORK_TAIL_X
    ry0, ry1 = P.V05_FORK_RAIL_Y
    fr = P.V05_FORK_FOOT_D / 2
    s.box(b, tx0, -6.0, SZ1, tx1, 6.0, Z + 5.0, color=A.PRINTED, group=g)
    s.box(b, tx0, -ry1, SZ1, tx1, ry1, SZ1 + 4.0, op="join")
    s.cyl_z(b, SX, 0, 2 * fr, SZ1, DISC_Z[0] - 0.3, op="join")
    s.box(b, SX - fr, -ry1, SZ1, SX + fr, ry1, SZ1 + 4.0, op="join")
    for sg in (1, -1):
        a, c = sorted((sg * ry0, sg * ry1))
        s.box(b, tx0, a, SZ1, SX, c, SZ1 + 4.0, op="join")
    s.cyl_x(b, 0, Z, 3.4, tx0 - 0.1, tx1 + 0.1, op="cut")
    s.cyl_z(b, SX, 0, 3.3, SZ1 + 1.0, DISC_Z[0], op="cut")
    s.cyl_z(b, 0.5 * (tx0 + tx1), 0, P.HOLE_M3, SZ1 - 0.1, Z - 3.0, op="cut")


def _screw(s: Script, g: str) -> None:
    s.cyl_z("fork_screw_m3", SX, 0, 2.9, SZ1 + 1.0, TIE_Z1 + 1.5, color=A.STEEL, group=g)
    n = "fork_pinion_nut"
    a1 = PINION_X + GW / 2 - 0.1
    s.prism(n, {"origin": [a1 - P.NUT_M3_H, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(0, Z, P.NUT_M3_AF)], t=P.NUT_M3_H, color=A.STEEL, group=g)
    s.cyl_x(n, 0, Z, 3.0, a1 - P.NUT_M3_H - 0.1, a1 + 0.1, op="cut")
    n = "fork_crown_nut"
    z1 = HUB_TOP - 0.1
    s.prism(n, frame_xy(z1 - P.NUT_M3_H), [g2.hexagon(SX, 0, P.NUT_M3_AF)], t=P.NUT_M3_H, color=A.STEEL, group=g)
    s.cyl_z(n, SX, 0, 3.0, z1 - P.NUT_M3_H - 0.1, z1 + 0.1, op="cut")
    b = "fork_top_bushing"
    s.cyl_z(b, SX, 0, P.BUSHING_OD, TIE_Z0, TIE_Z1, color=A.PRINTED, group=g)
    s.cyl_z(b, SX, 0, P.BUSHING_FLANGE_D, TIE_Z1, TIE_Z1 + P.BUSHING_FLANGE_T, op="join")
    s.cyl_z(b, SX, 0, 3.2, TIE_Z0 - 0.1, TIE_Z1 + P.BUSHING_FLANGE_T + 0.1, op="cut")


def _carriage(s: Script, g: str) -> None:
    b = "fork_carriage_block"
    z0, z1 = CAR_Z0, CAR_Z0 + CAR_H
    s.box(b, CAR_X0, -CAR_HY, z0, BX, CAR_HY, z1, color=A.PRINTED, group=g)
    for dz in P.V05_FORK_PEG_DZ:
        s.cyl_y(b, SX, z0 + dz, P.V05_FORK_PEG_D, -MY1 + 0.3, MY1 - 0.3, op="join")
    s.cyl_z(b, SX, 0, 3.4, z0 - 0.1, z1 + 0.1, op="cut")
    nz = z0 + 0.5 * CAR_H - 6.0
    s.cut_prism(b, frame_xy(nz), [g2.hexagon(SX, 0, NUT_AF)], t=P.NUT_M3_H + 0.2)
    s.box(b, CAR_X0 - 0.1, -NUT_AF / 2, nz, SX, NUT_AF / 2, nz + P.NUT_M3_H + 0.2, op="cut")
    n = "fork_lift_nut"
    s.prism(n, frame_xy(nz + 0.1), [g2.hexagon(SX, 0, P.NUT_M3_AF)], t=P.NUT_M3_H, color=A.STEEL, group=g)
    s.cyl_z(n, SX, 0, 3.0, nz, nz + P.NUT_M3_H + 0.2, op="cut")
    bz = CAR_Z0 + BOLT_DZ
    for sg in (1, -1):
        y = sg * BOLT_Y
        s.cyl_x(b, y, bz, P.HOLE_M3, BX + T - hw.screw_length(BX + T - NUT_FACE) - 0.5, BX + 0.1, op="cut")
        w = NUT_AF / math.sqrt(3) + 0.2
        s.box(b, NUT_FACE - hw.NUT_H - 0.2, y - w, bz - NUT_AF / 2 - 0.1, NUT_FACE + 0.2, y + w, z1 + 0.1, op="cut")
        hw.bolt(s, f"fork_back_bolt_{_tag(sg)}", "x", (y, bz), BX + T, NUT_FACE, g)


def emit_base(s: Script, carriage: str) -> None:
    W, WD = A.WOOD, A.WOOD_DARK
    g = FRAME
    emit_flat(s, fk_saddle(), frame_xy(SZ0), "fork_saddle", T, WD, g)
    emit_flat(s, A.ld_mount(), frame_yz(P.END_X1), "fork_mount_plate", T, W, g)
    emit_body(s, g)
    A.emit_pegs(s, "fork", P.V05_FORK_DECK_PINS, g)
    DRIVE.emit_fixed(s, g)
    DRIVE.emit_cover(s, g)
    _pinion(s, g)
    _crown(s, g)
    _gearbox(s, g)
    _screw(s, g)
    mast = fk_mast()
    for side, fr in A.pair_frames_xz(MY0, MY1):
        emit_flat(s, mast, fr, f"fork_mast_{_tag(side)}", T, W, g, copy=0 if side > 0 else 1)
    emit_flat(s, fk_tie(), frame_xy(TIE_Z0), "fork_mast_tie", T, W, g)
    _carriage(s, carriage)


def emit(s: Script) -> Dict[str, List[str]]:
    W, WD = A.WOOD, A.WOOD_DARK
    emit_base(s, CARRIAGE)
    g = CARRIAGE
    emit_flat(s, fk_back(), frame_yz(BX), "fork_back", T, WD, g)
    tn = fk_tine()
    for (t0, t1), pos in zip(TINE_PAIRS, ("", "_outer")):
        for side, fr in A.pair_frames_xz(t0, t1):
            emit_flat(s, tn, fr, f"fork_tine{pos}_{_tag(side)}", T, W, g)
    return s.groups
