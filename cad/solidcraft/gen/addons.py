from typing import Dict, List

import body as B
import etch as E
import g2
import kin
import linkage as L
import params as P
import skate
import snap
from cartridge import Cartridge
from flats import Flat, emit_flat
from sc import PRINTED, Script, frame_xy, frame_xz, frame_yz
from shapely.geometry import Point, box
from shapely.ops import unary_union

T = P.PLY_T
C = P.SLOT_CLR
OUT = 2.0
WOOD = "#e3c99a"
WOOD_DARK = "#cfae78"
ACCENT = "#f2b705"
STEEL = "#9aa1ab"

SZ0, SZ1 = P.V05_SADDLE_Z0, P.V05_SADDLE_Z1
O1, O2 = kin.O1, kin.O2
P0, Q0 = kin.P0, kin.Q0
LD_DOWN = kin.loader_pose(0.0)
LD_UP = kin.loader_pose(1.0)
LD_X_LO = min(LD_DOWN.carriage_x, LD_UP.carriage_x)
LD_X_HI = max(LD_DOWN.carriage_x, LD_UP.carriage_x)
LD_DRIVE = Cartridge("loader_act", LD_X_LO, LD_X_HI, kin.PEG_Z, P.V05_LOADER_PEG_D, P.V05_LOADER_PEG_BAR,
                     (P.V05_LOADER_ARM_Y[0] - P.V05_LOADER_STACK_CLR, P.V05_LOADER_ARM_Y[1]), P.V05_LOADER_DRIVE_PINS)
TOWER_TABS_X = P.V05_LOADER_TOWER_TABS_X
MOUNT_TABS_Y = (-20.0, 20.0)
BRACE_SIDE_TAB_Z = (72.0, 82.0)
BRACE_BASE_TABS_Y = (3.75 - P.V05_LOADER_TOWER_Y[0], P.V05_LOADER_TOWER_Y[0] - 3.75)


def _slot(x0, y0, x1, y1):
    return (x0 - C / 2, y0 - C / 2, x1 + C / 2, y1 + C / 2)


def check_layout() -> None:
    holes = set(skate.lego_holes())
    missing = [p for p in P.V05_FORK_DECK_PINS if p not in holes]
    if missing:
        raise SystemExit(f"forklift pegs not on a usable deck hole: {missing}")
    LD_DRIVE.check()
    tr = kin.loader_transmission_deg()
    if tr < P.V05_LOADER_MIN_TRANSMISSION_DEG:
        raise SystemExit(f"loader level link nears toggle: worst transmission angle {tr:.1f} deg")


def emit_pegs(s: Script, prefix: str, pins, group: str) -> None:
    for i, (x, y) in enumerate(pins):
        s.cyl_z(f"{prefix}_peg_{i}", x, y, P.V05_PEG_D, P.V05_DECK_Z0 - P.V05_PEG_BELOW, SZ1, color=PRINTED, group=group)


def ld_saddle() -> Flat:
    f = Flat("loader_saddle", "LD-SADDLE", kit="loader")
    hy = P.V05_LOADER_SADDLE_HALF_Y
    f.add_rects.append((-P.END_X1, -hy, P.END_X1, hy))
    f.add_hulls.append(skate.lock_tongue())
    f.cut_rects += skate.dock_notches(hy)
    for s in (1, -1):
        a, b = sorted((s * P.V05_LOADER_TOWER_Y[0], s * P.V05_LOADER_TOWER_Y[1]))
        f.cut_rects += [_slot(x - P.TAB_LEN / 2, a, x + P.TAB_LEN / 2, b) for x in TOWER_TABS_X]
    bx = P.V05_LOADER_BRACE_X
    f.cut_rects += [_slot(bx, y - 3.0, bx + T, y + 3.0) for y in BRACE_BASE_TABS_Y]
    f.cut_rects += [LD_DRIVE.gear_slot()] + ld_body_slots()
    f.holes += [(x, y, P.DECK_PIN_D) for x, y in P.V05_LOADER_DRIVE_PINS]
    f.holes.append((P.V05_HITCH_PIN_X, 0.0, P.V05_HITCH_PIN_HOLE))
    f.etch += [E.diamond_plate(8.0, s0, 46.0, s0 + 16.0, 5.0, 3.4, 1.1) for s0 in (hy - 21.0, 5.0 - hy)]
    f.etch_faces = ("far",)
    return f


LD_BODY = P.V05_LOADER_BODY
LD_BODY_X1 = P.V05_LOADER_BRACE_X
LD_BODY_BASE_TABS_X = (-47.0, -11.0)
LD_HOOD_TABS_X = (-49.0, -31.0)
LD_CAB_TABS_X = (-19.0, -5.0)
LD_REAR_TABS_Y = (-13.0, 13.0)
LD_ROOF_OV = 1.25
LD_TOP_TAB = 6.0
LD_BEACON = (-12.0, 0.0)


def _side_slots(xs, tab: float):
    hy = LD_BODY["half_y"]
    return [_slot(x - tab / 2, y0, x + tab / 2, y0 + T) for x in xs for y0 in (hy - T, -hy)]


def ld_body_slots():
    x0 = LD_BODY["x0"]
    return _side_slots(LD_BODY_BASE_TABS_X, P.TAB_LEN) + [_slot(x0, y - P.TAB_LEN / 2, x0 + T, y + P.TAB_LEN / 2) for y in LD_REAR_TABS_Y]


def ld_body_side() -> Flat:
    f = Flat("loader_body_side", "LD-BODY", qty=2, kit="loader")
    x0, xs, hz, cz = LD_BODY["x0"], LD_BODY["split"], LD_BODY["hood_z"], LD_BODY["cab_z"]
    f.add_rects += [(x0, SZ1, xs + 1.0, hz - T), (xs, SZ1, LD_BODY_X1, cz - T)]
    f.add_rects += [(x - P.TAB_LEN / 2, SZ0, x + P.TAB_LEN / 2, SZ1 + 1.0) for x in LD_BODY_BASE_TABS_X]
    f.add_rects += [(x - LD_TOP_TAB / 2, z - T - 1.0, x + LD_TOP_TAB / 2, z) for xx, z in ((LD_HOOD_TABS_X, hz), (LD_CAB_TABS_X, cz)) for x in xx]
    f.cut_rects.append((xs + 5.0, 59.0, LD_BODY_X1 - 5.0, cz - T - 4.5))
    f.etch += [E.grille(x0 + 5.0, 40.0, xs - 7.0, 51.0, 4, 1.2), E.frame(x0 + 2.0, 36.5, xs - 3.5, 54.5, 0.6), E.frame(xs + 2.5, 36.5, LD_BODY_X1 - 2.5, 83.0, 0.6),
               E.line((-8.0, 55.0), (-4.0, 55.0), 0.9), E.stripes(xs + 4.5, 38.5, LD_BODY_X1 - 4.5, 43.0, 2.0)]
    f.etch_faces = ("near", "far")
    return f


def ld_hood_rear() -> Flat:
    f = Flat("loader_hood_rear", "LD-REAR", kit="loader")
    w, z1 = LD_BODY["half_y"] - T, LD_BODY["hood_z"]
    f.add_rects.append((-w, SZ1, w, z1 - T))
    f.add_rects += [(y - P.TAB_LEN / 2, SZ0, y + P.TAB_LEN / 2, SZ1 + 1.0) for y in LD_REAR_TABS_Y]
    f.add_rects.append((-P.TAB_LEN / 2, z1 - T - 1.0, P.TAB_LEN / 2, z1))
    f.etch += [E.grille(-15.0, 41.0, 15.0, 54.0, 6, 1.2), E.bolts([(-18.5, 51.0), (18.5, 51.0)], 3.5), E.stripes(-19.0, 36.5, 19.0, 38.8, 1.6)]
    f.etch_faces = ("near",)
    return f


def ld_hood_roof() -> Flat:
    f = Flat("loader_hood_roof", "LD-HOOD", kit="loader")
    x0, hy = LD_BODY["x0"], LD_BODY["half_y"] + LD_ROOF_OV
    f.add_rects.append((x0 - LD_ROOF_OV, -hy, LD_BODY["split"] - C, hy))
    f.cut_rects += _side_slots(LD_HOOD_TABS_X, LD_TOP_TAB) + [_slot(x0, -P.TAB_LEN / 2, x0 + T, P.TAB_LEN / 2)]
    f.etch.append(E.grille(-46.0, -10.0, -32.0, 10.0, 5, 1.2))
    f.etch_faces = ("far",)
    return f


def ld_cab_roof() -> Flat:
    f = Flat("loader_cab_roof", "LD-ROOF", kit="loader")
    x0, x1, hy = LD_BODY["split"] - LD_ROOF_OV, LD_BODY_X1 - 2 * C, LD_BODY["half_y"] + LD_ROOF_OV
    f.add_rects.append((x0, -hy, x1, hy))
    f.cut_rects += _side_slots(LD_CAB_TABS_X, LD_TOP_TAB)
    f.holes.append((LD_BEACON[0], LD_BEACON[1], P.V05_BODY_PEG_HOLE))
    f.etch.append(E.frame(x0 + 1.5, 1.5 - hy, x1 - 1.5, hy - 1.5, 0.6))
    f.etch_faces = ("far",)
    return f


def emit_loader_body(s: Script, g: str) -> None:
    sd = ld_body_side()
    for side, fr in pair_frames_xz(LD_BODY["half_y"] - T, LD_BODY["half_y"]):
        emit_flat(s, sd, fr, f"loader_body_side_{'left' if side > 0 else 'right'}", T, WOOD, g, copy=0 if side > 0 else 1)
    emit_flat(s, ld_hood_rear(), frame_yz(LD_BODY["x0"]), "loader_hood_rear", T, WOOD, g)
    emit_flat(s, ld_hood_roof(), frame_xy(LD_BODY["hood_z"] - T), "loader_hood_roof", T, WOOD_DARK, g)
    emit_flat(s, ld_cab_roof(), frame_xy(LD_BODY["cab_z"] - T), "loader_cab_roof", T, WOOD_DARK, g)
    B.emit_beacon(s, "loader_beacon", LD_BEACON[0], LD_BEACON[1], LD_BODY["cab_z"], g)


def ld_mount() -> Flat:
    f = Flat("loader_mount_plate", "LD-MOUNT", kit="loader")
    hy = P.LOADER_MOUNT_HALF_Y
    f.add_rects.append((-hy, P.V05_WALL_Z0, hy, SZ0))
    f.add_rects += [(y - P.TAB_LEN / 2, SZ0 - 1, y + P.TAB_LEN / 2, SZ1) for y in MOUNT_TABS_Y]
    return f


def ld_tower() -> Flat:
    f = Flat("loader_tower", "LD-TOWER", qty=2, kit="loader")
    x0, x1 = P.V05_LOADER_TOWER_X
    z1 = SZ1
    f.add_hulls.append(([(O1[0], O1[1], P.V05_LOADER_HUB_R), (O2[0], O2[1], 7.0)], [(x0, z1), (x1, z1), (x1, z1 + 4), (x0, z1 + 4)]))
    f.add_rects += [(x - P.TAB_LEN / 2, SZ0, x + P.TAB_LEN / 2, z1 + 1) for x in TOWER_TABS_X]
    bx = P.V05_LOADER_BRACE_X
    z0b, z1b = BRACE_SIDE_TAB_Z
    f.cut_polys.append(g2.rect_pts(*_slot(bx, z0b, bx + T, z1b)))
    f.holes += [(O1[0], O1[1], P.BUSHING_HOLE), (O2[0], O2[1], P.BUSHING_HOLE)]
    f.etch += [E.bolt_ring(O1[0], O1[1], 5.2, 6, 0.9), E.bolt_ring(O2[0], O2[1], 5.0, 6, 0.9), E.stripes(12.0, 37.5, 32.0, 42.5, 2.5),
               E.inset_outline(f.solid(), 3.0, 0.6).difference(box(0.0, 0.0, 60.0, 44.0)).difference(Point(*O1).buffer(8.5)).difference(Point(*O2).buffer(8.0))]
    f.etch_faces = ("near", "far")
    return f


def ld_brace() -> Flat:
    f = Flat("loader_brace", "LD-BRACE", kit="loader")
    hy0 = P.V05_LOADER_TOWER_Y[0]
    wy, wz = P.V05_LOADER_BRACE_WINDOW
    top = wz + 6.0
    z0b, z1b = BRACE_SIDE_TAB_Z
    f.add_rects += [(-hy0, SZ1, hy0, top), (-P.V05_LOADER_TOWER_Y[1], z0b, P.V05_LOADER_TOWER_Y[1], z1b)]
    f.add_rects += [(y - 3.0, SZ0, y + 3.0, SZ1 + 1) for y in BRACE_BASE_TABS_Y]
    f.cut_rects.append((-wy, SZ1 - OUT, wy, wz))
    f.etch.append(unary_union([E.stripes(y0, 36.0, y0 + 9.0, 82.0, 2.5) for y0 in (hy0 - 10.1, 1.1 - hy0)]))
    f.etch_text.append((E.BRAND, 0.0, 87.0, 3.5))
    f.etch_faces = ("far",)
    return f


def ld_arm() -> Flat:
    f = Flat("loader_arm", "LD-ARM", qty=2, kit="loader")
    r, hub, leg, elbow = P.V05_LOADER_ARM_R, P.V05_LOADER_HUB_R, P.V05_LOADER_LEG_R, P.V05_LOADER_ELBOW
    near, far = (L.polar(O1, d, kin.LEG_DOWN) for d in (O1[1] - kin.PEG_Z, max(kin.peg_radius(0.0), kin.peg_radius(1.0))))
    f.add_hulls += [([(O1[0], O1[1], hub), (elbow[0], elbow[1], r)], ()), ([(elbow[0], elbow[1], r), (P0[0], P0[1], r)], ()),
                    ([(O1[0], O1[1], hub), (far[0], far[1], leg)], ())]
    f.cut_each.append(([(c[0], c[1], P.V05_LOADER_PEG_SLOT / 2) for c in (near, far)], ()))
    f.holes += [(O1[0], O1[1], P.BUSHING_HOLE), (P0[0], P0[1], P.BUSHING_HOLE)]
    f.etch.append(E.inset_outline(f.solid(), 1.6, 0.6).difference(Point(*O1).buffer(hub + 1.0)).difference(Point(*P0).buffer(7.5)))
    f.etch_faces = ("near", "far")
    return f


def ld_level() -> Flat:
    f = Flat("loader_level_link", "LD-LVL", qty=2, kit="loader")
    f.add_hulls.append(([(O2[0], O2[1], 5.0), (Q0[0], Q0[1], 5.0)], ()))
    f.holes += [(O2[0], O2[1], P.BUSHING_HOLE), (Q0[0], Q0[1], P.BUSHING_HOLE)]
    return f


LD_BUCKET_X0, LD_BUCKET_X1 = P.V05_LOADER_BUCKET_X
LD_BUCKET_Z = (P.V05_LOADER_BUCKET_Z0, P.V05_LOADER_BUCKET_TOP_Z)
LD_FLOOR_TABS_X = (LD_BUCKET_X0 + 14.0, LD_BUCKET_X1 - 9.0)
LD_BACK_TABS_Z = (5.0, 25.0)
LD_EAR_TABS_Z = (6.0, 25.0)


def bucket_outline():
    x0, x1 = P.V05_LOADER_BUCKET_X
    z0, z1 = LD_BUCKET_Z
    return [(x0, z0), (x1, z0), (x1, z0 + 5.0), (x0 + 14.0, z1), (x0, z1)]


def ld_bucket_side() -> Flat:
    x0, x1 = P.V05_LOADER_BUCKET_X
    z0 = LD_BUCKET_Z[0]
    f = Flat("loader_bucket_side", "LD-BKT-SIDE", qty=2, kit="loader")
    f.add_polys.append(bucket_outline())
    f.cut_each += [((), g2.rect_pts(*_slot(x - 5.0, z0 - OUT, x + 5.0, z0 + T))) for x in LD_FLOOR_TABS_X]
    f.cut_each += [((), g2.rect_pts(*_slot(x0 - OUT, z - 4.0, x0 + T, z + 4.0))) for z in LD_BACK_TABS_Z]
    f.etch.append(E.stripes(x0 + 13.0, z0 + 3.8, x1 - 3.0, z0 + 8.8, 2.2))
    f.etch_text.append(("L1", x0 + 13.0, 12.0, 6.0))
    f.etch_faces = ("near", "far")
    return f


def ld_bucket_floor() -> Flat:
    yi = P.V05_LOADER_BUCKET_Y[0]
    f = Flat("loader_bucket_floor", "LD-FLOOR", kit="loader")
    f.add_rects.append((LD_BUCKET_X0, -yi + C, LD_BUCKET_X1, yi - C))
    for s in (1, -1):
        a, b = sorted((s * (yi - 1.0), s * P.V05_LOADER_BUCKET_Y[1]))
        f.add_rects += [(x - 5.0, a, x + 5.0, b) for x in LD_FLOOR_TABS_X]
    return f


def ld_bucket_back() -> Flat:
    yi = P.V05_LOADER_BUCKET_Y[0]
    f = Flat("loader_bucket_back", "LD-BACK", kit="loader")
    f.add_rects.append((-yi + C, LD_BUCKET_Z[0] + T, yi - C, LD_BUCKET_Z[1]))
    for s in (1, -1):
        a, b = sorted((s * (yi - 1.0), s * P.V05_LOADER_BUCKET_Y[1]))
        f.add_rects += [(a, z - 4.0, b, z + 4.0) for z in LD_BACK_TABS_Z]
        a, b = sorted((s * P.V05_LOADER_TOWER_Y[0], s * P.V05_LOADER_TOWER_Y[1]))
        f.cut_rects += [_slot(a, z - 3.5, b, z + 3.5) for z in LD_EAR_TABS_Z]
    return f


def ld_bucket_ear() -> Flat:
    f = Flat("loader_bucket_ear", "LD-EAR", qty=2, kit="loader")
    r = P.V05_LOADER_ARM_R
    x0 = LD_BUCKET_X0
    f.add_hulls.append(([(P0[0], P0[1], r), (Q0[0], Q0[1], r)], [(x0, P0[1] - 2.0), (x0, Q0[1])]))
    f.add_rects += [(x0 - 1.0, z - 3.5, x0 + T, z + 3.5) for z in LD_EAR_TABS_Z]
    f.holes += [(P0[0], P0[1], P.BUSHING_HOLE), (Q0[0], Q0[1], P.BUSHING_HOLE)]
    return f


def loader_flats() -> List[Flat]:
    return [ld_saddle(), ld_tower(), ld_brace(), ld_arm(), ld_level(), ld_bucket_side(), ld_bucket_floor(), ld_bucket_back(), ld_bucket_ear(),
            ld_body_side(), ld_hood_rear(), ld_hood_roof(), ld_cab_roof()]


def body_side_etch(x0: float, x1: float, z0: float, z1: float) -> List:
    r0 = [x0 + 7.0 * i for i in range(3)]
    r1 = [x1 - 7.0 * i for i in range(3)]
    return [E.line((x0, z1), (x1, z1), 0.8), E.line((x0, z0), (x1, z0), 0.8),
            unary_union([box(x - 0.6, z0 + 2.0, x + 0.6, z1 - 2.0) for x in r0 + r1])]


def pair_frames_xz(y_left0: float, y_left1: float):
    return [(1, frame_xz(y_left0, T)), (-1, frame_xz(-y_left1, T))]


def pivot_pins(s: Script, prefix: str, name: str, c: L.Pt, head_y: float, far_y: float, g: str) -> None:
    for sg, tag in ((1, "left"), (-1, "right")):
        snap.pin(s, f"{prefix}_snap_{name}_{tag}", c, sg * head_y, sg * far_y, g)


def emit_loader_frame(s: Script) -> None:
    W, WD = WOOD, WOOD_DARK
    g = "loader_frame"
    emit_flat(s, ld_saddle(), frame_xy(SZ0), "loader_saddle", T, WD, g)
    snap.lock_pin(s, "loader_lock_pin", (P.V05_HITCH_PIN_X, 0.0), SZ1, P.V05_DECK_Z0, g)
    tw = ld_tower()
    for side, fr in pair_frames_xz(*P.V05_LOADER_TOWER_Y):
        emit_flat(s, tw, fr, f"loader_tower_{'left' if side > 0 else 'right'}", T, W, g, copy=0 if side > 0 else 1)
    emit_flat(s, ld_brace(), frame_yz(P.V05_LOADER_BRACE_X), "loader_brace", T, W, g)
    LD_DRIVE.emit_spindle(s, g)
    LD_DRIVE.emit_housing(s, g)
    emit_loader_body(s, g)
    pivot_pins(s, "loader", "apex", O1, P.V05_LOADER_TOWER_Y[1], P.V05_LOADER_ARM_Y[0], g)
    pivot_pins(s, "loader", "upper", O2, P.V05_LEVEL_Y[1], P.V05_LOADER_TOWER_Y[0], g)


def emit_loader_rotor(s: Script) -> None:
    g = "loader_rotor"
    arm = ld_arm()
    for side, fr in pair_frames_xz(*P.V05_LOADER_ARM_Y):
        emit_flat(s, arm, fr, f"loader_arm_{'left' if side > 0 else 'right'}", T, WOOD, g, copy=0 if side > 0 else 1)


def emit_loader(s: Script) -> Dict[str, List[str]]:
    W, WD = WOOD, WOOD_DARK
    emit_loader_frame(s)
    emit_loader_rotor(s)
    LD_DRIVE.emit_carriage(s, LD_DOWN.carriage_x, "loader_carriage")
    g = "loader_level_links"
    link = ld_level()
    for side, fr in pair_frames_xz(*P.V05_LEVEL_Y):
        emit_flat(s, link, fr, f"loader_level_link_{'left' if side > 0 else 'right'}", T, W, g)
    g = "loader_bucket"
    bs, ear = ld_bucket_side(), ld_bucket_ear()
    for side, fr in pair_frames_xz(*P.V05_LOADER_BUCKET_Y):
        emit_flat(s, bs, fr, f"loader_bucket_side_{'left' if side > 0 else 'right'}", T, WD, g, copy=0 if side > 0 else 1)
    for side, fr in pair_frames_xz(*P.V05_LOADER_TOWER_Y):
        emit_flat(s, ear, fr, f"loader_bucket_ear_{'left' if side > 0 else 'right'}", T, W, g)
    emit_flat(s, ld_bucket_floor(), frame_xy(LD_BUCKET_Z[0]), "loader_bucket_floor", T, WD, g)
    emit_flat(s, ld_bucket_back(), frame_yz(LD_BUCKET_X0), "loader_bucket_back", T, WD, g)
    pivot_pins(s, "loader", "scoop", P0, P.V05_LOADER_TOWER_Y[1], P.V05_LOADER_ARM_Y[0], g)
    pivot_pins(s, "loader", "level", Q0, P.V05_LEVEL_Y[1], P.V05_LOADER_TOWER_Y[0], g)
    return s.groups
