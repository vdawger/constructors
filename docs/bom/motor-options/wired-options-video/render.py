from __future__ import annotations

import math
import os
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import numpy as np
import pyvista as pv
import trimesh
import vtk
from imageio.v2 import imwrite
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "cad", "solidcraft", "gen"))
sys.path.insert(0, os.path.join(ROOT, "cad"))

import params as P
import skate
from sc import PRINTED

import clearance as CL

OUT_MP4 = os.path.join(ROOT, "docs", "bom", "motor-options", "wired-options-assembly.mp4")
OUT_KEY = os.path.join(ROOT, "docs", "bom", "motor-options", "wired-options-keyframes")
FFMPEG = "/opt/homebrew/bin/ffmpeg"
W, H, FPS = 1920, 1080, 30
TOTAL = 64.2

OUTBOARD = CL.RECOMMENDED.shift_each
BLOB_R = 0.6
TAB_PITCH = 6.8
TAB_W, TAB_T, TAB_STUB = 1.0, 0.3, CL.LUG
PZ0, PZ1 = P.V05_PCB_Z0, P.V05_PCB_Z1
LEN = P.N20_GB + P.N20_CAN
XR = P.V05_X_REAR
WIRE_R, BARE_R, BARE_LEN = 0.45, 0.22, 4.0
DRILL, ANNULAR = 1.0, 1.9
PLUG_L, PLUG_W, PLUG_Z0, PLUG_Z1 = 6.0, 4.9, 0.8, 4.4
PLUG_ZC = PZ1 + (PLUG_Z0 + PLUG_Z1) / 2
HDR_D, HDR_W, HDR_H = 5.8, 6.0, 4.8
PRE_BACK = 2.5
LEAD_DY = 1.0

MASK = "#1e7a3c"
GOLD = "#d4a843"
TIN = "#c9ccd1"
CAN = "#b9bec6"
CAP = "#202020"
BRASS = "#c9a227"
GEARS = "#6d737c"
HILITE = "#ffd400"
RED = "#d62828"
BLACK = "#1b1b1b"
HDR = "#e9dfc4"
PLUG = "#f7f4ea"
IC = "#222831"
SHIELD = "#c4c9cf"

DRIVER = {
    ("M1", 1): "U2 DRV8833 AOUT1 (pin 2) / MOT_L_A",
    ("M1", 2): "U2 DRV8833 AOUT2 (pin 4) / MOT_L_B",
    ("M2", 1): "U2 DRV8833 BOUT1 (pin 7) / MOT_R_A",
    ("M2", 2): "U2 DRV8833 BOUT2 (pin 5) / MOT_R_B",
    ("M3", 1): "U3 DRV8833 AOUT1 (pin 2) / MOT_AUX_A",
    ("M3", 2): "U3 DRV8833 AOUT2 (pin 4) / MOT_AUX_B",
}
FOOT1 = "Illustrative: board, clips and motor positions from cad/solidcraft (skateboard v0.5); drive motors drawn 2.0 mm outboard (lead-exit fix; CAD cap gap 0.5 mm)"
FOOT2 = "Illustrative: lead length, through-hole, header and component positions are estimates, not a PCB layout"
HOLES = {("M1", 1): (-36.0, 3.0), ("M1", 2): (-36.0, 5.54), ("M2", 1): (-36.0, -5.54), ("M2", 2): (-36.0, -3.0),
         ("M3", 1): (35.0, 1.27), ("M3", 2): (35.0, -1.27)}
HEADERS = {"M1": (-27.0, 5.2), "M2": (-27.0, -5.2), "M3": (44.0, 0.0)}
PLUG_FREE = {"M1": (-43.5, 4.5, PZ1 + 14.3), "M2": (-43.5, -4.5, PZ1 + 14.3), "M3": (34.5, 0.0, PZ1 + 20.3)}
LEAD_SIDE = {("M1", 1): -1, ("M1", 2): 1, ("M2", 1): -1, ("M2", 2): 1, ("M3", 1): 1, ("M3", 2): -1}

T_TITLE = 4.5
T1_IN = (4.5, 6.5)
T1_MOT = {"M1": (6.6, 7.8, 7.8, 8.4), "M2": (8.4, 9.6, 9.6, 10.2), "M3": (10.7, 11.6, 10.2, 10.7)}
T1_ROUTE = {"M1": (11.8, 13.0, 13.0, 13.6), "M2": (12.4, 13.6, 13.6, 14.2), "M3": (13.6, 14.6, 14.6, 15.1)}
T1_FLIP = (15.6, 17.6)
T1_SOLDER, T1_DT = 18.4, 1.6
T1_OUT = (29.6, 30.5)
T2_IN = (30.5, 32.3)
T2_MOT = {"M1": (33.0, 34.0, 34.0, 34.5), "M2": (34.5, 35.5, 35.5, 36.0), "M3": (36.4, 37.3, 36.0, 36.4)}
T2_ROUTE = {"M1": (37.6, 38.8, 38.8, 39.3), "M2": (39.3, 40.3, 40.3, 40.8), "M3": (40.6, 41.6, 41.6, 42.1)}
T2_ZERO = 42.4
T_CLR = 45.2
T_CLR_B, T_CLR_C0, T_CLR_C1 = 49.6, 53.0, 54.4
T_END = 58.2
X0 = 700.0


def rot_z(deg: float) -> np.ndarray:
    a = math.radians(deg)
    m = np.eye(4)
    m[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    return m


def rot_x_about(deg: float, z: float) -> np.ndarray:
    a = math.radians(deg)
    r = np.eye(4)
    r[1:3, 1:3] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    t0, t1 = np.eye(4), np.eye(4)
    t0[2, 3], t1[2, 3] = -z, z
    return t1 @ r @ t0


def trans(x: float, y: float, z: float) -> np.ndarray:
    m = np.eye(4)
    m[:3, 3] = [x, y, z]
    return m


def apply(m: np.ndarray, p: Sequence[float]) -> np.ndarray:
    return (m @ np.array([p[0], p[1], p[2], 1.0]))[:3]


def extrude(poly: Polygon, z0: float, z1: float) -> pv.PolyData:
    t = trimesh.creation.extrude_polygon(poly, z1 - z0)
    t.apply_translation([0, 0, z0])
    return pv.wrap(t)


def cuboid(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> pv.PolyData:
    return pv.Box(bounds=(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)))


def can_profile() -> Polygon:
    return Point(0, 5).buffer(6.0, 48).intersection(box(-6, 0, 6, 10))


def along_u(poly: Polygon, u0: float, u1: float) -> pv.PolyData:
    return extrude(poly, -u1, -u0).rotate_x(90, point=(0, 0, 0))


def motor_local() -> dict[str, tuple[pv.PolyData, str]]:
    body = along_u(can_profile(), 1.0, P.N20_CAN)
    cap = along_u(can_profile().buffer(-0.35), 0.0, 1.05)
    plates = pv.merge([cuboid(-6, u, 0, 6, u + 0.8, 10) for u in (P.N20_CAN, P.N20_CAN + 4.2, LEN - 0.8)])
    gears = cuboid(-4.6, P.N20_CAN + 0.8, 1.2, 4.6, LEN - 0.8, 8.8)
    shaft = pv.Cylinder(center=(0, LEN + P.N20_SHAFT / 2, 5), direction=(0, 1, 0), radius=1.5, height=P.N20_SHAFT, resolution=32)
    bush = pv.Cylinder(center=(0, LEN + 0.4, 5), direction=(0, 1, 0), radius=2.2, height=0.8, resolution=32)
    tabs = []
    for w in (TAB_PITCH / 2, -TAB_PITCH / 2):
        tabs.append(cuboid(w - TAB_W / 2, -TAB_STUB, 5 - TAB_T / 2, w + TAB_W / 2, 0.3, 5 + TAB_T / 2))
        tabs.append(pv.Sphere(radius=BLOB_R, center=(w, -(CL.SIDEWAYS - BLOB_R), 5.0), theta_resolution=16, phi_resolution=16))
    return {"can": (body, CAN), "cap": (cap, CAP), "plates": (plates, BRASS), "gears": (pv.merge([gears, shaft]), GEARS),
            "bush": (bush, BRASS), "tabs": (pv.merge(tabs), TIN)}


@dataclass
class Motor:
    ref: str
    place: np.ndarray

    def tip(self, pin: int) -> np.ndarray:
        w = TAB_PITCH / 2 if pin == 1 else -TAB_PITCH / 2
        return apply(self.place, (w, -(CL.SIDEWAYS - BLOB_R), 5.0))

    def box(self) -> tuple[np.ndarray, np.ndarray]:
        c = np.array([apply(self.place, p) for p in ((-6, 0, 0), (6, LEN, 10))])
        return c.min(axis=0), c.max(axis=0)


def motors() -> list[Motor]:
    tail = P.V05_DRIVE_MOTOR_FACE_Y - LEN + OUTBOARD
    ax1 = skate.aux_motor_xs()[1]
    aux = trans(ax1, P.V05_AUX_Y, P.V05_PTO_Z - 5.0) @ rot_z(90)
    return [Motor("M1", trans(XR, tail, PZ1)), Motor("M2", trans(XR, -tail, PZ1) @ rot_z(180)), Motor("M3", aux)]


def clips() -> dict[str, pv.PolyData]:
    out: dict[str, pv.PolyData] = {}
    lw, top = P.V05_CLIP_LEG, P.V05_MOTOR_AXIS_Z + 5.0 + P.V05_CLIP_TOP
    for ref, side in (("M1", 1), ("M2", -1)):
        y0, y1 = P.V05_MOTOR_CLIP_Y[side]
        out[ref] = pv.merge([cuboid(XR - 6.05 - lw, y0, PZ1, XR - 6.05, y1, top), cuboid(XR + 6.05, y0, PZ1, XR + 6.05 + lw, y1, top),
                             cuboid(XR - 6.05 - lw, y0, P.V05_MOTOR_AXIS_Z + 5.05, XR + 6.05 + lw, y1, top)])
    cx0, cx1 = P.V05_AUX_CRADLE_X
    ay, pz = P.V05_AUX_Y, P.V05_PTO_Z
    out["M3"] = pv.merge([cuboid(cx0, ay - 6.05 - lw, PZ1, cx1, ay + 6.05 + lw, pz - 5.05),
                          cuboid(cx0, ay + 6.05, pz - 5.05, cx1, ay + 6.05 + lw, pz + 4.0),
                          cuboid(cx0, ay - 6.05 - lw, pz - 5.05, cx1, ay - 6.05, pz + 4.0)])
    return out


def clip_boxes() -> list[tuple[np.ndarray, np.ndarray]]:
    out = []
    for mesh in clips().values():
        for i in range(mesh.n_cells):
            b = mesh.extract_cells(i).bounds
            out.append((np.array(b[0::2]), np.array(b[1::2])))
    return out


def outline() -> Polygon:
    f = skate.pcb()
    shape = unary_union([box(*r) for r in f.add_rects])
    cuts = [box(*r) for r in f.cut_rects] + [Point(x, y).buffer(d / 2, 24) for x, y, d in f.holes]
    return shape.difference(unary_union(cuts))


def silk(text: str, x: float, y: float, h: float = 2.6, bottom: bool = True) -> list[pv.PolyData]:
    out = [pv.Text3D(text, depth=0.03, height=h, center=(x, y, PZ1 + 0.05))]
    if bottom:
        out.append(pv.Text3D(text, depth=0.03, height=h, center=(0, 0, 0)).rotate_x(180).translate((x, y, PZ0 - 0.06), inplace=False))
    return out


def components() -> list[tuple[pv.PolyData, str]]:
    caps = [cuboid(x - 0.8, y - 0.4, PZ1, x + 0.8, y + 0.4, PZ1 + 0.8) for x, y in ((-26.5, 11.0), (-17.5, 11.0), (15.5, 14.0), (24.5, 14.0), (-24.0, -12.5))]
    marks = silk("U1", -18.0, -7.6, 2.2, False) + silk("U2", -22.0, 19.6, 2.2, False) + silk("U3", 20.0, 22.6, 2.2, False)
    return [(cuboid(-23.2, -25.2, PZ1, -12.8, -10.8, PZ1 + 1.9), SHIELD), (cuboid(-24.5, 11.8, PZ1, -19.5, 16.2, PZ1 + 1.0), IC),
            (cuboid(17.5, 14.8, PZ1, 22.5, 19.2, PZ1 + 1.0), IC), (pv.merge(caps), "#b08d57"), (pv.merge(marks), "#f4f4f4")]


def board_wired(ms: list[Motor]) -> list[tuple[pv.PolyData, str]]:
    holes = [Point(x, y).buffer(DRILL / 2, 24) for x, y in HOLES.values()]
    rings = unary_union([Point(x, y).buffer(ANNULAR / 2, 32) for x, y in HOLES.values()]).difference(unary_union(holes))
    geoms = list(getattr(rings, "geoms", [rings]))
    pads = pv.merge([extrude(g, PZ1, PZ1 + 0.04) for g in geoms] + [extrude(g, PZ0 - 0.04, PZ0) for g in geoms])
    labels = []
    for m in ms:
        off = apply(m.place, (0, 4.5, 0))
        labels += silk(m.ref, float(off[0]), float(off[1]))
    return [(extrude(outline().difference(unary_union(holes)), PZ0, PZ1), MASK), (pads, GOLD), (pv.merge(labels), "#f4f4f4"), *components()]


def header_mesh(hx: float, hy: float) -> list[tuple[pv.PolyData, str]]:
    body = cuboid(hx - HDR_D / 2, hy - HDR_W / 2, PZ1, hx + HDR_D / 2, hy + HDR_W / 2, PZ1 + HDR_H)
    hole = cuboid(hx - HDR_D / 2 - 0.03, hy - PLUG_W / 2, PZ1 + PLUG_Z0 - 0.1, hx - HDR_D / 2 + 0.05, hy + PLUG_W / 2, PZ1 + PLUG_Z1 + 0.1)
    metal = [cuboid(hx - 1.0, hy - 4.0, PZ1, hx + 1.6, hy - 3.0, PZ1 + 2.0), cuboid(hx - 1.0, hy + 3.0, PZ1, hx + 1.6, hy + 4.0, PZ1 + 2.0)]
    metal += [cuboid(hx + HDR_D / 2, hy + d - 0.3, PZ1, hx + HDR_D / 2 + 1.3, hy + d + 0.3, PZ1 + 0.25) for d in (-1.0, 1.0)]
    pads = [cuboid(hx - 1.3, hy - 4.2, PZ1, hx + 1.9, hy - 2.8, PZ1 + 0.04), cuboid(hx - 1.3, hy + 2.8, PZ1, hx + 1.9, hy + 4.2, PZ1 + 0.04)]
    pads += [cuboid(hx + HDR_D / 2 - 0.2, hy + d - 0.5, PZ1, hx + HDR_D / 2 + 1.7, hy + d + 0.5, PZ1 + 0.04) for d in (-1.0, 1.0)]
    return [(body, HDR), (hole, "#3a3a3a"), (pv.merge(metal), TIN), (pv.merge(pads), GOLD)]


def board_plug(ms: list[Motor]) -> list[tuple[pv.PolyData, str]]:
    labels = []
    for m in ms:
        off = apply(m.place, (0, 4.5, 0))
        labels += silk(m.ref, float(off[0]), float(off[1]), bottom=False)
    for ref, (hx, hy) in HEADERS.items():
        labels += silk("J" + ref[1], hx, hy + (5.6 if hy >= 0 else -5.6), 2.0, False)
    out = [(extrude(outline(), PZ0, PZ1), MASK), (pv.merge(labels), "#f4f4f4"), *components()]
    for hx, hy in HEADERS.values():
        out += header_mesh(hx, hy)
    return out


def plug_mesh(rear: Sequence[float]) -> list[tuple[pv.PolyData, str]]:
    x, y, z = rear
    zb = z - (PLUG_Z1 - PLUG_Z0) / 2
    body = cuboid(x, y - PLUG_W / 2, zb, x + PLUG_L, y + PLUG_W / 2, zb + PLUG_Z1 - PLUG_Z0)
    latch = cuboid(x + 1.8, y - 1.2, zb + PLUG_Z1 - PLUG_Z0, x + 5.0, y + 1.2, zb + PLUG_Z1 - PLUG_Z0 + 0.45)
    return [(pv.merge([body, latch]), PLUG)]


def ease(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def phase(t: float, a: float, b: float) -> float:
    return ease((t - a) / (b - a))


def crom(ctrl: Sequence[np.ndarray], per: int = 14) -> np.ndarray:
    p = [np.asarray(c, dtype=float) for c in ctrl]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** 0.5
        for t in np.linspace(t1, t2, per, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(p[-2])
    return np.array(out)


def arclen(pts: np.ndarray) -> np.ndarray:
    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])


def resample(pts: np.ndarray, n: int = 90) -> np.ndarray:
    s = arclen(pts)
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, pts[:, k]) for k in range(3)], axis=1)


def split(pts: np.ndarray, bare: float) -> tuple[np.ndarray, np.ndarray]:
    s = arclen(pts)
    cut = s[-1] - bare
    i = int(np.searchsorted(s, cut))
    i = min(max(i, 1), len(pts) - 1)
    k = (cut - s[i - 1]) / max(s[i] - s[i - 1], 1e-9)
    p = pts[i - 1] + k * (pts[i] - pts[i - 1])
    return np.vstack([pts[:i], p]), np.vstack([p, pts[i:]])


def tube(pts: np.ndarray, r: float) -> pv.PolyData:
    return pv.lines_from_points(pts).tube(radius=r, n_sides=14, capping=True)


def lerp_pts(a: Sequence[np.ndarray], b: Sequence[np.ndarray], k: float) -> list[np.ndarray]:
    return [np.asarray(x) * (1 - k) + np.asarray(y) * k for x, y in zip(a, b)]


def is_far(ref: str, t: np.ndarray) -> bool:
    return ref != "M3" and t[0] < XR


def wired_ctrl(ref: str, pin: int, t: np.ndarray, k: float, push: float, dz: float) -> list[np.ndarray]:
    far = is_far(ref, t)
    lift = 3.5 if far else 0.0
    sx = 1.5 if far else 1.0
    sy = (1.0 if t[1] > 0 else -1.0) if far else 0.0
    free_offs = [(0, 0, 0), (0, 0, 2.5 + lift), (1.5 * sx, 0.3 * sy, 5 + lift), (3.5 * sx, 1.2 * sy, 6 + lift), (5.5 * sx, 2.5 * sy, 5.2 + lift),
                 (6.6 * sx, 3.4 * sy, 4.3 + lift), (7.2 * sx, 4.0 * sy, 3.6 + lift)]
    free = [t + np.array(o) + np.array([0, 0, dz]) for o in free_offs]
    hx, hy = HOLES[(ref, pin)]
    d = (1 - push) * 5.5
    q = [np.array([hx, hy, PZ1 + 6.5 + d]), np.array([hx, hy, PZ1 + 4.0 + d]), np.array([hx, hy, PZ0 - 1.5 + d])]
    if ref == "M3":
        head = [t, t + np.array([0, 0, 1.8]), np.array([t[0] + 1.2, t[1], t[2] + 2.6]),
                np.array([(t[0] + hx) / 2 + 0.6, (t[1] + hy) / 2, t[2] + 2.0])]
    else:
        lift = 4.5 if far else 0.0
        head = [t, t + np.array([0, 0, 2.0 + lift]), np.array([t[0] + 2.5, t[1], t[2] + 3.0 + lift]),
                np.array([XR + 7.8, (t[1] + hy) / 2, t[2] + (3.0 + lift if far else 2.6)])]
    return lerp_pts(free, head + q, k)


def plug_rear(ref: str, k: float, ins: float, dz: float) -> np.ndarray:
    hx, hy = HEADERS[ref]
    mated = np.array([hx - HDR_D / 2 + 3.5 - PLUG_L, hy, PLUG_ZC])
    pre = mated - np.array([PRE_BACK, 0, 0])
    free = np.array(PLUG_FREE[ref]) + np.array([0, 0, dz])
    if ref == "M3":
        p = free + (pre - free) * k
    else:
        k1, k2 = ease(k / 0.55), ease((k - 0.45) / 0.55)
        p = np.array([free[0] + (pre[0] - free[0]) * k1, free[1] + (pre[1] - free[1]) * k1, free[2] + (pre[2] - free[2]) * k2])
    return p + (mated - pre) * ins


def plug_ctrl(ref: str, pin: int, t: np.ndarray, k: float, rear: np.ndarray, target_y: float) -> list[np.ndarray]:
    side = LEAD_SIDE[(ref, pin)]
    e = rear + np.array([0, side * LEAD_DY, 0])
    far = is_far(ref, t)
    s = 1.0 if t[1] > 0 else -1.0
    if ref == "M3":
        free3 = [t, t + np.array([0.2, -0.4 * s, 4.8]), t + np.array([0.4, -1.9 * s, 7.9])]
        free_rel = [(-1.5, 0, 0), (-0.8, 0, 0), (0, 0, 0)]
        rout3 = [t, t + np.array([0, 0, 1.6]), np.array([t[0] + 1.4, t[1] * 0.8, t[2] + 2.2])]
        rout_rel = [(-2.0, 0, 1.5), (-0.9, 0, 0), (0, 0, 0)]
    else:
        free3 = [t, t + np.array([0, 0, 3.0 if far else 2.5]), t + (np.array([1.4, 0.45 * s, 6.3]) if far else np.array([-0.9, 0.2 * s, 7.0]))]
        free_rel = [(-1.8, 0, 0.2), (-0.9, 0, 0), (0, 0, 0)]
        lift = 4.5 if far else 0.0
        mid_y = (t[1] + target_y) / 2 if far else t[1] + 0.05 * s
        rout3 = [t, t + np.array([0, 0, 2.0 + lift]), np.array([XR + 7.5, mid_y, t[2] + 3.0 + lift])]
        rout_rel = [(-2.0, 0, 1.2), (-0.9, 0, 0), (0, 0, 0)]
    first = lerp_pts(free3, rout3, k)
    rel = lerp_pts([np.array(o) for o in free_rel], [np.array(o) for o in rout_rel], k)
    return first + [e + r for r in rel]


@dataclass
class Cam:
    pos: tuple[float, float, float]
    foc: tuple[float, float, float]
    up: tuple[float, float, float]
    angle: float = 30.0


def lerp_cam(a: Cam, b: Cam, k: float) -> Cam:
    def l(p: Sequence[float], q: Sequence[float]) -> tuple[float, float, float]:
        v = np.array(p) * (1 - k) + np.array(q) * k
        return float(v[0]), float(v[1]), float(v[2])
    return Cam(l(a.pos, b.pos), l(a.foc, b.foc), l(a.up, b.up), a.angle * (1 - k) + b.angle * k)


@dataclass
class Act:
    actor: pv.Actor
    anim: Callable[[float], np.ndarray]
    alpha: Callable[[float], float] = field(default=lambda t: 1.0)


@dataclass
class Lead:
    ref: str
    pin: int
    color: str
    ins: pv.PolyData
    bare: pv.PolyData
    a_ins: pv.Actor
    a_bare: pv.Actor | None


def window(a: float, b: float) -> Callable[[float], float]:
    return lambda t: 1.0 if a <= t < b else 0.0


def drop_dz(t: float, t0: float, t1: float, h: float) -> float:
    return h * (1 - phase(t, t0, t1))


def main() -> None:
    os.makedirs(OUT_KEY, exist_ok=True)
    ms = motors()
    by = {m.ref: m for m in ms}
    pl = pv.Plotter(off_screen=True, window_size=(W, H), lighting="three lights")
    pl.set_background("#eef1f5", top="#c9d3df")
    pl.enable_anti_aliasing("msaa", multi_samples=8)
    pl.enable_depth_peeling(6)
    acts: list[Act] = []
    still: Callable[[float], np.ndarray] = lambda t: np.eye(4)
    pmid = (PZ0 + PZ1) / 2

    def add(mesh: pv.PolyData, color: str, anim: Callable[[float], np.ndarray] = still, alpha: Callable[[float], float] = lambda t: 1.0,
            spec: float = 0.3, opacity: float = 1.0) -> Act:
        a = pl.add_mesh(mesh, color=color, smooth_shading=False, specular=spec, specular_power=20, opacity=opacity)
        act = Act(a, anim, alpha)
        acts.append(act)
        return act

    def s1(t: float) -> np.ndarray:
        g = rot_x_about(180.0 * phase(t, *T1_FLIP), pmid)
        return trans(0, -170 * (1 - phase(t, *T1_IN)) + 190 * phase(t, *T1_OUT), 0) @ g

    def s2(t: float) -> np.ndarray:
        return trans(0, -170 * (1 - phase(t, *T2_IN)), 0)

    sec1, sec2 = window(T1_IN[0], T1_OUT[1]), window(T2_IN[0], 1e9)

    def both(win: Callable[[float], float], extra: Callable[[float], float]) -> Callable[[float], float]:
        return lambda t: win(t) * extra(t)

    after: Callable[[float], Callable[[float], float]] = lambda t0: (lambda t: 0.0 if t < t0 else 1.0)

    for mesh, color in board_wired(ms):
        add(mesh, color, s1, sec1, spec=0.15)
    for mesh, color in board_plug(ms):
        add(mesh, color, s2, sec2, spec=0.15)

    cl = clips()
    mparts = motor_local()
    for sec, tim, sx, win in ((1, T1_MOT, s1, sec1), (2, T2_MOT, s2, sec2)):
        for m in ms:
            a0, a1, c0, c1 = tim[m.ref]
            for mesh, color in mparts.values():
                add(mesh.transform(m.place, inplace=False), color,
                    lambda t, a0=a0, a1=a1, sx=sx: sx(t) @ trans(0, 0, drop_dz(t, a0, a1, 26.0)), both(win, after(a0 - 0.6)))
            add(cl[m.ref], PRINTED, lambda t, c0=c0, c1=c1, sx=sx: sx(t) @ trans(0, 0, drop_dz(t, c0, c1, 30.0)), both(win, after(c0 - 0.3)), spec=0.2)

    title_place = {1: trans(372, -12, 0), 2: trans(428, -12, 0)}
    for k, place in title_place.items():
        for mesh, color in mparts.values():
            add(mesh.transform(place, inplace=False), color, still, window(0, T_TITLE))
        tm = Motor("T", place)
        for pin, color in ((1, RED), (2, BLACK)):
            tp = tm.tip(pin)
            sgn = 1 if pin == 1 else -1
            ctrl = [tp, tp + np.array([0, -1.5, 0.3]), tp + np.array([sgn * 1.5, -7, -1.5]), tp + np.array([sgn * 0.5, -14, -3.5]),
                    tp + np.array([sgn * 2.0, -21, -4.0]), tp + np.array([sgn * 1.8, -26, -4.0])]
            pts = resample(crom(ctrl))
            if k == 1:
                ins, bare = split(pts, BARE_LEN)
                add(tube(ins, WIRE_R), color, still, window(0, T_TITLE))
                add(tube(bare, BARE_R), TIN, still, window(0, T_TITLE), spec=0.8)
            else:
                end = (tm.tip(1) + tm.tip(2)) / 2 + np.array([sgn * LEAD_DY, -26, -4.0])
                ctrl[-1] = end
                ctrl[-2] = end + np.array([0, 3.0, 0])
                add(tube(resample(crom(ctrl)), WIRE_R), color, still, window(0, T_TITLE))
        rear = np.array(Motor("T", place).tip(1) * 0.5 + Motor("T", place).tip(2) * 0.5) + np.array([0, -26, -4.0])
        if k == 2:
            body = cuboid(rear[0] - PLUG_W / 2, rear[1] - PLUG_L, rear[2] - 1.8, rear[0] + PLUG_W / 2, rear[1], rear[2] + 1.8)
            latch = cuboid(rear[0] - 1.2, rear[1] - 5.0, rear[2] + 1.8, rear[0] + 1.2, rear[1] - 1.8, rear[2] + 2.25)
            add(pv.merge([body, latch]), PLUG, still, window(0, T_TITLE))

    plugs: dict[str, Act] = {}
    for ref in ("M1", "M2", "M3"):
        hx, hy = HEADERS[ref]
        mated = np.array([hx - HDR_D / 2 + 3.5 - PLUG_L, hy, PLUG_ZC])
        a0 = T2_MOT[ref][0]
        for mesh, color in plug_mesh(mated):
            plugs[ref] = add(mesh, color, still, both(sec2, after(a0 - 0.6)))

    leads1: list[Lead] = []
    leads2: list[Lead] = []
    for store, bare_on in ((leads1, True), (leads2, False)):
        for ref in ("M1", "M2", "M3"):
            for pin, color in ((1, RED), (2, BLACK)):
                ins, bare = pv.PolyData(), pv.PolyData()
                seed = tube(np.array([[0, 0, -500.0], [0, 0, -501.0]]), WIRE_R)
                ins.shallow_copy(seed)
                bare.shallow_copy(seed)
                ai = pl.add_mesh(ins, color=color, smooth_shading=True, specular=0.4, specular_power=30)
                ab = pl.add_mesh(bare, color=TIN, smooth_shading=True, specular=0.9, specular_power=40) if bare_on else None
                store.append(Lead(ref, pin, color, ins, bare, ai, ab))

    def lead_pts1(ld: Lead, t: float) -> np.ndarray:
        m = by[ld.ref]
        a0, a1, _, _ = T1_MOT[ld.ref]
        r0, r1, p0, p1 = T1_ROUTE[ld.ref]
        tp = m.tip(ld.pin)
        k = phase(t, r0 + 0.3, r1) if is_far(ld.ref, tp) else phase(t, r0, r1 - 0.3)
        ctrl = wired_ctrl(ld.ref, ld.pin, tp, k, phase(t, p0, p1), drop_dz(t, a0, a1, 26.0))
        return resample(crom(ctrl))

    def lead_pts2(ld: Lead, t: float) -> np.ndarray:
        m = by[ld.ref]
        a0, a1, _, _ = T2_MOT[ld.ref]
        r0, r1, i0, i1 = T2_ROUTE[ld.ref]
        k = phase(t, r0, r1)
        rear = plug_rear(ld.ref, k, phase(t, i0, i1), drop_dz(t, a0, a1, 26.0))
        ty = HEADERS[ld.ref][1] + LEAD_SIDE[(ld.ref, ld.pin)] * LEAD_DY
        return resample(crom(plug_ctrl(ld.ref, ld.pin, m.tip(ld.pin), k, rear, ty)))

    def plug_anim(ref: str) -> Callable[[float], np.ndarray]:
        hx, hy = HEADERS[ref]
        mated = np.array([hx - HDR_D / 2 + 3.5 - PLUG_L, hy, PLUG_ZC])
        a0, a1, _, _ = T2_MOT[ref]
        r0, r1, i0, i1 = T2_ROUTE[ref]

        def f(t: float) -> np.ndarray:
            d = plug_rear(ref, phase(t, r0, r1), phase(t, i0, i1), drop_dz(t, a0, a1, 26.0)) - mated
            return s2(t) @ trans(float(d[0]), float(d[1]), float(d[2]))
        return f

    for ref, act in plugs.items():
        act.anim = plug_anim(ref)

    joints: list[tuple[str, int, np.ndarray]] = []
    for ref in ("M1", "M2", "M3"):
        for pin in (1, 2):
            hx, hy = HOLES[(ref, pin)]
            joints.append((ref, pin, np.array([hx, hy, PZ0 - 0.9])))
    for i, (_, _, p) in enumerate(joints):
        t_on = T1_SOLDER + i * T1_DT + 0.35
        cone = pv.Cone(center=(p[0], p[1], PZ0 - 0.45), direction=(0, 0, -1), height=0.9, radius=1.0, resolution=32)
        add(cone, "#e9ecef", s1, both(sec1, lambda t, a=t_on: 1.0 if t >= a else 0.0), spec=0.9)
        ring = pv.Disc(center=(p[0], p[1], PZ0 - 0.08), inner=1.5, outer=2.1, normal=(0, 0, -1), c_res=48)
        a = T1_SOLDER + i * T1_DT
        add(ring, HILITE, s1, both(sec1, lambda t, a=a: 1.0 if a <= t < a + T1_DT else 0.0), spec=0.0)
    for ref, (hx, hy) in HEADERS.items():
        ring = pv.Disc(center=(hx - HDR_D / 2 - 0.1, hy, PLUG_ZC), inner=3.6, outer=4.4, normal=(-1, 0, 0), c_res=48)
        i1 = T2_ROUTE[ref][3]
        add(ring, HILITE, s2, both(sec2, lambda t, a=i1: 1.0 if a <= t < a + 0.6 else 0.0), spec=0.0)

    clr_win = window(T_CLR, T_END)

    def spread(t: float) -> float:
        return OUTBOARD * phase(t, T_CLR_C0, T_CLR_C1)

    clr_place = {1: trans(X0, CL.CAP_Y, PZ1), -1: trans(X0, -CL.CAP_Y, PZ1) @ rot_z(180)}
    strip = extrude(box(X0 - 24, -34, X0 + 24, 34), PZ0, PZ1)
    add(strip, MASK, still, clr_win, spec=0.15)
    phase_a = window(T_CLR, T_CLR_B)
    phase_bc = window(T_CLR_B, T_END)
    green_win = window(T_CLR_C1, T_END)
    for sgn, place in clr_place.items():
        def mv(t: float, sgn: int = sgn) -> np.ndarray:
            return trans(0, sgn * spread(t), 0)
        for key, (mesh, color) in mparts.items():
            add(mesh.transform(place, inplace=False), color, mv, clr_win, opacity=1.0 if key == "tabs" else 0.28)
        for w, color in ((TAB_PITCH / 2, RED), (-TAB_PITCH / 2, BLACK)):
            u0 = -(CL.SIDEWAYS - BLOB_R)
            ue = -(CL.STRAIGHT - WIRE_R)
            us = -(CL.SIDEWAYS - WIRE_R)
            away = 1.0 if w > 0 else -1.0
            straight = [(w, u0, 5.0), (w, u0 - 0.6, 5.0), (w, ue + 0.15, 5.4), (w, ue, 6.2), (w, ue, 8.5), (w + away * 1.5, ue, 11.5), (w + away * 4.0, ue, 13.0)]
            side = [(w, u0, 5.0), (w, us, 5.9), (w, us, 8.5), (w + away * 1.5, us, 11.5), (w + away * 4.0, us, 13.0)]
            for pts, win in ((straight, phase_a), (side, phase_bc)):
                wp = np.array([apply(place, q) for q in pts])
                add(tube(resample(crom(wp)), WIRE_R), color, mv, both(clr_win, win), spec=0.4)
        for env, win, col in ((CL.STRAIGHT, phase_a, "#e63946"), (CL.SIDEWAYS, window(T_CLR_B, T_CLR_C0), "#e63946"), (CL.SIDEWAYS, green_win, "#7cfc9a")):
            lo = apply(place, (-TAB_PITCH / 2 - 1.0, 0.0, 3.6))
            hi = apply(place, (TAB_PITCH / 2 + 1.0, -env, 6.4))
            add(cuboid(lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]), col, mv, both(clr_win, win), spec=0.0, opacity=0.33)
    for env, win in ((CL.STRAIGHT, phase_a), (CL.SIDEWAYS, window(T_CLR_B, T_CLR_C0))):
        ov = env - CL.CAP_Y
        add(cuboid(X0 - TAB_PITCH / 2 - 1.1, -ov, 3.5, X0 + TAB_PITCH / 2 + 1.1, ov, 6.5), "#ff1f1f", still, both(clr_win, win), spec=0.0, opacity=0.75)
    gap_after = CL.RECOMMENDED.clearance_after / 2
    add(cuboid(X0 - TAB_PITCH / 2 - 1.1, -gap_after, 3.5, X0 + TAB_PITCH / 2 + 1.1, gap_after, 6.5), "#d4ff3b", still, both(clr_win, green_win),
        spec=0.0, opacity=0.8)

    cams: list[tuple[float, Cam]] = [
        (0.0, Cam((418, -128, 72), (400, -10, 0), (0, 0, 1))),
        (4.49, Cam((382, -128, 72), (400, -10, 0), (0, 0, 1))),
        (4.5, Cam((70, -150, 125), (-6, 0, 10), (0, 0, 1))),
        (11.6, Cam((60, -150, 120), (-6, 0, 10), (0, 0, 1))),
        (12.2, Cam((-8, -62, 58), (-40, 2, 13), (0, 0, 1))),
        (13.9, Cam((-6, -60, 56), (-40, 2, 13), (0, 0, 1))),
        (14.4, Cam((62, -52, 56), (34, 0, 15), (0, 0, 1))),
        (15.2, Cam((62, -52, 56), (34, 0, 15), (0, 0, 1))),
        (15.6, Cam((60, -160, 120), (-6, 0, 10), (0, 0, 1))),
        (17.6, Cam((30, -95, 150), (-6, 0, 8), (0, 0, 1))),
        (18.3, Cam((-28, -36, 70), (-28, 0, 10), (0, 1, 0))),
        (24.6, Cam((-28, -36, 70), (-28, 0, 10), (0, 1, 0))),
        (25.0, Cam((43, -36, 70), (43, 0, 10), (0, 1, 0))),
        (28.0, Cam((43, -36, 70), (43, 0, 10), (0, 1, 0))),
        (29.4, Cam((60, -150, 125), (-6, 0, 10), (0, 0, 1))),
        (30.49, Cam((60, -150, 125), (-6, 0, 10), (0, 0, 1))),
        (30.5, Cam((70, -150, 125), (-6, 0, 10), (0, 0, 1))),
        (32.2, Cam((70, -150, 125), (-6, 0, 10), (0, 0, 1))),
        (32.9, Cam((-2, -58, 44), (-26, 3, 12), (0, 0, 1))),
        (33.6, Cam((60, -150, 120), (-6, 0, 10), (0, 0, 1))),
        (37.4, Cam((60, -150, 120), (-6, 0, 10), (0, 0, 1))),
        (38.0, Cam((-12, -64, 54), (-35, 3, 14), (0, 0, 1))),
        (39.3, Cam((-12, -64, 54), (-35, 3, 14), (0, 0, 1))),
        (40.3, Cam((55, -120, 100), (5, 0, 12), (0, 0, 1))),
        (42.3, Cam((60, -140, 115), (0, 0, 12), (0, 0, 1))),
        (45.19, Cam((60, -140, 115), (0, 0, 12), (0, 0, 1))),
        (45.2, Cam((X0 + 70, 0, 95), (X0, 0, 12), (0, 0, 1))),
        (47.0, Cam((X0 + 30, 0, 52), (X0, 0, 20), (0, 0, 1))),
        (52.8, Cam((X0 + 30, 0, 52), (X0, 0, 20), (0, 0, 1))),
        (54.6, Cam((X0 + 33, 0, 56), (X0, 0, 20), (0, 0, 1))),
        (58.19, Cam((X0 + 33, 0, 56), (X0, 0, 20), (0, 0, 1))),
        (58.2, Cam((70, -150, 125), (-6, 0, 22), (0, 0, 1))),
        (64.2, Cam((-60, -155, 120), (-6, 0, 22), (0, 0, 1))),
    ]

    def cam_at(t: float) -> Cam:
        for (ta, ca), (tb, cb) in zip(cams, cams[1:]):  # noqa: RUF007
            if t <= tb:
                return lerp_cam(ca, cb, phase(t, ta, tb))
        return cams[-1][1]

    solder_end = T1_SOLDER + 6 * T1_DT

    def captions(t: float) -> tuple[str, str]:
        rows = [
            (T_TITLE, "Wired N20 motor options (off the shelf)", "Same v0.5 board, clips and 3 motors as option A: M1 / M2 drive on U2, M3 aux on U3 (DRV8833)"),
            (T1_MOT["M1"][0], "Option 1: factory lead wires", "JLC-assembled board arrives with 2 plated through-holes per motor (hole positions illustrative)"),
            (T1_ROUTE["M1"][0], "Drop each motor into its printed clip", "M1, M2 drive clips; M3 sits in its cradle at PTO height"),
            (T1_FLIP[0], "Route the leads, push the tinned tips through from the top", "Lead length illustrative (real leads are about 50-100 mm; extra length is dressed flat)"),
            (T1_SOLDER, "Flip the board", "6 tinned tips through the holes"),
            (solder_end, "Solder the 6 lead joints on the underside", "Each joint lands on one DRV8833 output (nets from pcb/gen.py)"),
            (T1_OUT[1], "Option 1: 6 solder joints per robot", "No connector parts"),
            (T2_MOT["M1"][0], "Option 2: factory JST PH2.0 plug", "Board arrives with 3 SMD PH2.0 headers placed by JLC, LCSC C52016421 (positions illustrative)"),
            (T2_ROUTE["M1"][0], "Drop each motor into its printed clip", "Leads end in a 2-pin JST PH2.0 housing (like DFRobot 3176)"),
            (T2_ZERO, "Plug each lead into its header", "Click: polarized, no tools, no heat"),
            (T_CLR, "0 solder joints", "Motors plug straight into the JLC-placed headers"),
            (T_CLR_B, "Lead exit clearance check: M1 / M2 end caps", "Real exit: 1.6 mm lug (Pololu drawing) + solder blob + bend; CAD end caps are 0.5 mm apart"),
            (T_CLR_C0, "Lead exit clearance check: M1 / M2 end caps", "Turning the leads sideways at the cap is not enough on its own"),
            (T_END, "Smallest fix: leads sideways at the cap + M1 / M2 each 2.0 mm outboard", "Applies to both options (and to M4 / M5 in 4WD)"),
        ]
        for until, head, sub in rows:
            if t < until:
                return head, sub
        return "Off-the-shelf wired N20: option 1 vs option 2", "Same board, clips and motors; only the motor lead and one footprint change"

    preview = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
    lpts = vtk.vtkPoints()
    lpts.SetNumberOfPoints(2)
    lpd = vtk.vtkPolyData()
    lpd.SetPoints(lpts)
    cells = vtk.vtkCellArray()
    cells.InsertNextCell(2)
    cells.InsertCellPoint(0)
    cells.InsertCellPoint(1)
    lpd.SetLines(cells)
    lmap = vtk.vtkPolyDataMapper2D()
    lmap.SetInputData(lpd)
    leader = vtk.vtkActor2D()
    leader.SetMapper(lmap)
    leader.GetProperty().SetColor(0.07, 0.08, 0.1)
    leader.GetProperty().SetLineWidth(2.5)
    leader.SetVisibility(False)
    pl.renderer.AddViewProp(leader)

    def screen(p: Sequence[float]) -> tuple[float, float]:
        r = pl.renderer
        r.SetWorldPoint(float(p[0]), float(p[1]), float(p[2]), 1.0)
        r.WorldToDisplay()
        d = r.GetDisplayPoint()
        return float(d[0]), float(d[1])

    def boxed(a: vtk.vtkTextActor, bg: str) -> None:
        tp = a.GetTextProperty()
        tp.SetBackgroundColor(*pv.Color(bg).float_rgb)
        tp.SetBackgroundOpacity(0.92)
        tp.SetFrame(True)
        tp.SetFrameColor(0.07, 0.08, 0.1)
        tp.SetFrameWidth(2)

    def text(name: str, s: str, pos: tuple[float, float], size: int, bg: str | None = None) -> None:
        a = pl.add_text(s, position=pos, font_size=size, color="#111418", name=name, font="arial")
        if bg is not None:
            boxed(a, bg)

    if os.environ.get("CHECK"):
        check(lead_pts1, lead_pts2, leads1, leads2, by)
        return

    enc = None if preview else subprocess.Popen([FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                                 "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "22",
                                                 "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT_MP4], stdin=subprocess.PIPE)
    keys = {2.4: "1-title-two-motor-variants", 11.4: "2-opt1-motors-in-clips", 15.2: "3-opt1-leads-through-holes",
            20.2: "4-opt1-solder-callout", 32.3: "5-opt2-board-with-headers", 39.6: "6-opt2-plug-clicked", 44.0: "7-opt2-zero-joints",
            47.6: "8-clearance-interference", 56.5: "9-clearance-fix", 61.6: "10-end-card-comparison"}
    key_frames = {round(k * FPS): v for k, v in keys.items()}
    frames = [round(x * FPS) for x in preview] if preview else list(range(int(TOTAL * FPS)))
    texts = ["callout", "callout2", "click", "cmp1", "cmp2", "cmp3", "cmp4", "lab1", "lab2", "clr1", "clr2", "clr3", "clr4", "labM1", "labM2", "dim"] + [f"num{i}" for i in range(6)]
    for f in frames:
        t = f / FPS
        for a in acts:
            on = a.alpha(t) > 0.5
            a.actor.SetVisibility(on)
            if on:
                a.actor.user_matrix = a.anim(t)
        for ld in leads1:
            on = sec1(t) > 0.5 and t >= T1_MOT[ld.ref][0] - 0.6
            ld.a_ins.SetVisibility(on)
            if ld.a_bare is not None:
                ld.a_bare.SetVisibility(on)
            if on:
                ins, bare = split(lead_pts1(ld, t), BARE_LEN)
                ld.ins.shallow_copy(tube(ins, WIRE_R))
                ld.bare.shallow_copy(tube(bare, BARE_R))
                ld.a_ins.user_matrix = s1(t)
                if ld.a_bare is not None:
                    ld.a_bare.user_matrix = s1(t)
        for ld in leads2:
            on = sec2(t) > 0.5 and t >= T2_MOT[ld.ref][0] - 0.6
            ld.a_ins.SetVisibility(on)
            if on:
                ld.ins.shallow_copy(tube(lead_pts2(ld, t), WIRE_R))
                ld.a_ins.user_matrix = s2(t)
        c = cam_at(t)
        pl.camera.position, pl.camera.focal_point, pl.camera.up = c.pos, c.foc, c.up
        pl.camera.view_angle = c.angle
        pl.camera.clipping_range = (1.0, 2000.0)
        pl.render()
        for n in texts:
            pl.remove_actor(n)
        head, sub = captions(t)
        big = t >= T_END or T2_ZERO <= t < T_CLR or t < T_TITLE
        text("head", head, (60, H - 110), 34 if big else 26)
        text("sub", f" {sub} ", (62, H - 160), 15, "#ffffff")
        if t >= T_TITLE:
            text("foot1", f" {FOOT1} ", (30, 48), 10, "#ffffff")
            text("foot2", f" {FOOT2} ", (30, 18), 10, "#ffffff")
        else:
            pl.remove_actor("foot1")
            pl.remove_actor("foot2")
            for i, (name, s) in enumerate((("lab1", " Option 1: factory lead wires, tinned ends "), ("lab2", " Option 2: leads + JST PH2.0 plug "))):
                sx, _ = screen(apply(title_place[i + 1], (0, 0, 0)))
                text(name, s, (sx - 220, 110), 17, "#ffffff")
        leader_pts = None
        g1 = s1(t)
        done = min(6, int((t - T1_SOLDER) // T1_DT) + 1) if T1_SOLDER <= t < T1_OUT[0] else 0
        cur = done - 1 if t < solder_end else -1
        for i in range(done):
            ref, pin, p = joints[i]
            sx, sy = screen(apply(g1, p))
            text(f"num{i}", str(i + 1), (sx - 34, sy + 6), 13, HILITE if i == cur else "#ffffff")
            if i == cur:
                cx, cy = W * 0.46, H * 0.66
                text("callout", f" Solder {i + 1} ", (cx, cy), 22, HILITE)
                colour = "red" if pin == 1 else "black"
                text("callout2", f" {ref} lead {pin} ({colour})  ->  {DRIVER[(ref, pin)]} ", (cx, cy - 52), 15, "#ffffff")
                leader_pts = ((sx, sy), (cx - 4, cy + 4))
        for ref, (hx, hy) in HEADERS.items():
            i1 = T2_ROUTE[ref][3]
            if i1 <= t < i1 + 0.7:
                sx, sy = screen(apply(s2(t), (hx - HDR_D / 2, hy, PZ1 + HDR_H + 2.0)))
                text("click", " click ", (sx - 30, sy + 20), 18, HILITE)
        if t >= T_END:
            text("cmp1", " Option 1 - factory lead wires:  6 solder joints in-house, no connector cost ", (62, H - 250), 19, "#ffffff")
            text("cmp2", " Option 2 - factory PH2.0 plug:  0 solder joints, plug adder TBD ", (62, H - 310), 19, HILITE)
            text("cmp3", " Aslong quote pending; each USD 0.10/motor adder ~ USD 0.33/robot ", (62, H - 362), 15, "#ffffff")
            text("cmp4", f" Lead exit: the CAD's {CL.GAP:.1f} mm M1 / M2 cap gap fits no lead -> move each {OUTBOARD:.1f} mm outboard, leads sideways at the cap ",
                 (62, H - 414), 15, "#b8f0c4")
        if T_CLR <= t < T_END:
            straight, side = CL.ROWS[1], CL.RECOMMENDED
            inline = CL.ROWS[4]
            text("clr1", f" CAD: end caps {CL.GAP:.1f} mm apart (face Y {CL.FACE:.2f}, motor {CL.LEN:.0f} mm long) ", (62, H - 230), 15, "#ffffff")
            if t < T_CLR_B:
                text("clr2", f" Leads straight out the back: {straight.per_motor:.1f} mm per motor -> need {straight.needed:.1f} mm -> short {straight.short:.1f} mm ",
                     (62, H - 278), 17, "#ffb3b3")
                text("clr3", f" Plug in line behind the cap: {inline.per_motor:.0f} mm per motor -> need {inline.needed:.1f} mm (no room) ", (62, H - 322), 15, "#ffb3b3")
            elif t < T_CLR_C0:
                text("clr2", f" Leads sideways at the cap: {side.per_motor:.1f} mm per motor (lug {CL.LUG:.1f} + solder) -> need {side.needed:.1f} mm -> short {side.short:.1f} mm ",
                     (62, H - 278), 17, "#ffb3b3")
            else:
                text("clr2", f" Fix: M1 / M2 each {side.shift_each:.1f} mm outboard -> gap {CL.GAP + 2 * side.shift_each:.1f} mm -> {side.clearance_after:.1f} mm clear ",
                     (62, H - 278), 17, "#b8f0c4")
                text("clr3", f" Motor face Y {CL.FACE:.2f} -> {side.face_after:.2f} ({side.wall_gap_after:.2f} mm to wall); board outline unchanged ", (62, H - 322), 15, "#ffffff")
                text("clr4", f" M3: {CL.facts()['m3_to_end_wall']:.0f} mm free behind its cap ({CL.facts()['m3_to_m4']:.1f} mm to M4 in 4WD), no change ", (62, H - 362), 15, "#ffffff")
            for sgn, name in ((1, "labM1"), (-1, "labM2")):
                sx, sy = screen((X0, sgn * (CL.CAP_Y + spread(t) + 14.0), 11.0))
                text(name, " M1 " if sgn > 0 else " M2 ", (sx - 20, sy), 16, "#ffffff")
            gx, gy = screen((X0 + TAB_PITCH / 2 + 1.2, 0.0, 7.0))
            if t < T_CLR_C0:
                env = CL.STRAIGHT if t < T_CLR_B else CL.SIDEWAYS
                text("dim", f" overlap {2 * env - CL.GAP:.1f} mm ", (gx + 10, gy + 30), 16, "#ff6b6b")
            elif t >= T_CLR_C1:
                text("dim", f" {CL.RECOMMENDED.clearance_after:.1f} mm clear ", (gx + 10, gy + 30), 16, "#7be495")
        if leader_pts is None:
            leader.SetVisibility(False)
        else:
            (ax, ay), (bx, by_) = leader_pts
            lpts.SetPoint(0, ax, ay, 0)
            lpts.SetPoint(1, bx, by_, 0)
            lpts.Modified()
            lpd.Modified()
            leader.SetVisibility(True)
        pl.render()
        img = pl.screenshot(return_img=True)
        if enc is None or enc.stdin is None:
            imwrite(f"/tmp/wired-preview-{t:05.1f}.png", img[:, :, :3])
            continue
        enc.stdin.write(np.ascontiguousarray(img[:, :, :3]).tobytes())
        if f in key_frames:
            imwrite(os.path.join(OUT_KEY, key_frames[f] + ".png"), img[:, :, :3])
    if enc is not None and enc.stdin is not None:
        enc.stdin.close()
        enc.wait()
    pl.close()


def inside(p: np.ndarray, lo: np.ndarray, hi: np.ndarray, r: float) -> bool:
    return bool(np.all(p > lo - r + 0.05) and np.all(p < hi + r - 0.05))


def check(lead_pts1: Callable[[Lead, float], np.ndarray], lead_pts2: Callable[[Lead, float], np.ndarray],
          leads1: list[Lead], leads2: list[Lead], by: dict[str, Motor]) -> None:
    board = outline()
    cboxes = clip_boxes()
    hdr = [(np.array([hx - HDR_D / 2, hy - 4.0, PZ1]), np.array([hx + HDR_D / 2 + 1.3, hy + 4.0, PZ1 + HDR_H])) for hx, hy in HEADERS.values()]
    bad: dict[str, int] = {}
    for sec, leads, fn, tim, rt in ((1, leads1, lead_pts1, T1_MOT, T1_ROUTE), (2, leads2, lead_pts2, T2_MOT, T2_ROUTE)):
        t_last = T1_FLIP[0] if sec == 1 else T_CLR
        for f in range(int(TOTAL * FPS)):
            t = f / FPS
            if t > t_last or t < min(v[0] for v in tim.values()):
                continue
            curves = {}
            for ld in leads:
                if t < tim[ld.ref][0] - 0.6:
                    continue
                pts = fn(ld, t)
                curves[(ld.ref, ld.pin)] = pts
                landed = [m for m in by.values() if t >= tim[m.ref][1]]
                for j, q in enumerate(pts[3:], start=3):
                    for m in landed:
                        lo, hi = m.box()
                        if inside(q, lo, hi, WIRE_R):
                            bad[f"s{sec} {ld.ref}.{ld.pin} in motor {m.ref} t={t:.2f} q={np.round(q, 2)}"] = 1
                    for lo, hi in cboxes if t >= rt[ld.ref][0] else []:
                        if inside(q, lo, hi, WIRE_R):
                            bad[f"s{sec} {ld.ref}.{ld.pin} in clip"] = bad.get(f"s{sec} {ld.ref}.{ld.pin} in clip", 0) + 1
                    if sec == 2:
                        for lo, hi in hdr:
                            if inside(q, lo, hi, WIRE_R):
                                bad[f"s2 {ld.ref}.{ld.pin} in header"] = bad.get(f"s2 {ld.ref}.{ld.pin} in header", 0) + 1
                    near_hole = sec == 1 and any(math.hypot(q[0] - hx, q[1] - hy) < 0.3 for hx, hy in HOLES.values())
                    if PZ0 - WIRE_R < q[2] < PZ1 + WIRE_R and board.contains(Point(q[0], q[1])) and not near_hole:
                        bad[f"s{sec} {ld.ref}.{ld.pin} in board"] = bad.get(f"s{sec} {ld.ref}.{ld.pin} in board", 0) + 1
            keys = list(curves)
            for a in range(len(keys)):
                for b in range(a + 1, len(keys)):
                    d = np.min(np.linalg.norm(curves[keys[a]][:, None, :] - curves[keys[b]][None, :, :], axis=2))
                    if d < 2 * WIRE_R:
                        k = f"s{sec} {keys[a]} touches {keys[b]} t={t:.2f} d={d:.2f}"
                        bad[k] = bad.get(k, 0) + 1
    print("clearance check:", "OK" if not bad else bad)


if __name__ == "__main__":
    main()
