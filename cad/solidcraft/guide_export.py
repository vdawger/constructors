import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from typing import Callable, Dict, List, Optional, Set, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
ROOT = os.path.dirname(CAD)
sys.path.insert(0, os.path.join(HERE, "gen"))
sys.path.insert(0, CAD)

import asm  # noqa: E402
import hw  # noqa: E402
import make  # noqa: E402
import paths  # noqa: E402
import scx  # noqa: E402
from sc import Script  # noqa: E402

FORMAT = "rocking-rigs.guide/1"
OUT = os.path.join(ROOT, "assembly", "public", "guides")
CHORD = 0.05

DESIGNS: Dict[str, Callable[[], Script]] = {
    "skateboard": lambda: make.skateboard_script(False),
    "skateboard_tracked": lambda: make.skateboard_script(False, True),
    **{w: (lambda w=w: make.vehicle_script(w)) for w in make.EMIT},
}

WOOD = {"#e3c99a", "#cfae78"}
TPU = {"#2b2b2b"}
WORDS = {"pto": "PTO", "gear30": "30T gear", "gear13": "13T gear", "pinion16": "16T pinion", "act": "actuator", "o2": "O2", "9l": "9L", "n20": "N20"}
SIDE = {"left", "right", "a", "b"}
END = {"front", "rear"}
NAMED: List[Tuple[str, str, str]] = [
    (r"_nylock(_[ab])?_ring$", "", "hardware"),
    (r"_nylock(_[ab])?$", "M3 nylon lock nut", "hardware"),
    (r"bearing623$", "623 bearing", "hardware"),
    (r"_bushing(_\d+)?$", "Printed bushing", "printed"),
    (r"(_screw|_screw_m3)$", "M3 screw", "hardware"),
    (r"_rod$", "M3 threaded rod", "hardware"),
    (r"_lift_nut$|_pinion_nut$|_crown_nut$|_gear_nut$|_carriage_nut$", "M3 nut", "hardware"),
    (r"^loader_arm_", "Lower arm", "wood"),
    (r"^loader_level_link_", "Upper arm", "wood"),
    (r"^loader_bucket_ear_", "Scoop ear", "wood"),
    (r"^loader_bucket_side_", "Scoop side", "wood"),
    (r"^loader_bucket_floor$", "Scoop floor", "wood"),
    (r"^loader_bucket_back$", "Scoop back", "wood"),
    (r"_lock_pin$", "Lock pin", "printed"),
    (r"^loader_act_carriage$", "Carriage", "printed"),
    (r"^loader_act_housing$", "Drive housing", "printed"),
    (r"^loader_act_gear13$", "13T gear", "printed"),
    (r"^loader_hood_rear$", "Hood grille", "wood"),
    (r"_snap_", "Snap pin", "printed"),
    (r"^n20_", "N20 50:1 motor", "electronics"),
    (r"^pogo_", "Pogo contact", "electronics"),
    (r"^cell_clip_", "AAA cell clip", "electronics"),
    (r"^cell_", "AAA cell", "electronics"),
    (r"^led_", "LED", "electronics"),
    (r"^power_switch$", "Slide switch", "electronics"),
    (r"^ch_button$", "Tact button", "electronics"),
    (r"^pcb_ic_[01]$", "Motor driver", "electronics"),
    (r"^pcb_ic_[234]$", "Capacitor", "electronics"),
    (r"^pcb_radio$", "Radio module", "electronics"),
    (r"^pcb$", "Vehicle PCB", "electronics"),
]


def label(name: str, color: str, length: float) -> Tuple[str, str]:
    for pat, text, cat in NAMED:
        if re.search(pat, name):
            if text in ("M3 screw", "M3 threaded rod"):
                text = f"{text} × {screw_len(name, length)} mm"
            return text, cat
    base = name
    for p in asm.ADDON_PREFIXES:
        if base.startswith(p):
            base = base[len(p):]
    words = [w for w in base.split("_") if w and w not in SIDE and not w.isdigit()]
    while len(words) > 1 and words[-1] in END:
        words.pop()
    words = [WORDS.get(w, w) for w in words]
    text = " ".join(words) or name
    text = text[0].upper() + text[1:]
    cat = "wood" if color in WOOD else "tpu" if color in TPU else "printed"
    return text, cat


def screw_len(name: str, length: float) -> int:
    if name.endswith("_rod"):
        return int(round(length))
    shank = length - hw.HEAD_H
    return min(hw.LENGTHS, key=lambda n: abs(n - shank))


def glb_json(path: str) -> dict:
    with open(path, "rb") as fh:
        head = fh.read(20)
        n = struct.unpack("<I", head[12:16])[0]
        return json.loads(fh.read(n))


def body_extents(doc: dict) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        lo, hi = [1e18] * 3, [-1e18] * 3
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            acc = doc["accessors"][prim["attributes"]["POSITION"]]
            lo = [min(a, b) for a, b in zip(lo, acc["min"])]
            hi = [max(a, b) for a, b in zip(hi, acc["max"])]
        out[node["name"]] = max(b - a for a, b in zip(lo, hi))
    return out


def groups_of(s: Script) -> Dict[str, List[str]]:
    g = dict(asm.skate_groups(s))
    for k, v in s.groups.items():
        g.setdefault(k, list(v))
    return g


def resolve(sel: str, groups: Dict[str, List[str]], where: str) -> List[str]:
    grp, _, pre = sel.partition("/")
    if grp not in groups:
        raise SystemExit(f"{where}: no group '{grp}' in the design")
    out = [b for b in groups[grp] if b.startswith(pre)]
    if not out:
        raise SystemExit(f"{where}: selector '{sel}' matches no body")
    return out


def guide_doc(gid: str, g: asm.Guide, s: Script, extents: Dict[str, float], model: str) -> dict:
    groups = groups_of(s)
    group_of = {b: k for k, v in groups.items() for b in v}
    base: List[str] = [b for sel in g.base for b in resolve(sel, groups, f"{gid} base")]
    placed: Dict[str, int] = {}
    steps = []
    moves: Dict[str, List[list]] = {}
    for i, st in enumerate(g.steps):
        where = f"{gid} step {i + 1}"
        hold = [b for sel in st.hold for b in resolve(sel, groups, where) if not any(b in resolve(p, groups, where) for p in st.parts)]
        stage = {b: k for k, sel in enumerate(st.parts) for b in resolve(sel, groups, where)}
        parts = hold + list(stage)
        carry = [b for sel in st.carry for b in resolve(sel, groups, where)]
        if not parts and not carry:
            raise SystemExit(f"{where}: no parts and nothing carried")
        for b in parts:
            if b in placed:
                raise SystemExit(f"{where}: '{b}' is already placed in step {placed[b] + 1}")
            if b in base:
                raise SystemExit(f"{where}: '{b}' is part of the base")
            placed[b] = i
        for b in carry:
            if placed.get(b, i) >= i:
                raise SystemExit(f"{where}: carries '{b}' before it is placed")
        for b in parts + carry:
            off = (0.0, 0.0, 0.0) if b in hold else st.offset(b, stage.get(b, 0))
            moves.setdefault(b, []).append([i] + [round(v, 4) for v in off])
        steps.append({"caption": st.caption, "parts": parts, "carry": carry, "onCar": st.on_car})
    if g.complete:
        missing = sorted(set(s.bodies) - set(placed) - set(base))
        if missing:
            raise SystemExit(f"{gid}: bodies in no step: {missing}")
    bodies = {}
    for b in base + list(placed):
        if b not in extents:
            raise SystemExit(f"{gid}: '{b}' is missing from {model}")
        text, cat = label(b, s.colors[b], extents[b])
        bodies[b] = {"group": group_of.get(b, b), "color": s.colors[b], "label": text, "category": cat, "moves": moves.get(b, [])}
    return {"format": FORMAT, "id": gid, "title": g.title, "kind": g.kind, "model": model, "base": base, "bodies": bodies, "steps": steps}


def check_paths(gid: str, g: asm.Guide, glb: str, doc: dict) -> None:
    clashes = paths.check_guide(glb, doc, asm.SNAP_FITS)
    if clashes and g.proven:
        raise SystemExit(f"{gid}: {len(clashes)} parts cannot get to their place. Change the step order or approach in asm.py:\n"
                         + "\n".join(f"  {c.text()}" for c in clashes))
    loose = paths.check_lock(glb, doc, g.lock_pin, asm.P.V05_DOCK_SLIDE) if g.lock_pin else []
    if loose:
        raise SystemExit(f"{gid}: the mount does not lock: " + "; ".join(loose))
    print(f"{gid}: " + (f"{len(clashes)} blocked motions, not proven yet" if clashes else "every part has a clear way in"), flush=True)


def git_rev() -> str:
    r = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    d = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", "cad"], capture_output=True, text=True)
    return r.stdout.strip() + ("+dirty" if d.stdout.strip() else "")


def build_design(name: str, work: str, out: str) -> Tuple[Script, Dict[str, float], str]:
    s = DESIGNS[name]()
    js, sc, glb = os.path.join(work, f"{name}.json"), os.path.join(work, f"{name}.sc"), os.path.join(out, f"{name}.glb")
    s.dump(js)
    scx.run_script(js, save=sc, results=False)
    scx.exec_cmd(sc, "file.export", {"path": glb, "format": "glb", "chord": CHORD})
    return s, body_extents(glb_json(glb)), os.path.basename(glb)


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Export the assembly guides in asm.GUIDES as GLB models and step JSON")
    ap.add_argument("guides", nargs="*", default=list(asm.GUIDES))
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    t0 = time.time()
    os.makedirs(a.out, exist_ok=True)
    work = os.path.join(a.out, "_work")
    os.makedirs(work, exist_ok=True)
    built: Dict[str, Tuple[Script, Dict[str, float], str]] = {}
    index = []
    try:
        for gid in a.guides:
            g = asm.GUIDES[gid]
            if g.design not in built:
                built[g.design] = build_design(g.design, work, a.out)
                print(f"[{time.time() - t0:6.1f}s] built {g.design}", flush=True)
            s, ext, model = built[g.design]
            doc = guide_doc(gid, g, s, ext, model)
            check_paths(gid, g, os.path.join(a.out, model), doc)
            with open(os.path.join(a.out, f"{gid}.json"), "w") as fh:
                json.dump(doc, fh, separators=(",", ":"))
            index.append({"id": gid, "title": g.title, "kind": g.kind, "steps": len(doc["steps"])})
            print(f"[{time.time() - t0:6.1f}s] {gid}: {len(doc['steps'])} steps, {len(doc['bodies'])} bodies", flush=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    keep: Set[str] = {f"{e['id']}.json" for e in index} | {m for _, _, m in built.values()} | {"guides.json"}
    order = [gid for gid in asm.GUIDES if gid in a.guides]
    index.sort(key=lambda e: order.index(e["id"]))
    with open(os.path.join(a.out, "guides.json"), "w") as fh:
        json.dump({"format": FORMAT, "source": git_rev(), "generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "guides": index}, fh, indent=1)
    if set(a.guides) == set(asm.GUIDES):
        for f in os.listdir(a.out):
            if f not in keep:
                os.remove(os.path.join(a.out, f))


if __name__ == "__main__":
    main()
