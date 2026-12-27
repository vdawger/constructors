import math
from typing import Dict, List, Tuple

from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import addons as A
import etch as E
import fork as F
import g2
import params as P
import snap
from flats import Flat, emit_flat
from sc import Script, frame_custom, frame_xy, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
LIFT = P.V05_LIFT
HEAD = "grab_head"
LIFT_JOINT = "Grabber lift"
PIVOT = (69.0, 13.0)
CLAW_Z = 7.0
RISE = 6.0
SHELF_Z = CLAW_Z + RISE + 0.4
GUIDE_Z = 33.0
WEDGE_X = 83.4
FRONT_X = 90.4
OPEN_DEG = 25.0
LIFT_AFTER = 2.0
HUB = (0.0, 0.0, 5.6)
ELBOW = (24.0, 8.5, 3.8)
TIP = (52.0, -10.0, 1.6)
KNOB_X = 6.5
KNOB_NECK = (3.4, 2.6)
KNOB_HEAD = (7.0, 2.4)
TEETH = 7
TOOTH = 1.2
NECK_HW = 5.0
HEAD_HW = 9.0
HEAD_H = 5.0
SHELF_TAB_X = (F.CX0 + 2.5, F.CX1 - 2.5)
INNER_Y = F.CAR_Y0 - C / 2
OBJECT_GAP = 0.2
CARRY = RISE + LIFT_AFTER


def pre(z: float) -> float:
    return z - LIFT


def claw_shape() -> Polygon:
    arm = unary_union([Polygon(g2.hull_shape([HUB, ELBOW])), Polygon(g2.hull_shape([ELBOW, TIP]))])
    edge = arm.intersection(LineString([(KNOB_X, -20.0), (KNOB_X, 20.0)])).bounds[1]
    (nw, nl), (hw, hl) = KNOB_NECK, KNOB_HEAD
    knob = [box(KNOB_X - nw / 2, edge - nl - 0.1, KNOB_X + nw / 2, edge + 1.5), box(KNOB_X - hw / 2, edge - nl - hl, KNOB_X + hw / 2, edge - nl)]
    dx, dy = TIP[0] - ELBOW[0], TIP[1] - ELBOW[1]
    n = math.hypot(dx, dy)
    d = (dx / n, dy / n)
    inward = (d[1], -d[0])
    teeth = []
    for i in range(TEETH):
        t = 0.2 + 0.65 * i / (TEETH - 1)
        r = ELBOW[2] + (TIP[2] - ELBOW[2]) * t
        cx = ELBOW[0] + d[0] * n * t + inward[0] * (r - 0.3)
        cy = ELBOW[1] + d[1] * n * t + inward[1] * (r - 0.3)
        teeth.append(Polygon([(cx - d[0], cy - d[1]), (cx + inward[0] * (TOOTH + 0.3), cy + inward[1] * (TOOTH + 0.3)), (cx + d[0], cy + d[1])]))
    return unary_union([arm] + knob + teeth)


def knob_at(side: int) -> Tuple[float, float]:
    arm = Polygon(g2.hull_shape([HUB, ELBOW]))
    edge = arm.intersection(LineString([(KNOB_X, -20.0), (KNOB_X, 20.0)])).bounds[1]
    x, y = g2.rot((KNOB_X, edge - KNOB_NECK[1] / 2), (0.0, 0.0), open_a())
    return PIVOT[0] + x, side * (PIVOT[1] + y)


def claw_world(a: float, side: int = 1) -> Polygon:
    g = affinity.translate(affinity.rotate(claw_shape(), a, origin=(0, 0), use_radians=True), PIVOT[0], PIVOT[1])
    return g if side > 0 else affinity.scale(g, 1.0, -1.0, origin=(0, 0))


def contact_y(a: float) -> float:
    g = claw_world(a)
    ys = []
    for x in (WEDGE_X + 0.01, WEDGE_X + T / 2, WEDGE_X + T - 0.01):
        cut = g.intersection(LineString([(x, -60.0), (x, 60.0)]))
        if not cut.is_empty:
            ys.append(cut.bounds[1])
    return min(ys)


def open_a() -> float:
    return math.radians(OPEN_DEG)


def claw_angle(drop: float) -> float:
    return open_a() * (1.0 - max(0.0, min(RISE, drop)) / RISE)


def wedge_hw(z: float) -> float:
    return contact_y(claw_angle(z - CLAW_Z)) - 0.05


def grip_angle(obstacle: Polygon, gap: float = 0.05) -> float:
    lo, hi = 0.0, open_a()
    for _ in range(50):
        m = 0.5 * (lo + hi)
        if claw_world(m).distance(obstacle) < gap:
            lo = m
        else:
            hi = m
    return hi


def grip_drop(a: float) -> float:
    return RISE * (1.0 - a / open_a())


def head_drives(lift: float) -> Dict[str, float]:
    drop = min(RISE, max(0.0, lift))
    claw = round(math.degrees(claw_angle(drop) - open_a()), 4)
    return {**F.lift_drives(lift, LIFT_JOINT), "Grab rod": round(-drop, 4), "Claw left": claw, "Claw right": -claw}


def study_keys(points: List[List[float]]) -> List[dict]:
    return F.joint_keys(points, head_drives)


def check_layout() -> None:
    if wedge_hw(CLAW_Z + RISE) - NECK_HW < 2.0:
        raise SystemExit("grabber claws close onto the wedge neck")
    if claw_world(0.0).distance(claw_world(0.0, -1)) < 0.5:
        raise SystemExit("grabber claws hit each other when shut")
    if any(claw_world(a).distance(box(-P.END_X1, -P.V05_BODY_HALF_W, P.END_X1, P.V05_BODY_HALF_W)) < 1.0 for a in (0.0, open_a())):
        raise SystemExit("grabber claw hits the base's front wall")
    if claw_world(open_a()).intersects(box(FRONT_X + OBJECT_GAP, -16.6, FRONT_X + 40.0, 16.6)):
        raise SystemExit("open grabber claws do not let a pylon in: raise OPEN_DEG")
    if CARRY > F.LIFT_MAX:
        raise SystemExit("grabber carry height is beyond the forklift's lift")


def side() -> Flat:
    z0, zg = pre(SHELF_Z), pre(GUIDE_Z)
    f = F.head_side("grab_side", "GR-SIDE", "grabber", z0)
    x0, x1 = SHELF_TAB_X
    f.cut_rects.append((x0 - C / 2, z0 - A.OUT, x1 + C / 2, z0 + T + C / 2))
    f.cut_rects.append(A._slot(x0, zg, x1, zg + T))
    return f


def _shelf(name: str, code: str) -> Flat:
    f = Flat(name, code, kit="grabber")
    f.add_rects += [(F.CX0, -INNER_Y, FRONT_X, INNER_Y), (SHELF_TAB_X[0], -F.CAR_Y1, SHELF_TAB_X[1], F.CAR_Y1)]
    return f


def shelf() -> Flat:
    f = _shelf("grab_shelf", "GR-SHELF")
    f.cut_rects.append((WEDGE_X - C, -HEAD_HW - 0.3, WEDGE_X + T + C, HEAD_HW + 0.3))
    f.holes += [(PIVOT[0], s * PIVOT[1], P.V05_SHOULDER_PIN_D + 0.2) for s in (1, -1)]
    return f


def guide() -> Flat:
    f = _shelf("grab_guide", "GR-GUIDE")
    f.cut_rects.append((WEDGE_X - C, -NECK_HW - C, FRONT_X + A.OUT, NECK_HW + C))
    f.etch.append(E.frame(F.CX0 + 1.5, 1.5 - INNER_Y, WEDGE_X - 1.5, INNER_Y - 1.5, 0.6))
    f.etch_text += [("G5", 71.0, 9.0, 6.0), (f"MAX {P.LOADER_PAYLOAD_G:.0f}G", 71.0, -8.0, 3.0)]
    f.etch_faces = ("far",)
    return f


def wedge_outline() -> List[g2.Pt]:
    taper = [(wedge_hw(CLAW_Z + RISE * i / 12), CLAW_Z + RISE * i / 12) for i in range(13)]
    stop = GUIDE_Z + T + RISE
    right = [(taper[0][0], 0.0)] + taper + [(NECK_HW, CLAW_Z + RISE), (NECK_HW, stop), (HEAD_HW, stop), (HEAD_HW, stop + HEAD_H)]
    return [(y, pre(z)) for y, z in right] + [(-y, pre(z)) for y, z in reversed(right)]


def wedge() -> Flat:
    return Flat("grab_wedge", "GR-WDG", kit="grabber", add_polys=[wedge_outline()])


def claw() -> Flat:
    pts = [(y, x) for x, y in list(claw_shape().exterior.coords)[:-1]]
    return Flat("grab_claw", "GR-CLAW", qty=2, kit="grabber", add_polys=[pts], holes=[(0.0, 0.0, P.BUSHING_HOLE)])


def flats() -> List[Flat]:
    return [side(), shelf(), guide(), wedge(), claw()]


def claw_frame(sg: int, a: float) -> Dict[str, list]:
    c, s = math.cos(sg * a), math.sin(sg * a)
    return frame_custom((PIVOT[0], sg * PIVOT[1], pre(CLAW_Z + T)), (-s, c, 0.0), (c, s, 0.0))


def emit(s: Script) -> Dict[str, List[str]]:
    W, WD = A.WOOD, A.WOOD_DARK
    F.emit_base(s)
    g = HEAD
    F.emit_pair(s, side(), F.CAR_Y0, F.CAR_Y1, W, g)
    emit_flat(s, shelf(), frame_xy(pre(SHELF_Z)), "grab_shelf", T, WD, g)
    emit_flat(s, guide(), frame_xy(pre(GUIDE_Z)), "grab_guide", T, WD, g)
    F.emit_lift_pins(s, g)
    for sg, tag in ((1, "left"), (-1, "right")):
        snap.shoulder_pin_z(s, f"grab_snap_claw_{tag}", (PIVOT[0], sg * PIVOT[1]), pre(SHELF_Z + T), pre(CLAW_Z + T), pre(CLAW_Z), g)
    emit_flat(s, wedge(), frame_yz(WEDGE_X), "grab_wedge", T, W, "grab_rod")
    a = open_a()
    cl = claw()
    for sg, tag in ((1, "left"), (-1, "right")):
        fl = cl if sg > 0 else cl.mirrored("grab_claw_mirrored", 1)
        emit_flat(s, fl, claw_frame(sg, a), f"grab_claw_{tag}", T, WD, f"grab_claw_{tag}")
    return s.groups


def obstacle(kind: str) -> Tuple[float, Polygon]:
    hw = 16.0 if kind == "pylon" else 14.0
    xc = FRONT_X + OBJECT_GAP + (17.0 if kind == "pylon" else hw)
    return xc, unary_union([box(xc - T / 2, -hw, xc + T / 2, hw), box(xc - hw, -T / 2, xc + hw, T / 2)])
