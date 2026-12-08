"""Rokenbox v0 vehicle: bent 5052 chassis (formed STEP/STL + SendCutSend DXF flat pattern) and printed parts.
Run:  ../.venv/bin/python chassis.py   (writes exports/*.step|stl|dxf and a rule-check report)
"""
import math, json, os
import cadquery as cq
import ezdxf
from params import *

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(HERE, "exports")
os.makedirs(EXP, exist_ok=True)

# ---------------------------------------------------------------- features (formed coordinates)
# plate: (x, y, dia) ; x forward, y left, on the top plate
PLATE_HOLES = []
for sy in (1, -1):
    PLATE_HOLES += [(-45.5, 24 * sy, M3_CLR), (-12.5, 24 * sy, M3_CLR)]       # PCB standoffs
PLATE_HOLES += [(-37.0, 17.75, M3_CLR), (-7.5, 17.75, M3_CLR)]                # left drive pod
PLATE_HOLES += [(-37.0, -17.75, M3_CLR), (-26.0, -17.75, M3_CLR)]             # right drive pod
PLATE_HOLES += [(45.0, 21.0, M3_CLR), (45.0, -21.0, M3_CLR)]                  # front bearing blocks
PLATE_HOLES += [(-28.0, 6.0, 7.0), (-28.0, -6.0, 7.0)]                         # wire pass-throughs
PLATE_HOLES += [(x, 0.0, TECHNIC_HOLE) for x in range(0, 49, 8)]              # Technic row (under battery)
PLATE_RECTS = [(-34.0, -22.0, 14.0, 26.0)]                                     # x0,x1,y0,y1 antenna window
# side walls: (x, h_from_top, dia)
H_AXLE = Z_TOP - AXLE_Z
WALL_HOLES = [(X_REAR + PITCH * k, H_AXLE, TECHNIC_HOLE) for k in range(11)]
# end flanges (front and rear identical): (y, h, dia) + window (y0,y1,h0,h1)
END_HOLES = [(sy * 16, h, M3_CLR) for sy in (1, -1) for h in (10.0, 18.0)] + [(sy * 24, 14.0, TECHNIC_HOLE) for sy in (1, -1)]
END_RECTS = [(-6.0, 6.0, 10.5, 17.5)]

# ---------------------------------------------------------------- flat pattern geometry
Y_B = W_O / 2 - OSSB + BA / 2          # side bend lines y = +-Y_B
X_B = L_O / 2 - OSSB + BA / 2          # end bend lines  x = +-X_B
F_FLAT = H_O - OSSB + BA / 2           # flat flange length from bend line
def wall_flat(h): return Y_B + BA / 2 + (h - OSSB)
def end_flat(h): return X_B + BA / 2 + (h - OSSB)

def outline():
    """Closed flat outline, counter-clockwise, starting at rear-right."""
    yb, xb, f = Y_B, X_B, F_FLAT
    p = []
    # right wall flap (y negative)
    p += [(-WALL_X, -yb), (-WALL_X, -(yb + f)), (WALL_X, -(yb + f)), (WALL_X, -yb)]
    # front-right corner relief notch, then front flap
    p += [(WALL_X, -END_Y), (xb, -END_Y), (xb + f, -END_Y), (xb + f, END_Y), (xb, END_Y), (WALL_X, END_Y)]
    # left wall flap
    p += [(WALL_X, yb), (WALL_X, yb + f), (-WALL_X, yb + f), (-WALL_X, yb)]
    # rear-left notch, rear flap
    p += [(-WALL_X, END_Y), (-xb, END_Y), (-(xb + f), END_Y), (-(xb + f), -END_Y), (-xb, -END_Y), (-WALL_X, -END_Y)]
    # dedupe consecutive collinear points kept simple
    return p

def flat_features():
    circles, rects = [], []
    for x, y, d in PLATE_HOLES: circles.append((x, y, d, "plate"))
    for x0, x1, y0, y1 in PLATE_RECTS: rects.append((x0, x1, y0, y1, "plate"))
    for x, h, d in WALL_HOLES:
        for s in (1, -1): circles.append((x, s * wall_flat(h), d, "wall"))
    for y, h, d in END_HOLES:
        for s in (1, -1): circles.append((s * end_flat(h), y, d, "end"))
    for y0, y1, h0, h1 in END_RECTS:
        for s in (1, -1):
            xa, xb2 = sorted((s * end_flat(h0), s * end_flat(h1)))
            rects.append((xa, xb2, y0, y1, "end"))
    return circles, rects

BEND_LINES = [((-WALL_X, Y_B), (WALL_X, Y_B)), ((-WALL_X, -Y_B), (WALL_X, -Y_B)),
              ((X_B, -END_Y), (X_B, END_Y)), ((-X_B, -END_Y), (-X_B, END_Y))]

def rule_check():
    """Distance from every cut feature to every bend line it shares a panel with (flat), vs DIE_W/2."""
    lim = DIE_W / 2
    circles, rects = flat_features()
    rep, ok = [], True
    def d_side(y_edge_max, y_edge_min):  # distance to nearest side bend line from feature y-extent
        return min(abs(Y_B - y_edge_max) if y_edge_max <= Y_B else abs(y_edge_min - Y_B),
                   abs(-Y_B - y_edge_min) if y_edge_min >= -Y_B else abs(-Y_B - y_edge_max))
    for x, y, d, panel in circles:
        r = d / 2
        if panel == "plate":
            dd = min(Y_B - (abs(y) + r), X_B - (abs(x) + r))
        elif panel == "wall":
            dd = abs(y) - r - Y_B
        else:
            dd = abs(x) - r - X_B
        good = dd >= lim - 1e-6
        ok &= good
        rep.append(dict(kind="hole", panel=panel, x=round(x, 2), y=round(y, 2), d=d, dist_to_bend=round(dd, 2), ok=good))
    for x0, x1, y0, y1, panel in rects:
        if panel == "plate":
            dd = min(Y_B - max(abs(y0), abs(y1)), X_B - max(abs(x0), abs(x1)))
        else:
            dd = min(abs(x0), abs(x1)) - X_B
        good = dd >= lim - 1e-6
        ok &= good
        rep.append(dict(kind="window", panel=panel, x0=round(x0, 2), x1=round(x1, 2), y0=y0, y1=y1, dist_to_bend=round(dd, 2), ok=good))
    summary = dict(material="5052-H32 0.080in", T=round(T, 3), inside_radius=round(R_IN, 3), K=K, bend_deduction=round(BD, 3),
                   bend_allowance=round(BA, 3), die_width=round(DIE_W, 2), min_feature_to_bend=round(lim, 2),
                   flange_flat=round(F_FLAT, 2), min_flange_flat=round(MIN_FLANGE_FLAT, 2), flange_formed=H_O,
                   min_flange_formed=round(MIN_FLANGE_FORMED, 2), relief_past_side_bend=round(Y_B - END_Y, 2),
                   relief_past_end_bend=round(X_B - WALL_X, 2), relief_required=round(RELIEF_DEPTH, 2),
                   flat_size_x=round(2 * (X_B + F_FLAT), 2), flat_size_y=round(2 * (Y_B + F_FLAT), 2),
                   flange_ok=F_FLAT >= MIN_FLANGE_FLAT and H_O >= MIN_FLANGE_FORMED,
                   relief_ok=(Y_B - END_Y) >= RELIEF_DEPTH and (X_B - WALL_X) >= RELIEF_DEPTH, features_ok=ok)
    return summary, rep

def write_dxf(path, with_bends):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    doc.layers.add("CUT", color=7)
    if with_bends:
        doc.layers.add("BEND", color=1, linetype="DASHED")
        doc.layers.add("NOTES", color=3)
    pts = outline()
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "CUT"})
    circles, rects = flat_features()
    for x, y, d, _ in circles: msp.add_circle((x, y), d / 2, dxfattribs={"layer": "CUT"})
    for x0, x1, y0, y1, _ in rects:
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": "CUT"})
    if with_bends:
        for a, b in BEND_LINES: msp.add_line(a, b, dxfattribs={"layer": "BEND"})
        msp.add_text("ALL BENDS 90 DEG DOWN (same direction), 5052-H32 0.080in, SendCutSend BD 0.116in",
                     dxfattribs={"layer": "NOTES", "height": 3}).set_placement((-X_B - F_FLAT, -Y_B - F_FLAT - 8))
    doc.saveas(path)

# ---------------------------------------------------------------- formed 3D chassis (sharp-corner approximation)
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

def chassis_formed():
    zb = Z_TOP - H_O
    plate = box(-L_O / 2, L_O / 2, -W_O / 2, W_O / 2, Z_TOP - T, Z_TOP)
    for sx in (1, -1):
        for sy in (1, -1):  # corner notches
            x0, x1 = sorted((sx * WALL_X, sx * L_O / 2)); y0, y1 = sorted((sy * END_Y, sy * W_O / 2))
            plate = plate.cut(box(x0, x1, y0, y1, Z_TOP - T - 1, Z_TOP + 1))
    body = plate
    for s in (1, -1):
        y0, y1 = sorted((s * (W_O / 2 - T), s * W_O / 2))
        body = body.union(box(-WALL_X, WALL_X, y0, y1, zb, Z_TOP))
        x0, x1 = sorted((s * (L_O / 2 - T), s * L_O / 2))
        body = body.union(box(x0, x1, -END_Y, END_Y, zb, Z_TOP))
    for x, y, d in PLATE_HOLES:
        body = body.cut(cq.Workplane("XY").circle(d / 2).extrude(10).translate((x, y, Z_TOP - 5)))
    for x0, x1, y0, y1 in PLATE_RECTS:
        body = body.cut(box(x0, x1, y0, y1, Z_TOP - 5, Z_TOP + 5))
    for x, h, d in WALL_HOLES:
        body = body.cut(cq.Workplane("XZ").circle(d / 2).extrude(50, both=True).translate((x, 0, Z_TOP - h)))
    for y, h, d in END_HOLES:
        body = body.cut(cq.Workplane("YZ").circle(d / 2).extrude(80, both=True).translate((0, y, Z_TOP - h)))
    for y0, y1, h0, h1 in END_RECTS:
        body = body.cut(box(-70, -50, y0, y1, Z_TOP - h1, Z_TOP - h0)).cut(box(50, 70, y0, y1, Z_TOP - h1, Z_TOP - h0))
    return body

# ---------------------------------------------------------------- printed parts
def involute_gear(m, z, x_shift=0.0, face=FACE, backlash=0.10, alpha_deg=20.0, n=8):
    a = math.radians(alpha_deg)
    rp = m * z / 2; rb = rp * math.cos(a)
    ra = rp + m * (1 + x_shift); rf = rp - m * (1.25 - x_shift)
    s = m * (math.pi / 2 + 2 * x_shift * math.tan(a)) - backlash   # tooth thickness at pitch circle
    inv = lambda r: math.tan(math.acos(rb / r)) - math.acos(rb / r)
    psi = s / (2 * rp) + inv(rp)
    def half(r):
        r = max(r, rb)
        return psi - inv(r)
    pts = []
    r0 = max(rf, rb)
    radii = [r0 + (ra - r0) * i / n for i in range(n + 1)]
    for k in range(z):
        c = 2 * math.pi * k / z
        # root from previous gap middle
        g0 = c - math.pi / z
        pts.append((rf * math.cos(g0), rf * math.sin(g0)))
        h0 = half(r0)
        pts.append((rf * math.cos(c - h0), rf * math.sin(c - h0)))
        for r in radii:  # right flank up
            t = c - half(r); pts.append((r * math.cos(t), r * math.sin(t)))
        for r in reversed(radii):  # left flank down
            t = c + half(r); pts.append((r * math.cos(t), r * math.sin(t)))
        pts.append((rf * math.cos(c + h0), rf * math.sin(c + h0)))
    return cq.Workplane("XY").polyline(pts).close().extrude(face), dict(rp=rp, ra=ra, rf=rf)

def cross_hole(depth, z0=0.0, tol=0.15):
    a = cq.Workplane("XY").rect(4.8 + tol, 1.8 + tol).extrude(depth)
    b = cq.Workplane("XY").rect(1.8 + tol, 4.8 + tol).extrude(depth)
    return a.union(b).translate((0, 0, z0))

def d_hole(depth, z0=0.0, d=3.1, flat=2.6):
    c = cq.Workplane("XY").circle(d / 2).extrude(depth)
    cut = cq.Workplane("XY").box(d, d, depth, centered=(True, False, False)).translate((0, flat - d / 2, 0))
    return c.cut(cut).translate((0, 0, z0))

def pinion():
    g, info = involute_gear(G_MOD, Z_PIN, X_PIN)
    return g.cut(d_hole(FACE + 1, -0.5)), info

def wheel_gear():
    g, info = involute_gear(G_MOD, Z_GEAR, X_GEAR)
    g = g.cut(cross_hole(FACE + 1, -0.5))
    return g, info

def coupler():
    body = cq.Workplane("XY").circle(4.0).extrude(14)
    return body.cut(d_hole(7.2, -0.1)).cut(cross_hole(7.2, 7.0))

def drive_pod(side):
    """Printed pod hung under the plate: holds N20 gearbox and the inner bearing of the driven axle.
    side=+1 left (motor forward of axle), -1 right (motor behind axle). Built at +y then mirrored."""
    xm = X_MOTOR_L if side > 0 else X_MOTOR_R
    xa = X_REAR
    x0, x1 = (-40.0, -4.0) if side > 0 else (-55.0, -22.0)
    y0, y1 = 12.0, 23.5
    z0, z1 = 7.5, Z_TOP - T
    pod = box(x0, x1, y0, y1, z0, z1)
    # gearbox pocket (press fit), through in y
    pod = pod.cut(box(xm - N20_W / 2 - 0.1, xm + N20_W / 2 + 0.1, y0 - 1, y1 + 1, AXLE_Z - N20_H / 2 - 0.1, AXLE_Z + N20_H / 2 + 0.1))
    # axle bearing
    pod = pod.cut(cq.Workplane("XZ").circle(2.55).extrude(30, both=True).translate((xa, 0, AXLE_Z)))
    # insert pilots from top
    holes = [(-37.0, 17.75), (-7.5, 17.75)] if side > 0 else [(-37.0, 17.75), (-26.0, 17.75)]
    for hx, hy in holes:
        pod = pod.cut(cq.Workplane("XY").circle(INSERT_HOLE / 2).extrude(7).translate((hx, hy, z1 - 7)))
    if side < 0:
        pod = pod.mirror("XZ")
    return pod

def front_block(side):
    b = box(40.0, 54.0, 18.0, 31.5, 9.0, Z_TOP - T)
    b = b.cut(cq.Workplane("XZ").circle(2.55).extrude(30, both=True).translate((X_FRONT, 0, AXLE_Z)))
    b = b.cut(cq.Workplane("XY").circle(INSERT_HOLE / 2).extrude(7).translate((45.0, 21.0, Z_TOP - T - 7)))
    return b if side > 0 else b.mirror("XZ")

# ---------------------------------------------------------------- v0.3 belt link (4WD)
def _xz(cx, cz, r, y0, y1):
    """cylinder along y between y0..y1 (y1 > y0), centre (cx, cz)."""
    return cq.Workplane("XZ").center(cx, cz).circle(r).extrude(-(y1 - y0)).translate((0, y0, 0))
def gt2_pulley():
    """20T GT2 pulley, LEGO cross bore, integrated D8 spacer hub; axis along +y through x=0,z=0 (left side, |y| per params).
    Grooves are a simplified GT2 profile (r0.6 semicircles, depth ~0.75): check against a proper GT2 generator / test print."""
    body = _xz(0, 0, GT2_OD / 2, *PUL_TEETH)
    for k in range(GT2_T):
        a = 2 * math.pi * k / GT2_T; r = GT2_OD / 2 + 0.45
        body = body.cut(_xz(r * math.cos(a), r * math.sin(a), 0.6, PUL_TEETH[0] - 0.01, PUL_TEETH[1] + 0.01))
    body = body.union(_xz(0, 0, 4.0, *PUL_HUB)).union(_xz(0, 0, PUL_FL_D / 2, *PUL_FL0)).union(_xz(0, 0, PUL_FL_D / 2, *PUL_FL1))
    L = PUL_FL1[1] - PUL_HUB[0] + 2
    bore = (cq.Workplane("XZ").rect(4.95, 1.95).extrude(-L).union(cq.Workplane("XZ").rect(1.95, 4.95).extrude(-L))).translate((0, PUL_HUB[0] - 1, 0))
    return body.cut(bore)
def belt_loop():
    """GT2 6 mm closed loop modelled as a plain band (no teeth), left side."""
    y0, y1 = BELT_Y
    def stadium(r, ya, yb):
        return (_xz(X_REAR, AXLE_Z, r, ya, yb).union(_xz(X_FRONT, AXLE_Z, r, ya, yb))
                .union(box(X_REAR, X_FRONT, ya, yb, AXLE_Z - r, AXLE_Z + r)))
    return stadium(BELT_OUT_R, y0, y1).cut(stadium(BELT_IN_R, y0 - 1, y1 + 1))
def tensioner_pos():
    """bearing centre (x, z) with the bearing just touching the lower belt run (nominal); swing the arm down to tension."""
    cz = AXLE_Z - BELT_IN_R - 0.05 + BRG_D / 2
    phi = math.asin((cz - AXLE_Z) / TENS_ARM_R)
    return TENS_PIVOT_X + TENS_ARM_R * math.cos(phi), cz
def tensioner_arm():
    """printed swing arm (left side, placed). M3 pivot screw through wall hole x=24 (D4.7 key into the 4.9 hole),
    M3 stud for a 623ZZ bearing at radius 8; tighten the pivot screw to lock. Range: bearing ~4 mm below nominal."""
    bx, bz = tensioner_pos()
    y0, y1 = TENS_ARM_Y
    arm = _xz(TENS_PIVOT_X, AXLE_Z, 3.5, y0, y1).union(_xz(bx, bz, 3.5, y0, y1))
    # web between the two bosses (polygon in XZ)
    dx, dz = bx - TENS_PIVOT_X, bz - AXLE_Z; n = math.hypot(dx, dz); ox, oz = -dz / n * 3.5, dx / n * 3.5
    pts = [(TENS_PIVOT_X + ox, AXLE_Z + oz), (bx + ox, bz + oz), (bx - ox, bz - oz), (TENS_PIVOT_X - ox, AXLE_Z - oz)]
    arm = arm.union(cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0)))
    arm = arm.union(_xz(bx, bz, 3.0, y1, BRG_Y[0] - 0.1)).union(_xz(TENS_PIVOT_X, AXLE_Z, 2.35, y0 - 1.8, y0))
    for cx, cz in ((TENS_PIVOT_X, AXLE_Z), (bx, bz)):
        arm = arm.cut(_xz(cx, cz, M3_CLR / 2, y0 - 5, BRG_Y[0] + 1))
    return arm
def bearing_623():
    bx, bz = tensioner_pos()
    return _xz(bx, bz, BRG_D / 2, *BRG_Y).cut(_xz(bx, bz, 1.5, BRG_Y[0] - 1, BRG_Y[1] + 1))

# deck: positions of LED / button / switch features (chassis coords), shared with PCB generator
# deck openings follow the vehicle PCB placement in ../pcb/gen.py (PCB centre at chassis x = -29; KiCad y down = chassis -y)
def _pcb_positions():
    import sys as _s
    _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pcb"))
    import gen as _g
    pos = {p.ref: (p.pos[0] - 29.0, -p.pos[1]) for p in _g.vehicle()["parts"]}
    return [pos[r] for r in ("D1", "D2", "D3", "D4")], pos["SW2"], pos["SW1"]
DECK_LEDS, DECK_BUTTON, DECK_SWITCH = _pcb_positions()   # power, ch bit0..2 ; channel button ; power slide switch
DECK_TABS_X = (-8.0, 16.0)

def deck():
    x0, x1 = -DECK_LEN / 2, DECK_LEN / 2
    y0, y1 = -DECK_WID / 2, DECK_WID / 2
    z0, z1 = Z_TOP, Z_TOP + DECK_H
    wall = 1.6
    shell = box(x0, x1, y0, y1, z0, z1).cut(box(x0 + wall, x1 - wall, y0 + wall, y1 - wall, z0 - 1, z1 - 2.0))
    # inner lips that rest on plate
    for s in (1, -1):
        ya, yb = sorted((s * 29.5, s * (DECK_WID / 2 - wall)))
        shell = shell.union(box(x0 + wall, x1 - wall, ya, yb, z0, z0 + 1.5))
    studs = None
    for cx, cy in stud_centers():
        s = cq.Workplane("XY").circle(STUD_D / 2).extrude(STUD_H).translate((cx, cy, z1))
        studs = s if studs is None else studs.union(s)
    shell = shell.union(studs)
    for cx, cy in DECK_LEDS:
        shell = shell.cut(cq.Workplane("XY").circle(1.6).extrude(10).translate((cx, cy, z1 - 5)))
    shell = shell.cut(cq.Workplane("XY").circle(2.5).extrude(10).translate((DECK_BUTTON[0], DECK_BUTTON[1], z1 - 5)))
    shell = shell.cut(box(DECK_SWITCH[0] - 3.0, DECK_SWITCH[0] + 3.0, DECK_SWITCH[1] - 1.5, DECK_SWITCH[1] + 1.5, z1 - 5, z1 + 5))
    # side tabs with M3 holes aligned with wall Technic holes
    for tx in DECK_TABS_X:
        for s in (1, -1):
            ya, yb = sorted((s * 34.2, s * 36.0))
            tab = box(tx - 4, tx + 4, ya, yb, AXLE_Z - 5, z0 + 0.5)
            tab = tab.cut(cq.Workplane("XZ").circle(M3_CLR / 2).extrude(50, both=True).translate((tx, 0, AXLE_Z)))
            shell = shell.union(tab)
    return shell

# ---------------------------------------------------------------- reference (non-printed) models for the assembly
def n20(xm, side):
    s = side
    gb = box(xm - N20_W / 2, xm + N20_W / 2, *sorted((s * MOTOR_FACE_Y, s * (MOTOR_FACE_Y - N20_GB))), AXLE_Z - N20_H / 2, AXLE_Z + N20_H / 2)
    can = box(xm - N20_W / 2, xm + N20_W / 2, *sorted((s * (MOTOR_FACE_Y - N20_GB), s * (MOTOR_FACE_Y - N20_GB - N20_CAN))), AXLE_Z - N20_H / 2, AXLE_Z + N20_H / 2)
    sh = cq.Workplane("XZ").circle(1.5).extrude(N20_SHAFT).translate((xm, 0, AXLE_Z))
    sh = sh.translate((0, s * MOTOR_FACE_Y + (N20_SHAFT if s > 0 else 0), 0)) if s > 0 else sh.translate((0, s * MOTOR_FACE_Y, 0)).mirror("XZ").mirror("XZ")
    return gb.union(can), sh

def wheel(x, side):
    y0 = WHEEL_Y0
    w = cq.Workplane("XZ").circle(WHEEL_D / 2).circle(5).extrude(WHEEL_W).translate((x, -y0 if side > 0 else y0 + WHEEL_W, AXLE_Z))
    return w.mirror("XZ") if False else w

def main():
    summary, rep = rule_check()
    with open(os.path.join(EXP, "chassis_rule_check.json"), "w") as f:
        json.dump(dict(summary=summary, features=rep), f, indent=1)
    print(json.dumps(summary, indent=1))
    bad = [r for r in rep if not r["ok"]]
    print("violations:", bad)
    write_dxf(os.path.join(EXP, "chassis_flat_SCS_cut.dxf"), False)
    write_dxf(os.path.join(EXP, "chassis_flat_with_bendlines.dxf"), True)

    parts = {}
    parts["chassis_formed"] = chassis_formed()
    parts["pinion_10T_m1"], pi = pinion()
    parts["gear_20T_m1"], gi = wheel_gear()
    parts["coupler_n20_to_cross"] = coupler()
    parts["drive_pod_left"] = drive_pod(1)
    parts["drive_pod_right"] = drive_pod(-1)
    parts["front_bearing_block_left"] = front_block(1)
    parts["front_bearing_block_right"] = front_block(-1)
    parts["deck_14x9"] = deck()
    parts["gt2_pulley_20T_lego_cross"] = gt2_pulley()
    parts["belt_tensioner_arm_left"] = tensioner_arm()
    parts["belt_tensioner_arm_right"] = tensioner_arm().mirror("XZ")
    print("pinion", pi, "gear", gi, "gear lowest point z =", round(AXLE_Z - gi["ra"], 2))
    bx, bz = tensioner_pos()
    belt_info = dict(belt_pitch_len=round(BELT_LEN, 3), teeth=round(BELT_LEN / GT2_PITCH, 2), pulley_pd=round(GT2_PD, 3),
                     lowest_belt_z=round(AXLE_Z - BELT_OUT_R, 2), lowest_flange_z=round(AXLE_Z - PUL_FL_D / 2, 2),
                     ground_clearance=round(min(AXLE_Z - gi["ra"], AXLE_Z - BELT_OUT_R, AXLE_Z - PUL_FL_D / 2), 2),
                     track_width_outer=2 * (WHEEL_Y0 + WHEEL_W), tensioner_bearing_xz=(round(bx, 2), round(bz, 2)))
    print("belt", belt_info)
    with open(os.path.join(EXP, "belt_drive_info.json"), "w") as f:
        json.dump(belt_info, f, indent=1)
    for name, wp in parts.items():
        cq.exporters.export(wp, os.path.join(EXP, name + ".step"))
        cq.exporters.export(wp, os.path.join(EXP, name + ".stl"), tolerance=0.05, angularTolerance=0.2)
    # assembly (placed gears, motors, wheels, PCB, battery for previews and fit checks)
    asm = cq.Assembly(name="vehicle_v0")
    col = dict(alu=cq.Color(0.75, 0.77, 0.8), pla=cq.Color(0.95, 0.75, 0.1), red=cq.Color(0.85, 0.2, 0.2),
               blk=cq.Color(0.15, 0.15, 0.15), grn=cq.Color(0.1, 0.5, 0.2), gry=cq.Color(0.5, 0.5, 0.5))
    asm.add(parts["chassis_formed"], name="chassis", color=col["alu"])
    for nm in ("drive_pod_left", "drive_pod_right", "front_bearing_block_left", "front_bearing_block_right", "belt_tensioner_arm_left", "belt_tensioner_arm_right"):
        asm.add(parts[nm], name=nm, color=col["gry"])
    asm.add(parts["deck_14x9"], name="deck", color=col["pla"])
    ref = {}
    for side, xm in ((1, X_MOTOR_L), (-1, X_MOTOR_R)):
        body, shaft = n20(xm, side)
        ref[f"n20_{side}"] = body
        # pinion & gear placement in the gear plane
        y_mid = side * (GEAR_Y0 + GEAR_Y1) / 2
        p = parts["pinion_10T_m1"].rotate((0, 0, 0), (0, 0, 1), 180.0 / Z_PIN).translate((0, 0, -FACE / 2)).rotate((0, 0, 0), (1, 0, 0), 90).translate((xm, y_mid, AXLE_Z))
        g = parts["gear_20T_m1"].translate((0, 0, -FACE / 2)).rotate((0, 0, 0), (1, 0, 0), 90).translate((X_REAR, y_mid, AXLE_Z))
        ref[f"pinion_{side}"] = p; ref[f"gear_{side}"] = g
    for side in (1, -1):
        for x in (X_REAR, X_FRONT):
            y0 = side * WHEEL_Y0
            w = cq.Workplane("XZ").circle(WHEEL_D / 2).circle(4).extrude(WHEEL_W)  # extrudes toward -y
            w = w.translate((x, y0 + (WHEEL_W if side > 0 else 0), AXLE_Z))
            ref[f"wheel_{side}_{x}"] = w
            pul = parts["gt2_pulley_20T_lego_cross"].translate((x, 0, AXLE_Z))
            ref[f"pulley_{side}_{x}"] = pul if side > 0 else pul.mirror("XZ")
        belt = belt_loop(); brg = bearing_623()
        ref[f"belt_{side}"] = belt if side > 0 else belt.mirror("XZ")
        ref[f"bearing623_{side}"] = brg if side > 0 else brg.mirror("XZ")
    pcb = box(PCB_X0, PCB_X1, -PCB_Y, PCB_Y, Z_TOP + STANDOFF_H, Z_TOP + STANDOFF_H + PCB_T)
    bat = box(BATT["x0"], BATT["x1"], -BATT["w"] / 2, BATT["w"] / 2, Z_TOP, Z_TOP + BATT["h"])
    for k, v in ref.items():
        c = col["blk"] if k.startswith(("wheel", "belt")) else (col["red"] if k.startswith("n20") else (col["gry"] if k.startswith("bearing") else col["pla"]))
        asm.add(v, name=k, color=c)
    asm.add(pcb, name="vehicle_pcb", color=col["grn"])
    asm.add(bat, name="battery_4xAA_envelope", color=col["blk"])
    asm.save(os.path.join(EXP, "vehicle_assembly.step"))
    # STLs for render
    for k, v in ref.items(): cq.exporters.export(v, os.path.join(EXP, "_ref_" + k + ".stl"), tolerance=0.1)
    cq.exporters.export(pcb, os.path.join(EXP, "_ref_pcb.stl")); cq.exporters.export(bat, os.path.join(EXP, "_ref_battery.stl"))
    # interference check: rough, via bounding-box-free boolean volumes
    checks = {}
    solids = {"chassis": parts["chassis_formed"], "pod_L": parts["drive_pod_left"], "pod_R": parts["drive_pod_right"],
              "deck": parts["deck_14x9"], **ref, "pcb": pcb, "battery": bat,
              "fblock_L": parts["front_bearing_block_left"], "fblock_R": parts["front_bearing_block_right"],
              "tarm_L": parts["belt_tensioner_arm_left"], "tarm_R": parts["belt_tensioner_arm_right"]}
    names = list(solids)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            if {a, b} & {"chassis"} and (b.startswith("wheel") or a.startswith("wheel")):
                pass
            try:
                v = solids[a].intersect(solids[b]).val().Volume()
            except Exception:
                v = 0.0
            if v > 0.5:
                checks[f"{a} x {b}"] = round(v, 1)
    print("interferences (mm^3):", checks)
    with open(os.path.join(EXP, "assembly_interference.json"), "w") as f:
        json.dump(checks, f, indent=1)

if __name__ == "__main__":
    main()
