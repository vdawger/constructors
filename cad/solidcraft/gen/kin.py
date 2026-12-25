import math
from dataclasses import dataclass

import linkage as L
import params as P

Pt = L.Pt
ZP = P.V05_ACT_PIN_Z
DUMP_H = (P.DUMP_H[0], P.DUMP_H[1] + P.V05_DZ + P.V05_DUMP_LIFT)


@dataclass
class LoaderPose:
    alpha: float
    phi: float
    p: Pt
    q: Pt
    carriage_x: float


O1, O2 = P.V05_LOADER_O1, P.V05_LOADER_O2
P0, Q0 = P.V05_LOADER_P_DOWN, P.V05_LOADER_Q_DOWN
ARM_R = L.norm(L.sub(P0, O1))
ALPHA_DOWN = L.ang(L.sub(P0, O1))
PEG_Z = P.V05_LOADER_PEG_Z
LEG_DOWN, LEG_UP = (L.ang((x - O1[0], PEG_Z - O1[1])) for x in P.V05_LOADER_PEG_X)
TRAVEL = LEG_UP - LEG_DOWN
ALPHA_UP = ALPHA_DOWN + TRAVEL
PQ_L = L.norm(L.sub(Q0, P0))
LEVEL_L = L.norm(L.sub(Q0, O2))
PQ_ANG0 = L.ang(L.sub(Q0, P0))


def loader_pose(t: float) -> LoaderPose:
    a = ALPHA_DOWN + TRAVEL * t
    q = Q0
    steps = max(1, int(abs(t) * 120))
    for i in range(1, steps + 1):
        ai = ALPHA_DOWN + (a - ALPHA_DOWN) * i / steps
        q = L.circle_hit(L.polar(O1, ARM_R, ai), PQ_L, O2, LEVEL_L, q)
    p = L.polar(O1, ARM_R, a)
    return LoaderPose(a, L.ang(L.sub(q, p)) - PQ_ANG0, p, q, O1[0] + (O1[1] - PEG_Z) * math.tan(peg_pressure(t)))


def peg_pressure(t: float) -> float:
    return LEG_DOWN + TRAVEL * t + math.pi / 2


def peg_radius(t: float) -> float:
    return (O1[1] - PEG_Z) / math.cos(peg_pressure(t))


def peg_efficiency(t: float) -> float:
    a = abs(peg_pressure(t))
    mu = P.V05_SLIDE_MU
    return math.cos(a) / (math.cos(a) + mu * math.sin(a) + mu * (math.sin(a) + mu * math.cos(a)))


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


def addon_rot() -> float:
    za, zb = P.V05_PTO_TEETH, P.V05_ADDON_GEAR_T
    pitch_a = 2 * math.pi / za
    delta = (-math.pi / 2) % pitch_a
    return 1.5 * math.pi + math.pi / zb - delta * za / zb


def fold_deg(u: Pt, v: Pt) -> float:
    a = abs(math.degrees(L.ang(u) - L.ang(v))) % 180.0
    return min(a, 180.0 - a)


def loader_transmission_deg(n: int = 100) -> float:
    worst = 180.0
    for i in range(n + 1):
        k = loader_pose(i / n)
        worst = min(worst, fold_deg(L.sub(k.p, k.q), L.sub(O2, k.q)))
    return worst
