import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
ROOT = os.path.dirname(CAD)
sys.path.insert(0, os.path.join(HERE, "gen"))
sys.path.insert(0, CAD)

import asm  # noqa: E402
import dxf2svg  # noqa: E402
import laser  # noqa: E402
import linkage as L  # noqa: E402
import make  # noqa: E402
import params as P  # noqa: E402
import scx  # noqa: E402

SCRIPTS = os.path.join(HERE, "scripts")
DESIGNS = os.path.join(HERE, "designs")
BUILD = os.path.join(HERE, "build")
LASER = os.path.join(HERE, "laser")
STL = os.path.join(HERE, "stl")
RENDERS = os.path.join(HERE, "renders")
REPORTS = os.path.join(HERE, "reports")
VIDEO = os.path.join(ROOT, "video")
FFMPEG = "/opt/homebrew/bin/ffmpeg"

SKATE_COMPS = ["base_plate", "deck", "lower_wall_left", "lower_wall_right", "upper_wall_left", "upper_wall_right", "end_wall_front",
               "end_wall_rear", "bulkhead_front", "drive_left", "drive_right", "spine_left", "spine_right", "belt_left", "belt_right",
               "wheels_left", "wheels_right", "fixings", "electronics", "side_controls", "battery", "battery_door", "door_screw"]
MOVING = {"loader": ["loader_rotor", "loader_bucket", "loader_level_links", "loader_act_links", "loader_carriage"],
          "dump": ["dump_bed", "dump_tailgate", "dump_act_links", "dump_carriage"]}
LD_TRAVEL = math.degrees(L.ALPHA_UP - L.ALPHA_DOWN)
DB_TRAVEL = P.DUMP_BETA_UP_DEG


def designed_pairs():
    out = []
    for side in ("left", "right"):
        for pos in ("rear", "front"):
            ax = f"axle_{pos}_{side}"
            for other in (f"wheel_{pos}_{side}", f"pulley_{pos}_{side}", f"wheel_hub_{pos}_{side}", f"drive_pod_{side}",
                          f"belt_spine_{side}", f"front_bearing_block_{side}"):
                out.append([ax, other])
        out.append([f"axle_rear_{side}", f"gear20_{side}"])
        out.append([f"belt_{side}", f"bearing623_{side}"])
    return out


DESIGNED_NOTE = "LEGO cross axle seated in its cross bore, round bearing bore or wheel hub; tensioner bearing pressing the belt (belt drawn undeflected)"


def log(t0, msg):
    print(f"[{time.time() - t0:6.1f}s] {msg}", flush=True)


def build_designs(t0):
    for d in (SCRIPTS, DESIGNS, BUILD):
        os.makedirs(d, exist_ok=True)
    jobs = [("skateboard", make.skateboard_script(True)), ("vehicle_loader", make.vehicle_script("loader")),
            ("vehicle_dump", make.vehicle_script("dump"))]
    for name, s in jobs:
        if name == "skateboard":
            asm.build_study(s)
        elif name == "vehicle_loader":
            s.cmd("motion.study", name="Travel", steps=20, keys=[{"joint": "Loader arm", "points": [[0, 0], [20, round(LD_TRAVEL, 4)]]}])
        else:
            s.cmd("motion.study", name="Travel", steps=20, keys=[{"joint": "Bed hinge", "points": [[0, 0], [20, DB_TRAVEL]]}])
        s.cmd("motion.study", name="Door", steps=12, keys=[
            {"joint": "Door screw", "points": [[0, 0], [3, P.DOOR_SCREW_OUT], [12, P.DOOR_SCREW_OUT]]},
            {"joint": "Battery door", "index": 0, "points": [[0, 0], [3, 0], [6, -P.DOOR_SLIDE_BACK], [12, -P.DOOR_SLIDE_BACK]]},
            {"joint": "Battery door", "index": 1, "points": [[0, 0], [6, 0], [12, P.DOOR_DROP]]}])
        path = os.path.join(SCRIPTS, f"{name}.json")
        s.dump(path)
        scx.run_script(path, save=os.path.join(DESIGNS, f"{name}.sc"), results=False)
        log(t0, f"built {name}: {len(s.cmds)} commands, {len(s.bodies)} bodies")


def drive(design, joint, value, out):
    r = scx.exec_cmd(design, "joint.drive", {"joint": joint, "value": value}, save=out)
    if not r.get("moved", True) and value != 0:
        raise RuntimeError(f"{joint} did not move: {r.get('reason')}")
    return r


def measure(design):
    p = os.path.join(BUILD, "eval_tmp.json")
    subprocess.run([scx.CLI, "eval", design, "--json-out", p], check=True, capture_output=True)
    with open(p) as fh:
        return json.load(fh)


def interf(design, extra=None):
    params = {"exclude_pairs": designed_pairs(), "skip_within": None}
    if extra:
        params.update(extra)
    return scx.exec_cmd(design, "inspect.interference", params)


def checks(t0):
    os.makedirs(REPORTS, exist_ok=True)
    res = {"static": {}, "motion": {}, "ground": {}, "near": {}}
    sk = os.path.join(DESIGNS, "skateboard.sc")
    door_open = os.path.join(BUILD, "skateboard_door_open.sc")
    scx.exec_cmd(sk, "joint.drive", {"joint": "Door screw", "value": P.DOOR_SCREW_OUT}, save=door_open)
    r = scx.exec_cmd(door_open, "joint.drive", {"joint": "Battery door", "values": [-P.DOOR_SLIDE_BACK, P.DOOR_DROP, 0]}, save=door_open)
    res["door_drive"] = {"moved": r.get("moved"), "values": r.get("values"), "held": r.get("held")}
    ld = os.path.join(DESIGNS, "vehicle_loader.sc")
    ld_up = os.path.join(BUILD, "vehicle_loader_up.sc")
    drive(ld, "Loader arm", LD_TRAVEL, ld_up)
    db = os.path.join(DESIGNS, "vehicle_dump.sc")
    db_up = os.path.join(BUILD, "vehicle_dump_up.sc")
    drive(db, "Bed hinge", DB_TRAVEL, db_up)
    states = [("skateboard, door shut", sk), ("skateboard, door open (screw out, slid back 3 mm, dropped 20 mm)", door_open), ("loader lowered", ld), ("loader raised", ld_up),
              ("dump stowed", db), ("dump tipped 50 deg", db_up)]
    for label, d in states:
        r = interf(d)
        res["static"][label] = {"count": r["count"], "checked": r["checked"], "pairs_intersected": r["pairs_intersected"],
                                "pairs_excluded": r["pairs_excluded"], "unchecked": len(r.get("unchecked", [])),
                                "hits": [{"a": i["a"], "b": i["b"], "volume_mm3": i.get("volume_mm3")} for i in r["interferences"]]}
        m = measure(d)
        lows = sorted((b["bbox"]["min"][2], b["name"]) for b in m["bodies"] if not b["name"].startswith("wheel_"))
        res["ground"][label] = {"min_z": lows[0][0], "body": lows[0][1], "next": [[round(z, 3), n] for z, n in lows[1:4]]}
        log(t0, f"static {label}: {r['count']} overlaps, lowest {lows[0]}")
    for which, design, joint, travel in (("loader", ld, "Loader arm", LD_TRAVEL), ("dump", db, "Bed hinge", DB_TRAVEL)):
        mov = [f"{m}:1" for m in MOVING[which]]
        against = [f"{c}:1" for c in SKATE_COMPS + [f"{which}_frame"]]
        out = {}
        for label, params in (("moving vs vehicle and frame", {"study": "Travel", "occurrences": mov, "against": against, "budget_s": 1500}),
                              ("moving vs moving", {"study": "Travel", "occurrences": mov, "budget_s": 1500})):
            r = scx.exec_cmd(design, "motion.interference", params, timeout=4000)
            out[label] = {k: r.get(k) for k in ("clear", "pairs", "samples", "truncated", "stopped_at")}
            out[label]["collisions"] = r.get("collisions", [])
        res["motion"][which] = out
        log(t0, f"motion {which}: " + ", ".join(f"{k} clear={v['clear']}" for k, v in out.items()))
    r = scx.exec_cmd(sk, "motion.interference", {"study": "Door", "occurrences": ["battery_door:1", "door_screw:1"],
                                                 "against": [f"{c}:1" for c in SKATE_COMPS if c not in ("battery_door", "door_screw")], "budget_s": 900}, timeout=3000)
    res["motion"]["battery door open travel"] = {k: r.get(k) for k in ("clear", "pairs", "samples", "truncated")}
    res["motion"]["battery door open travel"]["collisions"] = r.get("collisions", [])
    log(t0, f"motion door clear={r.get('clear')}")
    near_specs = {
        "side controls vs dump bed (stowed)": (db, ["light_pipe_0", "light_pipe_3", "ch_plunger", "switch_knob"], ["dump_side_left", "dump_floor", "dump_rail_left"]),
        "side controls vs loader (lowered)": (ld, ["light_pipe_0", "light_pipe_3", "ch_plunger", "switch_knob"], ["loader_arm_left", "loader_tower_left", "loader_saddle", "loader_level_link_left"]),
        "side controls vs loader (raised)": (ld_up, ["light_pipe_0", "light_pipe_3", "ch_plunger", "switch_knob"], ["loader_arm_left", "loader_tower_left", "loader_saddle", "loader_level_link_left"]),
        "battery door (shut) vs drivetrain": (sk, ["battery_door", "door_screw_head"], ["belt_left", "belt_right", "wheel_rear_left", "wheel_front_left", "pulley_rear_left", "pulley_front_left", "drive_pod_left", "drive_pod_right", "n20_left", "n20_right", "front_bearing_block_left", "axle_front_left"]),
        "battery door (open) vs drivetrain": (door_open, ["battery_door", "door_screw_head"], ["belt_left", "belt_right", "wheel_rear_left", "wheel_front_left", "pulley_rear_left", "pulley_front_left", "drive_pod_left", "drive_pod_right", "n20_left", "n20_right", "front_bearing_block_left", "axle_front_left", "bulkhead_front"]),
        "battery cradle vs drivetrain and PCB": (sk, ["battery_cradle"], ["drive_pod_left", "drive_pod_right", "belt_spine_left", "belt_spine_right", "front_bearing_block_left", "bulkhead_front", "pcb", "pcb_parts", "lower_wall_left", "deck"]),
    }
    for label, (d, bodies, against) in near_specs.items():
        r = scx.exec_cmd(d, "inspect.clearance", {"bodies": bodies, "against": against, "nearest": 1})
        best = []
        for b, lst in r.get("nearest", {}).items():
            for e in lst:
                best.append((round(e["distance_mm"], 2), b, e["body"]))
        best.sort()
        res["near"][label] = {"overlaps": len(r.get("overlaps", [])), "nearest": best[:6]}
    with open(os.path.join(REPORTS, "checks.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=float)
    bad = [k for k, v in res["static"].items() if v["count"] or v["unchecked"]]
    for k, v in res["motion"].items():
        subs = [v] if "clear" in v else list(v.values())
        bad += [k for sv in subs if not sv["clear"] or sv["truncated"]]
    if bad or res["ground"]["skateboard, door shut"]["min_z"] < 4.0:
        raise SystemExit(f"checks failed: {bad}")
    return res


def lasers(t0):
    if os.path.isdir(LASER):
        shutil.rmtree(LASER)
    out = {}
    for kit, flats in laser.kits().items():
        pdir = os.path.join(LASER, "parts", kit)
        sdir = os.path.join(LASER, "sheets")
        os.makedirs(pdir, exist_ok=True)
        os.makedirs(sdir, exist_ok=True)
        s = laser.part_script(kit, flats, pdir)
        p = os.path.join(SCRIPTS, f"laser_parts_{kit}.json")
        s.dump(p)
        scx.run_script(p, results=False)
        for f in flats:
            dxf = os.path.join(pdir, f"{f.name}_x{f.qty}.dxf")
            dxf2svg.to_svg(dxf, dxf.replace(".dxf", ".svg"))
        sheets = []
        for name, s2, placed in laser.sheet_script(kit, flats, sdir, BUILD):
            p = os.path.join(SCRIPTS, f"laser_{name}.json")
            s2.dump(p)
            scx.run_script(p, results=False)
            dxf = os.path.join(sdir, f"{name}.dxf")
            dxf2svg.to_svg(dxf, dxf.replace(".dxf", ".svg"), size=(P.LASER_BED, P.LASER_BED))
            ents = dxf2svg.entities(dxf)
            x0, y0, x1, y1 = dxf2svg.bounds(ents)
            sheets.append({"name": name, "parts": len(placed), "bounds": [round(v, 2) for v in (x0, y0, x1, y1)],
                           "fits": x0 >= 0 and y0 >= 0 and x1 <= P.LASER_BED and y1 <= P.LASER_BED})
        out[kit] = {"unique": len(flats), "total": sum(f.qty for f in flats), "sheets": sheets,
                    "parts": {f.name: [round(v, 2) for v in f.bbox(laser.K)] for f in flats}}
        log(t0, f"laser {kit}: {out[kit]['total']} parts on {len(sheets)} sheet(s)")
    with open(os.path.join(REPORTS, "laser.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    return out


PRINTED_PREFIX = ("drive_pod_", "front_bearing_block_", "belt_spine_", "tensioner_arm_", "gear20_", "pinion10_", "pulley_", "wheel_hub_",
                  "flange_nut_plate_", "deck_corner_", "battery_cradle", "door_latch_block", "ch_plunger", "switch_knob", "light_pipe_")
PRINTED_UNIQUE = ["drive_pod_left", "drive_pod_right", "front_bearing_block_left", "belt_spine_left", "belt_spine_right", "tensioner_arm_left",
                  "gear20_left", "pinion10_left", "pulley_rear_left", "wheel_hub_rear_left", "flange_nut_plate_front", "deck_corner_fl",
                  "battery_cradle", "door_latch_block", "ch_plunger", "switch_knob", "light_pipe_0"]
LOADER_PRINTED = ["loader_hub_left", "loader_horn_left", "loader_o2_spacer_left", "loader_act_drive_block", "loader_act_coupler",
                  "loader_act_tail_block", "loader_act_carriage"]
DUMP_PRINTED = ["dump_tailgate_clip_left"]


def stls(t0):
    if os.path.isdir(STL):
        shutil.rmtree(STL)
    os.makedirs(os.path.join(STL, "printed"))
    os.makedirs(os.path.join(STL, "assemblies"))
    jobs = [(os.path.join(DESIGNS, "skateboard.sc"), PRINTED_UNIQUE), (os.path.join(DESIGNS, "vehicle_loader.sc"), LOADER_PRINTED),
            (os.path.join(DESIGNS, "vehicle_dump.sc"), DUMP_PRINTED)]
    written = []
    for design, bodies in jobs:
        cmds = []
        for b in bodies:
            path = os.path.join(STL, "printed", f"{b}.stl")
            cmds.append({"command": "file.export", "params": {"path": path, "bodies": [b], "chord": 0.02}})
            written.append(path)
        p = os.path.join(BUILD, "stl_job.json")
        with open(p, "w") as fh:
            json.dump({"commands": cmds}, fh)
        scx.run_script(p, design_in=design, results=False)
    for name, design in (("skateboard", os.path.join(DESIGNS, "skateboard.sc")), ("vehicle_loader_lowered", os.path.join(DESIGNS, "vehicle_loader.sc")),
                         ("vehicle_loader_raised", os.path.join(BUILD, "vehicle_loader_up.sc")), ("vehicle_dump_stowed", os.path.join(DESIGNS, "vehicle_dump.sc")),
                         ("vehicle_dump_tipped", os.path.join(BUILD, "vehicle_dump_up.sc"))):
        path = os.path.join(STL, "assemblies", f"{name}.stl")
        p = os.path.join(BUILD, "stl_job.json")
        with open(p, "w") as fh:
            json.dump({"commands": [{"command": "file.export", "params": {"path": path, "chord": 0.15}}]}, fh)
        scx.run_script(p, design_in=design, results=False)
        written.append(path)
    log(t0, f"STL: {len(written)} files")
    return written


def cam(target, yaw_deg, pitch_deg, dist, fov=0.5):
    return {"target": target, "yaw": math.radians(yaw_deg), "pitch": math.radians(pitch_deg), "distance": dist, "fov": fov}


def renders(t0):
    os.makedirs(RENDERS, exist_ok=True)
    sk = os.path.join(DESIGNS, "skateboard.sc")
    shots = [
        ("skateboard_iso.png", sk, cam([0, 0, 28], 35, 28, 420)),
        ("skateboard_iso_controls_side.png", sk, cam([0, 0, 28], 145, 24, 420)),
        ("side_controls_closeup.png", sk, cam([-28, 34, 44], 180, 8, 120)),
        ("battery_door_shut_bottom.png", sk, cam([18, 0, 15], 30, -55, 330)),
        ("battery_door_open_bottom.png", os.path.join(BUILD, "skateboard_door_open.sc"), cam([18, 0, 15], 30, -55, 330)),
        ("loader_lowered.png", os.path.join(DESIGNS, "vehicle_loader.sc"), cam([30, 0, 40], 140, 22, 520)),
        ("loader_raised.png", os.path.join(BUILD, "vehicle_loader_up.sc"), cam([30, 0, 55], 140, 22, 560)),
        ("dump_stowed.png", os.path.join(DESIGNS, "vehicle_dump.sc"), cam([-10, 0, 45], 215, 22, 520)),
        ("dump_tipped.png", os.path.join(BUILD, "vehicle_dump_up.sc"), cam([-20, 0, 70], 215, 20, 600)),
        ("loader_side_lowered.png", os.path.join(DESIGNS, "vehicle_loader.sc"), cam([30, 0, 50], 180, 0, 600, 0.0)),
        ("loader_side_raised.png", os.path.join(BUILD, "vehicle_loader_up.sc"), cam([30, 0, 50], 180, 0, 600, 0.0)),
        ("dump_side_stowed.png", os.path.join(DESIGNS, "vehicle_dump.sc"), cam([-15, 0, 70], 180, 0, 600, 0.0)),
        ("dump_side_tipped.png", os.path.join(BUILD, "vehicle_dump_up.sc"), cam([-15, 0, 70], 180, 0, 600, 0.0)),
    ]
    for kit in ("skateboard", "loader", "dump"):
        for f in sorted(os.listdir(BUILD)):
            if f.startswith(f"{kit}_sheet") and f.endswith(".sc"):
                shots.append((f.replace(".sc", ".png"), os.path.join(BUILD, f), cam([150, 150, 0], 0, 89.9, 420, 0.0)))
    for name, design, camera in shots:
        scx.snapshot(design, os.path.join(RENDERS, name), 1600, 1100 if "sheet" not in name else 1600, camera=camera, extra=["--no-axes"])
    log(t0, f"renders: {len(shots)}")
    return [s[0] for s in shots]


def frames_to_mp4(frames_dir, mp4, fps, title=None):
    vf = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    if title:
        vf += (",drawtext=fontfile=/System/Library/Fonts/Helvetica.ttc:text='" + title.replace(":", "\\:").replace("'", "") +
               "':x=28:y=24:fontsize=30:fontcolor=0x1f1f24:box=1:boxcolor=white@0.7:boxborderw=8")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(frames_dir, "frame-%04d.png"),
                    "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", mp4], check=True)


def video(t0, width=1280, height=800, fps=20):
    os.makedirs(VIDEO, exist_ok=True)
    clips = []
    sk = os.path.join(DESIGNS, "skateboard.sc")
    ld = os.path.join(DESIGNS, "vehicle_loader.sc")
    db = os.path.join(DESIGNS, "vehicle_dump.sc")
    n = len(asm.BUILD_ORDER)
    total = (n + 3) * asm.STEPS_PER_PART
    ld_study = {"name": "Attach and lift", "steps": 120, "keys": [
        {"joint": "Loader attach", "points": [[0, 120], [30, 0], [120, 0]]},
        {"joint": "Loader arm", "points": [[0, 0], [40, 0], [75, round(LD_TRAVEL, 4)], [85, round(LD_TRAVEL, 4)], [120, 0]]}]}
    db_study = {"name": "Attach and tip", "steps": 120, "keys": [
        {"joint": "Dump attach", "points": [[0, 90], [30, 0], [120, 0]]},
        {"joint": "Bed hinge", "points": [[0, 0], [40, 0], [75, DB_TRAVEL], [85, DB_TRAVEL], [120, 0]]}]}
    plan = [
        ("1_skateboard_assembly", sk, None, "Build skateboard", total * 3 + 1, cam([0, 0, 30], 35, 26, 520),
         "1 - Skateboard: tab-and-slot plywood, printed drivetrain, wheels, belts, battery, deck"),
        ("2_front_loader", ld, ld_study, "Attach and lift", 201, cam([30, 0, 45], 140, 20, 620),
         "2 - Front loader: bolts to the front flange, one aux N20 lifts and auto-dumps"),
        ("3_dump_bed", db, db_study, "Attach and tip", 201, cam([-15, 0, 60], 215, 20, 640),
         "3 - Dump bed: rear hinge on the rear flange, tips 50 degrees"),
    ]
    for name, design, study, study_name, samples, camera, title in plan:
        d = design
        if study:
            d = os.path.join(BUILD, f"{name}.sc")
            scx.exec_cmd(design, "motion.study", study, save=d)
        frames = os.path.join(BUILD, "frames", name)
        if os.path.isdir(frames):
            shutil.rmtree(frames)
        os.makedirs(frames)
        p = os.path.join(BUILD, "anim_job.json")
        with open(p, "w") as fh:
            json.dump({"commands": [{"command": "motion.export_animation", "params": {
                "study": study_name, "path": frames, "samples": samples, "width": width, "height": height, "camera": camera,
                "grid": True, "axes": False}}]}, fh)
        scx.run_script(p, design_in=d, results=False, timeout=7200)
        mp4 = os.path.join(VIDEO, f"constructors_v041_{name}.mp4")
        frames_to_mp4(frames, mp4, fps, title)
        clips.append(mp4)
        log(t0, f"video {name}: {samples} frames")
    lst = os.path.join(BUILD, "concat.txt")
    with open(lst, "w") as fh:
        fh.write("".join(f"file '{c}'\n" for c in clips))
    full = os.path.join(VIDEO, "constructors_v041_assembly.mp4")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", full], check=True)
    clips.append(full)
    info = {}
    for c in clips:
        r = subprocess.run(["/opt/homebrew/bin/ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,nb_frames,r_frame_rate",
                            "-of", "json", c], capture_output=True, text=True)
        info[os.path.basename(c)] = json.loads(r.stdout)
    with open(os.path.join(REPORTS, "video.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    return info


def loads(t0):
    import load041
    out = {}
    for which, study_comp, payload_comp, pt, g in (
            ("loader", "loader_carriage", "loader_bucket", load041.loader_payload_point(), P.LOADER_PAYLOAD_G),
            ("dump", "dump_carriage", "dump_bed", load041.dump_payload_point(), P.DUMP_PAYLOAD_G)):
        s = make.vehicle_script(which)
        design = os.path.join(DESIGNS, f"vehicle_{which}.sc")
        out[which] = {}
        for scale in (1.0, 2.0):
            out[which][f"payload x{scale:g}"] = load041.curve(design, "Travel", s.groups, MOVING[which], study_comp, payload_comp, pt, g * scale, BUILD)
        log(t0, f"load {which}: {out[which]['payload x1']['imax_a']:.3f} A, {out[which]['payload x1']['moving_mass_g']:.1f} g moving")
    with open(os.path.join(REPORTS, "loads.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    return out


def main():
    ap = argparse.ArgumentParser(description="Constructors v0.4.1 SolidCraft pipeline")
    ap.add_argument("stages", nargs="*", default=["designs", "checks", "loads", "laser", "stl", "renders", "video"])
    a = ap.parse_args()
    t0 = time.time()
    if "designs" in a.stages:
        build_designs(t0)
    if "checks" in a.stages:
        checks(t0)
    if "loads" in a.stages:
        loads(t0)
    if "laser" in a.stages:
        lasers(t0)
    if "stl" in a.stages:
        stls(t0)
    if "renders" in a.stages:
        renders(t0)
    if "video" in a.stages:
        video(t0)
    log(t0, "done")


if __name__ == "__main__":
    main()
