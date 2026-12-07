from typing import List

import cadquery as cq
from shapely.geometry import Polygon
from shapely.ops import unary_union

import geom as G
import params as P
import printed_parts as PP

T = P.PLY_T
C = P.SLOT_CLR
AX = P.AXLE_Z
STEEL_NYLON = "#f4f1e8"


def _slots_x(centers, length, y0, y1) -> List[Polygon]:
    return [G.rect(c - (length + C) / 2, y0 - C / 2, c + (length + C) / 2, y1 + C / 2) for c in centers]


def _slots_y(centers, length, x0, x1) -> List[Polygon]:
    return [G.rect(x0 - C / 2, c - (length + C) / 2, x1 + C / 2, c + (length + C) / 2) for c in centers]


def base_plate() -> G.Flat:
    x0, x1 = -P.END_X0, P.END_X0
    hw = P.BODY_HALF_W
    out = G.rect(x0, -hw, x1, hw)
    tabs = G.tab_rects_along_y(P.BASE_END_TABS_Y, P.TAB_LEN, x1 - 0.01, P.END_X1)
    tabs += G.tab_rects_along_y(P.BASE_END_TABS_Y, P.TAB_LEN, -P.END_X1, x0 + 0.01)
    out = unary_union([out] + tabs)
    slots = []
    for sy in (1, -1):
        a, b = sorted((sy * P.LW_Y0, sy * P.UW_Y0))
        slots += _slots_x(P.LW_TABS_X, P.TAB_LEN, a, b)
        a, b = sorted((sy * P.UW_Y0, sy * P.BODY_HALF_W))
        slots += _slots_x(P.UW_BASE_TABS_X, P.TAB_LEN, a, b)
    for bx in P.BULKHEAD_X:
        slots += _slots_y(P.BULKHEAD_BASE_TABS_Y, P.TAB_LEN, bx, bx + T)
    out = out.difference(unary_union(slots))
    holes = [(x, y, P.HOLE_M3) for x, y in P.PCB_STANDOFFS]
    holes += [(x, y, P.HOLE_M3) for x, y in P.BATT_SCREWS]
    holes += [(x, y, d) for x, y, d in P.WIRE_HOLES]
    return G.Flat("base_plate", out, holes, label="BASE")


def deck() -> G.Flat:
    hl, hw = P.END_X1, P.BODY_HALF_W
    out = G.rect(-hl, -hw, hl, hw)
    slots = []
    for sy in (1, -1):
        a, b = sorted((sy * P.UW_Y0, sy * P.BODY_HALF_W))
        slots += _slots_x(P.UW_DECK_TABS_X, P.TAB_LEN, a, b)
    for sx in (1, -1):
        a, b = sorted((sx * P.END_X0, sx * P.END_X1))
        slots += _slots_y(P.END_DECK_TABS_Y, P.TAB_LEN, a, b)
    ui = P.DECK_UI
    sx_, sy_, sw, sh = ui["switch"]
    windows = [G.rect(sx_ - sw / 2, sy_ - sh / 2, sx_ + sw / 2, sy_ + sh / 2)]
    out = out.difference(unary_union(slots + windows))
    holes = [(x, y, P.HOLE_M3) for x, y in P.DECK_SCREWS]
    bx, by, bd = ui["button"]
    holes.append((bx, by, bd))
    holes += [(x, y, 3.2) for x, y in ui["leds"]]
    keep_out = unary_union(slots + windows + [G.disc(x, y, d / 2 + 1.2) for x, y, d in holes])
    for gx in P.DECK_GRID_X:
        for gy in P.DECK_GRID_Y:
            if G.disc(gx, gy, P.TECHNIC_HOLE_PLY / 2 + 1.0).intersects(keep_out):
                continue
            holes.append((gx, gy, P.TECHNIC_HOLE_PLY))
    return G.Flat("deck", out, holes, label="DECK")


def lower_wall(side: int) -> G.Flat:
    out = G.rect(-P.END_X0, P.WALL_Z0, P.END_X0, P.BASE_Z0)
    tabs = G.tab_rects_along_x(P.LW_TABS_X, P.TAB_LEN, P.BASE_Z0 - 0.01, P.BASE_Z1)
    z0, z1 = P.LW_END_TAB_Z
    tabs += [G.rect(P.END_X0 - 0.01, z0, P.END_X1, z1), G.rect(-P.END_X1, z0, -P.END_X0 + 0.01, z1)]
    out = unary_union([out] + tabs)
    bz0, bz1 = P.BULKHEAD_SIDE_TAB_Z
    slots = [G.rect(bx - C / 2, bz0 - C / 2, bx + T + C / 2, bz1 + C / 2) for bx in P.BULKHEAD_X]
    out = out.difference(unary_union(slots))
    holes = [(P.X_REAR, AX, P.AXLE_BOSS_HOLE), (P.X_FRONT, AX, P.AXLE_BOSS_HOLE)]
    holes += [(bx, bz, P.THROUGH_BOSS_HOLE) for bx, bz in P.POD_THROUGH_BOSSES[side]]
    holes.append((P.FRONT_CLAMP_BOSS[0], P.FRONT_CLAMP_BOSS[1], P.THROUGH_BOSS_HOLE))
    holes.append((P.TENS_PIVOT[0], P.TENS_PIVOT[1], P.HOLE_M3 + 0.2))
    holes.append((PP.motor_x(side), AX, P.SHAFT_RELIEF_D))
    tag = "L" if side > 0 else "R"
    return G.Flat(f"lower_wall_{'left' if side > 0 else 'right'}", out, holes, label=f"LW-{tag}")


def upper_wall(side: int) -> G.Flat:
    out = G.rect(-P.END_X0, P.BASE_Z1, P.END_X0, P.DECK_Z0)
    tabs = G.tab_rects_along_x(P.UW_BASE_TABS_X, P.TAB_LEN, P.BASE_Z0, P.BASE_Z1 + 0.01)
    tabs += G.tab_rects_along_x(P.UW_DECK_TABS_X, P.TAB_LEN, P.DECK_Z0 - 0.01, P.DECK_Z1)
    z0, z1 = P.UW_END_TAB_Z
    tabs += [G.rect(P.END_X0 - 0.01, z0, P.END_X1, z1), G.rect(-P.END_X1, z0, -P.END_X0 + 0.01, z1)]
    out = unary_union([out] + tabs)
    window = unary_union([G.disc(8.0, 40.0, 4.0), G.disc(36.0, 40.0, 4.0), G.rect(8.0, 36.0, 36.0, 44.0)])
    out = out.difference(window)
    tag = "L" if side > 0 else "R"
    return G.Flat(f"upper_wall_{'left' if side > 0 else 'right'}", out, [], label=f"UW-{tag}")


def end_wall(end: int) -> G.Flat:
    out = unary_union([G.rect(-P.UW_Y0, P.WALL_Z0, P.UW_Y0, P.BASE_Z0 + 0.01), G.rect(-P.BODY_HALF_W, P.BASE_Z0, P.BODY_HALF_W, P.DECK_Z0)])
    tabs = G.tab_rects_along_x(P.END_DECK_TABS_Y, P.TAB_LEN, P.DECK_Z0 - 0.01, P.DECK_Z1)
    out = unary_union([out] + tabs)
    slots = []
    for sy in (1, -1):
        a, b = sorted((sy * P.LW_Y0, sy * P.UW_Y0))
        z0, z1 = P.LW_END_TAB_Z
        slots.append(G.rect(a - C / 2, z0 - C / 2, b + C / 2, z1 + C / 2))
        a, b = sorted((sy * P.UW_Y0, sy * P.BODY_HALF_W))
        z0, z1 = P.UW_END_TAB_Z
        slots.append(G.rect(a - C / 2, z0 - C / 2, b + C / 2, z1 + C / 2))
    slots += [G.rect(c - (P.TAB_LEN + C) / 2, P.BASE_Z0 - C / 2, c + (P.TAB_LEN + C) / 2, P.BASE_Z1 + C / 2) for c in P.BASE_END_TABS_Y]
    zc = P.FLANGE_Z[end]
    wy, wz = P.PORT_WINDOW
    slots.append(G.rect(-wy / 2, zc - wz / 2, wy / 2, zc + wz / 2))
    out = out.difference(unary_union(slots))
    holes = [(sy * P.FLANGE_HOLE_DY, zc + sz * P.FLANGE_HOLE_DZ, P.HOLE_M3) for sy in (-1, 1) for sz in (-1, 1)]
    return G.Flat(f"end_wall_{'front' if end > 0 else 'rear'}", out, holes, label="END-F" if end > 0 else "END-R")


def bulkhead(i: int) -> G.Flat:
    out = G.rect(-P.LW_Y0, P.WALL_Z0, P.LW_Y0, P.BASE_Z0)
    z0, z1 = P.BULKHEAD_SIDE_TAB_Z
    tabs = [G.rect(P.LW_Y0 - 0.01, z0, P.UW_Y0, z1), G.rect(-P.UW_Y0, z0, -P.LW_Y0 + 0.01, z1)]
    tabs += G.tab_rects_along_x(P.BULKHEAD_BASE_TABS_Y, P.TAB_LEN, P.BASE_Z0 - 0.01, P.BASE_Z1)
    out = unary_union([out] + tabs)
    out = out.difference(unary_union([G.disc(0.0, 21.0, 4.5), G.disc(-14.0, 17.0, 3.5), G.disc(14.0, 17.0, 3.5)]))
    return G.Flat(f"bulkhead_{i}", out, [], label=f"BH{i}")


def wood_bodies() -> List[G.Body]:
    out: List[G.Body] = []
    bp = base_plate()
    out.append(G.Body(bp.name, G.place_xy(bp.solid_local(), P.BASE_Z0), "wood", G.WOOD, bp, "skateboard"))
    dk = deck()
    out.append(G.Body(dk.name, G.place_xy(dk.solid_local(), P.DECK_Z0), "wood", G.WOOD_DARK, dk, "skateboard"))
    for s in (1, -1):
        lw = lower_wall(s)
        out.append(G.Body(lw.name, G.place_xz(lw.solid_local(), P.LW_Y0 if s > 0 else -P.UW_Y0), "wood", G.WOOD, lw, "skateboard"))
        uw = upper_wall(s)
        out.append(G.Body(uw.name, G.place_xz(uw.solid_local(), P.UW_Y0 if s > 0 else -P.BODY_HALF_W), "wood", G.WOOD, uw, "skateboard"))
    for e in (1, -1):
        ew = end_wall(e)
        out.append(G.Body(ew.name, G.place_yz(ew.solid_local(), P.END_X0 if e > 0 else -P.END_X1), "wood", G.WOOD, ew, "skateboard"))
    for i, bx in enumerate(P.BULKHEAD_X):
        bh = bulkhead(i + 1)
        out.append(G.Body(bh.name, G.place_yz(bh.solid_local(), bx), "wood", G.WOOD, bh, "skateboard"))
    return out


def printed_bodies() -> List[G.Body]:
    out = []
    for name, shape, pname in PP.skateboard_printed():
        color = G.PRINTED_ACCENT if any(k in name for k in ("pulley", "gear", "pinion")) else G.PRINTED
        out.append(G.Body(name, shape, "printed", color, None, "skateboard", False, pname))
    return out


def _belt(side: int) -> cq.Shape:
    def stadium(r):
        return G.hull(G.disc(P.X_REAR, AX, r), G.disc(P.X_FRONT, AX, r))
    ring = stadium(P.BELT_OUT_R).difference(stadium(P.BELT_IN_R))
    s = G.xz_prism(ring, P.BELT_Y[0], P.BELT_Y[1])
    return s if side > 0 else G.mirror_y(s)


def _n20(side: int) -> cq.Shape:
    xm = PP.motor_x(side)
    f = P.MOTOR_FACE_Y_V4
    s = G.box3(xm - 6, f - 9, AX - 5, xm + 6, f, AX + 5)
    s = s.fuse(G.box3(xm - 6, f - 24, AX - 5, xm + 6, f - 9 + 0.01, AX + 5))
    s = s.fuse(G.cyl_y(xm, AX, 3.0, f - 0.01, f + 10))
    return s if side > 0 else G.mirror_y(s)


def ref_bodies() -> List[G.Body]:
    out: List[G.Body] = []
    for s, tag in ((1, "left"), (-1, "right")):
        out.append(G.Body(f"n20_{tag}", _n20(s), "ref", G.MOTOR, group="skateboard"))
        out.append(G.Body(f"belt_{tag}", _belt(s), "ref", G.RUBBER, group="skateboard"))
        brg = G.cyl_y(P.TENS_BRG[0], P.TENS_BRG[1], P.BRG_D, P.BRG_Y[0], P.BRG_Y[1]).cut(
            G.cyl_y(P.TENS_BRG[0], P.TENS_BRG[1], 3.0, P.BRG_Y[0] - 1, P.BRG_Y[1] + 1))
        out.append(G.Body(f"bearing623_{tag}", brg if s > 0 else G.mirror_y(brg), "ref", G.STEEL, group="skateboard"))
        for x, pos in ((P.X_REAR, "rear"), (P.X_FRONT, "front")):
            w = G.cyl_y(x, AX, P.WHEEL_D, P.WHEEL_Y0, P.WHEEL_Y0 + P.WHEEL_W).cut(
                G.cyl_y(x, AX, 18.0, P.WHEEL_Y0 + P.WHEEL_W - 3.0, P.WHEEL_Y0 + P.WHEEL_W + 1))
            out.append(G.Body(f"wheel_{pos}_{tag}", w if s > 0 else G.mirror_y(w), "ref", G.RUBBER, group="skateboard"))
            ax = G.cyl_y(x, AX, P.AXLE_D, P.AXLE_Y[0], P.AXLE_Y[1])
            out.append(G.Body(f"axle_{pos}_{tag}", ax if s > 0 else G.mirror_y(ax), "ref", "#555555", group="skateboard"))
    b = P.BATT
    out.append(G.Body("battery_4xAA", G.box3(b["x0"], -b["w"] / 2, P.BASE_Z1, b["x1"], b["w"] / 2, P.BASE_Z1 + b["h"]), "ref", G.BATTERY, group="skateboard"))
    zpcb = P.BASE_Z1 + P.STANDOFF_H
    out.append(G.Body("pcb", G.box3(P.PCB_X0, -P.PCB_Y, zpcb, P.PCB_X1, P.PCB_Y, zpcb + P.PCB_T), "ref", G.PCB_GREEN, group="skateboard"))
    out.append(G.Body("pcb_parts_envelope", G.box3(P.PCB_X0 + 1, -P.PCB_Y + 1, zpcb + P.PCB_T, P.PCB_X1 - 1, P.PCB_Y - 1, zpcb + P.PCB_T + P.PCB_PARTS_H), "ref", "#3d9b5b", group="skateboard"))
    for i, (x, y) in enumerate(P.PCB_STANDOFFS):
        out.append(G.Body(f"standoff_{i}", G.cyl_z(x, y, 5.0, P.BASE_Z1, zpcb), "ref", STEEL_NYLON, group="skateboard"))
    ey, ez, ex = P.PORT_ENVELOPE
    for e in (1, -1):
        zc = P.FLANGE_Z[e]
        x0, x1 = (P.END_X1 - ex, P.END_X1) if e > 0 else (-P.END_X1, -P.END_X1 + ex)
        out.append(G.Body(f"jst_port_{'front' if e > 0 else 'rear'}", G.box3(x0, -ey / 2, zc - ez / 2, x1, ey / 2, zc + ez / 2), "ref", "#eeeeee", group="skateboard"))
    return out


def build() -> List[G.Body]:
    return wood_bodies() + printed_bodies() + ref_bodies()
