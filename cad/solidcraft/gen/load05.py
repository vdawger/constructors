import json
import math
import os
import subprocess
from typing import Callable, Dict, List, Tuple

import kin
import params as P
import scx

GRAV = 9.81
KGCM = 0.0980665
PRINTED_KEYS = ("hub", "horn", "spacer", "carriage", "clip", "gear_block", "tail_block", "peg", "axle", "pinion", "gear",
                "snap", "stud", "shaft", "housing", "bracket", "wheel_bearing", "post", "bridge", "beam", "cradle", "sprocket", "track_link", "clutch")
STEEL_KEYS = ("screw", "rod", "pin_m3", "bearing623", "nut", "washer")


def density_g_mm3(name: str, group: str) -> float:
    if any(k in name for k in STEEL_KEYS):
        return 7.9e-3
    if any(k in name for k in PRINTED_KEYS):
        return P.PLA_G_CM3 * P.PRINT_SOLIDITY / 1000
    return P.BIRCH_G_CM3 / 1000


def evaluate(design: str, out_json: str) -> List[dict]:
    subprocess.run([scx.CLI, "eval", design, "--json-out", out_json], check=True, capture_output=True)
    with open(out_json) as fh:
        return json.load(fh)["bodies"]


def to_world(pose: dict, p0: Tuple[float, float, float], pose0: dict) -> Tuple[float, float, float]:
    def inv_apply(pz, q):
        d = [q[i] - pz["origin"][i] for i in range(3)]
        return (sum(d[i] * pz["x"][i] for i in range(3)), sum(d[i] * pz["y"][i] for i in range(3)), sum(d[i] * pz["z"][i] for i in range(3)))
    loc = inv_apply(pose0, p0)
    return tuple(pose["origin"][i] + loc[0] * pose["x"][i] + loc[1] * pose["y"][i] + loc[2] * pose["z"][i] for i in range(3))


def motor():
    """Add-on screw drive at stall: aux motor shaft (same N20 50:1 model as the drive motors) through the 30T:13T chain."""
    base = P.N20_STALL_KGCM_100 * KGCM / (P.DRIVE_RATIO * P.DRIVE_GB_EFF)
    stall = base * P.V05_AUX_RATIO * P.V05_MOTOR_GB_EFF * P.V05_GEAR_CHAIN * P.V05_GEAR_EFF
    rpm = P.N20_RPM_100 * P.DRIVE_RATIO / P.V05_AUX_RATIO / P.V05_GEAR_CHAIN
    return stall, rpm, stall / (P.N20_STALL_A - P.N20_NOLOAD_A)


def screw_eta() -> float:
    lam = math.atan(P.ACT_LEAD / (math.pi * P.ACT_SCREW_MEAN_D))
    phi = math.atan(P.THREAD_MU / math.cos(math.radians(30)))
    return math.tan(lam) / math.tan(lam + phi)


def curve(design: str, study: str, groups: Dict[str, List[str]], moving: List[str], carriage: str, payload_comp: str,
          payload_pt: Tuple[float, float, float], payload_g: float, build: str, slide_eff: Callable[[float], float], samples: int = 21) -> dict:
    bodies = evaluate(design, os.path.join(build, "load_eval.json"))
    comp_of = {b: c for c, bs in groups.items() for b in bs}
    exp = scx.exec_cmd(design, "motion.export", {"study": study, "samples": samples})
    poses = [{p["occurrence"].split(":")[0]: p["pose"] for p in s["positions"]} for s in exp["samples"]]
    mass = 0.0
    items = []
    for b in bodies:
        c = comp_of.get(b["name"])
        if c in moving:
            m = b["volume_mm3"] * density_g_mm3(b["name"], c)
            mass += m
            items.append((c, m, tuple(b["center_of_mass"])))
    energy, xs = [], []
    for ps in poses:
        u = 0.0
        for c, m, com in items:
            u += m * to_world(ps[c], com, poses[0][c])[2]
        u += payload_g * to_world(ps[payload_comp], payload_pt, poses[0][payload_comp])[2]
        energy.append(u / 1e6 * GRAV)
        xs.append(ps[carriage]["origin"][0])
    stall, rpm, kt = motor()
    rows = []
    for i in range(len(xs)):
        j0, j1 = max(0, i - 1), min(len(xs) - 1, i + 1)
        dx = (xs[j1] - xs[j0]) / 1000
        f = (energy[j1] - energy[j0]) / dx if abs(dx) > 1e-12 else 0.0
        eta = screw_eta() * P.PIN_JOINT_EFF ** 2 * slide_eff(i / (len(xs) - 1))
        tq = abs(f) * P.ACT_LEAD / 1000 / (2 * math.pi * eta) + abs(f) * P.BRG623_MU * 0.00325
        rows.append((i / (len(xs) - 1), xs[i] - xs[0], f, tq, P.N20_NOLOAD_A + tq / kt))
    fmax = max(abs(r[2]) for r in rows)
    tmax = max(r[3] for r in rows)
    imax = max(r[4] for r in rows)
    sag = stall * P.V05_PACK_V_SAG / P.N20_V_NOM
    speed = rpm * P.V05_PACK_V_SAG / P.N20_V_NOM * P.ACT_LEAD / 60
    stroke = abs(xs[-1] - xs[0])
    return {"moving_mass_g": mass, "payload_g": payload_g, "stroke_mm": stroke, "screw_rpm_no_load_sag": rpm * P.V05_PACK_V_SAG / P.N20_V_NOM,
            "stroke_time_s_no_load": stroke / speed, "fmax_n": fmax, "tmax_mnm": tmax * 1000,
            "imax_a": imax, "frac_stall_sag": tmax / sag, "margin_i": P.AUX_I_LIMIT / imax,
            "rating": "comfortable" if imax <= 0.5 * P.AUX_I_LIMIT and tmax / sag <= 0.5 else ("marginal" if imax <= 0.8 * P.AUX_I_LIMIT else "over budget"),
            "rows": [[round(v, 4) for v in r] for r in rows]}


def loader_payload_point() -> Tuple[float, float, float]:
    x0, x1 = P.V05_LOADER_BUCKET_X
    z0 = P.V05_LOADER_BUCKET_Z0 + P.PLY_T
    return ((2 * x0 + x1) / 3, 0.0, (2 * z0 + P.V05_LOADER_BUCKET_TOP_Z) / 3 + P.V05_LIFT)


def dump_payload_point() -> Tuple[float, float, float]:
    return ((P.V05_DUMP_BED_X0 + P.V05_DUMP_BED_X1) / 2, 0.0, P.V05_DUMP_BED_Z0 + P.PLY_T + 10.0 + P.V05_LIFT)


def scoop_payload_point() -> Tuple[float, float, float]:
    foot = kin.scoop_foot()
    return (foot[0] + P.V05_COMBO_SCOOP_FLOOR_L / 2, 0.0, foot[1] + P.PLY_T + 8.0 + P.V05_LIFT)


def fork_payload_point() -> Tuple[float, float, float]:
    return ((P.V05_FORK_BAR_X1 + P.V05_FORK_TIP_X) / 2, 0.0, 10.0 + P.V05_LIFT)
