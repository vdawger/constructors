import importlib.util
import os
from dataclasses import dataclass, replace
from typing import Callable, Dict, List, Tuple

from shapely.geometry import Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

import etch
import g2
import params as P
from body import BEACON, STACK, Shell, emit_beacon
from flats import Flat, emit_flat
from sc import Script, frame_custom, frame_xy, frame_xz, frame_yz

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
L, W, CORNER = 112.0, 58.0, 8.0
WALL, FLOOR, ROOF = 2.0, 2.0, P.PLY_T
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
BOSS_D, SCREW_CLR, PILOT = 7.0, 3.4, 2.5
CBORE_D, CBORE_H = 6.2, 3.0
STANDOFF_AF, SPACER_D, BOLT_D, BOLT_H = 5.5, 6.0, 5.5, 3.0
PIPE_D, PIPE_HOLE = 2.6, 3.0
ENGRAVE = 0.6
BEACON_XY = (0.0, 24.0)
GROUSER_W, GROUSER_H, GROUSER_PITCH = 2.0, 1.2, 4.5
FRAME_W = 4.0

SHELL = "#f2b705"
CHASSIS = STACK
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
        return self.r0 + ROOF

    @property
    def flange0(self) -> float:
        return self.r0 - FLANGE_GAP - FLANGE_T


PRINTED_STACK = Stack(FLOOR + BATT_H + BATT_GAP)
WOOD_STACK = Stack(T + BATT_H + BATT_GAP)


def rrect(hx: float, hy: float, r: float) -> List[Pt]:
    return g2.hull_shape([(sx * (hx - r), sy * (hy - r), r) for sx in (-1, 1) for sy in (-1, 1)])


def cross(cx: float, cy: float, span: float, arm: float) -> List[Pt]:
    a, b = span / 2, arm / 2
    pts = [(a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b)]
    return [(cx + x, cy + y) for x, y in pts]


def cross_rects(cx: float, cy: float, span: float, arm: float) -> List[Tuple[float, float, float, float]]:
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


def front_art(z0: float, z1: float) -> BaseGeometry:
    return etch.chevrons(-40.0, z0, 40.0, z1, 3.0)


def end_art(zc: float) -> BaseGeometry:
    outer = Polygon(g2.hull_shape([(-13.0, zc, 11.0), (13.0, zc, 11.0)]))
    art = [outer.difference(outer.buffer(-2.2))]
    for i in range(9):
        y = -13.0 + i * 3.25
        art += [Polygon(g2.rect_pts(y - 0.8, zc + 10.8, y + 0.8, zc + 12.4)), Polygon(g2.rect_pts(y - 0.8, zc - 12.4, y + 0.8, zc - 10.8))]
    for y, r in ((-13.0, 5.0), (13.0, 5.0), (0.0, 3.5)):
        art.append(ring(y, zc, r, 1.0))
        art.append(etch.bolt_ring(y, zc, r - 1.8, 5, 0.9))
    return unary_union(art)


def _added(s: Script, fn: Callable[[], None]) -> List[str]:
    n0 = len(s.bodies)
    fn()
    return s.bodies[n0:]


def emit_board(s: Script, st: Stack, p: str, floor: float) -> Dict[str, List[str]]:
    g = f"{p}_board"
    zb, zt = st.zb, st.zt

    def board() -> None:
        s.prism(f"{p}_pcb", frame_xy(zb), [rrect(B.w / 2, B.h / 2, B.corner)], [(x, y, 3.2) for x, y in B.holes], t=PCB_T, color=PCB_C, group=g)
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
        s.box(h, -hx, -hy, floor, hx, hy, floor + 1.2, color=CAP_DARK, group=g)
        for sx in (-1, 1):
            s.box(h, sx * hx, -hy, floor + 1.19, sx * (hx - 2.0), hy, floor + BATT_H, op="join")
        for i, y in enumerate((-7.4, 7.4)):
            s.cyl_x(f"{p}_cell_{i}", y, floor + 1.2 + AA_D / 2, AA_D, -AA_L / 2, AA_L / 2, color=CELL, group=g)

    return {"board": _added(s, board), "battery": _added(s, battery)}


def emit_caps(s: Script, st: Stack, p: str) -> Dict[str, List[str]]:
    g = f"{p}_caps"
    dx, dy = DPAD
    body_z0 = st.switch + NUB_GAP + NUB_H

    def caps() -> None:
        d = f"{p}_dpad"
        top = st.r1 + DPAD_PROUD
        s.prism(d, frame_xy(body_z0), [cross(dx, dy, DPAD_SPAN, DPAD_ARM)], t=top - body_z0, color=CAP_DARK, group=g)
        s.join_prism(d, frame_xy(st.flange0), [cross(dx, dy, DPAD_SPAN + 3.0, DPAD_ARM + 3.0)], FLANGE_T)
        for ref in DPAD_REFS:
            x, y = B.parts[ref]
            s.cyl_z(d, x, y, NUB_D, st.switch + NUB_GAP, body_z0 + 0.01, op="join")
        s.cyl_z(d, dx, dy, 4.0, st.zt + 0.6, body_z0 + 0.01, op="join")
        s.cut_prism(d, frame_xy(top - ENGRAVE), [arrow(dx + ux * 8.0, dy + uy * 8.0, 1.8, ux, uy) for ux, uy in ((0, 1), (0, -1), (-1, 0), (1, 0))],
                    t=ENGRAVE + 0.1)
        for ref, up in BIG_REFS:
            x, y = B.parts[ref]
            n = f"{p}_cap_{'up' if up > 0 else 'down'}"
            s.cyl_z(n, x, y, BIG[0], st.switch + NUB_GAP, st.r1 + PROUD, color=BEACON, group=g)
            s.cyl_z(n, x, y, BIG[1], st.flange0, st.flange0 + FLANGE_T, op="join")
            s.cut_prism(n, frame_xy(st.r1 + PROUD - ENGRAVE), [arrow(x, y, 2.6, 0, up)], t=ENGRAVE + 0.1)
        for ref, name in SMALL_REFS:
            x, y = B.parts[ref]
            n = f"{p}_cap_{name}"
            s.cyl_z(n, x, y, SMALL[0], st.switch + NUB_GAP, st.r1 + PROUD, color=CAP_GREY, group=g)
            s.cyl_z(n, x, y, SMALL[1], st.flange0, st.flange0 + FLANGE_T, op="join")
        x, y = B.parts["SW1"]
        k = f"{p}_knob"
        sock0 = st.zt + SLIDE_BODY[2] + 1.5
        a, fx, fy = KNOB_STEM / 2, KNOB_FLANGE[0] / 2, KNOB_FLANGE[1] / 2
        s.box(k, x - 2.5, y - 2.5, sock0, x + 2.5, y + 2.5, st.flange0 + 0.01, color=CAP_DARK, group=g)
        s.box(k, x - fx, y - fy, st.flange0, x + fx, y + fy, st.flange0 + FLANGE_T, op="join")
        s.box(k, x - a, y - a, st.flange0 + FLANGE_T - 0.01, x + a, y + a, st.r1 + PROUD, op="join")
        s.box(k, x - SLIDE_ACT / 2 - 0.1, y - SLIDE_ACT / 2 - 0.1, sock0 - 0.1, x + SLIDE_ACT / 2 + 0.1, y + SLIDE_ACT / 2 + 0.1,
              st.zt + SLIDE_TOP + 0.2, op="cut")

    def light() -> None:
        lb = f"{p}_light_bar"
        xs = [B.parts[r][0] for r in LED_REFS]
        ly = B.parts["D1"][1]
        s.box(lb, min(xs) - 2.0, ly - 1.5, st.r0 - 1.2, max(xs) + 2.0, ly + 1.5, st.r0 - 0.2, color=CLEAR, group=g)
        for x in xs:
            s.cyl_z(lb, x, ly, PIPE_D, st.zt + 0.8, st.r1 + 0.4, op="join")

    def beacon() -> None:
        emit_beacon(s, f"{p}_beacon", BEACON_XY[0], BEACON_XY[1], st.r1, g)

    return {"caps": _added(s, caps), "light": _added(s, light), "beacon": _added(s, beacon)}


def top_openings(st: Stack) -> Tuple[List[List[Pt]], List[Tuple[float, float, float]]]:
    sx, sy = B.parts["SW1"]
    hx = (KNOB_STEM + SLIDE_TRAVEL) / 2 + CAP_CLR
    hy = KNOB_STEM / 2 + CAP_CLR
    loops = [cross(*DPAD, DPAD_SPAN + 2 * CAP_CLR, DPAD_ARM + 2 * CAP_CLR), g2.rect_pts(sx - hx, sy - hy, sx + hx, sy + hy)]
    circles = [(*B.parts[r], BIG[0] + 2 * CAP_CLR) for r, _ in BIG_REFS] + [(*B.parts[r], SMALL[0] + 2 * CAP_CLR) for r, _ in SMALL_REFS]
    circles += [(*B.parts[r], PIPE_HOLE) for r in LED_REFS] + [(*BEACON_XY, P.V05_BODY_PEG_HOLE)]
    return loops, circles


def emit_printed_shell(s: Script, p: str) -> Dict[str, List[str]]:
    st = PRINTED_STACK
    g = f"{p}_shell"
    outer = rrect(L / 2, W / 2, CORNER)
    inner = rrect(L / 2 - WALL, W / 2 - WALL, CORNER - WALL)

    def base() -> None:
        b = f"{p}_base"
        s.prism(b, frame_xy(0.0), [outer], t=st.zb, color=CHASSIS, group=g)
        s.cut_prism(b, frame_xy(FLOOR), [inner], t=st.zb)
        for x, y in B.holes:
            s.cyl_z(b, x, y, BOSS_D, FLOOR - 0.01, st.zb, op="join")
            s.cyl_z(b, x, y, SCREW_CLR, -0.1, st.zb + 0.1, op="cut")
            s.cyl_z(b, x, y, CBORE_D, -0.1, CBORE_H, op="cut")
        cx, cy = BATT_L / 2 + 0.5, BATT_W / 2 + 0.5
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * cx, sy * cy
                s.box(b, x - sx * 6.0, y, FLOOR - 0.01, x + sx * 1.5, y + sy * 1.5, FLOOR + 8.0, op="join")
                s.box(b, x, y - sy * 6.0, FLOOR - 0.01, x + sx * 1.5, y + sy * 1.5, FLOOR + 8.0, op="join")
        n = int(2 * (W / 2 - CORNER - GROUSER_W) // GROUSER_PITCH)
        for sx in (-1, 1):
            for i in range(n + 1):
                y = (i - n / 2) * GROUSER_PITCH
                s.box(b, sx * (L / 2 - 0.01), y - GROUSER_W / 2, 1.0, sx * (L / 2 + GROUSER_H), y + GROUSER_W / 2, st.zb - 1.0, op="join")
            for x in (38.0, 42.5, 47.0):
                for sy in (-1, 1):
                    s.box(b, sx * x - GROUSER_W / 2, sy * (W / 2 - 0.01), 1.0, sx * x + GROUSER_W / 2, sy * (W / 2 + GROUSER_H), st.zb - 1.0, op="join")
        s.cut_prism(b, frame_xy(-0.01), etch.loops(etch.text("CONSTRUCTORS", 0.0, 0.0, 6.0, mirror=True)), t=ENGRAVE)

    def lid() -> None:
        lid = f"{p}_lid"
        s.prism(lid, frame_xy(st.zb), [outer], t=st.r1 - st.zb, color=SHELL, group=g)
        s.cut_prism(lid, frame_xy(st.zb - 0.1), [inner], t=st.r0 - st.zb + 0.1)
        for x, y in B.holes:
            s.cyl_z(lid, x, y, BOSS_D, st.zt, st.r0 + 0.01, op="join")
            s.cyl_z(lid, x, y, PILOT, st.zt - 0.1, st.r0 - 0.5, op="cut")
        loops, circles = top_openings(st)
        s.cut_prism(lid, frame_xy(st.r0 - 0.5), loops, circles, t=ROOF + 1.0)
        s.cut_prism(lid, frame_xy(st.r1 - ENGRAVE), etch.loops(top_art()), t=ENGRAVE + 0.1)
        zm = 0.5 * (st.zb + st.r1)
        s.cut_prism(lid, frame_custom((0.0, W / 2 - ENGRAVE, 0.0), (-1, 0, 0), (0, 0, 1)), etch.loops(front_art(st.zb + 2.0, st.r1 - 2.0)), t=ENGRAVE + 0.1)
        s.cut_prism(lid, frame_custom((0.0, -W / 2 + ENGRAVE, 0.0), (1, 0, 0), (0, 0, 1)), etch.loops(etch.text("SITE CONTROL", 0.0, zm, 5.0)),
                    t=ENGRAVE + 0.1)
        for x, y in B.holes:
            s.join_prism(lid, frame_xy(st.r1 - 0.01), [g2.hexagon(x, y, 6.0)], 1.0)

    return {"base": _added(s, base), "lid": _added(s, lid)}


def wood_shell() -> Shell:
    return Shell("remote", "RC", "remote", -L / 2, L / 2, W / 2, T, WOOD_STACK.r1, roof_ov=1.0)


def wood_flats() -> Dict[str, Flat]:
    st = WOOD_STACK
    sh = wood_shell()
    parts = sh.flats()
    side = parts["side"]
    zc = 0.5 * (sh.z0 + sh.wall_top)
    front = replace(side, name="remote_wall_front", label="RC-FRONT", qty=1, etch=[front_art(zc - 10.0, zc + 10.0)], etch_text=[], etch_faces=("near",))
    back = replace(side, name="remote_wall_back", label="RC-BACK", qty=1, etch=[], etch_text=[("SITE CONTROL", 0.0, zc, 6.0)], etch_faces=("far",))
    right = replace(parts["front"], name="remote_end_right", label="RC-R", etch=[end_art(zc)])
    left = replace(parts["rear"], name="remote_end_left", label="RC-L", etch=[end_art(zc)])
    top = replace(parts["roof"], name="remote_top", label="RC-TOP", cut_rects=list(parts["roof"].cut_rects), etch=[top_art()])
    sx, sy = B.parts["SW1"]
    hx = (KNOB_STEM + SLIDE_TRAVEL) / 2 + CAP_CLR
    hy = KNOB_STEM / 2 + CAP_CLR
    top.cut_rects += cross_rects(*DPAD, DPAD_SPAN + 2 * CAP_CLR, DPAD_ARM + 2 * CAP_CLR) + [(sx - hx, sy - hy, sx + hx, sy + hy)]
    _, circles = top_openings(st)
    top.holes = circles + [(x, y, SCREW_CLR) for x, y in B.holes]
    base = Flat("remote_base", "RC-BASE", kit="remote", add_rects=[(-L / 2 - 1.0, -W / 2 - 1.0, L / 2 + 1.0, W / 2 + 1.0)], cut_rects=sh.base_slots(),
                holes=[(x, y, SCREW_CLR) for x, y in B.holes], etch_text=[("CONSTRUCTORS", 0.0, 0.0, 6.0)], etch_faces=("near",))
    hx, hy = BATT_L / 2 + 0.5, BATT_W / 2 + 0.5
    frame = Flat("remote_battery_frame", "RC-BATT", kit="remote", add_rects=[(-hx - FRAME_W, -hy - FRAME_W, hx + FRAME_W, hy + FRAME_W)],
                 cut_rects=[(-hx, -hy, hx, hy), (-4.0, -hy - FRAME_W - 0.1, 4.0, -hy + 0.1)])
    return {"base": base, "battery_frame": frame, "front": front, "back": back, "right": right, "left": left, "top": top}


def flats() -> List[Flat]:
    return list(wood_flats().values())


def emit_wood_shell(s: Script, p: str) -> Dict[str, List[str]]:
    st = WOOD_STACK
    g = f"{p}_shell"
    f = wood_flats()
    out: Dict[str, List[str]] = {}
    out["base"] = _added(s, lambda: emit_flat(s, f["base"], frame_xy(0.0), f"{p}_base", T, WOOD_DARK, g))
    out["battery_frame"] = _added(s, lambda: emit_flat(s, f["battery_frame"], frame_xy(T), f"{p}_battery_frame", T, WOOD, g))
    out["wall_front"] = _added(s, lambda: emit_flat(s, f["front"], frame_xz(W / 2 - T, T), f"{p}_wall_front", T, WOOD, g))
    out["wall_back"] = _added(s, lambda: emit_flat(s, f["back"], frame_xz(-W / 2, T), f"{p}_wall_back", T, WOOD, g))
    out["end_right"] = _added(s, lambda: emit_flat(s, f["right"], frame_yz(L / 2 - T), f"{p}_end_right", T, WOOD, g))
    out["end_left"] = _added(s, lambda: emit_flat(s, f["left"], frame_yz(-L / 2), f"{p}_end_left", T, WOOD, g))
    out["top"] = _added(s, lambda: emit_flat(s, f["top"], frame_xy(st.r0), f"{p}_top", T, WOOD_DARK, g))

    def standoffs() -> None:
        for i, (x, y) in enumerate(B.holes):
            s.prism(f"{p}_standoff_{i}", frame_xy(T), [g2.hexagon(x, y, STANDOFF_AF)], [(x, y, PILOT)], t=st.zb - T, color=PRINTED, group=g)

    def spacers() -> None:
        for i, (x, y) in enumerate(B.holes):
            n = f"{p}_spacer_{i}"
            s.cyl_z(n, x, y, SPACER_D, st.zt, st.r0, color=PRINTED, group=g)
            s.cyl_z(n, x, y, SCREW_CLR, st.zt - 0.1, st.r0 + 0.1, op="cut")

    def bolts() -> None:
        for i, (x, y) in enumerate(B.holes):
            n = f"{p}_bolt_{i}"
            s.cyl_z(n, x, y, BOLT_D, st.r1, st.r1 + BOLT_H, color=STEEL, group=g)
            s.cut_prism(n, frame_xy(st.r1 + BOLT_H - 1.5), [g2.hexagon(x, y, 2.5)], t=1.6)

    out["standoffs"] = _added(s, standoffs)
    out["spacers"] = _added(s, spacers)
    out["bolts"] = _added(s, bolts)
    return out


PRINTED_EXPLODE: Dict[str, Vec] = {"base": (0, 0, 0), "battery": (0, 0, 24), "board": (0, 0, 48), "light": (0, 0, 64), "lid": (0, 0, 80),
                                   "caps": (0, 0, 104), "beacon": (0, 0, 112)}
WOOD_EXPLODE: Dict[str, Vec] = {"base": (0, 0, 0), "battery_frame": (0, 0, 8), "standoffs": (0, 0, 16), "battery": (0, 0, 16), "board": (0, 0, 44),
                                "spacers": (0, 0, 58), "light": (0, 0, 68), "top": (0, 0, 84), "caps": (0, 0, 104), "bolts": (0, 0, 116),
                                "beacon": (0, 0, 116), "wall_front": (0, 40, 12), "wall_back": (0, -40, 12), "end_right": (45, 0, 12),
                                "end_left": (-45, 0, 12)}


def translate(s: Script, bodies: List[str], d: Vec) -> None:
    if bodies and any(d):
        s.move(bodies, [1, 0, 0, d[0], 0, 1, 0, d[1], 0, 0, 1, d[2]])


def build(s: Script, route: str, p: str, explode: bool = False) -> List[str]:
    n0 = len(s.bodies)
    if route == "printed":
        st, floor = PRINTED_STACK, FLOOR
        roles = emit_printed_shell(s, p)
        table = PRINTED_EXPLODE
    elif route == "wood":
        st, floor = WOOD_STACK, T
        roles = emit_wood_shell(s, p)
        table = WOOD_EXPLODE
    else:
        raise ValueError(f"unknown remote route {route}")
    roles.update(emit_board(s, st, p, floor))
    roles.update(emit_caps(s, st, p))
    if explode:
        for role, bodies in roles.items():
            translate(s, bodies, table[role])
    return s.bodies[n0:]


def remote_script(route: str, explode: bool = False) -> Script:
    s = Script()
    build(s, route, "remote" if route == "printed" else "remote_wood", explode)
    s.finish()
    return s


def pair_script() -> Script:
    s = Script()
    translate(s, build(s, "printed", "remote"), (-70.0, 0.0, 0.0))
    translate(s, build(s, "wood", "remote_wood"), (70.0, 0.0, 0.0))
    s.finish()
    return s


def add_to_site(s: Script, at: Dict[str, Vec]) -> None:
    new: List[str] = []
    for route, d in at.items():
        bodies = build(s, route, "remote" if route == "printed" else "remote_wood")
        translate(s, bodies, d)
        new += bodies
    s.finish(new)
