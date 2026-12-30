import math
import re
from dataclasses import asdict, dataclass
from typing import Callable, Dict, List, Optional, Tuple

import cartridge
import combo
import fork
import kin
import load05
import params as P
import skate

GRAV = 9.81
KGCM = 0.0980665
SHEAR = 0.6
WHEEL_R = P.V05_WHEEL_D / 2
N20_SHAFT_R = 1.5
N20_FLAT_E = 1.0
CROSS_B, CROSS_T, CROSS_ALPHA = 4.8, 1.8, 0.258
N20_MASS_G = 10.0
AAA_MASS_G = 11.5
PCB_G_MM3 = 1.85e-3
TPU_G_MM3 = 1.21e-3
THREAD_HOLD = 0.5
M4_ROOT_D = 3.14
LEWIS_Y = {10: 0.201, 12: 0.245, 13: 0.261, 14: 0.277, 15: 0.290, 16: 0.296, 17: 0.303, 18: 0.309, 19: 0.314, 20: 0.322,
           21: 0.328, 22: 0.331, 24: 0.337, 26: 0.346, 28: 0.353, 30: 0.359}


@dataclass(frozen=True)
class Material:
    name: str
    xy: float
    z: float
    comp: float
    e: float
    source: str


PLA = Material("PLA", 39.0, 25.0, 55.0, 2700.0, "Bambu PLA Basic TDS: XY 39 MPa, Z 35 MPa (Z taken lower, 25); compression assumed 55")
ABS = Material("ABS", 33.0, 18.0, 45.0, 2000.0, "orientation-split FDM ABS datasheets: XY about 33-45, Z about 18-30 MPa (low ends taken)")
TPU = Material("TPU 95A", 23.7, 15.0, 10.0, 9.2, "Ultimaker / Bambu TPU 95A TDS: 23.7 MPa at break, modulus 9.2-67 MPa (low end taken for stretch)")
BIRCH = Material("birch plywood 3 mm", 40.0, 2.0, 20.0, 8000.0, "birch plywood bending about 71 MPa at the proportional limit (taken 40); hole embedment assumed 20")
SCREW_STEEL = Material("stainless A2-70 screw", 450.0, 450.0, 450.0, 193000.0, "ISO 3506-1 A2-70: 0.2 % proof stress 450 MPa")
EPOXY_BOND_SHEAR = 4.0
PRINTED = (PLA, ABS)


@dataclass
class Check:
    part: str
    mode: str
    case: str
    material: str
    stress_mpa: float
    allowable_mpa: float
    sf: float
    need: float
    ok: bool
    required: bool
    note: str


def motor_out_nm(ratio: float, eff: float, volts: float) -> float:
    base = P.N20_STALL_KGCM_100 * KGCM / (P.DRIVE_RATIO * P.DRIVE_GB_EFF)
    return base * ratio * eff * volts / P.N20_V_NOM


def drive_stall_nm() -> float:
    return motor_out_nm(P.V05_DRIVE_RATIO, P.DRIVE_GB_EFF, P.V05_PACK_V)


def aux_stall_nm() -> float:
    """Aux motor shaft at stall: the same N20 50:1 and the same model as drive_stall_nm()."""
    return motor_out_nm(P.V05_AUX_RATIO, P.V05_MOTOR_GB_EFF, P.V05_PACK_V)


def body_mass_g(name: str, volume_mm3: float, group: Optional[str] = None) -> float:
    if name.startswith("n20_"):
        return N20_MASS_G
    if re.fullmatch(r"cell_\d+", name):
        return AAA_MASS_G
    if name == "pcb":
        return volume_mm3 * PCB_G_MM3
    if name.startswith(("wheel_rear_", "wheel_front_")):
        return volume_mm3 * TPU_G_MM3
    return volume_mm3 * load05.density_g_mm3(name, group or "")


def traction_side_n(mass_g: float) -> float:
    return P.V05_RUN_MU * mass_g / 1000 * GRAV / 2


def traction_drive_wheel_nm(mass_g: float) -> float:
    return P.V05_RUN_MU * mass_g / 1000 * GRAV * P.V05_DRIVE_WHEEL_LOAD_SHARE * WHEEL_R / 1000


def tooth_force(t_nm: float, teeth: int) -> float:
    return t_nm * 1000 / (P.G_MOD * teeth / 2)


def lewis(force_n: float, teeth: int, face: float) -> float:
    return force_n / (face * P.G_MOD * lewis_y(teeth))


def lewis_y(teeth: int) -> float:
    if teeth in LEWIS_Y:
        return LEWIS_Y[teeth]
    lo = max(k for k in LEWIS_Y if k < teeth)
    hi = min(k for k in LEWIS_Y if k > teeth)
    return LEWIS_Y[lo] + (LEWIS_Y[hi] - LEWIS_Y[lo]) * (teeth - lo) / (hi - lo)


def d_flat_bearing(t_nm: float, length: float) -> float:
    w = math.sqrt(N20_SHAFT_R ** 2 - N20_FLAT_E ** 2)
    f = t_nm * 1000 / (2 * w / 3)
    return 2 * f / (w * length)


def hex_bearing(t_nm: float, af: float, length: float) -> float:
    half = af / math.sqrt(3) / 2
    f = t_nm * 1000 / (6 * 2 * half / 3)
    return 2 * f / (half * length)


def tube_torsion(t_nm: float, d_out: float, d_in: float) -> float:
    return 16 * t_nm * 1000 * d_out / (math.pi * (d_out ** 4 - d_in ** 4))


def cross_torsion(t_nm: float) -> float:
    return 0.6 * t_nm * 1000 / (CROSS_ALPHA * CROSS_B * CROSS_T ** 2)


def round_bending(m_nmm: float, d: float, bore: float = 0.0) -> float:
    return 32 * m_nmm * d / (math.pi * (d ** 4 - bore ** 4))


def flat_bending(m_nmm: float, wide: float, thick: float) -> float:
    return 6 * m_nmm / (wide * thick ** 2)


def thread_shear(pull_n: float, d: float, length: float) -> float:
    """A screw that cuts its own thread in plastic, with THREAD_HOLD of the thread's cylinder taken as real contact."""
    return pull_n / (math.pi * d * length * THREAD_HOLD)


def wheel_rows(add: Callable[..., None], loads: Dict[str, float]) -> None:
    af, jd, tap = P.V05_HUB_AF, P.V05_HUB_JOURNAL_D, P.V05_HUB_TAP[0]
    d_len = P.V05_DRIVE_MOTOR_FACE_Y + P.N20_SHAFT - (P.V05_DRIVE_MOTOR_FACE_Y + P.V05_HUB_BOSS_RELIEF[1])
    boss = P.V05_WHEEL_BOSS_Y[1] - P.V05_WHEEL_BOSS_Y[0]
    for case, ta in loads.items():
        for m in PRINTED:
            req = m is PLA
            add("drive hub, round the motor shaft", "torsion, interlayer shear", case, m.name, tube_torsion(ta, jd, 2 * N20_SHAFT_R), SHEAR * m.z, req)
            add("drive hub, hex end round its screw", "torsion, interlayer shear", case, m.name, tube_torsion(ta, af, tap), SHEAR * m.z, req)
            add("drive hub", "D-shaft flat bearing, slipped on without glue", case, m.name, d_flat_bearing(ta, d_len), m.comp, req)
            add("LEGO-wheel hub end (printed cross)", "torsion, interlayer shear", case, m.name, cross_torsion(ta), SHEAR * m.z,
                False, "optional hub for LEGO wheels: under the running target and breaks at stall")
        add("wheel, printed TPU", "hex socket bearing", case, TPU.name, hex_bearing(ta, af, boss), TPU.comp, True)
        add("wheel, laser-cut birch discs", "hex socket embedment", case, BIRCH.name, hex_bearing(ta, af, 2 * P.PLY_T), BIRCH.comp, True)
    seat = P.V05_BODY_HALF_W + P.V05_CORNER_FLANGE_T
    mid = sum(P.V05_WHEEL_Y) / 2
    push = P.V05_WHEEL_PRESS_N
    said = f"{push:g} N on one wheel, up, down or along the track"
    free = push * (mid - seat)
    add("front axle screw, M4 plain shank", "bending at the post", "abuse", SCREW_STEEL.name, round_bending(free, P.V05_AXLE_SCREW_D), SCREW_STEEL.xy, True, said)
    thread_y = P.V05_HUB_END_Y + P.V05_FRONT_AXLE_PLAY + P.V05_AXLE_WASHER[1] - 20.0
    add("front axle screw, M4 thread inside the post", "bending", "abuse", SCREW_STEEL.name, round_bending(push * (mid - thread_y), M4_ROOT_D), SCREW_STEEL.xy, True, "as if the post gave no support")
    tip = P.V05_CORNER_SCREW[1] + P.V05_CORNER_FLANGE_R[1]
    lever = tip - P.V05_CORNER_SCREW[1]
    root = push * (mid - P.V05_BODY_HALF_W)
    side = P.V05_WHEEL_SIDE_N * WHEEL_R
    pull = max(root / lever, side / (P.V05_CORNER_SCREW[1] - P.AXLE_Z + P.V05_CORNER_FLANGE_R[0]))
    for m in PRINTED:
        req = m is PLA
        add("wheel bearing tube, at its flange", "bending across layers", "abuse", m.name, round_bending(root, P.V05_BEARING_D, jd + P.V05_BEARING_CLR), m.z, req, said)
        add("wheel bearing and axle post flange", "bending at the wall screws", "abuse", m.name, flat_bending(root, 2 * P.V05_CORNER_FLANGE_R[0] - 2 * P.V05_M3_CLEAR, P.V05_CORNER_FLANGE_T), m.xy, req, said)
        add("motor bridge and front beam", "wall screw threads pull out", "abuse", m.name, thread_shear(pull / 2, 3.0, P.V05_CORNER_SCREW_LEN - P.V05_CORNER_FLANGE_T - P.PLY_T), SHEAR * m.z, req,
            f"{pull:.0f} N on two M3 screws, prying over {lever:.1f} mm; {P.V05_WHEEL_SIDE_N:g} N sideways on the tread also covered")
        add("drive hub", "axle screw threads pull out", "abuse", m.name, thread_shear(P.V05_WHEEL_SIDE_N * WHEEL_R / (P.V05_AXLE_WASHER[0] / 2), P.V05_AXLE_SCREW_D, P.V05_AXLE_SCREW_LEN["rear"] - P.V05_AXLE_WASHER[1]), SHEAR * m.z, req,
            f"{P.V05_WHEEL_SIDE_N:g} N sideways on the tread, prying on the washer's edge")


def mount_rows(add: Callable[..., None]) -> None:
    push = P.V05_MOUNT_PUSH_N
    leg_w = P.V05_WALL_Y0 - P.V05_WALL_CLR - P.V05_BRIDGE_Y0
    leg_h = P.N20_H
    wall_w = P.V05_BRIDGE_CELL_WALL[1] - P.V05_BRIDGE_Y0
    cradle_l = P.V05_AUX_CRADLE_X[1] - P.V05_AUX_CRADLE_X[0]
    top = P.V05_PTO_Z + 4.0 - P.V05_PCB_Z1
    half = P.N20_W / 2 + P.V05_MOTOR_CLR + P.V05_AUX_CRADLE_WALL
    for m in PRINTED:
        req = m is PLA
        said = f"{push:g} N sideways at the free edge"
        add("motor bridge, leg beside the rear wall", "bending across layers", "abuse", m.name, flat_bending(push * leg_h, leg_w, P.V05_BRIDGE_LEG), m.z, req, said)
        add("motor bridge, leg beside the cells", "bending across layers", "abuse", m.name, flat_bending(push * (P.V05_MOTOR_AXIS_Z + P.N20_H / 2 - P.V05_BRIDGE_CELL_WALL[2]) / 2, wall_w, P.V05_BRIDGE_CELL_WALL[0]), m.z, req, said + "; its end is tied to the corner post, so half the height bends")
        add("add-on motor cradle wall", "bending across layers", "abuse", m.name, flat_bending(push * (P.N20_H - 1.0), cradle_l, P.V05_AUX_CRADLE_WALL), m.z, req, said)
        add("add-on motor cradle", "board screw threads pull out", "abuse", m.name, thread_shear(push * top / half / 2, 3.0, P.V05_AUX_SCREW_LEN - P.V05_PCB_T), SHEAR * m.z, req, said + ", tipping the cradle over its edge")


def track_rows(add: Callable[..., None], loads: Dict[str, float], mass_g: float) -> None:
    hooks = 2 * (P.V05_LINK_HOOK_Y[1] - P.V05_LINK_HOOK_Y[0])
    span = P.V05_LINK_ZONES[1] - P.V05_LINK_ZONES[0]
    wall = P.V05_LINK_HOOK_R - P.V05_LINK_BORE_R
    floor = P.V05_LINK_OUT - P.V05_LINK_BORE_R
    tooth = 2 * (P.V05_TRACK_PITCH / 2 - P.V05_LINK_PEG_R - P.V05_SPROCKET_GULLET_CLR)
    reach = skate.link_corner_reach()
    corner = reach - P.V05_LINK_BORE_R
    pulls = {"stall": loads["stall"] * 1000 / P.V05_TRACK_PITCH_R, "run": traction_side_n(mass_g), "abuse": P.V05_TRACK_PULL_N}
    for case, pull in pulls.items():
        said = f"{pull:.1f} N along the track"
        for m in PRINTED:
            req = m is PLA
            add("track link hook", "bending across layers", case, m.name, flat_bending(pull * P.V05_LINK_BORE_R, hooks, wall), m.z, req, said)
            add("track link hook, outside corner", "bending and tension", case, m.name, flat_bending(pull * (reach + P.V05_LINK_BORE_R) / 2 * math.sin(math.pi / 4), hooks, corner) + pull * math.cos(math.pi / 4) / (hooks * corner), m.z, req, said)
            add("track link peg, inside a hook", "bending along the peg", case, m.name, flat_bending(pull / 2 * span / 8, 2 * P.V05_LINK_PEG_FLAT, 2 * P.V05_LINK_PEG_R), m.xy, req, said)
            add("track link, under its hook's bore", "tension", case, m.name, pull / (hooks * floor), m.xy, req, said)
            add("track wheel tooth", "root shear, one tooth taking it all", case, m.name, pull / (tooth * 2 * P.V05_SPROCKET_TOOTH_HALF_Y), SHEAR * m.z, req, said)


def clutch_arm(m: Material, mu: float, sense: int, n: int = 400) -> Tuple[float, float]:
    r = P.V05_CLUTCH_R
    w, b = P.V05_CLUTCH_ARM_W, P.V05_CLUTCH_ARM_T
    e, g = m.e, m.e / 2.6
    i_b = w * b ** 3 / 12
    k_t = (1 - 0.63 * b / w) / 3
    j = k_t * w * b ** 3
    th = math.radians(P.V05_CLUTCH_ARC)
    ps = [th * (k + 0.5) / n for k in range(n)]
    dp = th / n
    cpp = sum((r * math.sin(p)) ** 2 / (e * i_b) + (r * (1 - math.cos(p))) ** 2 / (g * j) for p in ps) * r * dp
    cpm = sum(r * math.sin(p) * math.cos(p) / (e * i_b) + r * (1 - math.cos(p)) * math.sin(p) / (g * j) for p in ps) * r * dp
    tau = math.tan(math.radians(P.V05_CLUTCH_FLANK) + math.atan(mu))
    h = b / 2 + P.V05_CLUTCH_GAP + P.V05_CLUTCH_DEPTH / 2
    push = P.V05_CLUTCH_DEPTH / (cpp + sense * h * tau * cpm)
    m0 = sense * h * tau * push
    stress = 0.0
    for p in ps:
        mb = push * r * math.sin(p) + m0 * math.cos(p)
        tq = push * r * (1 - math.cos(p)) - m0 * math.sin(p)
        stress = max(stress, math.hypot(6 * abs(mb) / (w * b * b), 2 * abs(tq) / (k_t * w * b * b)))
    rc = (P.V05_PTO_HUB_D / 2 + P.V05_CLUTCH_BORE_CLR + P.V05_CLUTCH_CAP_R) / 2
    return P.V05_CLUTCH_ARMS * push * (tau * r + mu * rc) / 1000, stress


def clutch_numbers(m: Material) -> Dict:
    rows = {mu: [clutch_arm(m, mu, s) for s in (1, -1)] for mu in P.V05_CLUTCH_MU}
    lo, hi = P.V05_CLUTCH_MU[0], P.V05_CLUTCH_MU[-1]
    return {"material": m.name, "slip_nm_by_mu": {f"{mu:g}": [round(t, 4) for t, _ in v] for mu, v in rows.items()},
            "lo_nm": min(t for t, _ in rows[lo]), "hi_nm": max(t for t, _ in rows[hi]),
            "stress_mpa": max(sv for v in rows.values() for _, sv in v)}


def carriage_jam_n(slip_nm: float) -> float:
    screw = slip_nm * P.V05_GEAR_CHAIN * P.V05_GEAR_EFF
    return screw * 1000 * 2 * math.pi * load05.screw_eta() / P.ACT_LEAD


def split_round_bending(m_nmm: float, d: float, slot: float) -> float:
    i = math.pi * d ** 4 / 64 - slot * d ** 3 / 12
    return m_nmm * d / 2 / i


def loader_peg_n(carriage_n: float) -> Tuple[float, float, float]:
    poses = [i / 100 for i in range(101)]
    push = max(carriage_n / math.cos(kin.peg_pressure(t)) for t in poses)
    side = max(carriage_n * abs(math.tan(kin.peg_pressure(t))) for t in poses)
    torque = max(carriage_n / math.cos(kin.peg_pressure(t)) * kin.peg_radius(t) for t in poses)
    return push, side, torque


def loader_rows(add: Callable, slip_nm: float) -> None:
    jam = carriage_jam_n(slip_nm)
    push, side, torque = loader_peg_n(jam)
    note = f"{jam:.0f} N on the carriage: the PTO clutch slipping at its highest torque against a jammed arm, one side carrying it all"
    d, slot = P.V05_PIVOT_D, P.V05_PIVOT_SLOT
    area = math.pi * d * d / 4 - slot * d
    tine = (d - slot) / 2
    engage = (P.V05_PIVOT_LIP[0] - P.BUSHING_HOLE) / 2
    w, z0, z1 = P.V05_LOADER_PEG_BAR
    h = z1 - z0
    arm_mid = sum(P.V05_LOADER_ARM_Y) / 2
    reach = arm_mid - P.V05_SPINDLE_CAR_HALF_W
    stub = arm_mid - P.V05_LOADER_ARM_Y[0] + P.V05_LOADER_STACK_CLR
    long_leg = kin.ARM_R
    apex = push + torque / long_leg
    wall = P.V05_LOADER_LEG_R - P.V05_LOADER_PEG_SLOT / 2
    slot_len = max(kin.peg_radius(0.0), kin.peg_radius(1.0)) - (kin.O1[1] - kin.PEG_Z) + P.V05_LOADER_PEG_SLOT
    limb = 2 * P.V05_LOADER_ARM_R
    rails_w, rail_t = 2 * P.V05_SPINDLE_RAIL_W, P.V05_SPINDLE_ROOF_T
    rail_arm = sum(cartridge.ROOF_Z) / 2 - cartridge.Z
    for m in PRINTED:
        req = m is PLA
        add("loader housing", "rails bending beside the opening", "stall", m.name, jam * (6 * rail_arm / rail_t + 1) / (rails_w * rail_t), m.xy, req, note + "; printed rails down")
        add("loader carriage", "peg bar bending beside the carriage", "stall", m.name, 6 * reach * (jam / (h * w * w) + side / (w * h * h)), m.xy, req, note)
        add("loader carriage", "peg bending beside the bar", "stall", m.name, round_bending(push * stub, P.V05_LOADER_PEG_D), m.xy, req, note)
        add("loader snap pin", "shear at the arm pivot", "stall", m.name, apex / area, SHEAR * m.xy, req, note + "; printed lying down")
        add("loader snap pin", "bending across the gap", "stall", m.name, split_round_bending(apex * (P.V05_LOADER_STACK_CLR + P.PLY_T) / 4, d, slot), m.xy, req, note)
        add("loader snap pin", "tine bending while it clicks in", "assembly", m.name, m.e * 1.5 * tine * engage / P.V05_PIVOT_FLEX ** 2, m.xy, req,
            f"{engage:.2f} mm over {P.V05_PIVOT_FLEX:.1f} mm")
    add("loader arm", "slot wall bending", "stall", BIRCH.name, 6 * push * slot_len / 8 / (P.PLY_T * wall ** 2), BIRCH.xy, True, note)
    add("loader arm", "bending beside the pivot", "stall", BIRCH.name, 6 * torque / (P.PLY_T * limb ** 2), BIRCH.xy, True, note)
    add("loader arm", "peg pressing on the slot", "stall", BIRCH.name, push / (P.V05_LOADER_PEG_D * P.PLY_T), BIRCH.comp, True, note)
    add("loader arm", "pivot pin pressing on its hole", "stall", BIRCH.name, apex / (d * P.PLY_T), BIRCH.comp, True, note)


def dump_rows(add: Callable, slip_nm: float) -> None:
    jam = carriage_jam_n(slip_nm)
    poses = [i / 100 for i in range(101)]
    push = max(jam / math.cos(kin.nose_pressure(t)) for t in poses)
    side = max(jam * abs(math.tan(kin.nose_pressure(t))) for t in poses)
    up = max(jam * math.tan(-kin.nose_pressure(t)) for t in poses)
    torque = max(jam * kin.nose_lever(t) for t in poses)
    note = f"{jam:.0f} N on the carriage: the PTO clutch slipping at its highest torque against a jammed bed, one side carrying it all"
    y0, y1 = P.V05_DUMP_BAR_Y
    low, top = P.V05_SADDLE_Z1 + P.V05_SPINDLE_RIDE, P.V05_DUMP_BAR_TOP
    nose_z = P.V05_DUMP_HINGE[1] + P.V05_DUMP_NOSE_UP
    w, h, post = y1 - y0, top - low, (P.V05_DUMP_POST_L + 2 * P.V05_DUMP_NOSE_R - kin.nose_undercut()) / math.sqrt(2)
    reach = kin.dump_carriage_x(0.0) - P.ACT_CAR_HALF_L - kin.nose_x(0.0)
    beam = jam * (nose_z - (low + top) / 2) + up * reach
    cross, yaw = P.ACT_CAR_HALF_L + 3.0, jam * (y0 + y1) / 2
    leg_t, plate = P.V05_DUMP_LEG_Y[1] - P.V05_DUMP_LEG_Y[0], P.V05_DUMP_PLATE_T
    leg_w = 2 * P.V05_DUMP_HUB_R
    d, slot = P.V05_PIVOT_D, P.V05_PIVOT_SLOT
    area = math.pi * d * d / 4 - slot * d
    glued = P.V05_DUMP_LEG_Y[1] - P.V05_DUMP_PLATE_NOTCH[1]
    long = P.V05_DUMP_PLATE_X1 - P.V05_DUMP_BED_X0
    hip = push + torque / (P.V05_DUMP_BED_Z0 - P.V05_DUMP_HINGE[1])
    for m in PRINTED:
        req = m is PLA
        add("dump carriage", "push bar bending", "stall", m.name, 6 * beam / (w * h * h) + jam / (w * h), m.xy, req, note)
        add("dump carriage", "nose post bending", "stall", m.name, 6 * (jam * (nose_z - top) + side * 4.0) / (w * post ** 2), m.z, req, note + "; printed flat, so across the layers")
        add("dump carriage", "crossbar bending sideways", "stall", m.name, 6 * yaw / (h * cross * cross), m.xy, req, note)
        add("dump hinge bracket", "leg bending", "stall", m.name, 6 * torque / (leg_t * leg_w ** 2), m.z, req, note + "; printed plate down, so across the layers")
        add("dump hinge bracket", "plate bending beside the leg", "stall", m.name, 6 * torque / (2 * plate ** 2 * long) , m.xy, req, note)
        add("dump snap pin", "shear at the hinge", "stall", m.name, hip / area, SHEAR * m.xy, req, note + "; printed lying down")
    add("dump hinge bracket", "epoxy under the bed floor, peel at the edge", "stall", "epoxy", 6 * torque / (glued * long ** 2), EPOXY_BOND_SHEAR, True, note)
    add("dump side plate", "hinge pin pressing on its hole", "stall", BIRCH.name, hip / (d * P.PLY_T), BIRCH.comp, True, note)
    add("dump side plate", "wood beside the hinge hole", "stall", BIRCH.name, hip / (2 * (P.V05_DUMP_HUB_R - P.BUSHING_HOLE / 2) * P.PLY_T), BIRCH.xy, True, note)


def combo_rows(add: Callable, slip_nm: float) -> None:
    jam = carriage_jam_n(slip_nm)
    poses = [i / 100 for i in range(101)]
    tilt = combo.peg_tilt()
    push = max(jam / math.cos(abs(kin.scoop_pressure(t)) + tilt) for t in poses)
    side = max(jam * math.tan(abs(kin.scoop_pressure(t)) + tilt) for t in poses)
    radius = P.V05_COMBO_PIVOT_UP / math.cos(kin.COMBO_HALF)
    edge = min(P.V05_LOADER_PEG_D / 4 + combo.leg_length(combo.PEG_R) - combo.PEG_REACH, P.V05_LOADER_PEG_D / 2)
    torque = push * radius
    note = f"{jam:.0f} N on the carriage: the PTO clutch slipping at its highest torque against a jammed scoop, one side carrying it all"
    d, slot = P.V05_PIVOT_D, P.V05_PIVOT_SLOT
    w, z0, z1 = P.V05_COMBO_PEG_BAR
    h = z1 - z0
    arm_mid = sum(P.V05_COMBO_ARM_Y) / 2
    stub = arm_mid - P.V05_DUMP_SIDE_Y[0] + 0.3
    reach = arm_mid - P.V05_SPINDLE_CAR_HALF_W
    far = math.hypot(P.V05_COMBO_REST_X[0] - kin.COMBO_O[0], P.V05_SADDLE_Z1 - kin.COMBO_O[1])
    hub = push + torque / far
    for m in PRINTED:
        req = m is PLA
        add("garbage truck carriage", "peg bar bending beside the carriage", "stall", m.name, 6 * reach * (jam / (h * w * w) + side / (w * h * h)), m.xy, req, note)
        add("garbage truck carriage", "peg bending beside the bar", "stall", m.name, round_bending(push * stub, P.V05_LOADER_PEG_D), m.xy, req, note)
        add("garbage truck snap pin", "shear at the scoop pivot", "stall", m.name, hub / (math.pi * d * d / 4 - slot * d), SHEAR * m.xy, req, note + "; printed lying down")
    add("garbage truck scoop arm", "short leg bending beside the pivot", "stall", BIRCH.name, 6 * push * (radius - 6.0) / (P.PLY_T * P.V05_COMBO_LEG_W ** 2), BIRCH.xy, True, note)
    add("garbage truck scoop arm", "peg pressing on the leg's edge", "stall", BIRCH.name, push / (P.V05_LOADER_PEG_D / 2 * P.PLY_T), BIRCH.comp, True, note)
    for m, limit, req in ((PLA, PLA.xy, True), (BIRCH, BIRCH.comp, False)):
        add("garbage truck scoop arm", "peg pressing on the leg's very tip", "stall", m.name, push / (edge * P.PLY_T), limit, req,
            note + "; only at the two ends of the stroke, where half the peg's width bears")
    add("garbage truck scoop arm", "pivot pin pressing on its hole", "stall", BIRCH.name, hub / (d * P.PLY_T), BIRCH.comp, True, note)


def fork_rows(add: Callable, slip_nm: float) -> None:
    jam = carriage_jam_n(slip_nm)
    swings = [fork.arm_angle(fork.LIFT_MAX * i / 100) for i in range(101)]
    push = max(jam / math.cos(a) for a in swings)
    side = max(jam * abs(math.tan(a)) for a in swings)
    torque = max(jam * fork.LEG_H / math.cos(a) ** 2 for a in swings)
    tip = max(jam * fork.LEG_H / fork.ARM_D / math.cos(a) for a in swings)
    note = f"{jam:.0f} N on the carriage: the PTO clutch slipping at its highest torque against jammed forks, one side carrying it all"
    d, slot = P.V05_PIVOT_D, P.V05_PIVOT_SLOT
    w, z0, z1 = P.V05_LOADER_PEG_BAR
    h = z1 - z0
    reach = sum(P.V05_FORK_ARM_Y) / 2 - P.V05_SPINDLE_CAR_HALF_W
    prong, over = P.V05_FORK_PRONG_W, fork.ARM_D / math.cos(fork.SWING) - fork.ARM_D + fork.SLOT_R
    limb = 2 * P.V05_LOADER_HUB_R
    wall = P.V05_LOADER_LEG_R - P.V05_LOADER_PEG_SLOT / 2
    slot_len = fork.LEG_H / math.cos(fork.SWING) - fork.LEG_H + P.V05_LOADER_PEG_SLOT
    hub = push + tip
    grip = P.PLY_T + 2 * P.V05_LOADER_STACK_CLR + P.PLY_T
    front, rear = fork.mast_rails()
    sway = tip * math.sin(fork.SWING)
    tine_w = 2 * (P.V05_FORK_TINE_Y[1] - P.V05_FORK_TINE_Y[0])
    for m in PRINTED:
        req = m is PLA
        add("forklift carriage", "peg bar bending beside the carriage", "stall", m.name, 6 * reach * (jam / (h * w * w) + side / (w * h * h)), m.xy, req, note)
        add("forklift snap pin", "shear at the arm pivot", "stall", m.name, hub / (math.pi * d * d / 4 - slot * d), SHEAR * m.xy, req, note + "; printed lying down")
        add("forklift lift pin", "bending between mast and forks", "stall", m.name, split_round_bending(tip * grip / 4, d, slot), m.xy, req, note)
    add("forklift arm", "open slot's prong bending", "stall", BIRCH.name, 6 * tip * over / (P.PLY_T * prong ** 2), BIRCH.xy, True, note)
    add("forklift arm", "slot wall bending at the drive peg", "stall", BIRCH.name, 6 * push * slot_len / 8 / (P.PLY_T * wall ** 2), BIRCH.xy, True, note)
    add("forklift arm", "bending beside the pivot", "stall", BIRCH.name, 6 * torque / (P.PLY_T * limb ** 2), BIRCH.xy, True, note)
    add("forklift arm", "pivot pin pressing on its hole", "stall", BIRCH.name, hub / (d * P.PLY_T), BIRCH.comp, True, note)
    for name, (rail, span) in (("front", front), ("rear", rear)):
        add("forklift mast", f"{name} rail beside the slot bending", "stall", BIRCH.name, 6 * sway * span / 8 / (P.PLY_T * rail ** 2), BIRCH.xy, True, note)
    add("forklift forks", "two tines bending at the root", "abuse", BIRCH.name,
        6 * 2 * P.LOADER_PAYLOAD_G / 1000 * GRAV * (P.V05_FORK_TIP_X - P.V05_FORK_BAR_X1) / (tine_w * P.V05_FORK_TINE_T ** 2), BIRCH.xy, True, "twice the payload at the tips of the inner pair")


def dock_rows(add: Callable) -> None:
    neck, over = P.V05_DOCK_NECK, P.TAB_LEN - P.V05_DOCK_NECK
    head = P.V05_DOCK_HEAD_H - P.V05_DOCK_GAP[1]
    far = P.V05_LOADER_BUCKET_X[1] - P.END_X1
    pull = P.V05_DOCK_PULL_N / 2
    lean = P.V05_DOCK_LEAN_N * far / (P.END_X1 - P.V05_DOCK_X[0]) / 2
    hook = max(pull, lean)
    note = f"{hook:.0f} N on one hook, at its tip: the larger of {P.V05_DOCK_PULL_N:g} N pulling the add-on up on one pair of hooks and {P.V05_DOCK_LEAN_N:g} N leaning on the scoop lip"
    d, slot, wood = P.V05_LOCK_PIN_D, P.V05_LOCK_PIN_SLOT, P.PLY_T
    r, flat = d / 2, P.V05_LOCK_PIN_FLAT
    shank = math.pi * r * r - slot * d - (r * r * math.acos(flat / r) - flat * math.sqrt(r * r - flat * flat))
    tine, engage = (d - slot) / 2, (P.V05_LOCK_PIN_LIP - P.V05_HITCH_PIN_HOLE) / 2
    side = P.V05_HITCH_TONGUE_HALF_Y - P.V05_HITCH_PIN_HOLE / 2
    for m in (PLA, BIRCH):
        add("base side hook", "bending of the overhang", "abuse", m.name, 6 * hook * over / (wood * head ** 2), m.xy, True, note)
        add("base side hook", "neck, tension and bending", "abuse", m.name, hook / (wood * neck) + 6 * hook * (over + neck / 2) / (wood * neck ** 2), m.xy, True, note)
        add("lock pin tongue", "tension beside the hole", "abuse", m.name, P.V05_DOCK_PULL_N / (2 * side * wood), m.xy, True, f"{P.V05_DOCK_PULL_N:g} N pulling the add-on forward")
        add("lock pin tongue", "pin pressing on its hole", "abuse", m.name, P.V05_DOCK_PULL_N / (d * wood), m.comp, True, f"{P.V05_DOCK_PULL_N:g} N pulling the add-on forward")
    for m in PRINTED:
        add("lock pin", "shear between saddle and deck", "abuse", m.name, P.V05_DOCK_PULL_N / shank, SHEAR * m.xy, m is PLA, f"{P.V05_DOCK_PULL_N:g} N pulling the add-on forward; printed lying down")
        add("lock pin", "tine bending while it clicks in", "assembly", m.name, m.e * 1.5 * tine * engage / P.V05_LOCK_PIN_FLEX ** 2, m.xy, m is PLA, f"{engage:.2f} mm over {P.V05_LOCK_PIN_FLEX:.1f} mm")


def run(mass_g: float) -> Dict:
    checks: List[Check] = []

    def add(part, mode, case, mat_name, stress, allow, required=True, note=""):
        need = {"run": P.V05_SF_RUN, "slip": P.V05_SF_SLIP}.get(case, P.V05_SF_STALL)
        sf = allow / stress if stress > 0 else float("inf")
        checks.append(Check(part, mode, case, mat_name, round(stress, 3), round(allow, 2), round(sf, 2), need, sf >= need, required, note))

    ta_stall = drive_stall_nm()
    ta_run = traction_drive_wheel_nm(mass_g)
    loads = {"stall": ta_stall, "run": ta_run}
    pto_len = abs(P.V05_PTO_HUB_END_X - (P.V05_PTO_X + P.V05_AUX_DIR * P.V05_CLUTCH_U_ARM1))
    wheel_rows(add, loads)
    mount_rows(add)
    track_rows(add, loads, mass_g)
    for m in PRINTED:
        req = m is PLA
        t_aux = aux_stall_nm()
        fa = tooth_force(t_aux, P.V05_PTO_TEETH)
        add(f"PTO gear {P.V05_PTO_TEETH}T", "tooth bending (Lewis)", "stall", m.name, lewis(fa, P.V05_PTO_TEETH, P.V05_GEAR_T), m.xy, req)
        add(f"add-on gear {P.V05_ADDON_GEAR_T}T", "tooth bending (Lewis)", "stall", m.name, lewis(fa, P.V05_ADDON_GEAR_T, P.V05_GEAR_T), m.xy, req)
        add("PTO clutch hub", "D-shaft flat bearing, pressed only", "stall", m.name, d_flat_bearing(t_aux, pto_len), m.comp, False,
            "glued on, see the epoxy bond row")
    add("PTO clutch hub", "epoxy bond on N20 shaft", "stall", "epoxy",
        aux_stall_nm() * 1000 / N20_SHAFT_R / (math.pi * 2 * N20_SHAFT_R * pto_len), EPOXY_BOND_SHEAR, True)
    span = 2 * P.V05_WALL_Y0
    b, t = 60.0, P.PLY_T
    for m in (PLA, ABS, BIRCH):
        sig = 3 * P.V05_DECK_PRESS_N * span / (2 * b * t * t)
        defl = P.V05_DECK_PRESS_N * span ** 3 / (48 * m.e * b * t ** 3 / 12)
        add("deck plate", "bending, pressed in the middle", "abuse", m.name, sig, m.xy, m is not ABS,
            f"{P.V05_DECK_PRESS_N:g} N over a {span:.0f} mm span; deflection {defl:.2f} mm")
    # Pogo solder joints: spring push up is carried by the pad in compression; the risk is peel from sideways lug drag
    # when the motor is pushed into place. Drag = 0.5 x spring force, lever = lug bottom above the PCB.
    lug_bottom_drive = P.V05_MOTOR_AXIS_Z - P.V05_PCB_Z1 - P.V05_LUG[1] / 2
    lug_bottom_aux = P.V05_PTO_Z - P.V05_PCB_Z1 - P.V05_LUG[1] / 2
    dp = P.V05_DRIVE_POGO
    ap = P.V05_AUX_POGO
    for part, free, travel_force, lb, pad_d in (
            ("drive pogo C2826549 solder joint", dp["free"], dp["force_g"] / dp["force_at"], lug_bottom_drive, 2.4),
            ("aux pogo C5221289 solder joint", ap["free"], 100.0 / ap["working_drop"], lug_bottom_aux, 2.3)):
        comp = free - (lb - 0.5)                      # motor 0.5 mm low: most compression
        f_spring = travel_force * comp * KGCM / 10  # N (grams-force to N)
        drag = 0.5 * f_spring
        lever = lb - 0.5
        moment = drag * lever
        r = pad_d / 2
        peel = 4 * moment / (math.pi * r ** 3)
        shear = drag / (math.pi * r * r)
        add(part, "peel from sideways lug drag", "abuse", "SAC305 solder / pad", peel, 20.0, True,
            f"motor 0.5 mm low: {comp:.2f} mm compression, {f_spring:.2f} N spring, {drag:.2f} N drag at {lever:.2f} mm; shear {shear:.2f} MPa; 20 MPa assumed solder strength, pull-test first boards")
    loader_rows(add, clutch_numbers(PLA)["hi_nm"])
    dump_rows(add, clutch_numbers(PLA)["hi_nm"])
    combo_rows(add, clutch_numbers(PLA)["hi_nm"])
    fork_rows(add, clutch_numbers(PLA)["hi_nm"])
    dock_rows(add)
    for m in PRINTED:
        c = clutch_numbers(m)
        add("PTO clutch spring arm", "bending and torsion at the slip point", "slip", m.name, c["stress_mpa"], m.xy, m is PLA,
            f"slips at {c['lo_nm'] * 1000:.0f}-{c['hi_nm'] * 1000:.0f} mN m" + ("" if m is PLA else "; too soft to carry the add-ons, print the hub in PLA"))
    failed = [c for c in checks if c.required and not c.ok]
    return {
        "inputs": {"vehicle_mass_g": round(mass_g, 1), "drive_stall_axle_nm": round(ta_stall, 4),
                   "drive_run_axle_nm": round(ta_run, 4), "aux_stall_nm": round(aux_stall_nm(), 4),
                   "motor_model": f"one N20 {P.V05_MOTOR_RATIO:.0f}:1 everywhere, gearbox efficiency {P.V05_MOTOR_GB_EFF}; drive and aux motor-shaft stall are equal; the add-on screw sees this through the {P.V05_PTO_TEETH}T:{P.V05_ADDON_GEAR_T}T chain ({P.V05_GEAR_CHAIN:.3f}) at {P.V05_GEAR_EFF} mesh efficiency (load05)",
                   "track_stall_tension_n": round(ta_stall * 1000 / P.V05_TRACK_PITCH_R, 2), "track_run_tension_n": round(traction_side_n(mass_g), 2),
                   "pack_v": P.V05_PACK_V, "mu": P.V05_RUN_MU, "sf_stall": P.V05_SF_STALL, "sf_run": P.V05_SF_RUN},
        "materials": {m.name: asdict(m) for m in (PLA, ABS, TPU, BIRCH, SCREW_STEEL)},
        "checks": [asdict(c) for c in checks],
        "failed": [f"{c.part}: {c.mode} ({c.case}, {c.material}, SF {c.sf})" for c in failed],
        "not_required_below_target": [f"{c.part}: {c.mode} ({c.case}, {c.material}, SF {c.sf})" for c in checks if not c.required and not c.ok],
    }
