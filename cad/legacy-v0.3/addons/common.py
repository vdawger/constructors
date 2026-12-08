"""Shared helpers for the v0.3 add-ons (front loader, dump bed). Reads the base CAD (../chassis.py, ../params.py)
without changing it. All mm, chassis coordinates: x forward, y left, z up (ground z = 0).
2D angles in the XZ plane are CCW from +x toward +z (so 'front up' is positive)."""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import cadquery as cq
import chassis as base
from params import *   # noqa
EXP = os.path.join(HERE, "exports"); REN = os.path.join(HERE, "renders")
os.makedirs(EXP, exist_ok=True); os.makedirs(REN, exist_ok=True)
box, _xz = base.box, base._xz

# ---- add-on interface (end flange, from chassis.py END_HOLES / END_RECTS) -------------------------
FLANGE_X = L_O / 2                       # 58.0 outer face of the front flange (rear: -58)
IF_HOLES = [(sy * 16.0, Z_TOP - h) for sy in (1, -1) for h in (10.0, 18.0)]   # (y, z) M3, 32 x 8 pattern
IF_WINDOW = (-6.0, 6.0, Z_TOP - 17.5, Z_TOP - 10.5)                           # pigtail window y0,y1,z0,z1

# ---- shared aux drive: N20 + single-start worm (m0.8) + 30T sector gear (m0.8), self-locking ----------
WORM_M, WORM_RP, WORM_L = 0.8, 4.0, 10.0
SECTOR_Z = 30
SECTOR_RP = WORM_M * SECTOR_Z / 2         # 12.0
SECTOR_RA = SECTOR_RP + WORM_M            # 12.8
CENTER = SECTOR_RP + WORM_RP              # 16.0 worm axis to sector axis
SECTOR_FACE = 6.0
SWEEP_CLR_R = SECTOR_RA + 0.5             # keep fixed parts outside this radius where the sector sweeps

def worm():
    """single-start worm, axial pitch pi*m = 2.513, pitch radius 4 (lead angle 5.7 deg -> self-locking in PLA/PETG,
    friction coefficient ~0.2-0.3 > tan 5.7 = 0.10). Axis +z from 0 to WORM_L, D-bore for the N20 3 mm shaft."""
    pitch = math.pi * WORM_M; r0 = WORM_RP - 1.0; ro = WORM_RP + WORM_M
    helix = cq.Wire.makeHelix(pitch, WORM_L + 2 * pitch, r0)
    prof = cq.Workplane("XZ").polyline([(r0 - 0.3, -0.75), (ro, -0.3), (ro, 0.3), (r0 - 0.3, 0.75)]).close()
    th = prof.sweep(cq.Workplane().add(helix), isFrenet=True).translate((0, 0, -pitch))
    w = cq.Workplane("XY").circle(r0).extrude(WORM_L).union(th)
    w = w.intersect(cq.Workplane("XY").circle(ro + 1).extrude(WORM_L))
    return w.cut(base.d_hole(WORM_L - 1.5, -0.1))

def gear_xz(solid_xy, cx, cz, yc, face):
    """place a part built in XY (axis +z, extruded 0..face) so its axis runs along y centred on yc, at (cx, cz).
    Local XY angles become XZ angles (CCW from +x toward +z)."""
    return solid_xy.rotate((0, 0, 0), (1, 0, 0), 90).translate((cx, yc + face / 2, cz))

def sector(a0, a1, cross=True):
    """30T m0.8 sector gear, teeth between local angles a0..a1 (deg), solid hub with a LEGO cross hole. Built in XY."""
    g, info = base.involute_gear(WORM_M, SECTOR_Z, 0.0, face=SECTOR_FACE, backlash=0.12)
    R = 20.0; n = 24
    pts = [(0, 0)] + [(R * math.cos(math.radians(a0 + (a1 - a0) * i / n)), R * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    wedge = cq.Workplane("XY").polyline(pts).close().extrude(SECTOR_FACE)
    s = g.intersect(wedge).union(cq.Workplane("XY").circle(5.5).extrude(SECTOR_FACE))
    if cross:
        s = s.cut(base.cross_hole(SECTOR_FACE + 2, -1))
    return s

def lego_axle(xc, zc, y0, y1):
    """LEGO cross axle (rounded cross, 4.8 x 1.8) along y."""
    c = cq.Workplane("XZ").rect(4.8, 1.8).extrude(-(y1 - y0)).union(cq.Workplane("XZ").rect(1.8, 4.8).extrude(-(y1 - y0)))
    c = c.intersect(cq.Workplane("XZ").circle(2.4).extrude(-(y1 - y0)))
    return c.translate((xc, y0, zc))

def keyed_cross(xc, zc, y0, y1, tol=0.15):
    c = cq.Workplane("XZ").rect(4.8 + tol, 1.8 + tol).extrude(-(y1 - y0)).union(cq.Workplane("XZ").rect(1.8 + tol, 4.8 + tol).extrude(-(y1 - y0)))
    return c.translate((xc, y0, zc))

def n20_vertical(xc, yc, z_top):
    """N20 gearmotor, shaft up. Gearbox 12 (x) x 10 (y) x 9, can 15, D3 shaft 10. Returns body, shaft."""
    gb = box(xc - N20_W / 2, xc + N20_W / 2, yc - N20_H / 2, yc + N20_H / 2, z_top - N20_GB, z_top)
    can = box(xc - N20_W / 2, xc + N20_W / 2, yc - N20_H / 2, yc + N20_H / 2, z_top - N20_GB - N20_CAN, z_top - N20_GB)
    sh = cq.Workplane("XY").circle(1.5).extrude(N20_SHAFT).cut(box(-2, 2, 1.3, 2, -1, N20_SHAFT + 1)).translate((xc, yc, z_top))
    return gb.union(can), sh

def n20_pocket(xc, yc, z_top, clr=0.15, below=30.0):
    """pocket for n20_vertical: open at the bottom (motor slides up), stops at the gearbox face."""
    return box(xc - N20_W / 2 - clr, xc + N20_W / 2 + clr, yc - N20_H / 2 - clr, yc + N20_H / 2 + clr, z_top - below, z_top + 0.01)

SW_L, SW_T, SW_H = 12.8, 5.8, 6.5   # generic sub-miniature lever micro switch body (SS-5GL / KW10 class), est. envelope
def micro_switch(cx, cz, ang_deg, r_in=7.0):
    """switch body with its long axis radial (pointing from the sector axis at angle ang), centred on y = 0.
    The lever (not modelled) reaches toward the sector end face."""
    b = box(r_in, r_in + SW_L, -SW_T / 2, SW_T / 2, -SW_H / 2, SW_H / 2)
    return b.rotate((0, 0, 0), (0, -1, 0), ang_deg).translate((cx, 0, cz))

def rot_xz(wp, cx, cz, ang_deg):
    """rotate CCW in XZ (front up positive) about the y-parallel axis through (cx, cz)."""
    return wp.rotate((cx, 0, cz), (cx, -1, cz), ang_deg)

def polar(cx, cz, r, ang_deg):
    a = math.radians(ang_deg); return cx + r * math.cos(a), cz + r * math.sin(a)

def plate_xz(pts, y0, y1):
    """extrude an XZ polygon between y0 < y1."""
    return cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0))

def hull2(c1, r1, c2, r2, y0, y1):
    """2D hull of two circles (x,z) extruded along y."""
    (x1, z1), (x2, z2) = c1, c2
    dx, dz = x2 - x1, z2 - z1; d = math.hypot(dx, dz); a = math.atan2(dz, dx)
    b = math.acos((r1 - r2) / d)
    p = [(x1 + r1 * math.cos(a + b), z1 + r1 * math.sin(a + b)), (x2 + r2 * math.cos(a + b), z2 + r2 * math.sin(a + b)),
         (x2 + r2 * math.cos(a - b), z2 + r2 * math.sin(a - b)), (x1 + r1 * math.cos(a - b), z1 + r1 * math.sin(a - b))]
    return plate_xz(p, y0, y1).union(_xz(x1, z1, r1, y0, y1)).union(_xz(x2, z2, r2, y0, y1))

def interface_plate(sign, y_half=27.0, t=3.8, z0=8.0, z1=30.0, groove=True):
    """printed plate that bolts to an end flange (sign +1 front, -1 rear) with 4x M3 (32 x 8) and a pigtail path:
    the 6-pin JST-PH lead leaves the flange window and runs in a 3.5 mm groove on the plate's back face to y = -11."""
    xa, xb = FLANGE_X + 0.2, FLANGE_X + 0.2 + t
    if sign < 0: xa, xb = -xb, -xa
    p = box(xa, xb, -y_half, y_half, z0, z1)
    for y, z in IF_HOLES:
        p = p.cut(cq.Workplane("YZ").circle(M3_CLR / 2).extrude(30, both=True).translate((0, y, z)))
        # nut traps on the front face (M3 nut 5.5 AF, 2.6 deep)
        nx = xb - 2.6 if sign > 0 else xa
        p = p.cut(cq.Workplane("YZ").polygon(6, 6.35).extrude(2.65).translate((nx, y, z)))
    if groove:
        gx0, gx1 = (xa - 0.1, xa + 2.0) if sign > 0 else (xb - 2.0, xb + 0.1)
        p = p.cut(box(gx0, gx1, -11.5, 4.0, IF_WINDOW[2] + 0.3, IF_WINDOW[2] + 3.8))
        p = p.cut(box(xa - 1, xb + 1, -11.5, -8.0, IF_WINDOW[2] + 0.3, IF_WINDOW[2] + 3.8))
    return p

# ---- base vehicle solids (rebuilt from chassis.py functions; nothing written to ../exports) -------------
def vehicle_solids():
    s = {"chassis": base.chassis_formed(), "deck": base.deck(),
         "fblock_L": base.front_block(1), "fblock_R": base.front_block(-1),
         "pod_L": base.drive_pod(1), "pod_R": base.drive_pod(-1),
         "tarm_L": base.tensioner_arm(), "tarm_R": base.tensioner_arm().mirror("XZ"),
         "pcb": box(PCB_X0, PCB_X1, -PCB_Y, PCB_Y, Z_TOP + STANDOFF_H, Z_TOP + STANDOFF_H + PCB_T),
         "battery": box(BATT["x0"], BATT["x1"], -BATT["w"] / 2, BATT["w"] / 2, Z_TOP, Z_TOP + BATT["h"])}
    pul = base.gt2_pulley()
    for side in (1, -1):
        for x in (X_REAR, X_FRONT):
            w = cq.Workplane("XZ").circle(WHEEL_D / 2).circle(4).extrude(WHEEL_W).translate((x, side * WHEEL_Y0 + (WHEEL_W if side > 0 else 0), AXLE_Z))
            s[f"wheel_{side}_{x}"] = w
            p = pul.translate((x, 0, AXLE_Z)); s[f"pulley_{side}_{x}"] = p if side > 0 else p.mirror("XZ")
        b = base.belt_loop(); s[f"belt_{side}"] = b if side > 0 else b.mirror("XZ")
    return s

def vol(wp):
    try:
        return sum(v.Volume() for v in wp.solids().vals())
    except Exception:
        return 0.0

def clash(a, b):
    try:
        return vol(a.intersect(b))
    except Exception:
        return -1.0

def interference(moving, fixed, skip=(), tol=0.5):
    """pairwise intersection volumes (mm^3) of moving parts vs everything else and among themselves."""
    out = {}
    names = list(moving)
    allf = dict(fixed)
    for i, a in enumerate(names):
        for b in names[i + 1:] + list(allf):
            if (a, b) in skip or (b, a) in skip:
                continue
            other = moving.get(b, allf.get(b))
            v = clash(moving[a], other)
            if v > tol or v < 0:
                out[f"{a} x {b}"] = round(v, 1)
    return out

def export(name, wp, step=True):
    if step:
        cq.exporters.export(wp, os.path.join(EXP, name + ".step"))
    cq.exporters.export(wp, os.path.join(EXP, name + ".stl"), tolerance=0.05, angularTolerance=0.2)

def export_pose(prefix, parts):
    for k, v in parts.items():
        cq.exporters.export(v, os.path.join(EXP, f"_pose_{prefix}_{k}.stl"), tolerance=0.08, angularTolerance=0.3)

def com(wp):
    c = cq.Shape.centerOfMass(wp.val()) if len(wp.solids().vals()) == 1 else cq.Compound.makeCompound(wp.solids().vals()).Center()
    return c.x, c.y, c.z

# ---- motor model (estimates; see addons/README.md for the basis) -----------------------------------
N20 = dict(ratio=100, rpm_noload=150.0, stall_kgcm=1.75, i_stall=0.55, i_noload=0.06, v=6.0)  # 6 V 100:1, same SKU as the drive motors
WORM_EFF = 0.35          # printed single-start worm, est. (self-locking worms are < 50 % efficient)
WORM_RATIO = SECTOR_Z    # 30:1
def drive_numbers(torque_need_kgcm, travel_deg, n20=N20, eff=WORM_EFF, ratio=WORM_RATIO, i_limit=0.6):
    t_stall_out = n20["stall_kgcm"] * ratio * eff
    frac = min(1.0, torque_need_kgcm / t_stall_out)
    rpm_out = n20["rpm_noload"] * (1 - frac) / ratio
    i = n20["i_noload"] + (n20["i_stall"] - n20["i_noload"]) * frac
    t_travel = travel_deg / (rpm_out * 6.0) if rpm_out > 0 else float("inf")
    return dict(output_stall_kgcm=round(t_stall_out, 1), torque_need_kgcm=round(torque_need_kgcm, 2), load_fraction=round(frac, 3),
                output_rpm=round(rpm_out, 2), travel_s=round(t_travel, 2), current_running_A=round(i, 3),
                current_stall_A=n20["i_stall"], drv8833_limit_A=i_limit, stall_below_limit=n20["i_stall"] < i_limit,
                safety_factor=round(t_stall_out / max(torque_need_kgcm, 1e-6), 1))
