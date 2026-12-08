import math
from dataclasses import dataclass

import linkage as L
import params as P

Pt = L.Pt
ZP = P.V05_ACT_PIN_Z
HORN_OFF = math.radians(P.V05_LOADER_HORN_OFF_DEG)
DUMP_H = (P.DUMP_H[0], P.DUMP_H[1] + P.V05_DZ + P.V05_DUMP_LIFT)


@dataclass
class LoaderPose:
    alpha: float
    phi: float
    p: Pt
    q: Pt
    horn: Pt
    carriage_x: float


def loader_pose(t: float) -> LoaderPose:
    base = L.loader_pose(t)
    horn = L.polar(P.LOADER_O1, P.V05_LOADER_HORN_R, base.alpha + HORN_OFF)
    cx = L.slider_x(horn, P.V05_LOADER_LINK_L, ZP, True)
    return LoaderPose(base.alpha, base.phi, base.p, base.q, horn, cx)


@dataclass
class DumpPose:
    beta: float
    b: Pt
    carriage_x: float


def bed_point(u: float, v: float, beta: float) -> Pt:
    return L.rot_about((DUMP_H[0] + u, DUMP_H[1] + v), DUMP_H, beta)


def dump_pose(t: float) -> DumpPose:
    beta = math.radians(P.DUMP_BETA_UP_DEG) * t
    b = bed_point(P.DUMP_B_ALONG, -P.DUMP_B_BELOW, beta)
    return DumpPose(beta, b, L.slider_x(b, P.DUMP_LINK_L, ZP, True))


def aux_mesh_angle() -> float:
    return math.atan2(P.V05_PTO_Z - P.V05_MOTOR_AXIS_Z, -P.V05_AUX_Y)


def pto_rot() -> float:
    return aux_mesh_angle() + math.pi - math.pi / P.V05_PTO_TEETH


def addon_rot() -> float:
    za, zb = P.V05_PTO_TEETH, P.V05_ADDON_GEAR_T
    pitch_a = 2 * math.pi / za
    delta = (pto_rot() - math.pi / 2) % pitch_a
    return 1.5 * math.pi + math.pi / zb - delta * za / zb
