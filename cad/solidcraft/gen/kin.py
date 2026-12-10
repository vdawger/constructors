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
    crank: float
    c: Pt
    d: Pt


O1, O2 = P.V05_LOADER_O1, P.V05_LOADER_O2
P0, Q0 = P.LOADER_P_DOWN, P.V05_LOADER_Q_DOWN
ARM_R = L.norm(L.sub(P0, O1))
ALPHA_DOWN = L.ang(L.sub(P0, O1))
TRAVEL = math.radians(P.V05_LOADER_TRAVEL_DEG)
ALPHA_UP = ALPHA_DOWN + TRAVEL
PQ_L = L.norm(L.sub(Q0, P0))
LEVEL_L = L.norm(L.sub(Q0, O2))
PQ_ANG0 = L.ang(L.sub(Q0, P0))
OC = P.LOADER_O1
CRANK_DOWN = L.ang(L.sub(P.LOADER_P_DOWN, OC))
CRANK_OFF = math.radians(P.V05_LOADER_CRANK_DEG)
LEVER_OFF = math.radians(P.V05_LOADER_LEVER_DEG)
C0 = L.polar(OC, P.V05_LOADER_CRANK_R, CRANK_DOWN + CRANK_OFF)
D0 = L.polar(O1, P.V05_LOADER_LEVER_R, ALPHA_DOWN + LEVER_OFF)
COUPLER_L = L.norm(L.sub(D0, C0))


def loader_pose(t: float) -> LoaderPose:
    a = ALPHA_DOWN + TRAVEL * t
    q, c = Q0, C0
    steps = max(1, int(abs(t) * 120))
    for i in range(1, steps + 1):
        ai = ALPHA_DOWN + (a - ALPHA_DOWN) * i / steps
        q = L.circle_hit(L.polar(O1, ARM_R, ai), PQ_L, O2, LEVEL_L, q)
        c = L.circle_hit(L.polar(O1, P.V05_LOADER_LEVER_R, ai + LEVER_OFF), COUPLER_L, OC, P.V05_LOADER_CRANK_R, c)
    p = L.polar(O1, ARM_R, a)
    d = L.polar(O1, P.V05_LOADER_LEVER_R, a + LEVER_OFF)
    crank = L.ang(L.sub(c, OC)) - CRANK_OFF
    horn = L.polar(OC, P.V05_LOADER_HORN_R, crank + HORN_OFF)
    cx = L.slider_x(horn, P.V05_LOADER_LINK_L, ZP, P.V05_LOADER_LINK_BEHIND)
    return LoaderPose(a, L.ang(L.sub(q, p)) - PQ_ANG0, p, q, horn, cx, crank, c, d)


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


def fold_deg(u: Pt, v: Pt) -> float:
    a = abs(math.degrees(L.ang(u) - L.ang(v))) % 180.0
    return min(a, 180.0 - a)


def loader_transmission_deg(n: int = 100) -> float:
    worst = 180.0
    for i in range(n + 1):
        k = loader_pose(i / n)
        cd = L.sub(k.d, k.c)
        worst = min(worst, fold_deg(cd, L.sub(k.d, O1)), fold_deg(cd, L.sub(k.c, OC)))
    return worst
