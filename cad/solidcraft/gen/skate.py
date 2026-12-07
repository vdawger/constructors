import math
from typing import List

import g2
import params as P
from flats import Flat, emit_flat
from sc import Script, frame_xy, frame_xz, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
HW = P.BODY_HALF_W
AX = P.AXLE_Z
WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
PRINTED = "#2f7fc1"
ACCENT = "#f2b705"
RUBBER = "#2b2b2b"
STEEL = "#9aa1ab"
MOTOR = "#c0392b"
PCB = "#1e7a3c"
CELL = "#39424e"
CLEAR = "#d8eef7"
LED_G = "#29c45a"
LED_A = "#ffb000"
OUT = 2.0


def motor_x(side: int) -> float:
    return P.X_REAR + P.CENTER_DIST if side > 0 else P.X_REAR - P.CENTER_DIST


def opening():
    c = P.BASE_OPENING_CLR
    x0, x1 = P.BATT_CRADLE_X
    hy = P.BATT_CRADLE_HALF_Y
    return (x0 - c, -hy - c, x1 + c, hy + c)


def base_plate() -> Flat:
    f = Flat("base_plate", "BASE", kit="skateboard")
    f.add_rects.append((-P.END_X0, -HW, P.END_X0, HW))
    for y in P.BASE_END_TABS_Y:
        f.add_rects.append((P.END_X0 - 1, y - P.TAB_LEN / 2, P.END_X1, y + P.TAB_LEN / 2))
        f.add_rects.append((-P.END_X1, y - P.TAB_LEN / 2, -P.END_X0 + 1, y + P.TAB_LEN / 2))
    for s in (1, -1):
        a, b = sorted((s * P.LW_Y0, s * P.UW_Y0))
        for x in P.V041_LW_TABS_X:
            f.cut_rects.append((x - (P.TAB_LEN + C) / 2, a - C / 2, x + (P.TAB_LEN + C) / 2, b + C / 2))
        a, b = sorted((s * (P.UW_Y0 - C / 2), s * (HW + OUT)))
        for x in P.V041_UW_BASE_TABS_X:
            f.cut_rects.append((x - (P.TAB_LEN + C) / 2, a, x + (P.TAB_LEN + C) / 2, b))
    f.cut_rects.append(opening())
    f.holes += [(x, y, P.HOLE_M3) for x, y in P.PCB_STANDOFFS]
    f.holes += [(x, y, d) for x, y, d in P.WIRE_HOLES]
    f.holes += [(x, y, P.HOLE_M3) for x, y in P.BATT_LIP_SCREWS]
    return f


def deck() -> Flat:
    f = Flat("deck", "DECK", kit="skateboard")
    f.add_rects.append((-P.END_X1, -HW, P.END_X1, HW))
    slots = []
    for s in (1, -1):
        a, b = sorted((s * (P.UW_Y0 - C / 2), s * (HW + OUT)))
        for x in P.UW_DECK_TABS_X:
            slots.append((x - (P.TAB_LEN + C) / 2, a, x + (P.TAB_LEN + C) / 2, b))
    for sx in (1, -1):
        a, b = sorted((sx * (P.END_X0 - C / 2), sx * (P.END_X1 + OUT)))
        for y in P.END_DECK_TABS_Y:
            slots.append((a, y - (P.TAB_LEN + C) / 2, b, y + (P.TAB_LEN + C) / 2))
    f.cut_rects += slots
    f.holes += [(x, y, P.HOLE_M3) for x, y in P.DECK_SCREWS]

    def clear(gx, gy):
        r = P.TECHNIC_HOLE_PLY / 2 + 1.0
        for a, b, c, d in slots:
            dx = max(a - gx, 0, gx - c)
            dy = max(b - gy, 0, gy - d)
            if math.hypot(dx, dy) < r:
                return False
        for x, y, d in f.holes:
            if math.hypot(gx - x, gy - y) < r + d / 2:
                return False
        return True
    for gx in P.DECK_GRID_X:
        for gy in P.DECK_GRID_Y:
            if clear(gx, gy):
                f.holes.append((gx, gy, P.TECHNIC_HOLE_PLY))
    return f


def lower_wall(side: int) -> Flat:
    f = Flat(f"lower_wall_{'left' if side > 0 else 'right'}", "LW-" + ("L" if side > 0 else "R"), kit="skateboard")
    f.add_rects.append((-P.END_X0, P.WALL_Z0, P.END_X0, P.BASE_Z0))
    for x in P.V041_LW_TABS_X:
        f.add_rects.append((x - P.TAB_LEN / 2, P.BASE_Z0 - 1, x + P.TAB_LEN / 2, P.BASE_Z1))
    z0, z1 = P.LW_END_TAB_Z
    f.add_rects += [(P.END_X0 - 1, z0, P.END_X1, z1), (-P.END_X1, z0, -P.END_X0 + 1, z1)]
    bz0, bz1 = P.BULKHEAD_SIDE_TAB_Z
    for bx in P.V041_BULKHEAD_X:
        f.cut_rects.append((bx - C / 2, bz0 - C / 2, bx + T + C / 2, bz1 + C / 2))
    ox0, _, ox1, _ = opening()
    f.cut_rects.append((ox0, P.LW_WINDOW_Z[0], ox1, P.BASE_Z1 + OUT))
    f.holes += [(P.X_REAR, AX, P.AXLE_BOSS_HOLE), (P.X_FRONT, AX, P.AXLE_BOSS_HOLE)]
    f.holes += [(bx, bz, P.THROUGH_BOSS_HOLE) for bx, bz in P.POD_THROUGH_BOSSES[side]]
    f.holes.append((P.FRONT_CLAMP_BOSS[0], P.FRONT_CLAMP_BOSS[1], P.THROUGH_BOSS_HOLE))
    f.holes.append((motor_x(side), AX, P.SHAFT_RELIEF_D))
    return f


def upper_wall(side: int) -> Flat:
    f = Flat(f"upper_wall_{'left' if side > 0 else 'right'}", "UW-" + ("L" if side > 0 else "R"), kit="skateboard")
    f.add_rects.append((-P.END_X0, P.BASE_Z1, P.END_X0, P.DECK_Z0))
    for x in P.V041_UW_BASE_TABS_X:
        f.add_rects.append((x - P.TAB_LEN / 2, P.BASE_Z0, x + P.TAB_LEN / 2, P.BASE_Z1 + 1))
    for x in P.UW_DECK_TABS_X:
        f.add_rects.append((x - P.TAB_LEN / 2, P.DECK_Z0 - 1, x + P.TAB_LEN / 2, P.DECK_Z1))
    z0, z1 = P.UW_END_TAB_Z
    f.add_rects += [(P.END_X0 - 1, z0, P.END_X1, z1), (-P.END_X1, z0, -P.END_X0 + 1, z1)]
    f.cut_hulls.append(([(8.0, 40.0, 4.0), (36.0, 40.0, 4.0)], ()))
    if side == P.UI_WALL_SIDE:
        f.holes += [(x, P.UI_LED_Z, P.UI_LED_HOLE) for x in (P.UI_POWER_LED_X,) + P.UI_CH_LED_X]
        f.holes.append((P.UI_BUTTON_X, P.UI_ACT_Z, P.UI_BUTTON_HOLE))
        sw, sh = P.UI_SWITCH_SLOT
        r = sh / 2
        f.cut_hulls.append(([(P.UI_SWITCH_X - (sw / 2 - r), P.UI_ACT_Z, r), (P.UI_SWITCH_X + (sw / 2 - r), P.UI_ACT_Z, r)], ()))
    return f


def end_wall(end: int) -> Flat:
    f = Flat(f"end_wall_{'front' if end > 0 else 'rear'}", "END-F" if end > 0 else "END-R", kit="skateboard")
    f.add_rects.append((-P.UW_Y0, P.WALL_Z0, P.UW_Y0, P.BASE_Z0 + 1))
    f.add_rects.append((-HW, P.BASE_Z0, HW, P.DECK_Z0))
    for y in P.END_DECK_TABS_Y:
        f.add_rects.append((y - P.TAB_LEN / 2, P.DECK_Z0 - 1, y + P.TAB_LEN / 2, P.DECK_Z1))
    for s in (1, -1):
        z0, z1 = P.LW_END_TAB_Z
        a, b = sorted((s * (P.LW_Y0 - C / 2), s * (P.UW_Y0 + OUT)))
        f.cut_rects.append((a, z0 - C / 2, b, z1 + C / 2))
        z0, z1 = P.UW_END_TAB_Z
        a, b = sorted((s * (P.UW_Y0 - C / 2), s * (HW + OUT)))
        f.cut_rects.append((a, z0 - C / 2, b, z1 + C / 2))
    for y in P.BASE_END_TABS_Y:
        f.cut_rects.append((y - (P.TAB_LEN + C) / 2, P.BASE_Z0 - C / 2, y + (P.TAB_LEN + C) / 2, P.BASE_Z1 + C / 2))
    zc = P.FLANGE_Z[end]
    wy, wz = P.PORT_WINDOW
    f.cut_rects.append((-wy / 2, zc - wz / 2, wy / 2, zc + wz / 2))
    f.holes += [(sy * P.FLANGE_HOLE_DY, zc + sz * P.FLANGE_HOLE_DZ, P.HOLE_M3) for sy in (-1, 1) for sz in (-1, 1)]
    return f


def bulkhead() -> Flat:
    f = Flat("bulkhead_front", "BH", kit="skateboard")
    f.add_rects.append((-P.LW_Y0, P.WALL_Z0, P.LW_Y0, P.BASE_Z0))
    z0, z1 = P.BULKHEAD_SIDE_TAB_Z
    f.add_rects += [(P.LW_Y0 - 1, z0, P.UW_Y0, z1), (-P.UW_Y0, z0, -P.LW_Y0 + 1, z1)]
    for y in P.DOOR_TABS_Y:
        hw = (P.DOOR_TAB[1] + 2 * C) / 2
        f.add_rects.append((y - hw - 2.5, P.DOOR_SLOT_EAR_Z0, y + hw + 2.5, P.WALL_Z0 + 1))
        f.cut_rects.append((y - hw, P.DOOR_Z[0] - C / 2, y + hw, P.DOOR_Z[1] + C / 2))
    f.holes += [(0.0, 21.0, 9.0), (-14.0, 17.0, 7.0), (14.0, 17.0, 7.0)]
    return f


def door() -> Flat:
    f = Flat("battery_door", "DOOR", kit="skateboard")
    ox0 = P.BATT_CRADLE_X[0] + 0.2
    f.add_rects.append((ox0, -P.DOOR_HALF_Y, P.DOOR_X[1], P.DOOR_HALF_Y))
    f.add_rects.append((P.DOOR_X[0], -P.DOOR_LATCH_HALF_Y - 1.0, ox0 + 1, P.DOOR_LATCH_HALF_Y + 1.0))
    for y in P.DOOR_TABS_Y:
        f.add_rects.append((P.DOOR_X[1] - 1, y - P.DOOR_TAB[1] / 2, P.DOOR_X[1] + P.DOOR_TAB[0], y + P.DOOR_TAB[1] / 2))
    f.holes.append((P.DOOR_SCREW[0], P.DOOR_SCREW[1], P.HOLE_M3))
    return f


def flats() -> List[Flat]:
    return [base_plate(), deck(), lower_wall(1), lower_wall(-1), upper_wall(1), upper_wall(-1),
            end_wall(1), end_wall(-1), bulkhead(), door()]


def place_frames():
    return {
        "base_plate": frame_xy(P.BASE_Z0),
        "deck": frame_xy(P.DECK_Z0),
        "lower_wall_left": frame_xz(P.LW_Y0, T),
        "lower_wall_right": frame_xz(-P.UW_Y0, T),
        "upper_wall_left": frame_xz(P.UW_Y0, T),
        "upper_wall_right": frame_xz(-HW, T),
        "end_wall_front": frame_yz(P.END_X0),
        "end_wall_rear": frame_yz(-P.END_X1),
        "bulkhead_front": frame_yz(P.V041_BULKHEAD_X[0]),
        "battery_door": frame_xy(P.DOOR_Z[0]),
    }


def emit_wood(s: Script) -> None:
    frames = place_frames()
    for f in flats():
        color = WOOD_DARK if f.name in ("deck", "battery_door") else WOOD
        group = "door" if f.name == "battery_door" else ("deck" if f.name == "deck" else "frame")
        emit_flat(s, f, frames[f.name], f.name, T, color, group)


def hexz(s: Script, body: str, x: float, y: float, af: float, z0: float, z1: float) -> None:
    s.cut_prism(body, {"origin": [0, 0, z0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, [g2.hexagon(x, y, af)], t=z1 - z0)


def hexx(s: Script, body: str, y: float, z: float, af: float, x0: float, x1: float) -> None:
    s.cut_prism(body, {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.hexagon(y, z, af)], t=x1 - x0)


def cross_y(s: Script, body: str, x: float, z: float, y0: float, y1: float) -> None:
    loops = [g2.rect_pts(x + a, z + b, x + c, z + d) for a, b, c, d in g2.lego_cross_rects()]
    s.cut_prism(body, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [loops[0]], t=y1 - y0)
    s.cut_prism(body, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [loops[1]], t=y1 - y0)


def ys(side: int, a: float, b: float):
    return (side * a, side * b) if side > 0 else (side * b, side * a)


def emit_printed(s: Script) -> None:
    for side, tag in ((1, "left"), (-1, "right")):
        g = "drive_" + tag
        xm = motor_x(side)
        wy0, wy1 = P.POD_WEB_Y
        b = f"drive_pod_{tag}"
        y0, y1 = ys(side, wy0, wy1)
        s.box(b, P.POD_X[0], y0, P.WALL_Z0, P.POD_X[1], y1, P.BASE_Z0, color=PRINTED, group=g)
        y0, y1 = ys(side, 8.0, wy1)
        s.box(b, xm - 7.5, y0, 8.7, xm + 7.5, y1, 21.7, op="join")
        for bx, bz in P.POD_THROUGH_BOSSES[side]:
            s.cyl_y(b, bx, bz, 6.6, side * (wy1 - 0.01), side * P.LW_Y0, op="join")
            s.cyl_y(b, bx, bz, P.THROUGH_BOSS_D, side * (P.LW_Y0 - 0.01), side * (P.UW_Y0 + 1.5), op="join")
        y0, y1 = ys(side, 7.0, P.MOTOR_FACE_Y_V4)
        s.box(b, xm - 6.1, y0, AX - 5.1, xm + 6.1, y1, AX + 5.1, op="cut")
        s.cyl_y(b, xm, AX, 4.2, side * (P.MOTOR_FACE_Y_V4 - 0.1), side * (wy1 + 0.1), op="cut")
        for dx in (-P.N20_FACE_HOLE_PITCH / 2, P.N20_FACE_HOLE_PITCH / 2):
            s.cyl_y(b, xm + dx, AX, P.HOLE_M1_6, side * (P.MOTOR_FACE_Y_V4 - 0.1), side * (wy1 + 0.1), op="cut")
        s.cyl_y(b, P.X_REAR, AX, P.TECHNIC_HOLE, side * (wy0 - 0.1), side * (wy1 + 0.1), op="cut")
        for bx, bz in P.POD_THROUGH_BOSSES[side]:
            s.cyl_y(b, bx, bz, P.HOLE_M3, side * (wy0 - 0.1), side * (P.UW_Y0 + 1.6), op="cut")
        y0, y1 = ys(side, wy1, P.LW_Y0 + 1)
        s.box(b, P.X_REAR - 11.6, y0, 0.5, P.X_REAR + 11.6, y1, 29.5, op="cut")

        b = f"front_bearing_block_{tag}"
        fy0, fy1 = P.FRONT_BLOCK_Y
        y0, y1 = ys(side, fy0, fy1)
        s.box(b, P.FRONT_BLOCK_X[0], y0, P.WALL_Z0, P.FRONT_BLOCK_X[1], y1, P.BASE_Z0, color=PRINTED, group=g)
        s.cyl_y(b, P.X_FRONT, AX, P.AXLE_BOSS_D, side * (fy1 - 0.01), side * P.BODY_HALF_W, op="join")
        cx, cz = P.FRONT_CLAMP_BOSS
        s.cyl_y(b, cx, cz, P.THROUGH_BOSS_D, side * (fy1 - 0.01), side * (P.UW_Y0 + 1.5), op="join")
        s.cyl_y(b, P.X_FRONT, AX, P.TECHNIC_HOLE, side * (fy0 - 0.1), side * (P.BODY_HALF_W + 0.1), op="cut")
        s.cyl_y(b, cx, cz, P.HOLE_M3, side * (fy0 - 0.1), side * (P.UW_Y0 + 1.6), op="cut")

        b = f"belt_spine_{tag}"
        sy0, sy1 = P.SPINE_Y
        y0, y1 = ys(side, sy0, sy1)
        s.box(b, P.SPINE_X[0], y0, P.SPINE_Z[0], P.SPINE_X[1], y1, P.SPINE_Z[1], color=PRINTED, group=g)
        feats = [(P.X_REAR, AX, 12.0), (P.X_FRONT, AX, 12.0), (P.TENS_PIVOT[0], P.TENS_PIVOT[1], 9.0),
                 (P.FRONT_CLAMP_BOSS[0], P.FRONT_CLAMP_BOSS[1], 9.2)]
        feats += [(bx, bz, 9.2) for bx, bz in P.POD_THROUGH_BOSSES[side]]
        for fx, fz, d in feats:
            if fz + d / 2 > P.SPINE_Z[1] or fz - d / 2 < P.SPINE_Z[0] or fx - d / 2 < P.SPINE_X[0] or fx + d / 2 > P.SPINE_X[1]:
                s.cyl_y(b, fx, fz, d, y0, y1, op="join")
        s.box(b, P.SPINE_X[0] - 10, y0 - 1, P.BASE_Z0 - 0.2, P.SPINE_X[1] + 10, y1 + 1, P.BASE_Z0 + 10, op="cut")
        y0r, y1r = ys(side, sy1 - 0.01, P.SPINE_RIB_Y1)
        s.box(b, P.SPINE_RIB_X[0], y0r, P.SPINE_RIB_Z[0], P.SPINE_RIB_X[1], y1r, P.SPINE_RIB_Z[1], op="join")
        s.cyl_y(b, P.X_REAR, AX, P.AXLE_BOSS_D, side * (P.LW_Y0 + 0.2), side * (sy0 + 0.01), op="join")
        s.cyl_y(b, P.X_REAR, AX, P.TECHNIC_HOLE, side * P.LW_Y0, side * (sy1 + 0.1), op="cut")
        s.cyl_y(b, P.X_FRONT, AX, P.AXLE_BOSS_D + 0.3, side * (sy0 - 0.1), side * (sy1 + 0.1), op="cut")
        s.cyl_y(b, P.TENS_PIVOT[0], P.TENS_PIVOT[1], P.HOLE_M3, side * (sy0 - 0.1), side * (sy1 + 0.1), op="cut")
        for bx, bz in list(P.POD_THROUGH_BOSSES[side]) + [P.FRONT_CLAMP_BOSS]:
            s.cyl_y(b, bx, bz, P.THROUGH_BOSS_HOLE, side * (sy0 - 0.1), side * (sy0 + 1.6), op="cut")
            s.cyl_y(b, bx, bz, P.HOLE_M3, side * sy0, side * (sy1 + 0.1), op="cut")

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

        gy0, gy1 = P.GEAR_Y_V4
        b = f"gear20_{tag}"
        prof = [g2.rot(p, (0, 0), math.pi / P.Z_GEAR) for p in g2.involute_gear(P.G_MOD, P.Z_GEAR, P.X_GEAR)]
        prof = [(x + P.X_REAR, z + AX) for x, z in prof]
        fy = side * gy1 if side > 0 else side * gy0
        s.prism(b, {"origin": [0, fy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [prof], t=gy1 - gy0, color=ACCENT, group=g)
        s.cyl_y(b, P.X_REAR, AX, 8.0, side * (gy1 - 0.01), side * (gy1 + 0.5), op="join")
        y0, y1 = ys(side, gy0 - 0.1, gy1 + 0.6)
        cross_y(s, b, P.X_REAR, AX, y0, y1)

        b = f"pinion10_{tag}"
        prof = [(x + xm, z + AX) for x, z in g2.involute_gear(P.G_MOD, P.Z_PIN, P.X_PIN)]
        s.prism(b, {"origin": [0, fy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [prof], t=gy1 - gy0, color=ACCENT, group=g)
        s.cyl_y(b, xm, AX, 3.1, side * (gy0 - 0.1), side * (gy1 + 0.1), op="cut")

        for x, pos in ((P.X_REAR, "rear"), (P.X_FRONT, "front")):
            b = f"pulley_{pos}_{tag}"
            s.cyl_y(b, x, AX, 8.0, side * P.PUL_HUB[0], side * P.PUL_HUB[1], color=ACCENT, group=g)
            s.cyl_y(b, x, AX, P.PUL_FL_D, side * P.PUL_FL0[0], side * P.PUL_FL0[1], op="join")
            s.cyl_y(b, x, AX, P.GT2_OD, side * (P.PUL_TEETH[0] - 0.01), side * (P.PUL_TEETH[1] + 0.01), op="join")
            s.cyl_y(b, x, AX, P.PUL_FL_D, side * P.PUL_FL1[0], side * P.PUL_FL1[1], op="join")
            ro = P.GT2_OD / 2
            rc = ro - 0.75 + 0.6
            grooves = [g2.circle_pts(x + rc * math.cos(2 * math.pi * k / P.GT2_T), AX + rc * math.sin(2 * math.pi * k / P.GT2_T), 0.6, 30.0) for k in range(P.GT2_T)]
            fy2 = side * P.PUL_TEETH[1] if side > 0 else side * P.PUL_TEETH[0]
            s.cut_prism(b, {"origin": [0, fy2, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, grooves, t=P.PUL_TEETH[1] - P.PUL_TEETH[0])
            y0, y1 = ys(side, P.PUL_HUB[0] - 0.1, P.PUL_FL1[1] + 0.1)
            cross_y(s, b, x, AX, y0, y1)

            b = f"wheel_hub_{pos}_{tag}"
            hy0, hy1 = P.WHEEL_HUB_Y
            s.cyl_y(b, x, AX, P.WHEEL_HUB_D, side * hy0, side * hy1, color=PRINTED, group=g)
            y0, y1 = ys(side, hy0 - 0.1, hy1 + 0.1)
            cross_y(s, b, x, AX, y0, y1)

    for end, tag in ((1, "front"), (-1, "rear")):
        b = f"flange_nut_plate_{tag}"
        zc = P.FLANGE_Z[end]
        hy, hz = P.NUT_PLATE_HALF_Y, P.NUT_PLATE_HALF_Z
        x0, x1 = (P.END_X0 - 4.0, P.END_X0) if end > 0 else (-P.END_X0, -P.END_X0 + 4.0)
        s.box(b, x0, -hy, zc - hz, x1, hy, zc + hz, color=PRINTED, group="frame_printed")
        wy, wz = P.PORT_WINDOW
        s.box(b, x0 - 0.1, -wy / 2, zc - wz / 2, x1 + 0.1, wy / 2, zc + wz / 2, op="cut")
        inner = x0 if end > 0 else x1
        for sy in (-1, 1):
            for sz in (-1, 1):
                y, z = sy * P.FLANGE_HOLE_DY, zc + sz * P.FLANGE_HOLE_DZ
                s.cyl_x(b, y, z, P.HOLE_M3, x0 - 0.1, x1 + 0.1, op="cut")
                a0, a1 = (inner - 0.1, inner + 2.6) if end > 0 else (inner - 2.6, inner + 0.1)
                hexx(s, b, y, z, P.NUT_M3_AF + 0.15, a0, a1)

    for sx in (1, -1):
        for sy in (1, -1):
            b = f"deck_corner_{'f' if sx > 0 else 'r'}{'l' if sy > 0 else 'r'}"
            c = P.CORNER_BLOCK
            xo, yo = P.END_X0 * sx, P.UW_Y0 * sy
            z0, z1 = P.CORNER_BLOCK_Z
            s.box(b, xo, yo, z0, xo - sx * c, yo - sy * c, z1, color=PRINTED, group="frame_printed")
            hx, hy2 = P.DECK_SCREWS[0]
            s.cyl_z(b, sx * hx, sy * hy2, P.HOLE_M3, z0 - 0.1, z1 + 0.1, op="cut")

    emit_battery(s)
    emit_ui(s)


def emit_battery(s: Script) -> None:
    x0, x1 = P.BATT_CRADLE_X
    hy = P.BATT_CRADLE_HALF_Y
    z0, z1 = P.BATT_CRADLE_Z
    w = P.BATT_CRADLE_WALL
    b = "battery_cradle"
    s.box(b, x0, -hy, z0, x1, hy, z1, color=PRINTED, group="battery")
    s.box(b, P.BATT_LIP_X[0], -hy, P.BASE_Z1, P.BATT_LIP_X[1], hy, P.BASE_Z1 + P.BATT_LIP_T, op="join")
    s.box(b, x0 + w, -hy + w, z0 - 0.1, x1 - w, hy - w, z1 - w, op="cut")
    for x, y in P.BATT_LIP_SCREWS:
        s.cyl_z(b, x, y, P.HOLE_M3, P.BASE_Z1 - 0.1, P.BASE_Z1 + P.BATT_LIP_T + 0.1, op="cut")
    cx = 0.5 * (x0 + x1)
    r = P.BATT_CELL_D / 2
    for i, dx in enumerate((-r - 0.15, r + 0.15)):
        for j, zc in enumerate((z0 + r, z0 + 3 * r)):
            s.cyl_y(f"cell_{i}{j}", cx + dx, zc, P.BATT_CELL_D, -P.BATT_CELL_L / 2, P.BATT_CELL_L / 2, color=CELL, group="battery_cells")
    lx0, lx1 = P.DOOR_LATCH_X
    hl = P.DOOR_LATCH_HALF_Y
    b = "door_latch_block"
    s.box(b, lx0, -hl, P.DOOR_Z[1], lx1, hl, P.BASE_Z0, color=PRINTED, group="battery")
    dx, dy = P.DOOR_SCREW
    s.cyl_z(b, dx, dy, P.HOLE_M3, P.DOOR_Z[1] - 0.1, P.DOOR_Z[1] + 8.0, op="cut")
    hexz(s, b, dx, dy, P.NUT_M3_AF + 0.15, P.DOOR_Z[1] + 4.0, P.DOOR_Z[1] + 6.6)
    s.cyl_z("door_screw_m3", dx, dy, 2.9, P.DOOR_Z[0] + 0.02, P.DOOR_Z[1] + 5.5, color=STEEL, group="door")
    s.cyl_z("door_screw_head", dx, dy, 5.7, P.DOOR_Z[0] - P.DOOR_SCREW_HEAD_H, P.DOOR_Z[0] - 0.02, color=STEEL, group="door")


def emit_ui(s: Script) -> None:
    yw = P.UW_Y0
    pcb_edge = P.PCB_Y
    for i, x in enumerate((P.UI_POWER_LED_X,) + P.UI_CH_LED_X):
        color = LED_G if i == 0 else LED_A
        s.box(f"led_{i}", x - 1.6, pcb_edge - 1.0, P.UI_PCB_TOP_Z, x + 1.6, pcb_edge - 0.1, P.UI_PCB_TOP_Z + 1.4, color=color, group="ui")
        s.cyl_y(f"light_pipe_{i}", x, P.UI_LED_Z, P.UI_LIGHT_PIPE_D - 0.05, yw - P.UI_LIGHT_PIPE_L + T + 0.2, yw + T + 0.2, color=CLEAR, group="ui")
    x = P.UI_BUTTON_X
    s.box("ch_button", x - 1.75, pcb_edge - 3.5, P.UI_PCB_TOP_Z, x + 1.75, pcb_edge - 0.1, P.UI_PCB_TOP_Z + 2.9, color="#444444", group="ui")
    b = "ch_plunger"
    s.cyl_y(b, x, P.UI_ACT_Z, P.UI_PLUNGER_D, yw - 0.6, yw + T + 1.0, color=PRINTED, group="ui")
    s.cyl_y(b, x, P.UI_ACT_Z, P.UI_PLUNGER_FLANGE_D, pcb_edge + 0.2, yw - 0.6 + 0.01, op="join")
    x = P.UI_SWITCH_X
    s.box("power_switch", x - 3.35, pcb_edge - 3.0, P.UI_PCB_TOP_Z, x + 3.35, pcb_edge - 0.1, P.UI_PCB_TOP_Z + 2.0, color="#444444", group="ui")
    b = "switch_knob"
    sw, sh = P.UI_SWITCH_SLOT
    kx = x - P.UI_SWITCH_TRAVEL / 2
    s.box(b, kx - 1.2, pcb_edge + 0.2, P.UI_ACT_Z - 1.2, kx + 1.2, yw + T + 1.2, P.UI_ACT_Z + 1.2, color=PRINTED, group="ui")
    s.box(b, kx - 3.0, pcb_edge + 0.2, P.UI_ACT_Z - 2.5, kx + 3.0, yw - 0.4, P.UI_ACT_Z + 2.5, op="join")


def emit_refs(s: Script) -> None:
    for side, tag in ((1, "left"), (-1, "right")):
        g = "ref_" + tag
        xm = motor_x(side)
        f = P.MOTOR_FACE_Y_V4
        y0, y1 = ys(side, f - 9, f)
        b = f"n20_{tag}"
        s.box(b, xm - 6, y0, AX - 5, xm + 6, y1, AX + 5, color=MOTOR, group=g)
        y0, y1 = ys(side, f - 24, f - 9 + 0.01)
        s.box(b, xm - 6, y0, AX - 5, xm + 6, y1, AX + 5, op="join")
        s.cyl_y(b, xm, AX, 2.9, side * (f - 0.01), side * (f + 10), op="join")
        b = f"belt_{tag}"
        outer = g2.hull_shape([(P.X_REAR, AX, P.BELT_OUT_R), (P.X_FRONT, AX, P.BELT_OUT_R)])
        inner = g2.hull_shape([(P.X_REAR, AX, P.BELT_IN_R), (P.X_FRONT, AX, P.BELT_IN_R)])
        by0, by1 = P.BELT_Y
        fy = side * by1 if side > 0 else side * by0
        s.prism(b, {"origin": [0, fy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [outer, inner], t=by1 - by0, color=RUBBER, group=g)
        b = f"bearing623_{tag}"
        s.cyl_y(b, P.TENS_BRG[0], P.TENS_BRG[1], P.BRG_D, side * P.BRG_Y[0], side * P.BRG_Y[1], color=STEEL, group=g)
        s.cyl_y(b, P.TENS_BRG[0], P.TENS_BRG[1], 3.0, side * (P.BRG_Y[0] - 0.1), side * (P.BRG_Y[1] + 0.1), op="cut")
        for x, pos in ((P.X_REAR, "rear"), (P.X_FRONT, "front")):
            b = f"wheel_{pos}_{tag}"
            s.cyl_y(b, x, AX, P.WHEEL_D, side * P.WHEEL_Y0, side * (P.WHEEL_Y0 + P.WHEEL_W), color=RUBBER, group=g)
            s.cyl_y(b, x, AX, 18.0, side * (P.WHEEL_Y0 + P.WHEEL_W - 3.0), side * (P.WHEEL_Y0 + P.WHEEL_W + 1), op="cut")
            b = f"axle_{pos}_{tag}"
            loops = [g2.rect_pts(x + a, AX + bb, x + c, AX + d) for a, bb, c, d in g2.lego_cross_rects(4.75, 1.75)]
            ay0, ay1 = P.AXLE_Y
            fy = side * ay1 if side > 0 else side * ay0
            s.prism(b, {"origin": [0, fy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [loops[0]], t=ay1 - ay0, color="#555555", group=g)
            s.join_prism(b, {"origin": [0, fy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [loops[1]], t=ay1 - ay0)
    zpcb = P.BASE_Z1 + P.STANDOFF_H
    s.box("pcb", P.PCB_X0, -P.PCB_Y, zpcb, P.PCB_X1, P.PCB_Y, zpcb + P.PCB_T, color=PCB, group="electronics")
    s.box("pcb_parts", P.PCB_X0 + 1, -P.PCB_Y + 4, zpcb + P.PCB_T, P.PCB_X1 - 1, P.PCB_Y - 4, zpcb + P.PCB_T + P.PCB_PARTS_H, color="#3d9b5b", group="electronics")
    for i, (x, y) in enumerate(P.PCB_STANDOFFS):
        s.cyl_z(f"standoff_{i}", x, y, 5.0, P.BASE_Z1, zpcb, color="#f4f1e8", group="electronics")
    ey, ez, ex = P.PORT_ENVELOPE
    for e in (1, -1):
        zc = P.FLANGE_Z[e]
        x0, x1 = (P.END_X1 - ex, P.END_X1) if e > 0 else (-P.END_X1, -P.END_X1 + ex)
        s.box(f"jst_port_{'front' if e > 0 else 'rear'}", x0, -ey / 2, zc - ez / 2, x1, ey / 2, zc + ez / 2, color="#eeeeee", group="electronics")


def build(s: Script) -> None:
    emit_wood(s)
    emit_printed(s)
    emit_refs(s)
