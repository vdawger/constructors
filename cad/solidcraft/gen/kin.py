import math
from dataclasses import dataclass

import linkage as L
import params as P

Pt = L.Pt
ZP = P.V05_ACT_PIN_Z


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
    return slide_efficiency(peg_pressure(t))


def slide_efficiency(pressure: float) -> float:
    a = abs(pressure)
    mu = P.V05_SLIDE_MU
    return math.cos(a) / (math.cos(a) + mu * math.sin(a) + mu * (math.sin(a) + mu * math.cos(a)))


HINGE = P.V05_DUMP_HINGE


def nose_pressure(t: float) -> float:
    return math.radians(P.V05_DUMP_LEAN_DEG - P.DUMP_BETA_UP_DEG * t)


def nose_x(t: float) -> float:
    return HINGE[0] + P.V05_DUMP_NOSE_UP * math.tan(nose_pressure(t))


def nose_undercut() -> float:
    return abs(nose_x(1.0) - HINGE[0])


def nose_lever(t: float) -> float:
    return P.V05_DUMP_NOSE_UP / math.cos(nose_pressure(t)) ** 2


def nose_efficiency(t: float) -> float:
    return slide_efficiency(nose_pressure(t))


def dump_carriage_x(t: float) -> float:
    return P.V05_DUMP_RAISED_X + nose_x(t) - nose_x(1.0)


def bed_angle(carriage_x: float) -> float:
    if carriage_x >= dump_carriage_x(0.0):
        return 0.0
    nose = carriage_x - P.V05_DUMP_RAISED_X + nose_x(1.0) - HINGE[0]
    return math.radians(P.V05_DUMP_LEAN_DEG) - math.atan(nose / P.V05_DUMP_NOSE_UP)


COMBO_X0 = dump_carriage_x(0.0) + P.V05_COMBO_DWELL
COMBO_HALF = math.radians(P.V05_COMBO_LEG_HALF_DEG)
COMBO_O = (COMBO_X0 + P.V05_COMBO_PIVOT_UP * math.tan(COMBO_HALF), P.V05_COMBO_PEG_Z + P.V05_COMBO_PIVOT_UP)
COMBO_X1 = 2 * COMBO_O[0] - COMBO_X0
SCOOP_UP = 2 * COMBO_HALF


def scoop_lip() -> Pt:
    return L.rot_about(P.V05_COMBO_POUR, COMBO_O, -SCOOP_UP)


def scoop_foot() -> Pt:
    x, z = scoop_lip()
    return (x + (z - P.V05_COMBO_SCOOP_Z0) * math.tan(math.radians(P.V05_COMBO_SCOOP_LEAN_DEG)), P.V05_COMBO_SCOOP_Z0)


def scoop_angle(carriage_x: float) -> float:
    if carriage_x <= COMBO_X0:
        return 0.0
    return min(SCOOP_UP, COMBO_HALF + math.atan((carriage_x - COMBO_O[0]) / P.V05_COMBO_PIVOT_UP))


def scoop_carriage_x(t: float) -> float:
    return COMBO_O[0] + P.V05_COMBO_PIVOT_UP * math.tan(scoop_pressure(t))


def scoop_pressure(t: float) -> float:
    return SCOOP_UP * t - COMBO_HALF


def scoop_efficiency(t: float) -> float:
    return slide_efficiency(scoop_pressure(t))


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
