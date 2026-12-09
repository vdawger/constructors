import importlib.util
import os
from dataclasses import dataclass
from typing import Callable, Dict, List, Tuple

from shapely.geometry import Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

import etch
import g2
import params as P
from body import BEACON, STACK, emit_beacon, slot
from flats import Flat, Rect, emit_flat
from sc import Script, frame_xy, frame_xz, frame_yz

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


def load_board() -> Board:
    spec = importlib.util.spec_from_file_location("pcb_gen", PCB_GEN)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {PCB_GEN}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    d = mod.remote()
    return Board(float(d["size"][0]), float(d["size"][1]), float(d["corner"]), tuple((float(x), -float(y)) for x, y in d["holes"]),
                 {p.ref: (float(p.pos[0]), -float(p.pos[1])) for p in d["parts"]})


B = load_board()
T = P.PLY_T
TAB = P.TAB_LEN
L, W, CORNER, PLATE_OV = 112.0, 58.0, 8.0, 1.0
BATT_L, BATT_W, BATT_H, BATT_GAP = 59.5, 32.9, 16.0, 1.5
AA_D, AA_L = 14.5, 50.5
PCB_T = 1.6
TACT, TACT_H = 5.1, 1.5
MODULE = (9.5, 13.7, 1.8)
SLIDE_BODY = (8.6, 4.3, 4.7)
SLIDE_ACT, SLIDE_TOP, SLIDE_TRAVEL = 2.0, 8.7, 2.0
JST = (6.0, 4.5, 6.0)
ROOF_GAP = 9.5
NUB_GAP, NUB_H, NUB_D = 0.2, 1.5, 3.2
FLANGE_T, FLANGE_GAP, CAP_CLR = 1.6, 0.3, 0.3
PROUD, DPAD_PROUD = 1.5, 2.0
DPAD_ARM, DPAD_SPAN = 8.4, 24.4
BIG, SMALL = (9.4, 12.6), (6.4, 9.6)
KNOB_STEM, KNOB_FLANGE = 3.0, (11.0, 6.0)
SCREW_CLR, PILOT = 3.4, 2.5
STANDOFF_AF, SPACER_D, BOLT_D, BOLT_H = 5.5, 6.0, 5.5, 3.0
PIPE_D, PIPE_HOLE = 2.6, 3.0
ENGRAVE = 0.6
BEACON_XY = (0.0, 24.0)
FRAME_W = 4.0
WALL_HX, END_HY = L / 2 - CORNER, W / 2 - CORNER

SHELL = "#f2b705"
CAP_DARK = "#2b2b2b"
CAP_GREY = "#9aa1ab"
CLEAR = "#d8eef7"
PCB_C = "#1e7a3c"
IC = "#222831"
STEEL = "#9aa1ab"
CELL = "#39424e"
JST_C = "#f4efe4"
LED_R = "#e0402a"
LED_G = "#29c45a"
WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
PRINTED = "#2f7fc1"
MATERIALS: Dict[str, Dict[str, str]] = {
    "wood": {"base": WOOD_DARK, "frame": WOOD, "wall": WOOD, "top": WOOD_DARK, "standoff": PRINTED},
    "pla": {"base": STACK, "frame": STACK, "wall": SHELL, "top": SHELL, "standoff": STACK},
}

DPAD_REFS = ("SW2", "SW3", "SW4", "SW5")
BIG_REFS = (("SW6", 1), ("SW7", -1))
SMALL_REFS = (("SW8", "ch"), ("SW9", "aux"))
LED_REFS = ("D1", "D2", "D3", "D4")
DPAD = (0.5 * (B.parts["SW4"][0] + B.parts["SW5"][0]), 0.5 * (B.parts["SW2"][1] + B.parts["SW3"][1]))


@dataclass(frozen=True)
class Stack:
    zb: float

    @property
    def zt(self) -> float:
        return self.zb + PCB_T

    @property
    def switch(self) -> float:
        return self.zt + TACT_H

    @property
    def r0(self) -> float:
        return self.zt + ROOF_GAP

    @property
    def r1(self) -> float:
        return self.r0 + T

    @property
    def flange0(self) -> float:
        return self.r0 - FLANGE_GAP - FLANGE_T


ST = Stack(T + BATT_H + BATT_GAP)
Z0, ZC = T, 0.5 * (T + ST.r0)
WALL_TABS = (-WALL_HX / 2, WALL_HX / 2)
END_TABS = (-7.0, 7.0)


def cross(cx: float, cy: float, span: float, arm: float) -> List[Pt]:
    a, b = span / 2, arm / 2
    pts = [(a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b)]
    return [(cx + x, cy + y) for x, y in pts]


def cross_rects(cx: float, cy: float, span: float, arm: float) -> List[Rect]:
    a, b = span / 2, arm / 2
    return [(cx - a, cy - b, cx + a, cy + b), (cx - b, cy - a, cx + b, cy + a)]


def arrow(cx: float, cy: float, s: float, dx: float, dy: float) -> List[Pt]:
    px, py = -dy, dx
    return [(cx + dx * s, cy + dy * s), (cx - dx * s * 0.6 + px * s * 0.9, cy - dy * s * 0.6 + py * s * 0.9),
            (cx - dx * s * 0.6 - px * s * 0.9, cy - dy * s * 0.6 - py * s * 0.9)]


def ring(x: float, y: float, r: float, w: float) -> BaseGeometry:
    return Point(x, y).buffer(r + w, 32).difference(Point(x, y).buffer(r, 32))


def top_art() -> BaseGeometry:
    dx, dy = DPAD
    art = [Polygon(cross(dx, dy, DPAD_SPAN + 6.0, DPAD_ARM + 6.0)).difference(Polygon(cross(dx, dy, DPAD_SPAN + 4.0, DPAD_ARM + 4.0)))]
    art += [ring(*B.parts[r], BIG[0] / 2 + CAP_CLR + 1.5, 1.0) for r, _ in BIG_REFS]
    art += [ring(*B.parts[r], SMALL[0] / 2 + CAP_CLR + 1.5, 1.0) for r, _ in SMALL_REFS]
    art += [ring(x, y, 4.2, 0.8) for x, y in B.holes]
    lx = [B.parts[r][0] for r in LED_REFS]
    ly = B.parts["D1"][1]
    art.append(etch.frame(min(lx) - 3.5, ly - 3.0, max(lx) + 3.5, ly + 3.0, 0.8))
    ch, aux = B.parts["SW8"], B.parts["SW9"]
    art.append(etch.text("CH", ch[0] - 7.0 - etch.text_width("CH", 3.5) / 2, ch[1], 3.5))
    art.append(etch.text("AUX", aux[0] + 7.0 + etch.text_width("AUX", 3.5) / 2, aux[1], 3.5))
    sw = B.parts["SW1"]
    art.append(etch.text("PWR", sw[0] + 4.0 + etch.text_width("PWR", 3.5) / 2, sw[1], 3.5))
    a = B.parts["SW6"]
    art.append(etch.text("ARM", a[0] - 9.0 - etch.text_width("ARM", 3.5) / 2, DPAD[1], 3.5))
    art.append(etch.stripes(-46.0, 23.0, 46.0, 27.5, 2.5).difference(Point(*BEACON_XY).buffer(5.0)))
    art.append(etch.text("CONSTRUCTORS", 0.0, -24.5, 3.5))
    return unary_union(art)


def end_art(zc: float) -> BaseGeometry:
    outer = Polygon(g2.hull_shape([(-8.0, zc, 9.5), (8.0, zc, 9.5)]))
    art = [outer.difference(outer.buffer(-2.0))]
    for i in range(6):
        y = -8.0 + i * 3.2
        art += [Polygon(g2.rect_pts(y - 0.8, zc + 9.3, y + 0.8, zc + 10.7)), Polygon(g2.rect_pts(y - 0.8, zc - 10.7, y + 0.8, zc - 9.3))]
    for y, r in ((-8.0, 4.0), (8.0, 4.0), (0.0, 2.6)):
        art.append(ring(y, zc, r, 0.9))
        art.append(etch.bolt_ring(y, zc, r - 1.5, 5, 0.8))
    return unary_union(art)


def plate(name: str, label: str) -> Flat:
    hx, hy, r = L / 2 + PLATE_OV, W / 2 + PLATE_OV, CORNER + PLATE_OV
    return Flat(name, label, kit="remote", add_rects=[(-hx + r, -hy, hx - r, hy), (-hx, -hy + r, hx, hy - r)],
                add_hulls=[([(sx * (hx - r), sy * (hy - r), r)], []) for sx in (-1, 1) for sy in (-1, 1)])


def wall_slots() -> List[Rect]:
    out = [slot(x - TAB / 2, sy * W / 2 - (T if sy > 0 else 0.0), x + TAB / 2, sy * W / 2 + (T if sy < 0 else 0.0)) for x in WALL_TABS for sy in (1, -1)]
    out += [slot(sx * L / 2 - (T if sx > 0 else 0.0), y - TAB / 2, sx * L / 2 + (T if sx < 0 else 0.0), y + TAB / 2) for y in END_TABS for sx in (1, -1)]
    return out


def wall(name: str, label: str, hw: float, tabs: Tuple[float, float], qty: int = 1) -> Flat:
    f = Flat(name, label, qty=qty, kit="remote", add_rects=[(-hw, Z0, hw, ST.r0)])
    f.add_rects += [(u - TAB / 2, Z0 - T, u + TAB / 2, Z0 + 1.0) for u in tabs]
    f.add_rects += [(u - TAB / 2, ST.r0 - 1.0, u + TAB / 2, ST.r1) for u in tabs]
    return f


def flats_by_role() -> Dict[str, Flat]:
    top = plate("remote_top", "RC-TOP")
    sx, sy = B.parts["SW1"]
    hx = (KNOB_STEM + SLIDE_TRAVEL) / 2 + CAP_CLR
    hy = KNOB_STEM / 2 + CAP_CLR
    top.cut_rects += wall_slots() + cross_rects(*DPAD, DPAD_SPAN + 2 * CAP_CLR, DPAD_ARM + 2 * CAP_CLR) + [(sx - hx, sy - hy, sx + hx, sy + hy)]
    top.holes += [(*B.parts[r], BIG[0] + 2 * CAP_CLR) for r, _ in BIG_REFS] + [(*B.parts[r], SMALL[0] + 2 * CAP_CLR) for r, _ in SMALL_REFS]
    top.holes += [(*B.parts[r], PIPE_HOLE) for r in LED_REFS] + [(*BEACON_XY, P.V05_BODY_PEG_HOLE)] + [(x, y, SCREW_CLR) for x, y in B.holes]
    top.etch.append(top_art())
    top.etch_faces = ("far",)
    base = plate("remote_base", "RC-BASE")
    base.cut_rects += wall_slots()
    base.holes += [(x, y, SCREW_CLR) for x, y in B.holes]
    base.etch_text.append(("CONSTRUCTORS", 0.0, 0.0, 6.0))
    base.etch_faces = ("near",)
    fx, fy = BATT_L / 2 + 0.5, BATT_W / 2 + 0.5
    frame = Flat("remote_battery_frame", "RC-BATT", kit="remote", add_rects=[(-fx - FRAME_W, -fy - FRAME_W, fx + FRAME_W, fy + FRAME_W)],
                 cut_rects=[(-fx, -fy, fx, fy), (-4.0, -fy - FRAME_W - 0.1, 4.0, -fy + 0.1)])
    front = wall("remote_wall_front", "RC-FRONT", WALL_HX, WALL_TABS)
    front.etch.append(etch.chevrons(-WALL_HX + 4.0, ZC - 9.0, WALL_HX - 4.0, ZC + 9.0, 3.0))
    front.etch_faces = ("near",)
    back = wall("remote_wall_back", "RC-BACK", WALL_HX, WALL_TABS)
    back.etch_text.append(("SITE CONTROL", 0.0, ZC, 5.5))
    back.etch_faces = ("far",)
    end = wall("remote_end", "RC-END", END_HY, END_TABS, qty=2)
    end.etch.append(end_art(ZC))
    end.etch_faces = ("far", "near")
    return {"base": base, "battery_frame": frame, "wall_front": front, "wall_back": back, "end": end, "top": top}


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
    out["battery_frame"] = _added(s, lambda: emit_flat(s, f["battery_frame"], frame_xy(T), f"{p}_battery_frame", T, c["frame"], g))
    out["wall_front"] = _added(s, lambda: emit_flat(s, f["wall_front"], frame_xz(W / 2 - T, T), f"{p}_wall_front", T, c["wall"], g))
    out["wall_back"] = _added(s, lambda: emit_flat(s, f["wall_back"], frame_xz(-W / 2, T), f"{p}_wall_back", T, c["wall"], g))
    out["end_right"] = _added(s, lambda: emit_flat(s, f["end"], frame_yz(L / 2 - T), f"{p}_end_right", T, c["wall"], g, copy=0))
    out["end_left"] = _added(s, lambda: emit_flat(s, f["end"], frame_yz(-L / 2), f"{p}_end_left", T, c["wall"], g, copy=1))
    out["top"] = _added(s, lambda: emit_flat(s, f["top"], frame_xy(ST.r0), f"{p}_top", T, c["top"], g))

    def standoffs() -> None:
        for i, (x, y) in enumerate(B.holes):
            s.prism(f"{p}_standoff_{i}", frame_xy(T), [g2.hexagon(x, y, STANDOFF_AF)], [(x, y, PILOT)], t=ST.zb - T, color=c["standoff"], group=g)

    def spacers() -> None:
        for i, (x, y) in enumerate(B.holes):
            n = f"{p}_spacer_{i}"
            s.cyl_z(n, x, y, SPACER_D, ST.zt, ST.r0, color=c["standoff"], group=g)
            s.cyl_z(n, x, y, SCREW_CLR, ST.zt - 0.1, ST.r0 + 0.1, op="cut")

    def bolts() -> None:
        for i, (x, y) in enumerate(B.holes):
            n = f"{p}_bolt_{i}"
            s.cyl_z(n, x, y, BOLT_D, ST.r1, ST.r1 + BOLT_H, color=STEEL, group=g)
            s.cut_prism(n, frame_xy(ST.r1 + BOLT_H - 1.5), [g2.hexagon(x, y, 2.5)], t=1.6)

    out["standoffs"] = _added(s, standoffs)
    out["spacers"] = _added(s, spacers)
    out["bolts"] = _added(s, bolts)
    return out


def emit_board(s: Script, p: str) -> Dict[str, List[str]]:
    g = f"{p}_board"
    zb, zt = ST.zb, ST.zt

    def board() -> None:
        hx, hy, r = B.w / 2, B.h / 2, B.corner
        s.prism(f"{p}_pcb", frame_xy(zb), [g2.hull_shape([(sx * (hx - r), sy * (hy - r), r) for sx in (-1, 1) for sy in (-1, 1)])],
                [(x, y, 3.2) for x, y in B.holes], t=PCB_T, color=PCB_C, group=g)
        x, y = B.parts["U4"]
        s.box(f"{p}_module", x - MODULE[0] / 2, y - MODULE[1] / 2, zt, x + MODULE[0] / 2, y + MODULE[1] / 2, zt + MODULE[2], color=IC, group=g)
        for ref in DPAD_REFS + tuple(r for r, _ in BIG_REFS) + tuple(r for r, _ in SMALL_REFS):
            x, y = B.parts[ref]
            s.box(f"{p}_switch_{ref.lower()}", x - TACT / 2, y - TACT / 2, zt, x + TACT / 2, y + TACT / 2, zt + TACT_H, color=STEEL, group=g)
        for ref in LED_REFS:
            x, y = B.parts[ref]
            s.box(f"{p}_led_{ref.lower()}", x - 0.8, y - 0.4, zt, x + 0.8, y + 0.4, zt + 0.6, color=LED_R if ref == "D1" else LED_G, group=g)
        x, y = B.parts["SW1"]
        s.box(f"{p}_slide", x - SLIDE_BODY[0] / 2, y - SLIDE_BODY[1] / 2, zt, x + SLIDE_BODY[0] / 2, y + SLIDE_BODY[1] / 2, zt + SLIDE_BODY[2],
              color=IC, group=g)
        s.box(f"{p}_slide", x - SLIDE_ACT / 2, y - SLIDE_ACT / 2, zt + SLIDE_BODY[2] - 0.01, x + SLIDE_ACT / 2, y + SLIDE_ACT / 2, zt + SLIDE_TOP,
              op="join")
        x, y = B.parts["J1"]
        s.box(f"{p}_battery_jack", x - JST[0] / 2, y - JST[1] / 2, zt, x + JST[0] / 2, y + JST[1] / 2, zt + JST[2], color=JST_C, group=g)

    def battery() -> None:
        hx, hy = BATT_L / 2, BATT_W / 2
        h = f"{p}_battery_holder"
        s.box(h, -hx, -hy, T, hx, hy, T + 1.2, color=CAP_DARK, group=g)
        for sx in (-1, 1):
            s.box(h, sx * hx, -hy, T + 1.19, sx * (hx - 2.0), hy, T + BATT_H, op="join")
        for i, y in enumerate((-7.4, 7.4)):
            s.cyl_x(f"{p}_cell_{i}", y, T + 1.2 + AA_D / 2, AA_D, -AA_L / 2, AA_L / 2, color=CELL, group=g)

    return {"board": _added(s, board), "battery": _added(s, battery)}


def emit_caps(s: Script, p: str) -> Dict[str, List[str]]:
    g = f"{p}_caps"
    dx, dy = DPAD
    body_z0 = ST.switch + NUB_GAP + NUB_H

    def caps() -> None:
        d = f"{p}_dpad"
        top = ST.r1 + DPAD_PROUD
        s.prism(d, frame_xy(body_z0), [cross(dx, dy, DPAD_SPAN, DPAD_ARM)], t=top - body_z0, color=CAP_DARK, group=g)
        s.join_prism(d, frame_xy(ST.flange0), [cross(dx, dy, DPAD_SPAN + 3.0, DPAD_ARM + 3.0)], FLANGE_T)
        for ref in DPAD_REFS:
            x, y = B.parts[ref]
            s.cyl_z(d, x, y, NUB_D, ST.switch + NUB_GAP, body_z0 + 0.01, op="join")
        s.cyl_z(d, dx, dy, 4.0, ST.zt + 0.6, body_z0 + 0.01, op="join")
        s.cut_prism(d, frame_xy(top - ENGRAVE), [arrow(dx + ux * 8.0, dy + uy * 8.0, 1.8, ux, uy) for ux, uy in ((0, 1), (0, -1), (-1, 0), (1, 0))],
                    t=ENGRAVE + 0.1)
        for ref, up in BIG_REFS:
            x, y = B.parts[ref]
            n = f"{p}_cap_{'up' if up > 0 else 'down'}"
            s.cyl_z(n, x, y, BIG[0], ST.switch + NUB_GAP, ST.r1 + PROUD, color=BEACON, group=g)
            s.cyl_z(n, x, y, BIG[1], ST.flange0, ST.flange0 + FLANGE_T, op="join")
            s.cut_prism(n, frame_xy(ST.r1 + PROUD - ENGRAVE), [arrow(x, y, 2.6, 0, up)], t=ENGRAVE + 0.1)
        for ref, name in SMALL_REFS:
            x, y = B.parts[ref]
            n = f"{p}_cap_{name}"
            s.cyl_z(n, x, y, SMALL[0], ST.switch + NUB_GAP, ST.r1 + PROUD, color=CAP_GREY, group=g)
            s.cyl_z(n, x, y, SMALL[1], ST.flange0, ST.flange0 + FLANGE_T, op="join")
        x, y = B.parts["SW1"]
        k = f"{p}_knob"
        sock0 = ST.zt + SLIDE_BODY[2] + 1.5
        a, fx, fy = KNOB_STEM / 2, KNOB_FLANGE[0] / 2, KNOB_FLANGE[1] / 2
        s.box(k, x - 2.5, y - 2.5, sock0, x + 2.5, y + 2.5, ST.flange0 + 0.01, color=CAP_DARK, group=g)
        s.box(k, x - fx, y - fy, ST.flange0, x + fx, y + fy, ST.flange0 + FLANGE_T, op="join")
        s.box(k, x - a, y - a, ST.flange0 + FLANGE_T - 0.01, x + a, y + a, ST.r1 + PROUD, op="join")
        s.box(k, x - SLIDE_ACT / 2 - 0.1, y - SLIDE_ACT / 2 - 0.1, sock0 - 0.1, x + SLIDE_ACT / 2 + 0.1, y + SLIDE_ACT / 2 + 0.1,
              ST.zt + SLIDE_TOP + 0.2, op="cut")

    def light() -> None:
        lb = f"{p}_light_bar"
        xs = [B.parts[r][0] for r in LED_REFS]
        ly = B.parts["D1"][1]
        s.box(lb, min(xs) - 2.0, ly - 1.5, ST.r0 - 1.2, max(xs) + 2.0, ly + 1.5, ST.r0 - 0.2, color=CLEAR, group=g)
        for x in xs:
            s.cyl_z(lb, x, ly, PIPE_D, ST.zt + 0.8, ST.r1 + 0.4, op="join")

    def beacon() -> None:
        emit_beacon(s, f"{p}_beacon", BEACON_XY[0], BEACON_XY[1], ST.r1, g)

    return {"caps": _added(s, caps), "light": _added(s, light), "beacon": _added(s, beacon)}


EXPLODE: Dict[str, Vec] = {"base": (0, 0, 0), "battery_frame": (0, 0, 8), "standoffs": (0, 0, 16), "battery": (0, 0, 16), "board": (0, 0, 44),
                           "spacers": (0, 0, 58), "light": (0, 0, 68), "top": (0, 0, 84), "caps": (0, 0, 104), "bolts": (0, 0, 116),
                           "beacon": (0, 0, 116), "wall_front": (0, 40, 12), "wall_back": (0, -40, 12), "end_right": (45, 0, 12),
                           "end_left": (-45, 0, 12)}
PREFIX = {"wood": "remote", "pla": "remote_pla"}


def translate(s: Script, bodies: List[str], d: Vec) -> None:
    if bodies and any(d):
        s.move(bodies, [1, 0, 0, d[0], 0, 1, 0, d[1], 0, 0, 1, d[2]])


def build(s: Script, material: str, explode: bool = False) -> List[str]:
    p = PREFIX[material]
    n0 = len(s.bodies)
    roles = emit_shell(s, p, material)
    roles.update(emit_board(s, p))
    roles.update(emit_caps(s, p))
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
