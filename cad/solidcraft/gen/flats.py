from dataclasses import dataclass, field, replace
from typing import List, Optional, Sequence, Tuple

from shapely.affinity import scale
from shapely.geometry import Point, Polygon, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

import etch
import g2
import params as P

Rect = Tuple[float, float, float, float]
Circle = Tuple[float, float, float]
EtchText = Tuple[str, float, float, float]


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
    etch: List[BaseGeometry] = field(default_factory=list)
    etch_text: List[EtchText] = field(default_factory=list)
    etch_faces: Tuple[str, ...] = ()

    def solid(self) -> BaseGeometry:
        parts = []
        for s in self.outline_sets(0.0):
            g = Polygon()
            for lp in s:
                g = g.symmetric_difference(Polygon(lp))
            parts.append(g)
        g = unary_union(parts)
        loops, circles = self.inner(0.0)
        cuts = [Polygon(lp) for lp in loops] + [Point(x, y).buffer(d / 2, 16) for x, y, d in circles]
        cuts += [Polygon(g2.hull_shape(discs, pts)) for discs, pts in self.cut_each]
        return g.difference(unary_union(cuts)) if cuts else g

    def etch_geom(self, face: str) -> BaseGeometry:
        if face not in ("near", "far"):
            raise ValueError(f"{self.name}: etch face must be near or far, not {face}")
        room = self.solid().buffer(-P.V05_ETCH_MARGIN)
        words = [etch.text(s, x, y, h, mirror=face == "near") for s, x, y, h in self.etch_text]
        for word, (s, *_) in zip(words, self.etch_text):
            if word.intersection(room).area < 0.98 * word.area:
                raise SystemExit(f"{self.name}: the lettering {s!r} runs off the part: move, shrink or turn it")
        return unary_union(self.etch + words).intersection(room)

    def mirrored(self, name: str, qty: int) -> "Flat":
        def mx(pts):
            return [(-x, y) for x, y in pts]
        return replace(self, name=name, qty=qty,
                       add_rects=[(-c, b, -a, d) for a, b, c, d in self.add_rects], cut_rects=[(-c, b, -a, d) for a, b, c, d in self.cut_rects],
                       add_hulls=[([(-x, y, r) for x, y, r in discs], mx(pts)) for discs, pts in self.add_hulls],
                       add_polys=[mx(p) for p in self.add_polys], cut_polys=[mx(p) for p in self.cut_polys],
                       cut_hulls=[([(-x, y, r) for x, y, r in discs], mx(pts)) for discs, pts in self.cut_hulls],
                       cut_each=[([(-x, y, r) for x, y, r in discs], mx(pts)) for discs, pts in self.cut_each],
                       holes=[(-x, y, d) for x, y, d in self.holes],
                       etch=[scale(g, -1.0, 1.0, origin=(0, 0)) for g in self.etch],
                       etch_text=[(s, -x, y, h) for s, x, y, h in self.etch_text], etch_faces=("far",) * qty)

    def laser_parts(self) -> List["Flat"]:
        if not (self.etch or self.etch_text):
            return [self]
        if len(self.etch_faces) != self.qty:
            raise ValueError(f"{self.name}: {self.qty} copies but etch faces {self.etch_faces}")
        far, near = self.etch_faces.count("far"), self.etch_faces.count("near")
        out = [replace(self, qty=far, etch_faces=("far",) * far)] if far else []
        if near:
            out.append(self.mirrored(f"{self.name}_mirrored" if far else self.name, near))
        return out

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

    def check_cuts(self) -> None:
        if not self.add_rects:
            return
        others = [Polygon(p) for p in self.add_polys] + [Polygon(g2.hull_shape(discs, pts)) for discs, pts in self.add_hulls]
        for rect in self.cut_rects:
            if any(box(*rect).intersection(g).area > 0.05 for g in others):
                raise SystemExit(f"{self.name}: the cut {tuple(round(v, 1) for v in rect)} is filled back in by a polygon or hull, because cut_rects only cuts add_rects: use cut_each")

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


def emit_etch(s, f: Flat, frame, body: str, t: float, copy: int) -> None:
    if not (f.etch or f.etch_text):
        return
    face = f.etch_faces[copy]
    lps = etch.loops(f.etch_geom(face))
    if not lps:
        return
    x, y = frame["x_dir"], frame["y_dir"]
    n = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
    d = P.V05_ETCH_DEPTH
    off = t - d if face == "far" else 0.0
    fr = dict(frame, origin=[round(o + off * c, 6) for o, c in zip(frame["origin"], n)])
    s.cut_prism(body, fr, lps, t=d)


def emit_flat(s, f: Flat, frame, body: str, t: float, color: str, group: Optional[str], k: float = 0.0, copy: int = 0,
              with_etch: bool = True) -> None:
    f.check_cuts()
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
    if with_etch:
        emit_etch(s, f, frame, body, t, copy)
