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

OUT_MP4 = os.path.join(ROOT, "docs", "bom", "motor-options", "option-a-assembly.mp4")
OUT_KEY = os.path.join(ROOT, "docs", "bom", "motor-options", "option-a-keyframes")
FFMPEG = "/opt/homebrew/bin/ffmpeg"
W, H, FPS = 1920, 1080, 30

OUTBOARD = 2.0
TAB_PITCH = 6.8
TAB_W, TAB_T, TAB_STUB = 1.0, 0.3, 1.2
TAB_BELOW = 1.2
SLOT_W, SLOT_L = 1.5, 0.8
PAD_W, PAD_L = 2.4, 1.6
PZ0, PZ1 = P.V05_PCB_Z0, P.V05_PCB_Z1
LEN = P.N20_GB + P.N20_CAN

MASK = "#1e7a3c"
GOLD = "#d4a843"
TIN = "#c9ccd1"
CAN = "#b9bec6"
CAP = "#202020"
BRASS = "#c9a227"
GEARS = "#6d737c"
HILITE = "#ffd400"
GHOST = "#c0392b"

DRIVER = {
    ("M1", 1): "U2 DRV8833 AOUT1 (pin 2) / MOT_L_A",
    ("M1", 2): "U2 DRV8833 AOUT2 (pin 4) / MOT_L_B",
    ("M2", 1): "U2 DRV8833 BOUT1 (pin 7) / MOT_R_A",
    ("M2", 2): "U2 DRV8833 BOUT2 (pin 5) / MOT_R_B",
    ("M3", 1): "U3 DRV8833 AOUT1 (pin 2) / MOT_AUX_A",
    ("M3", 2): "U3 DRV8833 AOUT2 (pin 4) / MOT_AUX_B",
}
FOOTER = "Illustrative: board, clips and motor positions from cad/solidcraft (skateboard v0.5); drive motors drawn 2 mm outboard and tabs formed down (assumed)"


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


def rrect(cx: float, cy: float, sx: float, sy: float) -> Polygon:
    r = min(sx, sy) / 2 * 0.95
    return box(cx - sx / 2 + r, cy - sy / 2 + r, cx + sx / 2 - r, cy + sy / 2 - r).buffer(r, 8)


def can_profile() -> Polygon:
    return Point(0, 5).buffer(6.0, 48).intersection(box(-6, 0, 6, 10))


def along_u(poly: Polygon, u0: float, u1: float) -> pv.PolyData:
    return extrude(poly, -u1, -u0).rotate_x(90, point=(0, 0, 0))


def motor_local(gap: float) -> dict[str, tuple[pv.PolyData, str]]:
    body = pv.merge([along_u(can_profile(), 1.0, P.N20_CAN)])
    cap = along_u(can_profile().buffer(-0.35), 0.0, 1.05)
    plates = pv.merge([cuboid(-6, u, 0, 6, u + 0.8, 10) for u in (P.N20_CAN, P.N20_CAN + 4.2, LEN - 0.8)])
    gears = pv.merge([cuboid(-4.6, P.N20_CAN + 0.8, 1.2, 4.6, LEN - 0.8, 8.8)])
    shaft = pv.Cylinder(center=(0, LEN + P.N20_SHAFT / 2, 5), direction=(0, 1, 0), radius=1.5, height=P.N20_SHAFT, resolution=32)
    bush = pv.Cylinder(center=(0, LEN + 0.4, 5), direction=(0, 1, 0), radius=2.2, height=0.8, resolution=32)
    bottom = -(gap + (PZ1 - PZ0) + TAB_BELOW)
    tabs = []
    for w in (TAB_PITCH / 2, -TAB_PITCH / 2):
        tabs.append(cuboid(w - TAB_W / 2, -TAB_STUB, 5 - TAB_T / 2, w + TAB_W / 2, 0.3, 5 + TAB_T / 2))
        tabs.append(cuboid(w - TAB_W / 2, -TAB_STUB, bottom, w + TAB_W / 2, -TAB_STUB + TAB_T, 5 + TAB_T / 2))
    return {"can": (body, CAN), "cap": (cap, CAP), "plates": (plates, BRASS), "gears": (pv.merge([gears, shaft]), GEARS),
            "bush": (bush, BRASS), "tabs": (pv.merge(tabs), TIN)}


@dataclass
class Motor:
    ref: str
    place: np.ndarray
    gap: float
    ghost: bool = False

    def leg(self, pin: int) -> tuple[float, float]:
        w = TAB_PITCH / 2 if pin == 1 else -TAB_PITCH / 2
        p = apply(self.place, (w, -TAB_STUB + TAB_T / 2, 0))
        return float(p[0]), float(p[1])

    def slot_axis_x(self) -> bool:
        return abs(self.place[0, 0]) > 0.5


def motors() -> list[Motor]:
    tail = P.V05_DRIVE_MOTOR_FACE_Y - LEN + OUTBOARD
    xr, xf = P.V05_X_REAR, P.V05_X_FRONT
    ax1 = skate.aux_motor_xs()[1]
    aux = trans(ax1, P.V05_AUX_Y, P.V05_PTO_Z - 5.0) @ rot_z(90)
    gap = P.V05_PTO_Z - 5.0 - PZ1
    return [Motor("M1", trans(xr, tail, PZ1), 0.0), Motor("M2", trans(xr, -tail, PZ1) @ rot_z(180), 0.0), Motor("M3", aux, gap),
            Motor("M4", trans(xf, tail, PZ1), 0.0, True), Motor("M5", trans(xf, -tail, PZ1) @ rot_z(180), 0.0, True)]


def slot_rect(m: Motor, pin: int, sw: float, sl: float) -> Polygon:
    x, y = m.leg(pin)
    return rrect(x, y, sw, sl) if m.slot_axis_x() else rrect(x, y, sl, sw)


def board(ms: list[Motor]) -> dict[str, tuple[pv.PolyData, str]]:
    f = skate.pcb()
    outline = unary_union([box(*r) for r in f.add_rects])
    holes = [box(*r) for r in f.cut_rects] + [Point(x, y).buffer(d / 2, 24) for x, y, d in f.holes]
    slots = [slot_rect(m, p, SLOT_W, SLOT_L) for m in ms for p in (1, 2)]
    pads = unary_union([slot_rect(m, p, PAD_W, PAD_L) for m in ms for p in (1, 2)]).difference(unary_union(slots))
    pcb = outline.difference(unary_union(holes + slots))
    out = {"pcb": (extrude(pcb, PZ0, PZ1), MASK)}
    padm = [extrude(g, PZ1, PZ1 + 0.04) for g in getattr(pads, "geoms", [pads])]
    padm += [extrude(g, PZ0 - 0.04, PZ0) for g in getattr(pads, "geoms", [pads])]
    out["pads"] = (pv.merge(padm), GOLD)
    silk = []
    for m in ms:
        off = apply(m.place, (0, 4.5, 0))
        t = pv.Text3D(m.ref, depth=0.03, height=2.6, center=(float(off[0]), float(off[1]), PZ1 + 0.05))
        silk.append(t)
        tb = pv.Text3D(m.ref, depth=0.03, height=2.6, center=(0, 0, 0)).rotate_x(180)
        silk.append(tb.translate((float(off[0]), float(off[1]), PZ0 - 0.06), inplace=False))
    out["silk"] = (pv.merge(silk), "#f4f4f4")
    return out


def clips() -> dict[str, pv.PolyData]:
    out: dict[str, pv.PolyData] = {}
    lw, top = P.V05_CLIP_LEG, P.V05_MOTOR_AXIS_Z + 5.0 + P.V05_CLIP_TOP
    xr = P.V05_X_REAR
    for ref, side in (("M1", 1), ("M2", -1)):
        y0, y1 = P.V05_MOTOR_CLIP_Y[side]
        parts = [cuboid(xr - 6.05 - lw, y0, PZ1, xr - 6.05, y1, top), cuboid(xr + 6.05, y0, PZ1, xr + 6.05 + lw, y1, top),
                 cuboid(xr - 6.05 - lw, y0, P.V05_MOTOR_AXIS_Z + 5.05, xr + 6.05 + lw, y1, top)]
        out[ref] = pv.merge(parts)
    cx0, cx1 = P.V05_AUX_CRADLE_X
    ay, pz = P.V05_AUX_Y, P.V05_PTO_Z
    out["M3"] = pv.merge([cuboid(cx0, ay - 6.05 - lw, PZ1, cx1, ay + 6.05 + lw, pz - 5.05),
                          cuboid(cx0, ay + 6.05, pz - 5.05, cx1, ay + 6.05 + lw, pz + 4.0),
                          cuboid(cx0, ay - 6.05 - lw, pz - 5.05, cx1, ay - 6.05, pz + 4.0)])
    return out


def ease(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def phase(t: float, a: float, b: float) -> float:
    return ease((t - a) / (b - a))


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
    base_alpha: float = 1.0


def main() -> None:
    os.makedirs(OUT_KEY, exist_ok=True)
    ms = motors()
    by = {m.ref: m for m in ms}
    pl = pv.Plotter(off_screen=True, window_size=(W, H), lighting="three lights")
    pl.set_background("#eef1f5", top="#c9d3df")
    pl.enable_anti_aliasing("msaa", multi_samples=8)
    pl.enable_depth_peeling(8)
    acts: list[Act] = []
    still: Callable[[float], np.ndarray] = lambda t: np.eye(4)

    def add(mesh: pv.PolyData, color: str, anim: Callable[[float], np.ndarray] = still, alpha: Callable[[float], float] = lambda t: 1.0,
            opacity: float = 1.0, spec: float = 0.3) -> Act:
        a = pl.add_mesh(mesh, color=color, smooth_shading=False, specular=spec, specular_power=20, opacity=opacity)
        act = Act(a, anim, alpha, opacity)
        acts.append(act)
        return act

    for mesh, color in board(ms).values():
        add(mesh, color, spec=0.15)

    def drop(t0: float, t1: float, h: float) -> Callable[[float], np.ndarray]:
        return lambda t: trans(0, 0, h * (1 - phase(t, t0, t1)))

    hide_until: Callable[[float], Callable[[float], float]] = lambda t0: (lambda t: 0.0 if t < t0 else 1.0)
    timing = {"M1": (4.6, 7.2, 7.4, 8.4), "M2": (9.6, 10.9, 10.9, 11.7), "M3": (12.6, 13.9, 11.8, 12.6)}
    cl = clips()
    for m in ms:
        parts = motor_local(m.gap)
        if m.ghost:
            body = pv.merge([parts["can"][0], parts["cap"][0], cuboid(-6, P.N20_CAN, 0, 6, LEN, 10)])
            add(body.transform(m.place, inplace=False), GHOST, alpha=lambda t: 0.22 * phase(t, 14.2, 15.2), opacity=0.22, spec=0.0)
            continue
        a0, a1, c0, c1 = timing[m.ref]
        for mesh, color in parts.values():
            add(mesh.transform(m.place, inplace=False), color, drop(a0, a1, 26.0), hide_until(a0 - 0.6))
        add(cl[m.ref], PRINTED, drop(c0, c1, 30.0), hide_until(c0 - 0.3), spec=0.2)

    joints: list[tuple[str, int, np.ndarray]] = []
    fil = []
    for ref in ("M1", "M2", "M3"):
        m = by[ref]
        for pin in (1, 2):
            x, y = m.leg(pin)
            joints.append((ref, pin, np.array([x, y, PZ0 - 0.9])))
            fil.append((x, y))
    solder_t0, solder_dt = 19.4, 1.75
    for i, (x, y) in enumerate(fil):
        t_on = solder_t0 + i * solder_dt + 0.35
        cone = pv.Cone(center=(x, y, PZ0 - 0.45), direction=(0, 0, -1), height=0.9, radius=1.15, resolution=32)
        add(cone, "#e9ecef", alpha=lambda t, a=t_on: phase(t, a, a + 0.25), spec=0.9)
        ring = pv.Disc(center=(x, y, PZ0 - 0.08), inner=1.7, outer=2.3, normal=(0, 0, -1), c_res=48)
        a = solder_t0 + i * solder_dt

        def ring_alpha(t: float, a: float = a) -> float:
            return 0.0 if t < a or t > a + solder_dt else math.sin(math.pi * (t - a) / solder_dt) ** 0.5

        add(ring, HILITE, alpha=ring_alpha, spec=0.0)

    pmid = (PZ0 + PZ1) / 2
    flip0, flip1 = 15.6, 18.0

    back0, back1 = 30.3, 32.0

    def g_at(t: float) -> np.ndarray:
        return rot_x_about(180.0 * (phase(t, flip0, flip1) - phase(t, back0, back1)), pmid)

    xr = P.V05_X_REAR
    m1_tail = by["M1"].leg(1)
    cams: list[tuple[float, Cam]] = [
        (0.0, Cam((0, -1, 260), (0, 0, 9), (0, 1, 0), 30)),
        (3.4, Cam((0, -1, 240), (0, 0, 9), (0, 1, 0), 30)),
        (4.4, Cam((xr + 38, m1_tail[1] - 48, 52), (xr + 2, m1_tail[1] + 3, 17), (0, 0, 1), 30)),
        (8.2, Cam((xr + 32, m1_tail[1] - 42, 46), (xr + 2, m1_tail[1] + 4, 17), (0, 0, 1), 30)),
        (9.3, Cam((70, -150, 125), (-6, 0, 10), (0, 0, 1), 30)),
        (15.2, Cam((80, -150, 115), (-6, 0, 10), (0, 0, 1), 30)),
        (15.6, Cam((60, -160, 120), (-6, 0, 10), (0, 0, 1), 30)),
        (18.3, Cam((30, -95, 150), (-6, 0, 8), (0, 0, 1), 30)),
        (19.2, Cam((xr + 14, -38, 72), (xr + 14, 0, 10), (0, 1, 0), 30)),
        (26.2, Cam((xr + 14, -38, 72), (xr + 14, 0, 10), (0, 1, 0), 30)),
        (26.9, Cam((44, -38, 72), (44, 0, 10), (0, 1, 0), 30)),
        (30.2, Cam((44, -38, 72), (44, 0, 10), (0, 1, 0), 30)),
        (32.0, Cam((70, -150, 125), (-6, 0, 10), (0, 0, 1), 30)),
        (35.0, Cam((-60, -155, 120), (-6, 0, 10), (0, 0, 1), 30)),
    ]

    def cam_at(t: float) -> Cam:
        for (ta, ca), (tb, cb) in zip(cams, cams[1:]):  # noqa: RUF007
            if t <= tb:
                return lerp_cam(ca, cb, phase(t, ta, tb))
        return cams[-1][1]

    def captions(t: float) -> tuple[str, str]:
        if t < 4.4:
            return "Motor option A: tab-through-slot N20", "Bare v0.5 vehicle PCB, 111.6 x 61.6 mm, 1.6 mm, 2-layer: 2 plated slots per motor"
        if t < 9.3:
            return "M1 (left drive) + printed clip", "The two end-cap tabs drop straight through the plated slots; the clip holds the motor to the board"
        if t < 11.8:
            return "M2 (right drive) + printed clip", "Same footprint, mirrored"
        if t < 14.2:
            return "M3 (aux / PTO) + printed cradle", "Cradle lifts M3 to PTO height; its tabs still reach the board"
        if t < 15.6:
            return "M4 / M5 (4WD front pads): DNP", "Shown ghosted; slots stay empty on 2WD"
        if t < 19.2:
            return "Underside", "6 tab tips protrude through the slots"
        if t < solder_t0 + 6 * solder_dt:
            return "Solder the 6 tab joints", "Each joint lands on one DRV8833 output (nets from pcb/gen.py)"
        if t < back0:
            return "6 joints done", "M1 + M2 on U2, M3 on U3 bridge A"
        return "6 joints per robot - no wires, no glue", "Motor option A: 3x Aslong N20 50:1 6 V, tabs soldered into plated slots"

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

    enc = None if preview else subprocess.Popen([FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT_MP4],
                           stdin=subprocess.PIPE)
    total = 35.0
    keys = {2.0: "1-bare-board-top", 6.6: "2-m1-tabs-into-slots", 14.9: "3-all-motors-clipped", 18.6: "4-underside-tab-tips",
            21.6: "5-solder-callout", 33.5: "6-end-card"}
    key_frames = {round(k * FPS): v for k, v in keys.items()}
    frames = [round(x * FPS) for x in preview] if preview else list(range(int(total * FPS)))
    for f in frames:
        t = f / FPS
        g = g_at(t)
        for a in acts:
            al = a.alpha(t)
            a.actor.SetVisibility(al > 0.01)
            a.actor.GetProperty().SetOpacity(min(a.base_alpha, al) if a.base_alpha < 1 else al)
            a.actor.user_matrix = g @ a.anim(t)
        c = cam_at(t)
        pl.camera.position, pl.camera.focal_point, pl.camera.up = c.pos, c.foc, c.up
        pl.camera.view_angle = c.angle
        pl.camera.clipping_range = (1.0, 2000.0)
        pl.render()
        head, sub = captions(t)
        big = t >= solder_t0 + 6 * solder_dt
        pl.add_text(head, position=(60, H - 110), font_size=26 if not big else 34, color="#111418", name="head", font="arial")
        boxed(pl.add_text(f" {sub} ", position=(62, H - 160), font_size=15, color="#2a3340", name="sub", font="arial"), "#ffffff")
        boxed(pl.add_text(f" {FOOTER} ", position=(30, 22), font_size=10, color="#2a3340", name="foot", font="arial"), "#ffffff")
        done = min(6, int((t - solder_t0) // solder_dt) + 1) if solder_t0 <= t < back0 else 0
        cur = done - 1 if t < solder_t0 + 6 * solder_dt else -1
        leader_pts = None
        for i in range(6):
            name = f"num{i}"
            if i >= done:
                pl.remove_actor(name)
                continue
            ref, pin, p = joints[i]
            sx, sy = screen(apply(g, p))
            ta = pl.add_text(str(i + 1), position=(sx - 34, sy + 6), font_size=13, color="#111418", name=name, font="arial")
            boxed(ta, HILITE if i == cur else "#ffffff")
            if i == cur:
                cx, cy = W * 0.56, H * 0.66
                ca = pl.add_text(f" Solder {i + 1} ", position=(cx, cy), font_size=22, color="#111418", name="callout", font="arial")
                boxed(ca, HILITE)
                cb = pl.add_text(f" {ref} tab {pin}  ->  {DRIVER[(ref, pin)]} ", position=(cx, cy - 52), font_size=15, color="#111418",
                                 name="callout2", font="arial")
                boxed(cb, "#ffffff")
                leader_pts = ((sx, sy), (cx - 4, cy + 4))
        if leader_pts is None:
            pl.remove_actor("callout")
            pl.remove_actor("callout2")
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
            imwrite(f"/tmp/optA-preview-{t:05.1f}.png", img[:, :, :3])
            continue
        enc.stdin.write(np.ascontiguousarray(img[:, :, :3]).tobytes())
        if f in key_frames:
            imwrite(os.path.join(OUT_KEY, key_frames[f] + ".png"), img[:, :, :3])
    if enc is not None and enc.stdin is not None:
        enc.stdin.close()
        enc.wait()
    pl.close()


if __name__ == "__main__":
    main()
