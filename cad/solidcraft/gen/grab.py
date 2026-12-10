import math
from typing import Dict, List, Sequence, Tuple

import addons as A
import etch as E
import fork
import g2
import linkage as L
import params as P
import playground as PG
from flats import Flat, emit_flat
from sc import Script, frame_custom, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
LIFT = P.V05_LIFT
BX = P.V05_FORK_BACK_X
YI, YO = P.LOADER_BUCKET_Y
BZ0 = fork.BZ0
BZ1 = 55.0
ROD_X = BX + T + 1.0
LINK_X = ROD_X + T + 0.5
JAW_X = LINK_X + T + 0.5
PIVOT = (14.0, 57.0 - LIFT)
JAW_PIN = (11.0, 51.0 - LIFT)
HEAD = (3.5, 44.0 - LIFT)
TIP_Y = 1.0
PEG = (-6.0, -11.0)
PEG_LEN = 4.0
TRAVEL = math.degrees(L.ALPHA_UP - L.ALPHA_DOWN)
BLADE_GAP = T / 2 + 0.05
TIP_Z = (19.0 - LIFT, 35.0 - LIFT)
TIP_W = 5.4
RISE = 4.0
ROD_HW, ROD_WIDE_HW, FOOT_HW = 3.0, 6.5, 8.0
ROD_FOOT = -LIFT - RISE
ROD_WIDE = (12.0 - LIFT, 47.0 - LIFT)
ROD_TOP = 60.0 - LIFT
GUIDE_Z = (8.0 - LIFT, 53.0 - LIFT)
GUIDE_X1 = LINK_X - 0.3
GUIDE_TAB = (4.0, 9.0)
HUB_R = 3.0
PIN_D = 3.0
GRAB_X = JAW_X - 1.5 + 16.0
PYLON_TOP = PG.LEVEL + PG.TAB_L


def rot(p: L.Pt, c: L.Pt, a: float) -> L.Pt:
    return L.rot_about(p, c, a)


def link_len() -> float:
    return L.norm(L.sub(JAW_PIN, HEAD))


def jaw_angle(h: float) -> float:
    head = (HEAD[0], HEAD[1] + h)
    ln = link_len()

    def err(a: float) -> float:
        return L.norm(L.sub(rot(JAW_PIN, PIVOT, a), head)) - ln

    lo, hi = 0.0, 0.9
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if err(lo) * err(m) <= 0:
            hi = m
        else:
            lo = m
    return 0.5 * (lo + hi)


def open_angle() -> float:
    return jaw_angle(RISE)


def tip_gap(h: float) -> float:
    return rot((TIP_Y, 0.5 * (TIP_Z[0] + TIP_Z[1])), PIVOT, jaw_angle(h))[0]


def pad_gap(h: float) -> float:
    a = jaw_angle(h)
    return min(rot((TIP_Y, z), PIVOT, a)[0] for z in (TIP_Z[0], TIP_Z[1] + 2.0))


def grip_h() -> float:
    lo, hi = 0.0, RISE
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if pad_gap(m) < BLADE_GAP:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def peg_open_z() -> float:
    return rot((PIVOT[0] + PEG[0], PIVOT[1] + PEG[1]), PIVOT, open_angle())[1]


def carriage_z(pt: L.Pt, a: float) -> float:
    t = fork.tilts(a, 60)[-1][1]
    p = L.rot_about(P.LOADER_P_DOWN, P.LOADER_O1, a)
    d = L.rot_about(pt, P.LOADER_P_DOWN, t)
    return p[1] + d[1] - P.LOADER_P_DOWN[1]


def rod_value(a: float) -> float:
    foot = (ROD_X + T / 2, ROD_FOOT + RISE)
    rise = carriage_z(foot, a) - carriage_z(foot, 0.0)
    return -min(RISE, max(0.0, rise))


def study_keys(arm_points: List[List[float]], steps: int, arm: str = "Grabber arm") -> List[dict]:
    def arm_at(i: float) -> float:
        for (s0, v0), (s1, v1) in zip(arm_points, arm_points[1:]):
            if s0 <= i <= s1:
                return v0 + (v1 - v0) * (i - s0) / (s1 - s0) if s1 > s0 else v1
        return arm_points[-1][1]
    rod = [[i, round(rod_value(math.radians(arm_at(i))), 4)] for i in range(steps + 1)]
    return [{"joint": arm, "points": arm_points}, {"joint": "Grab rod", "points": rod}]


def check_layout() -> None:
    gap = tip_gap(RISE) - BLADE_GAP
    if gap < 8.0:
        raise SystemExit(f"grabber jaws open only {gap:.1f} mm past the blade")
    if rot(JAW_PIN, PIVOT, open_angle())[1] - (HEAD[1] + RISE) < 1.0:
        raise SystemExit("grabber links reach toggle inside the rod travel")
    if peg_open_z() - PIN_D / 2 < PYLON_TOP - LIFT + 1.0:
        raise SystemExit("grabber band pegs reach down to the pylon top")
    if ROD_WIDE[1] + RISE + 1.0 > GUIDE_Z[1]:
        raise SystemExit("grabber rod hits its top guide when open")
    if ROD_WIDE[0] - C < GUIDE_Z[0] + T:
        raise SystemExit("grabber rod has no closed stop clearance")


def gr_back() -> Flat:
    f = Flat("grab_back", "GR-BACK", kit="grabber")
    f.add_rects.append((-YI + C, BZ0, YI - C, BZ1))
    f.add_rects += [(-YO, z0, YO, z1) for z0, z1 in fork.SIDE_TAB_Z]
    for z in GUIDE_Z:
        for s in (-1, 1):
            a, b = sorted((s * GUIDE_TAB[0], s * GUIDE_TAB[1]))
            f.cut_rects.append((a - C / 2, z - C / 2, b + C / 2, z + T + C / 2))
    f.holes += [(s * PIVOT[0], PIVOT[1], PIN_D + 0.1) for s in (-1, 1)]
    f.etch.append(E.stripes(-YI + 3.0, BZ1 - 7.0, YI - 3.0, BZ1 - 2.5, 3.0))
    f.etch_text += [("G5", -25.0, BZ0 + 8.0, 6.0), ("CONSTRUCTORS", 0.0, BZ0 + 3.0, 3.0)]
    f.etch_faces = ("far",)
    return f


def gr_guide() -> Flat:
    f = Flat("grab_guide", "GR-GDE", qty=2, kit="grabber")
    f.add_rects.append((BX + T, -GUIDE_TAB[1], GUIDE_X1, GUIDE_TAB[1]))
    f.add_rects += [(BX, s0, BX + T + 0.5, s1) for s0, s1 in ((-GUIDE_TAB[1], -GUIDE_TAB[0]), (GUIDE_TAB[0], GUIDE_TAB[1]))]
    f.cut_rects.append((ROD_X - C, -ROD_HW - C, GUIDE_X1 + 1.0, ROD_HW + C))
    return f


def gr_rod() -> Flat:
    f = Flat("grab_rod", "GR-ROD", kit="grabber")
    f.add_rects += [(-FOOT_HW, ROD_FOOT, FOOT_HW, ROD_FOOT + 3.0), (-ROD_HW, ROD_FOOT, ROD_HW, ROD_TOP),
                    (-ROD_WIDE_HW, ROD_WIDE[0], ROD_WIDE_HW, ROD_WIDE[1])]
    f.holes += [(s * HEAD[0], HEAD[1], P.HOLE_M3) for s in (-1, 1)]
    return f


def gr_link() -> Flat:
    ln = link_len()
    f = Flat("grab_link", "GR-LNK", qty=2, kit="grabber")
    f.add_hulls.append(([(0.0, 0.0, HUB_R), (ln, 0.0, HUB_R)], ()))
    f.holes += [(0.0, 0.0, P.HOLE_M3), (ln, 0.0, P.HOLE_M3)]
    return f


def jaw_shape(side: int) -> Tuple[List[Tuple[Sequence[Tuple[float, float, float]], Sequence[g2.Pt]]], List[Tuple[float, float, float, float]],
                                  List[Tuple[float, float, float]]]:
    px, pz = PIVOT
    jx, jz = JAW_PIN[0] - px, JAW_PIN[1] - pz
    t0, t1 = TIP_Y - px, TIP_Y + TIP_W - px
    z0, z1 = TIP_Z[0] - pz, TIP_Z[1] - pz
    hulls = [([(0.0, 0.0, 4.5), (jx, jz, HUB_R + 0.5)], ()), ([(0.0, 0.0, 4.5)], [(t0, z1 + 2.0), (t1, z1 + 2.0)])]
    rects = [(t0, z0, t1, z1 + 2.0)]
    holes = [(0.0, 0.0, P.HOLE_M3), (jx, jz, P.HOLE_M3), (PEG[0], PEG[1], P.HOLE_M3)]
    if side < 0:
        hulls = [([(-x, y, r) for x, y, r in cs], [(-x, y) for x, y in pts]) for cs, pts in hulls]
        rects = [(-c, b, -a, d) for a, b, c, d in rects]
        holes = [(-x, y, d) for x, y, d in holes]
    return hulls, rects, holes


def gr_jaw(side: int = 1) -> Flat:
    hulls, rects, holes = jaw_shape(side)
    return Flat("grab_jaw" if side > 0 else "grab_jaw_mirrored", "GR-JAW", qty=2, kit="grabber", add_hulls=hulls, add_rects=rects, holes=holes)


def gr_level() -> Flat:
    return Flat(**{**fork.fk_level().__dict__, "name": "grab_level_link", "label": "GR-LVL", "kit": "grabber"})


def gr_side() -> Flat:
    f = fork.fk_side()
    return Flat(**{**f.__dict__, "name": "grab_side", "label": "GR-SIDE", "kit": "grabber",
                   "etch_text": [("G5", t[1], t[2], t[3]) for t in f.etch_text]})


def flats() -> List[Flat]:
    return [gr_level(), gr_side(), gr_back(), gr_guide(), gr_rod(), gr_link(), gr_jaw()]


def yz_frame(origin: Tuple[float, float, float], ang: float) -> Dict[str, list]:
    c, s = math.cos(ang), math.sin(ang)
    return frame_custom(origin, (0.0, c, s), (0.0, -s, c))


def emit(s: Script) -> Dict[str, List[str]]:
    W, WD = A.WOOD, A.WOOD_DARK
    A.emit_loader_base(s)
    g = "grab_level_links"
    lv = gr_level()
    for side, fr in A.pair_frames_xz(*P.LOADER_LEVEL_Y):
        emit_flat(s, lv, fr, f"grab_level_link_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    g = "grab_carriage"
    sd = gr_side()
    for side, fr in A.pair_frames_xz(YI, YO):
        emit_flat(s, sd, fr, f"grab_side_{'left' if side > 0 else 'right'}", T, WD, g, copy=0 if side > 0 else 1)
    emit_flat(s, gr_back(), frame_yz(BX), "grab_back", T, WD, g)
    gd = gr_guide()
    for i, z in enumerate(GUIDE_Z):
        emit_flat(s, gd, {"origin": [0, 0, z], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, f"grab_guide_{i}", T, W, g)
    for sgn, tag in ((1, "left"), (-1, "right")):
        s.cyl_x(f"grab_pivot_pin_{tag}", sgn * PIVOT[0], PIVOT[1], PIN_D, BX, JAW_X + T + 1.0, color=A.STEEL, group=g)
    a = open_angle()
    emit_flat(s, gr_rod(), frame_custom((ROD_X, 0.0, RISE), (0, 1, 0), (0, 0, 1)), "grab_rod", T, A.PRINTED, "grab_rod")
    head_open = (HEAD[0], HEAD[1] + RISE)
    for sgn, tag in ((1, "left"), (-1, "right")):
        s.cyl_x(f"grab_head_pin_{tag}", sgn * head_open[0], head_open[1], PIN_D, ROD_X, LINK_X + T, color=A.STEEL, group="grab_rod")
        jaw_pin = rot(JAW_PIN, PIVOT, a)
        d = L.sub(jaw_pin, head_open)
        ang = math.atan2(d[1], d[0])
        if sgn < 0:
            ang = math.atan2(d[1], -d[0])
        emit_flat(s, gr_link(), yz_frame((LINK_X, sgn * head_open[0], head_open[1]), ang), f"grab_link_{tag}", T, W, f"grab_link_{tag}")
        emit_flat(s, gr_jaw(sgn), yz_frame((JAW_X, sgn * PIVOT[0], PIVOT[1]), sgn * a), f"grab_jaw_{tag}", T, WD, f"grab_jaw_{tag}")
        s.cyl_x(f"grab_jaw_pin_{tag}", sgn * jaw_pin[0], jaw_pin[1], PIN_D, LINK_X, JAW_X + T, color=A.STEEL, group=f"grab_jaw_{tag}")
        peg = rot((PIVOT[0] + PEG[0], PIVOT[1] + PEG[1]), PIVOT, a)
        s.cyl_x(f"grab_band_peg_{tag}", sgn * peg[0], peg[1], PIN_D, JAW_X, JAW_X + T + PEG_LEN, color=A.STEEL, group=f"grab_jaw_{tag}")
    return s.groups
