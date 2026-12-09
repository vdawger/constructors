import math
from typing import Callable, Dict, List, Sequence, Tuple

from shapely.geometry import Polygon

import etch
import g2
import params as P
from flats import Flat, emit_flat
from sc import Script, frame_custom, frame_xy

Pt = Tuple[float, float]
Vec = Tuple[float, float, float]

T = P.PLY_T
CLR = P.SLOT_CLR
GRID = 40.0
LEVEL = 40.0
DECK_L, DECK_W = 200.0, 160.0
ARM_R = 11.0
TAB_W, TAB_L = 6.0, T / 2
BLADE_HW = ARM_R + TAB_W / 2
FOOT_HW = 13.0
RAMP_RUN = 3 * GRID
LANDING = 14.0
WALL_IN = DECK_W / 2 - T
CURB = 8.0
EDGE_TAB = 8.0
DECK_TAB = 12.0
UNDER = 6.0
GROOVE_PITCH, GROOVE_W = 6.0, 1.2

WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
PLA_DECK = "#f2b705"
PLA_FRAME = "#3a3f47"
MATERIALS: Dict[str, Dict[str, str]] = {
    "wood": {"deck": WOOD_DARK, "pylon": WOOD, "ramp": WOOD_DARK, "wall": WOOD},
    "pla": {"deck": PLA_DECK, "pylon": PLA_FRAME, "ramp": PLA_DECK, "wall": PLA_FRAME},
}

SLOPE = math.atan2(LEVEL, RAMP_RUN - 2 * LANDING)
DIAG = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def arm_slot(node: Pt, dx: int, dy: int) -> List[Pt]:
    c = ARM_R / math.sqrt(2)
    cx, cy = node[0] + dx * c, node[1] + dy * c
    ux, uy = dx / math.sqrt(2), dy / math.sqrt(2)
    hl, hw = (TAB_W + CLR) / 2, (T + CLR) / 2
    return [(cx + sx * hl * ux - sy * hw * uy, cy + sx * hl * uy + sy * hw * ux) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def inside(pts: Sequence[Pt], x0: float, y0: float, x1: float, y1: float, margin: float) -> bool:
    return all(x0 + margin <= x <= x1 - margin and y0 + margin <= y <= y1 - margin for x, y in pts)


def node_slots(nodes: Sequence[Pt], rect: Tuple[float, float, float, float]) -> List[List[Pt]]:
    out = []
    for n in nodes:
        for dx, dy in DIAG:
            sl = arm_slot(n, dx, dy)
            if inside(sl, *rect, 1.0):
                out.append(sl)
    return out


def deck_nodes() -> List[Pt]:
    hx, hy = DECK_L / 2, DECK_W / 2
    xs = [-hx + i * GRID for i in range(int(DECK_L / GRID) + 1)]
    ys = [-hy + i * GRID for i in range(int(DECK_W / GRID) + 1)]
    return [(x, y) for x in xs for y in (-hy, hy)] + [(x, y) for x in (-hx, hx) for y in ys[1:-1]]


def width_nodes(x: float) -> List[Pt]:
    return [(x, -DECK_W / 2 + i * GRID) for i in range(int(DECK_W / GRID) + 1)]


def deck() -> Flat:
    hx, hy = DECK_L / 2, DECK_W / 2
    f = Flat("pg_deck", "PG-DECK", kit="playground", add_rects=[(-hx, -hy, hx, hy)])
    f.cut_polys += node_slots(deck_nodes(), (-hx, -hy, hx, hy))
    f.etch.append(etch.frame(-hx + 8.0, -hy + 8.0, hx - 8.0, hy - 8.0, 1.2))
    f.etch_text.append(("CONSTRUCTORS", 0.0, 0.0, 8.0))
    f.etch_faces = ("far",)
    return f


def blade(levels: int) -> Flat:
    h = levels * LEVEL - T
    f = Flat(f"pg_pylon_{levels}", f"PG-PY{levels}", kit="playground", add_rects=[(-BLADE_HW, 0.0, BLADE_HW, h)])
    for u in (-ARM_R, ARM_R):
        f.add_rects += [(u - TAB_W / 2, -TAB_L, u + TAB_W / 2, 0.5), (u - TAB_W / 2, h - 0.5, u + TAB_W / 2, h + TAB_L)]
    f.cut_rects.append((-(T + CLR) / 2, h / 2, (T + CLR) / 2, h + TAB_L + 1.0))
    return f


def foot() -> Flat:
    f = Flat("pg_foot", "PG-FOOT", kit="playground", add_rects=[(-FOOT_HW, -FOOT_HW, FOOT_HW, FOOT_HW)])
    f.cut_polys += [arm_slot((0.0, 0.0), dx, dy) for dx, dy in DIAG]
    return f


def deck_len() -> float:
    return (RAMP_RUN - 2 * LANDING - T * math.sin(SLOPE)) / math.cos(SLOPE)


def deck_tab_us() -> Tuple[float, float]:
    ld = deck_len()
    return (0.25 * ld, 0.75 * ld)


def ramp_deck() -> Flat:
    ld = deck_len()
    f = Flat("pg_ramp_deck", "PG-RAMP", kit="playground", add_rects=[(0.0, -WALL_IN, ld, WALL_IN)])
    for u in deck_tab_us():
        f.add_rects += [(u - DECK_TAB / 2, WALL_IN - 0.5, u + DECK_TAB / 2, DECK_W / 2), (u - DECK_TAB / 2, -DECK_W / 2, u + DECK_TAB / 2, -WALL_IN + 0.5)]
    n = int((ld - 2 * GROOVE_PITCH) / GROOVE_PITCH)
    f.etch.append(etch.ribs(GROOVE_PITCH, -WALL_IN + 6.0, GROOVE_PITCH * n, WALL_IN - 6.0, n, GROOVE_W))
    f.etch_faces = ("far",)
    return f


def landing(name: str, label: str, node_x: float) -> Flat:
    x0 = 0.0 if node_x == 0.0 else node_x - LANDING
    f = Flat(name, label, kit="playground", add_rects=[(x0, -WALL_IN, x0 + LANDING, WALL_IN)])
    xm = x0 + LANDING / 2
    f.add_rects += [(xm - EDGE_TAB / 2, WALL_IN - 0.5, xm + EDGE_TAB / 2, DECK_W / 2), (xm - EDGE_TAB / 2, -DECK_W / 2, xm + EDGE_TAB / 2, -WALL_IN + 0.5)]
    f.cut_polys += node_slots(width_nodes(node_x), (x0, -WALL_IN, x0 + LANDING, WALL_IN))
    return f


def deck_line(x: float) -> float:
    return (x - LANDING) * math.tan(SLOPE)


def rot_rect(cx: float, cz: float, ang: float, hl: float, hw: float) -> List[Pt]:
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + a * hl * c - b * hw * s, cz + a * hl * s + b * hw * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def ramp_wall() -> Flat:
    x_hi = RAMP_RUN - LANDING
    under = T / math.cos(SLOPE) + UNDER
    x_flat = LANDING + (under - T) / math.tan(SLOPE)
    f = Flat("pg_ramp_wall", "PG-WALL", qty=2, kit="playground")
    f.add_polys += [g2.rect_pts(0.0, -T, LANDING + 0.5, CURB), g2.rect_pts(x_hi - 0.5, LEVEL - T, RAMP_RUN, LEVEL + CURB),
                    [(LANDING, -T), (x_flat, -T), (x_hi, LEVEL - under), (x_hi, LEVEL + CURB), (LANDING, CURB)]]
    xm = LANDING / 2
    f.cut_polys += [g2.rect_pts(xm - (EDGE_TAB + CLR) / 2, -T - CLR / 2, xm + (EDGE_TAB + CLR) / 2, CLR / 2),
                    g2.rect_pts(RAMP_RUN - xm - (EDGE_TAB + CLR) / 2, LEVEL - T - CLR / 2, RAMP_RUN - xm + (EDGE_TAB + CLR) / 2, LEVEL + CLR / 2)]
    bx, bz = LANDING + T * math.sin(SLOPE), -T * math.cos(SLOPE)
    for u in deck_tab_us():
        cx = bx + u * math.cos(SLOPE) - (T / 2) * math.sin(SLOPE)
        cz = bz + u * math.sin(SLOPE) + (T / 2) * math.cos(SLOPE)
        f.cut_polys.append(rot_rect(cx, cz, SLOPE, (DECK_TAB + CLR) / 2, (T + CLR) / 2))
    band = Polygon([(LANDING + 2.0, 1.5), (x_hi - 2.0, LEVEL + 1.5), (x_hi - 2.0, LEVEL + CURB - 1.5), (LANDING + 2.0, CURB - 1.5)])
    f.etch.append(etch.stripes(LANDING, 0.0, x_hi, LEVEL + CURB, 3.0).intersection(band))
    f.etch_faces = ("near", "far")
    return f


def ramp_flats() -> Dict[str, Flat]:
    return {"deck": ramp_deck(), "low": landing("pg_ramp_low", "PG-LOW", 0.0), "high": landing("pg_ramp_high", "PG-HIGH", RAMP_RUN),
            "wall": ramp_wall()}


def flats() -> List[Flat]:
    r = ramp_flats()
    return [deck(), blade(1), blade(2), foot(), r["deck"], r["low"], r["high"], r["wall"]]


def kit() -> List[Flat]:
    f = flats()
    counts = {"pg_deck": 1, "pg_pylon_1": 8, "pg_pylon_2": 0, "pg_foot": 4, "pg_ramp_deck": 2, "pg_ramp_low": 2, "pg_ramp_high": 2,
              "pg_ramp_wall": 4}
    out = []
    for p in f:
        n = counts[p.name]
        if n:
            q = Flat(**{**p.__dict__, "qty": n})
            if p.etch_faces:
                q.etch_faces = tuple((p.etch_faces * n)[:n]) if len(set(p.etch_faces)) == 1 else tuple(("far", "near") * (n // 2))
            out.append(q)
    return out


class Builder:
    def __init__(self, s: Script, material: str, prefix: str = "pg") -> None:
        self.s = s
        self.c = MATERIALS[material]
        self.p = prefix
        self.n: Dict[str, int] = {}
        self.f = {f.name: f for f in flats()}
        self.r = ramp_flats()

    def name(self, base: str) -> str:
        i = self.n.get(base, 0)
        self.n[base] = i + 1
        return f"{self.p}_{base}_{i}"

    def added(self, fn: Callable[[], None]) -> List[str]:
        n0 = len(self.s.bodies)
        fn()
        return self.s.bodies[n0:]

    def deck(self, x: float, y: float, top: float) -> List[str]:
        f = self.f["pg_deck"]
        return self.added(lambda: emit_flat(self.s, f, {**frame_xy(top - T), "origin": [x, y, top - T]}, self.name("deck"), T, self.c["deck"], "playground"))

    def foot(self, x: float, y: float, z: float = 0.0) -> List[str]:
        f = self.f["pg_foot"]
        return self.added(lambda: emit_flat(self.s, f, {**frame_xy(z), "origin": [x, y, z]}, self.name("foot"), T, self.c["pylon"], "playground"))

    def pylon(self, x: float, y: float, z0: float, levels: int = 1) -> List[str]:
        f = self.f[f"pg_pylon_{levels}"]
        h = levels * LEVEL - T
        c = 1 / math.sqrt(2)

        def emit() -> None:
            a = (c, c, 0.0)
            na = (c, -c, 0.0)
            emit_flat(self.s, f, frame_custom((x - na[0] * T / 2, y - na[1] * T / 2, z0), a, (0, 0, 1)), self.name("pylon"), T, self.c["pylon"], "playground")
            b = (c, -c, 0.0)
            nb = (c, c, 0.0)
            emit_flat(self.s, f, frame_custom((x - nb[0] * T / 2, y - nb[1] * T / 2, z0 + h), b, (0, 0, -1)), self.name("pylon"), T, self.c["pylon"],
                      "playground")

        return self.added(emit)

    def ramp(self, x0: float, y0: float, z0: float, heading: int) -> List[str]:
        r = self.r
        hx, hy = (1.0, 0.0) if heading > 0 else (-1.0, 0.0)

        def world(px: float, py: float, pz: float) -> Vec:
            return (x0 + hx * px - hy * py, y0 + hy * px + hx * py, z0 + pz)

        def wdir(dx: float, dy: float, dz: float) -> Vec:
            return (hx * dx - hy * dy, hy * dx + hx * dy, dz)

        def emit() -> None:
            for key, xf in (("low", 0.0), ("high", LEVEL)):
                f = r[key]
                o = world(0.0, 0.0, xf - T)
                fr = frame_custom(o, wdir(1, 0, 0), wdir(0, 1, 0))
                emit_flat(self.s, f, fr, self.name(f"ramp_{key}"), T, self.c["ramp"], "playground")
            bx, bz = LANDING + T * math.sin(SLOPE), -T * math.cos(SLOPE)
            fr = frame_custom(world(bx, 0.0, bz), wdir(math.cos(SLOPE), 0, math.sin(SLOPE)), wdir(0, 1, 0))
            emit_flat(self.s, r["deck"], fr, self.name("ramp_deck"), T, self.c["ramp"], "playground")
            for side, copy in ((1, 0), (-1, 1)):
                fr = frame_custom(world(0.0, WALL_IN + T if side > 0 else -WALL_IN, 0.0), wdir(1, 0, 0), (0, 0, 1))
                emit_flat(self.s, r["wall"], fr, self.name("ramp_wall"), T, self.c["wall"], "playground", copy=copy)

        return self.added(emit)


def bridge(s: Script, material: str, top: float, x0: float = 0.0) -> List[str]:
    b = Builder(s, material)
    z_table = top - (LEVEL + T)
    out: List[str] = []
    out += b.deck(x0, 0.0, top)
    for x in (x0 - DECK_L / 2, x0 + DECK_L / 2):
        for y in (-DECK_W / 2, DECK_W / 2):
            out += b.foot(x, y, z_table)
            out += b.pylon(x, y, z_table + T, 1)
    out += b.ramp(x0 - DECK_L / 2 - RAMP_RUN, 0.0, z_table + T, 1)
    out += b.ramp(x0 + DECK_L / 2 + RAMP_RUN, 0.0, z_table + T, -1)
    return out


def plateau(s: Script, material: str) -> List[str]:
    b = Builder(s, material)
    top = LEVEL + T
    out: List[str] = []
    for x in (-DECK_L / 2, DECK_L / 2):
        for y in (-DECK_W / 2, DECK_W / 2):
            out += b.deck(x, y, top)
    for x in (-DECK_L, 0.0, DECK_L):
        for y in (-DECK_W, 0.0, DECK_W):
            out += b.foot(x, y)
            out += b.pylon(x, y, T, 1)
    out += b.ramp(-DECK_L - RAMP_RUN, -DECK_W / 2, T, 1)
    out += b.deck(-DECK_L - RAMP_RUN - DECK_L / 2, -DECK_W / 2, T)
    return out


def parts_script(material: str) -> Script:
    s = Script()
    b = Builder(s, material)
    b.deck(0.0, 0.0, T)
    b.foot(140.0, 60.0)
    b.pylon(140.0, 60.0, T, 1)
    b.foot(190.0, 60.0)
    b.pylon(190.0, 60.0, T, 2)
    b.ramp(130.0, -60.0, 0.0, 1)
    s.finish()
    return s


def plateau_script(material: str) -> Script:
    s = Script()
    plateau(s, material)
    s.finish()
    return s
