"""Remote v0: 2-part printable shell + D-pad cap, button caps, slider knob. Positions come from pcb/gen.py remote()."""
import os, sys, json
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, "exports")
sys.path.insert(0, os.path.join(HERE, "..", "pcb"))
import gen
R = gen.remote()
PCB_W, PCB_H = R["size"]
OUT_L, OUT_W, OUT_H, CORNER = 112.0, 58.0, 30.0, 10.0   # shell outside (x, y, z)
WALL, FLOOR, ROOF = 2.0, 2.0, 2.0
Z_SPLIT = 17.0                    # = PCB bottom
PCB_T = 1.6
Z_PCB_TOP = Z_SPLIT + PCB_T       # 18.6
TACT_H = 1.5                      # TS-1187A-B-A-B body height (datasheet 1.5 mm) -> switch top 20.1
LIP_H, LIP_T, FIT = 2.0, 1.0, 0.15
BATT = dict(l=58.0, w=31.5, h=15.0)   # 2xAA side-by-side holder envelope (ESTIMATE - check chosen holder)
BOSS_D, SCREW_CLR, SCREW_PILOT, CBORE_D, CBORE_H = 7.0, 3.4, 2.5, 6.2, 3.0
pos = {p.ref: (p.pos[0], -p.pos[1]) for p in R["parts"]}   # KiCad (y down) -> shell (y up)
holes = [(x, -y) for x, y in R["holes"]]
DPAD = ((pos["SW2"][0] + pos["SW3"][0]) / 2, (pos["SW4"][1] + pos["SW5"][1]) / 2)   # (-32, 0)
DPAD_ARM, DPAD_SPAN, DPAD_CLR = 8.4, 24.4, 0.3
BTN_BIG, BTN_SMALL = ["SW6", "SW7"], ["SW8", "SW9"]
LEDS = ["D1", "D2", "D3", "D4"]
SLIDE = pos["SW1"]
def rrect(l, w, r, h):
    return cq.Workplane("XY").rect(l, w).extrude(h).edges("|Z").fillet(r)
def shell_bottom():
    s = rrect(OUT_L, OUT_W, CORNER, Z_SPLIT)
    s = s.cut(rrect(OUT_L - 2 * WALL, OUT_W - 2 * WALL, CORNER - WALL, Z_SPLIT).translate((0, 0, FLOOR)))
    lip = rrect(OUT_L - 2 * WALL + 2 * LIP_T, OUT_W - 2 * WALL + 2 * LIP_T, CORNER - WALL + LIP_T, LIP_H).cut(
        rrect(OUT_L - 2 * WALL, OUT_W - 2 * WALL, CORNER - WALL, LIP_H)).translate((0, 0, Z_SPLIT))
    s = s.union(lip)
    for x, y in holes:
        boss = cq.Workplane("XY").center(x, y).circle(BOSS_D / 2).extrude(Z_SPLIT - FLOOR).translate((0, 0, FLOOR))
        s = s.union(boss)
        s = s.cut(cq.Workplane("XY").center(x, y).circle(SCREW_CLR / 2).extrude(Z_SPLIT + 1))
        s = s.cut(cq.Workplane("XY").center(x, y).circle(CBORE_D / 2).extrude(CBORE_H))
    # battery holder retaining ribs (L-shaped corners), 8 mm tall
    bl, bw = BATT["l"] + 1.0, BATT["w"] + 1.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (bl / 2 + 0.75), sy * (bw / 2 + 0.75)
            s = s.union(cq.Workplane("XY").center(cx, cy - sy * 3.5).rect(1.5, 8.5).extrude(8).translate((0, 0, FLOOR)))
            s = s.union(cq.Workplane("XY").center(cx - sx * 3.5, cy).rect(8.5, 1.5).extrude(8).translate((0, 0, FLOOR)))
    # wire notch in the battery ribs is not needed (open corners); label recess on the floor
    s = s.cut(cq.Workplane("XY").text("ROKENBOX", 7, -0.6, kind="bold").translate((0, -20, 0.6)).mirror("YZ"))
    return s
def shell_top():
    h = OUT_H - Z_SPLIT
    s = rrect(OUT_L, OUT_W, CORNER, h).translate((0, 0, Z_SPLIT))
    s = s.cut(rrect(OUT_L - 2 * WALL, OUT_W - 2 * WALL, CORNER - WALL, h - ROOF).translate((0, 0, Z_SPLIT)))
    # rebate for the bottom lip
    s = s.cut(rrect(OUT_L - 2 * WALL + 2 * (LIP_T + FIT), OUT_W - 2 * WALL + 2 * (LIP_T + FIT), CORNER - WALL + LIP_T, LIP_H + 0.2).translate((0, 0, Z_SPLIT)))
    s = s.edges(">Z").fillet(2.5)
    for x, y in holes:
        boss = cq.Workplane("XY").center(x, y).circle(BOSS_D / 2).extrude(OUT_H - ROOF - Z_PCB_TOP).translate((0, 0, Z_PCB_TOP))
        s = s.union(boss)
        s = s.cut(cq.Workplane("XY").center(x, y).circle(SCREW_PILOT / 2).extrude(OUT_H - ROOF - Z_PCB_TOP - 0.01).translate((0, 0, Z_PCB_TOP)))
    cut = lambda wp: wp.extrude(OUT_H + 1)
    # D-pad cross opening
    dx, dy = DPAD
    o = DPAD_SPAN + 2 * DPAD_CLR; a = DPAD_ARM + 2 * DPAD_CLR
    s = s.cut(cut(cq.Workplane("XY").center(dx, dy).rect(o, a))).cut(cut(cq.Workplane("XY").center(dx, dy).rect(a, o)))
    for r in BTN_BIG:
        s = s.cut(cut(cq.Workplane("XY").center(*pos[r]).circle(5.0)))
    for r in BTN_SMALL:
        s = s.cut(cut(cq.Workplane("XY").center(*pos[r]).circle(3.5)))
    for r in LEDS:
        s = s.cut(cut(cq.Workplane("XY").center(*pos[r]).circle(1.5)))
    s = s.cut(cut(cq.Workplane("XY").center(*SLIDE).rect(8.0, 3.6)))
    # top-surface labels (engraved)
    lab = [("CH", pos["SW8"][0], pos["SW8"][1] - 6.5), ("AUX", pos["SW9"][0], pos["SW9"][1] - 6.5), ("A", pos["SW6"][0] + 8, pos["SW6"][1]),
           ("B", pos["SW7"][0] + 8, pos["SW7"][1]), ("PWR", SLIDE[0], SLIDE[1] - 4.5)]
    for t, x, y in lab:
        s = s.cut(cq.Workplane("XY").text(t, 3.2, -0.5, kind="bold").translate((x, y, OUT_H)))
    return s
CAP_Z0 = Z_PCB_TOP + TACT_H + 0.2          # 20.3: bottom of nubs (0.2 mm above switch plunger)
CAP_TOP = OUT_H + 1.5                       # protrudes 1.5 mm
FLANGE_Z0, FLANGE_T = OUT_H - ROOF - 0.3 - 1.6, 1.6
def dpad_cap():
    span, arm = DPAD_SPAN, DPAD_ARM
    body_z0 = CAP_Z0 + 1.5
    c = cq.Workplane("XY").rect(span, arm).extrude(CAP_TOP - body_z0).union(cq.Workplane("XY").rect(arm, span).extrude(CAP_TOP - body_z0)).translate((0, 0, body_z0))
    c = c.union(cq.Workplane("XY").rect(span + 3, arm + 3).extrude(FLANGE_T).union(cq.Workplane("XY").rect(arm + 3, span + 3).extrude(FLANGE_T)).translate((0, 0, FLANGE_Z0)))
    for x, y in ((7.5, 0), (-7.5, 0), (0, 7.5), (0, -7.5)):
        c = c.union(cq.Workplane("XY").center(x, y).circle(1.6).extrude(1.5).translate((0, 0, CAP_Z0)))
    c = c.union(cq.Workplane("XY").circle(2.0).extrude(body_z0 - (Z_PCB_TOP + 0.6)).translate((0, 0, Z_PCB_TOP + 0.6)))  # pivot
    top = cq.Workplane("XY").rect(arm - 3, span - 6).extrude(0.6).union(cq.Workplane("XY").rect(span - 6, arm - 3).extrude(0.6))
    for ang, (x, y) in ((0, (0, 8.0)), (180, (0, -8.0)), (90, (-8.0, 0)), (270, (8.0, 0))):
        tri = cq.Workplane("XY").polyline([(-1.8, -1.2), (1.8, -1.2), (0, 1.4)]).close().extrude(0.6).rotate((0, 0, 0), (0, 0, 1), ang).translate((x, y, CAP_TOP - 0.6))
        c = c.cut(tri)
    return c
def button_cap(d, flange_d):
    c = cq.Workplane("XY").circle(d / 2).extrude(CAP_TOP - CAP_Z0).translate((0, 0, CAP_Z0))
    c = c.union(cq.Workplane("XY").circle(flange_d / 2).extrude(FLANGE_T).translate((0, 0, FLANGE_Z0)))
    return c.faces(">Z").edges().fillet(0.8)
SLIDE_ACT = dict(w=2.0, l=2.0, z_top=Z_PCB_TOP + 5.5)   # OS102011MS2Q actuator, ESTIMATE - check drawing
def slider_knob():
    z0 = SLIDE_ACT["z_top"] - 3.0
    k = cq.Workplane("XY").rect(3.0, 3.0).extrude(CAP_TOP - z0).translate((0, 0, z0))
    k = k.union(cq.Workplane("XY").rect(13.0, 7.0).extrude(FLANGE_T).translate((0, 0, FLANGE_Z0)))
    k = k.union(cq.Workplane("XY").rect(5.0, 5.0).extrude(FLANGE_Z0 - z0).translate((0, 0, z0)))
    k = k.cut(cq.Workplane("XY").rect(SLIDE_ACT["l"] + 0.2, SLIDE_ACT["w"] + 0.2).extrude(3.0).translate((0, 0, z0)))
    return k
def export(shape, name, step=True):
    cq.exporters.export(shape, os.path.join(EXP, name + ".stl"), tolerance=0.05, angularTolerance=0.2)
    if step:
        cq.exporters.export(shape, os.path.join(EXP, name + ".step"))
def at_print(shape, z0):
    """flip a cap so its top face is on the bed."""
    return shape.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, CAP_TOP))
if __name__ == "__main__":
    os.makedirs(EXP, exist_ok=True)
    bot, top = shell_bottom(), shell_top()
    export(bot, "remote_shell_bottom")
    export(top.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, OUT_H)), "remote_shell_top_print")   # roof on bed
    export(top, "remote_shell_top")
    dp = dpad_cap(); big = button_cap(9.4, 12.6); small = button_cap(6.4, 9.6); kn = slider_knob()
    export(at_print(dp, 0), "remote_dpad_cap"); export(at_print(big, 0), "remote_button_cap_10mm"); export(at_print(small, 0), "remote_button_cap_7mm")
    export(at_print(kn, 0), "remote_slider_knob")
    # placed copies for renders / assembly
    asm = cq.Assembly(name="remote_v0")
    asm.add(bot, name="shell_bottom", color=cq.Color(0.18, 0.5, 0.85)); asm.add(top, name="shell_top", color=cq.Color(0.95, 0.72, 0.05))
    placed = [("_rcap_dpad", dp.translate((DPAD[0], DPAD[1], 0)))]
    placed += [(f"_rcap_{r}", big.translate((*pos[r], 0))) for r in BTN_BIG] + [(f"_rcap_{r}", small.translate((*pos[r], 0))) for r in BTN_SMALL]
    placed += [("_rcap_slider", kn.translate((*SLIDE, 0)))]
    for n, sh in placed:
        export(sh, n, step=False); asm.add(sh, name=n.strip("_"), color=cq.Color(0.8, 0.15, 0.15))
    pcb = cq.Workplane("XY").rect(PCB_W, PCB_H).extrude(PCB_T).edges("|Z").fillet(R["corner"]).translate((0, 0, Z_SPLIT))
    for x, y in holes:
        pcb = pcb.cut(cq.Workplane("XY").center(x, y).circle(1.6).extrude(5).translate((0, 0, Z_SPLIT - 1)))
    mod = cq.Workplane("XY").center(pos["U4"][0], pos["U4"][1]).rect(9.5, 13.7).extrude(1.8).translate((0, 0, Z_PCB_TOP))  # Raytac AN54LQ-P05
    sw = cq.Workplane("XY")
    for r in [f"SW{i}" for i in range(2, 10)]:
        sw = sw.union(cq.Workplane("XY").center(*pos[r]).rect(5.1, 5.1).extrude(TACT_H).translate((0, 0, Z_PCB_TOP)))
    bat = cq.Workplane("XY").rect(BATT["l"], BATT["w"]).extrude(BATT["h"]).translate((0, 0, FLOOR))
    for n, sh in (("_rref_pcb", pcb), ("_rref_module", mod), ("_rref_switches", sw), ("_rref_battery", bat)):
        export(sh, n, step=False); asm.add(sh, name=n.strip("_"))
    asm.save(os.path.join(EXP, "remote_assembly.step"))
    # interference check shell vs internals
    rep = {}
    for n, sh in (("pcb", pcb), ("battery", bat), ("module", mod), ("switches", sw)):
        for sn, s in (("bottom", bot), ("top", top)):
            v = sh.intersect(s).val().Volume() if sh.intersect(s).vals() else 0
            if v > 1e-3:
                rep[f"{n}x{sn}"] = round(v, 3)
    for n, sh in placed:
        v = sh.intersect(top).val().Volume() if sh.intersect(top).vals() else 0
        if v > 1e-3:
            rep[f"{n}xtop"] = round(v, 3)
    json.dump(rep, open(os.path.join(EXP, "remote_interference.json"), "w"), indent=1)
    print("interference (mm^3):", rep)
