from collections import Counter
from typing import Callable, Dict, List, Sequence, Tuple

import g2
import params as P
from sc import PRINTED, Script
from shapely.geometry import Polygon

STEEL = "#9aa1ab"
NYLON = "#f2f0e6"
SHANK_D = 2.9
HEAD_D = 5.6
HEAD_H = 1.8
NUT_AF = 5.5
NUT_H = 4.0
NUT_RING_H = 1.2
NUT_BORE = 3.0
BOSS_DEPTH = 5.0
PILOT_D = 2.5
STICK_OUT = 0.5
LENGTHS = (6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100)
BUSH_BORE = 3.2
BUSH_CLR = 0.05

Span = Tuple[float, float]
Pt = Tuple[float, float]

USED: Counter = Counter()


def lead_gear_x(s: Script, body: str, teeth: int, at: Tuple[float, float], turn: float, lead_x: float, back_x: float, color: str, group: str) -> None:
    outline = Polygon([g2.rot(q, (0.0, 0.0), turn) for q in g2.involute_gear(P.G_MOD, teeth, 0.0)])
    way = 1 if back_x > lead_x else -1
    layer, depth = P.V05_GEAR_LEAD
    n = round(depth / layer)
    full = lead_x + way * depth

    def prism(op: Callable[..., None], shape: Polygon, a: float, b: float, **look: str) -> None:
        loop = [(y + at[0], z + at[1]) for y, z in g2.simplify(list(shape.exterior.coords)[:-1], 1e-4)]
        op(body, {"origin": [min(a, b), 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [loop], t=abs(b - a), **look)

    prism(s.prism, outline, full, back_x, color=color, group=group)
    for k in range(n):
        prism(s.join_prism, outline.buffer(-layer * (k + 1), join_style=2), full - way * layer * (k + 1), full - way * (layer * k - 0.01))


def screw_length(grip: float) -> int:
    need = grip + NUT_H + STICK_OUT
    for n in LENGTHS:
        if n >= need:
            return n
    raise ValueError(f"no M3 screw long enough for a {grip:.1f} mm grip")


def rod_length(grip: float) -> int:
    return int(-(-(grip + 2 * (NUT_H + STICK_OUT)) // 1))


def _cyl(s: Script, body: str, axis: str, c: Pt, d: float, a: float, b: float, op: str, color: str, group) -> None:
    lo, hi = min(a, b), max(a, b)
    if axis == "x":
        s.cyl_x(body, c[0], c[1], d, lo, hi, op=op, color=color, group=group)
    elif axis == "y":
        s.cyl_y(body, c[0], c[1], d, lo, hi, op=op, color=color, group=group)
    else:
        s.cyl_z(body, c[0], c[1], d, lo, hi, op=op, color=color, group=group)


def _nut(s: Script, body: str, axis: str, c: Pt, face: float, sgn: int, group: str) -> None:
    if axis == "x":
        fr = {"origin": [face, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]} if sgn > 0 else \
            {"origin": [face, 0, 0], "x_dir": [0, 0, 1], "y_dir": [0, 1, 0]}
        u, v = (c[0], c[1]) if sgn > 0 else (c[1], c[0])
    elif axis == "y":
        fr = {"origin": [0, face, 0], "x_dir": [0, 0, 1], "y_dir": [1, 0, 0]} if sgn > 0 else \
            {"origin": [0, face, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}
        u, v = (c[1], c[0]) if sgn > 0 else (c[0], c[1])
    else:
        fr = {"origin": [0, 0, face], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]} if sgn > 0 else \
            {"origin": [0, 0, face], "x_dir": [0, 1, 0], "y_dir": [1, 0, 0]}
        u, v = (c[0], c[1]) if sgn > 0 else (c[1], c[0])
    s.prism(body, fr, [g2.hexagon(u, v, NUT_AF)], t=NUT_H - NUT_RING_H, color=STEEL, group=group)
    ring = face + sgn * (NUT_H - NUT_RING_H)
    _cyl(s, f"{body}_ring", axis, c, NUT_AF, ring, ring + sgn * NUT_RING_H, "new", NYLON, group)
    for b in (body, f"{body}_ring"):
        _cyl(s, b, axis, c, NUT_BORE, face - sgn * 0.1, face + sgn * (NUT_H + 0.1), "cut", STEEL, None)


def bolt(s: Script, name: str, axis: str, c: Pt, head_face: float, nut_face: float, group: str) -> List[str]:
    sgn = 1 if nut_face > head_face else -1
    n = screw_length(abs(nut_face - head_face))
    body, nut = f"{name}_screw", f"{name}_nylock"
    _cyl(s, body, axis, c, HEAD_D, head_face - sgn * HEAD_H, head_face, "new", STEEL, group)
    _cyl(s, body, axis, c, SHANK_D, head_face, head_face + sgn * n, "join", STEEL, group)
    _nut(s, nut, axis, c, nut_face, sgn, group)
    USED[f"M3 x {n} pan head screw"] += 1
    USED["M3 nylon-insert lock nut"] += 1
    return [body, nut, f"{nut}_ring"]


def boss_screw(s: Script, name: str, c: Pt, head_face: float, grip: float, group: str) -> str:
    sgn = 1 if head_face < 0 else -1
    n = screw_length(grip + BOSS_DEPTH - NUT_H - STICK_OUT)
    body = f"{name}_screw"
    s.cyl_y(body, c[0], c[1], HEAD_D, *sorted((head_face - sgn * HEAD_H, head_face)), color=STEEL, group=group)
    s.cyl_y(body, c[0], c[1], SHANK_D, *sorted((head_face, head_face + sgn * grip)), op="join")
    s.cyl_y(body, c[0], c[1], PILOT_D, *sorted((head_face + sgn * grip, head_face + sgn * n)), op="join")
    USED[f"M3 x {n} pan head screw"] += 1
    return body


def rod_nuts(s: Script, name: str, axis: str, c: Pt, face_a: float, face_b: float, group: str) -> List[str]:
    lo, hi = min(face_a, face_b), max(face_a, face_b)
    n = rod_length(hi - lo)
    over = (n - (hi - lo)) / 2
    rod = f"{name}_rod"
    _cyl(s, rod, axis, c, SHANK_D, lo - over, hi + over, "new", STEEL, group)
    out = [rod]
    for tag, face, sgn in (("a", lo, -1), ("b", hi, 1)):
        nut = f"{name}_nylock_{tag}"
        _nut(s, nut, axis, c, face, sgn, group)
        out += [nut, f"{nut}_ring"]
    USED[f"M3 threaded rod, {n} mm"] += 1
    USED["M3 nylon-insert lock nut"] += 2
    return out


def bushings(s: Script, name: str, c: Pt, spans: Sequence[Tuple[Span, str]]) -> None:
    for i, ((a, b), group) in enumerate(spans):
        body = f"{name}_bushing_{i}"
        lo, hi = min(a, b) + BUSH_CLR, max(a, b) - BUSH_CLR
        s.cyl_y(body, c[0], c[1], P.BUSHING_OD, lo, hi, color=PRINTED, group=group)
        s.cyl_y(body, c[0], c[1], BUSH_BORE, lo - 0.1, hi + 0.1, op="cut")
        USED["printed pivot bushing, 6 mm OD, 3 mm long"] += 1


def side_pivot(s: Script, name: str, c: Pt, plates: Sequence[Tuple[Span, str, bool]], group: str) -> None:
    inner = min(min(p[0]) for p in plates)
    outer = max(max(p[0]) for p in plates)
    for sg, tag in ((1, "left"), (-1, "right")):
        bolt(s, f"{name}_{tag}", "y", c, sg * inner, sg * outer, group)
        bushings(s, f"{name}_{tag}", c, [((sg * p[0][0], sg * p[0][1]), p[1]) for p in plates if p[2]])


def reset() -> None:
    USED.clear()


def table() -> Dict[str, int]:
    return dict(sorted(USED.items()))
