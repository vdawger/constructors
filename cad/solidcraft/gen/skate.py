import math
from typing import Callable, List, Optional, Sequence, Tuple

import g2
import params as P
from flats import Flat, emit_flat
from hw import lead_gear_x
from sc import PRINTED, Script, frame_xy, frame_xz, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
TAB = P.TAB_LEN
HW = P.V05_BODY_HALF_W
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
TPU = "#2b2b2b"
STEEL = "#9aa1ab"
MOTOR = "#c0392b"
PCB = "#1e7a3c"
IC = "#222831"
CELL = "#39424e"
LED_G = "#29c45a"
LED_A = "#ffb000"
OUT = 2.0
UI_FACE_X = -EX0 + 0.2
PEG_D = 1.5
X_REAR, X_FRONT = P.V05_X_REAR, P.V05_X_FRONT
MOTOR_XS = (X_REAR, X_FRONT)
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


def cell_openings() -> List[Rect]:
    hy = P.V05_CELL_OPENING_HALF_Y
    return [(x0, -hy, x1, hy) for x0, x1 in P.V05_CELL_OPENINGS_X]


def tall_parts() -> List[Tuple[Rect, float]]:
    out: List[Tuple[Rect, float]] = []
    clip_top = MZ + 5.0 + P.V05_CLIP_TOP
    for side in (1, -1):
        f = P.V05_DRIVE_MOTOR_FACE_Y
        r = P.V05_DRIVE_HUB_D / 2
        for xm in MOTOR_XS:
            y0, y1 = ys(side, f - P.N20_GB - P.N20_CAN, f)
            out.append(((xm - 6.0, y0, xm + 6.0, y1), MZ + 5.0))
            y0, y1 = P.V05_MOTOR_CLIP_Y[side]
            out.append(((xm - 8.0, y0, xm + 8.0, y1), clip_top))
            y0, y1 = ys(side, f, P.V05_WALL_Y0)
            out.append(((xm - r, y0, xm + r, y1), AX + r))
        hx = P.V05_AXLE_BLOCK_HALF_X["front"]
        y0, y1 = ys(side, *P.V05_AXLE_BLOCK_Y["front"])
        out.append(((X_FRONT - hx, y0, X_FRONT + hx, y1), P.V05_AXLE_BLOCK_Z1))
    mx0, mx1 = aux_motor_xs()
    out.append(((mx0, AUX_Y - 6.0, mx1, AUX_Y + 6.0), PTO_Z + 5.0))
    out.append(((P.V05_AUX_CRADLE_X[0], AUX_Y - 8.0, P.V05_AUX_CRADLE_X[1], AUX_Y + 8.0), PTO_Z + 4.0))
    r = P.V05_PTO_HUB_D / 2
    hx0, hx1 = sorted((PTO_X, P.V05_PTO_HUB_END_X))
    out.append(((hx0, AUX_Y - r, hx1, AUX_Y + r), PTO_Z + r))
    rg = P.V05_PTO_TIP_R
    out.append(((PTO_X - 2.0, AUX_Y - rg, PTO_X + 2.0, AUX_Y + rg), PTO_Z + rg))
    ra = P.V05_CLUTCH_R + P.V05_CLUTCH_ARM_W / 2
    ax0, ax1 = sorted((pto_u(P.V05_CLUTCH_U_ARM0), pto_u(P.V05_CLUTCH_U_ARM1 + P.V05_CLUTCH_DEPTH)))
    out.append(((ax0, AUX_Y - ra, ax1, AUX_Y + ra), PTO_Z + ra))
    rc = P.V05_CLUTCH_CAP_R
    cx0, cx1 = sorted((pto_u(P.V05_CLUTCH_U_CAP - P.V05_CLUTCH_CAP_T), pto_u(P.V05_CLUTCH_U_CAP)))
    out.append(((cx0, AUX_Y - rc, cx1, AUX_Y + rc), PTO_Z + rc))
    r = P.V05_CELL_D / 2
    for cx in cell_x():
        out.append(((cx - r, -P.V05_CELL_L / 2, cx + r, P.V05_CELL_L / 2), P.V05_CELL_Z + r))
        out.append(((cx - P.V05_CELL_CLIP_HALF_X, -P.V05_CELL_CLIP_Y1, cx + P.V05_CELL_CLIP_HALF_X, P.V05_CELL_CLIP_Y1), P.V05_CELL_CLIP_Z1))
    out += [((x0, y0, x1, y1), PZ1 + h) for x0, y0, x1, y1, h in P.V05_IC_BOXES]
    return out


def aux_motor_xs() -> Tuple[float, float]:
    fx = P.V05_AUX_FACE_X
    a, b = sorted((fx, fx + P.V05_AUX_DIR * (P.N20_GB + P.N20_CAN)))
    return a, b


def tall_rects() -> List[Rect]:
    limit = DZ0 - P.V05_PIN_PROTRUDE - P.V05_PIN_MARGIN
    return [rc for rc, top in tall_parts() if top > limit]


def pcb() -> Flat:
    f = Flat("pcb", "PCB", kit="pcb")
    f.add_rects, f.cut_rects = P.v05_pcb_rects()
    f.holes += [(x, y, P.V05_PEG_HOLE) for x, y in P.v05_block_pegs()]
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
    slots = deck_slots() + cell_openings()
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
            if any(dist(gx, gy, rc) < rp for rc in tall):
                continue
            out.append((gx, gy))
    return out


def deck() -> Flat:
    f = Flat("deck", "DECK", kit="skateboard")
    f.add_rects.append((-EX1, -HW, EX1, HW))
    f.cut_rects += deck_slots()
    f.cut_rects += cell_openings()
    f.holes += [(x, y, P.TECHNIC_HOLE_PLY) for x, y in lego_holes()]
    f.add_hulls.append(lock_tongue())
    f.holes.append((P.V05_HITCH_PIN_X, 0.0, P.V05_HITCH_PIN_HOLE))
    return f


def dock_hook(x: float) -> Tuple[Rect, List[Pt2]]:
    x0, neck = x - TAB / 2, x - TAB / 2 + P.V05_DOCK_NECK
    x1 = x + TAB / 2
    near, tip = (P.V05_SADDLE_Z1 + g for g in P.V05_DOCK_GAP)
    top, c = P.V05_SADDLE_Z1 + P.V05_DOCK_HEAD_H, P.V05_DOCK_CORNER
    head = [(x0, near - 0.1), (neck, near), (x1, tip), (x1, top - c), (x1 - c, top), (x0 + c, top), (x0, top - c)]
    return (x0, DZ1 - 1.0, neck, near), head


def dock_notches(half_y: float) -> List[Rect]:
    out = []
    for x in P.V05_DOCK_X:
        x0 = x - TAB / 2 - P.V05_DOCK_SLIDE - P.V05_DOCK_DROP_CLR
        x1 = x - TAB / 2 + P.V05_DOCK_NECK + C / 2
        for s in (1, -1):
            a, b = sorted((s * (WY - P.V05_DOCK_SIDE_CLR), s * (half_y + OUT)))
            out.append((x0, a, x1, b))
    return out


DOCK_ARCH_TOP = P.V05_SADDLE_Z1 + P.V05_DOCK_HEAD_H + 0.5


def dock_arches() -> List[Rect]:
    return [(x - TAB / 2 - P.V05_DOCK_SLIDE - P.V05_DOCK_DROP_CLR, P.V05_SADDLE_Z1 - OUT, x + TAB / 2 + P.V05_DOCK_DROP_CLR, DOCK_ARCH_TOP) for x in P.V05_DOCK_X]


def check_dock_tabs(name: str, tabs: Sequence[Tuple[float, float]]) -> None:
    for x in P.V05_DOCK_X:
        if any(a + P.V05_DOCK_SLIDE < x + TAB / 2 + 0.3 and x - TAB / 2 - 0.3 < b + P.V05_DOCK_SLIDE for a, b in tabs):
            raise SystemExit(f"{name}: a tab of the side comes down on the base's hook at x {x:.0f}: move the side tabs")


def lock_tongue() -> Tuple[List[Tuple[float, float, float]], List[Pt2]]:
    th = P.V05_HITCH_TONGUE_HALF_Y
    return [(P.V05_HITCH_PIN_X, 0.0, th)], [(-EX1 + 0.5, -th), (-EX1 + 0.5, th)]


def check_dock() -> None:
    x0, x1 = PTO_X - P.V05_GEAR_T / 2, PTO_X + P.V05_GEAR_T / 2
    if x0 + P.V05_DOCK_SLIDE - x1 < 1.0:
        raise SystemExit("an add-on's gear lands on the PTO gear as it is set down: raise V05_DOCK_SLIDE")
    if P.V05_DOCK_SLIDE < TAB - P.V05_DOCK_NECK + 0.5:
        raise SystemExit("an add-on's notches do not clear the hook heads as it is set down: raise V05_DOCK_SLIDE")
    if P.V05_SADDLE_Z1 + P.V05_DOCK_HEAD_H > PTO_Z + P.V05_PTO_TIP_R:
        raise SystemExit("the hooks stand taller than the PTO gear: lower V05_DOCK_HEAD_H")


def side_wall(side: int) -> Flat:
    f = Flat(f"side_wall_{tag_of(side)}", "SW-" + ("L" if side > 0 else "R"), kit="skateboard")
    f.add_rects.append((-EX0, Z0, EX0, DZ0))
    f.add_rects += [(x - TAB / 2, DZ0 - 1.0, x + TAB / 2, DZ1) for x in P.V05_SIDE_DECK_TABS_X]
    z0, z1 = P.V05_SIDE_END_TAB_Z
    f.add_rects += [(EX0 - 1.0, z0, EX1, z1), (-EX1, z0, -EX0 + 1.0, z1)]
    f.cut_rects += [(x - (TAB + C) / 2, PZ0 - C / 2, x + (TAB + C) / 2, PZ1 + C / 2) for x in P.V05_PCB_SIDE_TABS_X]
    f.holes += [(X_REAR, AX, P.V05_WALL_AXLE_HOLE), (X_FRONT, AX, P.V05_WALL_AXLE_HOLE)]
    for x in P.V05_DOCK_X:
        neck, head = dock_hook(x)
        f.add_rects.append(neck)
        f.add_polys.append(head)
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
    if end < 0:
        f.cut_rects += ui_cutouts()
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
    return [deck(), side_wall(1), side_wall(-1), end_wall(1), end_wall(-1)]


def place_frames():
    return {
        "deck": frame_xy(DZ0),
        "side_wall_left": frame_xz(WY, T),
        "side_wall_right": frame_xz(-HW, T),
        "end_wall_front": frame_yz(EX0),
        "end_wall_rear": frame_yz(-EX1),
        "pcb": frame_xy(PZ0),
    }


def emit_wood(s: Script) -> None:
    frames = place_frames()
    for f in flats():
        emit_flat(s, f, frames[f.name], f.name, T, WOOD_DARK if f.name == "deck" else WOOD, None)
    emit_flat(s, pcb(), frames["pcb"], "pcb", P.V05_PCB_T, PCB, None)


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
        hexes.append((h0, P.V05_WHEEL_Y0))
        y0, y1 = ys(side, P.V05_WHEEL_Y0 - 0.01, h1)
        for a, b, c, d in g2.lego_cross_rects(4.75, 1.75):
            s.join_prism(body, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.rect_pts(x + a, AX + b, x + c, AX + d)], t=y1 - y0)
    for h0, h1 in hexes:
        y0, y1 = ys(side, h0 - 0.01, h1 + 0.01)
        hex_y(s, body, x, AX, P.V05_AXLE_AF, y0, y1, op="join")
    if not lego_end:
        snap_groove(s, body, side, x)


def snap_span(side: int, clr: float) -> Tuple[float, float]:
    return ys(side, P.V05_SNAP_Y - P.V05_SNAP_W / 2 + clr, P.V05_SNAP_Y + P.V05_SNAP_W / 2 - clr)


def snap_groove(s: Script, body: str, side: int, x: float) -> None:
    y0, y1 = snap_span(side, 0.0)
    r = P.V05_AXLE_AF
    s.cut_prism(body, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.rect_pts(x - r, AX - r, x + r, AX + r)],
                [(x, AX, P.V05_SNAP_CORE_D)], t=y1 - y0)


def pegs(s: Script, body: str, pts) -> None:
    for x, y in pts:
        s.cyl_z(body, x, y, PEG_D, PZ0 + 0.2, PZ1 + 0.01, op="join")


def latch_legs(s: Script, body: str, xm: float, y0: float, y1: float) -> None:
    hx = P.V05_CLIP_LEG / 2
    c = P.V05_LATCH_CHAMFER
    h = P.V05_LATCH_BARB
    shoulder = PZ0 - P.V05_LATCH_PLAY
    tip = shoulder - P.V05_LATCH_FLAT - P.V05_LATCH_LEAD
    gap = y1 - y0 - 2 * P.V05_LATCH_TINE
    ym = (y0 + y1) / 2
    for sx in (-1, 1):
        x = xm + sx * P.V05_LATCH_DX
        outline = [(x - hx, y0 + c), (x - hx + c, y0), (x + hx - c, y0), (x + hx, y0 + c),
                   (x + hx, y1 - c), (x + hx - c, y1), (x - hx + c, y1), (x - hx, y1 - c)]
        s.join_prism(body, frame_xy(tip), [outline], t=PZ1 + 0.3 - tip)
        for face, out in ((y0, -1), (y1, 1)):
            barb = [(face - out * 0.01, tip), (face, tip), (face + out * h, shoulder - P.V05_LATCH_FLAT),
                    (face + out * h, shoulder), (face - out * 0.01, shoulder)]
            s.join_prism(body, frame_yz(x - hx), [barb if out > 0 else barb[::-1]], t=2 * hx)
        s.box(body, x - hx - 0.1, ym - gap / 2, tip - 0.1, x + hx + 0.1, ym + gap / 2, P.V05_LATCH_ROOT_Z, op="cut")


def check_latch() -> None:
    n = P.v05_latch_numbers()
    w = P.V05_MOTOR_CLIP_Y[1][1] - P.V05_MOTOR_CLIP_Y[1][0]
    if w - 2 * P.V05_LATCH_TINE < 2 * n["deflect"] + 0.4:
        raise SystemExit("motor-clip latch tines would touch before the barbs clear the PCB slot: thin V05_LATCH_TINE")
    if n["overlap"] < 0.2:
        raise SystemExit("motor-clip latch barbs catch under 0.2 mm of PCB: raise V05_LATCH_BARB")
    if P.V05_LATCH_ROOT_Z > MZ + 5.0 - 0.3:
        raise SystemExit("motor-clip latch split must stop 0.3 mm under the clip bridge: lower V05_LATCH_ROOT_Z")
    if P.V05_LATCH_PLAY <= 0.05:
        raise SystemExit("motor-clip latch barbs must pass the PCB underside with the bridge on the motor: raise V05_LATCH_PLAY above 0.05")
    hx, hy = P.V05_CLIP_LEG / 2, w / 2
    r, c, k = P.V05_LATCH_ROUTER_R, P.V05_LATCH_CHAMFER, P.V05_LATCH_SLOT_CLR
    cx, cy = hx + k - r, hy + k - r
    if math.hypot(hx - cx, hy - c - cy) > r or math.hypot(hx - c - cx, hy - cy) > r:
        raise SystemExit(f"motor-clip latch legs hit the {r} mm router radius in the PCB slot corners: raise V05_LATCH_CHAMFER")
    for x0, y0, x1, y1 in P.v05_latch_slots():
        for x, y in P.v05_block_pegs():
            if x0 - P.V05_PEG_HOLE / 2 - 1.0 < x < x1 + P.V05_PEG_HOLE / 2 + 1.0 and y0 - P.V05_PEG_HOLE / 2 - 1.0 < y < y1 + P.V05_PEG_HOLE / 2 + 1.0:
                raise SystemExit("a motor-clip latch slot is within 1 mm of a peg hole: move one")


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


def lug_widths() -> Tuple[float, float]:
    pitch = 2 * math.pi / P.V05_TREAD_LUGS
    r1 = P.V05_WHEEL_D / 2
    hb, ht = (f * pitch for f in P.V05_TREAD_LUG_FRAC)
    return hb * (r1 - P.V05_TREAD_H), ht * r1


def track_band(s: Script, body: str, loops: List[List[Pt2]], at: Path2, frame: Frame2, group: Optional[str]) -> None:
    p, h = P.V05_TRACK_PITCH, P.V05_TRACK_BAND_T / 2
    c = P.V05_TRACK_WINDOW_CLR
    wb, wt = lug_widths()
    y0, y1 = (y - P.V05_WHEEL_Y0 for y in P.V05_TRACK_BAND_Y)
    fr, t = frame(y0, y1)
    s.prism(body, fr, loops, t=t, color=TPU, group=group)
    wm, lw = P.V05_WHEEL_W / 2, P.V05_TREAD_LUG_W / 2 + c
    fr, t = frame(wm - lw, wm + lw)
    s.cut_prism(body, fr, [track_feature(at, k * p, -h - 0.5, h + 0.5, wb + 2 * c, wt + 2 * c) for k in range(P.V05_TRACK_LINKS)], t=t)
    fr, t = frame(y0, y1)
    s.join_prism(body, fr, [grouser(at, (k + 0.5) * p) for k in range(P.V05_TRACK_LINKS)], t=t)


def grouser(at: Path2, s: float) -> List[Pt2]:
    """A tapered bar across the outside of the band, its root sunk into the band so the two join as one solid."""
    top, root = P.V05_TRACK_BAND_T / 2, P.V05_TRACK_GROUSER_ROOT
    base, tip, high = P.V05_TRACK_GROUSER_BASE_W, P.V05_TRACK_GROUSER_TIP_W, P.V05_TRACK_GROUSER_H
    return track_feature(at, s, top - root, top + high, base + root * (base - tip) / high, tip)


def check_grousers() -> None:
    inner, outer = lug_widths()
    half = P.V05_TRACK_BAND_T / 2
    window = outer + (inner - outer) * 0.5 / (2 * half + 1.0) + 2 * P.V05_TRACK_WINDOW_CLR
    land = (P.V05_TRACK_PITCH - window - P.V05_TRACK_GROUSER_BASE_W) / 2
    if land < 0.5:
        raise SystemExit(f"track grousers leave {land:.2f} mm of the band's outer face beside each window (needs 0.5): narrow V05_TRACK_GROUSER_BASE_W")


def track_sweep(s: Script, side: int, lift: float) -> str:
    """Everything a turning track passes through: the band with its grousers at every position at once."""
    body, r = f"track_sweep_{tag_of(side)}", P.V05_TRACK_PITCH_R + P.V05_TRACK_BAND_T / 2 + P.V05_TRACK_GROUSER_H
    fr, t = band_frame(side)(*(y - P.V05_WHEEL_Y0 for y in P.V05_TRACK_BAND_Y))
    s.prism(body, fr, [g2.hull_shape([(x, AX + lift, r) for x in MOTOR_XS])], t=t, color=TPU)
    return body


def band_frame(side: int) -> Frame2:
    def frame(a: float, b: float) -> Tuple[dict, float]:
        y0, y1 = ys(side, P.V05_WHEEL_Y0 + a, P.V05_WHEEL_Y0 + b)
        return {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, y1 - y0
    return frame


def print_frame(a: float, b: float) -> Tuple[dict, float]:
    return {"origin": [0, 0, a], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, b - a


def track_print_band(s: Script, body: str) -> None:
    r = P.V05_TRACK_LINKS * P.V05_TRACK_PITCH / (2 * math.pi)
    h = P.V05_TRACK_BAND_T / 2
    track_band(s, body, [g2.circle_pts(0.0, 0.0, r + h, 1.0), g2.circle_pts(0.0, 0.0, r - h, 1.0)], ring_at(0.0, 0.0, r), print_frame, None)


def emit_drive_hub(s: Script, side: int, end_y: float, body: str = "", x: float = X_REAR, lego_end: bool = False) -> None:
    tag = tag_of(side)
    b = body or f"drive_hub_{tag}"
    f = P.V05_DRIVE_MOTOR_FACE_Y
    j1 = P.V05_RIM_HUB_Y0 - 0.3
    y0, y1 = ys(side, f + 0.3, j1)
    s.cyl_y(b, x, AX, P.V05_DRIVE_HUB_D, y0, y1, color=PRINTED, group="hubs_" + tag)
    y0, y1 = ys(side, j1 - 0.01, P.V05_WHEEL_Y0 if lego_end else end_y)
    hex_y(s, b, x, AX, P.V05_AXLE_AF, y0, y1, op="join")
    if lego_end:
        y0, y1 = ys(side, P.V05_WHEEL_Y0 - 0.01, end_y)
        for a, c, e, g in g2.lego_cross_rects(4.75, 1.75):
            s.join_prism(b, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.rect_pts(x + a, AX + c, x + e, AX + g)], t=y1 - y0)
    else:
        snap_groove(s, b, side, x)
    by0, by1 = ys(side, f + 0.2, f + P.N20_SHAFT + 0.2)
    s.cut_prism(b, {"origin": [0, by1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(x, MZ, *P.V05_N20_D_BORE)], t=by1 - by0)


def emit_wheels(s: Script, side: int, awd: bool) -> None:
    tag = tag_of(side)
    g = "wheels_" + tag
    if not awd:
        axle_y(s, f"axle_front_{tag}", side, "front", X_FRONT, "front_axle_" + tag, P.V05_WHEEL_AXLE_Y1)
    w0, w1 = P.V05_WHEEL_Y
    hy0, hy1 = P.V05_RIM_HUB_Y0, P.V05_WHEEL_AXLE_Y1
    wm = 0.5 * (w0 + w1)
    inner = P.V05_WHEEL_D - 2 * (P.V05_TREAD_H + P.V05_TREAD_RING_T)
    for x, pos in ((X_REAR, "rear"), (X_FRONT, "front")):
        b = f"wheel_{pos}_{tag}"
        s.cyl_y(b, x, AX, P.V05_WHEEL_D - 2 * (P.V05_TREAD_H + P.V05_TREAD_ROOT_CLR), side * w0, side * w1, color=TPU, group=g)
        y0, y1 = ys(side, wm - P.V05_TREAD_LUG_W / 2, wm + P.V05_TREAD_LUG_W / 2)
        s.join_prism(b, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [tread_outline(x, AX, -math.pi / 2)], t=y1 - y0)
        s.cyl_y(b, x, AX, inner, side * (w0 - 0.1), side * (w1 - P.V05_WHEEL_FACE_T), op="cut")
        s.cyl_y(b, x, AX, P.V05_RIM_HUB_D, side * hy0, side * hy1, op="join")
        wheel_ribs(s, b, side, x, inner / 2)
        y0, y1 = ys(side, hy0 - 0.1, hy1 + 0.1)
        hex_y(s, b, x, AX, P.V05_HEX_BORE, y0, y1)
        y0, y1 = snap_span(side, P.V05_SNAP_RIDGE_CLR)
        s.cyl_y(b, x, AX, P.V05_RIM_HUB_D, y0, y1, op="join")
        s.cyl_y(b, x, AX, P.V05_SNAP_CORE_D + 2 * P.V05_SNAP_RIDGE_CLR, y0, y1, op="cut")


def wheel_ribs(s: Script, body: str, side: int, x: float, r1: float) -> None:
    n, h = P.V05_WHEEL_RIBS, P.V05_WHEEL_RIB_T / 2
    r0 = P.V05_RIM_HUB_D / 2 - 1.0
    r1 += 1.0
    y0, y1 = ys(side, P.V05_WHEEL_Y[0], P.V05_WHEEL_Y[1] - P.V05_WHEEL_FACE_T + 0.1)
    ribs = []
    for k in range(n):
        c, q = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
        ribs.append([(x + r * c - w * q, AX + r * q + w * c) for r, w in ((r0, -h), (r1, -h), (r1, h), (r0, h))])
    s.join_prism(body, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, ribs, t=y1 - y0)
    r, d = P.V05_WHEEL_FACE_HOLE
    y0, y1 = ys(side, P.V05_WHEEL_Y[1] - P.V05_WHEEL_FACE_T - 0.1, P.V05_WHEEL_Y[1] + 0.1)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        s.cyl_y(body, x + r * math.cos(a), AX + r * math.sin(a), d, y0, y1, op="cut")


def tread_outline(cx: float, cz: float, phase: float) -> List[Tuple[float, float]]:
    n = P.V05_TREAD_LUGS
    r1 = P.V05_WHEEL_D / 2
    r0 = r1 - P.V05_TREAD_H - P.V05_TREAD_ROOT_CLR
    pitch = 2 * math.pi / n
    hb, ht = (f * pitch / 2 for f in P.V05_TREAD_LUG_FRAC)
    pts: List[Tuple[float, float]] = []
    for k in range(n):
        c = phase + k * pitch
        prof = [(c - hb, r0), (c - ht, r1), (c, r1), (c + ht, r1), (c + hb, r0)]
        prof += [(c + hb + i * (pitch - 2 * hb) / 4, r0) for i in (1, 2, 3)]
        pts += [(cx + r * math.cos(a), cz + r * math.sin(a)) for a, r in prof]
    return pts


def emit_track(s: Script, side: int, awd: bool) -> None:
    tag = tag_of(side)
    g = "track_" + tag
    emit_wheels(s, side, awd)
    r, h = P.V05_TRACK_PITCH_R, P.V05_TRACK_BAND_T / 2
    loops = [g2.hull_shape([(X_REAR, AX, r + h), (X_FRONT, AX, r + h)]), g2.hull_shape([(X_REAR, AX, r - h), (X_FRONT, AX, r - h)])]
    track_band(s, f"track_band_{tag}", loops, stadium_at, band_frame(side), g)


def emit_drivetrain(s: Script, tracked: bool = False, awd: bool = False) -> None:
    if abs(MZ - AX) > 1e-6:
        raise SystemExit("drive motor shaft must be coaxial with the rear axle (V05_MOTOR_AXIS_Z = AXLE_Z)")
    pg = {(round(x, 3), round(y, 3)) for x, y in P.v05_block_pegs()}

    def mine(x0, y0, x1, y1):
        return [(x, y) for x, y in pg if min(x0, x1) <= x <= max(x0, x1) and min(y0, y1) <= y <= max(y0, y1)]
    for side in (1, -1):
        tag = tag_of(side)
        g = "drive_" + tag
        f = P.V05_DRIVE_MOTOR_FACE_Y
        end_y = P.V05_WHEEL_AXLE_Y1
        for xm, pre in ((X_REAR, ""), (X_FRONT, "front_"))[:2 if awd else 1]:
            b = f"n20_{pre}{tag}"
            y0, y1 = ys(side, f - P.N20_GB - P.N20_CAN, f)
            s.box(b, xm - 6.0, y0, MZ - 5.0, xm + 6.0, y1, MZ + 5.0, color=MOTOR, group=g)
            sy0, sy1 = ys(side, f - 0.01, f + P.N20_SHAFT)
            s.join_prism(b, {"origin": [0, sy1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(xm, MZ, 1.45, 0.98)], t=sy1 - sy0)
            b = f"motor_clip_{pre}{tag}"
            cy0, cy1 = P.V05_MOTOR_CLIP_Y[side]
            lw = P.V05_CLIP_LEG
            top = MZ + 5.0 + P.V05_CLIP_TOP
            s.box(b, xm - 6.05 - lw, cy0, PZ1, xm + 6.05 + lw, cy1, top, color=PRINTED, group=g)
            s.box(b, xm - 6.05, cy0 - 0.1, PZ1 - 0.1, xm + 6.05, cy1 + 0.1, MZ + 5.05, op="cut")
            latch_legs(s, b, xm, cy0, cy1)
            emit_drive_hub(s, side, end_y, f"drive_hub_{pre}{tag}", xm)
            emit_drive_pogos(s, side, xm, pre, tag)

        if not awd:
            b = f"axle_block_front_{tag}"
            hx = P.V05_AXLE_BLOCK_HALF_X["front"]
            y0, y1 = ys(side, *P.V05_AXLE_BLOCK_Y["front"])
            s.box(b, X_FRONT - hx, y0, PZ1, X_FRONT + hx, y1, P.V05_AXLE_BLOCK_Z1, color=PRINTED, group="axle_blocks_" + tag)
            s.cyl_y(b, X_FRONT, AX, P.V05_AXLE_JOURNALS["front"][0][2] + P.V05_JOURNAL_CLR, y0 - 0.1, y1 + 0.1, op="cut")
            pegs(s, b, mine(X_FRONT - hx, y0, X_FRONT + hx, y1))

        if tracked:
            emit_track(s, side, awd)
        else:
            emit_wheels(s, side, awd)

    g = "aux_drive"
    fx = P.V05_AUX_FACE_X
    dx = P.V05_AUX_DIR
    b = "n20_aux"
    mx0, mx1 = aux_motor_xs()
    s.box(b, mx0, AUX_Y - 6.0, PTO_Z - 5.0, mx1, AUX_Y + 6.0, PTO_Z + 5.0, color=MOTOR, group=g)
    sx0, sx1 = sorted((fx + dx * 0.01, P.V05_AUX_SHAFT_TIP_X))
    s.join_prism(b, {"origin": [sx0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(AUX_Y, PTO_Z, 1.45, 0.98)], t=sx1 - sx0)
    emit_aux_pogos(s, mx0, mx1)
    b = "aux_motor_cradle"
    cx0, cx1 = P.V05_AUX_CRADLE_X
    lw = P.V05_CLIP_LEG
    s.box(b, cx0, AUX_Y - 6.05 - lw, PZ1, cx1, AUX_Y + 6.05 + lw, PTO_Z + 4.0, color=PRINTED, group=g)
    s.box(b, cx0 - 0.1, AUX_Y - 6.05, PTO_Z - 5.05, cx1 + 0.1, AUX_Y + 6.05, PTO_Z + 5.1, op="cut")
    pegs(s, b, mine(cx0, AUX_Y - 9.0, cx1, AUX_Y + 9.0))

    emit_pto_clutch(s, "aux_drive")


def pto_u(u: float) -> float:
    return PTO_X + P.V05_AUX_DIR * u


def x_prism(s: Script, body: str, loop: List[Tuple[float, float]], u0: float, u1: float, op: str, color: str = PRINTED, group: Optional[str] = None) -> None:
    x0, x1 = sorted((pto_u(u0), pto_u(u1)))
    fr = {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}
    if op == "new":
        s.prism(body, fr, [loop], t=x1 - x0, color=color, group=group)
    elif op == "join":
        s.join_prism(body, fr, [loop], t=x1 - x0)
    else:
        s.cut_prism(body, fr, [loop], t=x1 - x0)


def polar(r: float, a_deg: float) -> Tuple[float, float]:
    a = math.radians(a_deg)
    return AUX_Y + r * math.cos(a), PTO_Z + r * math.sin(a)


def radial_ridge(s: Script, body: str, a_deg: float, r0: float, r1: float, prof: List[Tuple[float, float]], op: str) -> None:
    a = math.radians(a_deg)
    y, z = polar(r0, a_deg)
    fr = {"origin": [0, y, z], "x_dir": [0, -math.sin(a), math.cos(a)], "y_dir": [1, 0, 0]}
    loop = [(t, pto_u(u)) for t, u in prof]
    if op == "join":
        s.join_prism(body, fr, [loop], t=r1 - r0)
    else:
        s.cut_prism(body, fr, [loop], t=r1 - r0)


def clutch_flank_half(height: float, top: float) -> float:
    return top / 2 + height / math.tan(math.radians(P.V05_CLUTCH_FLANK))


def emit_pto_clutch(s: Script, g: str) -> None:
    gt = P.V05_GEAR_T
    hub_r = P.V05_PTO_HUB_D / 2
    end_u = (P.V05_PTO_HUB_END_X - PTO_X) * P.V05_AUX_DIR
    face_u = (P.V05_AUX_FACE_X - PTO_X) * P.V05_AUX_DIR
    web, a0, a1 = P.V05_CLUTCH_U_WEB, P.V05_CLUTCH_U_ARM0, P.V05_CLUTCH_U_ARM1
    tip_u = P.v05_clutch_u_tip()
    clr = P.V05_CLUTCH_CLR
    r_in, r_out = P.V05_CLUTCH_R - P.V05_CLUTCH_ARM_W / 2, P.V05_CLUTCH_R + P.V05_CLUTCH_ARM_W / 2

    b = f"pto_gear{P.V05_PTO_TEETH}"
    lead_gear_x(s, b, P.V05_PTO_TEETH, (AUX_Y, PTO_Z), 0.0, PTO_X + gt / 2, PTO_X - gt / 2, PRINTED, g)
    s.cyl_x(b, AUX_Y, PTO_Z, 2 * P.V05_CLUTCH_RING_IN_R, pto_u(web), pto_u(gt / 2 + 0.1), op="cut")
    s.cyl_x(b, AUX_Y, PTO_Z, 2 * (hub_r + P.V05_CLUTCH_BORE_CLR), pto_u(-gt / 2 - 0.1), pto_u(gt / 2 + 0.1), op="cut")
    top = P.V05_CLUTCH_TIP + 2 * clr
    bottom = tip_u - clr
    over = web + 0.05
    hw = clutch_flank_half(over - bottom, top)
    groove = [(-hw, over), (hw, over), (top / 2, bottom), (-top / 2, bottom)]
    for k in range(P.V05_CLUTCH_GROOVES):
        a = P.v05_clutch_angles()[0]["nub"] + k * 360.0 / P.V05_CLUTCH_GROOVES
        radial_ridge(s, b, a, r_in - 0.15, r_out + 0.15, groove, "cut")

    b = "pto_clutch_hub"
    s.cyl_x(b, AUX_Y, PTO_Z, 2 * hub_r, pto_u(P.V05_CLUTCH_U_CAP), pto_u(a1), color=PRINTED, group=g)
    s.cyl_x(b, AUX_Y, PTO_Z, 2 * P.V05_CLUTCH_STEP_R, pto_u(end_u), pto_u(P.V05_CLUTCH_U_CAP + 0.01), op="join")
    half_w = P.V05_CLUTCH_SPOKE_W / 2
    for arm in P.v05_clutch_angles():
        a = math.radians(arm["spoke"])
        ca, sa = math.cos(a), math.sin(a)
        spoke = [(AUX_Y + r * ca - t * sa, PTO_Z + r * sa + t * ca) for r, t in ((hub_r - 0.3, -half_w), (r_in + 0.3, -half_w), (r_in + 0.3, half_w), (hub_r - 0.3, half_w))]
        x_prism(s, b, spoke, a0, a1, "join")
        n = 40
        a_lo = arm["spoke"] - math.degrees(math.asin(half_w / P.V05_CLUTCH_R))
        angs = [a_lo + (arm["end"] - a_lo) * i / n for i in range(n + 1)]
        sector = [polar(r_out, t) for t in angs] + [polar(r_in, t) for t in reversed(angs)]
        x_prism(s, b, sector, a0, a1, "join")
        nh = clutch_flank_half(a0 - tip_u + 0.01, P.V05_CLUTCH_TIP)
        nub = [(-nh, a0 + 0.1), (nh, a0 + 0.1), (nh, a0 - 0.01), (P.V05_CLUTCH_TIP / 2, tip_u), (-P.V05_CLUTCH_TIP / 2, tip_u), (-nh, a0 - 0.01)]
        radial_ridge(s, b, arm["nub"], r_in, r_out, nub, "join")
    x0, x1 = sorted((pto_u(min(face_u - 0.2, a1 + 0.1)), pto_u(end_u - 0.1)))
    s.cut_prism(b, {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(AUX_Y, PTO_Z, *P.V05_N20_D_BORE)], t=x1 - x0)

    b = "pto_clutch_cap"
    s.cyl_x(b, AUX_Y, PTO_Z, 2 * P.V05_CLUTCH_CAP_R, pto_u(P.V05_CLUTCH_U_CAP - P.V05_CLUTCH_CAP_T), pto_u(P.V05_CLUTCH_U_CAP), color=PRINTED, group=g)
    s.cyl_x(b, AUX_Y, PTO_Z, 2 * (P.V05_CLUTCH_STEP_R + 0.05), pto_u(P.V05_CLUTCH_U_CAP - P.V05_CLUTCH_CAP_T - 0.1), pto_u(P.V05_CLUTCH_U_CAP + 0.1), op="cut")


def check_clutch() -> None:
    gt = P.V05_GEAR_T
    face_u = (P.V05_AUX_FACE_X - PTO_X) * P.V05_AUX_DIR
    r_out = P.V05_CLUTCH_R + P.V05_CLUTCH_ARM_W / 2
    if P.V05_CLUTCH_U_ARM1 + P.V05_CLUTCH_DEPTH > face_u - 0.1:
        raise SystemExit("PTO clutch arms hit the aux motor face when they flex: thin V05_CLUTCH_ARM_T or move V05_CLUTCH_U_WEB")
    if P.V05_CLUTCH_U_ARM1 > gt / 2:
        raise SystemExit("PTO clutch arms stick out of the gear ring: move V05_CLUTCH_U_WEB")
    if P.V05_CLUTCH_RING_IN_R - r_out < 0.2:
        raise SystemExit("PTO clutch arms rub the gear ring: shrink V05_CLUTCH_R or V05_CLUTCH_ARM_W")
    root = P.G_MOD * (P.V05_PTO_TEETH / 2 - 1.25)
    if root - P.V05_CLUTCH_RING_IN_R < 1.8:
        raise SystemExit(f"PTO gear ring is {root - P.V05_CLUTCH_RING_IN_R:.2f} mm thick under its teeth (needs 1.8)")
    if P.V05_CLUTCH_U_WEB - (-gt / 2) - P.V05_CLUTCH_DEPTH - 2 * P.V05_CLUTCH_CLR < 1.5:
        raise SystemExit("PTO gear web is under 1.5 mm thick under the clutch grooves: move V05_CLUTCH_U_WEB")
    width = 2 * clutch_flank_half(P.V05_CLUTCH_DEPTH + 2 * P.V05_CLUTCH_CLR, P.V05_CLUTCH_TIP + 2 * P.V05_CLUTCH_CLR)
    if width < 0.9:
        raise SystemExit(f"PTO clutch grooves are {width:.2f} mm wide, too fine to print: flatten V05_CLUTCH_FLANK or deepen V05_CLUTCH_DEPTH")
    pitch = 360.0 / P.V05_CLUTCH_GROOVES
    angs = P.v05_clutch_angles()
    if any(abs(((a["nub"] - angs[0]["nub"]) / pitch) - round((a["nub"] - angs[0]["nub"]) / pitch)) > 1e-6 for a in angs):
        raise SystemExit("PTO clutch arms do not all land in grooves together: V05_CLUTCH_GROOVES must be a multiple of V05_CLUTCH_ARMS")
    gap = 360.0 / P.V05_CLUTCH_ARMS - (angs[0]["end"] - angs[0]["spoke"] + math.degrees(math.asin(P.V05_CLUTCH_SPOKE_W / 2 / P.V05_CLUTCH_R)))
    if math.radians(gap) * (P.V05_CLUTCH_R - P.V05_CLUTCH_ARM_W / 2) < 0.6:
        raise SystemExit("PTO clutch arms crowd the next spoke: shorten V05_CLUTCH_ARC")
    if P.V05_CLUTCH_CAP_R < P.V05_PTO_HUB_D / 2 + P.V05_CLUTCH_BORE_CLR + 1.0:
        raise SystemExit("PTO clutch cap overlaps the gear web by under 1 mm: widen V05_CLUTCH_CAP_R")
    if PTO_Z - r_out - PZ1 < 0.2:
        raise SystemExit("PTO clutch arms reach the PCB: shrink V05_CLUTCH_R")


GOLD = "#d4af37"


def emit_aux_pogos(s: Script, mx0: float, mx1: float) -> None:
    """Two lugs on the aux motor's rear cap and the two tall pogo contacts they rest on (pogos are soldered to the PCB, so group pcb_parts)."""
    dx = P.V05_AUX_DIR
    cap = mx1 if dx > 0 else mx0
    lt, lh, ll, pitch = P.V05_LUG
    pg = P.V05_AUX_POGO
    lug_bottom = PTO_Z - lh / 2
    x = cap + dx * P.V05_POGO_BACK
    for i, sy in enumerate((1, -1)):
        y = AUX_Y + sy * pitch / 2
        a, b = sorted((cap - dx * 0.01, cap + dx * ll))
        s.box("n20_aux", a, y - lt / 2, PTO_Z - lh / 2, b, y + lt / 2, PTO_Z + lh / 2, op="join")
        name = "pogo_aux_" + "ab"[i]
        s.cyl_z(name, x, y, pg["flange_d"], PZ1, PZ1 + pg["flange_t"], color=GOLD, group="pcb_parts")
        s.cyl_z(name, x, y, pg["barrel_d"], PZ1 + pg["flange_t"] - 0.01, PZ1 + pg["barrel_top"], op="join")
        s.cyl_z(name, x, y, pg["plunger_d"], PZ1 + pg["barrel_top"] - 0.01, lug_bottom - 0.02, op="join")


def emit_drive_pogos(s: Script, side: int, xm: float, pre: str, tag: str) -> None:
    """Two lugs on a drive motor's rear cap (toward the centreline) and the two C2826549 pogo contacts under them.
    Pogo centres match pcb/gen.py pogo_layout(); pogos are soldered to the PCB, so group pcb_parts."""
    lt, lh, ll, pitch = P.V05_LUG
    pg = P.V05_DRIVE_POGO
    cap = side * (P.V05_DRIVE_MOTOR_FACE_Y - P.N20_GB - P.N20_CAN)
    y = cap - side * P.V05_POGO_BACK
    lug_bottom = MZ - lh / 2
    motor = f"n20_{pre}{tag}"
    ya, yb = sorted((cap + side * 0.01, cap - side * ll))
    for i, sx in enumerate((1, -1)):
        x = xm + sx * pitch / 2
        s.box(motor, x - lt / 2, ya, MZ - lh / 2, x + lt / 2, yb, MZ + lh / 2, op="join")
        name = f"pogo_{pre}{tag}_" + "ab"[i]
        s.cyl_z(name, x, y, pg["flange_d"], PZ1, PZ1 + pg["flange_t"], color=GOLD, group="pcb_parts")
        s.cyl_z(name, x, y, pg["barrel_d"], PZ1 + pg["flange_t"] - 0.01, PZ1 + pg["barrel_top"], op="join")
        s.cyl_z(name, x, y, pg["plunger_d"], PZ1 + pg["barrel_top"] - 0.01, lug_bottom - 0.02, op="join")


def emit_battery(s: Script) -> None:
    hl = P.V05_CELL_L / 2
    for i, cx in enumerate(cell_x()):
        s.cyl_y(f"cell_{i}", cx, P.V05_CELL_Z, P.V05_CELL_D, -hl, hl, color=CELL, group="battery")
        for sy in (1, -1):
            b = f"cell_clip_{i}_{tag_of(sy)}"
            y0, y1 = sorted((sy * (hl + 0.1), sy * P.V05_CELL_CLIP_Y1))
            hx = P.V05_CELL_CLIP_HALF_X
            s.box(b, cx - hx, y0, PZ1, cx + hx, y1, P.V05_CELL_CLIP_Z1, color=STEEL, group="pcb_parts")


def check_cells() -> None:
    xs = cell_x()
    worst = min(b - a for a, b in zip(xs, xs[1:])) - 2 * (P.V05_CELL_CLIP_HALF_X + P.V05_CELL_CLIP_TOL)
    if worst < P.V05_CELL_CLIP_GAP_MIN:
        raise SystemExit(f"neighbouring cell clips can come within {worst:.2f} mm and short the cells (needs {P.V05_CELL_CLIP_GAP_MIN}): widen V05_CELL_PITCH")
    r = P.V05_CELL_D / 2
    for name, end, radius in (("hub", P.V05_PTO_HUB_END_X, P.V05_CLUTCH_STEP_R), ("shaft", P.V05_AUX_SHAFT_TIP_X, 1.5)):
        cell_edge = max(xs) + math.sqrt(max(r * r - max(PTO_Z - radius - P.V05_CELL_Z, 0.0) ** 2, 0.0))
        if end - cell_edge < P.V05_CELL_CLR:
            raise SystemExit(f"the add-on motor {name} ends {end - cell_edge:.2f} mm from the front cell (needs {P.V05_CELL_CLR}): widen V05_AUX_FACE_GAP")


def hitch_ramp_clearance(slope: float) -> float:
    n = (math.sin(slope), math.cos(slope))
    k = n[0] * X_REAR + n[1] * (AX + P.V05_LIFT) - P.V05_WHEEL_D / 2
    return n[0] * (P.V05_HITCH_PIN_X - P.V05_HITCH_TONGUE_HALF_Y) + n[1] * (DZ0 + P.V05_LIFT) - k


def hitch_plate_notch(z0: float) -> Rect:
    w = P.V05_HITCH_TONGUE_HALF_Y + P.V05_HITCH_PLATE_CLR
    return (-w, z0 - 1.0, w, DZ1 + P.V05_HITCH_PLATE_CLR)


def ui_cutouts() -> List[Rect]:
    y0, y1, z0, z1 = P.V05_UI_CHANNEL
    hy, top = P.V05_UI_FINGER
    return [(y0, z0, y1, z1), (-hy, z0, hy, top)]


def finger_plate_notch(z0: float) -> Rect:
    hy, top = P.V05_UI_FINGER
    return (-hy, z0 - 1.0, hy, top)


def ui_parts() -> List[Tuple[str, float, float, float, float, str]]:
    out = [(f"led_{i}", y, 0.85, 0.9, 0.6, LED_G if i == 0 else LED_A) for i, y in enumerate((P.V05_UI_POWER_LED_Y,) + P.V05_UI_CH_LED_Y)]
    out.append(("ch_button", P.V05_UI_BUTTON_Y, 1.75, P.V05_UI_BUTTON_DEPTH, 2.9, "#444444"))
    out.append(("power_switch", P.V05_UI_SWITCH_Y, 3.35, 2.9, 2.0, "#444444"))
    return out


def check_ui() -> None:
    y0, y1, z0, z1 = P.V05_UI_CHANNEL
    hy, top = P.V05_UI_FINGER
    m = P.V05_UI_MARGIN
    parts = sorted(ui_parts(), key=lambda p: p[1])
    for name, y, h, _, tall, _ in parts:
        if y - h < y0 + m or y + h > y1 - m or PZ1 + tall > z1 - m:
            raise SystemExit(f"{name} is not inside the rear-wall channel with {m} mm to spare: move it or widen V05_UI_CHANNEL")
    for (a, ya, ha, *_), (b, yb, hb, *_) in zip(parts, parts[1:]):
        if yb - hb - (ya + ha) < 0.2:
            raise SystemExit(f"{a} and {b} overlap on the PCB edge: respace the V05_UI_* positions")
    for name, y, h, *_ in parts:
        if name == "ch_button" and abs(y) + h > hy - 2.0:
            raise SystemExit("CH button is not inside the finger opening with 2 mm to spare: move it towards y 0")
    if top < z1 or DZ0 - top < 3.0:
        raise SystemExit("finger opening must reach above the channel and leave 3 mm of wall under the deck")
    for name, y, h, *_ in parts:
        if any(-EX0 < x0 < -EX0 + 5.0 and y + h > b0 and y - h < b1 for x0, b0, _, b1 in P.v05_latch_slots()):
            raise SystemExit(f"{name} sits on the thin strip of PCB beside a motor-latch slot: move it past the slot")
    f = P.V05_DRIVE_MOTOR_FACE_Y
    lw = P.V05_CLIP_LEG
    blocks = [(X_REAR - 6.0, (f - P.N20_GB - P.N20_CAN, f)), (X_REAR - 6.0, (-f, -(f - P.N20_GB - P.N20_CAN)))]
    blocks += [(X_REAR - 6.05 - lw, P.V05_MOTOR_CLIP_Y[side]) for side in (1, -1)]
    for name, y, h, depth, *_ in parts:
        for x0, (b0, b1) in blocks:
            if y + h > b0 and y - h < b1 and UI_FACE_X + 0.1 + depth > x0 - P.V05_UI_MOTOR_CLR:
                raise SystemExit(f"{name} reaches within {P.V05_UI_MOTOR_CLR} mm of a drive motor or its clip: use a shallower part or move it")
    tab = min(P.V05_PCB_END_TABS_Y[-1], key=abs)
    if abs(tab) - (TAB + C) / 2 - max(abs(y0), hy) < 1.5:
        raise SystemExit("rear-wall channel leaves under 1.5 mm of wood beside the PCB tab window")


def antenna_strip() -> Rect:
    x0, y0, x1, y1, _ = P.V05_RADIO_BOX
    d = P.V05_ANTENNA_DEPTH
    return (x0, y0, x1, y0 + d) if abs(y0) > abs(y1) else (x0, y1 - d, x1, y1)


def check_antenna() -> None:
    a0, b0, a1, b1 = antenna_strip()
    if abs(max(abs(b0), abs(b1)) - (WY - P.V05_PCB_CLR)) > 0.5:
        raise SystemExit("radio module must sit on the PCB's long edge with its antenna end outward: move V05_RADIO_BOX")
    for (x0, y0, x1, y1), top in tall_parts():
        if top - PZ1 < P.V05_ANTENNA_TALL:
            continue
        d = math.hypot(max(x0 - a1, 0, a0 - x1), max(y0 - b1, 0, b0 - y1))
        if d < P.V05_ANTENNA_CLR:
            raise SystemExit(f"a part {top - PZ1:.1f} mm tall at x {x0:.1f}..{x1:.1f}, y {y0:.1f}..{y1:.1f} is {d:.1f} mm from the radio antenna (needs {P.V05_ANTENNA_CLR}): move V05_RADIO_BOX or the part")


def check_hitch(slope: float) -> None:
    clr = hitch_ramp_clearance(slope)
    if clr < P.V05_HITCH_RAMP_CLR:
        raise SystemExit(f"deck hitch clears a {math.degrees(slope):.1f} deg ramp by only {clr:.2f} mm behind the rear wheels: shorten the tongue")
    if P.V05_HITCH_TONGUE_HALF_Y - P.V05_HITCH_PIN_HOLE / 2 < 3.0:
        raise SystemExit("deck hitch tongue leaves under 3 mm of wood round the pin hole")


def led_view_probes() -> List[Tuple[str, Tuple[float, float, float], Tuple[float, float, float]]]:
    out = []
    for i, y in enumerate((P.V05_UI_POWER_LED_Y,) + P.V05_UI_CH_LED_Y):
        for e in P.V05_LED_VIEW_ELEV_DEG:
            for a in P.V05_LED_VIEW_YAW_DEG:
                er, ar = math.radians(e), math.radians(a)
                d = (-math.cos(er) * math.cos(ar), math.cos(er) * math.sin(ar), math.sin(er))
                out.append((f"led_view_{i}_e{e:.0f}_y{a:+.0f}", (-EX1 - 0.25 - P.V05_LED_VIEW_D / 2, y, P.V05_UI_LED_Z), d))
    return out


def emit_ui(s: Script) -> None:
    g = "pcb_parts"
    for name, y, hy, depth, tall, color in ui_parts():
        s.box(name, UI_FACE_X + 0.1, y - hy, PZ1, UI_FACE_X + 0.1 + depth, y + hy, PZ1 + tall, color=color, group=g)
    for i, (x0, y0, x1, y1, h) in enumerate(P.V05_IC_BOXES):
        s.box(f"pcb_ic_{i}", x0, y0, PZ1, x1, y1, PZ1 + h, color=IC, group=g)
    x0, y0, x1, y1, h = P.V05_RADIO_BOX
    s.box("pcb_radio", x0, y0, PZ1, x1, y1, PZ1 + h, color=IC, group=g)


def build(s: Script, tracked: bool = False, awd: bool = False) -> None:
    emit_wood(s)
    emit_drivetrain(s, tracked, awd)
    emit_battery(s)
    emit_ui(s)
