import math
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

import cadquery as cq
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import params as P

Vec2 = Tuple[float, float]
Circle = Tuple[float, float, float]

WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
PRINTED = "#2f7fc1"
PRINTED_ACCENT = "#f2b705"
RUBBER = "#2b2b2b"
STEEL = "#9aa1ab"
MOTOR = "#c0392b"
PCB_GREEN = "#1e7a3c"
BATTERY = "#39424e"
BRASS = "#c9a227"


def rect(x0: float, y0: float, x1: float, y1: float) -> Polygon:
    return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def disc(x: float, y: float, r: float) -> Polygon:
    return Point(x, y).buffer(r, quad_segs=24)


def hull(*geoms: Polygon) -> Polygon:
    return unary_union(list(geoms)).convex_hull


def annulus_sector(cx: float, cy: float, r0: float, r1: float, a0: float, a1: float, n: int = 48) -> Polygon:
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a)))
    for i in range(n, -1, -1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + r0 * math.cos(a), cy + r0 * math.sin(a)))
    rm = (r1 - r0) / 2
    rc = (r1 + r0) / 2
    ends = [disc(cx + rc * math.cos(math.radians(a)), cy + rc * math.sin(math.radians(a)), rm) for a in (a0, a1)]
    return unary_union([Polygon(pts)] + ends)


def tab_rects_along_x(centers: Sequence[float], length: float, y0: float, y1: float) -> List[Polygon]:
    return [rect(c - length / 2, y0, c + length / 2, y1) for c in centers]


def tab_rects_along_y(centers: Sequence[float], length: float, x0: float, x1: float) -> List[Polygon]:
    return [rect(x0, c - length / 2, x1, c + length / 2) for c in centers]


def slot_len(length: float) -> float:
    return length + P.SLOT_CLR


def slot_w() -> float:
    return P.PLY_T + P.SLOT_CLR


@dataclass
class Flat:
    name: str
    outline: Polygon
    holes: List[Circle] = field(default_factory=list)
    qty: int = 1
    label: str = ""

    def cleaned(self) -> Polygon:
        g = self.outline.buffer(0)
        if g.geom_type != "Polygon":
            g = max(g.geoms, key=lambda q: q.area)
        return g

    def solid_local(self) -> cq.Shape:
        return prism_local(self.cleaned(), self.holes, P.PLY_T)

    def area_mm2(self) -> float:
        g = self.cleaned()
        return g.area - sum(math.pi * d * d / 4 for _, _, d in self.holes)

    def cut_rings(self, kerf: float):
        g = self.cleaned().buffer(kerf / 2, join_style=2, mitre_limit=3.0)
        if g.geom_type != "Polygon":
            g = max(g.geoms, key=lambda q: q.area)
        rings = [list(g.exterior.coords)] + [list(r.coords) for r in g.interiors]
        circles = [(x, y, d - kerf) for x, y, d in self.holes]
        return rings, circles

    def bbox(self):
        return self.cleaned().bounds


def plane_loc(origin, xdir, ydir) -> cq.Location:
    xv = cq.Vector(*xdir)
    yv = cq.Vector(*ydir)
    nv = xv.cross(yv)
    return cq.Location(cq.Plane(origin=cq.Vector(*origin), xDir=xv, normal=nv))


def place_xy(shape: cq.Shape, z0: float) -> cq.Shape:
    return shape.moved(plane_loc((0, 0, z0), (1, 0, 0), (0, 1, 0)))


def place_xz(shape: cq.Shape, y0: float) -> cq.Shape:
    return shape.moved(plane_loc((0, y0 + P.PLY_T, 0), (1, 0, 0), (0, 0, 1)))


def place_xz_thick(shape: cq.Shape, y0: float, t: float) -> cq.Shape:
    return shape.moved(plane_loc((0, y0 + t, 0), (1, 0, 0), (0, 0, 1)))


def place_yz(shape: cq.Shape, x0: float) -> cq.Shape:
    return shape.moved(plane_loc((x0, 0, 0), (0, 1, 0), (0, 0, 1)))


def rot_xz(shape: cq.Shape, cx: float, cz: float, deg_ccw: float) -> cq.Shape:
    if abs(deg_ccw) < 1e-12:
        return shape
    return shape.rotate(cq.Vector(cx, 0, cz), cq.Vector(cx, -1, cz), deg_ccw)


def mirror_y(shape: cq.Shape) -> cq.Shape:
    return shape.mirror("XZ", (0, 0, 0))


@dataclass
class Body:
    name: str
    shape: cq.Shape
    kind: str
    color: str
    flat: Optional[Flat] = None
    group: str = ""
    moving: bool = False
    print_name: str = ""


def prism_local(g: Polygon, holes: Sequence[Circle], t: float) -> cq.Shape:
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    g = g.simplify(0.002)
    faces = []
    outer = cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in list(g.exterior.coords)[:-1]], close=True)
    inner = [cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in list(r.coords)[:-1]], close=True) for r in g.interiors]
    inner += [cq.Wire.makeCircle(d / 2, cq.Vector(x, y, 0), cq.Vector(0, 0, 1)) for x, y, d in holes]
    faces.append(cq.Face.makeFromWires(outer, inner))
    return cq.Solid.extrudeLinear(faces[0], cq.Vector(0, 0, t))


def xz_prism(poly: Polygon, y0: float, y1: float, holes: Sequence[Circle] = ()) -> cq.Shape:
    t = y1 - y0
    return place_xz_thick(prism_local(poly.buffer(0), holes, t), y0, t)


def xy_prism(poly: Polygon, z0: float, z1: float, holes: Sequence[Circle] = ()) -> cq.Shape:
    return place_xy(prism_local(poly.buffer(0), holes, z1 - z0), z0)


def yz_prism(poly: Polygon, x0: float, x1: float, holes: Sequence[Circle] = ()) -> cq.Shape:
    return place_yz(prism_local(poly.buffer(0), holes, x1 - x0), x0)


def cyl_y(x: float, z: float, d: float, y0: float, y1: float) -> cq.Shape:
    return cq.Solid.makeCylinder(d / 2, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0))


def cyl_x(y: float, z: float, d: float, x0: float, x1: float) -> cq.Shape:
    return cq.Solid.makeCylinder(d / 2, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0))


def cyl_z(x: float, y: float, d: float, z0: float, z1: float) -> cq.Shape:
    return cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0), cq.Vector(0, 0, 1))


def box3(x0, y0, z0, x1, y1, z1) -> cq.Shape:
    return cq.Solid.makeBox(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), cq.Vector(min(x0, x1), min(y0, y1), min(z0, z1)))
