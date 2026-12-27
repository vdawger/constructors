import math
from typing import Callable, Dict, List, Tuple

from shapely.affinity import rotate

import addons as A
import body as B
import etch as E
import g2
import kin
import params as P
import skate
import snap
from cartridge import Cartridge
from flats import Flat, emit_flat
from sc import Script, frame_xy, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
OUT = A.OUT
TAB = P.TAB_LEN
SZ0, SZ1 = P.V05_SADDLE_Z0, P.V05_SADDLE_Z1
PIVOT = P.V05_FORK_PIVOT
LIFT_MAX = P.V05_FORK_LIFT
PEG_Z = P.V05_LOADER_PEG_Z
DRIVE_X0, DRIVE_X1 = P.V05_FORK_DRIVE_X
LEG_H = PIVOT[1] - PEG_Z
RATIO = LIFT_MAX / (DRIVE_X1 - DRIVE_X0)
ARM_D = LEG_H * RATIO
SWING = math.atan(LIFT_MAX / 2 / ARM_D)
PIN = (PIVOT[0] + ARM_D, PIVOT[1] - LIFT_MAX / 2)
GUIDE = (PIN[0], PIN[1] - P.V05_FORK_GUIDE_DOWN)
SLOT_R = P.V05_LOADER_PEG_SLOT / 2
SIDE_Y0, SIDE_Y1 = P.V05_FORK_SIDE_Y
ARM_Y0, ARM_Y1 = P.V05_FORK_ARM_Y
CAR_Y0, CAR_Y1 = P.V05_FORK_HEAD_Y
CX0, CX1 = P.V05_FORK_HEAD_X
MX0, MX1 = P.V05_FORK_MAST_X
MZ0, MZ1 = P.V05_FORK_MAST_Z
MAST_TOP = MZ1 - T
BODY = P.V05_FORK_BODY
BZ0 = P.V05_FORK_Z0
SHANK_X1 = P.V05_FORK_BAR_X1
TIP_X = P.V05_FORK_TIP_X
TINE_PAIRS = (P.V05_FORK_TINE_Y, P.V05_FORK_TINE_Y_OUTER)
SIDE_TABS_X = (-28.0, -4.0, 22.0)
REAR_TAB_X1 = -53.5
HOOD_TABS_X = (-46.0, -34.0)
CAB_TABS_X = (-14.0, 22.0)
MAST_TAB = (MX0 + 4.0, MX1 - 4.0)
TOP_TAB = 6.0
BACK_TABS_Z = ((-2.0, 8.0), (24.0, 32.0))
BACK_TOP = 40.0
FORK_TAB_X = (CX0 + 2.0, CX1 - 3.5)
BEACON = (-12.0, 0.0)
GUSSET_H = 22.0
ARM_NOTCH_X = 55.5
FRAME, ARMS, CARRIAGE, HEAD = "fork_frame", "fork_arms", "fork_carriage", "fork_head"
LIFT_JOINT = "Fork lift"
DRIVE = Cartridge("fork_act", DRIVE_X0, DRIVE_X1, PEG_Z, P.V05_LOADER_PEG_D, P.V05_LOADER_PEG_BAR,
                  (ARM_Y0 - P.V05_LOADER_STACK_CLR, ARM_Y1), P.V05_FORK_DRIVE_PINS)


def arm_angle(lift: float) -> float:
    return math.atan((lift - LIFT_MAX / 2) / ARM_D)


def drive_x(lift: float) -> float:
    return DRIVE_X0 + lift / RATIO


def lift_drives(lift: float, joint: str = LIFT_JOINT) -> Dict[str, float]:
    return {"Fork carriage": round(lift / RATIO, 4), "Fork arms": round(math.degrees(arm_angle(lift) + SWING), 4), joint: round(lift, 4)}


def joint_keys(points: List[List[float]], drives: Callable[[float], Dict[str, float]]) -> List[dict]:
    out: Dict[str, List[List[float]]] = {}
    for i in range(int(points[-1][0]) + 1):
        for name, v in drives(lift_at(points, i)).items():
            out.setdefault(name, []).append([i, v])
    return [{"joint": n, "points": p} for n, p in out.items()]


def study_keys(points: List[List[float]]) -> List[dict]:
    return joint_keys(points, lift_drives)


def lift_at(points: List[List[float]], i: float) -> float:
    for (s0, v0), (s1, v1) in zip(points, points[1:]):
        if s0 <= i <= s1:
            return v0 + (v1 - v0) * (i - s0) / (s1 - s0) if s1 > s0 else v1
    return points[-1][1]


def lift_efficiency(t: float) -> float:
    return kin.slide_efficiency(arm_angle(LIFT_MAX * t)) ** 2


def mast_rails() -> Tuple[Tuple[float, float], Tuple[float, float]]:
    low, high = GUIDE[1] - SLOT_R, PIN[1] + LIFT_MAX + SLOT_R
    free = max(SZ1 - low, high - BODY["nose_z"] - GUSSET_H / 2)
    return (MX1 - PIN[0] - SLOT_R, high - low), (PIN[0] - SLOT_R - MX0, free)


def check_layout() -> None:
    DRIVE.check()
    skate.check_dock_tabs("forklift", [(x - TAB / 2, x + TAB / 2) for x in SIDE_TABS_X] + [(-P.END_X1, REAR_TAB_X1)])
    if min(CX0, MX0) < P.END_X1 + 0.9:
        raise SystemExit("the forklift's mast or fork carriage rubs on the base's front wall: move V05_FORK_MAST_X forward")
    tip = PIVOT[0] + arm_reach()
    if tip > SHANK_X1 - 0.5:
        raise SystemExit(f"the lift arms reach x {tip:.1f}, past the forks' stop at {SHANK_X1}: move V05_FORK_PIVOT back")
    if SZ1 + 1.0 > PIVOT[1] - LEG_H / math.cos(SWING) - P.V05_LOADER_LEG_R:
        raise SystemExit("the lift arms' short legs scrape the saddle: raise V05_FORK_PIVOT")
    high = PIN[1] + LIFT_MAX
    if MAST_TOP < max(high + P.V05_PIVOT_HEAD[0] / 2, PIVOT[1] + arm_reach() * math.sin(SWING) + prong_half() * math.cos(SWING)) + 0.8:
        raise SystemExit("the raised arms reach the mast's tie: raise V05_FORK_MAST_Z")
    if BZ0 + LIFT_MAX > MAST_TOP or SHANK_X1 - MX1 < 5.0:
        raise SystemExit("the fork plate is under 5 mm wide in front of the mast")


def prong_half() -> float:
    return SLOT_R + P.V05_FORK_PRONG_W


def arm_reach() -> float:
    return ARM_D / math.cos(SWING) + 0.8


def saddle() -> Flat:
    f = Flat("fork_saddle", "FK-SADDLE", kit="forklift")
    hy = SIDE_Y1
    f.add_rects.append((-P.END_X1, -hy, P.END_X1, hy))
    f.add_hulls.append(skate.lock_tongue())
    f.cut_rects += skate.dock_notches(hy)
    for s in (1, -1):
        a, b = sorted((s * (SIDE_Y0 - C / 2), s * (hy + OUT)))
        f.cut_rects += [(x - (TAB + C) / 2, a, x + (TAB + C) / 2, b) for x in SIDE_TABS_X]
        f.cut_rects.append((-P.END_X1 - OUT, a, REAR_TAB_X1 + C / 2, b))
        y0, y1 = sorted((s * (ARM_Y0 - 0.5), s * (hy + OUT)))
        f.cut_rects.append((ARM_NOTCH_X, y0, P.END_X1 + OUT, y1))
    f.cut_rects += [A._slot(BODY["x0"], y - TAB / 2, BODY["x0"] + T, y + TAB / 2) for y in A.LD_REAR_TABS_Y]
    f.cut_rects.append(DRIVE.gear_slot())
    f.holes += [(x, y, P.DECK_PIN_D) for x, y in P.V05_FORK_DRIVE_PINS]
    f.holes.append((P.V05_HITCH_PIN_X, 0.0, P.V05_HITCH_PIN_HOLE))
    return f


def side() -> Flat:
    f = Flat("fork_body_side", "FK-BODY", qty=2, kit="forklift")
    x0, xs, x1, hz, cz, nz = BODY["x0"], BODY["split"], BODY["cab_x1"], BODY["hood_z"], BODY["cab_z"], BODY["nose_z"]
    f.add_rects += [(x0, SZ1, xs + 1.0, hz - T), (xs, SZ1, x1, cz - T), (x1 - 1.0, SZ1, MX1, nz), (MX0, MZ0, MX1, MAST_TOP)]
    f.add_rects += [(x - TAB / 2, SZ0, x + TAB / 2, SZ1 + 1.0) for x in SIDE_TABS_X] + [(-P.END_X1, SZ0, REAR_TAB_X1, SZ1 + 1.0)]
    f.add_rects += [(x - TOP_TAB / 2, z - T - 1.0, x + TOP_TAB / 2, z) for xx, z in ((HOOD_TABS_X, hz), (CAB_TABS_X, cz)) for x in xx]
    f.add_rects.append((MAST_TAB[0], MAST_TOP - 1.0, MAST_TAB[1], MZ1))
    f.add_hulls.append(([], [(MX0 - 16.0, nz - 1.0), (MX0 + 1.0, nz - 1.0), (MX0 + 1.0, nz + GUSSET_H)]))
    f.cut_rects += skate.dock_arches() + [(-19.0, 59.0, 16.0, 80.5)]
    f.cut_each.append(([(PIN[0], z, SLOT_R) for z in (GUIDE[1], PIN[1] + LIFT_MAX)], ()))
    f.holes.append((PIVOT[0], PIVOT[1], P.BUSHING_HOLE))
    f.etch += [E.grille(x0 + 4.0, 42.5, xs - 5.0, 52.5, 4, 1.2), E.frame(xs + 2.5, 36.5, 16.0, 55.0, 0.6), E.stripes(xs + 5.0, 39.0, -4.0, 44.0, 2.2), E.line((9.0, 51.0), (13.0, 51.0), 0.9),
               E.bolt_ring(PIVOT[0], PIVOT[1], 5.2, 6, 0.9), E.stripes(44.0, 42.0, 60.0, 47.0, 2.2)]
    f.etch_text.append(("F4", 51.0, 53.5, 6.0))
    f.etch_faces = ("near", "far")
    return f


def hood_rear() -> Flat:
    f = Flat("fork_hood_rear", "FK-REAR", kit="forklift")
    w, z1 = SIDE_Y0 - C / 2, BODY["hood_z"]
    f.add_rects.append((-w, SZ1, w, z1 - T))
    f.add_rects += [(y - TAB / 2, SZ0, y + TAB / 2, SZ1 + 1.0) for y in A.LD_REAR_TABS_Y]
    f.add_rects.append((-TAB / 2, z1 - T - 1.0, TAB / 2, z1))
    f.etch += [E.grille(-16.0, 41.0, 16.0, 54.0, 6, 1.2), E.bolts([(-20.5, 51.0), (20.5, 51.0)], 3.5), E.stripes(-21.0, 36.5, 21.0, 38.8, 1.6)]
    f.etch_faces = ("near",)
    return f


def _roof_slots(xs: Tuple[float, ...]) -> List[Tuple[float, float, float, float]]:
    return [A._slot(x - TOP_TAB / 2, y, x + TOP_TAB / 2, y + T) for x in xs for y in (SIDE_Y0, -SIDE_Y1)]


def hood_roof() -> Flat:
    f = Flat("fork_hood_roof", "FK-HOOD", kit="forklift")
    x0, hy = BODY["x0"], SIDE_Y1 + A.LD_ROOF_OV
    f.add_rects.append((x0 - A.LD_ROOF_OV, -hy, BODY["split"] - C, hy))
    f.cut_rects += _roof_slots(HOOD_TABS_X) + [A._slot(x0, -TAB / 2, x0 + T, TAB / 2)]
    f.etch.append(E.grille(-45.0, -11.0, -31.0, 11.0, 5, 1.2))
    f.etch_faces = ("far",)
    return f


def cab_roof() -> Flat:
    f = Flat("fork_cab_roof", "FK-ROOF", kit="forklift")
    x0, x1, hy = BODY["split"] - A.LD_ROOF_OV, BODY["cab_x1"] + A.LD_ROOF_OV, SIDE_Y1 + A.LD_ROOF_OV
    f.add_rects.append((x0, -hy, x1, hy))
    f.cut_rects += _roof_slots(CAB_TABS_X)
    f.holes.append((BEACON[0], BEACON[1], P.V05_BODY_PEG_HOLE))
    f.etch.append(E.frame(x0 + 1.5, 1.5 - hy, x1 - 1.5, hy - 1.5, 0.6))
    f.etch_faces = ("far",)
    return f


def mast_tie() -> Flat:
    f = Flat("fork_mast_tie", "FK-TIE", kit="forklift")
    hy = SIDE_Y1 + A.LD_ROOF_OV
    f.add_rects.append((MX0, -hy, MX1, hy))
    f.cut_rects += [A._slot(MAST_TAB[0], y, MAST_TAB[1], y + T) for y in (SIDE_Y0, -SIDE_Y1)]
    f.etch.append(rotate(E.text(E.BRAND, 0.5 * (MX0 + MX1), 0.0, 4.0), 90.0, origin=(0.5 * (MX0 + MX1), 0.0)))
    f.etch_faces = ("far",)
    return f


def arm() -> Flat:
    f = Flat("fork_arm", "FK-ARM", qty=2, kit="forklift")
    hub, leg = P.V05_LOADER_HUB_R, P.V05_LOADER_LEG_R
    u, n = (math.cos(SWING), -math.sin(SWING)), (math.sin(SWING), math.cos(SWING))

    def at(along: float, across: float) -> g2.Pt:
        return (PIVOT[0] + along * u[0] + across * n[0], PIVOT[1] + along * u[1] + across * n[1])
    w, reach = prong_half(), arm_reach()
    near, far = at(0.0, -LEG_H), at(0.0, -LEG_H / math.cos(SWING))
    f.add_hulls += [([(PIVOT[0], PIVOT[1], hub)], [at(reach, w), at(reach, -w)]), ([(PIVOT[0], PIVOT[1], hub), (far[0], far[1], leg)], ())]
    f.holes.append((PIVOT[0], PIVOT[1], P.BUSHING_HOLE))
    a = at(ARM_D, 0.0)
    f.cut_each += [([(near[0], near[1], SLOT_R), (far[0], far[1], SLOT_R)], ()), ([(a[0], a[1], SLOT_R)], [at(reach + OUT, SLOT_R), at(reach + OUT, -SLOT_R)])]
    f.etch.append(E.stripes(*_box(at(16.0, 0.0), 6.0, 4.0), 1.8))
    f.etch_faces = ("near", "far")
    return f


def _box(c: g2.Pt, hx: float, hz: float) -> Tuple[float, float, float, float]:
    return (c[0] - hx, c[1] - hz, c[0] + hx, c[1] + hz)


def head_side(name: str, code: str, kit: str, z0: float) -> Flat:
    f = Flat(name, code, qty=2, kit=kit)
    f.add_rects.append((CX0, z0, CX1, P.V05_FORK_HEAD_TOP))
    f.holes += [(c[0], c[1], P.BUSHING_HOLE) for c in (PIN, GUIDE)]
    return f


def fork_side() -> Flat:
    f = head_side("fork_head_side", "FK-SIDE", "forklift", BZ0)
    f.cut_rects.append((FORK_TAB_X[0] - C / 2, BZ0 - OUT, FORK_TAB_X[1] + C / 2, BZ0 + T + C / 2))
    f.cut_rects += [(CX1 - T - C / 2, a - C / 2, CX1 + OUT, b + C / 2) for a, b in BACK_TABS_Z]
    return f


def fork_back() -> Flat:
    f = Flat("fork_back", "FK-BACK", kit="forklift")
    w = CAR_Y0 - C / 2
    f.add_rects.append((-w, BZ0 + T, w, BACK_TOP))
    f.add_rects += [(-CAR_Y1, a, CAR_Y1, b) for a, b in BACK_TABS_Z]
    f.etch.append(E.stripes(-w + 2.0, BACK_TOP - 7.0, w - 2.0, BACK_TOP - 2.5, 2.6))
    f.etch_text.append((f"MAX {P.LOADER_PAYLOAD_G:.0f}G", 0.0, 16.0, 4.0))
    f.etch_faces = ("far",)
    return f


def fork_plate() -> Flat:
    f = Flat("fork_plate", "FK-FORKS", kit="forklift")
    w = CAR_Y0 - C / 2
    f.add_rects += [(CX0, -w, MX1 + 1.3, w), (FORK_TAB_X[0], -CAR_Y1, FORK_TAB_X[1], CAR_Y1), (MX1 + 0.3, -TINE_PAIRS[1][1], SHANK_X1, TINE_PAIRS[1][1])]
    f.add_rects += [(SHANK_X1 - 1.0, min(s * a, s * b), TIP_X, max(s * a, s * b)) for s in (1, -1) for a, b in TINE_PAIRS]
    return f


def base_flats() -> List[Flat]:
    return [saddle(), side(), hood_rear(), hood_roof(), cab_roof(), mast_tie(), arm()]


def flats() -> List[Flat]:
    return base_flats() + [fork_side(), fork_back(), fork_plate()]


def emit_base(s: Script) -> None:
    W, WD = A.WOOD, A.WOOD_DARK
    g = FRAME
    emit_flat(s, saddle(), frame_xy(SZ0), "fork_saddle", T, WD, g)
    snap.lock_pin(s, "fork_lock_pin", (P.V05_HITCH_PIN_X, 0.0), SZ1, P.V05_DECK_Z0, g)
    DRIVE.emit_spindle(s, g)
    DRIVE.emit_housing(s, g)
    emit_pair(s, side(), SIDE_Y0, SIDE_Y1, W, g)
    emit_flat(s, hood_rear(), frame_yz(BODY["x0"]), "fork_hood_rear", T, W, g)
    emit_flat(s, hood_roof(), frame_xy(BODY["hood_z"] - T), "fork_hood_roof", T, WD, g)
    emit_flat(s, cab_roof(), frame_xy(BODY["cab_z"] - T), "fork_cab_roof", T, WD, g)
    emit_flat(s, mast_tie(), frame_xy(MAST_TOP), "fork_mast_tie", T, WD, g)
    B.emit_beacon(s, "fork_beacon", BEACON[0], BEACON[1], BODY["cab_z"], g)
    A.pivot_pins(s, "fork", "pivot", PIVOT, SIDE_Y1, ARM_Y0, g)
    emit_pair(s, arm(), ARM_Y0, ARM_Y1, W, ARMS)
    DRIVE.emit_carriage(s, DRIVE_X0, CARRIAGE)


def emit_pair(s: Script, f: Flat, y0: float, y1: float, color: str, g: str) -> None:
    for sg, fr in A.pair_frames_xz(y0, y1):
        emit_flat(s, f, fr, f"{f.name}_{'left' if sg > 0 else 'right'}", T, color, g, copy=0 if sg > 0 else 1)


def emit_lift_pins(s: Script, g: str) -> None:
    A.pivot_pins(s, "fork", "lift", PIN, SIDE_Y1, CAR_Y0, g)
    A.pivot_pins(s, "fork", "guide", GUIDE, SIDE_Y1, CAR_Y0, g)


def emit(s: Script) -> Dict[str, List[str]]:
    emit_base(s)
    g = HEAD
    emit_pair(s, fork_side(), CAR_Y0, CAR_Y1, A.WOOD, g)
    emit_flat(s, fork_back(), frame_yz(CX1 - T), "fork_back", T, A.WOOD_DARK, g)
    emit_flat(s, fork_plate(), frame_xy(BZ0), "fork_plate", T, A.WOOD_DARK, g)
    emit_lift_pins(s, g)
    return s.groups
