from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

import g2

Rect = Tuple[float, float, float, float]
Circle = Tuple[float, float, float]


@dataclass
class Flat:
    name: str
    label: str
    qty: int = 1
    add_rects: List[Rect] = field(default_factory=list)
    cut_rects: List[Rect] = field(default_factory=list)
    add_hulls: List[Tuple[Sequence[Circle], Sequence[g2.Pt]]] = field(default_factory=list)
    add_polys: List[Sequence[g2.Pt]] = field(default_factory=list)
    cut_hulls: List[Tuple[Sequence[Circle], Sequence[g2.Pt]]] = field(default_factory=list)
    cut_polys: List[Sequence[g2.Pt]] = field(default_factory=list)
    holes: List[Circle] = field(default_factory=list)
    cut_each: List[Tuple[Sequence[Circle], Sequence[g2.Pt]]] = field(default_factory=list)
    kit: str = ""

    def outline_sets(self, k: float = 0.0):
        sets = []
        for poly in self.add_polys:
            sets.append([g2.offset_convex(poly, k)])
        for discs, pts in self.add_hulls:
            sets.append([g2.hull_shape(discs, pts, grow=k)])
        if self.add_rects:
            adds = [(a - k, b - k, c + k, d + k) for a, b, c, d in self.add_rects]
            cuts = [(a + k, b + k, c - k, d - k) for a, b, c, d in self.cut_rects]
            sets.append(g2.rect_loops(adds, cuts))
        return sets

    def inner(self, k: float = 0.0):
        loops = []
        if not self.add_rects:
            for a, b, c, d in self.cut_rects:
                loops.append(g2.rect_pts(a + k, b + k, c - k, d - k))
        for discs, pts in self.cut_hulls:
            loops.append(g2.hull_shape([(x, y, r - k) for x, y, r in discs], pts, grow=0.0))
        for poly in self.cut_polys:
            loops.append(g2.offset_convex(poly, -k))
        circles = [(x, y, d - 2 * k) for x, y, d in self.holes]
        return loops, circles

    def bbox(self, k: float = 0.0):
        pts = [p for s in self.outline_sets(k) for lp in s for p in lp]
        return g2.bbox(pts)

    def area_mm2(self) -> float:
        import math
        total = 0.0
        sets = self.outline_sets(0.0)
        if len(sets) == 1:
            for lp in sets[0]:
                n = len(lp)
                total += sum(lp[i][0] * lp[(i + 1) % n][1] - lp[(i + 1) % n][0] * lp[i][1] for i in range(n)) / 2
            total = abs(total) if len(sets[0]) == 1 else total
        else:
            x0, y0, x1, y1 = self.bbox()
            total = (x1 - x0) * (y1 - y0) * 0.7
        loops, circles = self.inner()
        for lp in loops:
            n = len(lp)
            total -= abs(sum(lp[i][0] * lp[(i + 1) % n][1] - lp[(i + 1) % n][0] * lp[i][1] for i in range(n)) / 2)
        total -= sum(math.pi * d * d / 4 for _, _, d in circles)
        return abs(total)


def emit_flat(s, f: Flat, frame, body: str, t: float, color: str, group: Optional[str], k: float = 0.0) -> None:
    sets = f.outline_sets(k)
    loops, circles = f.inner(k)
    if len(sets) == 1:
        s.prism(body, frame, sets[0] + loops, circles, t=t, color=color, group=group)
    else:
        s.prism(body, frame, sets[0], (), t=t, color=color, group=group)
        for extra in sets[1:]:
            s.join_prism(body, frame, extra, t)
        if loops or circles:
            s.cut_prism(body, frame, loops, circles)
    for discs, pts in f.cut_each:
        s.cut_prism(body, frame, [g2.hull_shape(discs, pts, grow=-k)])
