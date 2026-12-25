import math
import re
from dataclasses import asdict, dataclass
from typing import Callable, Dict, List, Optional, Tuple

import kin
import load05
import params as P
import snap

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
    if name.startswith(("wheel_rear_", "wheel_front_", "track_band_")):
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


def round_bending(m_nmm: float, d: float) -> float:
    return 32 * m_nmm / (math.pi * d ** 3)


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


def loader_link_n(carriage_n: float) -> Tuple[float, float]:
    force = torque = 0.0
    for i in range(101):
        k = kin.loader_pose(i / 100)
        ux, uz = (k.horn[0] - k.carriage_x) / P.V05_LOADER_LINK_L, (k.horn[1] - kin.LD_ZP) / P.V05_LOADER_LINK_L
        f = carriage_n / ux
        force = max(force, f)
        torque = max(torque, f * abs((k.horn[0] - kin.O1[0]) * uz - (k.horn[1] - kin.O1[1]) * ux))
    return force, torque


def snap_rows(add: Callable, slip_nm: float) -> None:
    jam, torque = loader_link_n(carriage_jam_n(slip_nm))
    note = f"{jam:.0f} N in the lift link: the PTO clutch slipping at its highest torque against a jammed arm, at the steepest link angle"
    d, slot = P.V05_PIVOT_D, P.V05_PIVOT_SLOT
    area = math.pi * d * d / 4 - slot * d
    gap = P.V05_LOADER_CHEEK_Y[0] - P.V05_LOADER_LINK_Y[1]
    tine = (d - slot) / 2
    engage = (P.V05_PIVOT_LIP[0] - P.BUSHING_HOLE) / 2
    stud = snap.stud_flex(P.V05_LOADER_BUCKET_Y, P.V05_LEVEL_Y[1])
    sd, af = P.V05_SHAFT_D, P.V05_SHAFT_AF
    span = P.V05_LOADER_TOWER_Y[0]
    corner = af / math.sqrt(3)
    shaft_tine = corner - P.V05_SHAFT_SLOT / 2
    catch = P.V05_SHAFT_LIP[0] / math.sqrt(3)
    half_force = torque / 2 / (corner + P.V05_SHAFT_SLOT / 2)
    reach = P.V05_LOADER_ARM_Y[1] - P.V05_LOADER_ARM_Y[0]
    for m in PRINTED:
        req = m is PLA
        add("loader snap pin", "shear between the link and the horn", "stall", m.name, jam / area, SHEAR * m.xy, req, note + "; printed lying down")
        add("loader snap pin", "bending across the gap", "stall", m.name, split_round_bending(jam * (gap + P.PLY_T) / 4, d, slot), m.xy, req, note)
        for part, flex in (("loader snap pin", P.V05_PIVOT_FLEX), ("loader bucket stud", stud)):
            add(part, "tine bending while it clicks in", "assembly", m.name, m.e * 1.5 * tine * engage / flex ** 2, m.xy, req,
                f"{engage:.2f} mm over {flex:.1f} mm")
        add("loader lift shaft", "torsion, one side carrying it all", "stall", m.name, tube_torsion(torque / 1000, sd, 0.0), SHEAR * m.z, req, note)
        add("loader lift shaft", "bending between the towers", "stall", m.name, round_bending(jam * span / 2, sd), m.xy, req, note)
        add("loader lift shaft split end", "torsion bends each half", "stall", m.name, 6 * half_force * reach / (shaft_tine * af ** 2), m.xy, req, note)
        add("loader lift shaft split end", "tine bending while the arm clicks on", "assembly", m.name,
            m.e * 1.5 * shaft_tine * catch / P.V05_SHAFT_FLEX ** 2, m.xy, req, f"{catch:.2f} mm over {P.V05_SHAFT_FLEX:g} mm")
    add("loader arm", "shaft key hole embedment, both arms sharing", "stall", BIRCH.name, hex_bearing(torque / 2000, af, P.PLY_T), BIRCH.comp, True, note)
    add("loader lift link", "pin hole embedment", "stall", BIRCH.name, jam / (d * P.PLY_T), BIRCH.comp, True, note)


def run(mass_g: float) -> Dict:
    checks: List[Check] = []

    def add(part, mode, case, mat_name, stress, allow, required=True, note=""):
        need = {"run": P.V05_SF_RUN, "slip": P.V05_SF_SLIP}.get(case, P.V05_SF_STALL)
        sf = allow / stress if stress > 0 else float("inf")
        checks.append(Check(part, mode, case, mat_name, round(stress, 3), round(allow, 2), round(sf, 2), need, sf >= need, required, note))

    ta_stall = drive_stall_nm()
    ta_run = traction_drive_wheel_nm(mass_g)
    loads = {"stall": ta_stall, "run": ta_run}
    d_len = P.V05_RIM_HUB_Y0 - 0.3 - (P.V05_DRIVE_MOTOR_FACE_Y + 0.3)
    af = P.V05_AXLE_AF
    jd = P.V05_DRIVE_HUB_D
    pto_len = abs(P.V05_PTO_HUB_END_X - (P.V05_PTO_X + P.V05_AUX_DIR * P.V05_CLUTCH_U_ARM1))
    rim_len = P.V05_WHEEL_AXLE_Y1 - P.V05_RIM_HUB_Y0
    wall_y = P.V05_WALL_Y0 + P.PLY_T / 2
    overhang = (P.V05_WHEEL_Y[0] + P.V05_WHEEL_Y[1]) / 2 - wall_y
    track_overhang = sum(P.V05_TRACK_BAND_Y) / 2 - wall_y
    for case, ta in loads.items():
        for m in PRINTED:
            req = m is PLA
            add("drive hub, 7 mm journal round the motor shaft", "torsion, interlayer shear", case, m.name, tube_torsion(ta, jd, 2 * N20_SHAFT_R), SHEAR * m.z, req)
            add(f"drive hub and front axle, {af:g} mm hex at the snap groove", "torsion, interlayer shear", case, m.name, tube_torsion(ta, P.V05_SNAP_CORE_D, 0.0), SHEAR * m.z, req)
            add("drive hub", "D-shaft flat bearing, pressed only", case, m.name, d_flat_bearing(ta, d_len), m.comp, False,
                "a press fit alone holds while driving but crushes at stall: the hub is glued on, see the epoxy bond row")
            add("LEGO-wheel axle end (printed cross)", "torsion, interlayer shear", case, m.name, cross_torsion(ta), SHEAR * m.z,
                False, "optional axle for LEGO wheels: under the running target and breaks at stall")
        add("wheel, printed TPU", "hex bore bearing", case, TPU.name, hex_bearing(ta, af, rim_len), TPU.comp, True)
        add("wheel, laser-cut birch discs", "hex bore embedment", case, BIRCH.name,
            hex_bearing(ta, af, P.V05_WOOD_WHEEL_DISCS * P.PLY_T), BIRCH.comp, True)
    add("drive hub", "epoxy bond on N20 shaft", "stall", "epoxy",
        ta_stall * 1000 / N20_SHAFT_R / (math.pi * 2 * N20_SHAFT_R * d_len), EPOXY_BOND_SHEAR, True)
    for m in PRINTED:
        req = m is PLA
        bend = round_bending(P.V05_WHEEL_PRESS_N * overhang, jd)
        add("drive hub and front axle, 7 mm journal at the wall", "bending, wheel pressed down", "abuse", m.name, bend, m.xy, req, f"{P.V05_WHEEL_PRESS_N:g} N on one wheel, {overhang:.1f} mm overhang")
        t_aux = aux_stall_nm()
        fa = tooth_force(t_aux, P.V05_PTO_TEETH)
        add(f"PTO gear {P.V05_PTO_TEETH}T", "tooth bending (Lewis)", "stall", m.name, lewis(fa, P.V05_PTO_TEETH, P.V05_GEAR_T), m.xy, req)
        add(f"add-on gear {P.V05_ADDON_GEAR_T}T", "tooth bending (Lewis)", "stall", m.name, lewis(fa, P.V05_ADDON_GEAR_T, P.V05_GEAR_T), m.xy, req)
        add("PTO clutch hub", "D-shaft flat bearing, pressed only", "stall", m.name, d_flat_bearing(t_aux, pto_len), m.comp, False,
            "glued on like the drive hubs, see the epoxy bond row")
    add("PTO clutch hub", "epoxy bond on N20 shaft", "stall", "epoxy",
        aux_stall_nm() * 1000 / N20_SHAFT_R / (math.pi * 2 * N20_SHAFT_R * pto_len), EPOXY_BOND_SHEAR, True)
    r_t = P.V05_TRACK_PITCH_R
    window_w = P.V05_TREAD_LUG_W + 2 * P.V05_TRACK_WINDOW_CLR
    band_a = (P.V05_TRACK_BAND_Y[1] - P.V05_TRACK_BAND_Y[0] - window_w) * P.V05_TRACK_BAND_T
    lug_base = P.V05_TREAD_LUG_FRAC[0] * 2 * math.pi / P.V05_TREAD_LUGS * (P.V05_WHEEL_D / 2 - P.V05_TREAD_H)
    track_loads = {"stall": ta_stall * 1000 / r_t, "run": traction_side_n(mass_g)}
    for case, tension in track_loads.items():
        ta = tension * r_t / 1000
        add("track band, printed TPU", "tension", case, TPU.name, tension / band_a, TPU.xy, True)
        strain = tension / band_a / TPU.e
        checks.append(Check("track band, printed TPU", f"stretch (lugs ride out above {TRACK_SKIP_STRAIN * 100:g} %)", case, TPU.name,
                            round(strain * 100, 2), TRACK_SKIP_STRAIN * 100, round(TRACK_SKIP_STRAIN / strain, 2), 1.0, strain <= TRACK_SKIP_STRAIN,
                            case == "run", "stress column is strain in %; at a jam the lugs may skip, which slips like a clutch"))
        f_lug = tension / TRACK_LUGS_SHARING
        add("wheel tread lug driving the band, TPU", "root shear", case, TPU.name, f_lug / (lug_base * P.V05_TREAD_LUG_W), SHEAR * TPU.xy, True)
        add("track band window edge, TPU", "bearing", case, TPU.name, f_lug / (P.V05_TRACK_BAND_T * window_w), TPU.comp, True)
    for m in PRINTED:
        add("drive hub, 7 mm journal at the wall", "bending, track tension at a jam", "stall", m.name, round_bending(track_loads["stall"] * track_overhang, jd), m.xy, m is PLA,
            f"{track_loads['stall']:.1f} N band pull on the rear wheel, {track_overhang:.1f} mm overhang")
    span = 2 * P.V05_WALL_Y0
    b, t = 60.0, P.PLY_T
    for m in (PLA, ABS, BIRCH):
        sig = 3 * P.V05_DECK_PRESS_N * span / (2 * b * t * t)
        defl = P.V05_DECK_PRESS_N * span ** 3 / (48 * m.e * b * t ** 3 / 12)
        add("deck plate", "bending, pressed in the middle", "abuse", m.name, sig, m.xy, m is not ABS,
            f"{P.V05_DECK_PRESS_N:g} N over a {span:.0f} mm span; deflection {defl:.2f} mm")
    # Pogo solder joints: spring push up is carried by the pad in compression; the risk is peel from sideways lug drag
    # when the motor is pushed into its clip. Drag = 0.5 x spring force, lever = lug bottom above the PCB.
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
    ln = P.v05_latch_numbers()
    pogo_n = 2 * dp["force_g"] * KGCM / 100
    leg_n = ta_stall * 1000 / P.N20_W + pogo_n
    for m in PRINTED:
        req = m is PLA
        add("motor clip latch tine", "bending across layers, pushed through the PCB slot", "assembly", m.name, m.e * ln["strain"], m.z, req,
            f"printed upright; each tine bends {ln['deflect']:.2f} mm over {ln['span']:.1f} mm to pass the slot")
        add("motor clip latch tines", "tension across layers", "stall", m.name, leg_n / (2 * P.V05_LATCH_TINE * P.V05_CLIP_LEG), m.z, req,
            f"{leg_n:.1f} N on one leg: stall reaction over the {P.N20_W:g} mm motor width plus {pogo_n:.2f} N from both pogos")
        add("motor clip latch barb", "root shear", "stall", m.name, leg_n / 2 / (ln["barb_h"] * P.V05_CLIP_LEG), SHEAR * m.z, req,
            f"square shoulder catching {ln['overlap']:.2f} mm of PCB")
    snap_rows(add, clutch_numbers(PLA)["hi_nm"])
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
        "materials": {m.name: asdict(m) for m in (PLA, ABS, TPU, BIRCH)},
        "checks": [asdict(c) for c in checks],
        "failed": [f"{c.part}: {c.mode} ({c.case}, {c.material}, SF {c.sf})" for c in failed],
        "not_required_below_target": [f"{c.part}: {c.mode} ({c.case}, {c.material}, SF {c.sf})" for c in checks if not c.required and not c.ok],
    }
