from __future__ import annotations

import math
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pyvista as pv
from imageio.v2 import imwrite
from shapely.geometry import Point
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
WIRED = os.path.abspath(os.path.join(HERE, "..", "..", "wired-options-video"))
sys.path.insert(0, WIRED)

import render as R

P = R.P
OUT_MP4 = os.path.join(HERE, "..", "pogo-clip-down.mp4")
OUT_KEY = os.path.join(HERE, "..", "keyframes")
W, H, FPS = 1920, 1080, 30
TOTAL = 12.5

LUG_T, LUG_H, LUG_L = 0.3, 1.5, R.CL.LUG
LUG_PITCH = 6.9
POGO_FREE, POGO_BODY, FLANGE_D, FLANGE_T, BARREL_D, TIP_D = 5.0, 3.5, 2.0, 0.5, 1.5, 0.9
POGO_STROKE = POGO_FREE - POGO_BODY
POGO_BACK = R.CL.POGO_BACK
PAD_D = R.CL.POGO_PAD
FORCE_G = 75.0
AXIS = P.N20_H / 2
LUG_BOTTOM = AXIS - LUG_H / 2
COMPRESS = POGO_FREE - LUG_BOTTOM
CAP_Y = P.V05_DRIVE_MOTOR_FACE_Y - R.LEN
PZ0, PZ1 = R.PZ0, R.PZ1
XR = P.V05_X_REAR
M3_GAP = P.V05_PTO_Z - LUG_H / 2 - PZ1 - POGO_FREE

T_IN, T_DROP0, T_LAND, T_CLIP0, T_CLIP1, T_OUT = 2.5, 3.5, 6.0, 6.6, 8.4, 10.0


def tol_x(min_comp: float) -> float:
    r = TIP_D / 2
    loss = COMPRESS - min_comp
    if loss >= r:
        return LUG_T / 2 + r
    return LUG_T / 2 + math.sqrt(r * r - (r - loss) ** 2)


def motor_parts() -> dict[str, tuple[pv.PolyData, str]]:
    parts = R.motor_local()
    parts.pop("tabs")
    lugs = [R.cuboid(w - LUG_T / 2, -LUG_L, LUG_BOTTOM, w + LUG_T / 2, 0.3, LUG_BOTTOM + LUG_H) for w in (LUG_PITCH / 2, -LUG_PITCH / 2)]
    parts["lugs"] = (pv.merge(lugs), "#d9b45a")
    parts["dot"] = (pv.Sphere(radius=0.55, center=(LUG_PITCH / 2, -0.05, 7.6)), "#e01e1e")
    return parts


def pogo(x: float, y: float, z0: float, comp: float) -> list[tuple[pv.PolyData, str]]:
    flange = pv.Cylinder(center=(x, y, z0 + FLANGE_T / 2), direction=(0, 0, 1), radius=FLANGE_D / 2, height=FLANGE_T, resolution=40)
    barrel = pv.Cylinder(center=(x, y, z0 + POGO_BODY / 2), direction=(0, 0, 1), radius=BARREL_D / 2, height=POGO_BODY, resolution=40)
    top = z0 + POGO_FREE - comp
    r = TIP_D / 2
    stem = pv.Cylinder(center=(x, y, (z0 + POGO_BODY - 0.6 + top - r) / 2), direction=(0, 0, 1), radius=r, height=top - r - (z0 + POGO_BODY - 0.6), resolution=32)
    dome = pv.Sphere(radius=r, center=(x, y, top - r), theta_resolution=32, phi_resolution=32)
    return [(pv.merge([flange, barrel]), "#e2b84a"), (pv.merge([stem, dome]), "#f3d27a")]


@dataclass
class Mot:
    ref: str
    place: np.ndarray

    def lug_xy(self, pin: int) -> tuple[float, float]:
        w = LUG_PITCH / 2 if pin == 1 else -LUG_PITCH / 2
        p = R.apply(self.place, (w, -POGO_BACK, 0))
        return float(p[0]), float(p[1])


def motors() -> list[Mot]:
    ax1 = R.skate.aux_motor_xs()[1]
    aux = R.trans(ax1, P.V05_AUX_Y, P.V05_PTO_Z - AXIS) @ R.rot_z(90)
    return [Mot("M1", R.trans(XR, CAP_Y, PZ1)), Mot("M2", R.trans(XR, -CAP_Y, PZ1) @ R.rot_z(180)), Mot("M3", aux)]


def main() -> None:
    os.makedirs(OUT_KEY, exist_ok=True)
    ms = motors()
    pl = pv.Plotter(off_screen=True, window_size=(W, H), lighting="three lights")
    pl.set_background("#eef1f5", top="#c9d3df")
    pl.enable_anti_aliasing("msaa", multi_samples=8)
    pl.enable_depth_peeling(6)
    dyn: list[tuple[pv.Actor, Callable[[float], np.ndarray], Callable[[float], float], Callable[[float], float]]] = []

    def add(mesh: pv.PolyData, color: str, anim: Callable[[float], np.ndarray] = lambda t: np.eye(4), vis: Callable[[float], float] = lambda t: 1.0,
            alpha: Callable[[float], float] = lambda t: 1.0, spec: float = 0.3) -> pv.Actor:
        a = pl.add_mesh(mesh, color=color, specular=spec, specular_power=25)
        dyn.append((a, anim, vis, alpha))
        return a

    pads = unary_union([Point(*m.lug_xy(p)).buffer(PAD_D / 2, 40) for m in ms for p in (1, 2)])
    add(R.extrude(R.outline().difference(pads), PZ0, PZ1), R.MASK, spec=0.1)
    for g in getattr(pads, "geoms", [pads]):
        add(R.extrude(g, PZ1 - 0.0, PZ1 + 0.04), R.GOLD, spec=0.5)
    marks = []
    for m in ms:
        x1, y1 = m.lug_xy(1)
        x2, y2 = m.lug_xy(2)
        d = np.array([x1 - x2, y1 - y2]) / math.hypot(x1 - x2, y1 - y2)
        marks += R.silk("+", float(x1 + d[0] * 2.4), float(y1 + d[1] * 2.4), 2.0, False)
        c = R.apply(m.place, (0, 6.0, 0))
        marks += R.silk(m.ref, float(c[0]), float(c[1]), 2.4, False)
    add(pv.merge(marks), "#f4f4f4", spec=0.0)

    def drop(t: float) -> float:
        if t < T_LAND:
            return COMPRESS + 22.0 * (1 - R.phase(t, T_DROP0, T_LAND))
        return COMPRESS * (1 - R.phase(t, T_CLIP0 + 0.6, T_CLIP1))

    def clip_dz(t: float) -> float:
        return COMPRESS + 26.0 * (1 - R.phase(t, T_CLIP0, T_CLIP0 + 0.6)) if t < T_CLIP0 + 0.6 else drop(t)

    ghost = lambda t: 0.25 if T_IN <= t < T_OUT else 1.0
    parts = motor_parts()
    clips = R.clips()
    m1 = ms[0]
    for key, (mesh, color) in parts.items():
        solid = key in ("lugs", "dot")
        add(mesh.transform(m1.place, inplace=False), color, lambda t: R.trans(0, 0, drop(t)), lambda t: 1.0 if t >= T_DROP0 - 0.3 else 0.0,
            (lambda t: 1.0) if solid else ghost)
        for m in ms[1:]:
            add(mesh.transform(m.place, inplace=False), color, vis=lambda t: 1.0 if t >= T_OUT else 0.0)
    add(clips["M1"], R.PRINTED, lambda t: R.trans(0, 0, clip_dz(t)), lambda t: 1.0 if t >= T_CLIP0 - 0.2 else 0.0, spec=0.2)
    for ref in ("M2", "M3"):
        add(clips[ref], R.PRINTED, vis=lambda t: 1.0 if t >= T_OUT else 0.0, spec=0.2)

    plungers: list[tuple[pv.PolyData, Mot, int]] = []
    for m in ms:
        for p in (1, 2):
            x, y = m.lug_xy(p)
            body, plunger = pogo(x, y, PZ1, 0.0)
            add(body[0], body[1], spec=0.6)
            mesh = plunger[0].copy()
            pl.add_mesh(mesh, color=plunger[1], specular=0.7, specular_power=30)
            plungers.append((mesh, m, p))

    def comp_at(m: Mot, t: float) -> float:
        if m.ref == "M1":
            return max(0.0, COMPRESS - drop(t)) if t >= T_DROP0 else 0.0
        if m.ref == "M2":
            return COMPRESS if t >= T_OUT else 0.0
        return 0.0

    gap_bar = R.cuboid(ms[2].lug_xy(1)[0] - 0.2, -LUG_PITCH / 2 - 0.2, PZ1 + POGO_FREE, ms[2].lug_xy(1)[0] + 0.2, LUG_PITCH / 2 + 0.2, P.V05_PTO_Z - LUG_H / 2)
    add(gap_bar, "#ff2b2b", vis=lambda t: 1.0 if t >= T_OUT + 0.6 else 0.0, spec=0.0)

    lx, ly = m1.lug_xy(1)
    cams = [
        (0.0, R.Cam((60, -150, 135), (-6, 0, 10), (0, 0, 1))),
        (T_IN, R.Cam((50, -150, 125), (-6, 0, 10), (0, 0, 1))),
        (T_DROP0, R.Cam((lx + 24, ly - 26, PZ1 + 13), (lx - 1.5, ly + 1.5, PZ1 + 4.0), (0, 0, 1))),
        (T_CLIP1 + 0.4, R.Cam((lx + 20, ly - 22, PZ1 + 10), (lx - 1.5, ly + 1.5, PZ1 + 4.0), (0, 0, 1))),
        (T_OUT, R.Cam((lx + 20, ly - 22, PZ1 + 10), (lx - 1.5, ly + 1.5, PZ1 + 4.0), (0, 0, 1))),
        (T_OUT + 0.9, R.Cam((60, -150, 120), (-4, 0, 12), (0, 0, 1))),
        (TOTAL, R.Cam((40, -155, 125), (-4, 0, 12), (0, 0, 1))),
    ]

    def cam_at(t: float) -> R.Cam:
        for (ta, ca), (tb, cb) in zip(cams, cams[1:]):  # noqa: RUF007
            if t <= tb:
                return R.lerp_cam(ca, cb, R.phase(t, ta, tb))
        return cams[-1][1]

    def boxed(name: str, s: str, pos: tuple[float, float], size: int, bg: str | None = None) -> None:
        a = pl.add_text(s, position=pos, font_size=size, color="#111418", name=name, font="arial")
        if bg is not None:
            tp = a.GetTextProperty()
            tp.SetBackgroundColor(*pv.Color(bg).float_rgb)
            tp.SetBackgroundOpacity(0.92)
            tp.SetFrame(True)
            tp.SetFrameColor(0.07, 0.08, 0.1)
            tp.SetFrameWidth(2)

    def captions(t: float) -> tuple[str, str]:
        if t < T_DROP0:
            board = f"board 111.6 x {2 * (P.V05_WALL_Y0 - P.V05_PCB_CLR):.1f} mm, M1 / M2 caps {2 * CAP_Y:.1f} mm apart"
            return "Pogo lug contacts: clip the motor down, no solder", f"BAT WIRELESS BWCD-L5.0W2.0H2.5 (LCSC C2826549), one under each lug; {board}"
        if t < T_CLIP0:
            return "M1 lowers: the lugs land on the pogo tips", f"Lug bottom = axis - {LUG_H / 2:.2f} = PCB + {LUG_BOTTOM:.2f} mm; pogo free length {POGO_FREE:.1f} mm"
        if t < T_OUT:
            return "The clip pushes the motor home", (f"Compression {COMPRESS:.2f} mm of about {POGO_STROKE:.1f} mm stroke; ~{FORCE_G:.0f} g per pin = "
                                                       f"{2 * FORCE_G * 9.81 / 1000:.1f} N lifting each motor tail")
        return "Pad positions fix polarity", "Motor must go in with the + lug (red dot) on the marked side"

    preview = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
    enc = None if preview else subprocess.Popen([R.FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                                 "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                                                 OUT_MP4], stdin=subprocess.PIPE)
    keys = {1.5: "1-board-pogos", 6.2: "2-lugs-land", 9.2: "3-clipped-compressed", 12.0: "4-polarity-overview"}
    key_frames = {round(k * FPS): v for k, v in keys.items()}
    frames = [round(x * FPS) for x in preview] if preview else list(range(int(TOTAL * FPS)))
    names = ["n1", "n2", "n3", "n4", "m3", "lab"]
    for f in frames:
        t = f / FPS
        for a, anim, vis, alpha in dyn:
            on = vis(t) > 0.5
            a.SetVisibility(on)
            if on:
                a.user_matrix = anim(t)
                a.GetProperty().SetOpacity(alpha(t))
        for mesh, m, p in plungers:
            x, y = m.lug_xy(p)
            mesh.shallow_copy(pogo(x, y, PZ1, comp_at(m, t))[1][0])
        c = cam_at(t)
        pl.camera.position, pl.camera.focal_point, pl.camera.up = c.pos, c.foc, c.up
        pl.camera.view_angle = c.angle
        pl.camera.clipping_range = (0.5, 2000.0)
        pl.render()
        for n in names:
            pl.remove_actor(n)
        head, sub = captions(t)
        boxed("head", head, (60, H - 110), 26)
        boxed("sub", f" {sub} ", (62, H - 160), 15, "#ffffff")
        boxed("foot", " Illustrative: lug size from the Pololu drawing, pogo from the BWCD datasheet drawing, 2.4 mm pads and pogo 1.1 mm behind the cap are estimates ",
              (30, 20), 10, "#ffffff")
        if T_IN <= t < T_OUT:
            boxed("n1", f" Compression now: {comp_at(m1, t):.2f} mm (target {COMPRESS:.2f}) ", (62, H - 230), 17, "#b8f0c4" if t >= T_CLIP1 else "#ffffff")
            boxed("n2", f" Lateral (across lug): +/-{tol_x(0.0):.2f} mm to keep contact, +/-{tol_x(0.5):.2f} mm to keep >= 0.5 mm compression ",
                  (62, H - 274), 15, "#ffffff")
            boxed("n3", f" Along lug: pogo {POGO_BACK:.1f} mm behind the cap; flange clears the cap by {POGO_BACK - FLANGE_D / 2:.1f} mm, tip is "
                        f"{LUG_L - POGO_BACK:.1f} mm from the lug end ", (62, H - 312), 15, "#ffffff")
        if t >= T_OUT:
            boxed("n4", f" M1 / M2 pogo pads: {R.CL.facts()['pogo_pad_gap']:.1f} mm copper to copper ", (62, H - 230), 15, "#b8f0c4")
            boxed("m3", f" M3 rides at PTO height: its lugs are {M3_GAP:.2f} mm above a 5 mm pogo tip - needs a taller contact (open) ", (62, H - 270), 15, "#ffb3b3")
        pl.render()
        img = pl.screenshot(return_img=True)
        if enc is None or enc.stdin is None:
            imwrite(f"/tmp/pogo-preview-{t:05.1f}.png", img[:, :, :3])
            continue
        enc.stdin.write(np.ascontiguousarray(img[:, :, :3]).tobytes())
        if f in key_frames:
            imwrite(os.path.join(OUT_KEY, key_frames[f] + ".png"), img[:, :, :3])
    if enc is not None and enc.stdin is not None:
        enc.stdin.close()
        enc.wait()
    pl.close()


def report() -> None:
    print(f"lug bottom above PCB {LUG_BOTTOM:.2f}, compression {COMPRESS:.2f} of ~{POGO_STROKE:.1f} stroke")
    print(f"x tolerance: contact +/-{tol_x(0.0):.2f}, >=0.5 mm comp +/-{tol_x(0.5):.2f}; along lug -{POGO_BACK - FLANGE_D / 2:.2f} (flange vs cap) / +{LUG_L - POGO_BACK:.2f}")
    print(f"tail lift force {2 * FORCE_G * 9.81 / 1000:.2f} N per motor; M3 gap to pogo tip {M3_GAP:.2f}")


if __name__ == "__main__":
    if os.environ.get("REPORT"):
        report()
    else:
        main()
