import math
from typing import List, Tuple

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

Pt = Tuple[float, float]


def _inv(a: float) -> float:
    return math.tan(a) - a


def involute_gear(module: float, teeth: int, shift: float = 0.0, pressure_deg: float = 20.0,
                  backlash: float = 0.1, n_flank: int = 10) -> Polygon:
    alpha = math.radians(pressure_deg)
    rp = module * teeth / 2
    rb = rp * math.cos(alpha)
    ra = rp + module * (1 + shift)
    rf = rp - module * (1.25 - shift)
    s_pitch = module * (math.pi / 2 + 2 * shift * math.tan(alpha)) - backlash
    half_pitch_angle = s_pitch / (2 * rp)
    pts: List[Pt] = []
    step = 2 * math.pi / teeth
    r_start = max(rb, rf)
    for k in range(teeth):
        c = k * step
        flank = []
        for i in range(n_flank + 1):
            r = r_start + (ra - r_start) * i / n_flank
            a_r = math.acos(min(1.0, rb / r))
            half = half_pitch_angle + _inv(alpha) - _inv(a_r)
            flank.append((r, half))
        left = [(r, c - h) for r, h in flank]
        right = [(r, c + h) for r, h in reversed(flank)]
        root_a0 = c - flank[0][1]
        prev_root = (c - step) + flank[0][1]
        gap = []
        for j in range(1, 4):
            a = prev_root + (root_a0 - prev_root) * j / 4
            gap.append((rf, a))
        seq = gap + ([(rf, root_a0)] if rf < r_start else []) + left + right
        if rf < r_start:
            seq.append((rf, c + flank[0][1]))
        pts.extend((r * math.cos(a), r * math.sin(a)) for r, a in seq)
    return Polygon(pts).buffer(0)


def gt2_pulley(teeth: int = 20, pitch: float = 2.0, groove_r: float = 0.6, depth: float = 0.75) -> Polygon:
    pd = teeth * pitch / math.pi
    od = pd - 0.508
    ro = od / 2
    rc = ro - depth + groove_r
    body = Point(0, 0).buffer(ro, quad_segs=64)
    grooves = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        grooves.append(Point(rc * math.cos(a), rc * math.sin(a)).buffer(groove_r, quad_segs=12))
    return body.difference(unary_union(grooves)).buffer(0.1, quad_segs=4).buffer(-0.1, quad_segs=4)


def lego_cross(size: float = 4.85, arm: float = 1.85) -> Polygon:
    h = size / 2
    a = arm / 2
    return unary_union([Polygon([(-h, -a), (h, -a), (h, a), (-h, a)]), Polygon([(-a, -h), (a, -h), (a, h), (-a, h)])])


def d_shaft(d: float = 3.1, flat: float = 2.6) -> Polygon:
    c = Point(0, 0).buffer(d / 2, quad_segs=24)
    cut = Polygon([(-d, flat - d / 2), (d, flat - d / 2), (d, d), (-d, d)])
    return c.difference(cut)
