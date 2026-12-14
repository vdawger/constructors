import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from typing import Dict, List, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import cadquery as cq  # noqa: E402

import analysis as A  # noqa: E402
import bom as BOM  # noqa: E402
import dump_bed as DB  # noqa: E402
import export_laser as EL  # noqa: E402
import geom as G  # noqa: E402
import interference as I  # noqa: E402
import linkage as L  # noqa: E402
import loader as LD  # noqa: E402
import params as P  # noqa: E402
import printed_parts as PP  # noqa: E402
import skateboard as S  # noqa: E402

BUILD = os.path.join(HERE, "build")
SCENE_STL = os.path.join(BUILD, "scene_stl")
PRINT_STL = os.path.join(HERE, "stl")
RENDERS = os.path.join(HERE, "renders")
REPORTS = os.path.join(HERE, "reports")
LASER = os.path.join(ROOT, "laser")
VIDEO_PARTS = os.path.join(ROOT, "video", "parts")

SK_CATEGORIES = {
    "deck": ("deck",),
    "belts": ("belt_left", "belt_right"),
    "wheels": ("wheel_front", "wheel_rear"),
    "pulleys": ("pulley_",),
    "battery": ("battery_4xAA",),
    "pcb": ("pcb",),
    "end walls": ("end_wall",),
    "upper walls": ("upper_wall",),
}
DESIGNED_TOUCH = {
    frozenset({"dump_bed", "dump_frame"}): "bed floor resting on the rails (stowed stop)",
    frozenset({"loader_level", "loader_frame"}): "O2 spacer bearing on the leveling link",
}
STRUCTURAL_PRINTS = ("drive_pod_left", "drive_pod_right", "front_bearing_block", "belt_spine_left", "belt_spine_right",
                     "deck_corner_block", "flange_nut_plate")


def rigid_group(name: str) -> str:
    if name.startswith("loader_"):
        if any(k in name for k in ("loader_arm_", "loader_hub_", "loader_horn_", "loader_cross_axle")):
            return "loader_rotor"
        if name.startswith("loader_bucket"):
            return "loader_bucket"
        if name.startswith("loader_level_link"):
            return "loader_level" + name[-5:]
        if name.startswith("loader_act_link"):
            return "loader_link" + name[-5:]
        if name == "loader_act_carriage":
            return "loader_carriage"
        return "loader_frame"
    if name.startswith("dump_"):
        if any(name.startswith(k) for k in ("dump_floor", "dump_side", "dump_front_wall", "dump_hinge_lug", "dump_lift_lug")):
            return "dump_bed"
        if name.startswith("dump_tailgate"):
            return "dump_gate"
        if name.startswith("dump_act_link"):
            return "dump_link" + name[-5:]
        if name == "dump_act_carriage":
            return "dump_carriage"
        return "dump_frame"
    return "skateboard"


def base_group(g: str) -> str:
    for k in ("loader_level", "loader_link", "dump_link"):
        if g.startswith(k):
            return k
    return g


def skateboard_flats() -> List[G.Flat]:
    out, seen = [], set()
    for b in S.wood_bodies():
        if b.flat and b.flat.name not in seen:
            seen.add(b.flat.name)
            out.append(b.flat)
    return out


def check_collisions(sk: Sequence[G.Body], addon: Sequence[G.Body]):
    allb = list(sk) + list(addon)
    n = len(sk)
    pairs = [(i, j) for i in range(len(allb)) for j in range(max(i + 1, n), len(allb))]
    return I.collisions(allb, pairs)


def gaps(sk: Sequence[G.Body], addon: Sequence[G.Body], reach: float = 8.0):
    rows = []
    allb = list(sk) + list(addon)
    bbs = [I._bb(b.shape, reach) for b in allb]
    for i, a in enumerate(addon):
        ia = len(sk) + i
        ga = rigid_group(a.name)
        for j, b in enumerate(allb):
            if j == ia or (j > len(sk) - 1 and j < ia):
                continue
            gb = rigid_group(b.name)
            if ga == gb:
                continue
            if not (a.moving or b.moving):
                continue
            if not I._overlap(bbs[ia], I._bb(b.shape, 0.0)):
                continue
            d = a.shape.distance(b.shape)
            if d < reach:
                rows.append((d, a.name, b.name, ga, gb))
    rows.sort()
    return rows


def category_gaps(sk: Sequence[G.Body], addon: Sequence[G.Body], cap: float = 25.0) -> Dict[str, Tuple[Tuple[float, str, str], Tuple[float, str, str]]]:
    out = {}
    for cat, keys in SK_CATEGORIES.items():
        targets = [b for b in sk if any(b.name.startswith(k) for k in keys)]
        best_any = (cap, "", "")
        best_mov = (cap, "", "")
        for t in targets:
            tb = I._bb(t.shape, cap)
            for a in addon:
                if not I._overlap(tb, I._bb(a.shape, 0.0)):
                    continue
                d = a.shape.distance(t.shape)
                if d < best_any[0]:
                    best_any = (d, a.name, t.name)
                if a.moving and d < best_mov[0]:
                    best_mov = (d, a.name, t.name)
        out[cat] = (best_any, best_mov)
    return out


def export_scene(name: str, bodies: Sequence[G.Body], cache: Dict[str, str]) -> List[Tuple[str, str, float]]:
    d = os.path.join(SCENE_STL, name)
    os.makedirs(d, exist_ok=True)
    items = []
    for b in bodies:
        key = f"{b.name}@{name}" if b.moving or b.group != "skateboard" else b.name
        path = cache.get(key)
        if path is None:
            path = os.path.join(d, b.name + ".stl")
            b.shape.exportStl(path, 0.06, 0.35)
            cache[key] = path
        items.append((path, b.color, 1.0))
    return items


def to_origin(shape: cq.Shape) -> cq.Shape:
    bb = shape.BoundingBox()
    return shape.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin))


def printed_catalog() -> Dict[str, Tuple[cq.Shape, Dict[str, int]]]:
    cat: Dict[str, Tuple[cq.Shape, Dict[str, int]]] = {}

    def add(pname: str, shape: cq.Shape, kit: str, qty: int = 1):
        if pname not in cat:
            cat[pname] = (shape, Counter())
        cat[pname][1][kit] += qty
    for name, shape, pname in PP.skateboard_printed():
        add(pname, shape, "skateboard")
    for kit, mod in (("loader", LD), ("dump", DB)):
        for b in mod.bodies(0.0):
            if b.kind == "printed" and b.print_name.startswith("act_"):
                add(b.print_name, b.shape, kit)
        for pname, shape, q in mod.printed_unique():
            add(pname, shape, kit, q)
        n = sum(sum(1 for h in f.holes if abs(h[2] - P.BUSHING_HOLE) < 1e-6) * f.qty for f in mod.flats())
        if kit == "loader":
            n -= 2
        add("flanged_bushing_m3", PP.pivot_bushing(), kit, n)
    return cat


def fmt_gap_table(rows, limit: int = 14) -> str:
    out = ["| Moving / add-on part | Nearest other part | Gap (mm) | Note |", "| --- | --- | ---: | --- |"]
    for d, a, b, ga, gb in rows[:limit]:
        note = ""
        if d < 0.02:
            note = DESIGNED_TOUCH.get(frozenset({base_group(ga), base_group(gb)}), "CONTACT: check")
        out.append(f"| `{a}` | `{b}` | {d:.2f} | {note} |")
    return "\n".join(out)


def interference_report(sk, results) -> str:
    lines = [f"# Interference report ({P.V04})", "",
             "Generated by `cad/build.py`. Solid-solid intersection volume above "
             f"{I.VOL_TOL} mm³ counts as a collision. Designed contacts (pinion on the N20 shaft, axles in cross bores, "
             "tensioner bearing preloading the belt, which is drawn undeflected) are skipped.", ""]
    hits = I.collisions(sk)
    lines += ["## Skateboard alone", "", f"Bodies: {len(sk)}. Collisions: {len(hits)}."]
    for h in hits:
        lines.append(f"- `{h.a}` x `{h.b}`: {h.volume:.3f} mm³")
    lines.append("")
    zmin = min(b.shape.BoundingBox().zmin for b in sk if not b.name.startswith("wheel_"))
    low = min((b for b in sk if not b.name.startswith("wheel_")), key=lambda b: b.shape.BoundingBox().zmin)
    lines += [f"Ground clearance (lowest non-wheel body): {zmin:.2f} mm (`{low.name}`). v0.3 was 4.2 mm; the belt's lowest point is {P.AXLE_Z - P.BELT_OUT_R:.2f} mm.", ""]
    for r in results:
        lines += [f"## {r['title']}", "", f"Poses checked: {', '.join(f'{t:.2f}' for t in r['steps'])} (0 = {r['t0']}, 1 = {r['t1']}).", ""]
        lines.append("| Pose | Collisions |")
        lines.append("| ---: | --- |")
        for t, hs in r["hits"]:
            lines.append(f"| {t:.2f} | {'none' if not hs else '; '.join(f'`{h.a}` x `{h.b}` {h.volume:.2f} mm³' for h in hs)} |")
        lines.append("")
        for label, key in ((r["t0"], "gaps0"), (r["t1"], "gaps1")):
            lines += [f"### Clearances at {label}", "",
                      "Closest skateboard feature to any add-on part (0.00 = a mounting face: saddle on the deck, plate on the end wall), and to the add-on's moving parts:", "",
                      "| Skateboard feature | Any add-on part (mm) | Part | Moving parts only (mm) | Part |", "| --- | ---: | --- | ---: | --- |"]

            def cell(v):
                d, a, _ = v
                return ("> %.0f" % d, "") if not a else ("%.2f" % d, f"`{a}`")
            for cat, (anyv, movv) in r[key]["cat"].items():
                c1, c2 = cell(anyv), cell(movv)
                lines.append(f"| {cat} | {c1[0]} | {c1[1]} | {c2[0]} | {c2[1]} |")
            lines += ["", "Smallest gaps between parts that move relative to each other:", "", fmt_gap_table(r[key]["rows"]), ""]
    return "\n".join(lines) + "\n"


def calcs_report(curves, idt, weights, counts) -> str:
    m6 = A.aux_motor()
    m48 = m6.scaled(P.PACK_V_SAG)
    e = A.screw_eff()
    lines = [f"# Actuator, ID and weight numbers ({P.V04})", "", "Generated by `cad/build.py` from the CAD (masses from solid volumes) and `cad/params.py`.", "",
             "## Assumptions", "",
             f"- Drive N20 100:1 datasheet class: {P.N20_STALL_KGCM_100} kg·cm stall, {P.N20_RPM_100:.0f} rpm, {P.N20_STALL_A} A stall at {P.N20_V_NOM:.0f} V (repo v0.3 numbers). "
             f"Gearbox efficiency {P.DRIVE_GB_EFF:.2f} gives a bare-motor stall torque of {A.base_motor_nm() * 1000:.2f} mN·m and {P.N20_RPM_100 * P.DRIVE_RATIO:.0f} rpm no-load.",
             f"- Aux motor: same N20 can with a {P.V05_MOTOR_RATIO:.0f}:1 gearbox (efficiency {P.V05_MOTOR_GB_EFF:.2f}): stall {m6.stall_nm * 1000:.1f} mN·m ({m6.stall_nm / A.KGCM:.3f} kg·cm), "
             f"{m6.noload_rpm:.0f} rpm no-load at 6 V; at a sagged {P.PACK_V_SAG} V pack: {m48.stall_nm * 1000:.1f} mN·m, {m48.noload_rpm:.0f} rpm. "
             f"No-load current {P.N20_NOLOAD_A} A (assumed), torque constant at the output {m6.kt * 1000:.1f} mN·m/A.",
             f"- Leadscrew: M3 x {P.ACT_LEAD} threaded rod, mean diameter {P.ACT_SCREW_MEAN_D} mm, lead angle {e['lead_angle_deg']:.2f}°, thread friction μ = {P.THREAD_MU} "
             f"(brass nut on steel, dry-ish), friction angle {e['phi_deg']:.1f}° → raising efficiency η = {e['eta_raise']:.3f}; "
             f"{'self-locking' if e['self_locking'] else 'NOT self-locking'} (friction angle > lead angle), so the add-on holds position with the motor off.",
             f"- Each of the two pin joints between carriage and load: {P.PIN_JOINT_EFF:.2f}. 623ZZ thrust friction μ = {P.BRG623_MU}.",
             f"- Wood {P.BIRCH_G_CM3} g/cm³ (birch plywood), PLA {P.PLA_G_CM3} g/cm³ x {P.PRINT_SOLIDITY} solidity for printed parts.",
             f"- U3 current cap {P.AUX_I_LIMIT} A per port. Rating: comfortable if peak current ≤ 50 % of the cap and peak torque ≤ 50 % of the sagged-pack stall torque; marginal up to 80 %; else over budget.",
             "", "Method: potential energy U(pose) = Σ m·g·z over every moving body (plus payload) at 21 poses; actuator force F = dU/dx (virtual work, x = carriage travel). "
             "Screw torque T = F·lead / (2π·η·η_pins²) + bearing drag. Motor current I = I0 + T/Kt. Speed from the linear torque-speed line at 4.8 V.", ""]
    for c, r, r2 in curves:
        lines += [f"## {c.name}", "",
                  f"- Moving mass (CAD): {c.moving_mass_g:.1f} g, payload {c.payload_g:.0f} g.",
                  f"- Stroke {r['stroke']:.1f} mm, raise time ≈ {r['time_48']:.1f} s at 4.8 V.",
                  f"- Peak actuator force {r['fmax']:.2f} N → peak screw torque {r['tmax'] * 1000:.2f} mN·m = {100 * r['frac6']:.0f} % of 6 V stall, {100 * r['frac48']:.0f} % of 4.8 V stall.",
                  f"- Peak current {r['imax']:.3f} A vs {P.AUX_I_LIMIT} A cap → current margin {r['margin_i']:.1f}x, torque margin {r['margin_t']:.1f}x (4.8 V): **{r['rating']}**.",
                  f"- Stress case, 2x payload ({2 * c.payload_g:.0f} g): {r2['fmax']:.2f} N, {r2['imax']:.3f} A, {100 * r2['frac48']:.0f} % of sagged stall: **{r2['rating']}**.",
                  f"- If a limit switch fails and the carriage stalls on a hard stop at 6.4 V: screw thrust ≈ {r['stall_thrust_n']:.0f} N (current ≈ stall, {P.N20_STALL_A * 6.4 / 6:.2f} A, below the {P.AUX_I_LIMIT} A cap).",
                  "", "| Pose | Angle (°) | Carriage x (mm) | Force (N) | Screw torque (mN·m) | Current (A) | Speed at 4.8 V (mm/s) |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for t, ang, x, f, tq, cur, v in r["rows"][::2]:
            lines.append(f"| {t:.2f} | {ang:.1f} | {x:.2f} | {f:.2f} | {tq * 1000:.2f} | {cur:.3f} | {v:.2f} |")
        lines.append("")
    lines += ["## ID resistor scheme", "",
              f"Vehicle: {P.ID_PULLUP_OHM / 1000:.0f} kΩ 1 % pull-up from 3V3 to the ID pin, read by the SAADC with VDD as reference (ratiometric, 12-bit). "
              "Add-on: one resistor from ID to GND inside the harness. Thresholds sit halfway between neighbours (in ratio).", "",
              "| Slot | R to GND | Voltage | ADC code | Band (codes) | 1 % worst-case error (codes) | Guard to nearest threshold (codes) |",
              "| --- | ---: | ---: | ---: | --- | ---: | ---: |"]
    for row in idt:
        r = row["r"]
        rs = "open" if r == float("inf") else ("0 Ω" if r == 0 else (f"{r / 1000:g} kΩ"))
        lines.append(f"| {row['name']} | {rs} | {row['v']:.3f} V | {row['code']} | {row['lo']:.0f}–{row['hi']:.0f} | {row['err_codes']:.0f} | {row['guard_codes']:.0f} |")
    lines += ["", "## Weight and part counts", "", "| Item | Mass (g) |", "| --- | ---: |"]
    for k, v in weights.items():
        lines.append(f"| {k} | {v:.1f} |")
    lines += ["", "| Kit | Wood parts (unique / total) | Sheets 300 x 300 | Printed parts (unique / total) |", "| --- | --- | ---: | --- |"]
    for k, v in counts.items():
        lines.append(f"| {k} | {v['wood_unique']} / {v['wood_total']} | {v['sheets']} | {v['print_unique']} / {v['print_total']} |")
    return "\n".join(lines) + "\n"


def bom_report(catalog, kits_info, rods) -> str:
    lines = [f"# Bill of materials ({P.V04})", "", "Generated by `cad/build.py`. Wood and printed counts come from the CAD; hardware is listed by hand in `cad/bom.py`. "
             "Part numbers are real where a standard or maker number exists. Anything marked generic or UNKNOWN still needs a supplier pick.", ""]
    for kit, title in (("skateboard", "Skateboard (wood default)"), ("loader", "Front loader add-on"), ("dump", "Dump bed add-on")):
        info = kits_info[kit]
        lines += [f"## {title}", "", f"Wood: {info['wood_total']} parts ({info['wood_unique']} unique) from 3 mm birch plywood on {info['sheets']} sheet(s) of 300 x 300 mm "
                  f"(`laser/sheets/{kit}_sheet*.svg|dxf`).", "", "Printed (PLA or PETG, 3 perimeters, 30 % infill):", ""]
        rows = {k: v[1][kit] for k, v in catalog.items() if v[1].get(kit)}
        lines += [BOM.counted(rows, BOM.PRINT_NOTES), "", "Hardware:", ""]
        hw = BOM.skateboard_hardware() if kit == "skateboard" else BOM.actuator_hardware(rods[kit]) + (BOM.loader_hardware() if kit == "loader" else BOM.dump_hardware())
        lines += [BOM.table(hw), ""]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="Rebuild Constructors v0.4 CAD outputs")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-gaps", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    for d in (BUILD, RENDERS, REPORTS, PRINT_STL):
        os.makedirs(d, exist_ok=True)
    if os.path.isdir(SCENE_STL):
        shutil.rmtree(SCENE_STL)

    sk = S.build()
    sk_flats = skateboard_flats()
    kit_flats = {"skateboard": sk_flats, "loader": LD.flats(), "dump": DB.flats()}
    for kit, fl in kit_flats.items():
        for f in fl:
            if not EL.fits_bed(f):
                raise SystemExit(f"{kit}/{f.name} does not fit the laser bed")
            if not f.solid_local().isValid():
                raise SystemExit(f"{kit}/{f.name} is not a valid solid")
    deck_holes = {(round(x, 3), round(y, 3)) for x, y, d in S.deck().holes if abs(d - P.TECHNIC_HOLE_PLY) < 1e-6}
    for x, y in list(P.LOADER_DECK_PINS) + list(P.DUMP_DECK_PINS):
        if (round(x, 3), round(y, 3)) not in deck_holes:
            raise SystemExit(f"deck has no Technic hole at ({x}, {y}) for an add-on locating pin")
    print(f"[{time.time() - t0:5.1f}s] geometry ok")

    results = []
    for title, mod, steps, t0n, t1n in (("Front loader", LD, P.LOADER_STEPS, "bucket on the ground", "arm fully raised, bucket dumped"),
                                        ("Dump bed", DB, P.DUMP_STEPS, "bed stowed on the rails", "bed tipped 50°")):
        ts = [i / (steps - 1) for i in range(steps)]
        hits = []
        for t in ts:
            hits.append((t, check_collisions(sk, mod.bodies(t))))
        r = {"title": title, "steps": ts, "t0": t0n, "t1": t1n, "hits": hits}
        for t, key in ((0.0, "gaps0"), (1.0, "gaps1")):
            ab = mod.bodies(t)
            r[key] = {"cat": category_gaps(sk, ab), "rows": [] if args.no_gaps else gaps(sk, ab)}
        results.append(r)
        print(f"[{time.time() - t0:5.1f}s] {title}: {sum(len(h) for _, h in hits)} collisions over {steps} poses")
    with open(os.path.join(REPORTS, "interference.md"), "w") as fh:
        fh.write(interference_report(sk, results))
    n_hits = len(I.collisions(sk)) + sum(len(h) for r in results for _, h in r["hits"])
    if n_hits:
        raise SystemExit(f"{n_hits} collisions, see cad/reports/interference.md")

    kits_laser = []
    for kit, fl in kit_flats.items():
        kits_laser.append(EL.export_kit(kit, fl, LASER))
    EL.preview_png(kits_laser, os.path.join(RENDERS, "laser_sheets.png"))
    print(f"[{time.time() - t0:5.1f}s] laser: " + ", ".join(f"{k['kit']} {k['parts']} parts on {len(k['sheets'])} sheet(s)" for k in kits_laser))

    catalog = printed_catalog()
    for pname, (shape, _) in catalog.items():
        to_origin(shape).exportStl(os.path.join(PRINT_STL, pname + ".stl"), 0.02, 0.2)
    print(f"[{time.time() - t0:5.1f}s] printed STLs: {len(catalog)}")

    curves = []
    for fn in (A.loader_curve, A.dump_curve):
        c1, c2 = fn(1.0), fn(2.0)
        curves.append((c1, A.evaluate(c1), A.evaluate(c2)))
    idt = A.id_table()
    sk_printed = [s for n, s, pn in PP.skateboard_printed() if pn in STRUCTURAL_PRINTS]
    v3_alu = A.stl_volume_mm3(os.path.join(VIDEO_PARTS, "chassis_formed.stl")) / 1000 * P.AL5052_G_CM3
    v3_deck = A.stl_volume_mm3(os.path.join(VIDEO_PARTS, "deck_14x9.stl")) / 1000 * P.PLA_G_CM3 * P.PRINT_SOLIDITY
    v3_pods = sum(A.stl_volume_mm3(os.path.join(VIDEO_PARTS, f)) for f in ("drive_pod_left.stl", "drive_pod_right.stl", "front_bearing_block_left.stl", "front_bearing_block_right.stl")) / 1000 * P.PLA_G_CM3 * P.PRINT_SOLIDITY
    wood_sk = A.flat_mass_g(sk_flats)
    pr_sk = A.printed_mass_g(sk_printed)
    weights = {
        "v0.4 skateboard wood (frame + deck)": wood_sk,
        "v0.4 printed structure (pods, spines, front blocks, corner blocks, nut plates)": pr_sk,
        "v0.4 total structure": wood_sk + pr_sk,
        "v0.3 bent 5052 aluminum tray (from chassis_formed.stl)": v3_alu,
        "v0.3 printed 14x9 deck (from deck_14x9.stl)": v3_deck,
        "v0.3 printed pods + front bearing blocks (from STLs)": v3_pods,
        "v0.3 total structure": v3_alu + v3_deck + v3_pods,
        "loader add-on, wood + printed (no motor/hardware)": sum(A.body_mass_g(b) for b in LD.bodies(0.0) if b.kind in ("wood", "printed")),
        "dump add-on, wood + printed (no motor/hardware)": sum(A.body_mass_g(b) for b in DB.bodies(0.0) if b.kind in ("wood", "printed")),
    }
    counts = {}
    for k in kits_laser:
        kit = k["kit"]
        rows = {pn: v[1][kit] for pn, v in catalog.items() if v[1].get(kit)}
        counts[kit] = {"wood_unique": k["unique"], "wood_total": k["parts"], "sheets": len(k["sheets"]),
                       "print_unique": len(rows), "print_total": sum(rows.values())}
    with open(os.path.join(REPORTS, "calcs.md"), "w") as fh:
        fh.write(calcs_report(curves, idt, weights, counts))
    rods = {"loader": LD.DRIVE.tail_a + P.ACT_TAIL_LEN - P.ACT_SCREW_A0, "dump": DB.DRIVE.tail_a + P.ACT_TAIL_LEN - P.ACT_SCREW_A0}
    with open(os.path.join(REPORTS, "bom.md"), "w") as fh:
        fh.write(bom_report(catalog, counts, rods))
    summary = {"counts": counts, "weights": weights, "rods_mm": rods,
               "curves": {c.name: {k: r[k] for k in ("fmax", "tmax", "imax", "frac6", "frac48", "rating", "time_48", "stroke", "stall_thrust_n", "margin_i", "margin_t")} for c, r, _ in curves},
               "curves_2x": {c.name: {k: r2[k] for k in ("fmax", "imax", "frac48", "rating")} for c, _, r2 in curves},
               "loader_pose_up_phi_deg": math.degrees(L.loader_pose(1.0).phi)}
    with open(os.path.join(REPORTS, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2, default=float)
    print(f"[{time.time() - t0:5.1f}s] reports written")

    if args.no_render:
        return
    cache: Dict[str, str] = {}
    sk_items = export_scene("skateboard", sk, cache)
    ld_up, db_up = LD.bodies(1.0), DB.bodies(1.0)
    ld0 = export_scene("loader_down", LD.bodies(0.0), cache)
    ld1 = export_scene("loader_up", ld_up, cache)
    db0 = export_scene("dump_down", DB.bodies(0.0), cache)
    db1 = export_scene("dump_up", db_up, cache)
    ld_ghost = [(p, c, 0.35) for (p, c, _), b in zip(ld1, ld_up) if b.moving]
    db_ghost = [(p, c, 0.35) for (p, c, _), b in zip(db1, db_up) if b.moving]
    ground = (-140.0, 170.0, -110.0, 110.0)
    scenes = [
        {"out": os.path.join(RENDERS, "skateboard_iso.png"), "items": sk_items, "pos": (1.0, -1.1, 0.75), "zoom": 1.25, "ground": ground,
         "title": f"Constructors {P.V04}: laser-cut birch skateboard", "subtitle": "10 tab-and-slot plywood parts, printed drivetrain, GT2 4WD belts, 130 mm track"},
        {"out": os.path.join(RENDERS, "loader_lowered.png"), "items": sk_items + ld0, "pos": (1.0, -1.1, 0.55), "zoom": 1.2, "ground": ground,
         "title": "Front loader: bucket lowered", "subtitle": "one aux N20 + M3 leadscrew slider-crank, passive leveling link"},
        {"out": os.path.join(RENDERS, "loader_raised.png"), "items": sk_items + ld1, "pos": (1.0, -1.1, 0.55), "zoom": 1.15, "ground": ground,
         "title": "Front loader: arm raised, bucket auto-dumped", "subtitle": f"arm {P.LOADER_ALPHA_UP_DEG - math.degrees(L.ALPHA_DOWN):.0f}° of travel, bucket tips {abs(summary['loader_pose_up_phi_deg']):.0f}° at the top"},
        {"out": os.path.join(RENDERS, "dump_stowed.png"), "items": sk_items + db0, "pos": (-0.9, -1.1, 0.6), "zoom": 1.2, "ground": ground,
         "title": "Dump bed: stowed", "subtitle": "bed rests on plywood rails; leadscrew carriage at the rear"},
        {"out": os.path.join(RENDERS, "dump_raised.png"), "items": sk_items + db1, "pos": (-0.9, -1.1, 0.6), "zoom": 1.1, "ground": ground,
         "title": f"Dump bed: tipped {P.DUMP_BETA_UP_DEG:.0f}°", "subtitle": "rear hinge on the rear flange, gravity tailgate"},
        {"out": os.path.join(RENDERS, "loader_side_travel.png"), "items": sk_items + ld0 + ld_ghost, "pos": (0.0, -1.0, 0.0),
         "parallel": True, "zoom": 1.05, "title": "Front loader travel (solid = lowered, ghost = raised)", "subtitle": "side view"},
        {"out": os.path.join(RENDERS, "dump_side_travel.png"), "items": sk_items + db0 + db_ghost, "pos": (0.0, -1.0, 0.0),
         "parallel": True, "zoom": 1.05, "title": "Dump bed travel (solid = stowed, ghost = tipped)", "subtitle": "side view"},
    ]
    man = os.path.join(BUILD, "render_manifest.json")
    with open(man, "w") as fh:
        json.dump(scenes, fh)
    subprocess.run([sys.executable, os.path.join(HERE, "renders.py"), man], check=True)
    print(f"[{time.time() - t0:5.1f}s] renders done")


if __name__ == "__main__":
    main()
