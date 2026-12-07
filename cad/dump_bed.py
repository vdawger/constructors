import math
from typing import List, Tuple

import cadquery as cq
from shapely.ops import unary_union

import geom as G
import linkage as L
import params as P
from actuator import ScrewDrive

T = P.PLY_T
C = P.SLOT_CLR
Z0, Z1 = P.SADDLE_Z0, P.SADDLE_Z1
H = P.DUMP_H
FLOOR_Z0 = H[1] + P.DUMP_FLOOR_ABOVE_H
FLOOR_Z1 = FLOOR_Z0 + T
REAR_X1 = -P.END_X1
REAR_X0 = REAR_X1 - T
BED_X1 = H[0] + P.DUMP_BED_LEN
FRONT_X0 = BED_X1 - T
HW = P.DUMP_BED_HALF_W
SIDE_Y0 = HW - T
SIDE_TOP = FLOOR_Z1 + P.DUMP_SIDE_H
FLOOR_SIDE_TABS_U = (15.0, 60.0, 100.0)
FRONT_SIDE_TAB_V = (14.0, 24.0)
FRONT_FLOOR_TABS_Y = (-25.0, 25.0)
RAIL_REAR_TAB_Z = (54.0, 57.0)
RAIL_FRONT_TAB_Z = (60.0, 66.0)
STRIP_TAB_HALF_Y = 6.0
FRONT_BOTTOM_TABS = ((2.0, 8.0), (-8.0, -2.0))
EAR_TAB_Z = (49.0, 57.0)
TAILGATE_PIVOT = (H[0] + P.DUMP_TAILGATE_PIVOT_UV[0], H[1] + P.DUMP_TAILGATE_PIVOT_UV[1])
TAILGATE_HALF_Y = SIDE_Y0 - 0.2
TAILGATE_Z = (FLOOR_Z1 + 0.2, TAILGATE_PIVOT[1] - 4.0)
CLIP_Y = (30.0, 38.0)

DOWN = L.dump_pose(0.0)
UP = L.dump_pose(1.0)
X_LO = min(DOWN.carriage_x, UP.carriage_x)
X_HI = max(DOWN.carriage_x, UP.carriage_x)
DRIVE = ScrewDrive(P.DUMP_MOTOR_REAR_X, -1, 0.0, "dump_act")
DRIVE.tail_a = DRIVE.a_of(X_LO - P.ACT_CAR_HALF_L - 1.0)
B0 = DOWN.b


def _slot(x0, y0, x1, y1):
    return G.rect(x0 - C / 2, y0 - C / 2, x1 + C / 2, y1 + C / 2)


def strip() -> G.Flat:
    hy = P.DUMP_STRIP_HALF_Y
    x0, x1 = P.DUMP_STRIP_X
    out = unary_union([G.rect(REAR_X1, -hy, x1, hy), G.rect(x0, -STRIP_TAB_HALF_Y, REAR_X1 + 0.01, STRIP_TAB_HALF_Y),
                       G.rect(-56.0, -19.5, -48.0, 19.5)])
    cuts = [_slot(P.DUMP_FRONT_PLATE_X, a, P.DUMP_FRONT_PLATE_X + T, b) for a, b in FRONT_BOTTOM_TABS]
    cuts.append(DRIVE.slot(X_LO, X_HI))
    cuts += [DRIVE.switch_window(DRIVE.switch_x(X_LO, False)), DRIVE.switch_window(DRIVE.switch_x(X_HI, True))]
    out = out.difference(unary_union(cuts))
    holes = [(x, y, P.DECK_PIN_D) for x, y in P.DUMP_DECK_PINS]
    holes += DRIVE.saddle_holes()
    return G.Flat("dump_strip", out, holes, label="DB-STRIP")


def rail() -> G.Flat:
    x0, x1 = P.END_X1 * -1, P.DUMP_RAIL_X[1]
    out = G.rect(x0, Z0, x1, FLOOR_Z0)
    out = unary_union([out, G.rect(REAR_X0, RAIL_REAR_TAB_Z[0], x0 + 0.01, RAIL_REAR_TAB_Z[1])])
    notches = [G.rect(x - 4.0, Z0 - 1, x + 4.0, Z1) for x, y in P.DECK_SCREWS if y > 0]
    out = out.difference(unary_union(notches + [_slot(P.DUMP_FRONT_PLATE_X, RAIL_FRONT_TAB_Z[0], P.DUMP_FRONT_PLATE_X + T, RAIL_FRONT_TAB_Z[1])]))
    window = G.rect(-36.0, Z1 + 6.0, 30.0, FLOOR_Z0 - 6.0)
    out = out.difference(window)
    return G.Flat("dump_rail", out, [], qty=2, label="DB-RAIL")


def front_plate() -> G.Flat:
    y0 = P.DUMP_RAIL_Y[0]
    out = G.rect(-y0, Z1, y0, P.DUMP_FRONT_PLATE_TOP)
    tabs = [G.rect(-P.DUMP_RAIL_Y[1], RAIL_FRONT_TAB_Z[0], P.DUMP_RAIL_Y[1], RAIL_FRONT_TAB_Z[1])]
    tabs += [G.rect(a, Z0, b, Z1 + 0.01) for a, b in FRONT_BOTTOM_TABS]
    out = unary_union([out] + tabs).difference(G.rect(-16.0, Z1 + 4.0, 16.0, P.DUMP_FRONT_PLATE_TOP - 4.0))
    return G.Flat("dump_front_plate", out, [], label="DB-FRONT")


def rear_plate() -> G.Flat:
    rp = P.DUMP_REAR_PLATE
    out = G.rect(-rp["half_y"], rp["z0"], rp["half_y"], rp["z1"])
    cuts = []
    for s in (1, -1):
        a, b = sorted((s * P.DUMP_RAIL_Y[0], s * P.DUMP_RAIL_Y[1]))
        cuts.append(_slot(a, RAIL_REAR_TAB_Z[0], b, RAIL_REAR_TAB_Z[1]))
        a, b = sorted((s * P.DUMP_EAR_Y[0], s * P.DUMP_EAR_Y[1]))
        cuts.append(_slot(a, EAR_TAB_Z[0], b, EAR_TAB_Z[1]))
    cuts.append(_slot(-STRIP_TAB_HALF_Y, Z0, STRIP_TAB_HALF_Y, Z1))
    zc = P.FLANGE_Z[-1]
    wy, wz = P.PORT_WINDOW
    cuts.append(G.rect(-wy / 2, zc - wz / 2, wy / 2, zc + wz / 2))
    out = out.difference(unary_union(cuts))
    holes = [(sy * P.FLANGE_HOLE_DY, zc + sz * P.FLANGE_HOLE_DZ, P.HOLE_M3) for sy in (-1, 1) for sz in (-1, 1)]
    return G.Flat("dump_rear_plate", out, holes, label="DB-REAR")


def ear() -> G.Flat:
    z1 = P.DUMP_REAR_PLATE["z1"]
    out = G.hull(G.disc(*H, 5.5), G.rect(-74.0, 46.0, REAR_X0, z1)).difference(G.rect(REAR_X0, 0.0, 0.0, z1))
    out = unary_union([out, G.rect(REAR_X0 - 0.01, EAR_TAB_Z[0], REAR_X1, EAR_TAB_Z[1])])
    return G.Flat("dump_hinge_ear", out, [(H[0], H[1], P.BUSHING_HOLE)], qty=2, label="DB-EAR")


def floor() -> G.Flat:
    yi = SIDE_Y0
    out = G.rect(H[0], -yi + C, FRONT_X0, yi - C)
    tabs = []
    for s in (1, -1):
        a, b = sorted((s * (yi - 0.01), s * HW))
        tabs += [G.rect(H[0] + u - 5.0, a, H[0] + u + 5.0, b) for u in FLOOR_SIDE_TABS_U]
    tabs += [G.rect(FRONT_X0 - 0.01, y - 5.0, BED_X1, y + 5.0) for y in FRONT_FLOOR_TABS_Y]
    out = unary_union([out] + tabs)
    cuts = []
    for s in (1, -1):
        a, b = sorted((s * P.DUMP_HINGE_LUG_Y[0], s * P.DUMP_HINGE_LUG_Y[1]))
        cuts.append(_slot(H[0] + 2.0, a, H[0] + 8.0, b))
        a, b = sorted((s * P.ACT_CHEEK_Y[0], s * P.ACT_CHEEK_Y[1]))
        cuts.append(_slot(H[0] + 106.0, a, H[0] + 114.0, b))
    return G.Flat("dump_floor", out.difference(unary_union(cuts)), [], label="DB-FLOOR")


def side() -> G.Flat:
    pu, pv = TAILGATE_PIVOT
    body = G.rect(H[0], FLOOR_Z0, BED_X1, SIDE_TOP)
    ear_ = G.hull(G.disc(pu, pv, 4.5), G.rect(H[0] - 6.0, SIDE_TOP - 9.0, H[0] + 4.0, SIDE_TOP))
    out = unary_union([body, ear_])
    cuts = [_slot(H[0] + u - 5.0, FLOOR_Z0, H[0] + u + 5.0, FLOOR_Z1) for u in FLOOR_SIDE_TABS_U]
    v0, v1 = FRONT_SIDE_TAB_V
    cuts.append(_slot(FRONT_X0, H[1] + v0, BED_X1, H[1] + v1))
    out = out.difference(unary_union(cuts))
    return G.Flat("dump_side", out, [(pu, pv, P.HOLE_M3)], qty=2, label="DB-SIDE")


def front_wall() -> G.Flat:
    top = FLOOR_Z0 + P.DUMP_FRONT_H + 4.0
    out = G.rect(-SIDE_Y0 + C, FLOOR_Z0, SIDE_Y0 - C, top)
    v0, v1 = FRONT_SIDE_TAB_V
    out = unary_union([out, G.rect(-HW, H[1] + v0, HW, H[1] + v1)])
    cuts = [_slot(y - 5.0, FLOOR_Z0, y + 5.0, FLOOR_Z1) for y in FRONT_FLOOR_TABS_Y]
    return G.Flat("dump_front_wall", out.difference(unary_union(cuts)), [], label="DB-HEAD")


def hinge_lug() -> G.Flat:
    out = G.hull(G.disc(*H, 5.5), G.rect(H[0] - 5.5, FLOOR_Z0 - 3.0, H[0] + 10.0, FLOOR_Z0))
    out = unary_union([out, G.rect(H[0] + 2.0, FLOOR_Z0 - 0.01, H[0] + 8.0, FLOOR_Z1)])
    return G.Flat("dump_hinge_lug", out, [(H[0], H[1], P.BUSHING_HOLE)], qty=2, label="DB-HLUG")


def lift_lug() -> G.Flat:
    out = G.hull(G.disc(*B0, 5.5), G.rect(H[0] + 104.0, FLOOR_Z0 - 3.0, FRONT_X0 - 0.5, FLOOR_Z0))
    out = unary_union([out, G.rect(H[0] + 106.0, FLOOR_Z0 - 0.01, H[0] + 114.0, FLOOR_Z1)])
    return G.Flat("dump_lift_lug", out, [(B0[0], B0[1], P.BUSHING_HOLE)], qty=2, label="DB-LLUG")


def act_link() -> G.Flat:
    c = (DOWN.carriage_x, P.ACT_PIN_Z)
    out = G.hull(G.disc(*c, P.ACT_LINK_W / 2), G.disc(*B0, P.ACT_LINK_W / 2))
    return G.Flat("dump_act_link", out, [(c[0], c[1], P.BUSHING_HOLE), (B0[0], B0[1], P.BUSHING_HOLE)], qty=2, label="DB-LINK")


def tailgate() -> G.Flat:
    out = G.rect(-TAILGATE_HALF_Y, TAILGATE_Z[0], TAILGATE_HALF_Y, TAILGATE_Z[1])
    return G.Flat("dump_tailgate", out, [], label="DB-GATE")


def flats() -> List[G.Flat]:
    return [strip(), rail(), front_plate(), rear_plate(), ear(), floor(), side(), front_wall(), hinge_lug(), lift_lug(), act_link(), tailgate()]


def tailgate_clip() -> cq.Shape:
    px, pz = TAILGATE_PIVOT
    body = G.box3(px - 3.5, CLIP_Y[0], TAILGATE_Z[1] - 3.5, px + 3.5, CLIP_Y[1], pz + 3.5)
    body = body.cut(G.box3(px - T / 2 - 0.05, CLIP_Y[0] - 0.1, TAILGATE_Z[1] - 3.6, px + T / 2 + 0.05, CLIP_Y[1] + 0.1, TAILGATE_Z[1] + 0.1))
    return body.cut(G.cyl_y(px, pz, P.HOLE_M3, CLIP_Y[0] - 0.1, CLIP_Y[1] + 0.1))


def _rot_bed(shape: cq.Shape, beta: float) -> cq.Shape:
    return G.rot_xz(shape, H[0], H[1], math.degrees(beta))


def _mirror_pair(shape: cq.Shape) -> Tuple[cq.Shape, cq.Shape]:
    return shape, G.mirror_y(shape)


def bodies(t: float) -> List[G.Body]:
    pose = L.dump_pose(t)
    beta = pose.beta
    W, WD = G.WOOD, G.WOOD_DARK
    out: List[G.Body] = []
    st = strip()
    out.append(G.Body(st.name, G.place_xy(st.solid_local(), Z0), "wood", WD, st, "dump"))
    rl = rail()
    for s in (1, -1):
        y0 = P.DUMP_RAIL_Y[0] if s > 0 else -P.DUMP_RAIL_Y[1]
        out.append(G.Body(f"dump_rail_{'left' if s > 0 else 'right'}", G.place_xz(rl.solid_local(), y0), "wood", W, rl, "dump"))
    fp = front_plate()
    out.append(G.Body(fp.name, G.place_yz(fp.solid_local(), P.DUMP_FRONT_PLATE_X), "wood", W, fp, "dump"))
    rp = rear_plate()
    out.append(G.Body(rp.name, G.place_yz(rp.solid_local(), REAR_X0), "wood", W, rp, "dump"))
    er = ear()
    for s in (1, -1):
        y0 = P.DUMP_EAR_Y[0] if s > 0 else -P.DUMP_EAR_Y[1]
        out.append(G.Body(f"dump_hinge_ear_{'left' if s > 0 else 'right'}", G.place_xz(er.solid_local(), y0), "wood", W, er, "dump"))

    bed = []
    fl = floor()
    bed.append((fl.name, G.place_xy(fl.solid_local(), FLOOR_Z0), fl))
    sd = side()
    for s in (1, -1):
        y0 = SIDE_Y0 if s > 0 else -HW
        bed.append((f"dump_side_{'left' if s > 0 else 'right'}", G.place_xz(sd.solid_local(), y0), sd))
    fw = front_wall()
    bed.append((fw.name, G.place_yz(fw.solid_local(), FRONT_X0), fw))
    for flat, yr in ((hinge_lug(), P.DUMP_HINGE_LUG_Y), (lift_lug(), P.ACT_CHEEK_Y)):
        for s in (1, -1):
            y0 = yr[0] if s > 0 else -yr[1]
            bed.append((f"{flat.name}_{'left' if s > 0 else 'right'}", G.place_xz(flat.solid_local(), y0), flat))
    for name, sh, flat in bed:
        out.append(G.Body(name, _rot_bed(sh, beta), "wood", WD, flat, "dump", True))

    pv = L.bed_point(P.DUMP_TAILGATE_PIVOT_UV[0], P.DUMP_TAILGATE_PIVOT_UV[1], beta)
    dx, dz = pv[0] - TAILGATE_PIVOT[0], pv[1] - TAILGATE_PIVOT[1]
    tg = tailgate()
    tg_s = G.place_yz(tg.solid_local(), TAILGATE_PIVOT[0] - T / 2).translate(cq.Vector(dx, 0, dz))
    out.append(G.Body(tg.name, tg_s, "wood", W, tg, "dump", True))
    clip = tailgate_clip().translate(cq.Vector(dx, 0, dz))
    for s, sh in zip((1, -1), _mirror_pair(clip)):
        out.append(G.Body(f"dump_tailgate_clip_{'left' if s > 0 else 'right'}", sh, "printed", G.PRINTED, None, "dump", True, "dump_tailgate_clip"))
    out.append(G.Body("dump_tailgate_rod_m3", G.cyl_y(pv[0], pv[1], 2.9, -HW - 1.0, HW + 1.0), "ref", G.STEEL, group="dump", moving=True))

    c0 = (DOWN.carriage_x, P.ACT_PIN_Z)
    c1 = (pose.carriage_x, P.ACT_PIN_Z)
    dk = math.degrees(L.ang(L.sub(pose.b, c1)) - L.ang(L.sub(B0, c0)))
    lk = act_link()
    for s in (1, -1):
        y0 = P.ACT_LINK_Y[0] if s > 0 else -P.ACT_LINK_Y[1]
        sh = G.place_xz(lk.solid_local(), y0)
        sh = G.rot_xz(sh, c0[0], c0[1], dk).translate(cq.Vector(c1[0] - c0[0], 0, 0))
        out.append(G.Body(f"dump_act_link_{'left' if s > 0 else 'right'}", sh, "wood", W, lk, "dump", True))

    out.append(G.Body("dump_hinge_pin_m3", G.cyl_y(H[0], H[1], 2.9, -P.DUMP_EAR_Y[1] - 1.0, P.DUMP_EAR_Y[1] + 1.0), "ref", G.STEEL, group="dump"))
    out += DRIVE.bodies(pose.carriage_x, X_LO, X_HI)
    return out


def printed_unique() -> List[Tuple[str, cq.Shape, int]]:
    return [("dump_tailgate_clip", tailgate_clip(), 2)]
