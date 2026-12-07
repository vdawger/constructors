import math
from dataclasses import dataclass
from typing import List, Tuple

import params as P

Pt = Tuple[float, float]


def add(a: Pt, b: Pt) -> Pt:
    return (a[0] + b[0], a[1] + b[1])


def sub(a: Pt, b: Pt) -> Pt:
    return (a[0] - b[0], a[1] - b[1])


def norm(a: Pt) -> float:
    return math.hypot(a[0], a[1])


def ang(a: Pt) -> float:
    return math.atan2(a[1], a[0])


def polar(c: Pt, r: float, a: float) -> Pt:
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


def rot_about(p: Pt, c: Pt, a: float) -> Pt:
    dx, dz = p[0] - c[0], p[1] - c[1]
    ca, sa = math.cos(a), math.sin(a)
    return (c[0] + ca * dx - sa * dz, c[1] + sa * dx + ca * dz)


def circle_hit(c0: Pt, r0: float, c1: Pt, r1: float, near: Pt) -> Pt:
    d = norm(sub(c1, c0))
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - a * a, 0.0))
    ux, uz = (c1[0] - c0[0]) / d, (c1[1] - c0[1]) / d
    mx, mz = c0[0] + a * ux, c0[1] + a * uz
    s1 = (mx - h * uz, mz + h * ux)
    s2 = (mx + h * uz, mz - h * ux)
    return s1 if norm(sub(s1, near)) < norm(sub(s2, near)) else s2


def slider_x(b: Pt, link: float, zc: float, behind: bool) -> float:
    dz = b[1] - zc
    dx = math.sqrt(link * link - dz * dz)
    return b[0] - dx if behind else b[0] + dx


@dataclass
class LoaderPose:
    alpha: float
    phi: float
    p: Pt
    q: Pt
    horn: Pt
    carriage_x: float


ARM_R = norm(sub(P.LOADER_P_DOWN, P.LOADER_O1))
ALPHA_DOWN = ang(sub(P.LOADER_P_DOWN, P.LOADER_O1))
ALPHA_UP = math.radians(P.LOADER_ALPHA_UP_DEG)
PQ_L = norm(sub(P.LOADER_Q_DOWN, P.LOADER_P_DOWN))
LEVEL_L = norm(sub(P.LOADER_Q_DOWN, P.LOADER_O2))
PQ_ANG0 = ang(sub(P.LOADER_Q_DOWN, P.LOADER_P_DOWN))
HORN_OFF = math.radians(P.LOADER_HORN_DEG)


def loader_pose(t: float) -> LoaderPose:
    a = ALPHA_DOWN + (ALPHA_UP - ALPHA_DOWN) * t
    q = P.LOADER_Q_DOWN
    steps = max(1, int(abs(t) * 80))
    for i in range(1, steps + 1):
        ai = ALPHA_DOWN + (a - ALPHA_DOWN) * i / steps
        pi = polar(P.LOADER_O1, ARM_R, ai)
        q = circle_hit(pi, PQ_L, P.LOADER_O2, LEVEL_L, q)
    p = polar(P.LOADER_O1, ARM_R, a)
    phi = ang(sub(q, p)) - PQ_ANG0
    horn = polar(P.LOADER_O1, P.LOADER_HORN_R, a + HORN_OFF)
    cx = slider_x(horn, P.LOADER_LINK_L, P.ACT_PIN_Z, True)
    return LoaderPose(a, phi, p, q, horn, cx)


@dataclass
class DumpPose:
    beta: float
    b: Pt
    carriage_x: float


def bed_point(u: float, v: float, beta: float) -> Pt:
    h = P.DUMP_H
    return rot_about((h[0] + u, h[1] + v), h, beta)


def dump_pose(t: float) -> DumpPose:
    beta = math.radians(P.DUMP_BETA_UP_DEG) * t
    b = bed_point(P.DUMP_B_ALONG, -P.DUMP_B_BELOW, beta)
    cx = slider_x(b, P.DUMP_LINK_L, P.ACT_PIN_Z, True)
    return DumpPose(beta, b, cx)


def sweep(fn, n: int = 101) -> List:
    return [fn(i / (n - 1)) for i in range(n)]
