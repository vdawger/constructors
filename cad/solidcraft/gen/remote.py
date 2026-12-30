import importlib.util
import os
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Tuple

from shapely.affinity import scale
from shapely.geometry import Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

import etch
import g2
import params as P
from body import STACK, slot
from flats import Flat, Rect, emit_flat
from sc import PRINTED, Script, frame_xy, frame_xz, frame_yz

Pt = Tuple[float, float]
Vec = Tuple[float, float, float]
HERE = os.path.dirname(os.path.abspath(__file__))
PCB_GEN = os.path.normpath(os.path.join(HERE, "..", "..", "..", "pcb", "gen.py"))


@dataclass(frozen=True)
class Board:
    w: float
    h: float
    corner: float
    holes: Tuple[Pt, ...]
    parts: Dict[str, Pt]
    slots: Tuple[Rect, ...]
    silk: Tuple[Tuple[Any, ...], ...]
    shell: Dict[str, Any]


def flip(r: Rect) -> Rect:
    return (r[0], -r[3], r[2], -r[1])


def load_board() -> Board:
    spec = importlib.util.spec_from_file_location("pcb_gen", PCB_GEN)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {PCB_GEN}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    d = mod.remote()
    return Board(float(d["size"][0]), float(d["size"][1]), float(d["corner"]), tuple((float(x), -float(y)) for x, y in d["holes"]),
                 {p.ref: (float(p.pos[0]), -float(p.pos[1])) for p in d["parts"]}, tuple(flip(r) for r in d["slots"]),
                 tuple(d["silk"]), dict(mod.SHELL))


B = load_board()
T = P.PLY_T
TAB = P.TAB_LEN
if (B.shell["ply"], B.shell["tab"]) != (T, TAB):
    raise ValueError(f"pcb/gen.py SHELL ply/tab {B.shell['ply']}/{B.shell['tab']} != params {T}/{TAB}")
INSET = float(B.shell["inset"])
L, W, CORNER = B.w - 2 * INSET, B.h - 2 * INSET, B.corner - INSET
WALL_HX, END_HY = L / 2 - CORNER, W / 2 - CORNER
WALL_TABS: Tuple[float, float] = B.shell["side_tabs"]
END_TABS: Tuple[float, float] = B.shell["end_tabs"]
BATT_L, BATT_W, BATT_H, BATT_GAP = 54.5, 22.4, 11.3, 3.0
BATT_FLOOR, BATT_WALL, BATT_CONTACT_Z, BATT_CONTACT_DY = 1.0, 4.0, 6.25, 5.5
TERMINAL_X, TERMINAL_W, TERMINAL_T = 31.1, 5.1, 0.3
AAA_D, AAA_L = P.V05_CELL_D, P.V05_CELL_L
PCB_T = 1.6
TACT, TACT_BODY, TACT_STEM, TACT_H = 6.0, 3.5, 3.5, 7.0
MODULE_W, MODULE_OUT, MODULE_IN, MODULE_H = 10.4, 8.05, 6.25, 1.9
SLIDE_BODY, SLIDE_TABS = (6.7, 2.8, 1.4), (8.0, 2.65, 0.3)
SLIDE_KNOB, SLIDE_TRAVEL, SLIDE_REACH, SLIDE_KNOB_Z = 1.3, 1.6, 2.85, (0.2, 1.2)
ANTENNA_NOTCH, SLIDE_NOTCH = (12.5, 3.0), (10.0, 4.0)
NOTCH_CLR = 0.5
SCREW_CLR, PILOT = 3.4, 2.5
STANDOFF_AF, BOLT_D, BOLT_H = 5.5, 5.5, 3.0
SCREW_L = 8.0
SILK_T = 0.05

MASK = "#17181a"
SILK = "#f4f4f2"
CAP_DARK = "#2b2b2b"
IC = "#222831"
STEEL = "#9aa1ab"
CELL = "#39424e"
LED_R = "#e0402a"
LED_G = "#29c45a"
WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
MATERIALS: Dict[str, Dict[str, str]] = {
    "wood": {"base": WOOD_DARK, "wall": WOOD, "standoff": PRINTED},
    "pla": {"base": STACK, "wall": STACK, "standoff": STACK},
}

SWITCH_REFS = ("SW2", "SW3", "SW4", "SW5", "SW6", "SW7", "SW8", "SW9")
LED_REFS = ("D1", "D2", "D3", "D4")
SLIDE = B.parts["SW1"]
HOLDER = B.parts["BT1"]
MODULE = B.parts["U4"]
ZB = T + BATT_H + BATT_GAP
ZT = ZB + PCB_T
ZC = 0.5 * (T + ZB)
if (ZB - T) - (SCREW_L - PCB_T) - (SCREW_L - T) < 1.0:
    raise ValueError("the board bolt and the base screw meet inside the remote standoff: shorten SCREW_L")


def notches() -> List[Rect]:
    """Openings in the top edge of the front wall, for the antenna end of the radio and for the power switch."""
    return [(x - w / 2, ZB - h, x + w / 2, ZB) for x, (w, h) in ((MODULE[0], ANTENNA_NOTCH), (SLIDE[0], SLIDE_NOTCH))]


def check_layout() -> None:
    bad = []
    for name, width, tall, (w, h) in (("radio", MODULE_W, MODULE_H, ANTENNA_NOTCH), ("power switch", SLIDE_TABS[0], SLIDE_BODY[2], SLIDE_NOTCH)):
        if (w - width) / 2 < NOTCH_CLR or h - tall < NOTCH_CLR:
            bad.append(f"the {name} has less than {NOTCH_CLR} mm round it in its front-wall notch")
    for x0, _, x1, _ in notches():
        if x0 < -WALL_HX + T or x1 > WALL_HX - T or any(x0 < t + TAB / 2 + T / 2 and x1 > t - TAB / 2 - T / 2 for t in WALL_TABS):
            bad.append(f"the front-wall notch at x {x0:.1f}..{x1:.1f} is too close to a tab or the end of the wall")
    if W / 2 - T - (abs(HOLDER[1]) + BATT_W / 2) < 0.3 or BATT_GAP < 1.0:
        bad.append("the battery holder has no room between the walls or above the base")
    if bad:
        raise ValueError("remote shell: " + "; ".join(bad))


def ring(x: float, y: float, r: float, w: float) -> BaseGeometry:
    return Point(x, y).buffer(r + w / 2, 48).difference(Point(x, y).buffer(r - w / 2, 48))


def silk_art() -> BaseGeometry:
    out: List[BaseGeometry] = []
    for item in B.silk:
        kind = item[0]
        if kind == "text":
            _, s, x, y, h = item
            out.append(etch.text(s, x, -y, h))
        elif kind == "ring":
            _, x, y, r, w = item
            out.append(ring(x, -y, r, w))
        elif kind == "rect":
            _, x0, y0, x1, y1, w = item
            out.append(etch.frame(x0 - w / 2, -y1 - w / 2, x1 + w / 2, -y0 + w / 2, w))
        else:
            out.append(Polygon([(x, -y) for x, y in item[1]]))
    return unary_union(out)


def end_art(zc: float) -> BaseGeometry:
    outer = Polygon(g2.hull_shape([(-6.0, zc, 6.0), (6.0, zc, 6.0)]))
    art = [outer.difference(outer.buffer(-1.6))]
    for i in range(5):
        y = -6.4 + i * 3.2
        art += [Polygon(g2.rect_pts(y - 0.8, zc + 5.8, y + 0.8, zc + 7.0)), Polygon(g2.rect_pts(y - 0.8, zc - 7.0, y + 0.8, zc - 5.8))]
    for y, r in ((-6.0, 3.0), (6.0, 3.0), (0.0, 2.0)):
        art.append(ring(y, zc, r, 0.8))
    room = (ZB - T) / 2 - P.V05_ETCH_MARGIN
    k = min(1.0, room / 7.0)
    return scale(unary_union(art), k, k, origin=(0.0, zc))


def plate(name: str, label: str) -> Flat:
    hx, hy, r = B.w / 2, B.h / 2, B.corner
    return Flat(name, label, kit="remote", add_rects=[(-hx + r, -hy, hx - r, hy), (-hx, -hy + r, hx, hy - r)],
                add_hulls=[([(sx * (hx - r), sy * (hy - r), r)], []) for sx in (-1, 1) for sy in (-1, 1)])


def wall_slots() -> List[Rect]:
    out = [slot(x - TAB / 2, sy * W / 2 - (T if sy > 0 else 0.0), x + TAB / 2, sy * W / 2 + (T if sy < 0 else 0.0)) for x in WALL_TABS for sy in (1, -1)]
    out += [slot(sx * L / 2 - (T if sx > 0 else 0.0), y - TAB / 2, sx * L / 2 + (T if sx < 0 else 0.0), y + TAB / 2) for y in END_TABS for sx in (1, -1)]
    return out


def wall(name: str, label: str, hw: float, tabs: Tuple[float, float], qty: int = 1) -> Flat:
    f = Flat(name, label, qty=qty, kit="remote", add_rects=[(-hw, T, hw, ZB)])
    f.add_rects += [(u - TAB / 2, 0.0, u + TAB / 2, T + 1.0) for u in tabs]
    f.add_rects += [(u - TAB / 2, ZB - 1.0, u + TAB / 2, ZT) for u in tabs]
    return f


def flats_by_role() -> Dict[str, Flat]:
    check_layout()
    base = plate("remote_base", "RC-BASE")
    base.cut_rects += wall_slots()
    base.holes += [(x, y, SCREW_CLR) for x, y in B.holes]
    base.etch_text.append((etch.BRAND, 0.0, 0.0, 6.0))
    base.etch_faces = ("near",)
    front = wall("remote_wall_front", "RC-FRONT", WALL_HX, WALL_TABS)
    front.cut_rects += notches()
    top = min(z for _, z, _, _ in notches()) - P.V05_ETCH_MARGIN
    front.etch.append(etch.chevrons(-WALL_HX + 4.0, T + P.V05_ETCH_MARGIN, WALL_HX - 4.0, top, 3.0))
    front.etch_faces = ("near",)
    back = wall("remote_wall_back", "RC-BACK", WALL_HX, WALL_TABS)
    back.etch_text.append(("SITE CONTROL", 0.0, ZC, 5.5))
    back.etch_faces = ("far",)
    end = wall("remote_end", "RC-END", END_HY, END_TABS, qty=2)
    end.etch.append(end_art(ZC))
    end.etch_faces = ("far", "near")
    return {"base": base, "wall_front": front, "wall_back": back, "end": end}


def flats() -> List[Flat]:
    return list(flats_by_role().values())


def _added(s: Script, fn: Callable[[], None]) -> List[str]:
    n0 = len(s.bodies)
    fn()
    return s.bodies[n0:]


def emit_shell(s: Script, p: str, material: str) -> Dict[str, List[str]]:
    c = MATERIALS[material]
    g = f"{p}_shell"
    f = flats_by_role()
    out: Dict[str, List[str]] = {}
    out["base"] = _added(s, lambda: emit_flat(s, f["base"], frame_xy(0.0), f"{p}_base", T, c["base"], g))
    out["wall_front"] = _added(s, lambda: emit_flat(s, f["wall_front"], frame_xz(W / 2 - T, T), f"{p}_wall_front", T, c["wall"], g))
    out["wall_back"] = _added(s, lambda: emit_flat(s, f["wall_back"], frame_xz(-W / 2, T), f"{p}_wall_back", T, c["wall"], g))
    out["end_right"] = _added(s, lambda: emit_flat(s, f["end"], frame_yz(L / 2 - T), f"{p}_end_right", T, c["wall"], g, copy=0))
    out["end_left"] = _added(s, lambda: emit_flat(s, f["end"], frame_yz(-L / 2), f"{p}_end_left", T, c["wall"], g, copy=1))

    def standoffs() -> None:
        for i, (x, y) in enumerate(B.holes):
            s.prism(f"{p}_standoff_{i}", frame_xy(T), [g2.hexagon(x, y, STANDOFF_AF)], [(x, y, PILOT)], t=ZB - T, color=c["standoff"], group=g)

    def bolts() -> None:
        for i, (x, y) in enumerate(B.holes):
            n = f"{p}_bolt_{i}"
            s.cyl_z(n, x, y, BOLT_D, ZT, ZT + BOLT_H, color=STEEL, group=g)
            s.cut_prism(n, frame_xy(ZT + BOLT_H - 1.5), [g2.hexagon(x, y, 2.5)], t=1.6)

    out["standoffs"] = _added(s, standoffs)
    out["bolts"] = _added(s, bolts)
    return out


def emit_board(s: Script, p: str) -> Dict[str, List[str]]:
    g = f"{p}_board"

    def board() -> None:
        hx, hy, r = B.w / 2, B.h / 2, B.corner
        n = f"{p}_pcb"
        outline = g2.hull_shape([(sx * (hx - r), sy * (hy - r), r) for sx in (-1, 1) for sy in (-1, 1)])
        holes = [(x, y, 3.2) for x, y in B.holes]
        slots = [g2.rect_pts(*r) for r in B.slots]
        s.prism(n, frame_xy(ZB), [outline], holes, t=PCB_T, color=MASK, group=g)
        s.cut_prism(n, frame_xy(ZB - 0.1), slots, t=PCB_T + 0.2)
        art = silk_art()
        for i, region in enumerate(getattr(art, "geoms", [art])):
            s.prism(f"{p}_silk_{i}", frame_xy(ZT), etch.loops(region), t=SILK_T, color=SILK, group=g)
        x, y = MODULE
        s.box(f"{p}_module", x - MODULE_W / 2, y - MODULE_IN, ZB - MODULE_H, x + MODULE_W / 2, y + MODULE_OUT, ZB, color=IC, group=g)
        for ref in SWITCH_REFS:
            x, y = B.parts[ref]
            n = f"{p}_switch_{ref.lower()}"
            s.box(n, x - TACT / 2, y - TACT / 2, ZT, x + TACT / 2, y + TACT / 2, ZT + TACT_BODY, color=STEEL, group=g)
            s.cyl_z(n, x, y, TACT_STEM, ZT + TACT_BODY - 0.01, ZT + TACT_H, op="join")
        for ref in LED_REFS:
            x, y = B.parts[ref]
            s.box(f"{p}_led_{ref.lower()}", x - 0.8, y - 0.4, ZT, x + 0.8, y + 0.4, ZT + 0.6, color=LED_R if ref == "D1" else LED_G, group=g)
        x, y = SLIDE
        n = f"{p}_slide"
        s.box(n, x - SLIDE_BODY[0] / 2, y - SLIDE_BODY[1] / 2, ZB - SLIDE_BODY[2], x + SLIDE_BODY[0] / 2, y + SLIDE_BODY[1] / 2, ZB, color=STEEL, group=g)
        s.box(n, x - SLIDE_TABS[0] / 2, y - SLIDE_TABS[1] / 2, ZB - SLIDE_TABS[2], x + SLIDE_TABS[0] / 2, y + SLIDE_TABS[1] / 2, ZB, op="join")
        kx = x - SLIDE_TRAVEL / 2
        s.box(n, kx - SLIDE_KNOB / 2, y + SLIDE_BODY[1] / 2 - 0.01, ZB - SLIDE_KNOB_Z[1], kx + SLIDE_KNOB / 2, y + SLIDE_REACH, ZB - SLIDE_KNOB_Z[0], op="join")

    def battery() -> None:
        cx, cy = HOLDER
        hx, hy = BATT_L / 2, BATT_W / 2
        h = f"{p}_battery_holder"
        s.box(h, cx - hx, cy - hy, ZB - BATT_FLOOR, cx + hx, cy + hy, ZB, color=CAP_DARK, group=g)
        for sx in (-1, 1):
            s.box(h, cx + sx * hx, cy - hy, ZB - BATT_H, cx + sx * (hx - BATT_WALL), cy + hy, ZB - BATT_FLOOR + 0.01, op="join")
            for sy in (-1, 1):
                y = cy + sy * BATT_CONTACT_DY
                s.box(h, cx + sx * TERMINAL_X, y - TERMINAL_W / 2, ZB - TERMINAL_T, cx + sx * (hx - 0.01), y + TERMINAL_W / 2, ZB, op="join")
        for i, dy in enumerate((-BATT_CONTACT_DY, BATT_CONTACT_DY)):
            s.cyl_x(f"{p}_cell_{i}", cy + dy, ZB - BATT_CONTACT_Z, AAA_D, cx - AAA_L / 2, cx + AAA_L / 2, color=CELL, group=g)

    return {"board": _added(s, board), "battery": _added(s, battery)}


EXPLODE: Dict[str, Vec] = {"base": (0, 0, 0), "standoffs": (0, 0, 14), "battery": (0, 0, 34), "board": (0, 0, 34), "bolts": (0, 0, 56),
                           "wall_front": (0, 34, 8), "wall_back": (0, -34, 8), "end_right": (40, 0, 8), "end_left": (-40, 0, 8)}
PREFIX = {"wood": "remote", "pla": "remote_pla"}


def translate(s: Script, bodies: List[str], d: Vec) -> None:
    if bodies and any(d):
        s.move(bodies, [1, 0, 0, d[0], 0, 1, 0, d[1], 0, 0, 1, d[2]])


def build(s: Script, material: str, explode: bool = False) -> List[str]:
    p = PREFIX[material]
    n0 = len(s.bodies)
    roles = emit_shell(s, p, material)
    roles.update(emit_board(s, p))
    if explode:
        for role, bodies in roles.items():
            translate(s, bodies, EXPLODE[role])
    return s.bodies[n0:]


def remote_script(material: str, explode: bool = False) -> Script:
    s = Script()
    build(s, material, explode)
    s.finish()
    return s


def pair_script() -> Script:
    s = Script()
    translate(s, build(s, "pla"), (-70.0, 0.0, 0.0))
    translate(s, build(s, "wood"), (70.0, 0.0, 0.0))
    s.finish()
    return s


def add_to_site(s: Script, at: Dict[str, Vec]) -> None:
    new: List[str] = []
    for material, d in at.items():
        bodies = build(s, material)
        translate(s, bodies, d)
        new += bodies
    s.finish(new)
