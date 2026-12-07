import math
from typing import List, Tuple

import cadquery as cq
from shapely.affinity import translate as stranslate
from shapely.geometry import Polygon
from shapely.ops import unary_union

import gears
import geom as G
import linkage as L
import params as P
from actuator import ScrewDrive

T = P.PLY_T
C = P.SLOT_CLR
Z0, Z1 = P.SADDLE_Z0, P.SADDLE_Z1
O1, O2 = P.LOADER_O1, P.LOADER_O2
P0, Q0 = P.LOADER_P_DOWN, P.LOADER_Q_DOWN
MOUNT_X0 = P.END_X1
TOWER_TABS_X = (14.0, 40.0)
MOUNT_TABS_Y = (-20.0, 20.0)
BRACE_SIDE_TAB_Z = (68.0, 78.0)
BRACE_BASE_TABS_Y = (-25.0, 25.0)
BUCKET_TABS = (-30.0, 0.0, 30.0)

DOWN = L.loader_pose(0.0)
UP = L.loader_pose(1.0)
DRIVE = ScrewDrive(P.LOADER_MOTOR_REAR_X, 1, 0.0, "loader_act")
DRIVE.tail_a = DRIVE.a_of(UP.carriage_x if UP.carriage_x > DOWN.carriage_x else DOWN.carriage_x) + P.ACT_CAR_HALF_L + 1.0
X_LO = min(DOWN.carriage_x, UP.carriage_x)
X_HI = max(DOWN.carriage_x, UP.carriage_x)


def _slot(x0, y0, x1, y1) -> Polygon:
    return G.rect(x0 - C / 2, y0 - C / 2, x1 + C / 2, y1 + C / 2)


def saddle() -> G.Flat:
    hy = P.LOADER_SADDLE_HALF_Y
    fx0, fx1 = P.LOADER_SADDLE_FRONT_X
    sy = P.LOADER_STRIP_HALF_Y
    out = unary_union([G.rect(fx0, -hy, fx1, hy), G.rect(-P.END_X1, -sy, fx0 + 0.01, sy), G.rect(-56.0, -19.5, -48.0, 19.5)])
    cuts = []
    for s in (1, -1):
        y0, y1 = sorted((s * P.LOADER_TOWER_Y[0], s * P.LOADER_TOWER_Y[1]))
        cuts += [_slot(x - P.TAB_LEN / 2, y0, x + P.TAB_LEN / 2, y1) for x in TOWER_TABS_X]
    cuts += [_slot(MOUNT_X0, y - P.TAB_LEN / 2, MOUNT_X0 + T, y + P.TAB_LEN / 2) for y in MOUNT_TABS_Y]
    bx = P.LOADER_BRACE_X
    cuts += [_slot(bx, y - 3.0, bx + T, y + 3.0) for y in BRACE_BASE_TABS_Y]
    cuts.append(DRIVE.slot(X_LO, X_HI))
    cuts += [DRIVE.switch_window(DRIVE.switch_x(X_LO, True)), DRIVE.switch_window(DRIVE.switch_x(X_HI, False))]
    out = out.difference(unary_union(cuts))
    holes = [(x, y, P.DECK_PIN_D) for x, y in P.LOADER_DECK_PINS]
    holes += [(x, y, 7.5) for x, y in P.DECK_SCREWS if x > 0]
    holes += DRIVE.saddle_holes()
    return G.Flat("loader_saddle", out, holes, label="LD-SADDLE")


def mount_plate() -> G.Flat:
    hy = P.LOADER_MOUNT_HALF_Y
    out = G.rect(-hy, P.WALL_Z0, hy, Z0)
    out = unary_union([out] + [G.rect(y - P.TAB_LEN / 2, Z0 - 0.01, y + P.TAB_LEN / 2, Z1) for y in MOUNT_TABS_Y])
    zc = P.FLANGE_Z[1]
    wy, wz = P.PORT_WINDOW
    out = out.difference(G.rect(-wy / 2, zc - wz / 2, wy / 2, zc + wz / 2))
    holes = [(sy * P.FLANGE_HOLE_DY, zc + sz * P.FLANGE_HOLE_DZ, P.HOLE_M3) for sy in (-1, 1) for sz in (-1, 1)]
    return G.Flat("loader_mount_plate", out, holes, label="LD-MOUNT")


def tower() -> G.Flat:
    x0, x1 = P.LOADER_TOWER_X
    body = G.hull(G.rect(x0, Z1, x1, Z1 + 4.0), G.disc(*O1, 8.5), G.disc(*O2, 7.0))
    tabs = [G.rect(x - P.TAB_LEN / 2, Z0, x + P.TAB_LEN / 2, Z1 + 0.01) for x in TOWER_TABS_X]
    out = unary_union([body] + tabs)
    bx = P.LOADER_BRACE_X
    z0, z1 = BRACE_SIDE_TAB_Z
    out = out.difference(_slot(bx, z0, bx + T, z1))
    holes = [(O1[0], O1[1], P.BUSHING_HOLE), (O2[0], O2[1], P.BUSHING_HOLE)]
    return G.Flat("loader_tower", out, holes, qty=2, label="LD-TOWER")


def brace() -> G.Flat:
    hy0 = P.LOADER_TOWER_Y[0]
    wy, wz = P.LOADER_BRACE_WINDOW
    top = wz + 6.0
    out = G.rect(-hy0, Z1, hy0, top)
    z0, z1 = BRACE_SIDE_TAB_Z
    out = unary_union([out, G.rect(-P.LOADER_TOWER_Y[1], z0, P.LOADER_TOWER_Y[1], z1)] +
                      [G.rect(y - 3.0, Z0, y + 3.0, Z1 + 0.01) for y in BRACE_BASE_TABS_Y])
    out = out.difference(G.rect(-wy, Z1 - 1, wy, wz))
    return G.Flat("loader_brace", out, [], label="LD-BRACE")


def arm() -> G.Flat:
    out = G.hull(G.disc(*O1, 7.5), G.disc(*P0, P.LOADER_ARM_W / 2 + 0.5))
    holes = [(O1[0], O1[1], 5.2), (P0[0], P0[1], P.BUSHING_HOLE)]
    u = L.sub(P0, O1)
    n = L.norm(u)
    for r in (-4.6, 4.6):
        holes.append((O1[0] + r * u[0] / n, O1[1] + r * u[1] / n, P.HOLE_M2))
    return G.Flat("loader_arm", out, holes, qty=2, label="LD-ARM")


def level_link() -> G.Flat:
    out = G.hull(G.disc(*O2, 5.0), G.disc(*Q0, 5.0))
    return G.Flat("loader_level_link", out, [(O2[0], O2[1], P.BUSHING_HOLE), (Q0[0], Q0[1], P.BUSHING_HOLE)], qty=2, label="LD-LVL")


def act_link() -> G.Flat:
    c = (DOWN.carriage_x, P.ACT_PIN_Z)
    out = G.hull(G.disc(*c, P.ACT_LINK_W / 2), G.disc(*DOWN.horn, P.ACT_LINK_W / 2))
    return G.Flat("loader_act_link", out, [(c[0], c[1], P.BUSHING_HOLE), (DOWN.horn[0], DOWN.horn[1], P.BUSHING_HOLE)], qty=2, label="LD-LINK")


def _bucket_frame():
    u = L.sub(Q0, P0)
    n0 = L.norm(u)
    u = (u[0] / n0, u[1] / n0)
    nrm = (u[1], -u[0])
    off = P.LOADER_BUCKET_BACK_OFFSET
    pb = (P0[0] + off * nrm[0], P0[1] + off * nrm[1])
    z0 = P.LOADER_BUCKET_Z0
    zt = P.LOADER_BUCKET_TOP_Z

    def at_z(z):
        k = (z - pb[1]) / u[1]
        return (pb[0] + k * u[0], z)
    s0 = T * u[0] / u[1]
    b1 = at_z(z0 + T)
    origin = (b1[0] + s0 * u[0], b1[1] + s0 * u[1])
    return u, nrm, at_z(z0), origin, at_z(zt)


def bucket_side() -> G.Flat:
    u, nrm, b0, b1, bt = _bucket_frame()
    lip = P.LOADER_BUCKET_LIP_X
    z0, zt = P.LOADER_BUCKET_Z0, P.LOADER_BUCKET_TOP_Z
    cavity = Polygon([(b0[0] - 1.5, z0), (lip, z0), (lip, z0 + 5.0), (bt[0] + 8.0, zt + 1.5), (bt[0] - 2.0, zt + 1.5)])
    ears = G.hull(G.disc(*P0, 5.5), G.disc(*Q0, 5.5), G.disc(b1[0] - 1.0, b1[1] + 2.0, 2.0), G.disc(bt[0] - 1.0, bt[1] - 4.0, 2.0))
    out = unary_union([cavity, ears])
    slots = [_slot(x - 5.0, z0, x + 5.0, z0 + T) for x in (b1[0] + 10.0, lip - 9.0)]
    for s_frac in (0.3, 0.75):
        sx = b1[0] + (bt[0] - b1[0]) * s_frac
        sz = b1[1] + (bt[1] - b1[1]) * s_frac
        pts = []
        for a, b in ((-4.0, 0.0), (4.0, 0.0), (4.0, T), (-4.0, T)):
            pts.append((sx + a * u[0] + b * nrm[0], sz + a * u[1] + b * nrm[1]))
        slots.append(Polygon(pts).buffer(C / 2, join_style=2))
    out = out.difference(unary_union(slots))
    holes = [(P0[0], P0[1], P.BUSHING_HOLE), (Q0[0], Q0[1], P.BUSHING_HOLE)]
    return G.Flat("loader_bucket_side", out, holes, qty=2, label="LD-BKT-SIDE")


def bucket_floor() -> G.Flat:
    lip = P.LOADER_BUCKET_LIP_X
    yi = P.LOADER_BUCKET_Y[0]
    _, _, b0, b1, _ = _bucket_frame()
    x0 = b0[0] + T
    out = G.rect(x0, -yi + C, lip, yi - C)
    tabs = []
    for s in (1, -1):
        y0, y1 = sorted((s * (yi - 0.01), s * P.LOADER_BUCKET_Y[1]))
        tabs += [G.rect(x - 5.0, y0, x + 5.0, y1) for x in (b1[0] + 10.0, lip - 9.0)]
    return G.Flat("loader_bucket_floor", unary_union([out] + tabs), [], label="LD-FLOOR")


def bucket_back() -> G.Flat:
    _, _, _, b1, bt = _bucket_frame()
    length = math.hypot(bt[0] - b1[0], bt[1] - b1[1])
    yi = P.LOADER_BUCKET_Y[0]
    out = G.rect(0.0, -yi + C, length, yi - C)
    tabs = []
    for s in (1, -1):
        y0, y1 = sorted((s * (yi - 0.01), s * P.LOADER_BUCKET_Y[1]))
        tabs += [G.rect(length * f - 4.0, y0, length * f + 4.0, y1) for f in (0.3, 0.75)]
    return G.Flat("loader_bucket_back", unary_union([out] + tabs), [], label="LD-BACK")


def flats() -> List[G.Flat]:
    return [saddle(), mount_plate(), tower(), brace(), arm(), level_link(), act_link(),
            bucket_side(), bucket_floor(), bucket_back()]


def _move_xz(shape: cq.Shape, pivot, deg: float, to) -> cq.Shape:
    s = G.rot_xz(shape, pivot[0], pivot[1], deg)
    return s.translate(cq.Vector(to[0] - pivot[0], 0, to[1] - pivot[1]))


def _pair(shape: cq.Shape, y0: float) -> Tuple[cq.Shape, cq.Shape]:
    s = G.place_xz(shape, y0)
    return s, G.mirror_y(s)


def _cross_hole(x: float, z: float, y0: float, y1: float) -> cq.Shape:
    return G.xz_prism(stranslate(gears.lego_cross(), x, z), y0, y1)


def hub(alpha: float) -> cq.Shape:
    yi, y0, y1 = P.LOADER_HUB_IN_Y, P.LOADER_HUB_Y[0], P.LOADER_HUB_Y[1]
    body = G.cyl_y(O1[0], O1[1], 9.0, yi, P.LOADER_TOWER_Y[0] - 0.1)
    body = body.fuse(G.cyl_y(O1[0], O1[1], P.BUSHING_OD, P.LOADER_TOWER_Y[0] - 0.11, y0 + 0.01))
    body = body.fuse(G.cyl_y(O1[0], O1[1], 13.0, y0, y1))
    body = body.cut(_cross_hole(O1[0], O1[1], yi - 0.1, y1 + 0.1))
    u = L.sub(P0, O1)
    n = L.norm(u)
    for r in (-4.6, 4.6):
        body = body.cut(G.cyl_y(O1[0] + r * u[0] / n, O1[1] + r * u[1] / n, 1.6, y0 + 0.8, y1 + 0.1))
    return G.rot_xz(body, O1[0], O1[1], math.degrees(alpha - DOWN.alpha))


def horn_plate(alpha: float) -> cq.Shape:
    y0, y1 = P.ACT_CHEEK_Y
    prof = G.hull(G.disc(*O1, 6.0), G.disc(*DOWN.horn, 4.5))
    body = G.xz_prism(prof, y0, y1, [(DOWN.horn[0], DOWN.horn[1], P.HOLE_M3)])
    body = body.cut(_cross_hole(O1[0], O1[1], y0 - 0.1, y1 + 0.1))
    return G.rot_xz(body, O1[0], O1[1], math.degrees(alpha - DOWN.alpha))


def spacer_y(x: float, z: float, y0: float, y1: float, od: float = 6.0) -> cq.Shape:
    return G.cyl_y(x, z, od, y0, y1).cut(G.cyl_y(x, z, 3.3, y0 - 0.1, y1 + 0.1))


def bodies(t: float) -> List[G.Body]:
    pose = L.loader_pose(t)
    out: List[G.Body] = []
    W, WD = G.WOOD, G.WOOD_DARK
    sd = saddle()
    out.append(G.Body(sd.name, G.place_xy(sd.solid_local(), Z0), "wood", WD, sd, "loader"))
    mp = mount_plate()
    out.append(G.Body(mp.name, G.place_yz(mp.solid_local(), MOUNT_X0), "wood", W, mp, "loader"))
    for s in (1, -1):
        tw = tower()
        y0 = P.LOADER_TOWER_Y[0] if s > 0 else -P.LOADER_TOWER_Y[1]
        out.append(G.Body(f"{tw.name}_{'left' if s > 0 else 'right'}", G.place_xz(tw.solid_local(), y0), "wood", W, tw, "loader"))
    br = brace()
    out.append(G.Body(br.name, G.place_yz(br.solid_local(), P.LOADER_BRACE_X), "wood", W, br, "loader"))

    da = math.degrees(pose.alpha - DOWN.alpha)
    a_l, a_r = _pair(arm().solid_local(), P.LOADER_ARM_Y[0])
    for s, sh in ((1, a_l), (-1, a_r)):
        tag = "left" if s > 0 else "right"
        out.append(G.Body(f"loader_arm_{tag}", G.rot_xz(sh, O1[0], O1[1], da), "wood", W, arm(), "loader", True))
        h = hub(pose.alpha)
        out.append(G.Body(f"loader_hub_{tag}", h if s > 0 else G.mirror_y(h), "printed", G.PRINTED, None, "loader", True, "loader_arm_hub"))
        hp = horn_plate(pose.alpha)
        out.append(G.Body(f"loader_horn_{tag}", hp if s > 0 else G.mirror_y(hp), "printed", G.PRINTED_ACCENT, None, "loader", True, "loader_horn"))

    dl = math.degrees(L.ang(L.sub(pose.q, O2)) - L.ang(L.sub(Q0, O2)))
    l_l, l_r = _pair(level_link().solid_local(), P.LOADER_LEVEL_Y[0])
    for s, sh in ((1, l_l), (-1, l_r)):
        out.append(G.Body(f"loader_level_link_{'left' if s > 0 else 'right'}", G.rot_xz(sh, O2[0], O2[1], dl), "wood", W, level_link(), "loader", True))

    c0 = (DOWN.carriage_x, P.ACT_PIN_Z)
    c1 = (pose.carriage_x, P.ACT_PIN_Z)
    dk = math.degrees(L.ang(L.sub(pose.horn, c1)) - L.ang(L.sub(DOWN.horn, c0)))
    k_l, k_r = _pair(act_link().solid_local(), P.ACT_LINK_Y[0])
    for s, sh in ((1, k_l), (-1, k_r)):
        out.append(G.Body(f"loader_act_link_{'left' if s > 0 else 'right'}", _move_xz(sh, c0, dk, c1), "wood", W, act_link(), "loader", True))

    dphi = math.degrees(pose.phi)
    bucket_parts = []
    for s in (1, -1):
        bs = bucket_side()
        y0 = P.LOADER_BUCKET_Y[0] if s > 0 else -P.LOADER_BUCKET_Y[1]
        bucket_parts.append((f"{bs.name}_{'left' if s > 0 else 'right'}", G.place_xz(bs.solid_local(), y0), bs))
    bf = bucket_floor()
    bucket_parts.append((bf.name, G.place_xy(bf.solid_local(), P.LOADER_BUCKET_Z0), bf))
    bb = bucket_back()
    u, _, _, b1, _ = _bucket_frame()
    loc = G.plane_loc((b1[0], 0, b1[1]), (u[0], 0, u[1]), (0, -1, 0))
    bucket_parts.append((bb.name, bb.solid_local().moved(loc), bb))
    for name, sh, fl in bucket_parts:
        out.append(G.Body(name, _move_xz(sh, P0, dphi, pose.p), "wood", WD, fl, "loader", True))

    for s in (1, -1):
        tag = "left" if s > 0 else "right"
        o2s = spacer_y(O2[0], O2[1], P.LOADER_TOWER_Y[1] + P.BUSHING_FLANGE_T + 0.05, P.LOADER_LEVEL_Y[0] - 0.05)
        out.append(G.Body(f"loader_o2_spacer_{tag}", o2s if s > 0 else G.mirror_y(o2s), "printed", G.PRINTED, None, "loader", False, "loader_spacer_o2"))

    axle = G.xz_prism(stranslate(gears.lego_cross(4.75, 1.75), O1[0], O1[1]), -P.LEGO_AXLE_9L / 2, P.LEGO_AXLE_9L / 2)
    out.append(G.Body("loader_cross_axle_9L", G.rot_xz(axle, O1[0], O1[1], da), "ref", "#555555", group="loader", moving=True))
    out += DRIVE.bodies(pose.carriage_x, X_LO, X_HI)
    return out


def printed_unique() -> List[Tuple[str, cq.Shape, int]]:
    return [
        ("loader_arm_hub", hub(DOWN.alpha), 2),
        ("loader_horn", horn_plate(DOWN.alpha), 2),
        ("loader_spacer_o2", spacer_y(0, 0, 0, P.LOADER_LEVEL_Y[0] - P.LOADER_TOWER_Y[1] - P.BUSHING_FLANGE_T - 0.1), 2),
    ]
