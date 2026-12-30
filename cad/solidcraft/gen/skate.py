import math
from typing import List, Optional, Sequence, Tuple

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
X_REAR, X_FRONT = P.V05_X_REAR, P.V05_X_FRONT
MOTOR_XS = (X_REAR, X_FRONT)
Rect = Tuple[float, float, float, float]
Pt2 = Tuple[float, float]


def ys(side: int, a: float, b: float):
    return (side * a, side * b) if side > 0 else (side * b, side * a)


def tag_of(side: int) -> str:
    return "left" if side > 0 else "right"


def cell_x() -> Tuple[float, ...]:
    return P.V05_CELL_X


def cell_openings() -> List[Rect]:
    hy = P.V05_CELL_OPENING_HALF_Y
    return [(x0, -hy, x1, hy) for x0, x1 in P.V05_CELL_OPENINGS_X]


def corner_rects(xm: float, a: float, b: float) -> List[Rect]:
    x0, x1 = across(xm, a, b)
    return [(x0, y0, x1, y1) for y0, y1 in (ys(side, P.V05_CORNER_Y0, WY) for side in (1, -1))]


def tall_parts() -> List[Tuple[Rect, float]]:
    out: List[Tuple[Rect, float]] = []
    for side in (1, -1):
        f = P.V05_DRIVE_MOTOR_FACE_Y
        for xm in MOTOR_XS:
            y0, y1 = ys(side, f - P.N20_GB - P.N20_CAN, f)
            out.append(((xm - 6.0, y0, xm + 6.0, y1), MZ + 5.0))
    for xm in MOTOR_XS:
        out += [(rc, P.V05_CORNER_Z1) for rc in corner_rects(xm, *P.V05_CORNER_X)]
        for a, b in P.V05_BRIDGE_RIBS["rear" if xm < 0 else "front"]:
            x0, x1 = across(xm, a, b)
            out.append(((x0, -WY, x1, WY), P.V05_CORNER_Z1))
    mx0, mx1 = aux_motor_xs()
    out.append(((mx0, AUX_Y - 6.0, mx1, AUX_Y + 6.0), PTO_Z + 5.0))
    cw = P.N20_W / 2 + P.V05_AUX_CRADLE_WALL + 0.05
    out.append(((P.V05_AUX_CRADLE_X[0], AUX_Y - cw, P.V05_AUX_CRADLE_X[1], AUX_Y + cw), PTO_Z + 4.0))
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
    limit = P.V05_PIN_LIMIT_Z
    return [rc for rc, top in tall_parts() if top > limit]


def pcb() -> Flat:
    f = Flat("pcb", "PCB", kit="pcb")
    f.add_rects, f.cut_rects = P.v05_pcb_rects()
    f.holes += [(x, y, P.V05_M3_CLEAR) for x, y in P.v05_board_holes()]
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
    for x in MOTOR_XS:
        f.holes.append((x, AX, P.V05_WALL_AXLE_HOLE))
        f.holes += [(sx, sz, P.V05_M3_CLEAR) for sx, sz in corner_screws(x)]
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
    """Seven discs a wheel, from the car outwards: three open rings round the bearing, two on the hub's hex, two over the screw's pocket."""
    hexed = ([], [g2.hexagon(0.0, 0.0, P.V05_HUB_AF + P.V05_SPROCKET_BORE_CLR)])
    ring = ([(0.0, 0.0, P.V05_WOOD_WHEEL_RING_D)], [])
    pocket = ([(0.0, 0.0, P.V05_WHEEL_POCKET_D)], [])
    out = []
    for name, code, d, (holes, cuts), qty in (("wood_wheel_flange_in", "WH-FI", P.V05_WOOD_WHEEL_FLANGE_D, ring, 4), ("wood_wheel_ring", "WH-RING", P.V05_RIM_D, ring, 8),
                                             ("wood_wheel_core", "WH-CORE", P.V05_RIM_D, hexed, 8), ("wood_wheel_cover", "WH-COVER", P.V05_RIM_D, pocket, 4),
                                             ("wood_wheel_flange_out", "WH-FO", P.V05_WOOD_WHEEL_FLANGE_D, pocket, 4)):
        f = Flat(name, code, qty=qty, kit="wood_wheels")
        f.add_hulls.append(([(0.0, 0.0, d / 2)], ()))
        f.holes += holes
        f.cut_polys += cuts
        out.append(f)
    return out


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


def y_frame(y1: float) -> dict:
    return {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}


def y_prism(s: Script, body: str, side: int, loops: Sequence[Sequence[Pt2]], a: float, b: float, op: str = "join", color: str = PRINTED, group: Optional[str] = None) -> None:
    y0, y1 = ys(side, a, b)
    if op == "new":
        s.prism(body, y_frame(y1), loops, t=y1 - y0, color=color, group=group)
    elif op == "join":
        s.join_prism(body, y_frame(y1), loops, t=y1 - y0)
    else:
        s.cut_prism(body, y_frame(y1), loops, t=y1 - y0)


def corner_screws(x: float) -> List[Pt2]:
    dx, z = P.V05_CORNER_SCREW
    return [(x - dx, z), (x + dx, z)]


def flange_loop(x: float) -> List[Pt2]:
    r, rs = P.V05_CORNER_FLANGE_R
    return g2.hull_shape([(x, AX, r)] + [(sx, sz, rs) for sx, sz in corner_screws(x)])


def hub_hex(s: Script, body: str, side: int, x: float) -> None:
    y_prism(s, body, side, [g2.hexagon(x, AX, P.V05_HUB_AF)], P.V05_HUB_SHOULDER_Y - 0.01, P.V05_HUB_END_Y)


def emit_drive_hub(s: Script, side: int, body: str, x: float, group: Optional[str] = None, lego_end: bool = False) -> None:
    c0, c1 = P.V05_HUB_COLLAR_Y
    s.cyl_y(body, x, AX, P.V05_HUB_COLLAR_D, side * c0, side * c1, group=group)
    s.cyl_y(body, x, AX, P.V05_HUB_JOURNAL_D, side * (c1 - 0.01), side * P.V05_HUB_SHOULDER_Y, op="join")
    if lego_end:
        cross = [g2.rect_pts(x + a, AX + b, x + c, AX + d) for a, b, c, d in g2.lego_cross_rects(4.75, 1.75)]
        for arm in cross:
            y_prism(s, body, side, [arm], P.V05_HUB_SHOULDER_Y - 0.01, P.V05_WHEEL_Y[1] + 4.0)
    else:
        hub_hex(s, body, side, x)
    face = P.V05_DRIVE_MOTOR_FACE_Y
    d, depth = P.V05_HUB_BOSS_RELIEF
    s.cyl_y(body, x, AX, d, side * (c0 - 0.1), side * (face + depth), op="cut")
    y_prism(s, body, side, [g2.d_shape(x, MZ, *P.V05_DRIVE_D_BORE)], c0 - 0.1, face + P.N20_SHAFT + 0.25, op="cut")
    if not lego_end:
        d, y0 = P.V05_HUB_TAP
        s.cyl_y(body, x, AX, d, side * y0, side * (P.V05_HUB_END_Y + 0.1), op="cut")


def emit_front_hub(s: Script, side: int, body: str, x: float, group: str) -> None:
    s.cyl_y(body, x, AX, P.V05_FRONT_HUB_D, side * P.V05_FRONT_HUB_Y0, side * P.V05_HUB_SHOULDER_Y, group=group)
    hub_hex(s, body, side, x)
    s.cyl_y(body, x, AX, P.V05_AXLE_SCREW_RUN, side * (P.V05_FRONT_HUB_Y0 - 0.1), side * (P.V05_HUB_END_Y + 0.1), op="cut")


def emit_corner(s: Script, side: int, body: str, x: float, group: str, driven: bool, tag: str) -> None:
    """The plate bolted outside the wall: a bearing tube for a driven hub, or the solid post that holds a free wheel's axle screw."""
    y0, y1 = HW, HW + P.V05_CORNER_FLANGE_T
    y_prism(s, body, side, [flange_loop(x)], y0, y1, "new", group=group)
    if driven:
        s.cyl_y(body, x, AX, P.V05_BEARING_D, side * (y1 - 0.01), side * P.V05_BEARING_Y1, op="join")
        s.cyl_y(body, x, AX, P.V05_HUB_JOURNAL_D + P.V05_BEARING_CLR, side * (y0 - 0.1), side * (P.V05_BEARING_Y1 + 0.1), op="cut")
    else:
        s.cyl_y(body, x, AX, P.V05_HUB_COLLAR_D, side * WY, side * (y0 + 0.01), op="join")
        s.cyl_y(body, x, AX, P.V05_AXLE_SCREW_FIXED, side * (WY - 0.1), side * (y1 + 0.1), op="cut")
    for i, (sx, sz) in enumerate(corner_screws(x)):
        s.cyl_y(body, sx, sz, P.V05_M3_CLEAR, side * (y0 - 0.1), side * (y1 + 0.1), op="cut")
        d, h = P.V05_M3_HEAD
        screw_y(s, f"wall_screw_{tag}_{'ab'[i]}", side, sx, sz, y1, P.V05_CORNER_SCREW_LEN, P.V05_M3_TAP - 0.05, d, h, group)


def screw_y(s: Script, body: str, side: int, x: float, z: float, seat: float, length: float, d: float, head_d: float, head_h: float, group: str) -> None:
    s.cyl_y(body, x, z, head_d, side * seat, side * (seat + head_h), color=STEEL, group=group)
    s.cyl_y(body, x, z, d, side * (seat - length), side * (seat + 0.01), op="join")


def emit_wheel_screw(s: Script, side: int, x: float, driven: bool, tag: str, group: str) -> None:
    seat = P.V05_HUB_END_Y + (0.0 if driven else P.V05_FRONT_AXLE_PLAY)
    d, t = P.V05_AXLE_WASHER
    b = f"axle_washer_{tag}"
    s.cyl_y(b, x, AX, d, side * seat, side * (seat + t), color=STEEL, group=group)
    s.cyl_y(b, x, AX, P.V05_AXLE_SCREW_D + 0.3, side * (seat - 0.1), side * (seat + t + 0.1), op="cut")
    hd, hh = P.V05_AXLE_SCREW_HEAD
    shank = P.V05_HUB_TAP[0] - 0.05 if driven else P.V05_AXLE_SCREW_D
    screw_y(s, f"axle_screw_{tag}", side, x, AX, seat + t, P.V05_AXLE_SCREW_LEN["rear" if driven else "front"], shank, hd, hh, group)


def across(xm: float, a: float, b: float) -> Tuple[float, float]:
    """x range of a span measured from a motor's centre, positive towards the nearest end wall."""
    out = 1.0 if xm > 0 else -1.0
    x0, x1 = sorted((xm + out * a, xm + out * b))
    return x0, x1


def tap_corner(s: Script, body: str, side: int, x: float) -> None:
    for sx, sz in corner_screws(x):
        s.cyl_y(body, sx, sz, P.V05_M3_TAP, side * (P.V05_CORNER_Y0 - 0.1), side * (WY + 0.1), op="cut")


def emit_motor_bridge(s: Script, pos: str, xm: float) -> None:
    """One solid bridge over both motors of an axle, bolted through both side walls."""
    b, g = f"motor_bridge_{pos}", f"motor_bridge_{pos}"
    yw = WY - P.V05_WALL_CLR
    half = P.N20_W / 2 + P.V05_MOTOR_CLR
    roof = MZ + P.N20_H / 2 + P.V05_MOTOR_CLR
    foot = PZ1 + 0.1
    top = P.V05_CORNER_Z1
    inner, outer = P.V05_CORNER_X
    x0, x1 = across(xm, P.V05_BRIDGE_INNER[pos], outer)
    s.box(b, x0, -yw, roof, x1, yw, P.V05_BRIDGE_TOP_Z, group=g)
    for a, c in P.V05_BRIDGE_RIBS[pos]:
        x0, x1 = across(xm, a, c)
        s.box(b, x0, -yw, roof + 0.1, x1, yw, top, op="join")
    leg0, leg1 = across(xm, half, half + P.V05_BRIDGE_LEG)
    ny, nz = P.V05_BRIDGE_NOTCH
    wall_t, wall_y1, wall_z = P.V05_BRIDGE_CELL_WALL
    post_w, post_y0 = P.V05_BRIDGE_POST[pos]
    c0, c1 = across(xm, -half, -half - wall_t)
    p0, p1 = across(xm, -half, -half - post_w)
    x0, x1 = across(xm, inner, outer)
    for side in (1, -1):
        s.box(b, x0, side * P.V05_CORNER_Y0, roof, x1, side * yw, top, op="join")
        s.box(b, leg0, side * P.V05_BRIDGE_Y0, foot, leg1, side * ny, roof + 0.1, op="join")
        s.box(b, leg0, side * (ny - 0.1), nz, leg1, side * yw, roof + 0.1, op="join")
        s.box(b, p0, side * post_y0, foot, p1, side * yw, top, op="join")
        if pos == "rear":
            s.box(b, c0, side * P.V05_BRIDGE_Y0, wall_z, c1, side * wall_y1, roof + 0.1, op="join")
            s.box(b, c0, side * (wall_y1 - 0.1), wall_z, c1, side * (post_y0 + 0.1), roof + 0.1, op="join")
        tap_corner(s, b, side, xm)
    hy, hx, z0 = P.V05_BRIDGE_STOP
    s.box(b, xm - hx, -hy, z0, xm + hx, hy, roof + 0.1, op="join")


def emit_front_beam(s: Script) -> None:
    """The bar between the front wheels: it holds both axle screws' lock nuts and is bolted through both side walls."""
    b = g = "front_beam"
    yw = WY - P.V05_WALL_CLR
    y0 = P.V05_CORNER_Y0
    s.box(b, P.V05_BEAM_X[0], -y0 - 1.0, P.V05_BEAM_Z[0], P.V05_BEAM_X[1], y0 + 1.0, P.V05_BEAM_Z[1], group=g)
    for a, c in P.V05_BEAM_RIBS:
        s.box(b, a, -y0 - 1.0, P.V05_BEAM_Z[1] - 0.1, c, y0 + 1.0, P.V05_CORNER_Z1, op="join")
    x0, x1 = (X_FRONT + d for d in P.V05_BEAM_CORNER_X)
    af, depth = P.V05_AXLE_NUT
    for side in (1, -1):
        s.box(b, x0, side * y0, P.V05_BEAM_FOOT_Z, x1, side * yw, P.V05_CORNER_Z1, op="join")
        s.cyl_y(b, X_FRONT, AX, P.V05_AXLE_SCREW_FIXED, side * (y0 - 0.1), side * (yw + 0.1), op="cut")
        tap_corner(s, b, side, X_FRONT)
    s.cut_prism(b, y_frame(y0 + depth + 0.1), [g2.hexagon(X_FRONT, AX, af + P.V05_AXLE_NUT_CLR)], t=2 * (y0 + depth + 0.1))
    for side in (1, -1):
        n = f"axle_nut_{tag_of(side)}"
        y_prism(s, n, side, [g2.hexagon(X_FRONT, AX, af)], y0 + 0.05, y0 + 0.05 + depth, "new", STEEL, g)
        s.cyl_y(n, X_FRONT, AX, P.V05_AXLE_SCREW_D + 0.05, side * y0, side * (y0 + depth + 0.1), op="cut")


def emit_wheels(s: Script, side: int, tracked: bool) -> None:
    tag = tag_of(side)
    g = "wheels_" + tag
    for x, pos in ((X_REAR, "rear"), (X_FRONT, "front")):
        if tracked:
            sprocket(s, f"sprocket_{pos}_{tag}", side, x, g)
        else:
            tyre_wheel(s, f"wheel_{pos}_{tag}", side, x, g)


def tyre_wheel(s: Script, b: str, side: int, x: float, g: str) -> None:
    w0, w1 = P.V05_WHEEL_Y
    wm = 0.5 * (w0 + w1)
    inner = P.V05_WHEEL_D - 2 * (P.V05_TREAD_H + P.V05_TREAD_RING_T)
    s.cyl_y(b, x, AX, P.V05_WHEEL_D - 2 * (P.V05_TREAD_H + P.V05_TREAD_ROOT_CLR), side * w0, side * w1, color=TPU, group=g)
    y_prism(s, b, side, [tread_outline(x, AX, -math.pi / 2)], wm - P.V05_TREAD_LUG_W / 2, wm + P.V05_TREAD_LUG_W / 2)
    wheel_centre(s, b, side, x, inner, P.V05_WHEEL_BORE_CLR)


def wheel_centre(s: Script, b: str, side: int, x: float, inner: float, bore_clr: float) -> None:
    """The cup over the bearing, its face and ribs, the hex socket for the hub and the pocket that sinks the screw head."""
    w0, w1 = P.V05_WHEEL_Y
    y0, y1 = P.V05_WHEEL_BOSS_Y
    s.cyl_y(b, x, AX, inner, side * (w0 - 0.1), side * (w1 - P.V05_WHEEL_FACE_T), op="cut")
    s.cyl_y(b, x, AX, P.V05_WHEEL_BOSS_D, side * y0, side * w1, op="join")
    wheel_ribs(s, b, side, x, inner / 2)
    y_prism(s, b, side, [g2.hexagon(x, AX, P.V05_HUB_AF + bore_clr)], y0 - 0.1, y1 + 0.1, op="cut")
    s.cyl_y(b, x, AX, P.V05_WHEEL_POCKET_D, side * y1, side * (w1 + 0.1), op="cut")


def wheel_ribs(s: Script, body: str, side: int, x: float, r1: float) -> None:
    n, h = P.V05_WHEEL_RIBS, P.V05_WHEEL_RIB_T / 2
    r0 = P.V05_WHEEL_BOSS_D / 2 - 1.0
    r1 += 1.0
    ribs = []
    for k in range(n):
        c, q = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
        ribs.append([(x + r * c - w * q, AX + r * q + w * c) for r, w in ((r0, -h), (r1, -h), (r1, h), (r0, h))])
    y_prism(s, body, side, ribs, P.V05_WHEEL_BOSS_Y[0], P.V05_WHEEL_Y[1] - P.V05_WHEEL_FACE_T + 0.1)
    d = P.V05_WHEEL_FACE_HOLE
    r = (P.V05_WHEEL_BOSS_D / 2 + r1 - 1.0) / 2
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        s.cyl_y(body, x + r * math.cos(a), AX + r * math.sin(a), d, side * (P.V05_WHEEL_Y[1] - P.V05_WHEEL_FACE_T - 0.1), side * (P.V05_WHEEL_Y[1] + 0.1), op="cut")


def tread_outline(cx: float, cz: float, phase: float) -> List[Tuple[float, float]]:
    n = P.V05_TREAD_LUGS
    r1 = P.V05_WHEEL_D / 2
    r0 = r1 - P.V05_TREAD_H - P.V05_TREAD_ROOT_CLR - 0.1
    pitch = 2 * math.pi / n
    hb, ht = (f * pitch / 2 for f in P.V05_TREAD_LUG_FRAC)
    pts: List[Tuple[float, float]] = []
    for k in range(n):
        c = phase + k * pitch
        prof = [(c - hb, r0), (c - ht, r1), (c, r1), (c + ht, r1), (c + hb, r0)]
        prof += [(c + hb + i * (pitch - 2 * hb) / 4, r0) for i in (1, 2, 3)]
        pts += [(cx + r * math.cos(a), cz + r * math.sin(a)) for a, r in prof]
    return pts


def arc_pts(c: Pt2, r: float, a0: float, a1: float, n: int) -> List[Pt2]:
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def link_bore_u() -> float:
    return P.V05_TRACK_PITCH - P.V05_LINK_TAKEUP


def link_root() -> List[Pt2]:
    r, out = P.V05_LINK_ROOT, P.V05_LINK_OUT
    return [(-r, 0.0), (-r, out - 1.0), (1.4 - r, out), (P.V05_TRACK_PITCH - P.V05_LINK_GAP, out), (P.V05_TRACK_PITCH - P.V05_LINK_GAP, 0.0)]


def link_hook() -> List[Pt2]:
    u, out, r = link_bore_u(), P.V05_LINK_OUT, P.V05_LINK_HOOK_R
    m, br, top = P.V05_LINK_MOUTH, P.V05_LINK_BORE_R, -P.V05_LINK_HOOK_TOP
    lip = math.degrees(math.asin(m / br))
    bore = arc_pts((u, 0.0), br, -90.0 + lip, 270.0 - lip, 40)
    return [(P.V05_LINK_NOTCH, out), (u + 0.58, out), (u + 2.35, out - 0.5), (u + r, out - 2.0), (u + r, top), (u + m, top)] + bore + [(u - m, top), (u - r + 0.4, top), (P.V05_LINK_NOTCH + 0.6, 0.0), (P.V05_LINK_NOTCH, 0.0)]


def link_flat_peg() -> List[Pt2]:
    r, f = P.V05_LINK_PEG_R, P.V05_LINK_PEG_FLAT
    a = math.degrees(math.asin(f / r))
    return arc_pts((0.0, 0.0), r, -a, a, 12) + arc_pts((0.0, 0.0), r, 180.0 - a, 180.0 + a, 12)


def link_reach() -> float:
    """How far a link's outermost corner stands from the axle as it rides round a track wheel."""
    p, r = P.V05_TRACK_PITCH, P.V05_TRACK_PITCH_R * math.cos(math.pi / P.V05_TRACK_TEETH)
    return max(math.hypot(u - p / 2, r + n) for u, n in link_root() + link_hook())


def link_corner_reach() -> float:
    """How far the outside corner of a hook stands from its bore's centre, along the diagonal its load runs across."""
    a = math.radians(45.0)
    return max((u - link_bore_u()) * math.cos(a) + n * math.sin(a) for u, n in link_hook())


def peg_half_width(turn: float) -> float:
    """Half the width a peg shows to its hook's mouth when it is turned this many degrees away from the angle that lets it out."""
    a = math.radians(turn)
    return max(abs(u * math.sin(a) + n * math.cos(a)) for u, n in link_flat_peg())


def check_track() -> None:
    p, rp = P.V05_TRACK_PITCH, P.V05_TRACK_PITCH_R
    if P.V05_LINK_PEG_FLAT + 0.1 > P.V05_LINK_MOUTH:
        raise SystemExit("a track link's peg does not pass its hook's mouth at any angle: open V05_LINK_MOUTH")
    for name, fold in (("folded in", P.V05_LINK_BEND["in"]), ("bent back", -P.V05_LINK_BEND["out"]), ("straight", 0.0)):
        catch = peg_half_width(90.0 - fold) - P.V05_LINK_MOUTH
        if catch < P.V05_LINK_LOCK:
            raise SystemExit(f"a track link {name} holds the next by {catch:.2f} mm (needs {P.V05_LINK_LOCK}): narrow V05_LINK_MOUTH")
    if P.V05_LINK_BEND["loop"] > P.V05_LINK_BEND["in"]:
        raise SystemExit("the track folds further round its wheels than the hooks hold: use more V05_TRACK_TEETH")
    slack = P.V05_LINK_BORE_R - P.V05_LINK_PEG_R - P.V05_LINK_TAKEUP
    if not 0.0 < slack < 0.02 * p:
        raise SystemExit(f"each track link pulls {slack:.3f} mm past its pitch: set V05_LINK_TAKEUP just under the hook's play")
    reach = max(math.hypot(u - link_bore_u(), n) for u, n in link_hook() if u > link_bore_u())
    if P.V05_LINK_NOTCH - reach < 0.3:
        raise SystemExit(f"a track hook reaches {reach:.2f} mm from its peg and hits the next link as they fold: widen V05_LINK_NOTCH")
    if link_reach() > P.V05_WHEEL_D / 2 + P.V05_TRACK_RISE + 0.01:
        raise SystemExit(f"the track's corners stand {link_reach():.2f} mm from the axle as they round a wheel, further than its tread: chamfer link_root and link_hook more")
    if P.V05_LINK_ZONES[0] - P.V05_SPROCKET_TOOTH_HALF_Y < 0.4:
        raise SystemExit("track wheel teeth are as wide as the links' pockets: narrow V05_SPROCKET_TOOTH_HALF_Y")
    if P.V05_LINK_POCKET - P.V05_SPROCKET_TOOTH_TIP[1] < 0.2:
        raise SystemExit("track wheel teeth touch the bottom of the links' pockets: lower V05_SPROCKET_TOOTH_TIP")
    if rp * math.cos(math.pi / P.V05_TRACK_TEETH) - P.V05_LINK_HOOK_TOP - P.V05_SPROCKET_RIM_R < 0.3:
        raise SystemExit("the track hooks rub the track wheel's rim: shrink V05_SPROCKET_RIM_R")


def track_link(s: Script, body: str, group: Optional[str]) -> None:
    """One link lying along x with its peg on the origin and its tread up. The peg's flats let it into a hook only while the two links stand square to each other."""
    z0, z1 = P.V05_LINK_ZONES
    h0, h1 = P.V05_LINK_HOOK_Y
    half = P.V05_TRACK_W / 2
    mid = sum(P.V05_TRACK_BAND_Y) / 2
    end = P.V05_TRACK_PITCH - P.V05_LINK_GAP
    root = link_root()
    out = P.V05_LINK_OUT

    def zone(loop: List[Pt2], a: float, b: float, op: str = "join") -> None:
        y_link(s, body, loop, mid + a, mid + b, op, group)
    zone(g2.rect_pts(P.V05_LINK_NOTCH, 0.0, end, out), -half, half, "new")
    zone(root, -z0, z0)
    zone(g2.rect_pts(P.V05_LINK_ROOT, -1.0, end + 0.1, P.V05_LINK_POCKET), -z0, z0, "cut")
    for sy in (1, -1):
        a, b = sorted((sy * z1, sy * half))
        zone(root, a, b)
        a, b = sorted((sy * h0, sy * h1))
        zone(link_hook(), a, b)
    zone(link_flat_peg(), -half, half)
    for a, b in ((-half, -z1), (-z0, z0), (z1, half)):
        s.cyl_y(body, 0.0, 0.0, 2 * P.V05_LINK_PEG_R, mid + a, mid + b, op="join")


def y_link(s: Script, body: str, loop: List[Pt2], y0: float, y1: float, op: str, group: Optional[str]) -> None:
    fr = y_frame(y1)
    if op == "new":
        s.prism(body, fr, [loop], t=y1 - y0, color=PRINTED, group=group)
    elif op == "join":
        s.join_prism(body, fr, [loop], t=y1 - y0)
    else:
        s.cut_prism(body, fr, [loop], t=y1 - y0)


def track_pegs() -> List[Pt2]:
    """Every peg's place round the loop, along the top towards the front, down, and back."""
    n, m, r = P.V05_TRACK_SPANS, P.V05_TRACK_TEETH // 2, P.V05_TRACK_PITCH_R
    p = P.V05_TRACK_PITCH
    out = [(X_REAR + p * i, AX + r) for i in range(n)]
    out += [(X_FRONT + r * math.sin(math.pi * i / m), AX + r * math.cos(math.pi * i / m)) for i in range(m)]
    out += [(X_FRONT - p * i, AX - r) for i in range(n)]
    out += [(X_REAR - r * math.sin(math.pi * i / m), AX - r * math.cos(math.pi * i / m)) for i in range(m)]
    return out


def link_name(side: int, k: int) -> str:
    return f"track_link_{tag_of(side)}_{k:02d}"


def emit_track(s: Script, side: int) -> None:
    tag = tag_of(side)
    pegs = track_pegs()
    mid = sum(P.V05_TRACK_BAND_Y) / 2
    first, apart = link_name(side, 0), 200.0
    track_link(s, first, "track_" + tag)
    s.cmd("solid.pattern.rectangular", bodies=[first], dir1=[1, 0, 0], count1=len(pegs), spacing1=apart, body_names=[link_name(side, k) for k in range(1, len(pegs))])
    for k, (x, z) in enumerate(pegs):
        nx, nz = pegs[(k + 1) % len(pegs)]
        c, q = (nx - x) / P.V05_TRACK_PITCH, (nz - z) / P.V05_TRACK_PITCH
        b = link_name(side, k)
        s.adopt(b, PRINTED, "track_" + tag)
        s.cmd("solid.move", bodies=[b], matrix=[c, 0, -q, x - c * apart * k, 0, 1, 0, 0.0 if side > 0 else -2 * mid, q, 0, c, z - q * apart * k])


def track_sweep(s: Script, side: int, lift: float) -> str:
    """Everything a turning track passes through: a link at every place round the loop at once."""
    body = f"track_sweep_{tag_of(side)}"
    y_prism(s, body, side, [g2.hull_shape([(x, AX + lift, link_reach()) for x in MOTOR_XS])], *P.V05_TRACK_BAND_Y, op="new", color=TPU)
    return body


def tooth_ring(cx: float, r_out: float) -> List[Pt2]:
    n, rp = P.V05_TRACK_TEETH, P.V05_TRACK_PITCH_R
    gr = P.V05_LINK_PEG_R + P.V05_SPROCKET_GULLET_CLR
    half, high = P.V05_SPROCKET_TOOTH_TIP
    mid = rp * math.cos(math.pi / n)
    tooth = [(-P.V05_TRACK_PITCH / 2 + gr * math.cos(a), gr * math.sin(a)) for a in (math.radians((-90.0 + 180.0 / n) * (1 - i / 8)) for i in range(9))]
    left = tooth + [(-half, high)]
    prof = left + [(-t, h) for t, h in reversed(left)]
    pts: List[Pt2] = []
    for k in range(n):
        a = math.pi / 2 + (2 * k + 1) * math.pi / n
        c, q = math.cos(a), math.sin(a)
        for t, h in prof:
            r = mid + h
            scale = min(1.0, r_out / math.hypot(r, t))
            x, z = (r * c - t * q) * scale, (r * q + t * c) * scale
            if not pts or math.hypot(x + cx - pts[-1][0], z + AX - pts[-1][1]) > 0.03:
                pts.append((x + cx, z + AX))
    return g2.simplify(pts, 1e-6)


def sprocket(s: Script, b: str, side: int, x: float, g: str) -> None:
    """The printed wheel a track runs on. Its teeth step in towards the face it is printed on, so they need no support."""
    w0, w1 = P.V05_WHEEL_Y
    wm, ty = 0.5 * (w0 + w1), P.V05_SPROCKET_TOOTH_HALF_Y
    rim = P.V05_SPROCKET_RIM_R
    s.cyl_y(b, x, AX, 2 * rim, side * w0, side * w1, group=g)
    tip = P.V05_TRACK_PITCH_R * math.cos(math.pi / P.V05_TRACK_TEETH) + P.V05_SPROCKET_TOOTH_TIP[1]
    y_prism(s, b, side, [tooth_ring(x, 99.0)], wm - ty, wm + ty - (tip - rim))
    steps = 5
    for i in range(1, steps):
        r = tip - (tip - rim) * i / steps
        y_prism(s, b, side, [tooth_ring(x, r)], wm - ty, wm + ty - (tip - rim) * (1 - i / steps))
    wheel_centre(s, b, side, x, 2 * (rim - P.V05_SPROCKET_RIM_T), P.V05_SPROCKET_BORE_CLR)


def emit_drive_motor(s: Script, side: int, xm: float, pre: str) -> None:
    tag = tag_of(side)
    f = P.V05_DRIVE_MOTOR_FACE_Y
    b, g = f"n20_{pre}{tag}", f"drive_{tag}"
    y0, y1 = ys(side, f - P.N20_GB - P.N20_CAN, f)
    s.box(b, xm - 6.0, y0, MZ - 5.0, xm + 6.0, y1, MZ + 5.0, color=MOTOR, group=g)
    y_prism(s, b, side, [g2.d_shape(xm, MZ, 1.45, 0.98)], f - 0.01, f + P.N20_SHAFT)
    emit_drive_pogos(s, side, xm, pre, tag)


def emit_drivetrain(s: Script, tracked: bool = False, awd: bool = False) -> None:
    if abs(MZ - AX) > 1e-6:
        raise SystemExit("drive motor shaft must be coaxial with the rear axle (V05_MOTOR_AXIS_Z = AXLE_Z)")
    for side in (1, -1):
        tag = tag_of(side)
        for xm, pos in ((X_REAR, "rear"), (X_FRONT, "front")):
            driven = awd or pos == "rear"
            pre = "front_" if pos == "front" else ""
            ax = f"{pos}_{tag}"
            if driven:
                emit_drive_motor(s, side, xm, pre)
                emit_drive_hub(s, side, f"drive_hub_{pre}{tag}", xm, "hubs_" + tag)
            else:
                emit_front_hub(s, side, f"front_hub_{tag}", xm, "front_axle_" + tag)
            emit_corner(s, side, f"wheel_bearing_{ax}" if driven else f"axle_post_{tag}", xm, "bearings_" + tag, driven, ax)
            emit_wheel_screw(s, side, xm, driven, ax, "axle_screws_" + tag)
        emit_wheels(s, side, tracked)
        if tracked:
            emit_track(s, side)
    emit_motor_bridge(s, "rear", X_REAR)
    if awd:
        emit_motor_bridge(s, "front", X_FRONT)
    else:
        emit_front_beam(s)
    emit_aux_motor(s)
    emit_pto_clutch(s, "aux_drive")


def emit_aux_motor(s: Script) -> None:
    g = "aux_drive"
    b = "n20_aux"
    mx0, mx1 = aux_motor_xs()
    s.box(b, mx0, AUX_Y - 6.0, PTO_Z - 5.0, mx1, AUX_Y + 6.0, PTO_Z + 5.0, color=MOTOR, group=g)
    sx0, sx1 = sorted((P.V05_AUX_FACE_X + P.V05_AUX_DIR * 0.01, P.V05_AUX_SHAFT_TIP_X))
    s.join_prism(b, {"origin": [sx0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(AUX_Y, PTO_Z, 1.45, 0.98)], t=sx1 - sx0)
    emit_aux_pogos(s, mx0, mx1)
    b, g = "aux_motor_cradle", "aux_mount"
    cx0, cx1 = P.V05_AUX_CRADLE_X
    half = P.N20_W / 2 + P.V05_MOTOR_CLR
    out = half + P.V05_AUX_CRADLE_WALL
    bed, top = PTO_Z - P.N20_H / 2 - P.V05_MOTOR_CLR, PTO_Z + 4.0
    front, rear = P.V05_AUX_FRONT_STOP, P.V05_AUX_REAR_STOP
    s.box(b, cx0, AUX_Y - out, PZ1, cx1, AUX_Y + out, top, color=PRINTED, group=g)
    s.box(b, cx0 + front["t"], AUX_Y - half, bed, cx1 + 0.1, AUX_Y + half, top + 0.1, op="cut")
    s.box(b, cx0 - 0.1, AUX_Y - front["slot_w"] / 2, PTO_Z - front["slot_w"] / 2, cx0 + front["t"] + 0.1, AUX_Y + front["slot_w"] / 2, top + 0.1, op="cut")
    s.box(b, cx1 - 0.1, AUX_Y - rear["half_y"], PZ1 + rear["under"], mx1 + rear["x1"], AUX_Y + rear["half_y"], bed, op="join")
    s.box(b, mx1 + rear["x0"], AUX_Y - rear["half_y"], bed - 0.1, mx1 + rear["x1"], AUX_Y + rear["half_y"], rear["top_z"], op="join")
    hd, hh = P.V05_M3_HEAD
    for i, (x, y) in enumerate(P.v05_board_holes()):
        s.cyl_z(b, x, y, P.V05_M3_TAP, PZ1 - 0.1, PZ0 + P.V05_AUX_SCREW_LEN + 0.6, op="cut")
        n = f"board_screw_{'ab'[i]}"
        s.cyl_z(n, x, y, hd, PZ0 - hh, PZ0, color=STEEL, group="board_screws")
        s.cyl_z(n, x, y, P.V05_M3_TAP - 0.05, PZ0 - 0.01, PZ0 + P.V05_AUX_SCREW_LEN, op="join")


def check_mounts() -> None:
    if WY - P.V05_CORNER_Y0 < P.V05_CORNER_SCREW_LEN - P.V05_CORNER_FLANGE_T - T - 0.01:
        raise SystemExit("the wall screws come out of the back of the motor bridge: shorten V05_CORNER_SCREW_LEN or lower V05_CORNER_Y0")
    dx, z = P.V05_CORNER_SCREW
    r = math.hypot(dx, z - AX)
    if r - (P.V05_BEARING_D + P.V05_M3_HEAD[0]) / 2 < 0.1:
        raise SystemExit("the wall screws' heads hit the bearing tube: raise V05_CORNER_SCREW")
    if r - (P.V05_WALL_AXLE_HOLE + P.V05_M3_CLEAR) / 2 < 1.5:
        raise SystemExit("under 1.5 mm of wall is left between the axle hole and a wall screw: raise V05_CORNER_SCREW")
    if P.V05_CORNER_Z1 - z - P.V05_M3_TAP / 2 < 1.0 or z - P.V05_M3_TAP / 2 - (MZ + P.N20_H / 2 + P.V05_MOTOR_CLR) < 1.0:
        raise SystemExit("under 1 mm of plastic is left round a wall screw in the motor bridge: move V05_CORNER_SCREW")
    if P.V05_AXLE_SCREW_LEN["rear"] - P.V05_AXLE_WASHER[1] > P.V05_HUB_END_Y - P.V05_HUB_TAP[1] - 0.5:
        raise SystemExit("the rear axle screw runs into the motor shaft: shorten V05_AXLE_SCREW_LEN")
    room = PTO_Z - P.N20_H / 2 - P.V05_MOTOR_CLR - PZ0
    if P.V05_AUX_SCREW_LEN + 0.6 > room - 0.5:
        raise SystemExit("the board screws reach the add-on motor: shorten V05_AUX_SCREW_LEN")
    gear_x1 = PTO_X + P.V05_AUX_DIR * max(P.V05_GEAR_T / 2, P.V05_CLUTCH_U_ARM1 + P.V05_CLUTCH_DEPTH)
    if P.V05_AUX_CRADLE_X[0] - gear_x1 < 1.0:
        raise SystemExit("the add-on motor's front stop is within 1 mm of the PTO gear: widen V05_AUX_FACE_GAP")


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
    f = P.V05_DRIVE_MOTOR_FACE_Y
    half = P.N20_W / 2 + P.V05_MOTOR_CLR
    leg = X_REAR - half - P.V05_BRIDGE_LEG
    blocks = [(X_REAR - 6.0, ys(side, f - P.N20_GB - P.N20_CAN, f)) for side in (1, -1)]
    blocks += [(leg, ys(side, P.V05_BRIDGE_Y0, P.V05_BRIDGE_NOTCH[0])) for side in (1, -1)]
    if PZ1 + max(p[4] for p in parts if abs(p[1]) > P.V05_BRIDGE_NOTCH[0]) > P.V05_BRIDGE_NOTCH[1] - 0.5:
        raise SystemExit("a part on the PCB's rear edge reaches the motor bridge's leg above it: raise V05_BRIDGE_NOTCH")
    for name, y, h, depth, *_ in parts:
        for x0, (b0, b1) in blocks:
            if y + h > b0 and y - h < b1 and UI_FACE_X + 0.1 + depth > x0 - P.V05_UI_MOTOR_CLR:
                raise SystemExit(f"{name} reaches within {P.V05_UI_MOTOR_CLR} mm of a drive motor or its bridge: use a shallower part or move it")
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
