import math
from typing import List, Sequence, Tuple

import g2
import hw
import params as P
from sc import PRINTED, Script

Pt = Tuple[float, float]


def along_y(s: Script, op: str, body: str, loop: Sequence[Pt], y0: float, y1: float, color: str = PRINTED, group: str = "") -> None:
    a, b = min(y0, y1), max(y0, y1)
    fr = {"origin": [0, b, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}
    if op == "new":
        s.prism(body, fr, [loop], t=b - a, color=color, group=group)
    elif op == "join":
        s.join_prism(body, fr, [loop], t=b - a)
    else:
        s.cut_prism(body, fr, [loop], t=b - a)


def oriented_rect(c: Pt, u: Pt, a0: float, a1: float, b0: float, b1: float) -> List[Pt]:
    v = (-u[1], u[0])
    return [(c[0] + a * u[0] + b * v[0], c[1] + a * u[1] + b * v[1]) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]


def tip_length() -> float:
    return P.V05_PIVOT_PLAY + P.V05_PIVOT_LIP[1] + P.V05_PIVOT_LEAD[1]


def _tip(s: Script, body: str, c: Pt, face: float, sgn: int, flex: float = P.V05_PIVOT_FLEX) -> None:
    lip_d, lip_t = P.V05_PIVOT_LIP
    y0 = face + sgn * P.V05_PIVOT_PLAY
    s.cyl_y(body, c[0], c[1], lip_d, y0, y0 + sgn * lip_t, op="join")
    s.cone_y(body, c[0], c[1], lip_d, P.V05_PIVOT_LEAD[0], y0 + sgn * (lip_t - 0.01), y0 + sgn * (lip_t + P.V05_PIVOT_LEAD[1]), op="join")
    end = y0 + sgn * (lip_t + P.V05_PIVOT_LEAD[1])
    w = P.V05_PIVOT_SLOT / 2
    s.box(body, c[0] - w, end + sgn * 0.1, c[1] - 6.0, c[0] + w, end - sgn * flex, c[1] + 6.0, op="cut")


def _flat(s: Script, body: str, c: Pt, y0: float, y1: float) -> None:
    s.box(body, c[0] - 6.0, y0, c[1] - 6.0, c[0] + 6.0, y1, c[1] - P.V05_PIVOT_FLAT, op="cut")


def pin(s: Script, body: str, c: Pt, head_face: float, far_face: float, group: str) -> None:
    sgn = 1 if far_face > head_face else -1
    d, h = P.V05_PIVOT_HEAD
    s.cyl_y(body, c[0], c[1], d, head_face - sgn * h, head_face, color=PRINTED, group=group)
    s.cyl_y(body, c[0], c[1], P.V05_PIVOT_D, head_face - sgn * 0.01, far_face + sgn * (P.V05_PIVOT_PLAY + 0.01), op="join")
    _tip(s, body, c, far_face, sgn)
    _flat(s, body, c, head_face - sgn * (h + 1.0), far_face + sgn * (tip_length() + 1.0))
    hw.USED[f"printed snap pin, {abs(far_face - head_face):g} mm grip"] += 1


def stud_flex(glued: Tuple[float, float], far_face: float) -> float:
    return min(P.V05_PIVOT_FLEX, abs(far_face - glued[0]) + tip_length() - P.V05_PIVOT_ROOT)


def stud(s: Script, body: str, c: Pt, glued: Tuple[float, float], collar_end: float, far_face: float, group: str) -> None:
    sgn = 1 if far_face > glued[0] else -1
    s.cyl_y(body, c[0], c[1], P.V05_PIVOT_D, glued[0], glued[1] + sgn * 0.1, color=PRINTED, group=group)
    s.cyl_y(body, c[0], c[1], P.V05_PIVOT_HEAD[0], glued[1] + sgn * hw.BUSH_CLR, collar_end - sgn * hw.BUSH_CLR, op="join")
    s.cyl_y(body, c[0], c[1], P.V05_PIVOT_D, collar_end - sgn * 0.1, far_face + sgn * (P.V05_PIVOT_PLAY + 0.01), op="join")
    _tip(s, body, c, far_face, sgn, stud_flex(glued, far_face))
    _flat(s, body, c, glued[0] - sgn, far_face + sgn * (tip_length() + 1.0))
    hw.USED[f"printed snap stud, {abs(collar_end - glued[1]):g} mm collar"] += 1


def key_profile(c: Pt, u: Pt, af: float) -> List[Pt]:
    v = (-u[1], u[0])
    r = af / math.sqrt(3)
    pts: List[Pt] = []
    for k in range(6):
        a = math.radians(60 * k)
        pts.append((r * math.sin(a), r * math.cos(a)))
    m = P.V05_SHAFT_KEY * af / P.V05_SHAFT_AF
    prev, tip, nxt = pts[5], pts[0], pts[1]

    def toward(p: Pt, q: Pt) -> Pt:
        n = math.hypot(q[0] - p[0], q[1] - p[1])
        return (p[0] + m * (q[0] - p[0]) / n, p[1] + m * (q[1] - p[1]) / n)
    loop = [toward(tip, prev), toward(tip, nxt)] + pts[1:]
    return [(c[0] + a * u[0] + b * v[0], c[1] + a * u[1] + b * v[1]) for a, b in loop]


def lift_shaft(s: Script, body: str, c: Pt, horn: Pt, cheek: Tuple[float, float], tower: Tuple[float, float], arm: Tuple[float, float],
               color: str, group: str) -> None:
    n = math.hypot(horn[0] - c[0], horn[1] - c[1])
    u = ((horn[0] - c[0]) / n, (horn[1] - c[1]) / n)
    end = arm[1] + P.V05_SHAFT_CLR
    lip, lip_t = P.V05_SHAFT_LIP
    ledge = arm[0] - P.V05_SHAFT_CLR
    fd, ft = P.V05_SHAFT_FLANGE
    s.cyl_y(body, c[0], c[1], P.V05_SHAFT_D, -ledge, ledge, color=color, group=group)
    for sg in (1, -1):
        fy = tower[0] - P.V05_SHAFT_CLR
        s.cyl_y(body, c[0], c[1], fd, sg * (fy - ft), sg * fy, op="join")
        along_y(s, "join", body, key_profile(c, u, P.V05_SHAFT_AF), sg * (ledge - 0.01), sg * (end + 0.01))
        along_y(s, "join", body, key_profile(c, u, P.V05_SHAFT_AF + lip), sg * end, sg * (end + lip_t))
        along_y(s, "join", body, key_profile(c, u, P.V05_SHAFT_AF - 0.4), sg * (end + lip_t - 0.01), sg * (end + 2 * lip_t))
    prof = g2.hull_shape([(c[0], c[1], P.V05_SHAFT_D / 2 + 1.5), (horn[0], horn[1], P.V05_LOADER_LINK_R)])
    along_y(s, "join", body, prof, *cheek)
    s.cyl_y(body, horn[0], horn[1], P.BUSHING_HOLE, cheek[0] - 0.1, cheek[1] + 0.1, op="cut")
    tip = end + 2 * lip_t
    w = P.V05_SHAFT_SLOT / 2
    for sg in (1, -1):
        along_y(s, "cut", body, oriented_rect(c, u, -8.0, 8.0, -w, w), sg * (tip + 0.1), sg * (tip - P.V05_SHAFT_FLEX))
    along_y(s, "cut", body, oriented_rect(c, u, -10.0, -P.V05_SHAFT_AF / 2, -10.0, 10.0), -(tip + 1.0), tip + 1.0)
