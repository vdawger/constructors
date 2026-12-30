import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from typing import Callable, Dict, List, Optional, Set, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
ROOT = os.path.dirname(CAD)
sys.path.insert(0, os.path.join(HERE, "gen"))
sys.path.insert(0, CAD)

import asm  # noqa: E402
import glue  # noqa: E402
import hw  # noqa: E402
import kit  # noqa: E402
import laser  # noqa: E402
import make  # noqa: E402
import paths  # noqa: E402
import scx  # noqa: E402
from sc import Script  # noqa: E402

FORMAT = "rocking-rigs.guide/4"
NOTE_NEAR = 2.0
NOTE_DEEP = 4.0
CAMERA_BACK = 4.0
OUT = os.path.join(ROOT, "assembly", "public", "guides")
CHORD = 0.05

DESIGNS: Dict[str, Callable[[], Script]] = {
    "skateboard": lambda: make.skateboard_script(False),
    "skateboard_tracked": lambda: make.skateboard_script(False, True),
    **{w: (lambda w=w: make.vehicle_script(w)) for w in make.EMIT},
}

WOOD = {"#e3c99a", "#cfae78"}
TPU = {"#2b2b2b"}
WORDS = {"pto": "PTO", "gear30": "30T gear", "gear13": "13T gear", "act": "actuator", "n20": "N20"}
SIDE = {"left", "right", "a", "b"}
END = {"front", "rear"}
NAMED: List[Tuple[str, str, str]] = [
    (r"bearing623$", "623 bearing", "hardware"),
    (r"(_screw|_screw_m3)$", "M3 screw", "hardware"),
    (r"^wall_screw_|^board_screw_", "M3 screw", "hardware"),
    (r"^axle_screw_front_", "Long M4 screw", "hardware"),
    (r"^axle_screw_rear_", "Short M4 screw", "hardware"),
    (r"^axle_washer_", "Wide M4 washer", "hardware"),
    (r"^axle_nut_", "M4 lock nut", "hardware"),
    (r"^sprocket_", "Track wheel", "printed"),
    (r"^track_link_", "Track link", "printed"),
    (r"^wheel_bearing_", "Bearing tube", "printed"),
    (r"^axle_post_", "Axle post", "printed"),
    (r"^front_hub_", "Front hub", "printed"),
    (r"_gear_nut$|_carriage_nut$", "M3 nut", "hardware"),
    (r"^loader_arm_", "Lower arm", "wood"),
    (r"^loader_level_link_", "Upper arm", "wood"),
    (r"^loader_bucket_ear_", "Scoop ear", "wood"),
    (r"^loader_bucket_side_", "Scoop side", "wood"),
    (r"^loader_bucket_floor$", "Scoop floor", "wood"),
    (r"^loader_bucket_back$", "Scoop back", "wood"),
    (r"_lock_pin$", "Lock pin", "printed"),
    (r"^(loader|dump|combo|fork)_act_carriage$", "Carriage", "printed"),
    (r"^(loader|dump|combo|fork)_act_housing$", "Drive housing", "printed"),
    (r"^(dump|combo)_body_side_", "Frame and cab side", "wood"),
    (r"^(dump|combo)_cab_front$", "Cab front", "wood"),
    (r"^(dump|combo)_floor$", "Bed floor", "wood"),
    (r"^(dump|combo)_side_", "Bed side", "wood"),
    (r"^(dump|combo)_front_wall$", "Bed front wall", "wood"),
    (r"^combo_scoop_side_", "Scoop side and arm", "wood"),
    (r"^combo_scoop_floor$", "Scoop floor", "wood"),
    (r"^combo_scoop_back$", "Scoop back", "wood"),
    (r"^fork_arm_", "Lift arm", "wood"),
    (r"^fork_body_side_", "Cab and mast side", "wood"),
    (r"^fork_mast_tie$", "Mast tie", "wood"),
    (r"^fork_head_side_", "Fork side", "wood"),
    (r"^fork_back$", "Fork back plate", "wood"),
    (r"^fork_plate$", "Fork plate", "wood"),
    (r"^grab_side_", "Claw head side", "wood"),
    (r"^grab_shelf$", "Lower shelf", "wood"),
    (r"^grab_guide$", "Upper shelf", "wood"),
    (r"^grab_snap_claw_", "Fat pin", "printed"),
    (r"_hinge_bracket$", "Hinge bracket", "printed"),
    (r"_act_gear13$", "Small gear", "printed"),
    (r"^pto_gear30$", "Big gear", "printed"),
    (r"^pto_clutch_hub$", "Clutch hub", "printed"),
    (r"^pto_clutch_cap$", "Clutch cap", "printed"),
    (r"^aux_motor_cradle$", "Motor cradle", "printed"),
    (r"^(loader|fork)_hood_rear$", "Hood grille", "wood"),
    (r"^fork_snap_pivot_", "Short snap pin", "printed"),
    (r"^fork_snap_", "Long snap pin", "printed"),
    (r"_snap_", "Snap pin", "printed"),
    (r"^n20_", "Motor", "electronics"),
    (r"^cell_", "AAA cell", "electronics"),
    (r"^pcb$", "Circuit board", "electronics"),
]


def label(name: str, color: str, size: Tuple[float, float, float]) -> Tuple[str, str]:
    for pat, text, cat in NAMED:
        if re.search(pat, name):
            if text == "M3 screw":
                text = f"{text} × {screw_len(max(size))} mm"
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


def screw_len(length: float) -> int:
    shank = length - hw.HEAD_H
    best = min(hw.LENGTHS, key=lambda n: abs(n - shank))
    if abs(best - shank) > 1.0:
        raise SystemExit(f"no stock M3 screw is {shank:.1f} mm long")
    return best


def pieces_of(names: List[str], groups: Dict[str, List[str]]) -> Dict[str, List[str]]:
    board = {asm.GROUND, *groups.get("pcb_parts", [])}
    out: Dict[str, List[str]] = {}
    for n in names:
        out.setdefault(asm.GROUND if n in board else n, []).append(n)
    return {main: sorted(bodies, key=lambda b: b != main) for main, bodies in out.items()}


def kit_parts(gid: str, placed: List[str], s: Script, meshes: Dict[str, paths.Mesh]) -> List[dict]:
    pieces = pieces_of(placed, groups_of(s))
    labels = {}
    for main, bodies in pieces.items():
        v = meshes[main][0]
        x, y, z = v.max(axis=0) - v.min(axis=0)
        labels[main] = label(main, s.colors[main], (float(x), float(y), float(z)))
    cut = {f.name for flats in laser.kits().values() for f in flats}
    out = []
    for n, k in enumerate(kit.kinds(pieces, meshes, labels, s.colors, gid), 1):
        sided = {re.sub(r"_(left|right)(?=_|$)", "", b[0]) for b in k.pieces}
        measured = k.label.startswith("M3 screw")
        out.append({"n": n, "label": k.label, "category": k.category, "color": k.color, "size": [] if measured else [round(v, 1) for v in k.shape.size],
                    "round": k.shape.round, "face": k.shape.face, "pair": any(f"{b}_mirrored" in cut for b in sided), "pieces": k.pieces})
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


def view_doc(v: asm.View, groups: Dict[str, List[str]], where: str) -> dict:
    def named(sels: Tuple[str, ...]) -> List[str]:
        return [b for sel in sels for b in resolve(sel, groups, where)]
    return {"at": [round(c, 3) for c in v.at], "r": v.r, "look": list(v.look), "solid": named(v.solid), "ghost": named(v.ghost), "glow": named(v.glow)}


def rest_at(moves: List[list], step: int) -> np.ndarray:
    return np.array([sum(m[k] for m in moves if m[0] > step) for k in (1, 2, 3)], dtype=float)


def note_doc(n: asm.Note, groups: Dict[str, List[str]], meshes: Dict[str, paths.Mesh], moves: Dict[str, List[list]], step: int, where: str) -> dict:
    if not isinstance(n.on, str):
        return {"text": n.text, "at": [round(c, 3) for c in n.on]}
    body = resolve(n.on, groups, where)[0]
    v = meshes[body][0] + rest_at(moves.get(body, []), step)
    lo, hi = v.min(axis=0), v.max(axis=0)
    return {"text": n.text, "at": [round(float(c), 3) for c in ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2])]}


def shown_at(doc: dict, step: int) -> List[str]:
    def benched(body: str) -> bool:
        return any(m[0] > step and not doc["steps"][m[0]]["onCar"] for m in doc["bodies"][body]["moves"])
    st = doc["steps"][step]
    built = st["parts"] + st["carry"]
    bench = bool(built) and all(benched(b) for b in built)
    return [b for b, v in doc["bodies"].items() if b in st["demo"] or (min((m[0] for m in v["moves"]), default=-1) <= step and benched(b) == bench)]


def first_hit(at: np.ndarray, way: np.ndarray, mesh: paths.Mesh) -> float:
    v, t = mesh
    a, e1, e2 = v[t[:, 0]], v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]
    p = np.cross(way, e2)
    det = (e1 * p).sum(axis=1)
    flat = np.abs(det) < 1e-12
    inv = 1.0 / np.where(flat, 1.0, det)
    q = np.cross(at - a, e1)
    u, w, far = ((at - a) * p).sum(axis=1) * inv, (way * q).sum(axis=1) * inv, (e2 * q).sum(axis=1) * inv
    hit = far[~flat & (u >= 0) & (w >= 0) & (u + w <= 1) & (far > 0)]
    return float(hit.max()) if len(hit) else 0.0


def check_notes(gid: str, doc: dict, meshes: Dict[str, paths.Mesh]) -> None:
    wrong = []
    for i, st in enumerate(doc["steps"]):
        view = st["view"]
        shown = {b: (meshes[b][0] + rest_at(doc["bodies"][b]["moves"], i), meshes[b][1]) for b in (shown_at(doc, i) if st["notes"] else [])}
        for n in st["notes"]:
            at = np.array(n["at"])
            where = f"step {i + 1}: the label '{n['text']}'"
            if not any((at > v.min(axis=0) - NOTE_NEAR).all() and (at < v.max(axis=0) + NOTE_NEAR).all() for v, _ in shown.values()):
                wrong.append(f"{where} points at nothing")
            if not view:
                continue
            centre, look = np.array(view["at"]), np.array(view["look"])
            if (np.abs(at - centre) > view["r"]).any():
                wrong.append(f"{where} is outside the step's view")
            way = centre + look / np.linalg.norm(look) * view["r"] * CAMERA_BACK - at
            solid = [b for b in shown if b not in view["ghost"] and (not view["solid"] or b in view["solid"])]
            hides = [b for b in solid if first_hit(at, way / np.linalg.norm(way), shown[b]) > NOTE_DEEP]
            if hides:
                wrong.append(f"{where} is hidden behind {', '.join(hides)}")
    if wrong:
        raise SystemExit(f"{gid}: labels a builder can't use. Fix the View and Note in asm.py:\n" + "\n".join(f"  {w}" for w in wrong))


def guide_doc(gid: str, g: asm.Guide, s: Script, meshes: Dict[str, paths.Mesh], model: str) -> dict:
    groups = groups_of(s)
    base: List[str] = [b for sel in g.base for b in resolve(sel, groups, f"{gid} base")]
    placed: Dict[str, int] = {}
    steps = []
    moves: Dict[str, List[list]] = {}
    demos: Dict[str, List[list]] = {}
    for i, st in enumerate(g.steps):
        where = f"{gid} step {i + 1}"
        hold = [b for sel in st.hold for b in resolve(sel, groups, where) if not any(b in resolve(p, groups, where) for p in st.parts)]
        stage = {b: k for k, sel in enumerate(st.parts) for b in resolve(sel, groups, where)}
        parts = hold + list(stage)
        carry = [b for sel in st.carry for b in resolve(sel, groups, where)]
        demo = [b for sel in st.demo for b in resolve(sel, groups, where)]
        if not parts and not carry and not demo:
            raise SystemExit(f"{where}: no parts, nothing carried and nothing shown")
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
        for b in demo:
            demos.setdefault(b, []).append([i] + [round(v, 4) for v in st.offset(b, 0)] + [st.demo_out])
        steps.append({"caption": st.caption, "parts": parts, "carry": carry, "onCar": st.on_car, "demo": demo,
                      "view": view_doc(st.view, groups, where) if st.view else None, "extra": list(st.extra)})
    for i, st in enumerate(g.steps):
        steps[i]["notes"] = [note_doc(n, groups, meshes, moves, i, f"{gid} step {i + 1}") for n in st.notes]
    if g.complete:
        missing = sorted(set(s.bodies) - set(placed) - set(base))
        if missing:
            raise SystemExit(f"{gid}: bodies in no step: {missing}")
    bodies = {}
    for b in base + list(placed):
        if b not in meshes:
            raise SystemExit(f"{gid}: '{b}' is missing from {model}")
        bodies[b] = {"color": s.colors[b], "moves": moves.get(b, []), "demos": demos.get(b, [])}
    return {"format": FORMAT, "id": gid, "title": g.title, "kind": g.kind, "model": model, "base": base, "parts": kit_parts(gid, list(placed), s, meshes),
            "bodies": bodies, "steps": steps}


def glue_step(a: str, b: str, bodies: Dict[str, dict], steps: int) -> int:
    def at(body: str, step: int) -> List[float]:
        return [sum(m[k] for m in bodies[body]["moves"] if m[0] > step) for k in (1, 2, 3)]
    first = max(bodies[n]["moves"][0][0] for n in (a, b))
    return next(i for i in range(first, steps) if all(abs(p - q) < 1e-6 for p, q in zip(at(a, i), at(b, i))))


def add_glue(gid: str, pc: paths.PathCheck, s: Script, doc: dict) -> None:
    wood = {b for b, c in s.colors.items() if c in WOOD}
    placed = {b for b, v in doc["bodies"].items() if v["moves"]}
    rigid = {b: g for g, names in groups_of(s).items() for b in names if b in placed}
    spots: List[List[dict]] = [[] for _ in doc["steps"]]
    for j in glue.joints(pc, rigid, wood, asm.GLUED):
        i = glue_step(j.a, j.b, doc["bodies"], len(doc["steps"]))
        body, films = min(((j.a, j.on_a), (j.b, j.on_b)), key=lambda side: glue.buried(pc, *side))
        spots[i].append({"on": body, "to": j.b if body == j.a else j.a, "kind": glue.kind(j, wood), "films": [list(f) for f in films]})
    wrong = []
    for i, (st, here) in enumerate(zip(doc["steps"], spots)):
        says = bool(re.search(r"\bglue", re.sub(r"(no|keep) glue", "", st["caption"].lower())))
        if says and not here:
            wrong.append(f"step {i + 1}: the caption says glue, but no parts in it touch. See asm.GLUED")
        if here and not says:
            wrong.append(f"step {i + 1}: the caption does not say to glue " + ", ".join(f"{g['on']} to {g['to']}" for g in here))
        st["glue"] = here
    if wrong:
        raise SystemExit(f"{gid}: glue spots and captions in asm.py do not match:\n" + "\n".join(f"  {w}" for w in wrong))


def check_paths(gid: str, g: asm.Guide, pc: paths.PathCheck, doc: dict) -> None:
    clashes = paths.check_guide(pc, doc, asm.SNAP_FITS)
    if clashes and g.proven:
        raise SystemExit(f"{gid}: {len(clashes)} parts cannot get to their place. Change the step order or approach in asm.py:\n"
                         + "\n".join(f"  {c.text()}" for c in clashes))
    loose = paths.check_lock(pc, doc, g.lock_pin, asm.P.V05_DOCK_SLIDE) if g.lock_pin else []
    if loose:
        raise SystemExit(f"{gid}: the mount does not lock: " + "; ".join(loose))
    print(f"{gid}: " + (f"{len(clashes)} blocked motions, not proven yet" if clashes else "every part has a clear way in"), flush=True)


def git_rev() -> str:
    r = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    d = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", "cad"], capture_output=True, text=True)
    return r.stdout.strip() + ("+dirty" if d.stdout.strip() else "")


def build_design(name: str, work: str, out: str) -> Tuple[Script, Dict[str, paths.Mesh], str]:
    s = DESIGNS[name]()
    js, sc, glb = os.path.join(work, f"{name}.json"), os.path.join(work, f"{name}.sc"), os.path.join(out, f"{name}.glb")
    s.dump(js)
    scx.run_script(js, save=sc, results=False)
    scx.exec_cmd(sc, "file.export", {"path": glb, "format": "glb", "chord": CHORD})
    meshes = paths.load_meshes(glb)
    kit.burn_etching(glb, [b for b, c in s.colors.items() if c in WOOD], meshes)
    return s, meshes, os.path.basename(glb)


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Export the assembly guides in asm.GUIDES as GLB models and step JSON")
    ap.add_argument("guides", nargs="*", default=list(asm.GUIDES))
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    t0 = time.time()
    os.makedirs(a.out, exist_ok=True)
    work = os.path.join(a.out, "_work")
    os.makedirs(work, exist_ok=True)
    built: Dict[str, Tuple[Script, Dict[str, paths.Mesh], str]] = {}
    index = []
    try:
        for gid in a.guides:
            g = asm.GUIDES[gid]
            if g.design not in built:
                built[g.design] = build_design(g.design, work, a.out)
                print(f"[{time.time() - t0:6.1f}s] built {g.design}", flush=True)
            s, meshes, model = built[g.design]
            doc = guide_doc(gid, g, s, meshes, model)
            pc = paths.PathCheck(paths.load_meshes(os.path.join(a.out, model)))
            check_notes(gid, doc, meshes)
            check_paths(gid, g, pc, doc)
            add_glue(gid, pc, s, doc)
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
