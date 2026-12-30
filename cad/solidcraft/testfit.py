"""Print-ready test-fit files for one remote and one controllable base with wheels and tracks, one file per material.
Both v0.5 boards are included as one-sided stand-ins: the base's with its top parts, the remote's with its buttons and lights.
The add-ons are separate sets, printed parts only, each on its own plate.
usage: python testfit.py SET...    where SET is pla, tpu, loader, dump, garbage, forklift or grabber, or one plate of a two-plate add-on, such as garbage_p2. Writes only the .stl and .step of the sets named:
stl/rockingrigs_v05_testfit_pla, _tpu, or _pla_<add-on>, with _p1 and _p2 for an add-on that needs two plates"""
import json
import math
import os
import random
import struct
import subprocess
import sys
from dataclasses import replace
from multiprocessing import Pool
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "..", "pcb")
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(HERE, "gen"), os.path.join(HERE, ".."), PCB]

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from shapely.affinity import affine_transform  # noqa: E402
from shapely.geometry import LineString, Polygon, box  # noqa: E402
from shapely.ops import nearest_points, polygonize, unary_union  # noqa: E402

import g2  # noqa: E402
import make  # noqa: E402
import params as P  # noqa: E402
import remote  # noqa: E402
import scx  # noqa: E402
import skate  # noqa: E402
from flats import emit_flat  # noqa: E402
from sc import Script, frame_xy  # noqa: E402
from sexpr import find, find1, parse  # noqa: E402

OUT = os.path.join(HERE, "stl")
WORK = os.path.join(HERE, "build", "testfit")
NAME = "rockingrigs_v05_testfit"
BASE_PCB, REMOTE_PCB = "base_pcb_standin", "remote_pcb_standin"
PLATE, CELL, FFT = 216.0, 0.5, 640
SLACK, LEAST_GAP = 1.0, 2.0
CELLS = int(PLATE / CELL)
SMALL = 2400
REMOTE_AWAY = 200.0
WELD = 0.4
PLASTIC = "#5b6470"
Rect = Tuple[float, float, float, float]
Hole = Tuple[float, float, float]
Vec = Tuple[int, int, int]
Bounds = Tuple[float, float, float, float, float, float]

HEIGHTS = {"R_0603_1608Metric": 0.6, "R_1206_3216Metric": 0.7, "C_0603_1608Metric": 0.9, "C_0805_2012Metric": 1.35, "CP_Elec_6.3x5.4": 5.4,
           "HTSSOP-16_TI_PWP0016": 1.2, "SOT-23": 1.1, "SOT-23-5": 1.2, "D_SOD-123": 1.2, "LED_LiteOn_LTST-S270": 0.6, "SW_SPST_EVQP7C": 1.35,
           "NORA-B206": 1.9, "BatteryClip_MYOUNG_MY-AAA-19-J": 10.46, "BatteryClip_MYOUNG_MY-AAA-20-J": 10.46}
SEPARATE = {"SW_SPDT_Shouhan_MSK12C02", "Pogo_BWCD-L5.0W2.0H2.5", "Pogo_YTC1P-8535-01"}
NO_BODY = {"TestPoint_Pad_D1.0mm", "Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical"}
BUTTON, LIGHT = "SW_SPST_Kinghelm_KH-6X6X7H-STM", "LED_0603_1608Metric"
BUTTON_CASE, BUTTON_CASE_H, BUTTON_H = 6.0, 3.45, 7.0
PLUNGER_FOOT_D, PLUNGER_D, PLUNGER_TOP_D, PLUNGER_RIM_H = 3.55, 3.3, 3.0, 0.15
LIGHT_SIZE = (1.6, 0.8, 0.6)

UP: Dict[str, Vec] = {
    "remote_base": (0, 0, -1), "remote_wall_front": (0, 1, 0), "remote_wall_back": (0, -1, 0), "remote_end_right": (1, 0, 0), "remote_end_left": (-1, 0, 0),
    **{f"remote_standoff_{i}": (0, 0, 1) for i in range(4)}, REMOTE_PCB: (0, 0, 1),
    "deck": (0, 0, 1), "side_wall_left": (0, 1, 0), "side_wall_right": (0, -1, 0), "end_wall_front": (1, 0, 0), "end_wall_rear": (-1, 0, 0),
    **{f"wheel_{pos}_{tag}": up for pos in ("front", "rear") for tag, up in (("left", (0, -1, 0)), ("right", (0, 1, 0)))}, 
    "drive_hub_left": (0, 1, 0), "drive_hub_right": (0, -1, 0), "front_hub_left": (0, 1, 0), "front_hub_right": (0, -1, 0),
    "wheel_bearing_rear_left": (0, 1, 0), "wheel_bearing_rear_right": (0, -1, 0), "axle_post_left": (0, -1, 0), "axle_post_right": (0, 1, 0),
    "motor_bridge_rear": (0, 0, -1), "front_beam": (0, 0, -1),
    "aux_motor_cradle": (0, 0, -1), f"pto_gear{P.V05_PTO_TEETH}": (P.V05_AUX_DIR, 0, 0), "pto_clutch_hub": (-P.V05_AUX_DIR, 0, 0), "pto_clutch_cap": (1, 0, 0),
    BASE_PCB: (0, 0, 1), "motor_standin_left": (0, 1, 0), "motor_standin_right": (0, -1, 0), "motor_standin_aux": (-P.V05_AUX_DIR, 0, 0)}
TPU = [n for n in UP if n.startswith(("wheel_front_", "wheel_rear_"))]
REMOTE = [n for n in UP if n.startswith("remote_")]
SETS: Dict[str, Tuple[List[str], float]] = {"pla": ([n for n in UP if n not in TPU + REMOTE], 2.0), "remote": (REMOTE, 2.0), "tpu": (TPU, 2.5)}
TRACK_SETS = {"track_side": (P.V05_TRACK_LINKS, 2), "track_sample": (4, 1)}
TRACK_GAP, APART = 2.05, 200.0
ADDONS = {"loader": "loader", "dump": "dump", "garbage": "combo", "forklift": "forklift", "grabber": "grabber"}
BOUGHT = ("_bearing623", "_nut", "_screw_m3")
FACE_UP: Dict[str, Vec] = {"_lock_pin": (0, 1, 0), "_act_housing": (0, 0, -1), "_act_carriage": (0, 0, 1), f"_act_gear{P.V05_ADDON_GEAR_T}": (-1, 0, 0), "_beacon": (0, 0, -1),
                           "_hinge_bracket": (0, 0, -1), "grab_snap_claw_": (0, -1, 0), "_snap_": (0, 0, 1)}
PLATES = (216.0, 246.0)
SECOND_PLATE = {"garbage": ("combo_floor", "combo_side_", "combo_front_wall", "combo_hinge_bracket", "combo_scoop_", "combo_snap_")}
TURN: Dict[Vec, Tuple[Vec, Vec, Vec]] = {
    (0, 0, 1): ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0, 0, -1): ((1, 0, 0), (0, -1, 0), (0, 0, -1)), (0, 1, 0): ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    (0, -1, 0): ((1, 0, 0), (0, 0, 1), (0, -1, 0)), (1, 0, 0): ((0, 0, -1), (0, 1, 0), (1, 0, 0)), (-1, 0, 0): ((0, 0, 1), (0, 1, 0), (-1, 0, 0))}


class Fitted(NamedTuple):
    ref: str
    footprint: str
    x: float
    y: float
    body: Rect


def board(name: str) -> Tuple[List[Fitted], Polygon, List[Hole]]:
    """Every fitted part's outline, the cut board shape and the mounting and peg holes, read from the routed board, in the CAD's x and y."""
    tree = parse(open(os.path.join(PCB, name, name + ".kicad_pcb")).read())
    fitted, holes = [], []
    for fp in find(tree, "footprint"):
        ref = next(p[2] for p in find(fp, "property") if p[1] == "Reference")
        fx, fy, *turn = (float(v) for v in find1(fp, "at")[1:])
        a = math.radians(turn[0] if turn else 0.0)
        if ref.startswith(("PEG", "H")):
            holes += [(round(fx - 150.0, 3), round(100.0 - fy, 3), float(find1(pad, "drill")[1])) for pad in find(fp, "pad")]
        pts = []
        for shape in (s for kind in ("fp_line", "fp_rect", "fp_poly", "fp_arc", "fp_circle") for s in find(fp, kind)):
            if not str(find1(shape, "layer")[1]).endswith(".Fab"):
                continue
            corners = [find1(shape, k) for k in ("start", "mid", "end")]
            loose = find1(shape, "pts")
            corners += find(loose, "xy") if loose else []
            pts += [(float(c[1]), float(c[2])) for c in corners if c]
        dnp = "dnp" in [str(v) for v in (find1(fp, "attr") or [])]
        if dnp or not str(fp[1]).count(":"):
            continue
        rect = [(fx + x * math.cos(a) + y * math.sin(a) - 150.0, 100.0 - (fy - x * math.sin(a) + y * math.cos(a)))
                for u, w in ((min, min), (max, max)) for x, y in [(u(p[0] for p in pts), w(p[1] for p in pts))]] if pts else [(0.0, 0.0), (0.0, 0.0)]
        fitted.append(Fitted(ref, str(fp[1]).split(":")[1], fx - 150.0, 100.0 - fy,
                             (min(rect[0][0], rect[1][0]), min(rect[0][1], rect[1][1]), max(rect[0][0], rect[1][0]), max(rect[0][1], rect[1][1]))))
    edges = []
    for kind in ("gr_line", "gr_arc"):
        for g in find(tree, kind):
            if find1(g, "layer")[1] != "Edge.Cuts":
                continue
            ends = [(round(float(find1(g, k)[1]) - 150.0, 4), round(100.0 - float(find1(g, k)[2]), 4)) for k in ("start", "mid", "end") if find1(g, k)]
            edges.append(arc(*ends) if len(ends) == 3 else ends)
    rings = sorted((Polygon(p.exterior) for p in polygonize(unary_union([LineString(e) for e in edges]))), key=lambda p: -p.area)
    return fitted, rings[0].difference(unary_union(rings[1:])), holes


def arc(a: Tuple[float, float], m: Tuple[float, float], b: Tuple[float, float]) -> List[Tuple[float, float]]:
    d = 2 * (a[0] * (m[1] - b[1]) + m[0] * (b[1] - a[1]) + b[0] * (a[1] - m[1]))
    s = [p[0] ** 2 + p[1] ** 2 for p in (a, m, b)]
    cx = (s[0] * (m[1] - b[1]) + s[1] * (b[1] - a[1]) + s[2] * (a[1] - m[1])) / d
    cy = (s[0] * (b[0] - m[0]) + s[1] * (a[0] - b[0]) + s[2] * (m[0] - a[0])) / d
    r, t0, t1 = math.hypot(a[0] - cx, a[1] - cy), math.atan2(a[1] - cy, a[0] - cx), math.atan2(b[1] - cy, b[0] - cx)
    sweep = (t1 - t0 + math.pi) % (2 * math.pi) - math.pi
    return [a] + [(cx + r * math.cos(t0 + sweep * i / 24), cy + r * math.sin(t0 + sweep * i / 24)) for i in range(1, 24)] + [b]


def raised(s: Script, body: str, r: Rect, face: float, h: float) -> None:
    s.box(body, r[0], r[1], face - WELD, r[2], r[3], face + h, op="join")


def small_parts(s: Script, body: str, parts: Sequence[Fitted], face: float) -> List[Tuple[str, Rect]]:
    done = []
    for p in parts:
        if p.footprint in NO_BODY or p.footprint in SEPARATE:
            continue
        raised(s, body, p.body, face, HEIGHTS[p.footprint])
        done.append((p.ref, p.body))
    return done


def cell(s: Script, body: str, x: float, z: float, face: float) -> Rect:
    """A cell lying on the board, filled in under its widest line so it prints without supports."""
    r, half = P.V05_CELL_D / 2, P.V05_CELL_L / 2
    s.cyl_y(body, x, z, 2 * r, -half, half, op="join")
    s.box(body, x - r, -half, face - WELD, x + r, half, z, op="join")
    return x - r, -half, x + r, half


def slide(s: Script, body: str, x: float, y: float, face: float) -> Rect:
    """MSK12C02 with its knob toward the rear: its case, tabs and the whole width the knob sweeps."""
    (length, depth, tall), (tabs, tab_d, tab_h) = remote.SLIDE_BODY, remote.SLIDE_TABS
    sweep = (remote.SLIDE_KNOB + remote.SLIDE_TRAVEL) / 2
    case = (x - depth / 2, y - length / 2, x + depth / 2, y + length / 2)
    raised(s, body, case, face, tall)
    raised(s, body, (x - tab_d / 2, y - tabs / 2, x + tab_d / 2, y + tabs / 2), face, tab_h)
    s.box(body, x - remote.SLIDE_REACH, y - sweep, face, x - depth / 2 + WELD, y + sweep, face + remote.SLIDE_KNOB_Z[1], op="join")
    return case


def base_board(s: Script) -> List[str]:
    parts, cut, holes = board("vehicle")
    flat, top = skate.pcb(), P.V05_PCB_Z1
    same_outline("controllable base", replace(flat, holes=[]).solid(), cut, flat.holes, holes)
    emit_flat(s, flat, frame_xy(P.V05_PCB_Z0), BASE_PCB, P.V05_PCB_T, PLASTIC, None)
    used = small_parts(s, BASE_PCB, parts, top)
    sw = next(p for p in parts if p.ref == "SW1")
    used.append((sw.ref, slide(s, BASE_PCB, sw.x, sw.y, top)))
    for i, x in enumerate(P.V05_CELL_X):
        used.append((f"cell {i + 1}", cell(s, BASE_PCB, x, P.V05_CELL_Z, top)))
    lug = P.V05_LUG[1] / 2 + 0.25
    half = P.V05_LUG[3] / 2 + 1.0
    rear = (P.V05_X_REAR - half, -2.35, P.V05_X_REAR + half, 2.35)
    x = P.V05_AUX_FACE_X + P.V05_AUX_DIR * (P.N20_GB + P.N20_CAN + P.V05_POGO_BACK)
    stop = P.V05_AUX_REAR_STOP["half_y"] + 0.3
    aux = [(x - 0.8, stop, x + 0.8, half), (x - 0.8, -half, x + 0.8, -stop)]
    for ref, r, axis_z in (("PG1-PG4", rear, P.V05_MOTOR_AXIS_Z), ("PG5", aux[0], P.V05_PTO_Z), ("PG6", aux[1], P.V05_PTO_Z)):
        raised(s, BASE_PCB, r, top, axis_z - lug - top)
        used.append((ref, r))
    return clear_of_openings("controllable base", used, cut, holes)


def button(s: Script, body: str, x: float, y: float, face: float) -> Rect:
    half, top, rim = BUTTON_CASE / 2, face + BUTTON_H, face + BUTTON_H - PLUNGER_RIM_H
    raised(s, body, (x - half, y - half, x + half, y + half), face, BUTTON_CASE_H)
    s.cone_z(body, x, y, PLUNGER_FOOT_D, PLUNGER_D, face + BUTTON_CASE_H, rim, op="join")
    s.cone_z(body, x, y, PLUNGER_D, PLUNGER_TOP_D, rim, top, op="join")
    return x - half, y - half, x + half, y + half


def remote_board(s: Script) -> List[str]:
    """The remote's face: a blank back and every button and light, seen from the front as on the real board."""
    parts, cut, holes = board("remote")
    b, back, face = remote.B, remote.ZB, remote.ZT
    hx, hy, r = b.w / 2, b.h / 2, b.corner
    outline = g2.hull_shape([(sx * (hx - r), sy * (hy - r), r) for sx in (-1, 1) for sy in (-1, 1)])
    slots = [g2.rect_pts(*q) for q in b.slots]
    same_outline("remote", Polygon(outline).difference(unary_union([Polygon(q) for q in slots])), cut, [(x, y, 3.2) for x, y in b.holes], holes)
    s.prism(REMOTE_PCB, frame_xy(back), [outline], [(x, y, 3.2) for x, y in b.holes], t=remote.PCB_T, color=PLASTIC)
    s.cut_prism(REMOTE_PCB, frame_xy(back - 0.1), slots, t=remote.PCB_T + 0.2)
    used = []
    for p in sorted(parts):
        if p.footprint == BUTTON:
            used.append((p.ref, button(s, REMOTE_PCB, p.x, p.y, face)))
        elif p.footprint == LIGHT:
            w, d, h = LIGHT_SIZE
            spot = (p.x - w / 2, p.y - d / 2, p.x + w / 2, p.y + d / 2)
            raised(s, REMOTE_PCB, spot, face, h)
            used.append((p.ref, spot))
    if sorted(ref for ref, _ in used) != sorted((*remote.SWITCH_REFS, *remote.LED_REFS)):
        raise SystemExit(f"remote: the routed board's buttons and lights are {', '.join(ref for ref, _ in used)}, not those in the CAD")
    s.move([REMOTE_PCB], [1, 0, 0, 0, 0, 1, 0, REMOTE_AWAY, 0, 0, 1, 0])
    return clear_of_openings("remote", used, cut, holes)


def same_outline(which: str, cad: Any, cut: Any, cad_holes: Sequence[Hole], holes: Sequence[Hole]) -> None:
    if sorted(tuple(round(v, 2) for v in h) for h in cad_holes) != sorted(tuple(round(v, 2) for v in h) for h in holes):
        raise SystemExit(f"{which}: the CAD board's holes differ from the routed board's: {sorted(cad_holes)} and {sorted(holes)}")
    off = cad.symmetric_difference(cut).buffer(-0.03).area
    if off > 0.1:
        raise SystemExit(f"{which}: the CAD board outline differs from the routed board by {off:.2f} mm2")
    print(f"{which} board: outline, {len(cut.interiors)} slots and {len(holes)} holes match the routed KiCad board")


def clear_of_openings(which: str, used: Sequence[Tuple[str, Rect]], cut: Polygon, holes: Sequence[Hole]) -> List[str]:
    openings = unary_union([Polygon(q) for q in cut.interiors] + [Polygon(g2.circle_pts(x, y, d / 2)) for x, y, d in holes])
    bad = [ref for ref, r in used if box(*r).intersection(openings).area > 0.01]
    if bad:
        raise SystemExit(f"{which}: {', '.join(bad)} would fill a slot or hole in the board")
    return [ref for ref, _ in used]


def motors(s: Script) -> None:
    body = P.N20_GB + P.N20_CAN
    for tag, side in (("left", 1), ("right", -1)):
        n, x, z, face = f"motor_standin_{tag}", P.V05_X_REAR, P.V05_MOTOR_AXIS_Z, P.V05_DRIVE_MOTOR_FACE_Y
        s.box(n, x - 6.0, side * (face - body), z - 5.0, x + 6.0, side * face, z + 5.0, color=PLASTIC)
        y0, y1 = sorted((side * (face - WELD), side * (face + P.N20_SHAFT)))
        s.join_prism(n, {"origin": [0, y1, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(x, z, 1.45, 0.98)], t=y1 - y0)
    d, face = P.V05_AUX_DIR, P.V05_AUX_FACE_X
    s.box("motor_standin_aux", face, P.V05_AUX_Y - 6.0, P.V05_PTO_Z - 5.0, face + d * body, P.V05_AUX_Y + 6.0, P.V05_PTO_Z + 5.0, color=PLASTIC)
    x0, x1 = sorted((face + d * WELD, P.V05_AUX_SHAFT_TIP_X))
    s.join_prism("motor_standin_aux", {"origin": [x0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [g2.d_shape(P.V05_AUX_Y, P.V05_PTO_Z, 1.45, 0.98)], t=x1 - x0)


def is_remote(name: str) -> bool:
    return name.startswith("remote_")


def bounds(design: str) -> Dict[str, Bounds]:
    path = os.path.join(WORK, "eval.json")
    subprocess.run([scx.CLI, "eval", design, "--json-out", path], check=True, capture_output=True)
    with open(path) as fh:
        found: Dict[str, Any] = json.load(fh)
    return {b["name"]: (*b["bbox"]["min"], *b["bbox"]["max"]) for b in found["bodies"]}


def turned(name: str, b: Bounds) -> Tuple[Tuple[Vec, Vec, Vec], Bounds]:
    return turned_by(UP[name], b)


def turned_by(up: Vec, b: Bounds) -> Tuple[Tuple[Vec, Vec, Vec], Bounds]:
    m = TURN[up]
    ends = [sorted(sum(c * v for c, v in zip(row, corner)) for corner in (b[:3], b[3:])) for row in m]
    return m, (ends[0][0], ends[1][0], ends[2][0], ends[0][1], ends[1][1], ends[2][1])


class Outline(NamedTuple):
    """One part's footprint on the plate, turned by quarter turns: as drawn, grown by the gap, and ready for the overlap search."""
    turn: int
    mask: Any
    grown: Any
    wave: Any


Spot = Tuple[float, float, int]
OUTLINES: Dict[str, List[Outline]] = {}


def cells(length: float) -> int:
    return math.ceil(length / CELL - 1e-6) + 1


def triangles(path: str) -> Any:
    raw = open(path, "rb").read()
    count = struct.unpack("<I", raw[80:84])[0]
    return np.frombuffer(raw, dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), count=count, offset=84)["v"].reshape(-1, 3, 3)


def grow(mask: Any, gap: float) -> Any:
    k = int(math.ceil(gap / CELL))
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    out = np.zeros((mask.shape[0] + 2 * k, mask.shape[1] + 2 * k), bool)
    for dy, dx in zip(*np.nonzero((x * x + y * y) * CELL ** 2 <= (gap + 0.01) ** 2)):
        out[dy:dy + mask.shape[0], dx:dx + mask.shape[1]] |= mask
    return out


def outlines(tris: Any, laid: Dict[str, Bounds], gap: float) -> Dict[str, List[Outline]]:
    out: Dict[str, List[Outline]] = {}
    middle = tris.mean(axis=1)[:, 0]
    for n, b in laid.items():
        flat = (tris[(middle >= b[0] - 0.01) & (middle <= b[3] + 0.01)][:, :, :2] - [b[0], b[1]]) / CELL
        im = Image.new("1", (cells(b[3] - b[0]), cells(b[4] - b[1])))
        pen = ImageDraw.Draw(im)
        for tri in flat:
            pen.polygon([tuple(v) for v in tri], fill=1, outline=1)
        out[n] = [Outline(r, m, grow(m, gap), np.conj(np.fft.rfft2(m.astype(np.float32), (FFT, FFT)))) for r in range(4) for m in [np.rot90(np.array(im), r)]]
    return out


def pack(seed: int) -> Optional[Dict[str, Spot]]:
    """Place large parts first in a shuffled order: remote parts against the far edge of the plate, base parts against the near one."""
    rng = random.Random(seed)
    edge = max((o[0].grown.shape[0] - o[0].mask.shape[0]) // 2 for o in OUTLINES.values())
    taken = np.zeros((CELLS + 2 * edge, CELLS + 2 * edge), bool)
    room = {n: o[0].mask.size for n, o in OUTLINES.items()}
    order = sorted(OUTLINES, key=lambda n: (room[n] < SMALL, not is_remote(n), -room[n] ** 0.5 * rng.uniform(0.7, 1.3)))
    spots: Dict[str, Spot] = {}
    for n in order:
        wave = np.fft.rfft2(taken[edge:edge + CELLS, edge:edge + CELLS].astype(np.float32), (FFT, FFT))
        found = []
        for o in OUTLINES[n]:
            h, w = o.mask.shape
            if h > CELLS or w > CELLS:
                continue
            ys, xs = np.nonzero(np.fft.irfft2(wave * o.wave, (FFT, FFT))[:CELLS - h + 1, :CELLS - w + 1] < 0.5)
            if len(ys):
                score = (-ys if is_remote(n) else ys + h) * 1000.0 + xs
                i = int(score.argmin())
                found.append((float(score[i]), o.turn, int(xs[i]), int(ys[i])))
        if not found:
            return None
        _, r, x, y = min(found)
        g = OUTLINES[n][r].grown
        taken[y:y + g.shape[0], x:x + g.shape[1]] |= g
        spots[n] = (x * CELL, y * CELL, r)
    return spots


def use_plate(size: float) -> None:
    global PLATE, CELLS
    PLATE, CELLS = size, int(size / CELL)


def share(found: Dict[str, List[Outline]], plate: float) -> None:
    use_plate(plate)
    OUTLINES.clear()
    OUTLINES.update(found)


def shadows(tris: Any, laid: Dict[str, Bounds]) -> Dict[str, Any]:
    """Each part's exact outline seen from above, with its near corner at 0, 0."""
    middle = tris.mean(axis=1)[:, 0]
    out = {}
    for n, b in laid.items():
        flat = tris[(middle >= b[0] - 0.01) & (middle <= b[3] + 0.01)][:, :, :2] - [b[0], b[1]]
        area = np.abs(np.cross(flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0]))
        out[n] = unary_union([Polygon(tri) for tri in flat[area > 1e-6]]).buffer(0.001).simplify(0.005)
    return out


def settle(spots: Dict[str, Spot], shapes: Dict[str, Any], sizes: Dict[str, Bounds]) -> Optional[Dict[str, Spot]]:
    """Nudge the smaller part of every pair that is too close until all gaps are wide enough, or give up."""
    corner = {n: (0.0, 0.0, 0.0, b[3] - b[0], b[4] - b[1], 1.0) for n, b in sizes.items()}
    at = {n: affine_transform(shapes[n], [m[0], m[1], m[4], m[5], m[3], m[7]]) for n, spot in spots.items()
          for m in [matrix(((1, 0, 0), (0, 1, 0), (0, 0, 1)), corner[n], spot)]}
    moved = {n: [0.0, 0.0] for n in spots}
    names = sorted(spots, key=lambda n: -shapes[n].area)
    for _ in range(300):
        tight = False
        for i, big in enumerate(names):
            for small in names[i + 1:]:
                gap = at[big].distance(at[small])
                if gap >= LEAST_GAP:
                    continue
                tight = True
                a, b = nearest_points(at[big], at[small])
                dx, dy = b.x - a.x, b.y - a.y
                push = (LEAST_GAP + 0.02 - gap) / max(math.hypot(dx, dy), 1e-6)
                x0, y0, x1, y1 = at[small].bounds
                step = (min(max(dx * push, -x0), PLATE + SLACK - x1), min(max(dy * push, -y0), PLATE + SLACK - y1))
                at[small] = affine_transform(at[small], [1, 0, 0, 1, *step])
                moved[small] = [moved[small][0] + step[0], moved[small][1] + step[1]]
        if not tight:
            return {n: (x + moved[n][0], y + moved[n][1], r) for n, (x, y, r) in spots.items()}
    return None


def first_that_fits(found: Dict[str, List[Outline]], shapes: Dict[str, Any], sizes: Dict[str, Bounds], tries: int = 6000) -> Optional[Dict[str, Spot]]:
    with Pool(8, share, (found, PLATE)) as pool:
        for spots in pool.imap(pack, range(tries)):
            settled = settle(spots, shapes, sizes) if spots else None
            if settled:
                pool.terminate()
                return settled
    return None


def matrix(m: Sequence[Sequence[int]], b: Bounds, spot: Spot) -> List[float]:
    x, y, r = spot
    wide, deep = (CELL * cells(b[i + 3] - b[i]) for i in (0, 1))
    neg = lambda row: tuple(-v for v in row)
    rows, at = [((m[0], m[1]), (-b[0], -b[1])), ((m[1], neg(m[0])), (-b[1], wide + b[0])),
                ((neg(m[0]), neg(m[1])), (wide + b[0], deep + b[1])), ((neg(m[1]), m[0]), (deep + b[1], -b[0]))][r]
    return [*rows[0], x + at[0], *rows[1], y + at[1], *m[2], -b[2]]


def report(packed: str, material: str) -> None:
    laid = bounds(packed)
    size = [max(b[i + 3] for b in laid.values()) - min(b[i] for b in laid.values()) for i in range(3)]
    print(f"{material}: packed size {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm, {len(laid)} parts, {sum(map(is_remote, laid))} of them for the remote")
    print("lowest point of any part:", min(b[2] for b in laid.values()), "highest lowest point:", max(b[2] for b in laid.values()))
    hits = scx.exec_cmd(packed, "inspect.interference", {"exclude_pairs": []})
    print("packed overlaps:", hits["count"], "of", hits["checked"], "parts checked")
    near = scx.exec_cmd(packed, "inspect.clearance", {"bodies": list(laid), "against": list(laid), "nearest": 1})
    closest = min((round(e["distance_mm"], 3), n, e["body"]) for n, es in near["nearest"].items() for e in es)
    print("closest two parts:", closest)
    if hits["count"] or closest[0] < LEAST_GAP - 0.005 or max(size[:2]) > PLATE + SLACK or max(abs(b[2]) for b in laid.values()) > 1e-6:
        raise SystemExit(f"{material}: parts overlap, sit too close, leave the plate or are not flat on it")
    print("stand-ins:", {n: [round(b[i + 3] - b[i], 2) for i in range(3)] for n, b in laid.items() if n in (BASE_PCB, REMOTE_PCB)})
    with open(os.path.join(WORK, f"layout_{material}.json"), "w") as fh:
        json.dump({n: [round(v, 4) for v in b] for n, b in laid.items()}, fh, indent=1)


def main() -> None:
    named = sys.argv[1:]
    single = {f"{name}_p{i}": (name, i) for name in SECOND_PLATE for i in (1, 2)}
    if not named or set(named) - set(SETS) - set(TRACK_SETS) - set(ADDONS) - set(single):
        raise SystemExit(f"name the sets to write, because their files are replaced: {', '.join([*SETS, *TRACK_SETS, *ADDONS, *single])}")
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    for name in named:
        if name in ADDONS:
            addon(name)
        elif name in single:
            addon(single[name][0], (single[name][1],))
        elif name in TRACK_SETS:
            track_parts(name)
    if set(named) & set(SETS):
        machine([name for name in named if name in SETS])


def faces_up(s: Script) -> Dict[str, Tuple[Sequence[float], ...]]:
    """The turn that lays each add-on part on its print face: engraving up on plates, FACE_UP for the printed parts."""
    plane = {c["params"]["name"]: c["params"]["plane"] for c in s.cmds if c["command"] == "sketch.create"}
    first: Dict[str, Dict[str, List[float]]] = {}
    engraved: Dict[str, float] = {}
    for c in s.cmds:
        q = c["params"]
        if c["command"] != "solid.extrude":
            continue
        at = plane[q["sketch"]]
        if q["operation"] == "new":
            first[q["body_name"]] = at
        elif q["operation"] == "cut" and q.get("targets", [""])[0] in first and abs(q["distance"] - P.V05_ETCH_DEPTH) < 1e-6:
            body = q["targets"][0]
            engraved[body] = float(np.dot(np.subtract(at["origin"], first[body]["origin"]), np.cross(at["x_dir"], at["y_dir"])))
    out: Dict[str, Tuple[Sequence[float], ...]] = {}
    for n in s.bodies:
        if n.endswith(BOUGHT):
            continue
        face = next((up for key, up in FACE_UP.items() if key in n), None)
        if face:
            out[n] = TURN[face]
            continue
        x = np.array(first[n]["x_dir"], float)
        x /= np.linalg.norm(x)
        up = np.cross(x, first[n]["y_dir"]) * (-1.0 if engraved.get(n, P.PLY_T) < P.PLY_T / 2 else 1.0)
        up -= x * np.dot(x, up)
        up /= np.linalg.norm(up)
        out[n] = (tuple(x), tuple(np.cross(up, x)), tuple(up))
    return out


def addon(name: str, plates: Sequence[int] = (1, 2)) -> None:
    s = Script()
    make.EMIT[ADDONS[name]](s)
    turns = faces_up(s)
    s.cmd("solid.remove", bodies=[b for b in s.bodies if b not in turns])
    built, script = os.path.join(WORK, f"{name}_built.sc"), os.path.join(WORK, f"{name}.json")
    s.dump(script)
    scx.run_script(script, save=built, results=False)
    hits = scx.exec_cmd(built, "inspect.interference", {"exclude_pairs": []})
    print(f"{name}: {len(turns)} printed parts, {hits['count']} overlaps when assembled", [(i["a"], i["b"]) for i in hits["interferences"]])
    lie = Script()
    for n, m in turns.items():
        lie.cmd("solid.move", bodies=[n], matrix=[float(v) for row in m for v in (*row, 0.0)])
    flat = os.path.join(WORK, f"{name}_flat.sc")
    lie.dump(script)
    scx.run_script(script, design_in=built, save=flat, results=False)
    laid = {n: (TURN[(0, 0, 1)], b) for n, b in bounds(flat).items()}
    if name not in SECOND_PLATE:
        lay_out(f"pla_{name}", flat, laid, 2.0, PLATES, 2500)
        return
    for i in plates:
        lay_out(f"pla_{name}_p{i}", flat, {n: v for n, v in laid.items() if n.startswith(SECOND_PLATE[name]) == (i == 2)}, 2.0, PLATES, 2500)


def track_parts(name: str) -> None:
    """Track links tread down in rows, then track wheels outer face down, all on their print faces."""
    links, wheels = TRACK_SETS[name]
    s = Script()
    skate.track_link(s, "link", None)
    skate.sprocket(s, "wheel", 1, 0.0, "wheels")
    built, script = os.path.join(WORK, f"{name}_built.sc"), os.path.join(WORK, f"{name}.json")
    s.dump(script)
    scx.run_script(script, save=built, results=False)
    size = bounds(built)
    y = 0.0
    move = Script()
    for body, count, up in (("link", links, (0, 0, -1)), ("wheel", wheels, (0, -1, 0))):
        m, b = turned_by(up, size[body])
        wide, deep = b[3] - b[0] + TRACK_GAP, b[4] - b[1] + TRACK_GAP
        across = int((PLATE + SLACK + TRACK_GAP) // wide)
        rows = math.ceil(count / across)
        full = min(across, count)
        names = [body] + [f"{body}_{i}" for i in range(1, count)]
        if count > 1:
            move.cmd("solid.pattern.rectangular", bodies=[body], dir1=[1, 0, 0], count1=count, spacing1=APART, body_names=names[1:])
        for i, n in enumerate(names):
            at = (i % full * wide - b[0], y + i // full * deep - b[1], -b[2])
            home = [-APART * i * row[0] for row in m]
            move.cmd("solid.move", bodies=[n], matrix=[float(v) for row, h, o in zip(m, home, at) for v in (*row, h + o)])
        y += rows * deep
    if y - TRACK_GAP > PLATE + SLACK:
        raise SystemExit(f"{name}: {y - TRACK_GAP:.1f} mm deep, too much for one plate")
    packed = os.path.join(WORK, f"packed_{name}.sc")
    move.cmd("file.export", path=os.path.join(OUT, f"{NAME}_pla_{name}.stl"), chord=0.02)
    move.cmd("file.export_step", path=os.path.join(OUT, f"{NAME}_pla_{name}.step"))
    move.dump(script)
    scx.run_script(script, design_in=built, save=packed, results=False)
    report(packed, name)


def machine(materials: Sequence[str]) -> None:
    s = Script()
    skate.build(s, tracked=False)
    remote.emit_shell(s, "remote", "wood")
    s.move([b for b in s.bodies if is_remote(b)], [1, 0, 0, 0, 0, 1, 0, REMOTE_AWAY, 0, 0, 1, 0])
    print("controllable base stand-in:", ", ".join(base_board(s)))
    print("remote stand-in:", ", ".join(remote_board(s)))
    motors(s)
    missing = sorted(set(UP) - set(s.bodies))
    if missing:
        raise SystemExit(f"the CAD no longer makes {', '.join(missing)}: update UP in testfit.py")
    s.cmd("solid.remove", bodies=[b for b in s.bodies if b not in UP])
    s.dump(os.path.join(WORK, "assembled.json"))
    assembled = os.path.join(WORK, "assembled.sc")
    scx.run_script(os.path.join(WORK, "assembled.json"), save=assembled, results=False)
    seated = [[f"{hub}_{t}", f"wheel_{pos}_{t}"] for t in ("left", "right") for hub, pos in (("drive_hub", "rear"), ("front_hub", "front"))]
    hits = scx.exec_cmd(assembled, "inspect.interference", {"exclude_pairs": seated})
    print("assembled fit:", hits["count"], "overlaps", [(i["a"], i["b"], i.get("volume_mm3")) for i in hits["interferences"]])
    if hits["count"]:
        raise SystemExit("the printed parts do not fit together: fix the parts or the stand-ins above first")

    where = bounds(assembled)
    for material in materials:
        names, gap = SETS[material]
        lay_out(material, assembled, {n: turned(n, b) for n, b in where.items() if n in names}, gap, PLATES[:1], 6000)


def lay_out(material: str, assembled: str, laid: Dict[str, Tuple[Tuple[Vec, Vec, Vec], Bounds]], gap: float, plates: Sequence[float], tries: int) -> None:
    others = [n for n in bounds(assembled) if n not in laid]
    apart, along = Script(), 0.0
    if others:
        apart.cmd("solid.remove", bodies=others)
    row: Dict[str, Bounds] = {}
    for n, (m, b) in laid.items():
        apart.move([n], [*m[0], along - b[0], *m[1], -b[1], *m[2], -b[2]])
        row[n] = (along, 0.0, 0.0, along + b[3] - b[0], b[4] - b[1], b[5] - b[2])
        along += b[3] - b[0] + 5.0
    mesh, script = os.path.join(WORK, f"apart_{material}.stl"), os.path.join(WORK, f"apart_{material}.json")
    apart.cmd("file.export", path=mesh, chord=0.05)
    apart.dump(script)
    scx.run_script(script, design_in=assembled, results=False)
    tris = triangles(mesh)
    drawn, shapes = outlines(tris, row, gap), shadows(tris, row)
    print(f"{material}: {sum(a.area for a in shapes.values()):.0f} mm2 of parts")
    spots = None
    for plate in plates:
        use_plate(plate)
        spots = first_that_fits(drawn, shapes, row, tries)
        if spots:
            break
        print(f"{material}: does not fit {plate:.0f} x {plate:.0f} mm")
    if not spots:
        raise SystemExit(f"{material}: too much for one plate")

    moves = Script()
    if others:
        moves.cmd("solid.remove", bodies=others)
    for n, (m, b) in laid.items():
        moves.move([n], matrix(m, b, spots[n]))
    packed, script = (os.path.join(WORK, f"packed_{material}.{ext}") for ext in ("sc", "json"))
    moves.cmd("file.export", path=os.path.join(OUT, f"{NAME}_{material}.stl"), chord=0.02)
    moves.cmd("file.export_step", path=os.path.join(OUT, f"{NAME}_{material}.step"))
    moves.dump(script)
    scx.run_script(script, design_in=assembled, save=packed, results=False)
    report(packed, material)


if __name__ == "__main__":
    main()
