import math
from typing import Callable, List, Optional, Tuple

import g2
import hw
import kin
import params as P
from flats import Flat, emit_flat
from sc import Script, frame_xy, frame_xz, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
TAB = P.TAB_LEN
HW = P.BODY_HALF_W
WY = P.V05_WALL_Y0
EX0, EX1 = P.END_X0, P.END_X1
AX = P.AXLE_Z
MZ = P.V05_MOTOR_AXIS_Z
Z0 = P.V05_WALL_Z0
PZ0, PZ1 = P.V05_PCB_Z0, P.V05_PCB_Z1
DZ0, DZ1 = P.V05_DECK_Z0, P.V05_DECK_Z1
PTO_X, PTO_Z = P.V05_PTO_X, P.V05_PTO_Z
AUX_Y = P.V05_AUX_Y
WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
PRINTED = "#2f7fc1"
ACCENT = "#f2b705"
TPU = "#2b2b2b"
STEEL = "#9aa1ab"
MOTOR = "#c0392b"
PCB = "#1e7a3c"
IC = "#222831"
CELL = "#39424e"
CLEAR = "#d8eef7"
LED_G = "#29c45a"
LED_A = "#ffb000"
OUT = 2.0
UI_FACE_X = -EX0 + 3.0
PEG_D = 1.5
PEG_HOLE = 1.8
X_REAR, X_FRONT = P.V05_X_REAR, P.V05_X_FRONT
MOTOR_X = X_REAR + P.V05_DRIVE_CD
Rect = Tuple[float, float, float, float]
Pt2 = Tuple[float, float]
Frame2 = Callable[[float, float], Tuple[dict, float]]
Path2 = Callable[[float], Tuple[Pt2, Pt2, Pt2]]


def ys(side: int, a: float, b: float):
    return (side * a, side * b) if side > 0 else (side * b, side * a)


def tag_of(side: int) -> str:
    return "left" if side > 0 else "right"


def cell_x() -> Tuple[float, ...]:
    return P.V05_CELL_X


def hatch_screws() -> List[Tuple[float, float]]:
    x = 0.5 * sum(P.V05_HATCH_TONGUE_X)
    return [(x, P.V05_HATCH_SCREW_Y), (x, -P.V05_HATCH_SCREW_Y)]


def hatch_rects(c: float) -> List[Rect]:
    x0, x1 = P.V05_HATCH_X
    hy = P.V05_HATCH_HALF_Y
    tx0, tx1 = P.V05_HATCH_TONGUE_X
    ty = P.V05_HATCH_TONGUE_Y1
    out = [(x0 + c, -hy + c, x1 - c, hy - c)]
    for s in (1, -1):
        a, b = sorted((s * (hy - 1.0), s * (ty - c)))
        out.append((tx0 + c, a, tx1 - c, b))
    return out


def nut_block_x(end: int) -> Tuple[float, float]:
    t = P.V05_NUT_BLOCK_T
    return (EX0 - t, EX0) if end > 0 else (-EX0, -EX0 + t)


def block_pegs() -> List[Tuple[float, float]]:
    out = []
    for pos, x in (("rear", X_REAR), ("front", X_FRONT)):
        hx = P.V05_AXLE_BLOCK_HALF_X[pos]
        for side in (1, -1):
            yc = side * 0.5 * sum(P.V05_AXLE_BLOCK_Y[pos])
            out += [(x - hx + 1.5, yc), (x + hx - 1.5, yc)]
    for x0, x1 in P.V05_PTO_BLOCK_X:
        out += [(0.5 * (x0 + x1), 3.2), (0.5 * (x0 + x1), -3.2)]
    for side in (1, -1):
        xm = MOTOR_X
        yc = 0.5 * sum(P.V05_MOTOR_CLIP_Y[side])
        out += [(xm - 6.05 - P.V05_CLIP_LEG / 2, yc), (xm + 6.05 + P.V05_CLIP_LEG / 2, yc)]
    xc = 0.5 * sum(P.V05_AUX_CLIP_X)
    out += [(xc, AUX_Y - 6.05 - P.V05_CLIP_LEG / 2), (xc, AUX_Y + 6.05 + P.V05_CLIP_LEG / 2)]
    tx0, tx1 = P.V05_HATCH_TONGUE_X
    for s in (1, -1):
        yc = s * 0.5 * (P.V05_HATCH_POST_Y0 + P.V05_HATCH_TONGUE_Y1)
        out += [(tx0 + 1.5, yc), (tx1 - 1.5, yc)]
    return out


def tall_parts() -> List[Tuple[Rect, float]]:
    out: List[Tuple[Rect, float]] = []
    clip_top = MZ + 5.0 + P.V05_CLIP_TOP
    for side in (1, -1):
        xm = MOTOR_X
        f = P.V05_DRIVE_MOTOR_FACE_Y
        y0, y1 = ys(side, f - P.N20_GB - P.N20_CAN, f)
        out.append(((xm - 6.0, y0, xm + 6.0, y1), MZ + 5.0))
        y0, y1 = P.V05_MOTOR_CLIP_Y[side]
        out.append(((xm - 8.0, y0, xm + 8.0, y1), clip_top))
        y0, y1 = ys(side, *P.V05_DRIVE_PINION_Y)
        out.append(((xm - 6.0, y0, xm + 6.0, y1), MZ + 6.0))
        y0, y1 = ys(side, *P.V05_DRIVE_GEAR_Y)
        out.append(((X_REAR - 9.0, y0, X_REAR + 9.0, y1), AX + 9.0))
        for pos, x in (("rear", X_REAR), ("front", X_FRONT)):
            hx = P.V05_AXLE_BLOCK_HALF_X[pos]
            y0, y1 = ys(side, *P.V05_AXLE_BLOCK_Y[pos])
            out.append(((x - hx, y0, x + hx, y1), P.V05_AXLE_BLOCK_Z1))
    fx = P.V05_AUX_FACE_X
    out.append(((fx - P.N20_GB - P.N20_CAN, AUX_Y - 6.0, fx, AUX_Y + 6.0), MZ + 5.0))
    out.append(((P.V05_AUX_CLIP_X[0], AUX_Y - 8.0, P.V05_AUX_CLIP_X[1], AUX_Y + 8.0), clip_top))
    out.append(((PTO_X - 2.5, AUX_Y - 6.0, PTO_X + 2.5, AUX_Y + 6.0), MZ + 6.0))
    hy = P.V05_PTO_BLOCK_HALF_Y
    out += [((x0, -hy, x1, hy), P.V05_PTO_BLOCK_Z1) for x0, x1 in P.V05_PTO_BLOCK_X]
    rg = P.V05_PTO_TEETH / 2 + 1.0
    out.append(((PTO_X - 2.0, -rg, PTO_X + 2.0, rg), PTO_Z + rg))
    r = P.V05_CELL_D / 2
    for cx in cell_x():
        out.append(((cx - r, -P.V05_CELL_L / 2, cx + r, P.V05_CELL_L / 2), P.V05_CELL_Z + r))
        out.append(((cx - P.V05_CELL_CLIP_HALF_X, -P.V05_CELL_CLIP_Y1, cx + P.V05_CELL_CLIP_HALF_X, P.V05_CELL_CLIP_Y1), P.V05_CELL_CLIP_Z1))
    tx0, tx1 = P.V05_HATCH_TONGUE_X
    for s in (1, -1):
        a, b = sorted((s * P.V05_HATCH_POST_Y0, s * P.V05_HATCH_TONGUE_Y1))
        out.append(((tx0, a, tx1, b), DZ0))
    for end in (1, -1):
        x0, x1 = nut_block_x(end)
        for s in (1, -1):
            yc = s * P.V05_END_SCREW_Y
            out.append(((x0, yc - P.V05_NUT_BLOCK_HALF_Y, x1, yc + P.V05_NUT_BLOCK_HALF_Y), P.V05_NUT_BLOCK_Z[1]))
    for sx in (1, -1):
        for sy in (1, -1):
            a, b = sorted((sx * EX0, sx * (EX0 - P.CORNER_BLOCK)))
            c, d = sorted((sy * WY, sy * (WY - P.CORNER_BLOCK)))
            out.append(((a, c, b, d), DZ0))
    return out


def tall_rects() -> List[Rect]:
    limit = DZ0 - P.V05_PIN_PROTRUDE - P.V05_PIN_MARGIN
    return [rc for rc, top in tall_parts() if top > limit]


def pcb() -> Flat:
    f = Flat("pcb", "PCB", kit="pcb")
    c = P.V05_PCB_CLR
    f.add_rects.append((-EX0 + c, -WY + c, EX0 - c, WY - c))
    for x in P.V05_PCB_SIDE_TABS_X:
        f.add_rects.append((x - TAB / 2, -HW, x + TAB / 2, HW))
    for end, yl in P.V05_PCB_END_TABS_Y.items():
        a, b = sorted((end * (EX0 - 1.0), end * EX1))
        f.add_rects += [(a, y - TAB / 2, b, y + TAB / 2) for y in yl]
    for side, (a, b) in P.V05_PCB_NOTCH.items():
        y0, y1 = ys(side, P.V05_PCB_NOTCH_Y0, WY + 1.0)
        f.cut_rects.append((a, y0, b, y1))
    f.cut_rects.append((-EX0 - 1.0, P.V05_UI_POWER_LED_Y - 2.0, UI_FACE_X, P.V05_UI_SWITCH_Y + 4.0))
    f.cut_rects.append((PTO_X - 3.0, AUX_Y - 6.5, PTO_X + 3.0, 4.0))
    f.holes += [(x, y, PEG_HOLE) for x, y in block_pegs()]
    return f


def deck_slots() -> List[Rect]:
    slots = []
    for s in (1, -1):
        a, b = sorted((s * (WY - C / 2), s * (HW + OUT)))
        slots += [(x - (TAB + C) / 2, a, x + (TAB + C) / 2, b) for x in P.V05_SIDE_DECK_TABS_X]
    for sx in (1, -1):
        a, b = sorted((sx * (EX0 - C / 2), sx * (EX1 + OUT)))
        slots += [(a, y - (TAB + C) / 2, b, y + (TAB + C) / 2) for y in P.V05_END_DECK_TABS_Y]
    gx, gy = P.V05_PTO_DECK_SLOT
    slots.append((PTO_X - gx, -gy, PTO_X + gx, gy))
    return slots


def lego_holes() -> List[Tuple[float, float]]:
    slots = deck_slots() + hatch_rects(0.0)
    screws = [(x, y, P.HOLE_M3) for x, y in P.DECK_SCREWS]
    tall = tall_rects()
    r = P.TECHNIC_HOLE_PLY / 2 + 1.0
    rp = P.TECHNIC_HOLE_PLY / 2 + P.V05_PIN_MARGIN

    def dist(gx, gy, rc):
        a, b, c, d = rc
        return math.hypot(max(a - gx, 0, gx - c), max(b - gy, 0, gy - d))
    out = []
    for gx in P.DECK_GRID_X:
        for gy in P.DECK_GRID_Y:
            if any(dist(gx, gy, rc) < r for rc in slots):
                continue
            if any(math.hypot(gx - x, gy - y) < r + d / 2 for x, y, d in screws):
                continue
            if any(dist(gx, gy, rc) < rp for rc in tall):
                continue
            out.append((gx, gy))
    return out


def deck() -> Flat:
    f = Flat("deck", "DECK", kit="skateboard")
    f.add_rects.append((-EX1, -HW, EX1, HW))
    f.cut_rects += deck_slots()
    f.cut_rects += hatch_rects(0.0)
    f.holes += [(x, y, P.HOLE_M3) for x, y in P.DECK_SCREWS]
    f.holes += [(x, y, P.TECHNIC_HOLE_PLY) for x, y in lego_holes()]
    return f


def hatch() -> Flat:
    f = Flat("battery_hatch", "HATCH", kit="skateboard")
    f.add_rects += hatch_rects(0.2)
    f.holes += [(x, y, P.HOLE_M3) for x, y in hatch_screws()]
    return f


def side_wall(side: int) -> Flat:
    f = Flat(f"side_wall_{tag_of(side)}", "SW-" + ("L" if side > 0 else "R"), kit="skateboard")
    f.add_rects.append((-EX0, Z0, EX0, DZ0))
    f.add_rects += [(x - TAB / 2, DZ0 - 1.0, x + TAB / 2, DZ1) for x in P.V05_SIDE_DECK_TABS_X]
    z0, z1 = P.V05_SIDE_END_TAB_Z
    f.add_rects += [(EX0 - 1.0, z0, EX1, z1), (-EX1, z0, -EX0 + 1.0, z1)]
    f.cut_rects += [(x - (TAB + C) / 2, PZ0 - C / 2, x + (TAB + C) / 2, PZ1 + C / 2) for x in P.V05_PCB_SIDE_TABS_X]
    f.holes += [(X_REAR, AX, P.V05_WALL_AXLE_HOLE), (X_FRONT, AX, P.V05_WALL_AXLE_HOLE), (P.TENS_PIVOT[0], P.TENS_PIVOT[1], P.HOLE_M3),
                (MOTOR_X, MZ, P.V05_SHAFT_HOLE_D)]
    return f


def end_wall(end: int) -> Flat:
    f = Flat(f"end_wall_{'front' if end > 0 else 'rear'}", "END-F" if end > 0 else "END-R", kit="skateboard")
    f.add_rects.append((-HW, Z0, HW, DZ0))
    f.add_rects += [(y - TAB / 2, DZ0 - 1.0, y + TAB / 2, DZ1) for y in P.V05_END_DECK_TABS_Y]
    z0, z1 = P.V05_SIDE_END_TAB_Z
    for s in (1, -1):
        a, b = sorted((s * (WY - C / 2), s * (HW + OUT)))
        f.cut_rects.append((a, z0 - C / 2, b, z1 + C / 2))
    f.cut_rects += [(y - (TAB + C) / 2, PZ0 - C / 2, y + (TAB + C) / 2, PZ1 + C / 2) for y in P.V05_PCB_END_TABS_Y[end]]
    f.holes += [(s * P.V05_END_SCREW_Y, P.V05_END_SCREW_Z, P.HOLE_M3) for s in (1, -1)]
    if end < 0:
        f.holes += [(y, P.V05_UI_LED_Z, P.UI_LED_HOLE) for y in (P.V05_UI_POWER_LED_Y,) + P.V05_UI_CH_LED_Y]
        f.holes.append((P.V05_UI_BUTTON_Y, P.V05_UI_ACT_Z, P.UI_BUTTON_HOLE))
        hy = P.V05_HITCH_HALF_Y
        f.add_rects.append((-hy, P.V05_HITCH_Z[0], hy, Z0 + 1.0))
        f.holes += [(sy * P.V05_HITCH_BOLT_Y, P.V05_HITCH_BOLT_Z, P.HOLE_M3) for sy in (1, -1)]
        sw, sh = P.UI_SWITCH_SLOT
        r = sh / 2
        y = P.V05_UI_SWITCH_Y
        f.cut_hulls.append(([(y - (sw / 2 - r), P.V05_UI_ACT_Z, r), (y + (sw / 2 - r), P.V05_UI_ACT_Z, r)], ()))
    return f


def wood_wheel_flats() -> List[Flat]:
    bore = g2.hexagon(0.0, 0.0, P.V05_HEX_BORE)
    core = Flat("wood_wheel_core", "WH-CORE", qty=4 * (P.V05_WOOD_WHEEL_DISCS - 2), kit="wood_wheels")
    core.add_hulls.append(([(0.0, 0.0, P.V05_RIM_D / 2)], ()))
    core.cut_polys.append(bore)
    flange = Flat("wood_wheel_flange", "WH-FLANGE", qty=8, kit="wood_wheels")
    flange.add_hulls.append(([(0.0, 0.0, P.V05_WOOD_WHEEL_FLANGE_D / 2)], ()))
    flange.cut_polys.append(bore)
    return [core, flange]


def flats() -> List[Flat]:
    return [deck(), side_wall(1), side_wall(-1), end_wall(1), end_wall(-1), hatch()]


def place_frames():
    return {
        "deck": frame_xy(DZ0),
        "side_wall_left": frame_xz(WY, T),
        "side_wall_right": frame_xz(-HW, T),
        "end_wall_front": frame_yz(EX0),
        "end_wall_rear": frame_yz(-EX1),
        "battery_hatch": frame_xy(DZ0),
        "pcb": frame_xy(PZ0),
    }


def emit_wood(s: Script) -> None:
    frames = place_frames()
    for f in flats():
        color = WOOD_DARK if f.name in ("deck", "battery_hatch") else WOOD
        group = "hatch" if f.name == "battery_hatch" else None
        emit_flat(s, f, frames[f.name], f.name, T, color, group)
    emit_flat(s, pcb(), frames["pcb"], "pcb", P.V05_PCB_T, PCB, None)


def hexx(s: Script, body: str, y: float, z: float, af: float, x0: float, x1: float) -> None:
    s.cut_prism(body, {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(y, z, af)], t=x1 - x0)


def cross_x(s: Script, body: str, y: float, z: float, x0: float, x1: float) -> None:
    for a, b, c, d in g2.lego_cross_rects():
        s.cut_prism(body, {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.rect_pts(y + a, z + b, y + c, z + d)], t=x1 - x0)


def axle_x(s: Script, body: str, y: float, z: float, x0: float, x1: float, color: str, group: str) -> None:
    loops = [g2.rect_pts(y + a, z + b, y + c, z + d) for a, b, c, d in g2.lego_cross_rects(4.75, 1.75)]
    fr = {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}
    s.prism(body, fr, [loops[0]], t=x1 - x0, color=color, group=group)
    s.join_prism(body, fr, [loops[1]], t=x1 - x0)


def gear_xz(s: Script, body: str, teeth: int, x: float, z: float, y0: float, y1: float, rot: float, color: str, group: str) -> None:
    prof = [g2.rot(p, (0, 0), rot) for p in g2.involute_gear(P.G_MOD, teeth, 0.0)]
    prof = [(px + x, pz + z) for px, pz in prof]
    s.prism(body, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [prof], t=y1 - y0, color=color, group=group)


def gear_yz(s: Script, body: str, teeth: int, y: float, z: float, x0: float, x1: float, rot: float, color: str, group: str) -> None:
    prof = [g2.rot(p, (0, 0), rot) for p in g2.involute_gear(P.G_MOD, teeth, 0.0)]
    prof = [(py + y, pz + z) for py, pz in prof]
    s.prism(body, {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [prof], t=x1 - x0, color=color, group=group)


def hex_y(s: Script, body: str, x: float, z: float, af: float, y0: float, y1: float, op: str = "cut", color=None, group=None) -> None:
    fr = {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}
    if op == "cut":
        s.cut_prism(body, fr, [g2.hexagon(x, z, af)], t=y1 - y0)
    elif op == "join":
        s.join_prism(body, fr, [g2.hexagon(x, z, af)], t=y1 - y0)
    else:
        s.prism(body, fr, [g2.hexagon(x, z, af)], t=y1 - y0, color=color, group=group)


def axle_y(s: Script, body: str, side: int, pos: str, x: float, group: str, end_y: float, lego_end: bool = False) -> None:
    js = sorted(P.V05_AXLE_JOURNALS[pos])
    ay0, ay1 = js[0][0], end_y
    edges = [ay0] + [v for j in js for v in j[:2]] + [ay1]
    hexes = [(edges[i], edges[i + 1]) for i in range(0, len(edges) - 1, 2) if edges[i + 1] - edges[i] > 1e-6]
    for i, (j0, j1, d) in enumerate(js):
        y0, y1 = ys(side, j0, j1)
        if i == 0:
            s.cyl_y(body, x, AX, d, y0, y1, color=PRINTED, group=group)
        else:
            s.cyl_y(body, x, AX, d, y0, y1, op="join")
    if lego_end:
        h0, h1 = hexes.pop()
        hexes.append((h0, P.WHEEL_Y0))
        y0, y1 = ys(side, P.WHEEL_Y0 - 0.01, h1)
        for a, b, c, d in g2.lego_cross_rects(4.75, 1.75):
            s.join_prism(body, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.rect_pts(x + a, AX + b, x + c, AX + d)], t=y1 - y0)
    for h0, h1 in hexes:
        y0, y1 = ys(side, h0 - 0.01, h1 + 0.01)
        hex_y(s, body, x, AX, P.V05_AXLE_AF, y0, y1, op="join")


def block_bore(pos: str) -> float:
    y0, y1 = P.V05_AXLE_BLOCK_Y[pos]
    j = max(P.V05_AXLE_JOURNALS[pos], key=lambda j: min(j[1], y1) - max(j[0], y0))
    return j[2] + P.V05_JOURNAL_CLR


def pegs(s: Script, body: str, pts) -> None:
    for x, y in pts:
        s.cyl_z(body, x, y, PEG_D, PZ0 + 0.2, PZ1 + 0.01, op="join")


def emit_belt_wheels(s: Script, side: int) -> None:
    tag = tag_of(side)
    g = "belt_" + tag
    b = f"tensioner_arm_{tag}"
    px, pz = P.TENS_PIVOT
    bx, bz = P.TENS_BRG
    ty0, ty1 = P.TENS_ARM_Y
    arm = g2.hull_shape([(px, pz, 3.5), (bx, bz, 3.5)])
    fy = side * ty1 if side > 0 else side * ty0
    s.prism(b, {"origin": [0, fy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [arm], t=ty1 - ty0, color=PRINTED, group=g)
    s.cyl_y(b, bx, bz, 5.0, side * (ty1 - 0.01), side * P.BRG_Y[0], op="join")
    s.cyl_y(b, px, pz, P.HOLE_M3, side * (ty0 - 0.1), side * (ty1 + 0.1), op="cut")
    s.cyl_y(b, bx, bz, P.HOLE_M3, side * (ty0 - 0.1), side * (P.BRG_Y[0] + 0.1), op="cut")
    for x, pos in ((X_REAR, "rear"), (X_FRONT, "front")):
        b = f"pulley_{pos}_{tag}"
        s.cyl_y(b, x, AX, P.V05_PUL_HUB_D, side * P.PUL_HUB[0], side * P.PUL_HUB[1], color=ACCENT, group=g)
        s.cyl_y(b, x, AX, P.PUL_FL_D, side * P.PUL_FL0[0], side * P.PUL_FL0[1], op="join")
        s.cyl_y(b, x, AX, P.GT2_OD, side * (P.PUL_TEETH[0] - 0.01), side * (P.PUL_TEETH[1] + 0.01), op="join")
        s.cyl_y(b, x, AX, P.PUL_FL_D, side * P.PUL_FL1[0], side * P.PUL_FL1[1], op="join")
        ro = P.GT2_OD / 2
        rc = ro - 0.75 + 0.6
        grooves = [g2.circle_pts(x + rc * math.cos(2 * math.pi * k / P.GT2_T), AX + rc * math.sin(2 * math.pi * k / P.GT2_T), 0.6, 30.0) for k in range(P.GT2_T)]
        fy2 = side * P.PUL_TEETH[1] if side > 0 else side * P.PUL_TEETH[0]
        s.cut_prism(b, {"origin": [0, fy2, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, grooves, t=P.PUL_TEETH[1] - P.PUL_TEETH[0])
        y0, y1 = ys(side, P.PUL_HUB[0] - 0.1, P.PUL_FL1[1] + 0.1)
        hex_y(s, b, x, AX, P.V05_HEX_BORE, y0, y1)
        axle_y(s, f"axle_{pos}_{tag}", side, pos, x, g, P.V05_WHEEL_AXLE_Y1)
    b = f"belt_{tag}"
    outer = g2.hull_shape([(X_REAR, AX, P.BELT_OUT_R), (X_FRONT, AX, P.BELT_OUT_R)])
    inner = g2.hull_shape([(X_REAR, AX, P.BELT_IN_R), (X_FRONT, AX, P.BELT_IN_R)])
    by0, by1 = P.BELT_Y
    fy = side * by1 if side > 0 else side * by0
    s.prism(b, {"origin": [0, fy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [outer, inner], t=by1 - by0, color=TPU, group=g)
    b = f"idler_{tag}"
    s.cyl_y(b, P.TENS_BRG[0], P.TENS_BRG[1], P.BRG_D, side * P.BRG_Y[0], side * P.BRG_Y[1], color=PRINTED, group=g)
    s.cyl_y(b, P.TENS_BRG[0], P.TENS_BRG[1], P.V05_IDLER_BORE, side * (P.BRG_Y[0] - 0.1), side * (P.BRG_Y[1] + 0.1), op="cut")

    g = "wheels_" + tag
    for x, pos in ((X_REAR, "rear"), (X_FRONT, "front")):
        b = f"wheel_rim_{pos}_{tag}"
        w0, w1 = P.V05_WHEEL_Y
        hy1 = P.V05_WHEEL_AXLE_Y1
        s.cyl_y(b, x, AX, P.V05_RIM_D, side * w0, side * w1, color=PRINTED, group=g)
        s.cyl_y(b, x, AX, P.V05_RIM_D - 4.0, side * (w0 - 0.1), side * P.V05_RIM_WEB[0], op="cut")
        s.cyl_y(b, x, AX, P.V05_RIM_D - 4.0, side * P.V05_RIM_WEB[1], side * (w1 + 0.1), op="cut")
        s.cyl_y(b, x, AX, P.V05_RIM_HUB_D, side * w0, side * hy1, op="join")
        y0, y1 = ys(side, w0 - 0.1, hy1 + 0.1)
        hex_y(s, b, x, AX, P.V05_HEX_BORE, y0, y1)
        b = f"wheel_tyre_{pos}_{tag}"
        s.cyl_y(b, x, AX, P.V05_WHEEL_D, side * w0, side * w1, color=TPU, group=g)
        s.cyl_y(b, x, AX, P.V05_RIM_D, side * (w0 - 0.1), side * (w1 + 0.1), op="cut")


def grouser_h() -> float:
    return AX + P.V05_LIFT - P.V05_TRACK_PITCH_R - P.V05_TRACK_BAND_T / 2


def track_layout() -> None:
    n = (X_FRONT - X_REAR) / P.V05_TRACK_PITCH
    if abs(n - round(n)) > 1e-9:
        raise ValueError(f"wheelbase {X_FRONT - X_REAR} mm is not a whole number of {P.V05_TRACK_PITCH} mm track pitches")
    if grouser_h() < 1.0:
        raise ValueError(f"track grouser {grouser_h():.2f} mm is under 1 mm: the pitch radius is too large for the axle height")


def arc_at(cx: float, cz: float, r: float, th: float) -> Tuple[Pt2, Pt2, Pt2]:
    c, sn = math.cos(th), math.sin(th)
    return (cx + r * c, cz + r * sn), (sn, -c), (c, sn)


def stadium_at(s: float) -> Tuple[Pt2, Pt2, Pt2]:
    r = P.V05_TRACK_PITCH_R
    ls = X_FRONT - X_REAR
    arc = math.pi * r
    s %= 2 * (ls + arc)
    if s < ls:
        return (X_REAR + s, AX + r), (1.0, 0.0), (0.0, 1.0)
    if s < ls + arc:
        return arc_at(X_FRONT, AX, r, math.pi / 2 - (s - ls) / r)
    if s < 2 * ls + arc:
        return (X_FRONT - (s - ls - arc), AX - r), (-1.0, 0.0), (0.0, -1.0)
    return arc_at(X_REAR, AX, r, -math.pi / 2 - (s - 2 * ls - arc) / r)


def ring_at(cx: float, cz: float, r: float) -> Path2:
    return lambda s: arc_at(cx, cz, r, math.pi / 2 - s / r)


def track_feature(at: Path2, s: float, d0: float, d1: float, w0: float, w1: float) -> List[Pt2]:
    (px, pz), (tx, tz), (nx, nz) = at(s)
    return [(px + nx * d + tx * w, pz + nz * d + tz * w) for d, w in ((d0, -w0 / 2), (d0, w0 / 2), (d1, w1 / 2), (d1, -w1 / 2))]


def track_band(s: Script, body: str, loops: List[List[Pt2]], at: Path2, frame: Frame2, group: Optional[str]) -> None:
    p, h = P.V05_TRACK_PITCH, P.V05_TRACK_BAND_T / 2
    gb, gt = P.V05_TRACK_GROUSER
    lb, lt, lh = P.V05_TRACK_LUG
    w, lw = P.WHEEL_W, P.V05_TRACK_LUG_W
    n = P.V05_TRACK_LINKS
    fr, t = frame(0.0, w)
    s.prism(body, fr, loops, t=t, color=TPU, group=group)
    s.join_prism(body, fr, [track_feature(at, (k + 0.5) * p, h - 0.05, h + grouser_h(), gb, gt) for k in range(n)], t=t)
    fr, t = frame((w - lw) / 2, (w + lw) / 2)
    s.join_prism(body, fr, [track_feature(at, k * p, -h + 0.05, -h - lh, lb, lt) for k in range(n)], t=t)


def band_frame(side: int) -> Frame2:
    def frame(a: float, b: float) -> Tuple[dict, float]:
        y0, y1 = ys(side, P.WHEEL_Y0 + a, P.WHEEL_Y0 + b)
        return {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, y1 - y0
    return frame


def print_frame(a: float, b: float) -> Tuple[dict, float]:
    return {"origin": [0, 0, a], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, b - a


def track_print_band(s: Script, body: str) -> None:
    r = P.V05_TRACK_LINKS * P.V05_TRACK_PITCH / (2 * math.pi)
    h = P.V05_TRACK_BAND_T / 2
    track_band(s, body, [g2.circle_pts(0.0, 0.0, r + h, 1.0), g2.circle_pts(0.0, 0.0, r - h, 1.0)], ring_at(0.0, 0.0, r), print_frame, None)


def track_sprocket(s: Script, body: str, side: int, x: float, group: str) -> None:
    r, h = P.V05_TRACK_PITCH_R, P.V05_TRACK_BAND_T / 2
    lb, lt, lh = P.V05_TRACK_LUG
    c = P.V05_TRACK_POCKET_CLR
    w0, w1 = P.WHEEL_Y0, P.WHEEL_Y0 + P.WHEEL_W
    hy1 = P.WHEEL_HUB_Y[1]
    s.cyl_y(body, x, AX, 2 * (r - h - P.V05_TRACK_RIM_CLR), side * w0, side * w1, color=PRINTED, group=group)
    s.cyl_y(body, x, AX, P.V05_PUL_HUB_D, side * P.PUL_HUB[0], side * (w0 + 0.01), op="join")
    s.cyl_y(body, x, AX, P.V05_RIM_HUB_D, side * (w1 - 0.01), side * hy1, op="join")
    pockets = [track_feature(ring_at(x, AX, r), k * P.V05_TRACK_PITCH, -h + 1.0, -h - lh - c, lb + 2 * c, lt + 2 * c) for k in range(P.V05_TRACK_SPROCKET_T)]
    fr, t = band_frame(side)((P.WHEEL_W - P.V05_TRACK_LUG_W) / 2 - c, (P.WHEEL_W + P.V05_TRACK_LUG_W) / 2 + c)
    s.cut_prism(body, fr, pockets, t=t)
    y0, y1 = ys(side, P.PUL_HUB[0] - 0.1, hy1 + 0.1)
    hex_y(s, body, x, AX, P.V05_HEX_BORE, y0, y1)


def emit_track(s: Script, side: int) -> None:
    track_layout()
    tag = tag_of(side)
    g = "track_" + tag
    for x, pos in ((X_REAR, "rear"), (X_FRONT, "front")):
        axle_y(s, f"axle_{pos}_{tag}", side, pos, x, g, P.V05_AXLE_Y[1])
        track_sprocket(s, f"track_sprocket_{pos}_{tag}", side, x, g)
    r, h = P.V05_TRACK_PITCH_R, P.V05_TRACK_BAND_T / 2
    loops = [g2.hull_shape([(X_REAR, AX, r + h), (X_FRONT, AX, r + h)]), g2.hull_shape([(X_REAR, AX, r - h), (X_FRONT, AX, r - h)])]
    track_band(s, f"track_band_{tag}", loops, stadium_at, band_frame(side), g)


def emit_drivetrain(s: Script, tracked: bool = False) -> None:
    pg = {(round(x, 3), round(y, 3)) for x, y in block_pegs()}

    def mine(x0, y0, x1, y1):
        return [(x, y) for x, y in pg if min(x0, x1) <= x <= max(x0, x1) and min(y0, y1) <= y <= max(y0, y1)]
    for side in (1, -1):
        tag = tag_of(side)
        g = "drive_" + tag
        xm = MOTOR_X
        f = P.V05_DRIVE_MOTOR_FACE_Y
        b = f"n20_{tag}"
        y0, y1 = ys(side, f - P.N20_GB - P.N20_CAN, f)
        s.box(b, xm - 6.0, y0, MZ - 5.0, xm + 6.0, y1, MZ + 5.0, color=MOTOR, group=g)
        sy0, sy1 = ys(side, f - 0.01, f + P.N20_SHAFT)
        s.join_prism(b, {"origin": [0, sy1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(xm, MZ, 1.45, 0.98)], t=sy1 - sy0)
        b = f"drive_pinion_{tag}"
        py0, py1 = ys(side, *P.V05_DRIVE_PINION_Y)
        gear_xz(s, b, P.V05_DRIVE_PINION_TEETH, xm, MZ, py0, py1, 0.0, PRINTED, g)
        s.cut_prism(b, {"origin": [0, py1 + 0.1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(xm, MZ, *P.V05_N20_D_BORE)], t=py1 - py0 + 0.2)
        b = f"motor_clip_{tag}"
        cy0, cy1 = P.V05_MOTOR_CLIP_Y[side]
        lw = P.V05_CLIP_LEG
        top = MZ + 5.0 + P.V05_CLIP_TOP
        s.box(b, xm - 6.05 - lw, cy0, PZ1, xm + 6.05 + lw, cy1, top, color=PRINTED, group=g)
        s.box(b, xm - 6.05, cy0 - 0.1, PZ1 - 0.1, xm + 6.05, cy1 + 0.1, MZ + 5.05, op="cut")
        pegs(s, b, mine(xm - 9.0, cy0, xm + 9.0, cy1))

        g = "axles_" + tag
        for pos, x in (("rear", X_REAR), ("front", X_FRONT)):
            b = f"axle_block_{pos}_{tag}"
            hx = P.V05_AXLE_BLOCK_HALF_X[pos]
            y0, y1 = ys(side, *P.V05_AXLE_BLOCK_Y[pos])
            s.box(b, x - hx, y0, PZ1, x + hx, y1, P.V05_AXLE_BLOCK_Z1, color=PRINTED, group=g)
            s.cyl_y(b, x, AX, block_bore(pos), y0 - 0.1, y1 + 0.1, op="cut")
            pegs(s, b, mine(x - hx, y0, x + hx, y1))
        b = f"drive_gear_{tag}"
        gy0, gy1 = ys(side, *P.V05_DRIVE_GEAR_Y)
        gt = P.V05_DRIVE_GEAR_TEETH
        gear_xz(s, b, gt, X_REAR, AX, gy0, gy1, math.pi / gt, PRINTED, g)
        hex_y(s, b, X_REAR, AX, P.V05_HEX_BORE, gy0 - 0.1, gy1 + 0.1)

        if tracked:
            emit_track(s, side)
        else:
            emit_belt_wheels(s, side)

    g = "aux_drive"
    fx = P.V05_AUX_FACE_X
    b = "n20_aux"
    s.box(b, fx - P.N20_GB - P.N20_CAN, AUX_Y - 6.0, MZ - 5.0, fx, AUX_Y + 6.0, MZ + 5.0, color=MOTOR, group=g)
    s.join_prism(b, {"origin": [fx - 0.01, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(AUX_Y, MZ, 1.45, 0.98)], t=P.V05_AUX_SHAFT_TIP_X - fx + 0.01)
    b = "aux_pinion10"
    th = kin.aux_mesh_angle()
    pt = P.V05_PINION_T
    gear_yz(s, b, 10, AUX_Y, MZ, PTO_X - pt / 2, PTO_X + pt / 2, th, PRINTED, g)
    s.cut_prism(b, {"origin": [PTO_X - pt / 2 - 0.1, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(AUX_Y, MZ, *P.V05_N20_D_BORE)], t=pt + 0.2)
    b = "aux_motor_clip"
    cx0, cx1 = P.V05_AUX_CLIP_X
    lw = P.V05_CLIP_LEG
    s.box(b, cx0, AUX_Y - 6.05 - lw, PZ1, cx1, AUX_Y + 6.05 + lw, MZ + 5.0 + P.V05_CLIP_TOP, color=PRINTED, group=g)
    s.box(b, cx0 - 0.1, AUX_Y - 6.05, PZ1 - 0.1, cx1 + 0.1, AUX_Y + 6.05, MZ + 5.05, op="cut")
    pegs(s, b, mine(cx0, AUX_Y - 9.0, cx1, AUX_Y + 9.0))

    g = "pto"
    gt = P.V05_GEAR_T
    b = f"pto_gear{P.V05_PTO_TEETH}"
    gear_yz(s, b, P.V05_PTO_TEETH, 0.0, PTO_Z, PTO_X - gt / 2, PTO_X + gt / 2, kin.pto_rot(), PRINTED, g)
    cross_x(s, b, 0.0, PTO_Z, PTO_X - gt / 2 - 0.1, PTO_X + gt / 2 + 0.1)
    for i, (x0, x1) in enumerate(P.V05_PTO_BLOCK_X):
        b = f"pto_block_{'rear' if i == 0 else 'front'}"
        hy = P.V05_PTO_BLOCK_HALF_Y
        s.box(b, x0, -hy, PZ1, x1, hy, P.V05_PTO_BLOCK_Z1, color=PRINTED, group=g)
        s.cyl_x(b, 0.0, PTO_Z, P.TECHNIC_HOLE, x0 - 0.1, x1 + 0.1, op="cut")
        pegs(s, b, mine(x0, -hy, x1, hy))
    ax0, ax1 = P.V05_PTO_AXLE_X
    axle_x(s, "pto_axle_2L", 0.0, PTO_Z, ax0, ax1, PRINTED, g)


def emit_frame_printed(s: Script) -> None:
    g = "fixings"
    for end in (1, -1):
        x0, x1 = nut_block_x(end)
        inner = x0 if end > 0 else x1
        for sy in (1, -1):
            b = f"end_nut_block_{'front' if end > 0 else 'rear'}_{tag_of(sy)}"
            yc = sy * P.V05_END_SCREW_Y
            hy = P.V05_NUT_BLOCK_HALF_Y
            z0, z1 = P.V05_NUT_BLOCK_Z
            s.box(b, x0, yc - hy, z0, x1, yc + hy, z1, color=PRINTED, group=g)
            s.cyl_x(b, yc, P.V05_END_SCREW_Z, P.HOLE_M3, x0 - 0.1, x1 + 0.1, op="cut")
            a0, a1 = (inner - 0.1, inner + 2.6) if end > 0 else (inner - 2.6, inner + 0.1)
            hexx(s, b, yc, P.V05_END_SCREW_Z, P.NUT_M3_AF + 0.15, a0, a1)
    for sx in (1, -1):
        for sy in (1, -1):
            b = f"deck_corner_{'f' if sx > 0 else 'r'}{'l' if sy > 0 else 'r'}"
            c = P.CORNER_BLOCK
            xo, yo = EX0 * sx, WY * sy
            z0, z1 = P.V05_CORNER_BLOCK_Z
            s.box(b, xo, yo, z0, xo - sx * c, yo - sy * c, z1, color=PRINTED, group=g)
            hx, hy2 = P.DECK_SCREWS[0]
            s.cyl_z(b, sx * hx, sy * hy2, P.HOLE_M3, z0 - 0.1, z1 + 0.1, op="cut")
    pg = block_pegs()
    tx0, tx1 = P.V05_HATCH_TONGUE_X
    for sy in (1, -1):
        b = f"hatch_post_{tag_of(sy)}"
        y0, y1 = sorted((sy * P.V05_HATCH_POST_Y0, sy * (P.V05_HATCH_TONGUE_Y1 - 0.2)))
        s.box(b, tx0 + 0.2, y0, PZ1, tx1 - 0.2, y1, DZ0, color=PRINTED, group=g)
        for x, y in hatch_screws():
            if y * sy > 0:
                s.cyl_z(b, x, y, P.INSERT_M3, DZ0 - 8.0, DZ0 + 0.1, op="cut")
        pegs(s, b, [(x, y) for x, y in pg if tx0 <= x <= tx1 and y0 <= y <= y1])


def emit_hatch_screws(s: Script) -> None:
    for x, y in hatch_screws():
        b = f"hatch_screw_{tag_of(1 if y > 0 else -1)}"
        s.cyl_z(b, x, y, 2.9, DZ0 - 6.0, DZ1 - 0.02, color=STEEL, group="hatch")
        s.cyl_z(b, x, y, 5.7, DZ1 + 0.02, DZ1 + 1.65, op="join")
        s.cyl_z(b, x, y, 2.9, DZ1 - 0.03, DZ1 + 0.03, op="join")


def emit_battery(s: Script) -> None:
    hl = P.V05_CELL_L / 2
    for i, cx in enumerate(cell_x()):
        s.cyl_y(f"cell_{i}", cx, P.V05_CELL_Z, P.V05_CELL_D, -hl, hl, color=CELL, group="battery")
        for sy in (1, -1):
            b = f"cell_clip_{i}_{tag_of(sy)}"
            y0, y1 = sorted((sy * (hl + 0.1), sy * P.V05_CELL_CLIP_Y1))
            hx = P.V05_CELL_CLIP_HALF_X
            s.box(b, cx - hx, y0, PZ1, cx + hx, y1, P.V05_CELL_CLIP_Z1, color=STEEL, group="pcb_parts")


HITCH_X1 = -EX1
HITCH_X0 = HITCH_X1 - P.V05_HITCH_T


def ui_openings() -> List[Rect]:
    r = P.UI_LED_HOLE / 2
    out = [(y - r, P.V05_UI_LED_Z - r, y + r, P.V05_UI_LED_Z + r) for y in (P.V05_UI_POWER_LED_Y,) + P.V05_UI_CH_LED_Y]
    rb = P.UI_BUTTON_HOLE / 2
    out.append((P.V05_UI_BUTTON_Y - rb, P.V05_UI_ACT_Z - rb, P.V05_UI_BUTTON_Y + rb, P.V05_UI_ACT_Z + rb))
    sw, sh = P.UI_SWITCH_SLOT
    out.append((P.V05_UI_SWITCH_Y - sw / 2, P.V05_UI_ACT_Z - sh / 2, P.V05_UI_SWITCH_Y + sw / 2, P.V05_UI_ACT_Z + sh / 2))
    return out


def hitch_face_rects() -> List[Rect]:
    z0, z1 = P.V05_HITCH_Z
    hy = P.V05_HITCH_HALF_Y
    return [(-hy, z0, hy, z1)]


def _rect_gap(a: Rect, b: Rect) -> float:
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    if dx == 0.0 and dy == 0.0:
        return -1.0
    return math.hypot(dx, dy)


def hitch_ramp_clearance(slope: float) -> float:
    n = (math.sin(slope), math.cos(slope))
    r = P.V05_WHEEL_D / 2
    k = n[0] * X_REAR + n[1] * (AX + P.V05_LIFT) - r
    tz0 = P.V05_HITCH_TONGUE_Z[0]
    pts = [(P.V05_HITCH_PIN_X - P.V05_HITCH_TONGUE_HALF_Y, tz0), (HITCH_X0, P.V05_HITCH_Z[0]),
           (HITCH_X0 - hw.HEAD_H, P.V05_HITCH_BOLT_Z - hw.HEAD_D / 2)]
    return min(n[0] * x + n[1] * (z + P.V05_LIFT) - k for x, z in pts)


def check_hitch(slope: float) -> None:
    gaps = [_rect_gap(h, u) for h in hitch_face_rects() for u in ui_openings()]
    if min(gaps) < P.V05_HITCH_UI_GAP:
        raise SystemExit(f"hitch comes {min(gaps):.2f} mm from the rear lights or controls, under {P.V05_HITCH_UI_GAP} mm: lower the hitch bar")
    nut_top = P.V05_HITCH_BOLT_Z + hw.NUT_AF / math.sqrt(3)
    if nut_top > PZ0 - P.V05_HITCH_NUT_CLR:
        raise SystemExit(f"hitch nuts reach z {nut_top:.2f}, within {P.V05_HITCH_NUT_CLR} mm of the PCB underside at {PZ0}")
    if P.V05_HITCH_BOLT_Z - P.HOLE_M3 / 2 - P.V05_HITCH_Z[0] < 1.5:
        raise SystemExit("hitch bolt holes leave under 1.5 mm of wall below them")
    clr = hitch_ramp_clearance(slope)
    if clr < P.V05_HITCH_RAMP_CLR:
        raise SystemExit(f"hitch clears a {math.degrees(slope):.1f} deg ramp by only {clr:.2f} mm behind the rear wheels: raise or shorten the tongue")
    if P.V05_HITCH_TONGUE_HALF_Y - P.V05_HITCH_PIN_HOLE / 2 < 2.0:
        raise SystemExit("hitch tongue leaves under 2 mm round the pin hole")


def led_view_probes() -> List[Tuple[str, Tuple[float, float, float], Tuple[float, float, float]]]:
    out = []
    for i, y in enumerate((P.V05_UI_POWER_LED_Y,) + P.V05_UI_CH_LED_Y):
        for e in P.V05_LED_VIEW_ELEV_DEG:
            for a in P.V05_LED_VIEW_YAW_DEG:
                er, ar = math.radians(e), math.radians(a)
                d = (-math.cos(er) * math.cos(ar), math.cos(er) * math.sin(ar), math.sin(er))
                out.append((f"led_view_{i}_e{e:.0f}_y{a:+.0f}", (-EX1 - 0.25 - P.V05_LED_VIEW_D / 2, y, P.V05_UI_LED_Z), d))
    return out


def emit_hitch(s: Script) -> None:
    g = b = "hitch"
    z0, z1 = P.V05_HITCH_Z
    hy = P.V05_HITCH_HALF_Y
    s.box(b, HITCH_X0, -hy, z0, HITCH_X1, hy, z1, color=PRINTED, group=g)
    tz0, tz1 = P.V05_HITCH_TONGUE_Z
    th = P.V05_HITCH_TONGUE_HALF_Y
    px = P.V05_HITCH_PIN_X
    s.box(b, px, -th, tz0, HITCH_X0 + 0.01, th, tz1, op="join")
    s.cyl_z(b, px, 0.0, 2 * th, tz0, tz1, op="join")
    s.cyl_z(b, px, 0.0, P.V05_HITCH_PIN_HOLE, tz0 - 0.1, tz1 + 0.1, op="cut")
    for sy in (1, -1):
        y = sy * P.V05_HITCH_BOLT_Y
        s.cyl_x(b, y, P.V05_HITCH_BOLT_Z, P.HOLE_M3, HITCH_X0 - 0.1, HITCH_X1 + 0.1, op="cut")
        hw.bolt(s, f"hitch_bolt_{tag_of(sy)}", "x", (y, P.V05_HITCH_BOLT_Z), HITCH_X0, -EX0, g)


def emit_ui(s: Script) -> None:
    xw = -EX0
    g = "pcb_parts"
    for i, y in enumerate((P.V05_UI_POWER_LED_Y,) + P.V05_UI_CH_LED_Y):
        color = LED_G if i == 0 else LED_A
        s.box(f"led_{i}", UI_FACE_X + 0.1, y - 1.6, PZ1, UI_FACE_X + 1.0, y + 1.6, PZ1 + 1.4, color=color, group=g)
        s.cyl_x(f"light_pipe_{i}", y, P.V05_UI_LED_Z, P.UI_LIGHT_PIPE_D - 0.05, -EX1 - 0.2, UI_FACE_X - 0.2, color=CLEAR, group="controls")
    y = P.V05_UI_BUTTON_Y
    s.box("ch_button", UI_FACE_X + 0.1, y - 1.75, PZ1, UI_FACE_X + 3.5, y + 1.75, PZ1 + 2.9, color="#444444", group=g)
    b = "ch_plunger"
    s.cyl_x(b, y, P.V05_UI_ACT_Z, P.UI_PLUNGER_D, -EX1 - 1.0, xw + 0.6, color=PRINTED, group="controls")
    s.cyl_x(b, y, P.V05_UI_ACT_Z, P.UI_PLUNGER_FLANGE_D, xw + 0.6 - 0.01, UI_FACE_X - 0.2, op="join")
    y = P.V05_UI_SWITCH_Y
    s.box("power_switch", UI_FACE_X + 0.1, y - 3.35, PZ1, UI_FACE_X + 3.0, y + 3.35, PZ1 + 2.0, color="#444444", group=g)
    b = "switch_knob"
    ky = y - P.UI_SWITCH_TRAVEL / 2
    s.box(b, -EX1 - 1.2, ky - 1.2, P.V05_UI_ACT_Z - 1.2, UI_FACE_X - 0.2, ky + 1.2, P.V05_UI_ACT_Z + 1.2, color=PRINTED, group="controls")
    s.box(b, xw + 0.4, ky - 3.0, P.V05_UI_ACT_Z - 2.5, UI_FACE_X - 0.2, ky + 3.0, P.V05_UI_ACT_Z + 2.5, op="join")
    for i, (x0, y0, x1, y1, h) in enumerate(P.V05_IC_BOXES):
        s.box(f"pcb_ic_{i}", x0, y0, PZ1, x1, y1, PZ1 + h, color=IC, group=g)


def build(s: Script, tracked: bool = False) -> None:
    emit_wood(s)
    emit_drivetrain(s, tracked)
    emit_frame_printed(s)
    emit_battery(s)
    emit_ui(s)
    emit_hitch(s)
    emit_hatch_screws(s)
