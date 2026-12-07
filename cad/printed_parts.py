import math
from typing import List, Tuple

import cadquery as cq
from shapely.affinity import rotate as srotate
from shapely.affinity import translate as stranslate
from shapely.geometry import Polygon
from shapely.ops import unary_union

import gears
import geom as G
import params as P

AX = P.AXLE_Z


def _sided(shape: cq.Shape, side: int) -> cq.Shape:
    return shape if side > 0 else G.mirror_y(shape)


def _y_profile(poly: Polygon, y0: float, y1: float) -> cq.Shape:
    return G.xz_prism(poly, y0, y1)


def _hex(x: float, z: float, af: float) -> Polygon:
    r = af / math.sqrt(3)
    return Polygon([(x + r * math.cos(math.radians(30 + 60 * k)), z + r * math.sin(math.radians(30 + 60 * k))) for k in range(6)])


def motor_x(side: int) -> float:
    return P.X_REAR + P.CENTER_DIST if side > 0 else P.X_REAR - P.CENTER_DIST


def drive_pod(side: int) -> cq.Shape:
    xm = motor_x(side)
    wy0, wy1 = P.POD_WEB_Y
    web = G.box3(P.POD_X[0], wy0, P.WALL_Z0, P.POD_X[1], wy1, P.BASE_Z0)
    cradle = G.box3(xm - 7.5, 8.0, 8.7, xm + 7.5, wy1, 21.7)
    body = web.fuse(cradle)
    for bx, bz in P.POD_THROUGH_BOSSES[side]:
        body = body.fuse(G.cyl_y(bx, bz, 6.6, wy1 - 0.01, P.LW_Y0))
        body = body.fuse(G.cyl_y(bx, bz, P.THROUGH_BOSS_D, P.LW_Y0 - 0.01, P.UW_Y0 + 1.5))
    pocket = G.box3(xm - 6.1, 7.0, AX - 5.1, xm + 6.1, P.MOTOR_FACE_Y_V4, AX + 5.1)
    body = body.cut(pocket)
    body = body.cut(G.cyl_y(xm, AX, 4.2, P.MOTOR_FACE_Y_V4 - 0.1, wy1 + 0.1))
    for dx in (-P.N20_FACE_HOLE_PITCH / 2, P.N20_FACE_HOLE_PITCH / 2):
        body = body.cut(G.cyl_y(xm + dx, AX, P.HOLE_M1_6, P.MOTOR_FACE_Y_V4 - 0.1, wy1 + 0.1))
    body = body.cut(G.cyl_y(P.X_REAR, AX, P.TECHNIC_HOLE, wy0 - 0.1, wy1 + 0.1))
    for bx, bz in P.POD_THROUGH_BOSSES[side]:
        body = body.cut(G.cyl_y(bx, bz, P.HOLE_M3, wy0 - 0.1, P.UW_Y0 + 1.6))
    body = body.cut(G.box3(P.X_REAR - 11.6, wy1, 0, P.X_REAR + 11.6, P.LW_Y0 + 1, 30))
    return _sided(body, side)


def front_block(side: int) -> cq.Shape:
    x0, x1 = P.FRONT_BLOCK_X
    y0, y1 = P.FRONT_BLOCK_Y
    body = G.box3(x0, y0, P.WALL_Z0, x1, y1, P.BASE_Z0)
    body = body.fuse(G.cyl_y(P.X_FRONT, AX, P.AXLE_BOSS_D, y1 - 0.01, P.BODY_HALF_W))
    cx, cz = P.FRONT_CLAMP_BOSS
    body = body.fuse(G.cyl_y(cx, cz, P.THROUGH_BOSS_D, y1 - 0.01, P.UW_Y0 + 1.5))
    body = body.cut(G.cyl_y(P.X_FRONT, AX, P.TECHNIC_HOLE, y0 - 0.1, P.BODY_HALF_W + 0.1))
    body = body.cut(G.cyl_y(cx, cz, P.HOLE_M3, y0 - 0.1, P.UW_Y0 + 1.6))
    return _sided(body, side)


def belt_spine(side: int) -> cq.Shape:
    y0, y1 = P.SPINE_Y
    zt = P.BASE_Z0 - 0.2
    feats = [(P.X_REAR, AX, 6.0), (P.X_FRONT, AX, 6.0), (P.TENS_PIVOT[0], P.TENS_PIVOT[1], 4.5),
             (P.FRONT_CLAMP_BOSS[0], P.FRONT_CLAMP_BOSS[1], 4.6)]
    feats += [(bx, bz, 4.6) for bx, bz in P.POD_THROUGH_BOSSES[side]]
    plate = unary_union([G.rect(P.SPINE_X[0], P.SPINE_Z[0], P.SPINE_X[1], P.SPINE_Z[1])] +
                        [G.disc(x, z, r) for x, z, r in feats])
    plate = plate.intersection(G.rect(-80, P.SPINE_Z[0] - 1, 80, zt))
    body = _y_profile(plate, y0, y1)
    rib = G.rect(P.SPINE_RIB_X[0], P.SPINE_RIB_Z[0], P.SPINE_RIB_X[1], P.SPINE_RIB_Z[1])
    body = body.fuse(_y_profile(rib, y1 - 0.01, P.SPINE_RIB_Y1))
    body = body.fuse(G.cyl_y(P.X_REAR, AX, P.AXLE_BOSS_D, P.LW_Y0 + 0.2, y0 + 0.01))
    body = body.cut(G.cyl_y(P.X_REAR, AX, P.TECHNIC_HOLE, P.LW_Y0, y1 + 0.1))
    body = body.cut(G.cyl_y(P.X_FRONT, AX, P.AXLE_BOSS_D + 0.3, y0 - 0.1, y1 + 0.1))
    body = body.cut(G.cyl_y(P.TENS_PIVOT[0], P.TENS_PIVOT[1], P.HOLE_M3, y0 - 0.1, y1 + 0.1))
    bosses = list(P.POD_THROUGH_BOSSES[side]) + [P.FRONT_CLAMP_BOSS]
    for bx, bz in bosses:
        body = body.cut(G.cyl_y(bx, bz, P.THROUGH_BOSS_HOLE, y0 - 0.1, y0 + 1.6))
        body = body.cut(G.cyl_y(bx, bz, P.HOLE_M3, y0, y1 + 0.1))
    return _sided(body, side)


def tensioner_arm(side: int) -> cq.Shape:
    px, pz = P.TENS_PIVOT
    bx, bz = P.TENS_BRG
    y0, y1 = P.TENS_ARM_Y
    arm = G.hull(G.disc(px, pz, 3.5), G.disc(bx, bz, 3.5))
    body = _y_profile(arm, y0, y1)
    body = body.fuse(G.cyl_y(bx, bz, 5.0, y1 - 0.01, P.BRG_Y[0]))
    body = body.cut(G.cyl_y(px, pz, P.HOLE_M3, y0 - 0.1, y1 + 0.1))
    body = body.cut(G.cyl_y(bx, bz, P.HOLE_M3, y0 - 0.1, P.BRG_Y[0] + 0.1))
    return _sided(body, side)


def _cross_bore(x: float, z: float, y0: float, y1: float) -> cq.Shape:
    return _y_profile(stranslate(gears.lego_cross(), x, z), y0, y1)


def gt2_pulley(x: float, side: int) -> cq.Shape:
    body = G.cyl_y(x, AX, 8.0, P.PUL_HUB[0], P.PUL_HUB[1])
    body = body.fuse(G.cyl_y(x, AX, P.PUL_FL_D, P.PUL_FL0[0], P.PUL_FL0[1]))
    body = body.fuse(_y_profile(stranslate(gears.gt2_pulley(P.GT2_T, P.GT2_PITCH), x, AX), P.PUL_TEETH[0] - 0.01, P.PUL_TEETH[1] + 0.01))
    body = body.fuse(G.cyl_y(x, AX, P.PUL_FL_D, P.PUL_FL1[0], P.PUL_FL1[1]))
    body = body.cut(_cross_bore(x, AX, P.PUL_HUB[0] - 0.1, P.PUL_FL1[1] + 0.1))
    return _sided(body, side)


def spur_gear(side: int) -> cq.Shape:
    prof = srotate(gears.involute_gear(P.G_MOD, P.Z_GEAR, P.X_GEAR), 180.0 / P.Z_GEAR, origin=(0, 0))
    body = _y_profile(stranslate(prof, P.X_REAR, AX), *P.GEAR_Y_V4)
    body = body.fuse(G.cyl_y(P.X_REAR, AX, 8.0, P.GEAR_Y_V4[1] - 0.01, P.GEAR_Y_V4[1] + 0.5))
    body = body.cut(_cross_bore(P.X_REAR, AX, P.GEAR_Y_V4[0] - 0.1, P.GEAR_Y_V4[1] + 0.6))
    return _sided(body, side)


def pinion(side: int) -> cq.Shape:
    xm = motor_x(side)
    prof = gears.involute_gear(P.G_MOD, P.Z_PIN, P.X_PIN)
    body = _y_profile(stranslate(prof, xm, AX), *P.GEAR_Y_V4)
    body = body.cut(_y_profile(stranslate(gears.d_shaft(), xm, AX), P.GEAR_Y_V4[0] - 0.1, P.GEAR_Y_V4[1] + 0.1))
    return _sided(body, side)


def wheel_hub(x: float, side: int) -> cq.Shape:
    y0, y1 = P.WHEEL_HUB_Y
    body = G.cyl_y(x, AX, P.WHEEL_HUB_D, y0, y1)
    body = body.cut(_cross_bore(x, AX, y0 - 0.1, y1 + 0.1))
    body = body.cut(G.cyl_z(x, (y0 + y1) / 2, 1.8, AX, AX + P.WHEEL_HUB_D))
    return _sided(body, side)


def wheel_hub_print() -> cq.Shape:
    return wheel_hub(0.0, 1)


def flange_nut_plate(end: int) -> cq.Shape:
    zc = P.FLANGE_Z[end]
    hy, hz = P.NUT_PLATE_HALF_Y, P.NUT_PLATE_HALF_Z
    if end > 0:
        x0, x1 = P.END_X0 - 4.0, P.END_X0
    else:
        x0, x1 = -P.END_X0, -P.END_X0 + 4.0
    body = G.box3(x0, -hy, zc - hz, x1, hy, zc + hz)
    wy, wz = P.PORT_WINDOW
    body = body.cut(G.box3(x0 - 0.1, -wy / 2, zc - wz / 2, x1 + 0.1, wy / 2, zc + wz / 2))
    inner_x = x0 if end > 0 else x1
    for sy in (-1, 1):
        for sz in (-1, 1):
            y = sy * P.FLANGE_HOLE_DY
            z = zc + sz * P.FLANGE_HOLE_DZ
            body = body.cut(G.cyl_x(y, z, P.HOLE_M3, x0 - 0.1, x1 + 0.1))
            hx = _hex(y, z, P.NUT_M3_AF + 0.15)
            depth = 2.6
            nx0 = inner_x - 0.1 if end > 0 else inner_x - depth
            nx1 = inner_x + depth if end > 0 else inner_x + 0.1
            body = body.cut(G.yz_prism(hx, nx0, nx1))
    return body


def deck_corner_block(sx: int, sy: int) -> cq.Shape:
    c = P.CORNER_BLOCK
    xo = P.END_X0 * sx
    yo = P.UW_Y0 * sy
    z0, z1 = P.CORNER_BLOCK_Z
    body = G.box3(xo, yo, z0, xo - sx * c, yo - sy * c, z1)
    hx, hy = P.DECK_SCREWS[0]
    body = body.cut(G.cyl_z(sx * hx, sy * hy, P.HOLE_M3, z0 - 0.1, z1 + 0.1))
    body = body.cut(G.xy_prism(_hex(sx * hx, sy * hy, P.NUT_M3_AF + 0.15), z0 - 0.1, z0 + 2.6))
    return body


def pivot_bushing(length: float = P.PLY_T) -> cq.Shape:
    body = G.cyl_z(0, 0, P.BUSHING_OD, 0, length)
    body = body.fuse(G.cyl_z(0, 0, P.BUSHING_FLANGE_D, -P.BUSHING_FLANGE_T, 0.01))
    return body.cut(G.cyl_z(0, 0, 3.2, -1, length + 1))


def spacer(od: float, length: float) -> cq.Shape:
    return G.cyl_z(0, 0, od, 0, length).cut(G.cyl_z(0, 0, 3.3, -1, length + 1))


def skateboard_printed() -> List[Tuple[str, cq.Shape, str]]:
    out = []
    for s, tag in ((1, "left"), (-1, "right")):
        out.append((f"drive_pod_{tag}", drive_pod(s), "drive_pod_" + tag))
        out.append((f"front_bearing_block_{tag}", front_block(s), "front_bearing_block"))
        out.append((f"belt_spine_{tag}", belt_spine(s), "belt_spine_" + tag))
        out.append((f"tensioner_arm_{tag}", tensioner_arm(s), "tensioner_arm"))
        out.append((f"gear20_{tag}", spur_gear(s), "gear_20T_m1"))
        out.append((f"pinion10_{tag}", pinion(s), "pinion_10T_m1"))
        for x, pos in ((P.X_REAR, "rear"), (P.X_FRONT, "front")):
            out.append((f"pulley_{pos}_{tag}", gt2_pulley(x, s), "gt2_pulley_20T_cross"))
            out.append((f"wheel_hub_{pos}_{tag}", wheel_hub(x, s), "wheel_hub_56145"))
    out.append(("nut_plate_front", flange_nut_plate(1), "flange_nut_plate"))
    out.append(("nut_plate_rear", flange_nut_plate(-1), "flange_nut_plate"))
    for sx in (1, -1):
        for sy in (1, -1):
            out.append((f"deck_corner_{'f' if sx > 0 else 'r'}{'l' if sy > 0 else 'r'}", deck_corner_block(sx, sy), "deck_corner_block"))
    return out
