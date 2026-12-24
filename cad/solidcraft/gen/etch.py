import math
from typing import Dict, List, Sequence, Tuple

from shapely.affinity import scale
from shapely.geometry import MultiPolygon, Point, Polygon, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

Pt = Tuple[float, float]
MIN_AREA = 0.05
BRAND = "ROCKING RIGS"
GLYPH_W, GLYPH_H = 5, 7
FONT: Dict[str, Tuple[str, ...]] = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    " ": (".....",) * 7,
}


def text(s: str, cx: float, cy: float, h: float, mirror: bool = False) -> BaseGeometry:
    px = h / GLYPH_H
    e = px * 0.06
    n = len(s)
    w = (n * (GLYPH_W + 1) - 1) * px
    x0, y0 = cx - w / 2, cy - h / 2
    cells = []
    for i, ch in enumerate(s.upper()):
        rows = FONT[ch]
        gx = x0 + i * (GLYPH_W + 1) * px
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "#":
                    x, y = gx + c * px, y0 + (GLYPH_H - 1 - r) * px
                    cells.append(box(x - e, y - e, x + px + e, y + px + e))
    g = unary_union(cells)
    return scale(g, -1.0, 1.0, origin=(cx, cy)) if mirror else g


def text_width(s: str, h: float) -> float:
    return (len(s) * (GLYPH_W + 1) - 1) * h / GLYPH_H


def stripes(x0: float, y0: float, x1: float, y1: float, w: float, slope: float = 1.0) -> BaseGeometry:
    frame = box(x0, y0, x1, y1)
    hgt = y1 - y0
    out = []
    k = x0 - abs(slope) * hgt - 2 * w
    while k < x1 + 2 * w:
        if slope > 0:
            p = Polygon([(k, y0), (k + w, y0), (k + w + slope * hgt, y1), (k + slope * hgt, y1)])
        else:
            p = Polygon([(k - slope * hgt, y0), (k + w - slope * hgt, y0), (k + w, y1), (k, y1)])
        out.append(p.intersection(frame))
        k += 2 * w
    return unary_union(out)


def chevrons(x0: float, y0: float, x1: float, y1: float, w: float) -> BaseGeometry:
    xm = 0.5 * (x0 + x1)
    return unary_union([stripes(x0, y0, xm, y1, w, -1.0), stripes(xm, y0, x1, y1, w, 1.0)])


def bolts(pts: Sequence[Pt], d: float) -> BaseGeometry:
    return unary_union([Point(x, y).buffer(d / 2, 8) for x, y in pts])


def bolt_ring(cx: float, cy: float, r: float, n: int, d: float, phase: float = 0.0) -> BaseGeometry:
    return bolts([(cx + r * math.cos(phase + 2 * math.pi * i / n), cy + r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)], d)


def line(p0: Pt, p1: Pt, w: float) -> BaseGeometry:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    n = math.hypot(dx, dy)
    ox, oy = -dy / n * w / 2, dx / n * w / 2
    return Polygon([(p0[0] + ox, p0[1] + oy), (p1[0] + ox, p1[1] + oy), (p1[0] - ox, p1[1] - oy), (p0[0] - ox, p0[1] - oy)])


def frame(x0: float, y0: float, x1: float, y1: float, w: float) -> BaseGeometry:
    return box(x0, y0, x1, y1).difference(box(x0 + w, y0 + w, x1 - w, y1 - w))


def ribs(x0: float, y0: float, x1: float, y1: float, n: int, w: float) -> BaseGeometry:
    step = (x1 - x0) / (n - 1)
    return unary_union([box(x0 + i * step - w / 2, y0, x0 + i * step + w / 2, y1) for i in range(n)])


def grille(x0: float, y0: float, x1: float, y1: float, n: int, w: float) -> BaseGeometry:
    step = (y1 - y0 - w) / (n - 1)
    return unary_union([box(x0, y0 + i * step, x1, y0 + i * step + w) for i in range(n)])


def loops(g: BaseGeometry) -> List[List[Pt]]:
    polys = list(g.geoms) if isinstance(g, MultiPolygon) else [g] if isinstance(g, Polygon) else [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon)]
    out: List[List[Pt]] = []
    for p in polys:
        p = p.simplify(0.005)
        if p.is_empty or p.area < MIN_AREA:
            continue
        for ring in [p.exterior] + [r for r in p.interiors if Polygon(r).area >= MIN_AREA]:
            pts: List[Pt] = []
            for x, y in list(ring.coords)[:-1]:
                q = (round(x, 4), round(y, 4))
                if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 1e-3:
                    pts.append(q)
            while len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-3:
                pts.pop()
            if len(pts) >= 3:
                out.append(pts)
    return out


def inset_outline(g: BaseGeometry, d: float, w: float) -> BaseGeometry:
    outer = Polygon(g.exterior) if isinstance(g, Polygon) else unary_union([Polygon(p.exterior) for p in getattr(g, "geoms", [])])
    return outer.buffer(-d, join_style=2).difference(outer.buffer(-d - w, join_style=2))


def diamond_plate(x0: float, y0: float, x1: float, y1: float, pitch: float, length: float, width: float) -> BaseGeometry:
    out = []
    j = 0
    y = y0 + pitch / 2
    while y < y1:
        i = 0
        x = x0 + pitch / 2
        while x < x1:
            a = math.radians(45.0 if (i + j) % 2 == 0 else -45.0)
            ux, uy = math.cos(a) * length / 2, math.sin(a) * length / 2
            vx, vy = -math.sin(a) * width / 2, math.cos(a) * width / 2
            out.append(Polygon([(x - ux, y - uy), (x + vx, y + vy), (x + ux, y + uy), (x - vx, y - vy)]))
            x += pitch
            i += 1
        y += pitch
        j += 1
    return unary_union(out)
