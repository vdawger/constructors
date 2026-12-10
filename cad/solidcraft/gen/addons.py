import math
from typing import Dict, List, Tuple

import body as B
import etch as E
import g2
import hw
import kin
import linkage as L
import params as P
import skate
from sc_actuator import Drive
from flats import Flat, emit_flat
from sc import Script, frame_custom, frame_xy, frame_xz, frame_yz
from shapely.geometry import Point, box
from shapely.ops import unary_union

T = P.PLY_T
C = P.SLOT_CLR
OUT = 2.0
WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
PRINTED = "#2f7fc1"
ACCENT = "#f2b705"
STEEL = "#9aa1ab"

SZ0, SZ1 = P.V05_SADDLE_Z0, P.V05_SADDLE_Z1
DZ = P.V05_DZ
ZP = kin.ZP
O1, O2 = kin.O1, kin.O2
P0, Q0 = kin.P0, kin.Q0
OC, C0, D0 = kin.OC, kin.C0, kin.D0
LD_DOWN = kin.loader_pose(0.0)
LD_UP = kin.loader_pose(1.0)
LD_X_LO = min(LD_DOWN.carriage_x, LD_UP.carriage_x)
LD_X_HI = max(LD_DOWN.carriage_x, LD_UP.carriage_x)
LD_DRIVE = Drive(1, LD_X_LO, LD_X_HI, "loader_act")
TOWER_TABS_X = (14.0, 40.0)
MOUNT_TABS_Y = (-20.0, 20.0)
BRACE_SIDE_TAB_Z = (68.0, 78.0)
BRACE_BASE_TABS_Y = (-25.0, 25.0)


def _slot(x0, y0, x1, y1):
    return (x0 - C / 2, y0 - C / 2, x1 + C / 2, y1 + C / 2)


def check_layout() -> None:
    holes = set(skate.lego_holes())
    for name, pins in (("loader", P.V05_LOADER_DECK_PINS), ("dump", P.V05_DUMP_DECK_PINS)):
        missing = [p for p in pins if p not in holes]
        if missing:
            raise SystemExit(f"{name} pegs not on a usable deck hole: {missing}")
    for d in (LD_DRIVE, DB_DRIVE):
        if d.gear_gap() < 0.3:
            raise SystemExit(f"{d.p} carriage reaches the gear: gap {d.gear_gap():.2f} mm")
    tr = kin.loader_transmission_deg()
    if tr < P.V05_LOADER_MIN_TRANSMISSION_DEG:
        raise SystemExit(f"loader crank coupler nears toggle: worst transmission angle {tr:.1f} deg")


def emit_pegs(s: Script, prefix: str, pins, group: str) -> None:
    for i, (x, y) in enumerate(pins):
        s.cyl_z(f"{prefix}_peg_{i}", x, y, P.V05_PEG_D, P.V05_DECK_Z0 - P.V05_PEG_BELOW, SZ1, color=PRINTED, group=group)


def ld_saddle() -> Flat:
    f = Flat("loader_saddle", "LD-SADDLE", kit="loader")
    hy = P.LOADER_SADDLE_HALF_Y
    fx0, fx1 = P.LOADER_SADDLE_FRONT_X
    f.add_rects += [(fx0, -hy, fx1, hy), (-P.END_X1, -hy, fx0 + 1, hy)]
    for s in (1, -1):
        a, b = sorted((s * P.LOADER_TOWER_Y[0], s * P.LOADER_TOWER_Y[1]))
        f.cut_rects += [_slot(x - P.TAB_LEN / 2, a, x + P.TAB_LEN / 2, b) for x in TOWER_TABS_X]
    f.cut_rects += [(P.END_X1 - C / 2, y - (P.TAB_LEN + C) / 2, P.END_X1 + T + C / 2, y + (P.TAB_LEN + C) / 2) for y in MOUNT_TABS_Y]
    bx = P.LOADER_BRACE_X
    f.cut_rects += [_slot(bx, y - 3.0, bx + T, y + 3.0) for y in BRACE_BASE_TABS_Y]
    f.cut_rects += [LD_DRIVE.slot(), LD_DRIVE.gear_slot()]
    f.holes += [(x, y, P.DECK_PIN_D) for x, y in P.V05_LOADER_DECK_PINS]
    f.holes += [(x, y, 7.5) for x, y in P.DECK_SCREWS]
    f.holes += [(x, y, 7.5) for x, y in skate.hatch_screws()]
    f.holes += LD_DRIVE.saddle_holes()
    f.etch += [E.diamond_plate(12.5, s0, 52.0, s0 + 16.0, 5.0, 3.4, 1.1) for s0 in (13.0, -29.0)]
    f.etch_faces = ("far",)
    return f


LD_BODY_Z = SZ1 + T
LD_HOOD = B.Shell("loader_hood", "LD-HOOD", "loader", -62.0, -25.2, 27.0, LD_BODY_Z, 60.0, front=False, roof_x=(-63.0, -25.2))
LD_CAB = B.Shell("loader_cab", "LD-CAB", "loader", -25.0, 1.0, 24.0, LD_BODY_Z, 88.0, roof_ov=1.5, end_tab_y=16.5, tab=6.0,
                 windows={"side": [(-20.5, 59.0, -4.5, 81.0)], "front": [(-17.0, 59.0, 17.0, 81.0), (-11.8, SZ0, 11.8, 55.2)],
                          "rear": [(-15.0, 62.0, 15.0, 81.0)]})
LD_STACK = (-33.0, -16.0)
LD_BEACON = (-12.0, 0.0)


def ld_body_floor() -> Flat:
    f = Flat("loader_body_floor", "LD-FLOOR", kit="loader")
    hy = P.BODY_HALF_W
    f.add_rects.append((-63.0, -hy, 4.0, hy))
    f.cut_rects.append((-11.4, -11.8, 4.0 + OUT, 11.8))
    f.cut_rects += LD_HOOD.base_slots() + LD_CAB.base_slots()
    f.etch += [E.stripes(-24.0, s0, 0.0, s0 + 7.5, 2.5) for s0 in (25.0, -32.5)]
    f.etch_faces = ("far",)
    return f


def ld_body() -> Dict[str, Flat]:
    hood = LD_HOOD.flats()
    hood["side"].etch += [E.grille(-56.0, 42.0, -36.0, 53.0, 4, 1.2), E.frame(-60.0, 38.5, -27.5, 55.0, 0.6)]
    hood["rear"].etch += [E.grille(-17.0, 41.0, 17.0, 54.0, 6, 1.2), E.bolts([(-20.5, 51.0), (20.5, 51.0)], 3.5), E.stripes(-21.0, 37.5, 21.0, 39.8, 1.6)]
    hood["roof"].etch += [E.grille(-58.0, -10.0, -42.0, 10.0, 5, 1.2)]
    hood["roof"].holes.append((LD_STACK[0], LD_STACK[1], P.V05_BODY_PEG_HOLE))
    cab = LD_CAB.flats()
    cab["side"].etch += [E.frame(-22.0, 38.5, -3.0, 83.0, 0.6), E.line((-8.0, 55.0), (-4.5, 55.0), 0.9), E.stripes(-21.0, 39.5, -4.0, 43.5, 2.0)]
    cab["roof"].etch.append(E.frame(-24.5, -23.5, 0.5, 23.5, 0.6))
    cab["roof"].holes.append((LD_BEACON[0], LD_BEACON[1], P.V05_BODY_PEG_HOLE))
    return {**{f"hood_{k}": v for k, v in hood.items()}, **{f"cab_{k}": v for k, v in cab.items()}}


def emit_loader_body(s: Script, g: str) -> None:
    emit_flat(s, ld_body_floor(), frame_xy(SZ1), "loader_body_floor", T, WOOD_DARK, g)
    parts = ld_body()
    LD_HOOD.emit(s, {k[5:]: v for k, v in parts.items() if k.startswith("hood_")}, g)
    LD_CAB.emit(s, {k[4:]: v for k, v in parts.items() if k.startswith("cab_")}, g)
    B.emit_stack(s, "loader_exhaust", LD_STACK[0], LD_STACK[1], LD_HOOD.z1, 20.0, g)
    B.emit_beacon(s, "loader_beacon", LD_BEACON[0], LD_BEACON[1], LD_CAB.z1, g)


def ld_mount() -> Flat:
    f = Flat("loader_mount_plate", "LD-MOUNT", kit="loader")
    hy = P.LOADER_MOUNT_HALF_Y
    f.add_rects.append((-hy, P.V05_WALL_Z0, hy, SZ0))
    f.add_rects += [(y - P.TAB_LEN / 2, SZ0 - 1, y + P.TAB_LEN / 2, SZ1) for y in MOUNT_TABS_Y]
    f.holes += [(sy * P.V05_END_SCREW_Y, P.V05_END_SCREW_Z, P.HOLE_M3) for sy in (-1, 1)]
    return f


def ld_tower() -> Flat:
    f = Flat("loader_tower", "LD-TOWER", qty=2, kit="loader")
    x0, x1 = P.LOADER_TOWER_X
    z1 = SZ1
    f.add_hulls.append(([(O1[0], O1[1], 8.5), (O2[0], O2[1], 7.0), (OC[0], OC[1], 8.5)], [(x0, z1), (x1, z1), (x1, z1 + 4), (x0, z1 + 4)]))
    f.add_rects += [(x - P.TAB_LEN / 2, SZ0, x + P.TAB_LEN / 2, z1 + 1) for x in TOWER_TABS_X]
    bx = P.LOADER_BRACE_X
    z0b, z1b = BRACE_SIDE_TAB_Z
    f.cut_polys.append(g2.rect_pts(*_slot(bx, z0b, bx + T, z1b)))
    f.holes += [(O1[0], O1[1], P.BUSHING_HOLE), (O2[0], O2[1], P.BUSHING_HOLE), (OC[0], OC[1], P.BUSHING_HOLE)]
    f.etch += [E.bolt_ring(O1[0], O1[1], 6.0, 6, 1.1), E.bolt_ring(O2[0], O2[1], 5.0, 6, 0.9), E.bolt_ring(OC[0], OC[1], 6.0, 6, 1.1),
               E.stripes(10.0, 37.5, 50.0, 42.5, 2.5),
               E.inset_outline(f.solid(), 3.0, 0.6).difference(box(0.0, 0.0, 60.0, 44.0)).difference(Point(*O1).buffer(9.0)).difference(Point(*O2).buffer(8.0))
               .difference(Point(*OC).buffer(9.0))]
    f.etch_faces = ("near", "far")
    return f


def ld_brace() -> Flat:
    f = Flat("loader_brace", "LD-BRACE", kit="loader")
    hy0 = P.LOADER_TOWER_Y[0]
    wy, wz = P.V05_LOADER_BRACE_WINDOW
    top = wz + 6.0
    z0b, z1b = BRACE_SIDE_TAB_Z
    f.add_rects += [(-hy0, SZ1, hy0, top), (-P.LOADER_TOWER_Y[1], z0b, P.LOADER_TOWER_Y[1], z1b)]
    f.add_rects += [(y - 3.0, SZ0, y + 3.0, SZ1 + 1) for y in BRACE_BASE_TABS_Y]
    f.cut_rects.append((-wy, SZ1 - OUT, wy, wz))
    f.etch.append(unary_union([E.stripes(y0, 36.0, y0 + 9.0, 82.0, 2.5) for y0 in (20.4, -29.4)]))
    f.etch_text.append(("CONSTRUCTORS", 0.0, 87.0, 3.5))
    f.etch_faces = ("far",)
    return f


def ld_arm() -> Flat:
    f = Flat("loader_arm", "LD-ARM", qty=2, kit="loader")
    f.add_hulls.append(([(O1[0], O1[1], 7.5), (P0[0], P0[1], P.LOADER_ARM_W / 2 + 0.5)], ()))
    u = L.sub(P0, O1)
    n = L.norm(u)
    f.holes += [(O1[0], O1[1], 5.2), (P0[0], P0[1], P.BUSHING_HOLE)]
    f.holes += [(O1[0] + r * u[0] / n, O1[1] + r * u[1] / n, P.HOLE_M2) for r in (-4.6, 4.6)]
    f.etch.append(E.inset_outline(f.solid(), 1.6, 0.6).difference(Point(*O1).buffer(9.5)).difference(Point(*P0).buffer(7.5)))
    f.etch_faces = ("near", "far")
    return f


def ld_level() -> Flat:
    f = Flat("loader_level_link", "LD-LVL", qty=2, kit="loader")
    f.add_hulls.append(([(O2[0], O2[1], 5.0), (Q0[0], Q0[1], 5.0)], ()))
    f.holes += [(O2[0], O2[1], P.BUSHING_HOLE), (Q0[0], Q0[1], P.BUSHING_HOLE)]
    return f


def ld_coupler() -> Flat:
    f = Flat("loader_coupler", "LD-CPL", qty=2, kit="loader")
    f.add_hulls.append(([(C0[0], C0[1], 5.0), (D0[0], D0[1], 5.0)], ()))
    f.holes += [(C0[0], C0[1], P.BUSHING_HOLE), (D0[0], D0[1], P.BUSHING_HOLE)]
    return f


def ld_link() -> Flat:
    c = (LD_DOWN.carriage_x, ZP)
    h = LD_DOWN.horn
    f = Flat("loader_act_link", "LD-LINK", qty=2, kit="loader")
    f.add_hulls.append(([(c[0], c[1], P.ACT_LINK_W / 2), (h[0], h[1], P.ACT_LINK_W / 2)], ()))
    f.holes += [(c[0], c[1], P.BUSHING_HOLE), (h[0], h[1], P.BUSHING_HOLE)]
    return f


LD_FLOOR_TAB_X0 = 22.0
LD_BACK_TAB_FRAC = (0.55, 0.85)


def bucket_frame():
    u = L.sub(P.LOADER_Q_DOWN, P0)
    n0 = L.norm(u)
    u = (u[0] / n0, u[1] / n0)
    nrm = (u[1], -u[0])
    off = P.LOADER_BUCKET_BACK_OFFSET
    pb = (P0[0] + off * nrm[0], P0[1] + off * nrm[1])

    def at_z(z):
        k = (z - pb[1]) / u[1]
        return (pb[0] + k * u[0], z)
    z0 = P.V05_LOADER_BUCKET_Z0
    s0 = T * u[0] / u[1]
    b1 = at_z(z0 + T)
    origin = (b1[0] + s0 * u[0], b1[1] + s0 * u[1])
    return u, nrm, at_z(z0), origin, at_z(P.LOADER_BUCKET_TOP_Z)


def bucket_outline():
    _, _, b0, _, bt = bucket_frame()
    lip, z0, zt = P.LOADER_BUCKET_LIP_X, P.V05_LOADER_BUCKET_Z0, P.LOADER_BUCKET_TOP_Z
    return [(b0[0] - 1.5, z0), (lip, z0), (lip, z0 + 5.0), (bt[0] + 8.0, zt + 1.5), (bt[0] - 2.0, zt + 1.5)]


def ld_bucket_side() -> Flat:
    u, nrm, b0, b1, bt = bucket_frame()
    lip = P.LOADER_BUCKET_LIP_X
    z0 = P.V05_LOADER_BUCKET_Z0
    f = Flat("loader_bucket_side", "LD-BKT-SIDE", qty=2, kit="loader")
    f.add_polys.append(bucket_outline())
    f.add_hulls.append(([(P0[0], P0[1], 5.5), (Q0[0], Q0[1], 5.5), (b1[0] - 1.0, b1[1] + 2.0, 2.0), (bt[0] - 1.0, bt[1] - 4.0, 2.0)], ()))
    for x in (b1[0] + LD_FLOOR_TAB_X0, lip - 9.0):
        f.cut_polys.append(g2.rect_pts(*_slot(x - 5.0, z0, x + 5.0, z0 + T)))
    length = math.hypot(bt[0] - b1[0], bt[1] - b1[1])
    for frac in LD_BACK_TAB_FRAC:
        sx, sz = b1[0] + u[0] * length * frac, b1[1] + u[1] * length * frac
        pts = [(sx + a * u[0] + b * nrm[0], sz + a * u[1] + b * nrm[1]) for a, b in ((-4.0 - C / 2, -C / 2), (4.0 + C / 2, -C / 2), (4.0 + C / 2, T + C / 2), (-4.0 - C / 2, T + C / 2))]
        f.cut_polys.append(pts)
    f.holes += [(P0[0], P0[1], P.BUSHING_HOLE), (Q0[0], Q0[1], P.BUSHING_HOLE)]
    f.etch.append(E.stripes(92.0, z0 + 3.8, lip - 3.0, z0 + 8.8, 2.2))
    f.etch_text.append(("L1", 108.0, 20.0, 6.0))
    f.etch_faces = ("near", "far")
    return f


LD_ARM_NOTCH = (16.0, 22.0)


def ld_arm_notches(x0: float, x1: float) -> List[Tuple[float, float, float, float]]:
    y0 = P.LOADER_ARM_Y[0] - 1.0
    return [(x0 - OUT, y0, x1, P.LOADER_BUCKET_Y[0]), (x0 - OUT, -P.LOADER_BUCKET_Y[0], x1, -y0)]


def ld_bucket_floor() -> Flat:
    _, _, b0, b1, _ = bucket_frame()
    lip = P.LOADER_BUCKET_LIP_X
    yi = P.LOADER_BUCKET_Y[0]
    f = Flat("loader_bucket_floor", "LD-FLOOR", kit="loader")
    f.add_rects.append((b0[0] + T, -yi + C, lip, yi - C))
    f.cut_rects += ld_arm_notches(b0[0] + T, b0[0] + T + LD_ARM_NOTCH[0])
    for s in (1, -1):
        a, b = sorted((s * (yi - 1.0), s * P.LOADER_BUCKET_Y[1]))
        f.add_rects += [(x - 5.0, a, x + 5.0, b) for x in (b1[0] + LD_FLOOR_TAB_X0, lip - 9.0)]
    return f


def ld_bucket_back() -> Flat:
    _, _, _, b1, bt = bucket_frame()
    length = math.hypot(bt[0] - b1[0], bt[1] - b1[1])
    yi = P.LOADER_BUCKET_Y[0]
    f = Flat("loader_bucket_back", "LD-BACK", kit="loader")
    f.add_rects.append((0.0, -yi + C, length, yi - C))
    f.cut_rects += ld_arm_notches(0.0, LD_ARM_NOTCH[1])
    for s in (1, -1):
        a, b = sorted((s * (yi - 1.0), s * P.LOADER_BUCKET_Y[1]))
        f.add_rects += [(length * fr - 4.0, a, length * fr + 4.0, b) for fr in LD_BACK_TAB_FRAC]
    return f


def loader_flats() -> List[Flat]:
    return [ld_saddle(), ld_mount(), ld_tower(), ld_brace(), ld_arm(), ld_level(), ld_link(), ld_coupler(), ld_bucket_side(), ld_bucket_floor(), ld_bucket_back(),
            ld_body_floor(), *ld_body().values()]


H = kin.DUMP_H
FLOOR_Z0 = H[1] + P.DUMP_FLOOR_ABOVE_H
FLOOR_Z1 = FLOOR_Z0 + T
REAR_X1 = -P.END_X1
REAR_X0 = REAR_X1 - T
BED_X1 = H[0] + P.DUMP_BED_LEN
FRONT_X0 = BED_X1 - T
HWB = P.DUMP_BED_HALF_W
SIDE_Y0 = HWB - T
SIDE_TOP = FLOOR_Z1 + P.DUMP_SIDE_H
FLOOR_SIDE_TABS_U = (15.0, 60.0, 100.0)
FRONT_SIDE_TAB_V = (14.0, 24.0)
FRONT_FLOOR_TABS_Y = (-25.0, 25.0)
RAIL_REAR_TAB_Z = (54.0 + DZ, 57.0 + DZ)
RAIL_FRONT_TAB_Z = (60.0 + DZ, 66.0 + DZ)
STRIP_TAB_HALF_Y = 6.0
FRONT_BOTTOM_TABS = P.V05_DUMP_FRONT_BOTTOM_TABS
EAR_TAB_Z = (49.0 + DZ, 57.0 + DZ)
REAR_PLATE_Z = (P.V05_DUMP_REAR_PLATE_Z0, P.DUMP_REAR_PLATE["z1"] + DZ)
FRONT_PLATE_TOP = P.DUMP_FRONT_PLATE_TOP + DZ
TG_PIVOT = (H[0] + P.DUMP_TAILGATE_PIVOT_UV[0], H[1] + P.DUMP_TAILGATE_PIVOT_UV[1])
TG_HALF_Y = SIDE_Y0 - 0.2
TG_Z = (FLOOR_Z1 + 0.2, TG_PIVOT[1] - 4.0)
CLIP_Y = (30.0, 38.0)
DB_DOWN = kin.dump_pose(0.0)
DB_UP = kin.dump_pose(1.0)
DB_X_LO = min(DB_DOWN.carriage_x, DB_UP.carriage_x)
DB_X_HI = max(DB_DOWN.carriage_x, DB_UP.carriage_x)
DB_DRIVE = Drive(-1, DB_X_LO, DB_X_HI, "dump_act")
B0 = DB_DOWN.b


def db_strip() -> Flat:
    f = Flat("dump_strip", "DB-STRIP", kit="dump")
    hy = P.V05_DUMP_STRIP_HALF_Y
    x0, x1 = P.DUMP_STRIP_X
    f.add_rects += [(REAR_X1, -hy, x1, hy), (x0, -STRIP_TAB_HALF_Y, REAR_X1 + 1, STRIP_TAB_HALF_Y), (-56.0, -19.5, -48.0, 19.5)]
    f.cut_rects += [_slot(P.DUMP_FRONT_PLATE_X, a, P.DUMP_FRONT_PLATE_X + T, b) for a, b in FRONT_BOTTOM_TABS]
    f.cut_rects += [DB_DRIVE.slot(), DB_DRIVE.gear_slot()]
    f.holes += [(x, y, P.DECK_PIN_D) for x, y in P.V05_DUMP_DECK_PINS]
    f.holes += DB_DRIVE.saddle_holes()
    return f


def db_rail() -> Flat:
    f = Flat("dump_rail", "DB-RAIL", qty=2, kit="dump")
    x0, x1 = -P.END_X1, P.DUMP_RAIL_X[1]
    f.add_rects += [(x0, SZ0, x1, FLOOR_Z0), (REAR_X0, RAIL_REAR_TAB_Z[0], x0 + 1, RAIL_REAR_TAB_Z[1])]
    heads = [x for x, y in P.DECK_SCREWS if y > 0] + [x for x, y in skate.hatch_screws() if y > 0]
    f.cut_rects += [(x - 4.0, SZ0 - OUT, x + 4.0, SZ1) for x in heads]
    f.cut_rects.append((P.DUMP_FRONT_PLATE_X - C / 2, RAIL_FRONT_TAB_Z[0] - C / 2, x1 + OUT, RAIL_FRONT_TAB_Z[1] + C / 2))
    f.cut_rects.append((-36.0, SZ1 + 6.0, 24.0, FLOOR_Z0 - 6.0))
    f.etch.append(E.bolts([(x, FLOOR_Z0 - 3.0) for x in range(-58, 54, 8)], 1.2))
    f.etch_text.append(("D2", -49.0, 44.5, 6.0))
    f.etch_faces = ("near", "far")
    return f


def db_front_plate() -> Flat:
    f = Flat("dump_front_plate", "DB-FRONT", kit="dump")
    y0 = P.DUMP_RAIL_Y[0]
    f.add_rects += [(-y0, SZ1, y0, FRONT_PLATE_TOP), (-P.DUMP_RAIL_Y[1], RAIL_FRONT_TAB_Z[0], P.DUMP_RAIL_Y[1], RAIL_FRONT_TAB_Z[1])]
    f.add_rects += [(a, SZ0, b, SZ1 + 1) for a, b in FRONT_BOTTOM_TABS]
    f.cut_rects.append((-16.0, SZ1 + 4.0, 16.0, FRONT_PLATE_TOP - 4.0))
    f.cut_rects += [_slot(y - 3.0, SZ1, y + 3.0, SZ1 + T) for y in DB_DECK_FRONT_TABS_Y]
    return f


def db_rear_plate() -> Flat:
    rp = P.DUMP_REAR_PLATE
    z0, z1 = REAR_PLATE_Z
    f = Flat("dump_rear_plate", "DB-REAR", kit="dump")
    f.add_rects.append((-rp["half_y"], z0, rp["half_y"], z1))
    for s in (1, -1):
        a, b = sorted((s * P.DUMP_RAIL_Y[0], s * P.DUMP_RAIL_Y[1]))
        f.cut_rects.append(_slot(a, RAIL_REAR_TAB_Z[0], b, RAIL_REAR_TAB_Z[1]))
        a, b = sorted((s * P.DUMP_EAR_Y[0], s * P.DUMP_EAR_Y[1]))
        f.cut_rects.append((a - C / 2, EAR_TAB_Z[0] - C / 2, b + C / 2, z1 + OUT))
    f.cut_rects.append(_slot(-STRIP_TAB_HALF_Y, SZ0, STRIP_TAB_HALF_Y, SZ1))
    f.holes += [(sy * P.V05_END_SCREW_Y, P.V05_END_SCREW_Z, P.HOLE_M3) for sy in (-1, 1)]
    f.etch.append(E.stripes(-30.0, 15.8, 30.0, 23.8, 3.0))
    f.etch_faces = ("near",)
    return f


def db_ear() -> Flat:
    z1 = REAR_PLATE_Z[1]
    f = Flat("dump_hinge_ear", "DB-EAR", qty=2, kit="dump")
    f.add_hulls.append(([(H[0], H[1], 5.5)], [(REAR_X0, z1), (-74.0, z1)]))
    f.add_rects += [(REAR_X0 - 1.0, EAR_TAB_Z[0], REAR_X1, EAR_TAB_Z[1]), (-74.0, 46.0 + DZ, REAR_X0, z1)]
    f.holes.append((H[0], H[1], P.BUSHING_HOLE))
    return f


def db_floor() -> Flat:
    f = Flat("dump_floor", "DB-FLOOR", kit="dump")
    yi = SIDE_Y0
    f.add_rects.append((H[0], -yi + C, FRONT_X0, yi - C))
    for s in (1, -1):
        a, b = sorted((s * (yi - 1.0), s * HWB))
        f.add_rects += [(H[0] + u - 5.0, a, H[0] + u + 5.0, b) for u in FLOOR_SIDE_TABS_U]
    f.add_rects += [(FRONT_X0 - 1, y - 5.0, BED_X1, y + 5.0) for y in FRONT_FLOOR_TABS_Y]
    for s in (1, -1):
        a, b = sorted((s * P.DUMP_HINGE_LUG_Y[0], s * P.DUMP_HINGE_LUG_Y[1]))
        f.cut_rects.append(_slot(H[0] + 2.0, a, H[0] + 8.0, b))
        a, b = sorted((s * P.V05_CHEEK_Y[0], s * P.V05_CHEEK_Y[1]))
        f.cut_rects.append(_slot(H[0] + 106.0, a, H[0] + 114.0, b))
    return f


def db_side() -> Flat:
    pu, pv = TG_PIVOT
    f = Flat("dump_side", "DB-SIDE", qty=2, kit="dump")
    f.add_rects.append((H[0], FLOOR_Z0, BED_X1, SIDE_TOP))
    f.add_hulls.append(([(pu, pv, 4.5)], [(H[0] - 6.0, SIDE_TOP - 9.0), (H[0] + 4.0, SIDE_TOP - 9.0), (H[0] + 4.0, SIDE_TOP), (H[0] - 6.0, SIDE_TOP)]))
    for u in FLOOR_SIDE_TABS_U:
        f.cut_polys.append(g2.rect_pts(*_slot(H[0] + u - 5.0, FLOOR_Z0, H[0] + u + 5.0, FLOOR_Z1)))
    v0, v1 = FRONT_SIDE_TAB_V
    f.cut_polys.append(g2.rect_pts(FRONT_X0 - C / 2, H[1] + v0 - C / 2, BED_X1 + OUT, H[1] + v1 + C / 2))
    f.holes.append((pu, pv, P.HOLE_M3))
    f.etch += body_side_etch(H[0] + 6.0, FRONT_X0 - 4.0, FLOOR_Z1 + 2.5, SIDE_TOP - 3.0)
    f.etch_text.append(("CONSTRUCTORS", -6.0, 0.5 * (FLOOR_Z1 + SIDE_TOP) - 0.5, 7.0))
    f.etch_faces = ("near", "far")
    return f


def body_side_etch(x0: float, x1: float, z0: float, z1: float) -> List:
    r0 = [x0 + 7.0 * i for i in range(3)]
    r1 = [x1 - 7.0 * i for i in range(3)]
    return [E.line((x0, z1), (x1, z1), 0.8), E.line((x0, z0), (x1, z0), 0.8),
            unary_union([box(x - 0.6, z0 + 2.0, x + 0.6, z1 - 2.0) for x in r0 + r1])]


def db_front_wall() -> Flat:
    top = FLOOR_Z0 + P.DUMP_FRONT_H + 4.0
    f = Flat("dump_front_wall", "DB-HEAD", kit="dump")
    v0, v1 = FRONT_SIDE_TAB_V
    f.add_rects += [(-SIDE_Y0 + C, FLOOR_Z0, SIDE_Y0 - C, top), (-HWB, H[1] + v0, HWB, H[1] + v1)]
    f.cut_rects += [_slot(y - 5.0, FLOOR_Z0, y + 5.0, FLOOR_Z1) for y in FRONT_FLOOR_TABS_Y]
    f.etch.append(E.grille(-36.0, FLOOR_Z1 + 5.0, 36.0, top - 5.0, 6, 1.4))
    f.etch_faces = ("far",)
    return f


def db_hinge_lug() -> Flat:
    f = Flat("dump_hinge_lug", "DB-HLUG", qty=2, kit="dump")
    f.add_hulls.append(([(H[0], H[1], 5.5)], [(H[0] - 5.5, FLOOR_Z0 - 3.0), (H[0] + 10.0, FLOOR_Z0 - 3.0), (H[0] + 10.0, FLOOR_Z0), (H[0] - 5.5, FLOOR_Z0)]))
    f.add_rects.append((H[0] + 2.0, FLOOR_Z0 - 1.0, H[0] + 8.0, FLOOR_Z1))
    f.holes.append((H[0], H[1], P.BUSHING_HOLE))
    return f


def db_lift_lug() -> Flat:
    f = Flat("dump_lift_lug", "DB-LLUG", qty=2, kit="dump")
    f.add_hulls.append(([(B0[0], B0[1], 5.5)], [(H[0] + 104.0, FLOOR_Z0 - 3.0), (FRONT_X0 - 0.5, FLOOR_Z0 - 3.0), (FRONT_X0 - 0.5, FLOOR_Z0), (H[0] + 104.0, FLOOR_Z0)]))
    f.add_rects.append((H[0] + 106.0, FLOOR_Z0 - 1.0, H[0] + 114.0, FLOOR_Z1))
    f.holes.append((B0[0], B0[1], P.BUSHING_HOLE))
    return f


def db_link() -> Flat:
    c = (DB_DOWN.carriage_x, ZP)
    f = Flat("dump_act_link", "DB-LINK", qty=2, kit="dump")
    f.add_hulls.append(([(c[0], c[1], P.ACT_LINK_W / 2), (B0[0], B0[1], P.ACT_LINK_W / 2)], ()))
    f.holes += [(c[0], c[1], P.BUSHING_HOLE), (B0[0], B0[1], P.BUSHING_HOLE)]
    return f


def db_tailgate() -> Flat:
    f = Flat("dump_tailgate", "DB-GATE", kit="dump")
    f.add_rects.append((-TG_HALF_Y, TG_Z[0], TG_HALF_Y, TG_Z[1]))
    f.etch.append(E.chevrons(-TG_HALF_Y + 2.5, TG_Z[0] + 2.5, TG_HALF_Y - 2.5, TG_Z[1] - 2.5, 4.0))
    f.etch_faces = ("near",)
    return f


DB_DECK_FRONT_TABS_Y = (-21.0, 21.0)
DB_DECK_X1 = 88.0
DB_CAB = B.Shell("dump_cab", "DB-CAB", "dump", 58.0, 84.0, 38.0, SZ1 + T, 84.0, roof_ov=1.5, end_tab_y=20.0,
                 windows={"side": [(63.0, 61.0, 79.0, 79.0)], "front": [(-31.0, 61.0, 31.0, 79.0)]})
DB_BEACON = (71.0, 0.0)
DB_STACK = (64.0, -32.0)


def db_deck() -> Flat:
    f = Flat("dump_deck", "DB-DECK", kit="dump")
    xf = P.DUMP_FRONT_PLATE_X + T
    yo = DB_CAB.hy + 2.0
    f.add_rects.append((xf, -yo, DB_DECK_X1, yo))
    f.add_rects += [(P.DUMP_FRONT_PLATE_X, y - 3.0, xf + 1.0, y + 3.0) for y in DB_DECK_FRONT_TABS_Y]
    f.cut_rects += DB_CAB.base_slots()
    f.etch.append(E.stripes(84.4, -yo + 2.0, DB_DECK_X1 - 0.4, yo - 2.0, 2.2))
    f.etch_faces = ("far",)
    return f


def db_body() -> Dict[str, Flat]:
    cab = DB_CAB.flats()
    cab["side"].etch += [E.frame(61.5, 38.5, 80.5, 80.0, 0.6), E.line((74.0, 56.0), (78.0, 56.0), 0.9), E.stripes(62.0, 39.5, 80.0, 43.5, 2.0)]
    cab["side"].etch_text.append(("D2", 71.0, 49.0, 5.0))
    cab["front"].etch += [E.grille(-18.0, 41.0, 18.0, 56.0, 5, 1.4), E.bolts([(-27.0, 48.5), (27.0, 48.5)], 6.0), E.stripes(-33.0, 37.5, 33.0, 39.8, 1.6)]
    cab["roof"].etch.append(E.frame(57.0, -37.5, 85.0, 37.5, 0.6))
    cab["roof"].holes += [(DB_BEACON[0], DB_BEACON[1], P.V05_BODY_PEG_HOLE), (DB_STACK[0], DB_STACK[1], P.V05_BODY_PEG_HOLE)]
    return cab


def emit_dump_body(s: Script, g: str) -> None:
    emit_flat(s, db_deck(), frame_xy(SZ1), "dump_deck", T, WOOD_DARK, g)
    DB_CAB.emit(s, db_body(), g)
    B.emit_beacon(s, "dump_beacon", DB_BEACON[0], DB_BEACON[1], DB_CAB.z1, g)
    B.emit_stack(s, "dump_exhaust", DB_STACK[0], DB_STACK[1], DB_CAB.z1, 14.0, g)


def dump_flats() -> List[Flat]:
    return [db_strip(), db_rail(), db_front_plate(), db_rear_plate(), db_ear(), db_floor(), db_side(), db_front_wall(),
            db_hinge_lug(), db_lift_lug(), db_link(), db_tailgate(), db_deck(), *db_body().values()]


def pair_frames_xz(y_left0: float, y_left1: float):
    return [(1, frame_xz(y_left0, T)), (-1, frame_xz(-y_left1, T))]


def emit_loader_base(s: Script) -> None:
    W, WD = WOOD, WOOD_DARK
    g = "loader_frame"
    emit_flat(s, ld_saddle(), frame_xy(SZ0), "loader_saddle", T, WD, g)
    emit_flat(s, ld_mount(), frame_yz(P.END_X1), "loader_mount_plate", T, W, g)
    tw = ld_tower()
    for side, fr in pair_frames_xz(*P.LOADER_TOWER_Y):
        emit_flat(s, tw, fr, f"loader_tower_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    emit_flat(s, ld_brace(), frame_yz(P.LOADER_BRACE_X), "loader_brace", T, W, g)
    for side in (1, -1):
        tag = "left" if side > 0 else "right"
        a, b = (P.LOADER_TOWER_Y[1] + P.BUSHING_FLANGE_T + 0.05, P.V05_LEVEL_Y[0] - 0.05)
        s.cyl_y(f"loader_o2_spacer_{tag}", O2[0], O2[1], 6.0, side * a, side * b, color=PRINTED, group=g)
        s.cyl_y(f"loader_o2_spacer_{tag}", O2[0], O2[1], 3.3, side * (a - 0.1), side * (b + 0.1), op="cut")
    LD_DRIVE.emit_fixed(s, g)
    LD_DRIVE.emit_cover(s, g)
    emit_loader_body(s, g)
    emit_pegs(s, "loader", P.V05_LOADER_DECK_PINS, g)
    g = "loader_rotor"
    arm = ld_arm()
    for side, fr in pair_frames_xz(*P.LOADER_ARM_Y):
        emit_flat(s, arm, fr, f"loader_arm_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    for side in (1, -1):
        tag = "left" if side > 0 else "right"
        b = f"loader_hub_{tag}"
        yi, y0, y1 = P.V05_LOADER_HUB_IN_Y, P.LOADER_HUB_Y[0], P.LOADER_HUB_Y[1]
        s.cyl_y(b, O1[0], O1[1], 9.0, side * yi, side * (P.LOADER_TOWER_Y[0] - 0.1), color=PRINTED, group=g)
        s.cyl_y(b, O1[0], O1[1], P.BUSHING_OD - 0.1, side * (P.LOADER_TOWER_Y[0] - 0.11), side * (y0 + 0.01), op="join")
        s.cyl_y(b, O1[0], O1[1], 13.0, side * y0, side * y1, op="join")
        _cross(s, b, O1, side * (yi - 0.1), side * (y1 + 0.1))
        _lobe(s, f"loader_lever_{tag}", O1, [(D0, hw.PILOT_D)], side, g)
    _cross_axle(s, "loader_cross_axle_9L", O1, g)
    g = "loader_crank"
    for side in (1, -1):
        tag = "left" if side > 0 else "right"
        b = f"loader_crank_hub_{tag}"
        yi, y0, y1 = P.V05_LOADER_HUB_IN_Y, P.V05_LOADER_CRANK_COLLAR_Y[0], P.V05_LOADER_CRANK_COLLAR_Y[1]
        s.cyl_y(b, OC[0], OC[1], 9.0, side * yi, side * (P.LOADER_TOWER_Y[0] - 0.1), color=PRINTED, group=g)
        s.cyl_y(b, OC[0], OC[1], P.BUSHING_OD - 0.1, side * (P.LOADER_TOWER_Y[0] - 0.11), side * (y0 + 0.01), op="join")
        s.cyl_y(b, OC[0], OC[1], 13.0, side * y0, side * y1, op="join")
        _cross(s, b, OC, side * (yi - 0.1), side * (y1 + 0.1))
        _lobe(s, f"loader_horn_{tag}", OC, [(LD_DOWN.horn, P.HOLE_M3), (C0, hw.PILOT_D)], side, g)
    _cross_axle(s, "loader_crank_axle_9L", OC, g)
    g = "loader_couplers"
    cp = ld_coupler()
    for side, fr in pair_frames_xz(*P.V05_LOADER_COUPLER_Y):
        emit_flat(s, cp, fr, f"loader_coupler_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    g = "loader_act_links"
    lk = ld_link()
    for side, fr in pair_frames_xz(*P.V05_LINK_Y):
        emit_flat(s, lk, fr, f"loader_act_link_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    LD_DRIVE.emit_carriage(s, LD_DOWN.carriage_x, "loader_carriage")


def _lobe(s: Script, name: str, c, pins, side: int, g: str) -> None:
    c0, c1 = P.V05_CHEEK_Y
    prof = g2.hull_shape([(c[0], c[1], 6.0)] + [(p[0], p[1], 4.5) for p, _ in pins])
    fy = side * c1 if side > 0 else side * c0
    s.prism(name, {"origin": [0, fy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [prof], [(p[0], p[1], d) for p, d in pins], t=c1 - c0, color=ACCENT, group=g)
    _cross(s, name, c, side * (c0 - 0.1), side * (c1 + 0.1))


def _cross_axle(s: Script, name: str, c, g: str) -> None:
    loops = [g2.rect_pts(c[0] + a, c[1] + bb, c[0] + cc, c[1] + d) for a, bb, cc, d in g2.lego_cross_rects(4.75, 1.75)]
    fr = {"origin": [0, P.LEGO_AXLE_9L / 2, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}
    s.prism(name, fr, [loops[0]], t=P.LEGO_AXLE_9L, color="#555555", group=g)
    s.join_prism(name, fr, [loops[1]], t=P.LEGO_AXLE_9L)


def coupler_pins(s: Script) -> None:
    y1 = P.V05_LOADER_COUPLER_Y[1]
    for name, c, g in (("loader_crank_pin", C0, "loader_crank"), ("loader_lever_pin", D0, "loader_rotor")):
        for sg, tag in ((1, "left"), (-1, "right")):
            hw.boss_screw(s, f"{name}_{tag}", c, sg * y1, P.PLY_T, g, depth=P.V05_LOADER_LOBE_DEPTH)
        hw.bushings(s, name, c, [((sg * P.V05_LOADER_COUPLER_Y[0], sg * y1), "loader_couplers") for sg in (1, -1)])


def link_bolt(s: Script, name: str, c, links: str, carriage: str) -> None:
    for sg, tag in ((1, "left"), (-1, "right")):
        hw.boss_screw(s, f"{name}_{tag}", c, sg * P.V05_LINK_Y[1], P.PLY_T, carriage)
    hw.bushings(s, name, c, [((sg * P.V05_LINK_Y[0], sg * P.V05_LINK_Y[1]), links) for sg in (1, -1)])


def emit_loader_pivots(s: Script, tool: str, level: str, q) -> None:
    fr, rot = "loader_frame", "loader_rotor"
    hw.side_pivot(s, "loader_o2", O2, [(P.LOADER_TOWER_Y, fr, True), (P.V05_LEVEL_Y, level, True)], fr)
    hw.side_pivot(s, "loader_p", P0, [(P.LOADER_ARM_Y, rot, True), (P.LOADER_BUCKET_Y, tool, True)], rot, head_out=True)
    hw.side_pivot(s, "loader_q", q, [(P.LOADER_BUCKET_Y, tool, True), (P.V05_LEVEL_Y, level, True)], level)
    hw.spacers(s, "loader_q", q, P.LOADER_BUCKET_Y[1], P.V05_LEVEL_Y[0], level)
    link_bolt(s, "loader_link_root", (LD_DOWN.carriage_x, ZP), "loader_act_links", "loader_carriage")
    hw.side_pivot(s, "loader_link_tip", LD_DOWN.horn, [(P.V05_LINK_Y, "loader_act_links", True), (P.V05_CHEEK_Y, "loader_crank", False)], "loader_act_links")
    coupler_pins(s)


def emit_loader(s: Script) -> Dict[str, List[str]]:
    W, WD = WOOD, WOOD_DARK
    emit_loader_base(s)
    emit_loader_pivots(s, "loader_bucket", "loader_level_links", Q0)
    g = "loader_level_links"
    lv = ld_level()
    for side, fr in pair_frames_xz(*P.V05_LEVEL_Y):
        emit_flat(s, lv, fr, f"loader_level_link_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    g = "loader_bucket"
    bs = ld_bucket_side()
    for side, fr in pair_frames_xz(*P.LOADER_BUCKET_Y):
        emit_flat(s, bs, fr, f"loader_bucket_side_{'left' if side > 0 else 'right'}", T, WD, g, copy=0 if side > 0 else 1)
    emit_flat(s, ld_bucket_floor(), frame_xy(P.V05_LOADER_BUCKET_Z0), "loader_bucket_floor", T, WD, g)
    u, _, _, b1, _ = bucket_frame()
    emit_flat(s, ld_bucket_back(), frame_custom((b1[0], 0, b1[1]), (u[0], 0, u[1]), (0, -1, 0)), "loader_bucket_back", T, WD, g)
    return s.groups


def _cross(s: Script, body: str, c, y0: float, y1: float) -> None:
    a, b = min(y0, y1), max(y0, y1)
    for r in g2.lego_cross_rects():
        lp = g2.rect_pts(c[0] + r[0], c[1] + r[1], c[0] + r[2], c[1] + r[3])
        s.cut_prism(body, {"origin": [0, b, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [lp], t=b - a)


def emit_dump(s: Script) -> Dict[str, List[str]]:
    W, WD = WOOD, WOOD_DARK
    g = "dump_frame"
    emit_flat(s, db_strip(), frame_xy(SZ0), "dump_strip", T, WD, g)
    rl = db_rail()
    for side, fr in pair_frames_xz(*P.DUMP_RAIL_Y):
        emit_flat(s, rl, fr, f"dump_rail_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    emit_flat(s, db_front_plate(), frame_yz(P.DUMP_FRONT_PLATE_X), "dump_front_plate", T, W, g)
    emit_flat(s, db_rear_plate(), frame_yz(REAR_X0), "dump_rear_plate", T, W, g)
    er = db_ear()
    for side, fr in pair_frames_xz(*P.DUMP_EAR_Y):
        emit_flat(s, er, fr, f"dump_hinge_ear_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    hw.rod_nuts(s, "dump_hinge", "y", H, -P.DUMP_EAR_Y[1], P.DUMP_EAR_Y[1], g)
    hw.bushings(s, "dump_hinge", H, [((sg * P.DUMP_HINGE_LUG_Y[0], sg * P.DUMP_HINGE_LUG_Y[1]), "dump_bed") for sg in (1, -1)])
    DB_DRIVE.emit_fixed(s, g)
    DB_DRIVE.emit_cover(s, g)
    emit_dump_body(s, g)
    emit_pegs(s, "dump", P.V05_DUMP_DECK_PINS, g)
    g = "dump_bed"
    emit_flat(s, db_floor(), frame_xy(FLOOR_Z0), "dump_floor", T, WD, g)
    sd = db_side()
    for side, fr in ((1, frame_xz(SIDE_Y0, T)), (-1, frame_xz(-HWB, T))):
        emit_flat(s, sd, fr, f"dump_side_{'left' if side > 0 else 'right'}", T, WD, g, copy=0 if side > 0 else 1)
    emit_flat(s, db_front_wall(), frame_yz(FRONT_X0), "dump_front_wall", T, WD, g)
    for fl, yr in ((db_hinge_lug(), P.DUMP_HINGE_LUG_Y), (db_lift_lug(), P.V05_CHEEK_Y)):
        for side, fr in pair_frames_xz(*yr):
            emit_flat(s, fl, fr, f"{fl.name}_{'left' if side > 0 else 'right'}", T, WD, g, copy=0 if side > 0 else 1)
    g = "dump_tailgate"
    emit_flat(s, db_tailgate(), frame_yz(TG_PIVOT[0] - T / 2), "dump_tailgate", T, W, g)
    px, pz = TG_PIVOT
    for side in (1, -1):
        b = f"dump_tailgate_clip_{'left' if side > 0 else 'right'}"
        y0, y1 = sorted((side * CLIP_Y[0], side * CLIP_Y[1]))
        s.box(b, px - 3.5, y0, TG_Z[1] - 3.5, px + 3.5, y1, pz + 3.5, color=PRINTED, group=g)
        s.box(b, px - T / 2 - 0.05, y0 - 0.1, TG_Z[1] - 3.6, px + T / 2 + 0.05, y1 + 0.1, TG_Z[1] + 0.1, op="cut")
        s.cyl_y(b, px, pz, P.HOLE_M3, y0 - 0.1, y1 + 0.1, op="cut")
    hw.rod_nuts(s, "dump_tailgate", "y", TG_PIVOT, -HWB, HWB, g)
    g = "dump_act_links"
    lk = db_link()
    for side, fr in pair_frames_xz(*P.V05_LINK_Y):
        emit_flat(s, lk, fr, f"dump_act_link_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    DB_DRIVE.emit_carriage(s, DB_DOWN.carriage_x, "dump_carriage")
    link_bolt(s, "dump_link_root", (DB_DOWN.carriage_x, ZP), g, "dump_carriage")
    hw.side_pivot(s, "dump_link_tip", B0, [(P.V05_LINK_Y, g, True), (P.V05_CHEEK_Y, "dump_bed", True)], g)
    return s.groups
