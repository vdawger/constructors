from typing import Dict, List, Tuple

import math

import addons as A
import etch as E
import g2
import linkage as L
import params as P
from flats import Flat, emit_flat
from sc import Script, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
O1, O2 = P.LOADER_O1, P.LOADER_O2
P0 = P.LOADER_P_DOWN
Q0 = P.V05_FORK_Q
BX = P.V05_FORK_BACK_X
BZ0, BZ1 = P.V05_FORK_BACK_Z
SIDE_TAB_Z = ((BZ0 + 6.0, BZ0 + 14.0), (BZ1 - 14.0, BZ1 - 6.0))
TINE_TAB_Z = (BZ0 + 12.0, BZ0 + 30.0)
YI, YO = P.LOADER_BUCKET_Y
TY0, TY1 = P.V05_FORK_TINE_Y
TINE_PAIRS = (P.V05_FORK_TINE_Y, P.V05_FORK_TINE_Y_OUTER)


def tilts(travel: float, n: int = 81) -> List[Tuple[float, float, float]]:
    r0, r1 = L.norm(L.sub(Q0, O2)), L.norm(L.sub(Q0, P0))
    a0 = L.ang(L.sub(Q0, P0))
    q = Q0
    out = []
    for i in range(n + 1):
        a = travel * i / n
        p = L.rot_about(P0, O1, a)
        q = L.circle_hit(O2, r0, p, r1, q)
        other = L.rot_about(q, O2, 2 * (L.ang(L.sub(p, O2)) - L.ang(L.sub(q, O2))))
        t = (L.ang(L.sub(q, p)) - a0 + math.pi) % (2 * math.pi) - math.pi
        out.append((a, t, L.norm(L.sub(q, other))))
    return out


def check_layout() -> None:
    ts = tilts(L.ALPHA_UP - L.ALPHA_DOWN)
    lo, hi = (math.degrees(min(t for _, t, _ in ts)), math.degrees(max(t for _, t, _ in ts)))
    if lo < P.V05_FORK_TILT_DEG[0] or hi > P.V05_FORK_TILT_DEG[1]:
        raise SystemExit(f"forks tilt {lo:.1f}..{hi:.1f} deg over the lift")
    gap = min(g for _, _, g in ts)
    if gap < P.V05_FORK_BRANCH_GAP:
        raise SystemExit(f"fork linkage comes within {gap:.1f} mm of its crossed branch")


def fk_level() -> Flat:
    f = Flat("fork_level_link", "FK-LVL", qty=2, kit="forklift")
    f.add_hulls.append(([(O2[0], O2[1], 5.0), (Q0[0], Q0[1], 5.0)], ()))
    f.holes += [(O2[0], O2[1], P.BUSHING_HOLE), (Q0[0], Q0[1], P.BUSHING_HOLE)]
    return f


def fk_side() -> Flat:
    f = Flat("fork_side", "FK-SIDE", qty=2, kit="forklift")
    f.add_hulls.append(([(P0[0], P0[1], 5.5), (Q0[0], Q0[1], 5.5)], [(BX, BZ0), (BX + T + 3.0, BZ0), (BX + T + 3.0, BZ1), (BX, BZ1)]))
    f.cut_polys += [g2.rect_pts(BX - C / 2, z0 - C / 2, BX + T + C / 2, z1 + C / 2) for z0, z1 in SIDE_TAB_Z]
    f.holes += [(P0[0], P0[1], P.BUSHING_HOLE), (Q0[0], Q0[1], P.BUSHING_HOLE)]
    f.etch_text.append(("F4", 0.5 * (P0[0] + Q0[0]) - 0.5, 0.5 * (P0[1] + Q0[1]), 4.0))
    f.etch_faces = ("near", "far")
    return f


def fk_back() -> Flat:
    f = Flat("fork_back", "FK-BACK", kit="forklift")
    f.add_rects.append((-YI + C, BZ0, YI - C, BZ1))
    f.add_rects += [(-YO, z0, YO, z1) for z0, z1 in SIDE_TAB_Z]
    for s, (t0, t1) in ((s, p) for s in (1, -1) for p in TINE_PAIRS):
        a, b = sorted((s * t0, s * t1))
        f.cut_rects.append((a - C / 2, TINE_TAB_Z[0] - C / 2, b + C / 2, TINE_TAB_Z[1] + C / 2))
    f.etch.append(E.stripes(-YI + 3.0, BZ1 - 8.0, YI - 3.0, BZ1 - 2.5, 3.0))
    f.etch_text.append((f"MAX {P.LOADER_PAYLOAD_G:.0f}G", 0.0, BZ1 - 13.0, 2.6))
    f.etch_faces = ("far",)
    return f


def fk_tine() -> Flat:
    f = Flat("fork_tine", "FK-TINE", qty=4, kit="forklift")
    x1 = BX + T
    f.add_rects += [(x1, BZ0, P.V05_FORK_SHANK_X1, P.V05_FORK_SHANK_Z1), (x1, BZ0, P.V05_FORK_TINE_TIP_X, BZ0 + P.V05_FORK_TINE_T),
                    (BX, TINE_TAB_Z[0], x1 + 1.0, TINE_TAB_Z[1])]
    return f


def flats() -> List[Flat]:
    return [fk_level(), fk_side(), fk_back(), fk_tine()]


def emit(s: Script) -> Dict[str, List[str]]:
    W, WD = A.WOOD, A.WOOD_DARK
    A.emit_loader_base(s)
    g = "fork_level_links"
    lv = fk_level()
    for side, fr in A.pair_frames_xz(*P.V05_LEVEL_Y):
        emit_flat(s, lv, fr, f"fork_level_link_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    g = "fork_carriage"
    sd = fk_side()
    for side, fr in A.pair_frames_xz(YI, YO):
        emit_flat(s, sd, fr, f"fork_side_{'left' if side > 0 else 'right'}", T, WD, g, copy=0 if side > 0 else 1)
    emit_flat(s, fk_back(), frame_yz(BX), "fork_back", T, WD, g)
    tn = fk_tine()
    for (t0, t1), pos in zip(TINE_PAIRS, ("", "_outer")):
        for side, fr in A.pair_frames_xz(t0, t1):
            emit_flat(s, tn, fr, f"fork_tine{pos}_{'left' if side > 0 else 'right'}", T, W, g)
    A.emit_loader_pivots(s, "fork_carriage", "fork_level_links", Q0)
    return s.groups
