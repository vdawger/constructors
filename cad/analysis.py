import math
import struct
from dataclasses import dataclass
from typing import Callable, Dict, List, Sequence, Tuple

import geom as G
import linkage as L
import params as P

GRAV = 9.81
KGCM = 0.0980665


def density_g_mm3(b: G.Body) -> float:
    if b.kind == "wood":
        return P.BIRCH_G_CM3 / 1000
    if b.kind == "printed":
        return P.PLA_G_CM3 * P.PRINT_SOLIDITY / 1000
    if "axle" in b.name:
        return 1.05 / 1000
    if any(k in b.name for k in ("screw", "rod", "pin", "nut", "bearing")):
        return 7.9 / 1000
    return 0.0


def body_mass_g(b: G.Body) -> float:
    return b.shape.Volume() * density_g_mm3(b)


def stl_volume_mm3(path: str) -> float:
    with open(path, "rb") as fh:
        data = fh.read()
    n = struct.unpack_from("<I", data, 80)[0]
    vol = 0.0
    off = 84
    for _ in range(n):
        v = struct.unpack_from("<12f", data, off)
        a, b, c = v[3:6], v[6:9], v[9:12]
        vol += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        off += 50
    return abs(vol)


@dataclass
class Motor:
    stall_nm: float
    noload_rpm: float
    stall_a: float
    noload_a: float

    @property
    def kt(self) -> float:
        return self.stall_nm / (self.stall_a - self.noload_a)

    def scaled(self, v: float) -> "Motor":
        k = v / P.N20_V_NOM
        return Motor(self.stall_nm * k, self.noload_rpm * k, self.stall_a * k, self.noload_a)


def base_motor_nm() -> float:
    return P.N20_STALL_KGCM_100 * KGCM / (P.DRIVE_RATIO * P.DRIVE_GB_EFF)


def aux_motor() -> Motor:
    return Motor(base_motor_nm() * P.V05_MOTOR_RATIO * P.V05_MOTOR_GB_EFF, P.N20_RPM_100 * P.DRIVE_RATIO / P.V05_MOTOR_RATIO, P.N20_STALL_A, P.N20_NOLOAD_A)


def screw_eff() -> Dict[str, float]:
    lam = math.atan(P.ACT_LEAD / (math.pi * P.ACT_SCREW_MEAN_D))
    mu_p = P.THREAD_MU / math.cos(math.radians(30))
    phi = math.atan(mu_p)
    return {"lead_angle_deg": math.degrees(lam), "phi_deg": math.degrees(phi), "eta_raise": math.tan(lam) / math.tan(lam + phi),
            "self_locking": phi > lam, "lower_factor": math.tan(phi - lam) * P.ACT_SCREW_MEAN_D / 2 / 1000}


def screw_torque_nm(force_n: float) -> float:
    e = screw_eff()
    eta = e["eta_raise"] * P.PIN_JOINT_EFF ** 2
    t = abs(force_n) * (P.ACT_LEAD / 1000) / (2 * math.pi * eta)
    t += abs(force_n) * P.BRG623_MU * 0.00325
    return t


@dataclass
class LoadCurve:
    name: str
    t: List[float]
    angle_deg: List[float]
    carriage_x: List[float]
    force_n: List[float]
    moving_mass_g: float
    payload_g: float


def load_curve(name: str, build: Callable[[float], Sequence[G.Body]], pose_x: Callable[[float], float],
               pose_angle: Callable[[float], float], payload_point: Callable[[float], Tuple[float, float]],
               payload_g: float, n: int = 21) -> LoadCurve:
    ts = [i / (n - 1) for i in range(n)]
    energy = []
    xs = []
    mass = 0.0
    for t in ts:
        bodies = [b for b in build(t) if b.moving]
        u = 0.0
        m_tot = 0.0
        for b in bodies:
            m = body_mass_g(b)
            if m <= 0:
                continue
            u += m * b.shape.Center().z
            m_tot += m
        u += payload_g * payload_point(t)[1]
        energy.append(u / 1000 * GRAV / 1000)
        xs.append(pose_x(t))
        mass = m_tot
    forces = []
    for i in range(n):
        j0, j1 = max(0, i - 1), min(n - 1, i + 1)
        dx = (xs[j1] - xs[j0]) / 1000
        forces.append((energy[j1] - energy[j0]) / dx if abs(dx) > 1e-12 else 0.0)
    return LoadCurve(name, ts, [pose_angle(t) for t in ts], xs, forces, mass, payload_g)


def rate(i_a: float, frac_stall: float) -> str:
    if i_a <= 0.5 * P.AUX_I_LIMIT and frac_stall <= 0.5:
        return "comfortable"
    if i_a <= 0.8 * P.AUX_I_LIMIT and frac_stall <= 0.8:
        return "marginal"
    return "over budget"


def evaluate(curve: LoadCurve) -> Dict[str, object]:
    m6 = aux_motor()
    m48 = m6.scaled(P.PACK_V_SAG)
    rows = []
    t_total = 0.0
    for i, f in enumerate(curve.force_n):
        tq = screw_torque_nm(f)
        cur = m6.noload_a + tq / m6.kt
        n_rpm = m48.noload_rpm * max(0.0, 1 - tq / m48.stall_nm)
        v = n_rpm / 60 * P.ACT_LEAD
        rows.append((curve.t[i], curve.angle_deg[i], curve.carriage_x[i], f, tq, cur, v))
        if i:
            dx = abs(curve.carriage_x[i] - curve.carriage_x[i - 1])
            vm = 0.5 * (rows[i][6] + rows[i - 1][6])
            t_total += dx / vm if vm > 0 else float("inf")
    fmax = max(abs(r[3]) for r in rows)
    tmax = max(r[4] for r in rows)
    imax = max(r[5] for r in rows)
    frac6 = tmax / m6.stall_nm
    frac48 = tmax / m48.stall_nm
    e = screw_eff()
    stall_thrust = m6.scaled(6.4).stall_nm * 2 * math.pi * e["eta_raise"] / (P.ACT_LEAD / 1000)
    return {"rows": rows, "fmax": fmax, "tmax": tmax, "imax": imax, "frac6": frac6, "frac48": frac48,
            "rating": rate(imax, frac48), "time_48": t_total, "stroke": abs(curve.carriage_x[-1] - curve.carriage_x[0]),
            "stall_thrust_n": stall_thrust, "margin_i": P.AUX_I_LIMIT / imax, "margin_t": m48.stall_nm / tmax}


def loader_curve(scale: float = 1.0) -> LoadCurve:
    import loader as LD
    u, _, b0, b1, bt = LD._bucket_frame()
    cav = ((b0[0] + P.LOADER_BUCKET_LIP_X + bt[0]) / 3, (b1[1] + b1[1] + bt[1]) / 3)

    def payload(t: float):
        pose = L.loader_pose(t)
        p = L.rot_about(cav, P.LOADER_P_DOWN, pose.phi)
        return (p[0] + pose.p[0] - P.LOADER_P_DOWN[0], p[1] + pose.p[1] - P.LOADER_P_DOWN[1])
    return load_curve("front loader", LD.bodies, lambda t: L.loader_pose(t).carriage_x,
                      lambda t: math.degrees(L.loader_pose(t).alpha), payload, P.LOADER_PAYLOAD_G * scale)


def dump_curve(scale: float = 1.0) -> LoadCurve:
    import dump_bed as DB
    cu = P.DUMP_BED_LEN / 2
    cv = P.DUMP_FLOOR_ABOVE_H + P.PLY_T + 10.0

    def payload(t: float):
        return L.bed_point(cu, cv, L.dump_pose(t).beta)
    return load_curve("dump bed", DB.bodies, lambda t: L.dump_pose(t).carriage_x,
                      lambda t: math.degrees(L.dump_pose(t).beta), payload, P.DUMP_PAYLOAD_G * scale)


def id_table() -> List[Dict[str, object]]:
    vref = 3.3
    rp = P.ID_PULLUP_OHM
    out = []
    ratios = []
    for name, r in P.ID_TABLE:
        ratio = 1.0 if math.isinf(r) else r / (r + rp)
        ratios.append(ratio)
    for i, (name, r) in enumerate(P.ID_TABLE):
        ratio = ratios[i]
        lo = 0.0 if i == 0 else 0.5 * (ratios[i - 1] + ratio)
        hi = 1.0 if i == len(ratios) - 1 else 0.5 * (ratios[i + 1] + ratio)
        if math.isinf(r):
            err = 0.0
        else:
            rmin, rmax = r * (1 - P.ID_TOL), r * (1 + P.ID_TOL)
            pmin, pmax = rp * (1 - P.ID_TOL), rp * (1 + P.ID_TOL)
            err = max(abs(rmax / (rmax + pmin) - ratio), abs(rmin / (rmin + pmax) - ratio))
        guard = min(ratio - lo if i else 1.0, hi - ratio if i < len(ratios) - 1 else 1.0)
        out.append({"name": name, "r": r, "v": vref * ratio, "code": round(4095 * ratio), "lo": lo * 4095, "hi": hi * 4095,
                    "err_codes": err * 4095, "guard_codes": guard * 4095})
    return out


def flat_mass_g(flats: Sequence[G.Flat]) -> float:
    return sum(f.area_mm2() * P.PLY_T * f.qty for f in flats) / 1000 * P.BIRCH_G_CM3


def printed_mass_g(shapes) -> float:
    return sum(s.Volume() for s in shapes) / 1000 * P.PLA_G_CM3 * P.PRINT_SOLIDITY
