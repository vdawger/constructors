"""Skateboard-only checks (2WD, tracked, 4WD): build, static interference, LED view, near-clearances, ground, wheels. Usage: python sk_checks.py"""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen"))
import build, scx
from build import *  # noqa
t0 = time.time()
PZ1_ = P.V05_PCB_Z1
fresh(SCRIPTS, DESIGNS, BUILD, REPORTS)
for name, s in (("skateboard", make.skateboard_script(True)), ("skateboard_tracked", make.skateboard_script(False, True)), ("skateboard_4wd", make.skateboard_script(False, False, True))):
    if name == "skateboard":
        asm.build_study(s)
    path = os.path.join(SCRIPTS, name + ".json"); s.dump(path)
    scx.run_script(path, save=os.path.join(DESIGNS, name + ".sc"), results=False)
    log(t0, f"built {name}: {len(s.cmds)} commands, {len(s.bodies)} bodies")
res = {"static": {}, "led_view": {}, "near": {}, "ground": {}}
sk, skt, sk4 = (os.path.join(DESIGNS, n + ".sc") for n in ("skateboard", "skateboard_tracked", "skateboard_4wd"))
for label, d in (("skateboard", sk), ("tracked skateboard", skt), ("4WD skateboard", sk4)):
    r = interf(d)
    res["static"][label] = {"count": r["count"], "hits": [(i["a"], i["b"], i.get("volume_mm3")) for i in r["interferences"]][:12], "unchecked": len(r.get("unchecked", []))}
    m = measure(d)
    lows = sorted((b["bbox"]["min"][2], b["name"]) for b in m["bodies"] if not b["name"].startswith(("wheel_", "sprocket_", "track_link_")))
    ys = [b["bbox"]["max"][1] for b in m["bodies"]]; xs = [(b["bbox"]["min"][0], b["bbox"]["max"][0]) for b in m["bodies"]]; zs = [b["bbox"]["max"][2] for b in m["bodies"]]
    res["ground"][label] = {"min_z": lows[0][0], "body": lows[0][1], "max_y": round(max(ys), 2), "x": [round(min(a for a, _ in xs), 2), round(max(b for _, b in xs), 2)], "max_z": round(max(zs), 2)}
    log(t0, f"static {label}: {r['count']} overlaps; {res['ground'][label]}")
for label, d in (("skateboard", sk), ("tracked skateboard", skt)):
    res["led_view"][label] = led_view(d, label.replace(" ", "_")); log(t0, f"led view {label}: {len(res['led_view'][label]['blocked'])} blocked")
DRIVE_POGOS_REAR = [f"pogo_{t}_{k}" for t in ("left", "right") for k in "ab"]
DRIVE_POGOS_FRONT = [f"pogo_front_{t}_{k}" for t in ("left", "right") for k in "ab"]
near = {
 "axles vs bearings, posts, walls and beam": (sk, ["drive_hub_left", "front_hub_left"], ["wheel_bearing_rear_left", "axle_post_left", "side_wall_left", "pcb", "front_beam", "motor_bridge_rear", "axle_washer_front_left"]),
 "motor bridge vs PCB and cells": (sk, ["motor_bridge_rear"], ["pcb", "cell_0", "cell_clip_0_left", "cell_clip_0_right", "led_0"]),
 "add-on motor and clutch hub vs front cell": (sk, ["n20_aux", "pto_clutch_hub", "pto_clutch_cap"], ["cell_2", "cell_clip_2_left", "cell_clip_2_right"]),
 "wheel hubs vs side wall": (sk, ["wheel_rear_left", "wheel_front_left"], ["side_wall_left"]),
 "drivetrain vs deck underside": (sk, ["deck"], ["drive_hub_left", "drive_hub_right", "aux_motor_cradle", "pto_gear%d" % P.V05_PTO_TEETH, "pto_clutch_hub", "pto_clutch_cap", "n20_left", "n20_aux", "cell_0", "motor_bridge_rear", "front_beam"]),
 "drive motors side by side, aux motor": (sk, ["n20_left", "n20_right"], ["n20_right", "n20_aux", "aux_motor_cradle", "pto_gear%d" % P.V05_PTO_TEETH, "pto_clutch_hub"]),
 "drive motors vs rear wall and controls": (sk, ["n20_left", "n20_right", "motor_bridge_rear"], ["end_wall_rear", "ch_button", "power_switch", "led_1"]),
 "drive shaft tips vs side walls": (sk, ["n20_left", "n20_right"], ["side_wall_left", "side_wall_right"]),
 "gearbox faces vs side walls": (sk, ["n20_left"], ["side_wall_left"]),
 "drive hub vs gearbox face": (sk, ["drive_hub_left"], ["n20_left"]),
 "cells vs side walls": (sk, ["cell_0", "cell_1", "cell_2"], ["side_wall_left", "side_wall_right"]),
 "aux pogo tips vs lugs, cradle, deck": (sk, ["pogo_aux_a", "pogo_aux_b"], ["n20_aux", "aux_motor_cradle", "deck", "pcb_radio"]),
 "aux pogos vs 4WD front motor and clip": (sk4, ["pogo_aux_a", "pogo_aux_b"], ["n20_front_left", "n20_front_right", "motor_bridge_front"]),
 "drive pogo tips vs lugs, clips, deck": (sk, DRIVE_POGOS_REAR, ["n20_left", "n20_right", "motor_bridge_rear", "deck", "pcb_radio", "aux_motor_cradle"]),
 "drive pogos left vs right pair": (sk, ["pogo_left_a", "pogo_left_b", "n20_left"], ["pogo_right_a", "pogo_right_b", "n20_right"]),
 "drive pogos vs cells": (sk, DRIVE_POGOS_REAR, ["cell_0", "cell_1", "cell_2"]),
 "4WD front drive pogo tips vs lugs, clips": (sk4, DRIVE_POGOS_FRONT, ["n20_front_left", "n20_front_right", "motor_bridge_front", "deck", "pogo_aux_a", "pogo_aux_b", "n20_aux"]),
 "track wheel teeth vs links": (skt, LINKS_LEFT, ["sprocket_rear_left", "sprocket_front_left"]),
 "track vs side wall and end walls": (skt, TRACK_LEFT, ["side_wall_left", "end_wall_rear", "end_wall_front", "deck"]),
}
_pg = P.V05_AUX_POGO
_comp = PZ1_ + _pg["free"] - (P.V05_PTO_Z - P.V05_LUG[1] / 2)
log(t0, f"aux pogo compression {_comp:.2f} mm of {_pg['free'] - _pg['barrel_top']:.1f} mm plunger travel; about {100 * _comp / _pg['working_drop']:.0f} g per pin at 100 g per {_pg['working_drop']} mm")
assert 0.5 <= _comp <= 2.0, "aux pogo compression out of range"
_dp = P.V05_DRIVE_POGO
_dcomp = PZ1_ + _dp["free"] - (P.V05_MOTOR_AXIS_Z - P.V05_LUG[1] / 2)
_dtol = 0.5
log(t0, f"drive pogo compression {_dcomp:.2f} mm of {_dp['travel']:.1f} mm travel; with motor height +-0.5 mm: {_dcomp - _dtol:.2f} to {_dcomp + _dtol:.2f} mm; about {_dp['force_g'] * _dcomp / _dp['force_at']:.0f} g per pin")
assert 0.0 < _dcomp - _dtol and _dcomp + _dtol <= _dp["travel"], "drive pogo compression out of travel"
assert 0.0 < _comp - _dtol and _comp + _dtol <= _pg["free"] - _pg["barrel_top"], "aux pogo compression out of travel with motor height tolerance"
for label, (d, bodies, against) in near.items():
    try:
        r = scx.exec_cmd(d, "inspect.clearance", {"bodies": bodies, "against": against, "nearest": 1})
        best = sorted((round(e["distance_mm"], 3), b, e["body"]) for b, lst in r.get("nearest", {}).items() for e in lst)
        res["near"][label] = {"overlaps": len(r.get("overlaps", [])), "nearest": best[:4]}
    except Exception as e:
        res["near"][label] = {"error": str(e)[:200]}
    log(t0, f"near {label}: {res['near'][label]}")
try:
    r = scx.exec_cmd(sk, "motion.interference", {"study": "Build skateboard", "budget_s": 240}, timeout=600)
    res["assembly_motion"] = {k: r.get(k) for k in ("clear", "pairs", "samples", "truncated", "stopped_at")}
    res["assembly_motion"]["collisions"] = r.get("collisions", [])[:8]
except Exception as e:
    res["assembly_motion"] = {"error": str(e)[:300]}
log(t0, f"assembly motion: {res['assembly_motion']}")
json.dump(res, open(os.path.join(REPORTS, "sk_checks.json"), "w"), indent=1, default=float)
log(t0, "done")
