import math
from typing import Dict, List, Sequence, Tuple

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import addons as A
import etch as E
import fork as F
import g2
import hw
import linkage as L
import params as P
from flats import Flat, emit_flat
from sc import Script, frame_custom, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
LIFT = P.V05_LIFT
BX = F.BX
BF = BX + T
YI = P.LOADER_BUCKET_Y[0]
BZ0, BZ1 = F.BZ0, F.BZ1
CARRIAGE = "grab_carriage"
LIFT_JOINT = "Grabber lift"
PIVOT = (BX + 9.5, 24.0)
CLAW_Z = 7.0
TOP_Z = 12.0
GUIDE_Z = 30.0
WEDGE_X = BX + 17.0
FRONT_X = WEDGE_X + T
RISE = 4.0
OPEN_DEG = 32.0
LIFT_AFTER = 2.0
HUB = (0.0, 0.0, 5.0)
EAR = (3.0, 9.0, 3.5)
ARM_A = (4.0, -2.5, 4.0)
ARM_B = (41.0, -21.0, 1.5)
TEETH = 9
TOOTH = 1.2
NECK_HW = 5.0
COLLAR_HW = 10.0
ROD_TOP = 40.0
PLATE_HW = 36.0
ANCHOR = (BX + 28.0, PIVOT[1] + EAR[1])
ANCHOR_X1 = ANCHOR[0] + 4.0
PIN_D = 3.0
TABS_TOP = ((4.0, 12.0), (16.0, 22.0), (27.0, 34.0))
TABS_GUIDE = ((6.0, 11.0),)
OBJECT_GAP = 0.2


def pre(z: float) -> float:
    return z - LIFT


def claw_shape() -> Polygon:
    hub = Polygon(g2.hull_shape([HUB, EAR]))
    arm = Polygon(g2.hull_shape([HUB, ARM_A, ARM_B]))
    dx, dy = ARM_B[0] - ARM_A[0], ARM_B[1] - ARM_A[1]
    n = math.hypot(dx, dy)
    d = (dx / n, dy / n)
    inward = (d[1], -d[0])
    teeth = []
    for i in range(TEETH):
        t = 0.3 + 0.6 * i / (TEETH - 1)
        r = ARM_A[2] + (ARM_B[2] - ARM_A[2]) * t
        cx = ARM_A[0] + d[0] * n * t + inward[0] * (r - 0.3)
        cy = ARM_A[1] + d[1] * n * t + inward[1] * (r - 0.3)
        teeth.append(Polygon([(cx - d[0], cy - d[1]), (cx + inward[0] * (TOOTH + 0.3), cy + inward[1] * (TOOTH + 0.3)), (cx + d[0], cy + d[1])]))
    return unary_union([hub, arm] + teeth)


def claw_world(a: float, side: int = 1) -> Polygon:
    g = affinity.translate(affinity.rotate(claw_shape(), a, origin=(0, 0), use_radians=True), PIVOT[0], PIVOT[1])
    return g if side > 0 else affinity.scale(g, 1.0, -1.0, origin=(0, 0))


def contact_y(a: float) -> float:
    g = claw_world(a)
    ys = []
    for x in (WEDGE_X + 0.01, 0.5 * (WEDGE_X + FRONT_X), FRONT_X - 0.01):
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


CARRY = RISE + LIFT_AFTER


def rod_value(lift: float) -> float:
    return -min(RISE, max(0.0, lift))


def study_keys(lift_points: List[List[float]], steps: int) -> List[dict]:
    def lift_at(i: float) -> float:
        for (s0, v0), (s1, v1) in zip(lift_points, lift_points[1:]):
            if s0 <= i <= s1:
                return v0 + (v1 - v0) * (i - s0) / (s1 - s0) if s1 > s0 else v1
        return lift_points[-1][1]
    drops = [-rod_value(lift_at(i)) for i in range(steps + 1)]
    claw = [round(math.degrees(claw_angle(d) - open_a()), 4) for d in drops]
    return [{"joint": LIFT_JOINT, "points": lift_points}, {"joint": "Grab rod", "points": [[i, round(-d, 4)] for i, d in enumerate(drops)]},
            {"joint": "Claw left", "points": [[i, c] for i, c in enumerate(claw)]},
            {"joint": "Claw right", "points": [[i, -c] for i, c in enumerate(claw)]}]


def check_layout() -> None:
    if contact_y(0.0) - NECK_HW < 2.0:
        raise SystemExit("grabber claws close onto the wedge neck")
    if claw_world(0.0).distance(claw_world(0.0, -1)) < 0.5:
        raise SystemExit("grabber claws hit each other when shut")
    ear = L.rot_about((PIVOT[0] + EAR[0], PIVOT[1] + EAR[1]), PIVOT, open_a())
    if ear[0] - EAR[2] < BF + 0.5:
        raise SystemExit("grabber band ear hits the backplate when open")
    if max(claw_world(a).bounds[3] for a in (0.0, open_a())) > YI - 1.0:
        raise SystemExit("grabber claw reaches past the backplate edges")
    if claw_world(open_a()).distance(Point(ANCHOR).buffer(PIN_D / 2)) < 1.0:
        raise SystemExit("grabber claw hits its band anchor when open")
    if CARRY > F.LIFT_MAX:
        raise SystemExit("grabber carry height is beyond the forklift screw's lift")


def tab_slots(tabs: Sequence[Tuple[float, float]], z: float) -> List[Tuple[float, float, float, float]]:
    return [(s0 - C / 2, pre(z) - C / 2, s1 + C / 2, pre(z) + T + C / 2) for a, b in tabs for s0, s1 in ((a, b), (-b, -a))]


def gr_back() -> Flat:
    f = Flat("grab_back", "GR-BACK", kit="grabber")
    f.add_rects.append((-YI + C, BZ0, YI - C, BZ1))
    f.cut_rects += tab_slots(TABS_TOP, TOP_Z) + tab_slots(TABS_GUIDE, GUIDE_Z)
    f.holes += [(sg * F.BOLT_Y, F.CAR_Z0 + F.BOLT_DZ, P.HOLE_M3) for sg in (1, -1)]
    f.etch.append(E.stripes(-YI + 3.0, BZ1 - 8.0, YI - 3.0, BZ1 - 2.5, 3.0))
    f.etch_text += [(f"MAX {P.LOADER_PAYLOAD_G:.0f}G", 0.0, F.CAR_Z0 + F.BOLT_DZ - 10.0, 4.0), ("CONSTRUCTORS", 0.0, pre(GUIDE_Z) - 8.0, 3.0),
                    ("G5", 0.0, pre(GUIDE_Z) + 12.0, 5.0)]
    f.etch_faces = ("far",)
    return f


def plate_tabs(tabs: Sequence[Tuple[float, float]]) -> List[Tuple[float, float, float, float]]:
    return [(BX, s0, BF + 0.5, s1) for a, b in tabs for s0, s1 in ((a, b), (-b, -a))]


def gr_top() -> Flat:
    f = Flat("grab_top", "GR-TOP", kit="grabber")
    f.add_rects += [(BF, -PLATE_HW, FRONT_X, PLATE_HW)] + plate_tabs(TABS_TOP)
    f.add_rects += [(FRONT_X - 0.5, PLATE_HW - 8.0, ANCHOR_X1, PLATE_HW), (FRONT_X - 0.5, -PLATE_HW, ANCHOR_X1, -PLATE_HW + 8.0)]
    f.cut_rects.append((WEDGE_X - C, -NECK_HW - C, FRONT_X + 1.0, NECK_HW + C))
    f.holes += [(PIVOT[0], s * PIVOT[1], PIN_D + 0.1) for s in (1, -1)] + [(ANCHOR[0], s * ANCHOR[1], PIN_D + 0.1) for s in (1, -1)]
    return f


def gr_guide() -> Flat:
    hw = TABS_GUIDE[-1][1] + 1.0
    f = Flat("grab_guide", "GR-GDE", kit="grabber", add_rects=[(BF, -hw, FRONT_X, hw)] + plate_tabs(TABS_GUIDE))
    f.cut_rects.append((WEDGE_X - C, -NECK_HW - C, FRONT_X + 1.0, NECK_HW + C))
    return f


def rod_outline() -> List[g2.Pt]:
    taper = [(wedge_hw(CLAW_Z + RISE * i / 12), CLAW_Z + RISE * i / 12) for i in range(13)]
    collar = TOP_Z + T + RISE + 0.5
    right = [(taper[0][0], 0.0)] + taper + [(NECK_HW, CLAW_Z + RISE), (NECK_HW, collar), (COLLAR_HW, collar), (COLLAR_HW, GUIDE_Z - 0.5),
                                            (NECK_HW, GUIDE_Z - 0.5), (NECK_HW, ROD_TOP)]
    return [(y, pre(z)) for y, z in right] + [(-y, pre(z)) for y, z in reversed(right)]


def gr_rod() -> Flat:
    return Flat("grab_wedge", "GR-WDG", kit="grabber", add_polys=[rod_outline()])


def gr_claw() -> Flat:
    pts = [(y, x) for x, y in list(claw_shape().exterior.coords)[:-1]]
    return Flat("grab_claw", "GR-CLAW", qty=2, kit="grabber", add_polys=[pts], holes=[(0.0, 0.0, P.HOLE_M3), (EAR[1], EAR[0], PIN_D + 0.1)])


def flats() -> List[Flat]:
    return [gr_back(), gr_top(), gr_guide(), gr_rod(), gr_claw()]


def claw_frame(side: int, a: float) -> Dict[str, list]:
    c, s = math.cos(side * a), math.sin(side * a)
    return frame_custom((PIVOT[0], side * PIVOT[1], pre(CLAW_Z + T)), (-s, c, 0.0), (c, s, 0.0))


def emit(s: Script) -> Dict[str, List[str]]:
    W, WD = A.WOOD, A.WOOD_DARK
    F.emit_base(s, CARRIAGE)
    g = CARRIAGE
    emit_flat(s, gr_back(), frame_yz(BX), "grab_back", T, WD, g)
    flat_xy = {"x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}
    emit_flat(s, gr_top(), {**flat_xy, "origin": [0, 0, pre(TOP_Z)]}, "grab_top", T, W, g)
    emit_flat(s, gr_guide(), {**flat_xy, "origin": [0, 0, pre(GUIDE_Z)]}, "grab_guide", T, W, g)
    for sg, tag in ((1, "left"), (-1, "right")):
        hw.bolt(s, f"grab_pivot_{tag}", "z", (PIVOT[0], sg * PIVOT[1]), pre(CLAW_Z), pre(TOP_Z + T), g)
        s.cyl_z(f"grab_spacer_{tag}", PIVOT[0], sg * PIVOT[1], 6.0, pre(CLAW_Z + T + 0.05), pre(TOP_Z - 0.05), color=A.PRINTED, group=g)
        s.cyl_z(f"grab_spacer_{tag}", PIVOT[0], sg * PIVOT[1], PIN_D + 0.2, pre(CLAW_Z), pre(TOP_Z), op="cut")
        s.cyl_z(f"grab_anchor_{tag}", ANCHOR[0], sg * ANCHOR[1], PIN_D, pre(CLAW_Z - 3.0), pre(TOP_Z + T + 1.0), color=A.STEEL, group=g)
    emit_flat(s, gr_rod(), frame_yz(WEDGE_X), "grab_wedge", T, A.PRINTED, "grab_rod")
    a = open_a()
    cl = gr_claw()
    for sg, tag in ((1, "left"), (-1, "right")):
        fl = cl if sg > 0 else cl.mirrored("grab_claw_mirrored", 1)
        emit_flat(s, fl, claw_frame(sg, a), f"grab_claw_{tag}", T, WD, f"grab_claw_{tag}")
        ear = L.rot_about((PIVOT[0] + EAR[0], PIVOT[1] + EAR[1]), PIVOT, a)
        s.cyl_z(f"grab_ear_peg_{tag}", ear[0], sg * ear[1], PIN_D, pre(CLAW_Z - 3.0), pre(CLAW_Z + T + 1.0), color=A.STEEL,
                group=f"grab_claw_{tag}")
    return s.groups


def obstacle(kind: str) -> Tuple[float, Polygon]:
    hw = 16.0 if kind == "pylon" else 14.0
    xc = FRONT_X + OBJECT_GAP + (17.0 if kind == "pylon" else hw)
    return xc, unary_union([box(xc - T / 2, -hw, xc + T / 2, hw), box(xc - hw, -T / 2, xc + hw, T / 2)])
