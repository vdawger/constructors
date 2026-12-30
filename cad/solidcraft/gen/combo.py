import math
from typing import Dict, List, Tuple

from shapely.affinity import rotate
from shapely.geometry import LineString

import addons as A
import etch as E
import g2
import kin
import linkage as L
import params as P
from cartridge import CAR_HL
from flats import Flat, emit_flat
from sc import Script, frame_custom, frame_xy
from tipper import CAR_HIGH, FRAME_TOP, NOSE_Z, SIDE_Y0, SZ1, C, OUT, T, PushDrive, Tipper

O = kin.COMBO_O
UP = kin.SCOOP_UP
PEG_R = P.V05_LOADER_PEG_D / 2
CAB = P.V05_COMBO_CAB
ARM_Y0, ARM_Y1 = P.V05_COMBO_ARM_Y
REST_X0, REST_X1 = P.V05_COMBO_REST_X
REST_HY = P.V05_COMBO_REST_HALF_Y
HUB_R = 7.0
TYRE_CLEAR_Z = 41.6
LEAN = math.radians(P.V05_COMBO_SCOOP_LEAN_DEG)
FLOOR_Z = (P.V05_COMBO_SCOOP_Z0, P.V05_COMBO_SCOOP_Z0 + T)
LIP, BACK_FOOT = kin.scoop_lip(), kin.scoop_foot()
BACK_L = L.norm(L.sub(LIP, BACK_FOOT))
BACK_UP = (-math.sin(LEAN), math.cos(LEAN))
BACK_OUT = (-math.cos(LEAN), -math.sin(LEAN))
FLOOR_X0 = BACK_FOOT[0] - T * math.tan(LEAN)
FLOOR_X1 = BACK_FOOT[0] + P.V05_COMBO_SCOOP_FLOOR_L
BACK_TABS = (18.0, 52.0)
FLOOR_TABS_X = (BACK_FOOT[0] + 9.0, FLOOR_X1 - 8.0)
FRONT_TAB_Z = (55.0, 67.0)
SIDE_WINDOW_Z = (69.5, 79.5)
SIDE_WINDOW_X0 = 37.5
WINDOW_ABOVE_SCOOP = 8.0
WINDSHIELD_Z = (62.0, 81.0)


class CollectDrive(PushDrive):
    def _reach(self, s: Script, b: str, xc: float) -> None:
        super()._reach(s, b, xc)
        w, z0, z1 = P.V05_COMBO_PEG_BAR
        y = SIDE_Y0 - 0.3
        s.box(b, xc - w / 2, -y, z0, xc + w / 2, y, z1, op="join")
        s.cyl_y(b, xc, P.V05_COMBO_PEG_Z, 2 * PEG_R, -ARM_Y1, ARM_Y1, op="join")


DRIVE = CollectDrive("combo_act", CAR_HIGH, kin.COMBO_X1, NOSE_Z, 2 * P.V05_DUMP_NOSE_R, P.V05_COMBO_PEG_BAR, P.V05_DUMP_BAR_Y, P.V05_COMBO_DRIVE_PINS,
                     screw_l=P.V05_COMBO_SCREW_L, foot_y=P.V05_DUMP_BAR_Y[0] - 0.4)
PEG_WINDOW = (CAR_HIGH - PEG_R - 0.7, P.V05_COMBO_PEG_Z - PEG_R - 0.6, kin.COMBO_X1 + PEG_R + 0.6, P.V05_COMBO_PEG_Z + PEG_R + 0.6)
TRUCK = Tipper(name="combo", code="CB", drive=DRIVE, bed_x1=P.V05_COMBO_BED_X1, side_top=P.V05_COMBO_BED_TOP, head_top=P.V05_COMBO_BED_TOP,
               bed_tabs_x=(-46.0, -16.5, 13.0), head_tab_z=(63.0, 73.0), brand=(-15.5, 4.2), cab=CAB, frame_tabs_x=(-22.0, 8.0, 59.0), roof_tabs_x=(38.0, 47.0),
               front_tabs_z=(FRONT_TAB_Z,), beacon=(44.0, 0.0), roof_ov=0.0,
               windows=((-45.0, 42.5, -5.0, 50.5), PEG_WINDOW), rake=math.radians(P.V05_COMBO_CAB_RAKE_DEG))


def leg_face(up: float) -> g2.Pt:
    a = -math.pi / 2 - kin.COMBO_HALF
    x, z = O[0] + up * math.cos(a), O[1] + up * math.sin(a)
    return (x + PEG_R * math.cos(a + math.pi / 2), z + PEG_R * math.sin(a + math.pi / 2))


PEG_REACH = P.V05_COMBO_PIVOT_UP / math.cos(kin.COMBO_HALF)
TRACK_R = P.V05_TRACK_PITCH_R + P.V05_TRACK_BAND_T / 2 + P.V05_TRACK_GROUSER_H
LEG_TIP_R = O[1] - P.AXLE_Z - TRACK_R - P.V05_COMBO_TRACK_CLR


def leg_length(off: float) -> float:
    """How far the short leg runs from the pivot, at a distance off its centre line, when its tip is an arc that clears a turning track."""
    return math.sqrt(LEG_TIP_R ** 2 - off ** 2)


def peg_tilt() -> float:
    """How far the peg's push turns at the ends of the stroke, where the peg's centre passes the end of the leg's face."""
    return math.asin(max(PEG_REACH - leg_length(PEG_R), 0.0) / PEG_R)


def arm_outline() -> List[List[g2.Pt]]:
    a = -math.pi / 2 - kin.COMBO_HALF
    n = (P.V05_COMBO_LEG_W * math.cos(kin.COMBO_HALF), -P.V05_COMBO_LEG_W * math.sin(kin.COMBO_HALF))
    f0 = leg_face(0.0)
    a0, a1 = (a + math.asin(off / LEG_TIP_R) for off in (PEG_R, PEG_R + P.V05_COMBO_LEG_W))
    tip = [(O[0] + LEG_TIP_R * math.cos(a0 + (a1 - a0) * i / 24), O[1] + LEG_TIP_R * math.sin(a0 + (a1 - a0) * i / 24)) for i in range(25)]
    leg = [f0, *tip, (f0[0] + n[0], f0[1] + n[1])]
    root = back_point(BACK_L - 8.0, 0.0)
    crown = (LIP[0] + 5.0, LIP[1] + 1.0)
    front = (FLOOR_X1, FLOOR_Z[1] + 6.0)
    knee = (REST_X1 + 9.0, SZ1 + 9.0)
    return [leg, [root, knee, (REST_X0, TYRE_CLEAR_Z), (O[0] + 12.0, TYRE_CLEAR_Z + 4.0)], [crown, front, (FLOOR_X1, FLOOR_Z[0]), (FLOOR_X0 - 5.0, FLOOR_Z[0]), LIP],
            [(REST_X0, SZ1 + 0.15), (REST_X1 + 4.0, SZ1 + 0.15), knee, (REST_X0, TYRE_CLEAR_Z + 1.0)]]


def back_point(up: float, out: float) -> g2.Pt:
    return (BACK_FOOT[0] + up * BACK_UP[0] + out * BACK_OUT[0], BACK_FOOT[1] + up * BACK_UP[1] + out * BACK_OUT[1])


def back_slot(up0: float, up1: float) -> List[g2.Pt]:
    c = C / 2
    return [back_point(up0 - c, -c), back_point(up1 + c, -c), back_point(up1 + c, T + c), back_point(up0 - c, T + c)]


def saddle() -> Flat:
    f = TRUCK.saddle()
    f.add_rects += [(P.END_X1 - 1.0, -SIDE_Y0 + 1.0, REST_X1, SIDE_Y0 - 1.0), (P.END_X1 - 1.0, -P.V05_DUMP_SADDLE_HALF_Y, REST_X0 + 1.0, P.V05_DUMP_SADDLE_HALF_Y),
                    (REST_X0, -REST_HY, REST_X1, REST_HY)]
    f.etch.append(E.stripes(REST_X0 - 1.0, -26.0, REST_X1 - 1.0, 26.0, 2.2))
    f.etch_faces = ("far",)
    return f


def side() -> Flat:
    f = TRUCK.side()
    a, b = SIDE_WINDOW_Z
    f.cut_each.append(((), [(SIDE_WINDOW_X0, a), (TRUCK.front_x(a) - 7.5, a), (TRUCK.front_x(b) - 7.5, b), (SIDE_WINDOW_X0, b)]))
    f.holes.append((O[0], O[1], P.BUSHING_HOLE))
    f.etch += [E.bolts([(x, FRAME_TOP - 3.2) for x in range(-46, 0, 8)], 1.2), E.bolt_ring(O[0], O[1], 4.8, 6, 0.8), E.stripes(-18.0, 34.5, 4.0, 40.0, 2.2)]
    f.etch_text.append(("G3", 21.0, 38.5, 6.0))
    return f


def cab_front() -> Flat:
    f = TRUCK.cab_front()
    a, b = WINDSHIELD_Z
    f.cut_rects += [(-13.0, CAB["z0"] - OUT, 13.0, TRUCK.front_v(58.4)), (-20.0, TRUCK.front_v(a), 20.0, TRUCK.front_v(b))]
    return f


def scoop_side() -> Flat:
    f = TRUCK.flat("scoop_side", "SCOOP-SIDE", qty=2)
    leg, arm, pan, foot = arm_outline()
    f.add_hulls += [([(O[0], O[1], HUB_R)], arm), ([], leg), ([], pan), ([], foot)]
    f.holes.append((O[0], O[1], P.BUSHING_HOLE))
    f.cut_each += [((), back_slot(a - 5.0, a + 5.0)) for a in BACK_TABS]
    f.cut_each += [((), g2.rect_pts(*A._slot(x - 4.0, FLOOR_Z[0] - OUT, x + 4.0, FLOOR_Z[1]))) for x in FLOOR_TABS_X]
    f.etch.append(E.inset_outline(f.solid(), 1.8, 0.6))
    f.etch_text.append(("G3", BACK_FOOT[0] + 1.0, 22.0, 7.0))
    f.etch_faces = ("near", "far")
    return f


def scoop_floor() -> Flat:
    f = TRUCK.flat("scoop_floor", "SCOOP-FLOOR")
    f.add_rects.append((BACK_FOOT[0], -ARM_Y0 + C, FLOOR_X1, ARM_Y0 - C))
    f.add_rects += [(x - 4.0, -ARM_Y1, x + 4.0, ARM_Y1) for x in FLOOR_TABS_X]
    return f


def scoop_back() -> Flat:
    f = TRUCK.flat("scoop_back", "SCOOP-BACK")
    f.add_rects.append((-ARM_Y0 + C, 0.0, ARM_Y0 - C, BACK_L))
    f.add_rects += [(-ARM_Y1, a - 5.0, ARM_Y1, a + 5.0) for a in BACK_TABS]
    f.etch.append(E.frame(-24.0, 6.0, 24.0, BACK_L - 5.0, 0.8))
    f.etch_text.append((E.BRAND, 0.0, 0.5 * BACK_L, 5.0))
    f.etch_faces = ("far",)
    return f


def track_gaps(steps: int = 204) -> List[Tuple[float, float]]:
    """(scoop angle, gap to the bars of a turning track) through the whole swing, for the scoop side seen from the side."""
    side_view, track = scoop_side().solid(), LineString([(P.V05_X_REAR, P.AXLE_Z), (P.V05_X_FRONT, P.AXLE_Z)])
    turns = [math.degrees(UP) * i / steps for i in range(steps + 1)]
    return [(a, rotate(side_view, a, origin=O).distance(track) - TRACK_R) for a in turns]


def check_layout() -> None:
    TRUCK.check()
    angle, gap = min(track_gaps(), key=lambda g: g[1])
    if gap < P.V05_COMBO_TRACK_CLR - 0.01:
        raise SystemExit(f"the garbage truck's scoop passes {gap:.2f} mm from a turning track at {angle:.0f} degrees (needs {P.V05_COMBO_TRACK_CLR}): trim scoop_side there")
    if math.degrees(peg_tilt()) > 2.0:
        raise SystemExit("the garbage truck's drive peg hangs past the end of the scoop's short leg: lower V05_COMBO_TRACK_CLR or V05_TRACK_GROUSER_H")
    bar = P.V05_COMBO_PEG_BAR[2]
    if TRUCK.front_point(TRUCK.front_v(bar), 0.0)[0] < kin.COMBO_X1 + max(P.V05_COMBO_PEG_BAR[0] / 2, CAR_HL) + 0.4:
        raise SystemExit("the garbage truck's carriage runs into the cab front: move V05_COMBO_CAB forward")
    if min(WINDSHIELD_Z[1], SIDE_WINDOW_Z[1]) - LIP[1] < WINDOW_ABOVE_SCOOP:
        raise SystemExit("the garbage truck's scoop hides the cab windows: raise V05_COMBO_CAB or lower the scoop's lip")
    if REST_HY > P.V05_TRACK_BAND_Y[0] - 0.2 or ARM_Y1 > P.V05_WHEEL_Y[0] - 0.15:
        raise SystemExit("the garbage truck's scoop rubs on the wheels: narrow V05_COMBO_ARM_Y or V05_COMBO_REST_HALF_Y")


def flats() -> List[Flat]:
    return [saddle(), side(), cab_front(), TRUCK.cab_roof(), TRUCK.floor(), TRUCK.bed_side(), TRUCK.head(), scoop_side(), scoop_floor(), scoop_back()]


def emit(s: Script) -> Dict[str, List[str]]:
    TRUCK.emit_frame(s, saddle(), side(), cab_front(), TRUCK.cab_roof())
    A.pivot_pins(s, "combo", "scoop", O, ARM_Y1, SIDE_Y0, TRUCK.group)
    TRUCK.emit_bed(s)
    g = "combo_scoop"
    sd = scoop_side()
    for sg, fr in A.pair_frames_xz(ARM_Y0, ARM_Y1):
        emit_flat(s, sd, fr, f"{sd.name}_{'left' if sg > 0 else 'right'}", T, A.WOOD, g, copy=0 if sg > 0 else 1)
    emit_flat(s, scoop_floor(), frame_xy(FLOOR_Z[0]), "combo_scoop_floor", T, A.WOOD_DARK, g)
    at = back_point(0.0, T)
    emit_flat(s, scoop_back(), frame_custom((at[0], 0.0, at[1]), (0.0, 1.0, 0.0), (BACK_UP[0], 0.0, BACK_UP[1])), "combo_scoop_back", T, A.WOOD_DARK, g)
    return s.groups


def keys(steps_up: int, hold: int = 0, attach: int = 0, back: bool = False) -> Tuple[int, List[dict]]:
    lift, rest, tip = kin.COMBO_X1, kin.dump_carriage_x(0.0), kin.dump_carriage_x(1.0)
    legs = [(rest, lift), (lift, rest), (rest, tip)] + ([(tip, rest)] if back else [])
    seq: List[float] = [rest] * attach + [rest]
    for a, b in legs:
        seq += [a + (b - a) * i / steps_up for i in range(1, steps_up + 1)] + [b] * hold
    out = {"Combo carriage": [], "Scoop pivot": [], "Bed hinge": []}
    for i, x in enumerate(seq):
        for name, v in (("Combo carriage", x - rest), ("Scoop pivot", math.degrees(kin.scoop_angle(x))), ("Bed hinge", math.degrees(kin.bed_angle(x)))):
            out[name].append([i, round(v, 4)])
    study = [{"joint": n, "points": p} for n, p in out.items()]
    if attach:
        study.append({"joint": "Combo attach", "points": [[0, 90], [attach, 0], [len(seq) - 1, 0]]})
    return len(seq) - 1, study
