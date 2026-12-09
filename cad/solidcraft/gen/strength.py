import math
import re
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional

import load05
import params as P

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
GT2_TOOTH_BASE = 1.1
GT2_TEETH_SHARING = 6
TRACK_LUGS_SHARING = 2
TRACK_SKIP_STRAIN = 0.05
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


def drive_stall_pinion_nm() -> float:
    return motor_out_nm(P.V05_DRIVE_RATIO, P.DRIVE_GB_EFF, P.V05_PACK_V)


def drive_ratio() -> float:
    return P.V05_DRIVE_GEAR_TEETH / P.V05_DRIVE_PINION_TEETH


def aux_stall_pinion_nm() -> float:
    return motor_out_nm(P.V05_AUX_RATIO, P.AUX_GB_EFF, P.V05_PACK_V)


def body_mass_g(name: str, volume_mm3: float, group: Optional[str] = None) -> float:
    if name.startswith("n20_"):
        return N20_MASS_G
    if re.fullmatch(r"cell_\d+", name):
        return AAA_MASS_G
    if name == "pcb":
        return volume_mm3 * PCB_G_MM3
    if name.startswith(("wheel_tyre_", "belt_", "track_band_")):
        return volume_mm3 * TPU_G_MM3
    return volume_mm3 * load05.density_g_mm3(name, group or "")


def traction_side_n(mass_g: float) -> float:
    return P.V05_RUN_MU * mass_g / 1000 * GRAV / 2


def traction_side_nm(mass_g: float) -> float:
    return traction_side_n(mass_g) * WHEEL_R / 1000


def tooth_force(t_nm: float, teeth: int) -> float:
    return t_nm * 1000 / (P.G_MOD * teeth / 2)


def lewis(force_n: float, teeth: int, face: float) -> float:
    return force_n / (face * P.G_MOD * LEWIS_Y[teeth])


def d_flat_bearing(t_nm: float, length: float) -> float:
    w = math.sqrt(N20_SHAFT_R ** 2 - N20_FLAT_E ** 2)
    f = t_nm * 1000 / (2 * w / 3)
    return 2 * f / (w * length)


def hex_bearing(t_nm: float, af: float, length: float) -> float:
    half = af / math.sqrt(3) / 2
    f = t_nm * 1000 / (6 * 2 * half / 3)
    return 2 * f / (half * length)


def hex_torsion(t_nm: float, af: float) -> float:
    return 16 * t_nm * 1000 / (math.pi * af ** 3)


def cross_torsion(t_nm: float) -> float:
    return 0.6 * t_nm * 1000 / (CROSS_ALPHA * CROSS_B * CROSS_T ** 2)


def round_bending(m_nmm: float, d: float) -> float:
    return 32 * m_nmm / (math.pi * d ** 3)


def run(mass_g: float) -> Dict:
    checks: List[Check] = []

    def add(part, mode, case, mat_name, stress, allow, required=True, note=""):
        need = P.V05_SF_RUN if case == "run" else P.V05_SF_STALL
        sf = allow / stress if stress > 0 else float("inf")
        checks.append(Check(part, mode, case, mat_name, round(stress, 3), round(allow, 2), round(sf, 2), need, sf >= need, required, note))

    tp_stall = drive_stall_pinion_nm()
    tp_run = traction_side_nm(mass_g) / drive_ratio()
    ta_stall = tp_stall * drive_ratio()
    ta_run = traction_side_nm(mass_g)
    loads = {"stall": (tp_stall, ta_stall), "run": (tp_run, ta_run)}
    pf = P.V05_DRIVE_PINION_Y[1] - P.V05_DRIVE_PINION_Y[0]
    gf = P.V05_DRIVE_GEAR_Y[1] - P.V05_DRIVE_GEAR_Y[0]
    af = P.V05_AXLE_AF
    pul_len = P.PUL_FL1[1] - P.PUL_HUB[0]
    rim_len = P.V05_WHEEL_AXLE_Y1 - P.V05_WHEEL_Y[0]
    wall_y = P.V05_WALL_Y0 + P.PLY_T / 2
    overhang = (P.V05_WHEEL_Y[0] + P.V05_WHEEL_Y[1]) / 2 - wall_y
    track_overhang = P.WHEEL_Y0 + P.WHEEL_W / 2 - wall_y
    belt_r = P.GT2_PD / 2
    for case, (tp, ta) in loads.items():
        for m in PRINTED:
            req = m is PLA
            f = tooth_force(tp, P.V05_DRIVE_PINION_TEETH)
            add("drive pinion 12T", "tooth bending (Lewis)", case, m.name, lewis(f, P.V05_DRIVE_PINION_TEETH, pf), m.xy, req)
            add("drive gear 14T", "tooth bending (Lewis)", case, m.name, lewis(f, P.V05_DRIVE_GEAR_TEETH, gf), m.xy, req)
            add("drive gear 14T", "hex bore bearing", case, m.name, hex_bearing(ta, af, gf), m.comp, req)
            add("axle 6 mm hex", "torsion, interlayer shear", case, m.name, hex_torsion(ta, af), SHEAR * m.z, req)
            add("pulley GT2 20T", "hex bore bearing", case, m.name, hex_bearing(ta, af, pul_len), m.comp, req)
            add("pulley GT2 20T", "tooth shear from belt", case, m.name,
                ta * 1000 / belt_r / (GT2_TEETH_SHARING * GT2_TOOTH_BASE * (P.PUL_TEETH[1] - P.PUL_TEETH[0])), SHEAR * m.xy, req)
            add("wheel rim", "hex bore bearing", case, m.name, hex_bearing(ta, af, rim_len), m.comp, req)
            add("LEGO-wheel axle end (printed cross)", "torsion, interlayer shear", case, m.name, cross_torsion(ta), SHEAR * m.z,
                False, "optional axle for LEGO wheels: under the running target and breaks at stall")
        add("drive pinion 12T", "D-shaft flat bearing, pressed only", case, PLA.name, d_flat_bearing(tp, pf), PLA.comp,
            False, "the flat alone is under target: the pinion is glued on, see the epoxy bond row")
        add("wheel, laser-cut birch discs", "hex bore embedment", case, BIRCH.name,
            hex_bearing(ta, af, P.V05_WOOD_WHEEL_DISCS * P.PLY_T), BIRCH.comp, True)
    add("drive pinion 12T", "epoxy bond on N20 shaft", "stall", "epoxy",
        tp_stall * 1000 / N20_SHAFT_R / (math.pi * 2 * N20_SHAFT_R * pf), EPOXY_BOND_SHEAR, True)
    for m in PRINTED:
        req = m is PLA
        bend = round_bending(P.V05_WHEEL_PRESS_N * overhang, af)
        add("axle 6 mm hex", "bending, wheel pressed down", "abuse", m.name, bend, m.xy, req, f"{P.V05_WHEEL_PRESS_N:g} N on one wheel, {overhang:.1f} mm overhang")
        t_aux = aux_stall_pinion_nm()
        fa = tooth_force(t_aux, 10)
        add("aux pinion 10T", "tooth bending (Lewis)", "stall", m.name, lewis(fa, 10, P.V05_PINION_T), m.xy, req)
        add("aux pinion 10T", "D-shaft flat bearing, pressed only", "stall", m.name, d_flat_bearing(t_aux, P.V05_PINION_T), m.comp, req)
        t_pto = t_aux * P.V05_PTO_TEETH / 10
        add("PTO gear 24T", "tooth bending (Lewis)", "stall", m.name, lewis(fa, P.V05_PTO_TEETH, P.V05_GEAR_T), m.xy, req)
        add("PTO axle (printed cross)", "torsion, interlayer shear", "stall", m.name, cross_torsion(t_pto), SHEAR * m.z, req)
    belt_a = (P.BELT_Y[1] - P.BELT_Y[0]) * (P.BELT_OUT_R - P.BELT_IN_R)
    for case, (_, ta) in loads.items():
        strain = ta * 1000 / belt_r / belt_a / TPU.e
        need = 0.05
        checks.append(Check("belt, printed TPU", "stretch (tooth jump above 5 %)", case, TPU.name, round(strain * 100, 2), need * 100,
                            round(need / strain, 2), 1.0, strain <= need, False,
                            "stress column is strain in %; TPU modulus is uncertain (9-67 MPa), so the bought GT2 belt is the default"))
    r_t = P.V05_TRACK_PITCH_R
    band_a = P.WHEEL_W * P.V05_TRACK_BAND_T
    lb, lt, lh = P.V05_TRACK_LUG
    lw = P.V05_TRACK_LUG_W
    spr_len = P.WHEEL_HUB_Y[1] - P.PUL_HUB[0]
    root_r = r_t - P.V05_TRACK_BAND_T / 2 - lh - P.V05_TRACK_POCKET_CLR
    root_w = 2 * math.pi * root_r / P.V05_TRACK_SPROCKET_T - (lt + 2 * P.V05_TRACK_POCKET_CLR)
    track_loads = {"stall": ta_stall * 1000 / r_t, "run": traction_side_n(mass_g)}
    for case, tension in track_loads.items():
        ta = tension * r_t / 1000
        add("track band, printed TPU", "tension", case, TPU.name, tension / band_a, TPU.xy, True)
        strain = tension / band_a / TPU.e
        checks.append(Check("track band, printed TPU", f"stretch (lugs ride out above {TRACK_SKIP_STRAIN * 100:g} %)", case, TPU.name,
                            round(strain * 100, 2), TRACK_SKIP_STRAIN * 100, round(TRACK_SKIP_STRAIN / strain, 2), 1.0, strain <= TRACK_SKIP_STRAIN,
                            case == "run", "stress column is strain in %; at a jam the lugs may skip, which slips like a clutch"))
        f_lug = tension / TRACK_LUGS_SHARING
        add("track drive lug, TPU", "root shear", case, TPU.name, f_lug / (lb * lw), SHEAR * TPU.xy, True)
        for m in PRINTED:
            req = m is PLA
            add(f"track sprocket {P.V05_TRACK_SPROCKET_T}T", "pocket wall bearing", case, m.name, f_lug / (lh * lw), m.comp, req)
            add(f"track sprocket {P.V05_TRACK_SPROCKET_T}T", "tooth root shear", case, m.name, f_lug / (root_w * (lw + 2 * P.V05_TRACK_POCKET_CLR)), SHEAR * m.xy, req)
            add(f"track sprocket {P.V05_TRACK_SPROCKET_T}T", "hex bore bearing", case, m.name, hex_bearing(ta, af, spr_len), m.comp, req)
    for m in PRINTED:
        add("axle 6 mm hex", "bending, track tension at a jam", "stall", m.name, round_bending(track_loads["stall"] * track_overhang, af), m.xy, m is PLA,
            f"{track_loads['stall']:.1f} N band pull on the rear sprocket, {track_overhang:.1f} mm overhang")
    span = 2 * P.V05_WALL_Y0
    b, t = 60.0, P.PLY_T
    for m in (PLA, ABS, BIRCH):
        sig = 3 * P.V05_DECK_PRESS_N * span / (2 * b * t * t)
        defl = P.V05_DECK_PRESS_N * span ** 3 / (48 * m.e * b * t ** 3 / 12)
        add("deck plate", "bending, pressed in the middle", "abuse", m.name, sig, m.xy, m is not ABS,
            f"{P.V05_DECK_PRESS_N:g} N over a {span:.0f} mm span; deflection {defl:.2f} mm")
    failed = [c for c in checks if c.required and not c.ok]
    return {
        "inputs": {"vehicle_mass_g": round(mass_g, 1), "drive_stall_pinion_nm": round(tp_stall, 4), "drive_stall_axle_nm": round(ta_stall, 4),
                   "drive_run_axle_nm": round(ta_run, 4), "aux_stall_pinion_nm": round(aux_stall_pinion_nm(), 4),
                   "track_stall_tension_n": round(ta_stall * 1000 / P.V05_TRACK_PITCH_R, 2), "track_run_tension_n": round(traction_side_n(mass_g), 2),
                   "pack_v": P.V05_PACK_V, "mu": P.V05_RUN_MU, "sf_stall": P.V05_SF_STALL, "sf_run": P.V05_SF_RUN},
        "materials": {m.name: asdict(m) for m in (PLA, ABS, TPU, BIRCH)},
        "checks": [asdict(c) for c in checks],
        "failed": [f"{c.part}: {c.mode} ({c.case}, {c.material}, SF {c.sf})" for c in failed],
        "not_required_below_target": [f"{c.part}: {c.mode} ({c.case}, {c.material}, SF {c.sf})" for c in checks if not c.required and not c.ok],
    }
