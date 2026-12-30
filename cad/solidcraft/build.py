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

import addons  # noqa: E402
import asm  # noqa: E402
import combo  # noqa: E402
import fork  # noqa: E402
import grab  # noqa: E402
import hw  # noqa: E402
import kin  # noqa: E402
import dxf2svg  # noqa: E402
import laser  # noqa: E402
import lumps  # noqa: E402
import make  # noqa: E402
import params as P  # noqa: E402
import pg_video  # noqa: E402
import playground  # noqa: E402
import remote  # noqa: E402
import scx  # noqa: E402
import skate  # noqa: E402
import track_motion  # noqa: E402
from sc import Script  # noqa: E402

SCRIPTS = os.path.join(HERE, "scripts")
DESIGNS = os.path.join(HERE, "designs")
BUILD = os.path.join(HERE, "build")
LASER = os.path.join(HERE, "laser")
STL = os.path.join(HERE, "stl")
RENDERS = os.path.join(HERE, "renders")
REPORTS = os.path.join(HERE, "reports")
VIDEO = os.path.join(ROOT, "video")
FFMPEG = "/opt/homebrew/bin/ffmpeg"

SKATE_COMPS = list(asm.skate_groups(make.skateboard_script(False)).keys())
MOVING = {"loader": ["loader_rotor", "loader_bucket", "loader_level_links", "loader_carriage"],
          "dump": ["dump_bed", "dump_carriage"],
          "combo": ["combo_scoop", "combo_bed", "combo_carriage"],
          "forklift": [fork.HEAD, fork.ARMS, fork.CARRIAGE],
          "grabber": [grab.HEAD, fork.ARMS, fork.CARRIAGE, "grab_rod", "grab_claw_left", "grab_claw_right"]}
PAYLOAD_G = {"loader": P.LOADER_PAYLOAD_G, "dump": P.DUMP_PAYLOAD_G, "combo": P.DUMP_PAYLOAD_G, "forklift": P.LOADER_PAYLOAD_G, "grabber": P.LOADER_PAYLOAD_G}
FRAME = {"loader": "loader_frame", "dump": "dump_frame", "combo": "combo_frame", "forklift": fork.FRAME, "grabber": fork.FRAME}
CB_SCOOP_UP = {"Combo carriage": kin.COMBO_X1 - kin.dump_carriage_x(0.0), "Scoop pivot": math.degrees(kin.SCOOP_UP)}
CB_TIPPED = {"Combo carriage": kin.dump_carriage_x(1.0) - kin.dump_carriage_x(0.0), "Bed hinge": P.DUMP_BETA_UP_DEG}
LD_TRAVEL = math.degrees(kin.TRAVEL)
DB_TRAVEL = P.DUMP_BETA_UP_DEG
POSES = {"loader": {"raised": {"Loader arm": LD_TRAVEL}}, "dump": {"tipped": {"Bed hinge": DB_TRAVEL}}, "combo": {"scoop up": CB_SCOOP_UP, "bed tipped": CB_TIPPED},
         "forklift": {"raised": fork.lift_drives(fork.LIFT_MAX)}, "grabber": {"claws shut": grab.head_drives(grab.RISE), "raised": grab.head_drives(fork.LIFT_MAX)}}
ADDONS = ("loader", "dump", "combo", "forklift", "grabber")
TRACKS = ["track_left:1", "track_right:1", "wheels_left:1", "wheels_right:1"]


def designed_pairs(tracked: bool, awd: bool = False):
    out = []
    for side in ("left", "right"):
        for pos, ax in (("rear", f"drive_hub_{side}"), ("front", f"drive_hub_front_{side}" if awd else f"front_hub_{side}")):
            out.append([ax, f"{'sprocket' if tracked else 'wheel'}_{pos}_{side}"])
    return out


DESIGNED_NOTE = "drive or front hub seated in its wheel's hex socket (drawn line-to-line)"


def log(t0, msg):
    print(f"[{time.time() - t0:6.1f}s] {msg}", flush=True)


def fresh(*dirs):
    for d in dirs:
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)


def fresh_videos(prefix):
    os.makedirs(VIDEO, exist_ok=True)
    for name in os.listdir(VIDEO):
        if name.startswith(prefix) and name.endswith(".mp4"):
            os.remove(os.path.join(VIDEO, name))


def add_travel(s, which):
    if which == "combo":
        steps, keys = combo.keys(20)
    elif which in ("forklift", "grabber"):
        steps, keys = 40, {"forklift": fork, "grabber": grab}[which].study_keys([[0, 0], [40, fork.LIFT_MAX]])
    else:
        joint, end = {"loader": ("Loader arm", round(LD_TRAVEL, 4)), "dump": ("Bed hinge", DB_TRAVEL)}[which]
        steps, keys = 20, [{"joint": joint, "points": [[0, 0], [20, end]]}]
    s.cmd("motion.study", name="Travel", steps=steps, keys=keys)


def build_designs(t0):
    fresh(SCRIPTS, DESIGNS, BUILD)
    jobs = [("skateboard", make.skateboard_script(True)), ("skateboard_tracked", make.skateboard_script(False, True)),
            ("skateboard_4wd", make.skateboard_script(False, False, True))]
    jobs += [(f"vehicle_{w}{t}", make.vehicle_script(w, t == "_tracked")) for t in ("", "_tracked") for w in ADDONS]
    for name, s in jobs:
        base = name.replace("_tracked", "")
        if name == "skateboard":
            asm.build_study(s)
        elif base.startswith("skateboard"):
            pass
        else:
            add_travel(s, base[len("vehicle_"):])
        path = os.path.join(SCRIPTS, f"{name}.json")
        s.dump(path)
        scx.run_script(path, save=os.path.join(DESIGNS, f"{name}.sc"), results=False)
        log(t0, f"built {name}: {len(s.cmds)} commands, {len(s.bodies)} bodies")
    for name, s, out in (("remote", remote.remote_script("wood"), DESIGNS), ("remote_pla", remote.remote_script("pla"), BUILD),
                         ("remote_exploded", remote.remote_script("wood", True), BUILD), ("remote_pair", remote.pair_script(), BUILD),
                         ("site_loader_remotes", make.site_script(), BUILD), ("playground_bridge", make.bridge_site_script(), DESIGNS),
                         ("playground_parts", playground.parts_script("wood"), BUILD), ("playground_parts_pla", playground.parts_script("pla"), BUILD),
                         ("playground_plateau", playground.plateau_script("wood"), BUILD), ("blocks_loader", make.blocks_script("loader"), BUILD),
                         ("blocks_dump", make.blocks_script("dump"), BUILD), ("forklift_crate", make.forklift_crate_script(), BUILD),
                         ("forklift_pylon", make.forklift_pylon_script(), BUILD), ("grabber_pylon", make.grabber_script("pylon", False), BUILD),
                         ("grabber_pylon_carry", make.grabber_script("pylon", True), BUILD), ("grabber_block", make.grabber_script("block", False), BUILD),
                         ("grabber_block_carry", make.grabber_script("block", True), BUILD), ("forklift_fence", make.forklift_pylon_script(True), BUILD),
                         ("forklift_platform", make.forklift_platform_script(), BUILD)):
        path = os.path.join(SCRIPTS, f"{name}.json")
        s.dump(path)
        scx.run_script(path, save=os.path.join(out, f"{name}.sc"), results=False)
        log(t0, f"built {name}: {len(s.cmds)} commands, {len(s.bodies)} bodies")


def drive(design, joint, value, out):
    r = scx.exec_cmd(design, "joint.drive", {"joint": joint, "value": value}, save=out)
    if not r.get("moved", True) and value != 0:
        raise RuntimeError(f"{joint} did not move: {r.get('reason')}")
    return r


def pose_check(design, occurrence, want_deg):
    w = scx.exec_cmd(design, "occurrence.properties", {"occurrence": f"{occurrence}:1"})["placement"]["world"]
    got = w["angle_deg"] if w["axis"][1] <= 0 else -w["angle_deg"]
    return {"want_deg": round(want_deg, 3), "got_deg": round(got, 3), "error_deg": round(got - want_deg, 3)}


def lift_check(design, occurrence, want_mm):
    w = scx.exec_cmd(design, "occurrence.properties", {"occurrence": f"{occurrence}:1"})["placement"]["world"]
    x, z = w["position"][0], w["position"][2]
    return {"want_mm": round(want_mm, 3), "got_mm": round(z, 3), "error_mm": round(z - want_mm, 3), "drift_x_mm": round(x, 3)}


def drive_many(design, values, out):
    src = design
    for joint, value in values.items():
        drive(src, joint, value, out)
        src = out


def measure(design):
    p = os.path.join(BUILD, "eval_tmp.json")
    subprocess.run([scx.CLI, "eval", design, "--json-out", p], check=True, capture_output=True)
    with open(p) as fh:
        return json.load(fh)


def interf(design, extra=None):
    name = os.path.basename(design)
    params = {"exclude_pairs": designed_pairs("_tracked" in name, "_4wd" in name), "skip_within": None}
    if extra:
        params.update(extra)
    return scx.exec_cmd(design, "inspect.interference", params)


def loose_pieces(design):
    glb = os.path.join(BUILD, "solids.glb")
    scx.exec_cmd(design, "file.export", {"path": glb, "format": "glb", "chord": 0.3})
    found = lumps.count(glb)
    os.remove(glb)
    return {b: n for b, n in found.items() if n != 1}


LED_VIEW_STATES = ("skateboard", "loader lowered", "dump stowed", "combo stowed", "forklift lowered", "grabber lowered, claws open",
                   "tracked skateboard")


def led_view(design, tag):
    probe = Script()
    lift = P.V05_TRACK_LIFT if tag.startswith("tracked") else P.V05_LIFT
    for name, (x, y, z), d in skate.led_view_probes():
        probe.cyl(name, (x, y, z + lift), d, P.V05_LED_VIEW_D, P.V05_LED_VIEW_LEN)
    job = os.path.join(BUILD, f"led_view_{tag}.json")
    probe.dump(job)
    out = os.path.join(BUILD, f"led_view_{tag}.sc")
    scx.run_script(job, design_in=design, save=out, results=False)
    r = scx.exec_cmd(out, "inspect.interference", {"exclude_pairs": [], "skip_within": None})
    hits = sorted({(i["a"], i["b"]) for i in r["interferences"] if i["a"].startswith("led_view_") != i["b"].startswith("led_view_")})
    return {"probes": len(skate.led_view_probes()), "blocked": [list(h) for h in hits]}


INSIDE_TRACK = ("wheel_", "sprocket_", "track_link_", "axle_", "front_hub_", "wall_screw_", "drive_hub_", "n20_")
LINKS_LEFT = [skate.link_name(1, k) for k in range(P.V05_TRACK_LINKS)]
TRACK_LEFT = LINKS_LEFT + ["sprocket_front_left", "sprocket_rear_left"]


def track_gap(design, tag):
    s = Script()
    s.n = 900000
    sweeps = [skate.track_sweep(s, side, P.V05_TRACK_LIFT) for side in (1, -1)]
    job, out = (os.path.join(BUILD, f"track_sweep_{tag}.{ext}") for ext in ("json", "sc"))
    s.dump(job)
    scx.run_script(job, design_in=design, save=out, results=False)
    others = [b["name"] for b in measure(design)["bodies"] if not b["name"].startswith(INSIDE_TRACK)]
    r = scx.exec_cmd(out, "inspect.clearance", {"bodies": sweeps, "against": others, "nearest": 1})
    return min((round(e["distance_mm"], 3), e["body"]) for found in r["nearest"].values() for e in found)


def checks(t0):
    fresh(REPORTS)
    res = {"static": {}, "motion": {}, "ground": {}, "near": {}, "pose": {}, "lift": {}}
    sk = os.path.join(DESIGNS, "skateboard.sc")
    skt = os.path.join(DESIGNS, "skateboard_tracked.sc")
    ld = os.path.join(DESIGNS, "vehicle_loader.sc")
    ld_up = os.path.join(BUILD, "vehicle_loader_up.sc")
    drive(ld, "Loader arm", LD_TRAVEL, ld_up)
    db = os.path.join(DESIGNS, "vehicle_dump.sc")
    db_up = os.path.join(BUILD, "vehicle_dump_up.sc")
    drive(db, "Bed hinge", DB_TRAVEL, db_up)
    cb = os.path.join(DESIGNS, "vehicle_combo.sc")
    cb_scoop = os.path.join(BUILD, "vehicle_combo_scoop_up.sc")
    drive_many(cb, CB_SCOOP_UP, cb_scoop)
    cb_up = os.path.join(BUILD, "vehicle_combo_up.sc")
    drive_many(cb, CB_TIPPED, cb_up)
    fk = os.path.join(DESIGNS, "vehicle_forklift.sc")
    fk_up = os.path.join(BUILD, "vehicle_forklift_up.sc")
    drive_many(fk, POSES["forklift"]["raised"], fk_up)
    res["pose"] = {"forklift raised, fork tilt": pose_check(fk_up, fork.HEAD, 0.0)}
    log(t0, f"pose forklift raised: {res['pose']['forklift raised, fork tilt']}")
    res["lift"] = {"forklift raised, fork rise": lift_check(fk_up, fork.HEAD, fork.LIFT_MAX)}
    log(t0, f"lift forklift raised: {res['lift']['forklift raised, fork rise']}")
    gb = os.path.join(DESIGNS, "vehicle_grabber.sc")
    gb_up = os.path.join(BUILD, "vehicle_grabber_up.sc")
    drive_many(gb, POSES["grabber"]["raised"], gb_up)
    res["pose"]["grabber raised, head tilt"] = pose_check(gb_up, grab.HEAD, 0.0)
    res["lift"]["grabber raised, head rise"] = lift_check(gb_up, grab.HEAD, fork.LIFT_MAX)
    log(t0, f"pose and lift grabber raised: {res['pose']['grabber raised, head tilt']} {res['lift']['grabber raised, head rise']}")
    states = [("skateboard", sk), ("4WD skateboard", os.path.join(DESIGNS, "skateboard_4wd.sc")), ("loader lowered", ld),
              ("loader raised", ld_up), ("dump stowed", db), ("dump tipped 50 deg", db_up), ("combo stowed", cb),
              ("combo scoop up", cb_scoop), ("combo bed tipped 50 deg", cb_up), ("forklift lowered", fk), ("forklift raised", fk_up),
              ("grabber lowered, claws open", gb), ("grabber raised, claws shut", gb_up),
              ("tracked skateboard", skt)] + [(f"tracked {w}", os.path.join(DESIGNS, f"vehicle_{w}_tracked.sc")) for w in ADDONS]
    for label, d in states:
        r = interf(d)
        res["static"][label] = {"count": r["count"], "checked": r["checked"], "pairs_intersected": r["pairs_intersected"],
                                "pairs_excluded": r["pairs_excluded"], "unchecked": len(r.get("unchecked", [])),
                                "hits": [{"a": i["a"], "b": i["b"], "volume_mm3": i.get("volume_mm3")} for i in r["interferences"]]}
        m = measure(d)
        lows = sorted((b["bbox"]["min"][2], b["name"]) for b in m["bodies"] if not b["name"].startswith(("wheel_", "sprocket_", "track_link_")))
        res["ground"][label] = {"min_z": lows[0][0], "body": lows[0][1], "next": [[round(z, 3), n] for z, n in lows[1:4]]}
        log(t0, f"static {label}: {r['count']} overlaps, lowest {lows[0]}")
    res["led_view"] = {}
    res["solids"] = {}
    for label, d in states:
        res["solids"][label] = loose_pieces(d)
        log(t0, f"one solid per part {label}: {res['solids'][label] or 'yes'}")
    for label, d in states:
        if label in LED_VIEW_STATES:
            res["led_view"][label] = led_view(d, label.split(",")[0].replace(" ", "_"))
            log(t0, f"led view {label}: {len(res['led_view'][label]['blocked'])} blocked")
    res["track_sweep"] = {w: track_gap(os.path.join(DESIGNS, f"{w}_tracked.sc"), w) for w in ["skateboard"] + [f"vehicle_{w}" for w in ADDONS]}
    log(t0, f"turning tracks, closest part: {res['track_sweep']}")
    for route, design, extra in (("remote", os.path.join(DESIGNS, "remote.sc"), {"exclude_pairs": []}),
                                 ("playground_bridge", os.path.join(DESIGNS, "playground_bridge.sc"), None),
                                 ("playground_plateau", os.path.join(BUILD, "playground_plateau.sc"), {"exclude_pairs": []}),
                                 ("blocks_loader", os.path.join(BUILD, "blocks_loader.sc"), None),
                                 ("blocks_dump", os.path.join(BUILD, "blocks_dump.sc"), None),
                                 ("forklift_crate", os.path.join(BUILD, "forklift_crate.sc"), None),
                                 ("forklift_pylon", os.path.join(BUILD, "forklift_pylon.sc"), None),
                                 ("forklift_fence", os.path.join(BUILD, "forklift_fence.sc"), None),
                                 ("forklift_platform", os.path.join(BUILD, "forklift_platform.sc"), None),
                                 ("grabber_pylon", os.path.join(BUILD, "grabber_pylon.sc"), None),
                                 ("grabber_pylon_carry", os.path.join(BUILD, "grabber_pylon_carry.sc"), None),
                                 ("grabber_block", os.path.join(BUILD, "grabber_block.sc"), None),
                                 ("grabber_block_carry", os.path.join(BUILD, "grabber_block_carry.sc"), None)):
        r = interf(design, extra)
        res["static"][route] = {"count": r["count"], "checked": r["checked"], "pairs_intersected": r["pairs_intersected"],
                                             "pairs_excluded": r["pairs_excluded"], "unchecked": len(r.get("unchecked", [])),
                                             "hits": [{"a": i["a"], "b": i["b"], "volume_mm3": i.get("volume_mm3")} for i in r["interferences"]]}
        log(t0, f"static {route}: {r['count']} overlaps")
    for which, design in (("loader", ld), ("dump", db), ("combo", cb), ("forklift", fk), ("grabber", gb)):
        mov = [f"{m}:1" for m in MOVING[which]]
        against = [f"{c}:1" for c in SKATE_COMPS + [FRAME[which]]]
        out = {}
        jobs = [("moving vs vehicle and frame", {"study": "Travel", "occurrences": mov, "against": against, "budget_s": 1500})]
        if len(mov) > 1:
            jobs.append(("moving vs moving", {"study": "Travel", "occurrences": mov, "budget_s": 1500}))
        for label, params in jobs:
            r = scx.exec_cmd(design, "motion.interference", params, timeout=4000)
            out[label] = {k: r.get(k) for k in ("clear", "pairs", "samples", "truncated", "stopped_at")}
            out[label]["collisions"] = r.get("collisions", [])
        r = scx.exec_cmd(os.path.join(DESIGNS, f"vehicle_{which}_tracked.sc"), "motion.interference",
                         {"study": "Travel", "occurrences": mov, "against": TRACKS, "budget_s": 1500}, timeout=4000)
        out["moving vs tracks (tracked build)"] = {k: r.get(k) for k in ("clear", "pairs", "samples", "truncated", "stopped_at")}
        out["moving vs tracks (tracked build)"]["collisions"] = r.get("collisions", [])
        res["motion"][which] = out
        log(t0, f"motion {which}: " + ", ".join(f"{k} clear={v['clear']}" for k, v in out.items()))
    ld_moving = {b for k in MOVING["loader"] for b in make.vehicle_script("loader").groups.get(k, [])}
    front = max(b["bbox"]["max"][0] for b in measure(ld)["bodies"] if b["name"] not in ld_moving)
    dbb = measure(db)["bodies"]
    bed = next(b for b in dbb if b["name"] == "dump_floor")["bbox"]
    pair_s = make.loader_dump_script([(b["bbox"]["min"], b["bbox"]["max"]) for b in dbb], (bed["min"][0] + bed["max"][0]) / 2, front)
    pair = os.path.join(BUILD, "loader_beside_dump.sc")
    pair_s.dump(os.path.join(SCRIPTS, "loader_beside_dump.json"))
    scx.run_script(os.path.join(SCRIPTS, "loader_beside_dump.json"), save=pair, results=False)
    r = scx.exec_cmd(pair, "motion.interference", {"study": "Dump", "occurrences": [f"{m}:1" for m in MOVING["loader"]], "against": ["dump_ghost:1"],
                                                   "budget_s": 1500}, timeout=4000)
    res["motion"]["loader drives in at carry height and dumps into the dump bed"] = {k: r.get(k) for k in ("clear", "pairs", "samples", "truncated")}
    res["motion"]["loader drives in at carry height and dumps into the dump bed"]["collisions"] = r.get("collisions", [])
    log(t0, f"motion loader into dump bed clear={r.get('clear')}")
    look = make.loader_dump_script([(b["bbox"]["min"], b["bbox"]["max"]) for b in dbb], (bed["min"][0] + bed["max"][0]) / 2, front, sweep=False)
    look.dump(os.path.join(SCRIPTS, "loader_dumps_into_dump.json"))
    scx.run_script(os.path.join(SCRIPTS, "loader_dumps_into_dump.json"), save=os.path.join(BUILD, "loader_dumps_into_dump_down.sc"), results=False)
    drive(os.path.join(BUILD, "loader_dumps_into_dump_down.sc"), "Loader arm", LD_TRAVEL, os.path.join(BUILD, "loader_dumps_into_dump.sc"))
    top = kin.loader_pose(1.0)
    ca, sa = math.cos(top.phi), math.sin(top.phi)
    pts = [(top.p[0] + ca * (x - kin.P0[0]) - sa * (z - kin.P0[1]), top.p[1] + sa * (x - kin.P0[0]) + ca * (z - kin.P0[1]) + P.V05_LIFT)
           for x, z in addons.bucket_outline()]
    lx, lz = min(pts, key=lambda q: q[1])
    wall = next(b for b in dbb if b["name"] == "dump_side_left")["bbox"]
    half = max(b["bbox"]["max"][1] for b in dbb)
    res["pair"] = {"bucket low edge raised, x": round(lx, 2), "bucket low edge raised, z": round(lz, 2), "dump wall top z": round(wall["max"][2], 2),
                   "low edge inside dump wall by": round(lx - (front + make.PAIR_GAP + half - wall["min"][1]), 2),
                   "low edge above dump wall by": round(lz - wall["max"][2], 2)}
    log(t0, f"pair: {res['pair']}")
    pto = f"pto_gear{P.V05_PTO_TEETH}"
    ldt = os.path.join(DESIGNS, "vehicle_loader_tracked.sc")
    dbt = os.path.join(DESIGNS, "vehicle_dump_tracked.sc")
    near_specs = {
        "axles vs bearings, posts, walls and beam": (sk, ["drive_hub_left", "front_hub_left"], ["wheel_bearing_rear_left", "axle_post_left", "side_wall_left", "pcb", "front_beam", "motor_bridge_rear", "axle_washer_front_left"]),
        "wheel hubs vs side wall": (sk, ["wheel_rear_left", "wheel_front_left"], ["side_wall_left"]),
        "PTO mesh: PTO gear vs loader gear": (ld, [pto], [f"loader_act_gear{P.V05_ADDON_GEAR_T}"]),
        "PTO mesh: PTO gear vs dump gear": (db, [pto], [f"dump_act_gear{P.V05_ADDON_GEAR_T}"]),
        "PTO mesh: PTO gear vs combo gear": (cb, [pto], [f"combo_act_gear{P.V05_ADDON_GEAR_T}"]),
        "PTO mesh: PTO gear vs forklift gear": (fk, [pto], [f"fork_act_gear{P.V05_ADDON_GEAR_T}"]),
        "PTO mesh: PTO gear vs grabber gear": (gb, [pto], [f"fork_act_gear{P.V05_ADDON_GEAR_T}"]),
        "combo housing vs gears, carriage and floor (stowed)": (cb, ["combo_act_housing"], [pto, f"combo_act_gear{P.V05_ADDON_GEAR_T}", "combo_act_carriage", "combo_floor"]),
        "combo housing vs carriage (scoop up)": (cb_scoop, ["combo_act_housing"], ["combo_act_carriage"]),
        "combo housing vs carriage (bed tipped)": (cb_up, ["combo_act_housing"], ["combo_act_carriage"]),
        "combo carriage vs sides, cab front, hinge pins and saddle (scoop up)": (cb_scoop, ["combo_act_carriage"], ["combo_body_side_left", "combo_body_side_right", "combo_cab_front",
                                                                                                                 "combo_snap_scoop_left", "combo_hinge_bracket", "combo_saddle"]),
        "combo carriage vs bracket, sides, floor and pins (bed tipped)": (cb_up, ["combo_act_carriage"], ["combo_hinge_bracket", "combo_body_side_left", "combo_body_side_right", "combo_floor",
                                                                                                        "combo_snap_hinge_left"]),
        "combo bed vs dumped scoop": (cb_scoop, ["combo_front_wall", "combo_side_left", "combo_side_right"], ["combo_scoop_back", "combo_scoop_side_left", "combo_scoop_side_right"]),
        "combo scoop vs wheels and bumper (down)": (cb, ["combo_scoop_side_left", "combo_scoop_side_right", "combo_scoop_back"], ["wheel_front_left", "wheel_front_right", "combo_saddle"]),
        "combo body and scoop vs tracks (tracked build)": (os.path.join(DESIGNS, "vehicle_combo_tracked.sc"), ["combo_body_side_left", "combo_saddle", "combo_side_left", "combo_scoop_side_left"],
                                                          TRACK_LEFT),
        "combo saddle and sides vs side hooks": (cb, ["combo_saddle", "combo_body_side_left", "combo_body_side_right"], ["side_wall_left", "side_wall_right"]),
        "combo lock pin vs saddle and deck": (cb, ["combo_lock_pin"], ["combo_saddle", "deck"]),
        "loader housing vs gears and carriage (lowered)": (ld, ["loader_act_housing"], [pto, f"loader_act_gear{P.V05_ADDON_GEAR_T}", "loader_act_carriage"]),
        "loader housing vs carriage (raised)": (ld_up, ["loader_act_housing"], ["loader_act_carriage"]),
        "loader arm vs pegs, tower, brace and saddle (lowered)": (ld, ["loader_arm_left"], ["loader_act_carriage", "loader_tower_left", "loader_brace", "loader_saddle", "loader_body_side_left"]),
        "loader arm vs pegs, tower, scoop and pins (raised)": (ld_up, ["loader_arm_left"], ["loader_act_carriage", "loader_tower_left", "loader_bucket_back", "loader_bucket_ear_left",
                                                                                          "loader_snap_level_left"]),
        "loader upper arm vs scoop, tower and pins (raised)": (ld_up, ["loader_level_link_left"], ["loader_bucket_back", "loader_bucket_ear_left", "loader_tower_left", "loader_snap_apex_left",
                                                                                                "loader_snap_scoop_left"]),
        "dump housing vs gears, carriage and floor (stowed)": (db, ["dump_act_housing"], [pto, f"dump_act_gear{P.V05_ADDON_GEAR_T}", "dump_act_carriage", "dump_floor"]),
        "dump housing vs carriage (tipped)": (db_up, ["dump_act_housing"], ["dump_act_carriage"]),
        "dump push bars vs bracket, sides and saddle (stowed)": (db, ["dump_act_carriage"], ["dump_hinge_bracket", "dump_body_side_left", "dump_body_side_right", "dump_saddle", "dump_floor"]),
        "dump push bars vs bracket, sides and floor (tipped)": (db_up, ["dump_act_carriage"], ["dump_hinge_bracket", "dump_body_side_left", "dump_body_side_right", "dump_floor", "dump_snap_hinge_left"]),
        "dump bracket and floor vs lock pin, tongue and deck (tipped)": (db_up, ["dump_hinge_bracket", "dump_floor"], ["dump_lock_pin", "dump_saddle", "deck"]),
        "loader body vs wheels, arms and links": (ld, ["loader_body_side_left", "loader_brace", "loader_cab_roof"],
                                                 ["wheel_rear_left", "wheel_front_left", "loader_arm_left", "loader_level_link_left", "loader_act_carriage", "loader_act_housing"]),
        "loader body vs tracks (tracked build)": (ldt, ["loader_body_side_left", "loader_saddle"], TRACK_LEFT),
        "dump sides and cab vs bed and wheels (stowed)": (db, ["dump_body_side_left", "dump_cab_roof"],
                                                        ["dump_front_wall", "dump_side_left", "dump_floor", "wheel_front_left", "wheel_rear_left"]),
        "dump body vs tracks (tracked build)": (dbt, ["dump_body_side_left", "dump_saddle", "dump_side_left"], TRACK_LEFT),
        "dump saddle and sides vs side hooks": (db, ["dump_saddle", "dump_body_side_left", "dump_body_side_right"], ["side_wall_left", "side_wall_right"]),
        "dump lock pin vs saddle and deck": (db, ["dump_lock_pin"], ["dump_saddle", "deck"]),
        "garbage truck cab vs scoop and bed (down)": (cb, ["combo_cab_front", "combo_cab_roof", "combo_beacon"], ["combo_scoop_back", "combo_scoop_side_left", "combo_front_wall"]),
        "garbage truck cab vs scoop (up)": (cb_scoop, ["combo_cab_front", "combo_cab_roof", "combo_beacon"], ["combo_scoop_back", "combo_scoop_side_left", "combo_scoop_floor"]),
        "forklift housing vs gears and carriage (lowered)": (fk, ["fork_act_housing"], [pto, f"fork_act_gear{P.V05_ADDON_GEAR_T}", "fork_act_carriage"]),
        "forklift housing vs carriage (raised)": (fk_up, ["fork_act_housing"], ["fork_act_carriage"]),
        "forklift arms vs pegs, sides, forks and saddle (lowered)": (fk, ["fork_arm_left", "fork_arm_right"], ["fork_act_carriage", "fork_body_side_left", "fork_head_side_left", "fork_saddle", "fork_snap_lift_left",
                                                                                                                   "fork_plate", "fork_act_housing"]),
        "forklift arms vs pegs, sides, forks and tie (raised)": (fk_up, ["fork_arm_left", "fork_arm_right"], ["fork_act_carriage", "fork_body_side_left", "fork_head_side_left", "fork_mast_tie", "fork_snap_lift_left",
                                                                                                                "fork_saddle", "fork_cab_roof"]),
        "forks vs base, saddle and masts (lowered)": (fk, ["fork_head_side_left", "fork_back", "fork_plate"], ["end_wall_front", "fork_saddle", "fork_body_side_left", "wheel_front_left", "wheel_front_right", "fork_act_screw_m3"]),
        "forks vs masts and tie (raised)": (fk_up, ["fork_head_side_left", "fork_back", "fork_plate"], ["fork_body_side_left", "fork_mast_tie", "fork_act_housing"]),
        "forklift saddle and sides vs side hooks": (fk, ["fork_saddle", "fork_body_side_left", "fork_body_side_right"], ["side_wall_left", "side_wall_right"]),
        "forklift lock pin vs saddle, deck and grille": (fk, ["fork_lock_pin"], ["fork_saddle", "deck", "fork_hood_rear"]),
        "forklift body and forks vs tracks (tracked build)": (os.path.join(DESIGNS, "vehicle_forklift_tracked.sc"), ["fork_body_side_left", "fork_saddle", "fork_plate"], TRACK_LEFT),
        "grabber claws vs base, wheels and masts (open)": (gb, ["grab_claw_left", "grab_claw_right"], ["end_wall_front", "wheel_front_left", "wheel_front_right", "fork_body_side_left", "grab_side_left"]),
        "grabber claws vs wedge and shelf (open)": (gb, ["grab_claw_left", "grab_claw_right"], ["grab_wedge", "grab_shelf"]),
        "grabber wedge vs shelves (shut)": (gb_up, ["grab_wedge"], ["grab_shelf", "grab_guide"]),
        "grabber claw pins vs shelves, sides and saddle": (gb, ["grab_snap_claw_left", "grab_snap_claw_right"], ["grab_shelf", "grab_guide", "grab_side_left", "grab_side_right", "end_wall_front"]),
        "grabber arms vs head (raised)": (gb_up, ["fork_arm_left", "fork_arm_right"], ["grab_side_left", "grab_guide", "grab_wedge", "fork_snap_lift_left"]),
        "loader saddle and tower vs side hooks": (ld, ["loader_saddle", "loader_tower_left", "loader_tower_right", "loader_level_link_left"], ["side_wall_left", "side_wall_right"]),
        "loader lock pin vs saddle and deck": (ld, ["loader_lock_pin"], ["loader_saddle", "deck", "loader_hood_rear"]),
        "PTO gear vs deck and saddles (loader)": (ld, [pto], ["deck", "loader_saddle", "loader_act_housing"]),
        "PTO gear vs deck and saddles (dump)": (db, [pto], ["deck", "dump_saddle", "dump_act_housing"]),
        "drivetrain vs deck underside": (sk, ["deck"], ["drive_hub_left", "drive_hub_right", "aux_motor_cradle", pto, "n20_left", "n20_aux", "cell_0", "motor_bridge_rear", "front_beam"]),
        "drive motors side by side, aux motor": (sk, ["n20_left", "n20_right"], ["n20_right", "n20_aux", "aux_motor_cradle", pto]),
        "drive motors vs rear wall and controls": (sk, ["n20_left", "n20_right", "motor_bridge_rear"], ["end_wall_rear", "ch_button", "power_switch", "led_1"]),
        "drive shaft tips vs side walls": (sk, ["n20_left", "n20_right"], ["side_wall_left", "side_wall_right"]),
        "motor bridge vs PCB and cells": (sk, ["motor_bridge_rear"], ["pcb", "cell_0", "cell_clip_0_left", "cell_clip_0_right", "led_0"]),
        "add-on motor and clutch hub vs front cell": (sk, ["n20_aux", "pto_clutch_hub", "pto_clutch_cap"], ["cell_2", "cell_clip_2_left", "cell_clip_2_right"]),
        "PTO clutch hub vs gear ring and cap": (sk, ["pto_clutch_hub"], [pto, "pto_clutch_cap"]),
        "PTO clutch arms flexed vs aux motor face": (sk, ["pto_clutch_hub"], ["n20_aux", "aux_motor_cradle", "pcb", "deck"]),
        "track wheel teeth vs links": (skt, LINKS_LEFT, ["sprocket_rear_left", "sprocket_front_left"]),
        "track vs side wall and end walls": (skt, TRACK_LEFT,
                                             ["side_wall_left", "end_wall_rear", "end_wall_front", "deck"]),
    }
    for label, (d, bodies, against) in near_specs.items():
        r = scx.exec_cmd(d, "inspect.clearance", {"bodies": bodies, "against": against, "nearest": 1})
        best = []
        for b, lst in r.get("nearest", {}).items():
            for e in lst:
                best.append((round(e["distance_mm"], 3), b, e["body"]))
        best.sort()
        res["near"][label] = {"overlaps": len(r.get("overlaps", [])), "nearest": best[:6]}
    holes = skate.lego_holes()
    res["deck"] = {"lego_holes": len(holes), "pin_limit_z": P.V05_PIN_LIMIT_Z}
    r_w = P.V05_WHEEL_D / 2
    res["wheels"] = {"wheelbase": P.V05_X_FRONT - P.V05_X_REAR,
                     "rear_overhang": -(P.V05_X_REAR - r_w) - P.END_X1, "front_overhang": P.V05_X_FRONT + r_w - P.END_X1}
    low = min(b["bbox"]["min"][2] for b in measure(skt)["bodies"] if b["name"] in LINKS_LEFT)
    res["track_motion"] = track_motion.check()
    res["track"] = {"pitch": round(P.V05_TRACK_PITCH, 4), "links": P.V05_TRACK_LINKS, "pitch_r": round(P.V05_TRACK_PITCH_R, 3),
                    "length": round(P.V05_TRACK_LINKS * P.V05_TRACK_PITCH, 2), "min_z": round(low, 3)}
    with open(os.path.join(REPORTS, "checks.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=float)
    bad = [k for k, v in res["static"].items() if v["count"] or v["unchecked"]]
    for k, v in res["motion"].items():
        subs = [v] if "clear" in v else list(v.values())
        bad += [k for sv in subs if not sv["clear"] or sv["truncated"]]
    bad += [k for k, v in res["near"].items() if v["overlaps"]]
    bad += [f"loose pieces in {k}: {v}" for k, v in res["solids"].items() if v]
    bad += [f"rear lights hidden: {k}" for k, v in res["led_view"].items() if v["blocked"]]
    bad += [k for k in ("low edge inside dump wall by", "low edge above dump wall by") if res["pair"][k] < 3.0]
    bad += [k for k, v in res["pose"].items() if abs(v["error_deg"]) > 0.5]
    bad += [k for k, v in res["lift"].items() if abs(v["error_mm"]) > 0.5 or abs(v["drift_x_mm"]) > 0.5]
    bad += [f"turning track is {gap} mm from {part} on {k}" for k, (gap, part) in res["track_sweep"].items() if gap < P.V05_TRACK_SWEEP_CLR]
    if abs(res["track"]["min_z"]) > 0.05:
        bad.append("the track does not reach the ground")
    if bad or res["ground"]["skateboard"]["min_z"] < 4.0:
        raise SystemExit(f"checks failed: {bad}")
    return res


def lasers(t0):
    fresh(LASER)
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
            dxf2svg.add_engrave(dxf, laser.etch_world(f, laser.part_frame(f)))
            dxf2svg.to_svg(dxf, dxf.replace(".dxf", ".svg"))
        sheets = []
        for name, s2, placed in laser.sheet_script(kit, flats, sdir, BUILD):
            p = os.path.join(SCRIPTS, f"laser_{name}.json")
            s2.dump(p)
            scx.run_script(p, results=False)
            dxf = os.path.join(sdir, f"{name}.dxf")
            dxf2svg.add_engrave(dxf, laser.sheet_engrave(placed))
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
    pivots = {}
    for which in ADDONS:
        hw.reset()
        make.vehicle_script(which)
        pivots[which] = hw.table()
        log(t0, f"pivot hardware {which}: " + ", ".join(f"{n} x {k}" for k, n in pivots[which].items()))
    with open(os.path.join(REPORTS, "hardware.json"), "w") as fh:
        json.dump(pivots, fh, indent=1)
    return out


PRINTED_UNIQUE = ["motor_bridge_rear", "front_beam", "aux_motor_cradle", "wheel_bearing_rear_left", "axle_post_left", "wheel_rear_left",
                  "drive_hub_left", "front_hub_left", f"pto_gear{P.V05_PTO_TEETH}", "pto_clutch_hub", "pto_clutch_cap"]
LOADER_PRINTED = ["loader_act_housing", f"loader_act_gear{P.V05_ADDON_GEAR_T}", "loader_act_carriage", "loader_snap_apex_left", "loader_lock_pin", "loader_beacon"]
DUMP_PRINTED = ["dump_act_housing", f"dump_act_gear{P.V05_ADDON_GEAR_T}", "dump_act_carriage", "dump_hinge_bracket", "dump_snap_hinge_left", "dump_lock_pin", "dump_beacon"]
FORK_PRINTED = ["fork_act_housing", "fork_act_carriage", "fork_snap_lift_left"]
GRAB_PRINTED = ["grab_snap_claw_left"]
COMBO_PRINTED = ["combo_act_housing", "combo_act_carriage"]
REMOTE_PRINTED = ["remote_standoff_0"]
TRACK_PRINTED = [skate.link_name(1, 0), "sprocket_rear_left"]
AWD_PRINTED = ["motor_bridge_front"]


def stls(t0):
    fresh(STL)
    os.makedirs(os.path.join(STL, "printed"))
    os.makedirs(os.path.join(STL, "assemblies"))
    jobs = [(os.path.join(DESIGNS, "skateboard.sc"), PRINTED_UNIQUE), (os.path.join(DESIGNS, "skateboard_tracked.sc"), TRACK_PRINTED),
            (os.path.join(DESIGNS, "skateboard_4wd.sc"), AWD_PRINTED), (os.path.join(DESIGNS, "vehicle_loader.sc"), LOADER_PRINTED),
            (os.path.join(DESIGNS, "vehicle_dump.sc"), DUMP_PRINTED), (os.path.join(DESIGNS, "vehicle_combo.sc"), COMBO_PRINTED), (os.path.join(DESIGNS, "vehicle_forklift.sc"), FORK_PRINTED),
            (os.path.join(DESIGNS, "vehicle_grabber.sc"), GRAB_PRINTED),
            (os.path.join(DESIGNS, "remote.sc"), REMOTE_PRINTED)]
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
    for kit, flats in laser.kits().items():
        if kit == "wood_wheels":
            continue
        out = os.path.join(STL, "flats", kit)
        os.makedirs(out, exist_ok=True)
        p = os.path.join(SCRIPTS, f"print_flats_{kit}.json")
        laser.print_script(flats, out).dump(p)
        scx.run_script(p, results=False)
        written += [os.path.join(out, f"{f.name}_x{f.qty}.stl") for f in flats]
    s = Script()
    skate.emit_drive_hub(s, 1, "drive_hub_lego_wheel", 0.0, lego_end=True)
    path = os.path.join(STL, "printed", "drive_hub_lego_wheel.stl")
    s.cmd("file.export", path=path, bodies=["drive_hub_lego_wheel"], chord=0.02)
    written.append(path)
    tw = P.V05_WHEEL_W - 2 * P.PLY_T
    s.cyl_y("wood_wheel_tyre", 0.0, 0.0, P.V05_WHEEL_D, 0.0, tw, color="#2b2b2b")
    s.cyl_y("wood_wheel_tyre", 0.0, 0.0, P.V05_RIM_D, -0.1, tw + 0.1, op="cut")
    path = os.path.join(STL, "printed", "wood_wheel_tyre.stl")
    s.cmd("file.export", path=path, bodies=["wood_wheel_tyre"], chord=0.02)
    written.append(path)
    p = os.path.join(SCRIPTS, "extra_printed_parts.json")
    s.dump(p)
    scx.run_script(p, results=False)
    for name, design in (("skateboard", os.path.join(DESIGNS, "skateboard.sc")), ("vehicle_loader_lowered", os.path.join(DESIGNS, "vehicle_loader.sc")),
                         ("vehicle_loader_raised", os.path.join(BUILD, "vehicle_loader_up.sc")), ("vehicle_dump_stowed", os.path.join(DESIGNS, "vehicle_dump.sc")),
                         ("vehicle_dump_tipped", os.path.join(BUILD, "vehicle_dump_up.sc")), ("vehicle_combo_stowed", os.path.join(DESIGNS, "vehicle_combo.sc")),
                         ("vehicle_combo_scoop_up", os.path.join(BUILD, "vehicle_combo_scoop_up.sc")), ("vehicle_combo_tipped", os.path.join(BUILD, "vehicle_combo_up.sc")),
                         ("vehicle_forklift_lowered", os.path.join(DESIGNS, "vehicle_forklift.sc")), ("vehicle_forklift_raised", os.path.join(BUILD, "vehicle_forklift_up.sc")),
                         ("vehicle_grabber_lowered", os.path.join(DESIGNS, "vehicle_grabber.sc")), ("vehicle_grabber_raised", os.path.join(BUILD, "vehicle_grabber_up.sc")),
                         ("skateboard_tracked", os.path.join(DESIGNS, "skateboard_tracked.sc")),
                         ("vehicle_loader_tracked", os.path.join(DESIGNS, "vehicle_loader_tracked.sc")),
                         ("remote", os.path.join(DESIGNS, "remote.sc"))):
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


GHOST_DECK = ["--body", "deck:opacity=0.08"]


def renders(t0):
    fresh(RENDERS)
    sk = os.path.join(DESIGNS, "skateboard.sc")
    ld = os.path.join(DESIGNS, "vehicle_loader.sc")
    db = os.path.join(DESIGNS, "vehicle_dump.sc")
    cb = os.path.join(DESIGNS, "vehicle_combo.sc")
    cb_scoop = os.path.join(BUILD, "vehicle_combo_scoop_up.sc")
    cb_up = os.path.join(BUILD, "vehicle_combo_up.sc")
    fk = os.path.join(DESIGNS, "vehicle_forklift.sc")
    skt = os.path.join(DESIGNS, "skateboard_tracked.sc")
    rw = os.path.join(DESIGNS, "remote.sc")
    ghost_walls = ["--body", "side_wall_right:opacity=0.15", "--body", "end_wall_rear:opacity=0.15"]
    shots = [
        ("skateboard_iso.png", sk, cam([0, 0, 18], 35, 28, 380), []),
        ("skateboard_iso_front.png", sk, cam([0, 0, 18], 145, 24, 380), []),
        ("pcb_layout_iso.png", sk, cam([0, 0, 15], 35, 45, 300), GHOST_DECK + ghost_walls),
        ("pcb_layout_top.png", sk, cam([0, 0, 10], 0, 89.9, 300, 0.0), GHOST_DECK),
        ("rear_controls_closeup.png", sk, cam([-58, 4, 12], 90, 10, 110), []),
        ("rear_hitch.png", sk, cam([-62, 0, 26], 55, 22, 170), []),
        ("pto_mesh_loader.png", ld, cam([0, 0, 33], 60, 18, 150), ["--body", "loader_saddle:opacity=0.15", "--body", "deck:opacity=0.15"]),
        ("loader_lowered.png", ld, cam([30, 0, 40], 140, 22, 520), []),
        ("loader_raised.png", os.path.join(BUILD, "vehicle_loader_up.sc"), cam([30, 0, 55], 140, 22, 560), []),
        ("dump_stowed.png", db, cam([-10, 0, 40], 215, 22, 520), []),
        ("dump_tipped.png", os.path.join(BUILD, "vehicle_dump_up.sc"), cam([-20, 0, 60], 215, 20, 600), []),
        ("loader_side_lowered.png", ld, cam([30, 0, 45], 180, 0, 600, 0.0), []),
        ("loader_side_raised.png", os.path.join(BUILD, "vehicle_loader_up.sc"), cam([30, 0, 45], 180, 0, 600, 0.0), []),
        ("loader_pivots_closeup.png", ld, cam([30, 30, 70], 110, 20, 230), []),
        ("dump_side_stowed.png", db, cam([-15, 0, 60], 180, 0, 600, 0.0), []),
        ("dump_side_tipped.png", os.path.join(BUILD, "vehicle_dump_up.sc"), cam([-15, 0, 60], 180, 0, 600, 0.0), []),
        ("combo_stowed.png", cb, cam([10, 0, 40], 140, 22, 560), []),
        ("combo_scoop_up.png", cb_scoop, cam([10, 0, 55], 140, 22, 600), []),
        ("combo_tipped.png", cb_up, cam([0, 0, 60], 140, 22, 640), []),
        ("combo_side_stowed.png", cb, cam([10, 0, 55], 180, 0, 600, 0.0), []),
        ("combo_side_scoop_up.png", cb_scoop, cam([10, 0, 55], 180, 0, 600, 0.0), []),
        ("combo_side_tipped.png", cb_up, cam([10, 0, 55], 180, 0, 600, 0.0), []),
        ("combo_pegs_closeup.png", cb, cam([45, 30, 60], 110, 20, 230), []),
        ("forklift_lowered.png", fk, cam([30, 0, 70], 140, 22, 560), []),
        ("forklift_raised.png", os.path.join(BUILD, "vehicle_forklift_up.sc"), cam([30, 0, 80], 140, 22, 580), []),
        ("forklift_arms_closeup.png", fk, cam([45, 30, 60], 110, 20, 260), []),
        ("forklift_side_lowered.png", fk, cam([25, 0, 70], 180, 0, 520, 0.0), []),
        ("forklift_side_raised.png", os.path.join(BUILD, "vehicle_forklift_up.sc"), cam([25, 0, 70], 180, 0, 520, 0.0), []),
        ("tracked_skateboard_iso.png", skt, cam([0, 0, 18], 35, 28, 380), []),
        ("tracked_skateboard_side.png", skt, cam([0, 0, 15], 180, 0, 320, 0.0), []),
        ("tracked_wheel_closeup.png", skt, cam([-46, 45, 15], 150, 20, 110), [a for n in LINKS_LEFT for a in ("--body", f"{n}:opacity=0.35")]),
        ("tracked_loader.png", os.path.join(DESIGNS, "vehicle_loader_tracked.sc"), cam([30, 0, 40], 140, 22, 520), []),
        ("tracked_dump.png", os.path.join(DESIGNS, "vehicle_dump_tracked.sc"), cam([-10, 0, 40], 215, 22, 520), []),
        ("tracked_combo.png", os.path.join(DESIGNS, "vehicle_combo_tracked.sc"), cam([10, 0, 40], 140, 22, 560), []),
        ("tracked_forklift.png", os.path.join(DESIGNS, "vehicle_forklift_tracked.sc"), cam([30, 0, 40], 140, 22, 520), []),
        ("remote_iso.png", rw, cam([0, 0, 18], -35, 35, 260), []),
        ("remote_front.png", rw, cam([0, 0, 18], 145, 22, 260), []),
        ("remote_corner.png", rw, cam([42, -18, 18], -45, 15, 200), []),
        ("remote_under.png", rw, cam([0, 0, 10], -35, -40, 260), []),
        ("remote_inside.png", rw, cam([0, 0, 18], -35, 40, 260), ["--body", "remote_pcb:opacity=0.15", "--body", "remote_wall_back:opacity=0.12"]),
        ("remote_exploded.png", os.path.join(BUILD, "remote_exploded.sc"), cam([0, 0, 60], -35, 26, 420), []),
        ("remote_pla_iso.png", os.path.join(BUILD, "remote_pla.sc"), cam([0, 0, 18], -35, 35, 260), []),
        ("remote_pair.png", os.path.join(BUILD, "remote_pair.sc"), cam([0, 0, 18], -25, 35, 420), []),
        ("site_loader_remotes.png", os.path.join(BUILD, "site_loader_remotes.sc"), cam([30, -55, 30], -25, 28, 620), []),
        ("playground_bridge.png", os.path.join(DESIGNS, "playground_bridge.sc"), cam([25, 0, 20], -30, 28, 780), []),
        ("playground_bridge_side.png", os.path.join(DESIGNS, "playground_bridge.sc"), cam([25, 0, 30], 0, 2, 700), []),
        ("playground_parts.png", os.path.join(BUILD, "playground_parts.sc"), cam([80, 0, 20], -30, 35, 560), []),
        ("playground_parts_pla.png", os.path.join(BUILD, "playground_parts_pla.sc"), cam([80, 0, 20], -30, 35, 560), []),
        ("playground_plateau.png", os.path.join(BUILD, "playground_plateau.sc"), cam([-120, 0, 20], -30, 32, 1000), []),
        ("blocks_loader.png", os.path.join(BUILD, "blocks_loader.sc"), cam([60, 0, 40], -40, 38, 520), []),
        ("blocks_dump.png", os.path.join(BUILD, "blocks_dump.sc"), cam([0, 0, 60], -140, 42, 560), []),
        ("forklift_crate.png", os.path.join(BUILD, "forklift_crate.sc"), cam([90, 0, 60], -43, 29, 560), []),
        ("forklift_pylon.png", os.path.join(BUILD, "forklift_pylon.sc"), cam([90, 0, 60], -52, 20, 520), []),
        ("forklift_fence.png", os.path.join(BUILD, "forklift_fence.sc"), cam([95, 0, 60], -52, 20, 520), []),
        ("forklift_platform.png", os.path.join(BUILD, "forklift_platform.sc"), cam([120, 0, 60], -40, 25, 600), []),
        ("forklift_platform_side.png", os.path.join(BUILD, "forklift_platform.sc"), cam([120, 0, 60], 180, 0, 520, 0.0), []),
        ("grabber_pylon.png", os.path.join(BUILD, "grabber_pylon.sc"), cam([92, 0, 15], -34, 29, 300), []),
        ("grabber_block_top.png", os.path.join(BUILD, "grabber_block.sc"), cam([97, 0, 8], 0, 89.9, 240, 0.0), []),
        ("grabber_block_carry_top.png", os.path.join(BUILD, "grabber_block_carry.sc"), cam([97, 0, 8], 0, 89.9, 240, 0.0), []),
        ("grabber_pylon_carry.png", os.path.join(BUILD, "grabber_pylon_carry.sc"), cam([92, 0, 15], -34, 29, 300), []),
        ("grabber_side_carry.png", os.path.join(BUILD, "grabber_pylon_carry.sc"), cam([82, 0, 25], 180, 0, 260, 0.0), []),
        ("grabber_side_lowered.png", os.path.join(DESIGNS, "vehicle_grabber.sc"), cam([25, 0, 70], 180, 0, 520, 0.0), []),
        ("tracked_grabber.png", os.path.join(DESIGNS, "vehicle_grabber_tracked.sc"), cam([30, 0, 40], 140, 22, 520), []),
        ("loader_dumps_into_dump.png", os.path.join(BUILD, "loader_dumps_into_dump.sc"), cam([110, 0, 80], 180, 0, 700, 0.0), []),
        ("loader_dumps_into_dump_iso.png", os.path.join(BUILD, "loader_dumps_into_dump.sc"), cam([110, 0, 70], 140, 24, 700), []),
    ]
    for kit in ("skateboard", "loader", "dump", "combo", "forklift", "grabber", "wood_wheels", "remote", "playground"):
        for f in sorted(os.listdir(BUILD)):
            if f.startswith(f"{kit}_sheet") and f.endswith(".sc"):
                shots.append((f.replace(".sc", ".png"), os.path.join(BUILD, f), cam([150, 150, 0], 0, 89.9, 420, 0.0), []))
    for old in os.listdir(RENDERS):
        if old.endswith(".png"):
            os.remove(os.path.join(RENDERS, old))
    for name, design, camera, extra in shots:
        scx.snapshot(design, os.path.join(RENDERS, name), 1600, 1100 if "sheet" not in name else 1600, camera=camera, extra=["--no-axes"] + extra)
    log(t0, f"renders: {len(shots)}")
    return [sh[0] for sh in shots]


TITLE_W = 1200
GLYPH_W = 0.5


def drawtext(text, y, size, enable=None):
    size = min(size, int(TITLE_W / (GLYPH_W * len(text))))
    s = ("drawtext=fontfile=/System/Library/Fonts/Helvetica.ttc:text='" + text.replace(":", "\\:").replace("'", "") +
         f"':x=28:y={y}:fontsize={size}:fontcolor=0x1f1f24:box=1:boxcolor=white@0.7:boxborderw=8")
    return s + (f":enable='between(n,{enable[0]},{enable[1]})'" if enable else "")


def frames_to_mp4(frames_dir, mp4, fps, title=None, captions=()):
    vf = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    if title:
        vf += "," + drawtext(title, 24, 30)
    ends = [c[0] - 1 for c in captions[1:]] + [100000]
    for (start, text), end in zip(captions, ends):
        vf += "," + drawtext(text, "h-th-32", 26, (start, end))
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(frames_dir, "frame-%04d.png"),
                    "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", mp4], check=True)


def concat(clips, out_name):
    lst = os.path.join(BUILD, "concat.txt")
    with open(lst, "w") as fh:
        fh.write("".join(f"file '{c}'\n" for c in clips))
    full = os.path.join(VIDEO, out_name)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", full], check=True)
    return full


def render_clip(t0, clip, width, height, fps, prefix):
    path = os.path.join(SCRIPTS, f"pg_video_{clip.name}.json")
    clip.script.dump(path)
    d = os.path.join(BUILD, f"pg_video_{clip.name}.sc")
    scx.run_script(path, save=d, results=False)
    frames = os.path.join(BUILD, "frames", f"pg_{clip.name}")
    if os.path.isdir(frames):
        shutil.rmtree(frames)
    os.makedirs(frames)
    p = os.path.join(BUILD, "anim_job.json")
    target, yaw, pitch, dist = clip.camera
    with open(p, "w") as fh:
        json.dump({"commands": [{"command": "motion.export_animation", "params": {
            "study": pg_video.STUDY, "path": frames, "samples": clip.steps + 1, "width": width, "height": height,
            "camera": cam(list(target), yaw, pitch, dist), "grid": True, "axes": False}}]}, fh)
    scx.run_script(p, design_in=d, results=False, timeout=7200)
    mp4 = os.path.join(VIDEO, f"{prefix}{clip.name}.mp4")
    frames_to_mp4(frames, mp4, fps, clip.title, clip.captions)
    log(t0, f"video {clip.name}: {clip.steps + 1} frames")
    return mp4


def playground_video(t0, width=1280, height=800, fps=20):
    fresh_videos("constructors_playground_")
    clips = [render_clip(t0, make_clip(), width, height, fps, "constructors_playground_") for make_clip in pg_video.CONNECTIONS]
    out = [concat(clips, "constructors_playground_connections.mp4")]
    for c in clips:
        os.remove(c)
    out.append(render_clip(t0, pg_video.plateau_clip(), width, height, fps, "constructors_playground_"))
    return out


def video(t0, width=1280, height=800, fps=20):
    fresh_videos("constructors_v05_")
    clips = []
    sk = os.path.join(DESIGNS, "skateboard.sc")
    ld = os.path.join(DESIGNS, "vehicle_loader.sc")
    db = os.path.join(DESIGNS, "vehicle_dump.sc")
    cb = os.path.join(DESIGNS, "vehicle_combo.sc")
    fk = os.path.join(DESIGNS, "vehicle_forklift.sc")
    n = len(asm.BUILD_ORDER)
    total = (n + 2) * asm.STEPS_PER_PART
    ld_study = {"name": "Attach and lift", "steps": 120, "keys": [
        {"joint": "Loader attach", "points": [[0, 90], [30, 0], [120, 0]]},
        {"joint": "Loader arm", "points": [[0, 0], [40, 0], [75, round(LD_TRAVEL, 4)], [85, round(LD_TRAVEL, 4)], [120, 0]]}]}
    db_study = {"name": "Attach and tip", "steps": 120, "keys": [
        {"joint": "Dump attach", "points": [[0, 90], [30, 0], [120, 0]]},
        {"joint": "Bed hinge", "points": [[0, 0], [40, 0], [75, DB_TRAVEL], [85, DB_TRAVEL], [120, 0]]}]}
    cb_steps, cb_keys = combo.keys(35, hold=10, attach=30, back=True)
    cb_study = {"name": "Attach and work", "steps": cb_steps, "keys": cb_keys}
    fk_study = {"name": "Attach and lift", "steps": 120, "keys": [{"joint": "Forklift attach", "points": [[0, 90], [30, 0], [120, 0]]}] + fork.study_keys(
        [[0, 0], [40, 0], [75, fork.LIFT_MAX], [85, fork.LIFT_MAX], [120, 0]])}
    gb_study = {"name": "Attach and grab", "steps": 120, "keys": [{"joint": "Grabber attach", "points": [[0, 90], [30, 0], [120, 0]]}] + grab.study_keys(
        [[0, 0], [40, 0], [70, grab.CARRY], [90, grab.CARRY], [120, 0]])}
    build_caps = [(i * asm.STEPS_PER_PART * 3, text) for i, (_, _, _, text) in enumerate(asm.BUILD_ORDER)]
    plan = [
        ("1_skateboard_assembly", sk, None, "Build skateboard", total * 3 + 1, cam([0, 0, 20], 35, 30, 460),
         "1 - Controllable base: one PCB with the motors on it; each drive motor turns its rear wheel"),
        ("2_front_loader", ld, ld_study, "Attach and lift", 201, cam([30, 0, 40], 140, 20, 600),
         "2 - Front loader: no motor, its gear drops onto the PTO gear; lifts and auto-dumps"),
        ("3_dump_bed", db, db_study, "Attach and tip", 201, cam([-15, 0, 50], 215, 20, 620),
         "3 - Dump bed: no motor, driven by the same PTO gear; tips 50 degrees"),
        ("4_garbage_truck", cb, cb_study, "Attach and work", 2 * cb_steps + 1, cam([5, 0, 55], 140, 18, 660),
         f"4 - Garbage truck: one screw, two jobs; forward lifts the scoop, backward tips the bed {DB_TRAVEL:.0f} degrees"),
        ("5_forklift", fk, fk_study, "Attach and lift", 201, cam([30, 0, 45], 140, 20, 600),
         f"5 - Forklift: the loader's drive swings two arms; pins in the masts keep the forks level as they rise {fork.LIFT_MAX:.0f} mm"),
        ("6_tracked_loader", os.path.join(DESIGNS, "vehicle_loader_tracked.sc"), ld_study, "Attach and lift", 201, cam([30, 0, 40], 140, 20, 600),
         "6 - Tracked: same controllable base; printed TPU tracks replace the wheels"),
        ("7_grabber", os.path.join(DESIGNS, "vehicle_grabber.sc"), gb_study, "Attach and grab", 201, cam([92, 0, 10], 150, 35, 300),
         "7 - Grabber: a claw head on the forklift's mast; setting down opens the claws, lifting lets a rubber band pinch them shut"),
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
        mp4 = os.path.join(VIDEO, f"constructors_v05_{name}.mp4")
        frames_to_mp4(frames, mp4, fps, title, build_caps if name == "1_skateboard_assembly" else ())
        clips.append(mp4)
        log(t0, f"video {name}: {samples} frames")
    clips.append(concat(clips, "constructors_v05_assembly.mp4"))
    clips += playground_video(t0, width, height, fps)
    info = {}
    for c in clips:
        r = subprocess.run(["/opt/homebrew/bin/ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,nb_frames,r_frame_rate",
                            "-of", "json", c], capture_output=True, text=True)
        info[os.path.basename(c)] = json.loads(r.stdout)
    with open(os.path.join(REPORTS, "video.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    return info


def loads(t0):
    import load05
    out = {}
    lift = [(i, kin.scoop_carriage_x(i / 20) - kin.dump_carriage_x(0.0), math.degrees(kin.SCOOP_UP) * i / 20) for i in range(21)]
    scoop = [{"joint": "Combo carriage", "points": [[i, round(x, 4)] for i, x, _ in lift]}, {"joint": "Scoop pivot", "points": [[i, round(a, 4)] for i, _, a in lift]}]
    for which, study, carriage, payload_comp, pt, g, slide_eff in (
            ("loader", None, "loader_carriage", "loader_bucket", load05.loader_payload_point(), P.LOADER_PAYLOAD_G, kin.peg_efficiency),
            ("dump", None, "dump_carriage", "dump_bed", load05.dump_payload_point(), P.DUMP_PAYLOAD_G, kin.nose_efficiency),
            ("combo", scoop, "combo_carriage", "combo_scoop", load05.scoop_payload_point(), P.V05_COMBO_PAYLOAD_G, kin.scoop_efficiency),
            ("forklift", None, fork.CARRIAGE, fork.HEAD, load05.fork_payload_point(), P.LOADER_PAYLOAD_G, fork.lift_efficiency),
            ("grabber", None, fork.CARRIAGE, grab.HEAD, load05.fork_payload_point(), P.LOADER_PAYLOAD_G, fork.lift_efficiency)):
        s = make.vehicle_script(which)
        design = os.path.join(DESIGNS, f"vehicle_{which}.sc")
        if study:
            source, design = design, os.path.join(BUILD, f"load_{which}.sc")
            scx.exec_cmd(source, "motion.study", {"name": "Load", "steps": 20, "keys": study}, save=design)
        out[which] = {}
        for scale in (1.0, 2.0):
            out[which][f"payload x{scale:g}"] = load05.curve(design, "Load" if study else "Travel", s.groups, MOVING[which], carriage, payload_comp, pt, g * scale, BUILD, slide_eff)
        log(t0, f"load {which}: {out[which]['payload x1']['imax_a']:.3f} A, {out[which]['payload x1']['moving_mass_g']:.1f} g moving")
    out["clutch"] = clutch_band(out, t0)
    with open(os.path.join(REPORTS, "loads.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    if not out["clutch"]["ok"]:
        raise SystemExit(f"PTO clutch slip band {out['clutch']['slip_pla_nm']} misses {out['clutch']['need_nm']}..{out['clutch']['max_nm']} N m: change V05_CLUTCH_ARM_T or V05_CLUTCH_FLANK")
    return out


def clutch_band(curves, t0):
    import strength
    to_pto = 1 / (P.V05_GEAR_CHAIN * P.V05_GEAR_EFF)
    worst = max(curves, key=lambda w: curves[w]["payload x1"]["tmax_mnm"])
    need = curves[worst]["payload x1"]["tmax_mnm"] / 1000 * to_pto * P.V05_CLUTCH_LIFT_MARGIN
    top = P.V05_CLUTCH_MAX_FRAC * strength.aux_stall_nm()
    pla = strength.clutch_numbers(strength.PLA)
    double = {w: round(curves[w]["payload x2"]["tmax_mnm"] / 1000 * to_pto, 4) for w in curves}
    log(t0, f"clutch: slips at {pla['lo_nm']:.4f}..{pla['hi_nm']:.4f} N m, needs >= {need:.4f} ({worst}) and <= {top:.4f}")
    return {"slip_pla_nm": [round(pla["lo_nm"], 4), round(pla["hi_nm"], 4)], "need_nm": round(need, 4), "need_from": worst, "max_nm": round(top, 4),
            "double_payload_pto_nm": double, "by_mu": pla["slip_nm_by_mu"], "ok": pla["lo_nm"] >= need and pla["hi_nm"] <= top}


def strength_stage(t0):
    import load05
    import strength
    worst = 0.0
    for which in ADDONS:
        for t in ("", "_tracked"):
            s = make.vehicle_script(which, t == "_tracked")
            comp_of = {b: c for c, bs in s.groups.items() for b in bs}
            bodies = load05.evaluate(os.path.join(DESIGNS, f"vehicle_{which}{t}.sc"), os.path.join(BUILD, "strength_eval.json"))
            m = sum(strength.body_mass_g(b["name"], b["volume_mm3"], comp_of.get(b["name"])) for b in bodies)
            worst = max(worst, m + PAYLOAD_G[which])
    out = strength.run(worst)
    with open(os.path.join(REPORTS, "strength.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    log(t0, f"strength: {len(out['checks'])} checks at {worst:.0f} g, {len(out['failed'])} required below target")
    if out["failed"]:
        raise SystemExit(f"strength checks failed: {out['failed']}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Constructors v0.5 SolidCraft pipeline")
    ap.add_argument("stages", nargs="*", default=["designs", "checks", "loads", "strength", "laser", "stl", "renders", "video"])
    a = ap.parse_args()
    t0 = time.time()
    if "designs" in a.stages:
        build_designs(t0)
    if "checks" in a.stages:
        checks(t0)
    if "loads" in a.stages:
        loads(t0)
    if "strength" in a.stages:
        strength_stage(t0)
    if "laser" in a.stages:
        lasers(t0)
    if "stl" in a.stages:
        stls(t0)
    if "renders" in a.stages:
        renders(t0)
    if "video" in a.stages:
        video(t0)
    elif "video_playground" in a.stages:
        playground_video(t0)
    log(t0, "done")


if __name__ == "__main__":
    main()
