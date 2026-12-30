import json
import math
import os
import sys
from typing import Dict, List, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SC = os.path.join(ROOT, "cad", "solidcraft")
sys.path.insert(0, os.path.join(SC, "gen"))
sys.path.insert(0, os.path.join(ROOT, "cad"))

import combo  # noqa: E402
import fork  # noqa: E402
import grab  # noqa: E402
import kin  # noqa: E402
import make  # noqa: E402
import params as P  # noqa: E402
import playground as PG  # noqa: E402
import scx  # noqa: E402
from sc import Script  # noqa: E402

CACHE = os.path.join(HERE, "cache")
DESIGNS = os.path.join(SC, "designs")
SAMPLES = 41
YARD = (600.0, 320.0)
YARD_TILES = (round(YARD[0] / PG.DECK_L), round(YARD[1] / PG.DECK_W))
CHORD = 0.04

T = PG.T
TOP1 = PG.LEVEL + T
TOP2 = TOP1 + PG.LEVEL

VEHICLES = {"loader": "vehicle_loader_tracked.sc", "dump": "vehicle_dump.sc", "combo": "vehicle_combo.sc",
            "forklift": "vehicle_forklift.sc", "grabber": "vehicle_grabber.sc", "remote": "remote.sc"}


def export_glb(design: str, out: str) -> None:
    scx.exec_cmd(design, "file.export", {"path": out, "format": "glb", "chord": CHORD})


def run_script(s: Script, name: str) -> str:
    js = os.path.join(CACHE, f"{name}.json")
    s.dump(js)
    sc = os.path.join(CACHE, f"{name}.sc")
    scx.run_script(js, save=sc, results=False)
    os.remove(js)
    return sc


def interp(points: List[List[float]], u: float) -> float:
    for (s0, v0), (s1, v1) in zip(points, points[1:]):
        if s0 <= u <= s1:
            return v0 + (v1 - v0) * (u - s0) / (s1 - s0) if s1 > s0 else v1
    return points[-1][1]


def lin_keys(joint: str, v1: float) -> List[dict]:
    return [{"joint": joint, "points": [[0, 0.0], [SAMPLES - 1, round(v1, 4)]]}]


GRAB_SAMPLES = 10
GRAB_CARRY = 45.0


def grabber_keys() -> Tuple[List[dict], float]:
    _, ob = grab.obstacle("pylon")
    a = grab.grip_angle(ob)
    grip = math.degrees(a - grab.open_a())
    lift = [[0, 0.0], [GRAB_SAMPLES, grab.CARRY], [SAMPLES - 1, GRAB_CARRY]]
    keys = grab.study_keys(lift)
    for k in keys:
        if k["joint"] == "Claw left":
            k["points"] = [[i, grip if abs(v) > abs(grip) else v] for i, v in k["points"]]
        if k["joint"] == "Claw right":
            k["points"] = [[i, -grip if abs(v) > abs(grip) else v] for i, v in k["points"]]
    return keys, grab.grip_drop(a)


def combo_keys() -> List[dict]:
    half = SAMPLES // 2
    _, keys = combo.keys(half)
    return [{"joint": k["joint"], "points": [[i - half, v] for i, v in k["points"] if i >= half]} for k in keys]


def study_keys() -> Dict[str, List[dict]]:
    travel = math.degrees(kin.TRAVEL)
    gk, _ = grabber_keys()
    return {"loader": lin_keys("Loader arm", travel), "forklift": fork.study_keys([[0, 0.0], [SAMPLES - 1, fork.LIFT_MAX]]),
            "dump": lin_keys("Bed hinge", P.DUMP_BETA_UP_DEG), "combo": combo_keys(), "grabber": gk}


def sample_motion(name: str, design: str, keys: List[dict]) -> dict:
    tmp = os.path.join(CACHE, f"{name}_study.sc")
    scx.exec_cmd(design, "motion.study", {"name": "Video", "steps": SAMPLES - 1, "keys": keys}, save=tmp)
    out = os.path.join(CACHE, f"{name}_motion_raw.json")
    scx.exec_cmd(tmp, "motion.export", {"study": "Video", "samples": SAMPLES, "path": out})
    with open(out) as fh:
        raw = json.load(fh)
    os.remove(out)
    os.remove(tmp)
    occ: Dict[str, List[List[float]]] = {}
    for smp in raw["samples"]:
        for p in smp["positions"]:
            q = p["pose"]
            occ.setdefault(p["occurrence"], []).append(q["origin"] + q["x"] + q["y"] + q["z"])
    moving = {k: v for k, v in occ.items() if any(abs(a - b) > 1e-6 for row in v for a, b in zip(row, v[0]))}
    joints = {k["joint"]: [round(interp(k["points"], i), 4) for i in range(SAMPLES)] for k in keys}
    return {"samples": SAMPLES, "occurrences": moving, "joints": joints}


def site() -> Tuple[Script, Dict[str, List[List[str]]]]:
    s = Script()
    b = PG.Builder(s, "wood", prefix="site")
    roles: Dict[str, List[List[str]]] = {}

    def tag(role: str, n0: int) -> None:
        roles.setdefault(role, []).extend(b.pieces[n0:])

    def add(role: str, fn) -> None:
        n0 = len(b.pieces)
        fn()
        tag(role, n0)

    hx, hy, g = PG.DECK_L / 2, PG.DECK_W / 2, PG.GRID
    ex, ey = PG.DECK_L - g / 2, PG.DECK_W - g / 2
    for x in (-hx, hx):
        for y in (-hy, hy):
            add("tile", lambda: b.deck(x, y, T))
    nx, ny = YARD_TILES
    ramp_tiles = ((-PG.DECK_L - PG.RAMP_RUN / 2, hy), (PG.DECK_L + PG.RAMP_RUN / 2, -hy))
    for x in ((i + 0.5) * PG.DECK_L for i in range(-nx, nx)):
        for y in ((j + 0.5) * PG.DECK_W for j in range(-ny, ny)):
            if (abs(x) < PG.DECK_L and abs(y) < PG.DECK_W) or (x, y) in ramp_tiles:
                continue
            add("yard", lambda: b.deck(x, y, T))
    for y in (-ey + g, ey - g):
        add("frame", lambda: b.portal(0.0, y, "x", T))
    for x in (-ex + g, ex - g):
        add("frame", lambda: b.portal(x, 0.0, "y", T))
    for x, y in ((ex, ey), (ex, -ey), (-ex, -ey), (-ex, ey), (hx - g / 2, hy - g / 2), (-hx + g / 2, -hy + g / 2)):
        add("frame", lambda: b.pylon(x, y, T))
    for x in (-hx, hx):
        for y in (-hy, hy):
            add("collider_only" if (x, y) == (-PG.RAMP_RUN / 2, hy) else "level1", lambda: b.deck(x, y, TOP1))
    for y in (g / 2, PG.DECK_W - g / 2):
        add("frame", lambda: b.foot(-PG.DECK_L - g / 2, y))
        add("frame", lambda: b.portal(-PG.DECK_L, y, "x", T))
        add("frame", lambda: b.portal(0.0, y, "x", TOP1))
        add("frame", lambda: b.portal(PG.DECK_L - g, y, "x", TOP1))
    for y in (-g / 2, -PG.DECK_W + g / 2):
        add("frame", lambda: b.foot(PG.DECK_L + g / 2, y))
        add("frame", lambda: b.portal(PG.DECK_L, y, "x", T))
    add("ramp", lambda: b.ramp(-PG.DECK_L - PG.RAMP_RUN, hy, 0.0 + T, 1))
    add("ramp", lambda: b.ramp(-PG.RAMP_RUN, hy, TOP1, 1))
    add("ramp", lambda: b.ramp(PG.DECK_L + PG.RAMP_RUN, -hy, T, -1))
    add("level2", lambda: b.deck(hx, hy, TOP2))
    add("fence", lambda: b.blade("pg_long_1", hx, ey, "x", TOP2))
    add("fence", lambda: b.pylon(ex, ey, TOP2, 2))
    for x, y, lv in ((-640.0, 360.0, 2), (-600.0, 360.0, 1), (-560.0, 360.0, 1)):
        add("tower", lambda: b.foot(x, y))
        add("tower", lambda: b.pylon(x, y, T, lv))
    s.finish()
    return s, roles


def cargo() -> Tuple[Script, Dict[str, List[List[str]]]]:
    s = Script()
    b = PG.Builder(s, "wood", prefix="cargo")
    roles: Dict[str, List[List[str]]] = {}

    def add(role: str, fn) -> None:
        n0 = len(b.pieces)
        fn()
        roles.setdefault(role, []).append([n for p in b.pieces[n0:] for n in p])

    for x, y in ((make.BUCKET_BLOCK_X, -make.BLOCK_Y), (make.BUCKET_BLOCK_X, make.BLOCK_Y)):
        add("loader_blocks", lambda: b.block(x, y, make.BUCKET_FLOOR_Z + PG.TAB_L))
    for i in range(4):
        for y in (-make.BLOCK_Y, make.BLOCK_Y):
            add("dump_blocks", lambda: b.block(make.BED_X0 + i * make.BED_PITCH, y, make.BED_FLOOR_Z + PG.TAB_L, turn=i % 2 == 1))
    add("crate", lambda: b.crate(make.CRATE_X, 0.0, 0.0))
    xc, _ = grab.obstacle("pylon")
    add("grab_pylon", lambda: b.foot(xc, 0.0) + b.pylon(xc, 0.0, T))
    for i in range(14):
        add("loose_blocks", lambda: b.block(0.0, 0.0, PG.TAB_L, turn=i % 2 == 1))
    for i in range(3):
        add("loose_pylons", lambda: b.foot(0.0, 0.0) + b.pylon(0.0, 0.0, T))
    s.finish()
    return s, roles


KIT_PITCH = 400.0


def kit() -> Tuple[Script, Dict[str, List[List[str]]]]:
    s = Script()
    b = PG.Builder(s, "wood", prefix="kit")
    roles: Dict[str, List[List[str]]] = {}
    pieces = (("ramp", lambda x: b.ramp(x, 0.0, 0.0, 1)), ("deck", lambda x: b.deck(x, 0.0, 0.0)), ("foot", lambda x: b.foot(x, 0.0)),
              ("pylon_1", lambda x: b.pylon(x, 0.0, 0.0, 1)), ("pylon_2", lambda x: b.pylon(x, 0.0, 0.0, 2)),
              ("portal", lambda x: b.portal(x, 0.0, "x", 0.0)))
    for i, (role, fn) in enumerate(pieces):
        n0 = len(b.pieces)
        fn(i * KIT_PITCH)
        roles[role] = [[n for p in b.pieces[n0:] for n in p]]
    s.finish()
    return s, roles


def main() -> None:
    os.makedirs(CACHE, exist_ok=True)
    meta: Dict[str, object] = {"vehicles": {}, "units": "mm"}
    keys = study_keys()
    for name, fn in VEHICLES.items():
        design = os.path.join(DESIGNS, fn)
        export_glb(design, os.path.join(CACHE, f"{name}.glb"))
        entry: Dict[str, object] = {"glb": f"{name}.glb"}
        if name in keys:
            with open(os.path.join(CACHE, f"{name}_motion.json"), "w") as fh:
                json.dump(sample_motion(name, design, keys[name]), fh)
            entry["motion"] = f"{name}_motion.json"
        meta["vehicles"][name] = entry
        print(f"exported {name}", flush=True)
    for name, fn in (("site", site), ("cargo", cargo), ("kit", kit)):
        s, roles = fn()
        sc = run_script(s, name)
        export_glb(sc, os.path.join(CACHE, f"{name}.glb"))
        os.remove(sc)
        meta[name] = {"glb": f"{name}.glb", "roles": roles}
        print(f"exported {name}", flush=True)
    _, drop = grabber_keys()
    meta["grab_drop"] = drop
    meta["grab_closed_u"] = GRAB_SAMPLES / (SAMPLES - 1)
    meta["combo_rest"] = 0.5
    meta["dock_slide"] = P.V05_DOCK_SLIDE
    meta["fork"] = {"crate_x": make.CRATE_X, "edge_x": make.PLATFORM_EDGE_X, "pickup": make.tine_lift(PG.RUNNER_H - P.V05_FORK_TINE_T / 2),
                    "crate_hw": PG.CRATE_HW, "crate_top": PG.CRATE_WALL_Z + PG.CRATE_H}
    meta["levels"] = {"t": T, "top1": TOP1, "top2": TOP2, "grid": PG.GRID, "deck_l": PG.DECK_L, "deck_w": PG.DECK_W,
                      "ramp_run": PG.RAMP_RUN, "landing": PG.LANDING, "slope": PG.SLOPE,
                      "yard": [YARD_TILES[0] * PG.DECK_L, YARD_TILES[1] * PG.DECK_W]}
    meta["kit_pitch"] = KIT_PITCH
    meta["wheel_r"] = P.V05_WHEEL_D / 2
    meta["track_r"] = P.V05_TRACK_PITCH_R
    meta["crate_runner_h"] = PG.RUNNER_H
    with open(os.path.join(CACHE, "meta.json"), "w") as fh:
        json.dump(meta, fh, indent=1)


if __name__ == "__main__":
    main()
