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
Step = Tuple[str, List[List[str]]]

T = P.PLY_T
CLR = P.SLOT_CLR
GRID = 40.0
LEVEL = 40.0
DECK_L, DECK_W = 160.0, 160.0
ARM_R = 11.0
TAB_W, TAB_L = 6.0, T / 2
RAMP_RUN = DECK_L
LANDING = 36.0
WALL_IN = DECK_W / 2 - T
CURB = 8.0
EDGE_TAB = 8.0
DECK_TAB = 12.0
UNDER = 6.0
SHORT_HW = 16.0
LONG_HW = 36.0
FOOT_HW = 17.0
BLOCK_HW = ARM_R + TAB_W / 2
BLOCK_H = 16.0
POCKET_U = (P.V05_FORK_TINE_Y[0] + P.V05_FORK_TINE_Y[1]) / 2
POCKET_U_OUTER = (P.V05_FORK_TINE_Y_OUTER[0] + P.V05_FORK_TINE_Y_OUTER[1]) / 2
POCKET_W, POCKET_H, POCKET_V = 7.0, 6.0, 8.0
CRATE, CRATE_H, RUNNER_H, CRATE_TAB = 72.0, 24.0, 7.0, 8.0
GROOVE_PITCH, GROOVE_W = 6.0, 1.2

WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
PLA_DECK = "#f2b705"
PLA_FRAME = "#3a3f47"
MATERIALS: Dict[str, Dict[str, str]] = {
    "wood": {"deck": WOOD_DARK, "blade": WOOD, "ramp": WOOD_DARK, "wall": WOOD},
    "pla": {"deck": PLA_DECK, "blade": PLA_FRAME, "ramp": PLA_DECK, "wall": PLA_FRAME},
}

SLOPE = math.atan2(LEVEL, RAMP_RUN - 2 * LANDING)


def arm_slots(node: Pt) -> List[List[Pt]]:
    x, y = node
    a, b = (TAB_W + CLR) / 2, (T + CLR) / 2
    out = [g2.rect_pts(x + s * ARM_R - a, y - b, x + s * ARM_R + a, y + b) for s in (-1, 1)]
    out += [g2.rect_pts(x - b, y + s * ARM_R - a, x + b, y + s * ARM_R + a) for s in (-1, 1)]
    return out


def inside(pts: Sequence[Pt], x0: float, y0: float, x1: float, y1: float, margin: float) -> bool:
    return all(x0 + margin <= x <= x1 - margin and y0 + margin <= y <= y1 - margin for x, y in pts)


def node_slots(nodes: Sequence[Pt], rect: Tuple[float, float, float, float]) -> List[List[Pt]]:
    return [sl for n in nodes for sl in arm_slots(n) if inside(sl, *rect, 1.0)]


def axis_nodes(length: float) -> List[float]:
    return [-length / 2 + GRID / 2 + i * GRID for i in range(int(length / GRID))]


def deck_nodes() -> List[Pt]:
    return [(x, y) for x in axis_nodes(DECK_L) for y in axis_nodes(DECK_W)]


def deck() -> Flat:
    hx, hy = DECK_L / 2, DECK_W / 2
    f = Flat("pg_deck", "PG-DECK", kit="playground", add_rects=[(-hx, -hy, hx, hy)])
    f.cut_polys += node_slots(deck_nodes(), (-hx, -hy, hx, hy))
    return f


def blade(name: str, label: str, nodes: Sequence[float], hw: float, levels: int) -> Flat:
    h = levels * LEVEL - T
    f = Flat(name, label, kit="playground", add_rects=[(-hw, 0.0, hw, h)])
    for n in nodes:
        for u in (n - ARM_R, n + ARM_R):
            f.add_rects += [(u - TAB_W / 2, -TAB_L, u + TAB_W / 2, 0.5), (u - TAB_W / 2, h - 0.5, u + TAB_W / 2, h + TAB_L)]
        f.cut_rects.append((n - (T + CLR) / 2, h / 2, n + (T + CLR) / 2, h + TAB_L + 1.0))
    f.cut_rects += fork_pockets(h, (POCKET_U, POCKET_U_OUTER) if hw > POCKET_U_OUTER + POCKET_W else (POCKET_U,))
    return f


def fork_pockets(h: float, us: Sequence[float]) -> List[Tuple[float, float, float, float]]:
    return [(s * u - POCKET_W / 2, v - POCKET_H / 2, s * u + POCKET_W / 2, v + POCKET_H / 2) for u in us for s in (-1, 1) for v in (POCKET_V, h - POCKET_V)]


def tab_rects(us: Sequence[float], v0: float, v1: float) -> List[Tuple[float, float, float, float]]:
    return [(u - CRATE_TAB / 2, v0, u + CRATE_TAB / 2, v1) for u in us]


def notch(x0: float, y0: float, x1: float, y1: float) -> Tuple[float, float, float, float]:
    def grow(a: float, b: float) -> Tuple[float, float]:
        lo, hi = a - CLR / 2, b + CLR / 2
        return (lo - 1.0 if abs(a) >= CRATE_HW else lo, hi + 1.0 if abs(b) >= CRATE_HW else hi)
    (gx0, gx1), (gy0, gy1) = grow(x0, x1), grow(y0, y1)
    return (gx0, gy0, gx1, gy1)


CRATE_HW = CRATE / 2
CRATE_IN = CRATE_HW - T
SIDE_TABS, RUNNER_TABS, END_TABS = (-16.0, 16.0), (-24.0, 24.0), (-14.0, 14.0)
CRATE_FLOOR_Z = RUNNER_H
CRATE_WALL_Z = RUNNER_H + T


def crate_floor() -> Flat:
    f = Flat("pg_crate_floor", "PG-CF", kit="playground", add_rects=[(-CRATE_HW, -CRATE_HW, CRATE_HW, CRATE_HW)])
    for s in (-1, 1):
        y0, y1 = sorted((s * CRATE_IN, s * CRATE_HW))
        f.cut_rects += [notch(u - CRATE_TAB / 2, y0, u + CRATE_TAB / 2, y1) for u in SIDE_TABS + RUNNER_TABS]
        f.cut_rects += [notch(y0, u - CRATE_TAB / 2, y1, u + CRATE_TAB / 2) for u in END_TABS]
    f.cut_rects += [notch(u - CRATE_TAB / 2, -T / 2, u + CRATE_TAB / 2, T / 2) for u in SIDE_TABS]
    return f


def crate_runner(centre: bool) -> Flat:
    k = "mid" if centre else "side"
    f = Flat(f"pg_crate_runner_{k}", f"PG-CR{k[0].upper()}", qty=1 if centre else 2, kit="playground",
             add_rects=[(-CRATE_HW, 0.0, CRATE_HW, RUNNER_H)])
    f.add_rects += tab_rects(SIDE_TABS if centre else RUNNER_TABS, RUNNER_H - 0.5, RUNNER_H + T)
    return f


def crate_side() -> Flat:
    zt = CRATE_WALL_Z + CRATE_H
    f = Flat("pg_crate_side", "PG-CS", qty=2, kit="playground", add_rects=[(-CRATE_HW, CRATE_WALL_Z, CRATE_HW, zt)])
    f.add_rects += tab_rects(SIDE_TABS, CRATE_FLOOR_Z, CRATE_WALL_Z + 0.5)
    zm = CRATE_WALL_Z + CRATE_H / 2
    for s in (-1, 1):
        x0, x1 = sorted((s * CRATE_IN, s * CRATE_HW))
        f.cut_rects.append(notch(x0, zm - CRATE_TAB / 2, x1, zm + CRATE_TAB / 2))
    f.etch.append(etch.stripes(-CRATE_IN, zt - 6.0, CRATE_IN, zt - 2.0, 3.0))
    f.etch_faces = ("far", "near")
    return f


def crate_end() -> Flat:
    zm = CRATE_WALL_Z + CRATE_H / 2
    f = Flat("pg_crate_end", "PG-CE", qty=2, kit="playground", add_rects=[(-CRATE_IN, CRATE_WALL_Z, CRATE_IN, CRATE_WALL_Z + CRATE_H)])
    f.add_rects += tab_rects(END_TABS, CRATE_FLOOR_Z, CRATE_WALL_Z + 0.5)
    f.add_rects += [(-CRATE_HW, zm - CRATE_TAB / 2, -CRATE_IN + 0.5, zm + CRATE_TAB / 2), (CRATE_IN - 0.5, zm - CRATE_TAB / 2, CRATE_HW, zm + CRATE_TAB / 2)]
    return f


def short_blade(levels: int) -> Flat:
    return blade(f"pg_short_{levels}", f"PG-S{levels}", (0.0,), SHORT_HW, levels)


def long_blade() -> Flat:
    return blade("pg_long_1", "PG-L1", (-GRID / 2, GRID / 2), LONG_HW, 1)


def block_blade(slot_top: bool) -> Flat:
    k = "a" if slot_top else "b"
    f = Flat(f"pg_block_{k}", f"PG-B{k.upper()}", kit="playground", add_rects=[(-BLOCK_HW, 0.0, BLOCK_HW, BLOCK_H)])
    nw = (TAB_W + CLR) / 2
    for u in (-ARM_R, ARM_R):
        f.add_rects.append((u - TAB_W / 2, -TAB_L, u + TAB_W / 2, 0.5))
        f.cut_rects.append((u - nw, BLOCK_H - TAB_L - CLR / 2, u + nw, BLOCK_H + 1.0))
    hw = (T + CLR) / 2
    f.cut_rects.append((-hw, BLOCK_H / 2, hw, BLOCK_H + 1.0) if slot_top else (-hw, -TAB_L - 1.0, hw, BLOCK_H / 2))
    return f


def foot() -> Flat:
    f = Flat("pg_foot", "PG-FOOT", kit="playground", add_rects=[(-FOOT_HW, -FOOT_HW, FOOT_HW, FOOT_HW)])
    f.cut_polys += arm_slots((0.0, 0.0))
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


def landing(name: str, label: str, x0: float) -> Flat:
    node_x = GRID / 2 if x0 == 0.0 else RAMP_RUN - GRID / 2
    f = Flat(name, label, kit="playground", add_rects=[(x0, -WALL_IN, x0 + LANDING, WALL_IN)])
    xm = x0 + LANDING / 2
    f.add_rects += [(xm - EDGE_TAB / 2, WALL_IN - 0.5, xm + EDGE_TAB / 2, DECK_W / 2), (xm - EDGE_TAB / 2, -DECK_W / 2, xm + EDGE_TAB / 2, -WALL_IN + 0.5)]
    f.cut_polys += node_slots([(node_x, y) for y in axis_nodes(DECK_W)], (x0, -WALL_IN, x0 + LANDING, WALL_IN))
    return f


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
    return {"deck": ramp_deck(), "low": landing("pg_ramp_low", "PG-LOW", 0.0), "high": landing("pg_ramp_high", "PG-HIGH", RAMP_RUN - LANDING),
            "wall": ramp_wall()}


def flats() -> List[Flat]:
    r = ramp_flats()
    return [deck(), short_blade(1), short_blade(2), long_blade(), foot(), block_blade(True), block_blade(False), crate_floor(), crate_runner(True),
            crate_runner(False), crate_side(), crate_end(), r["deck"], r["low"], r["high"],
            r["wall"]]


def check_print_fit() -> None:
    room = P.PG_PRINT_BED - 2 * P.PG_PRINT_MARGIN
    for f in flats():
        x0, y0, x1, y1 = f.bbox()
        if max(x1 - x0, y1 - y0) > room + 1e-6:
            raise SystemExit(f"{f.name} is {x1 - x0:.1f} x {y1 - y0:.1f} mm, over {room:.0f} mm: it no longer prints on a {P.PG_PRINT_BED:.0f} mm bed with {P.PG_PRINT_MARGIN:.0f} mm margins")


def kit() -> List[Flat]:
    counts = {"pg_deck": 1, "pg_short_1": 8, "pg_short_2": 0, "pg_long_1": 4, "pg_foot": 8, "pg_block_a": 8, "pg_block_b": 8, "pg_crate_floor": 1, "pg_crate_runner_mid": 1,
              "pg_crate_runner_side": 2, "pg_crate_side": 2, "pg_crate_end": 2, "pg_ramp_deck": 2, "pg_ramp_low": 2, "pg_ramp_high": 2,
              "pg_ramp_wall": 4}
    out = []
    for p in flats():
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
        self.pieces: List[List[str]] = []
        self.f = {f.name: f for f in flats()}
        self.r = ramp_flats()

    def name(self, base: str) -> str:
        i = self.n.get(base, 0)
        self.n[base] = i + 1
        return f"{self.p}_{base}_{i}"

    def added(self, fn: Callable[[], None]) -> List[str]:
        n0 = len(self.s.bodies)
        fn()
        new = self.s.bodies[n0:]
        self.pieces.append(list(new))
        return new

    def deck(self, x: float, y: float, top: float) -> List[str]:
        f = self.f["pg_deck"]
        return self.added(lambda: emit_flat(self.s, f, {**frame_xy(top - T), "origin": [x, y, top - T]}, self.name("deck"), T, self.c["deck"], "playground"))

    def foot(self, x: float, y: float, z: float = 0.0) -> List[str]:
        f = self.f["pg_foot"]
        return self.added(lambda: emit_flat(self.s, f, {**frame_xy(z), "origin": [x, y, z]}, self.name("foot"), T, self.c["blade"], "playground"))

    def blade(self, kind: str, x: float, y: float, axis: str, z0: float, flip: bool = False) -> List[str]:
        f = self.f[kind]
        h = BLOCK_H if kind.startswith("pg_block") else int(kind[-1]) * LEVEL - T
        if axis == "x":
            fr = frame_custom((x, y - T / 2, z0 + h), (1, 0, 0), (0, 0, -1)) if flip else frame_custom((x, y + T / 2, z0), (1, 0, 0), (0, 0, 1))
        else:
            fr = frame_custom((x + T / 2, y, z0 + h), (0, 1, 0), (0, 0, -1)) if flip else frame_custom((x - T / 2, y, z0), (0, 1, 0), (0, 0, 1))
        return self.added(lambda: emit_flat(self.s, f, fr, self.name(kind[3:]), T, self.c["blade"], "playground"))

    def pylon(self, x: float, y: float, z0: float, levels: int = 1) -> List[str]:
        return self.blade(f"pg_short_{levels}", x, y, "x", z0) + self.blade(f"pg_short_{levels}", x, y, "y", z0, flip=True)

    def block(self, x: float, y: float, z0: float, turn: bool = False) -> List[str]:
        a, b = ("y", "x") if turn else ("x", "y")
        return self.blade("pg_block_a", x, y, a, z0) + self.blade("pg_block_b", x, y, b, z0)

    def crate(self, x: float, y: float, z0: float) -> List[str]:
        f = self.f
        c = self.c["blade"]

        def xz(kind: str, ya: float, name: str) -> Callable[[], None]:
            return lambda: emit_flat(self.s, f[kind], frame_custom((x, y + ya + T, z0), (1, 0, 0), (0, 0, 1)), self.name(name), T, c, "playground")

        def yz(xa: float) -> Callable[[], None]:
            return lambda: emit_flat(self.s, f["pg_crate_end"], frame_custom((x + xa, y, z0), (0, 1, 0), (0, 0, 1)), self.name("crate_end"), T, c,
                                     "playground")

        out = self.added(xz("pg_crate_runner_mid", -T / 2, "crate_runner"))
        for ya in (CRATE_IN, -CRATE_HW):
            out += self.added(xz("pg_crate_runner_side", ya, "crate_runner"))
        out += self.added(lambda: emit_flat(self.s, f["pg_crate_floor"], {**frame_xy(z0 + CRATE_FLOOR_Z), "origin": [x, y, z0 + CRATE_FLOOR_Z]},
                                            self.name("crate_floor"), T, self.c["deck"], "playground"))
        for ya in (CRATE_IN, -CRATE_HW):
            out += self.added(xz("pg_crate_side", ya, "crate_side"))
        for xa in (CRATE_IN, -CRATE_HW):
            out += self.added(yz(xa))
        return out

    def portal(self, x: float, y: float, axis: str, z0: float) -> List[str]:
        other = "y" if axis == "x" else "x"
        out = self.blade("pg_long_1", x, y, axis, z0)
        for s in (-1, 1):
            nx, ny = (x + s * GRID / 2, y) if axis == "x" else (x, y + s * GRID / 2)
            out += self.blade("pg_short_1", nx, ny, other, z0, flip=True)
        return out

    def ramp(self, x0: float, y0: float, z0: float, heading: int) -> List[str]:
        r = self.r
        hx, hy = (1.0, 0.0) if heading > 0 else (-1.0, 0.0)

        def world(px: float, py: float, pz: float) -> Vec:
            return (x0 + hx * px - hy * py, y0 + hy * px + hx * py, z0 + pz)

        def wdir(dx: float, dy: float, dz: float) -> Vec:
            return (hx * dx - hy * dy, hy * dx + hx * dy, dz)

        def landing(key: str, xf: float) -> None:
            fr = frame_custom(world(0.0, 0.0, xf - T), wdir(1, 0, 0), wdir(0, 1, 0))
            emit_flat(self.s, r[key], fr, self.name(f"ramp_{key}"), T, self.c["ramp"], "playground")

        def deck() -> None:
            bx, bz = LANDING + T * math.sin(SLOPE), -T * math.cos(SLOPE)
            fr = frame_custom(world(bx, 0.0, bz), wdir(math.cos(SLOPE), 0, math.sin(SLOPE)), wdir(0, 1, 0))
            emit_flat(self.s, r["deck"], fr, self.name("ramp_deck"), T, self.c["ramp"], "playground")

        def wall(side: int) -> None:
            fr = frame_custom(world(0.0, WALL_IN + T if side > 0 else -WALL_IN, 0.0), wdir(1, 0, 0), (0, 0, 1))
            emit_flat(self.s, r["wall"], fr, self.name("ramp_wall"), T, self.c["wall"], "playground", copy=0 if side > 0 else 1)

        out = self.added(lambda: wall(1))
        out += self.added(lambda: landing("low", 0.0))
        out += self.added(lambda: landing("high", LEVEL))
        out += self.added(deck)
        out += self.added(lambda: wall(-1))
        return out


def bridge(s: Script, material: str, top: float, x0: float = 0.0) -> List[str]:
    b = Builder(s, material)
    z_table = top - (LEVEL + T)
    out: List[str] = []
    out += b.deck(x0, 0.0, top)
    for sx in (-1, 1):
        seam = x0 + sx * DECK_L / 2
        for y in (-DECK_W / 2 + GRID / 2, DECK_W / 2 - GRID / 2):
            for dx in (-GRID / 2, GRID / 2):
                out += b.foot(seam + dx, y, z_table)
            out += b.portal(seam, y, "x", z_table + T)
        out += b.ramp(seam + sx * RAMP_RUN, 0.0, z_table + T, -sx)
    return out


def plateau(s: Script, material: str) -> List[Step]:
    b = Builder(s, material)
    top = LEVEL + T
    edge_x, edge_y = DECK_L - GRID / 2, DECK_W - GRID / 2
    ramp_x = -DECK_L - RAMP_RUN
    steps: List[Step] = []

    def step(caption: str, fn: Callable[[], None], glued: bool = False) -> None:
        n0 = len(b.pieces)
        fn()
        new = b.pieces[n0:]
        steps.append((caption, [[n for p in new for n in p]] if glued else new))

    def decks(z: float) -> None:
        for x in (-DECK_L / 2, DECK_L / 2):
            for y in (-DECK_W / 2, DECK_W / 2):
                b.deck(x, y, z)

    def portals() -> None:
        for y in (-edge_y + GRID, edge_y - GRID):
            b.portal(0.0, y, "x", T)
        for x in (-edge_x + GRID, edge_x - GRID):
            b.portal(x, 0.0, "y", T)

    def pylons() -> None:
        for x, y in ((edge_x, edge_y), (edge_x, -edge_y), (-edge_x, -edge_y), (DECK_L / 2 - GRID / 2, DECK_W / 2 - GRID / 2), (-DECK_L / 2 + GRID / 2, -DECK_W / 2 + GRID / 2)):
            b.pylon(x, y, T)

    def fences() -> None:
        for xc in (-DECK_L + GRID, -GRID, GRID, DECK_L - GRID):
            b.blade("pg_long_1", xc, -edge_y, "x", top)
        for yc in (-DECK_W + GRID, -GRID, GRID, DECK_W - GRID):
            b.blade("pg_long_1", edge_x, yc, "y", top, flip=True)

    def ramp_supports() -> None:
        for y in (GRID / 2, DECK_W - GRID / 2):
            b.foot(-DECK_L - GRID / 2, y)
            b.portal(-DECK_L, y, "x", T)

    step("Four platforms flat on the table", lambda: decks(T))
    step("Portals across both seams", portals)
    step("Pylons at the corners and mid-platform", pylons)
    step("Four platforms drop onto the blade tabs", lambda: decks(top))
    step("Long blades in the top slots make fences", fences)
    step("Feet and portals for the ramp", ramp_supports)
    step("The glued ramp rests on the portals", lambda: b.ramp(ramp_x, DECK_W / 2, T, 1), glued=True)
    step("An approach tile at the bottom", lambda: b.deck(ramp_x - DECK_L / 2, DECK_W / 2, T))
    return steps


def parts_script(material: str) -> Script:
    s = Script()
    b = Builder(s, material)
    b.deck(0.0, 0.0, T)
    for x in (150.0, 200.0):
        b.foot(x, 60.0)
    b.pylon(150.0, 60.0, T, 1)
    b.pylon(200.0, 60.0, T, 2)
    b.foot(260.0, 40.0)
    b.foot(260.0, 80.0)
    b.portal(260.0, 60.0, "y", T)
    b.blade("pg_short_1", 150.0, 0.0, "x", 0.0)
    b.blade("pg_long_1", 220.0, 0.0, "x", 0.0)
    b.ramp(130.0, -90.0, 0.0, 1)
    for x, y, n in ((-80.0, -60.0, 3), (-40.0, -60.0, 1), (80.0, 60.0, 2), (40.0, 60.0, 1)):
        for k in range(n):
            b.block(x, y, T + k * BLOCK_H, turn=k % 2 == 1)
    s.finish()
    return s


def plateau_script(material: str) -> Script:
    s = Script()
    plateau(s, material)
    s.finish()
    return s
