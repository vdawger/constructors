"""Check a routed board and write its JLCPCB order files: Gerbers and drill in one zip, BOM and placement as CSV.
The placement file is named _cpl_UNCHECKED.csv until every one-way part was seen the right way round in JLCPCB's preview.
usage: jlcpcb.py [vehicle] [remote] [--check]    --check stops after the design-rule check and writes nothing"""
import csv
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from typing import Any, Dict, List, NamedTuple, Tuple

import audit
import gen
from kigen import KICAD_CLI
from sexpr import find, find1, parse

OUT = os.path.join(gen.HERE, "jlcpcb")
PAD_SLACK = 0.4
LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"


def cli(*args: str) -> None:
    subprocess.run([KICAD_CLI, *args], check=True, capture_output=True)


def problems(board: str, tmp: str) -> List[str]:
    report = os.path.join(tmp, "drc.json")
    cli("pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "-o", report, board)
    found: Dict[str, Any] = json.load(open(report))
    return [f"{v['type']}: {v['description']} | " + " <> ".join(i["description"] for i in v["items"])
            for kind in ("violations", "unconnected_items", "schematic_parity") for v in found[kind]]


def moved(d: Dict[str, Any], tmp: str, board: str) -> List[str]:
    """Parts whose place on the routed board differs from gen.py."""
    pos = os.path.join(tmp, "all.csv")
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", pos, board)
    rows = {r["Ref"]: (float(r["PosX"]), float(r["PosY"]), float(r["Rot"]) % 360, r["Side"]) for r in csv.DictReader(open(pos))}
    sign = 1.0 if d["y_up"] else -1.0
    bad = []
    for p in d["parts"]:
        if not p.in_bom:
            continue
        back = p.side == "B"
        want = (gen.ORIGIN[0] + p.pos[0], -gen.ORIGIN[1] + sign * p.pos[1], (180 - p.fp_rot if back else p.fp_rot) % 360, "bottom" if back else "top")
        got = rows.get(p.ref)
        if got is None or got[3] != want[3] or max(abs(a - b) for a, b in zip(want[:3], got[:3])) > 0.01:
            bad.append(f"{p.ref}: gen.py says {want}, the board says {got}")
    return bad


class Place(NamedTuple):
    """One line of JLCPCB's placement file: where its own drawing goes. Bottom parts turn as seen from below."""
    x: float
    y: float
    side: str
    turn: float


def turned(p: Tuple[float, float], degrees: float) -> Tuple[float, float]:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return p[0] * c + p[1] * s, -p[0] * s + p[1] * c


def placements(d: Dict[str, Any], board: str, tmp: str) -> Dict[str, Place]:
    pos = os.path.join(tmp, "pos.csv")
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp", "-o", pos, board)
    mpn = {p.ref: p.mpn for p in d["parts"] if p.in_bom and not p.dnp}
    out = {}
    for r in csv.DictReader(open(pos)):
        if r["Ref"] not in mpn:
            continue
        review, angle, back = audit.REVIEWS[mpn[r["Ref"]]], float(r["Rot"]), r["Side"] == "bottom"
        ox, oy = review.jlc_origin
        dx, dy = turned((ox, -oy if back else oy), angle)
        seen = 180 - angle if back else angle
        out[r["Ref"]] = Place(float(r["PosX"]) + dx, float(r["PosY"]) - dy, "Bottom" if back else "Top", (seen + (review.turn or 0.0)) % 360)
    return out


def misplaced(d: Dict[str, Any], board: str, places: Dict[str, Place]) -> List[str]:
    """Put JLCPCB's drawing of each part where the placement file says and compare its pads with the pads on the board."""
    pads: Dict[Tuple[str, str], List[Tuple[float, float]]] = {}
    for fp in find(parse(open(board).read()), "footprint"):
        ref = next(p[2] for p in find(fp, "property") if p[1] == "Reference")
        fx, fy, *fa = (float(v) for v in find1(fp, "at")[1:])
        for pad in find(fp, "pad"):
            x, y = turned((float(find1(pad, "at")[1]), float(find1(pad, "at")[2])), fa[0] if fa else 0.0)
            pads.setdefault((ref, str(pad[1])), []).append((fx + x, fy + y))
    mpn = {p.ref: p.mpn for p in d["parts"]}
    bad = []
    for ref, place in places.items():
        for num, spot in audit.REVIEWS[mpn[ref]].jlc_pads.items():
            x, y = turned(spot, place.turn)
            at = (place.x + (-x if place.side == "Bottom" else x), -place.y + y)
            off = min(math.dist(at, q) for q in pads[(ref, num)])
            if off > PAD_SLACK:
                bad.append(f"{ref} pad {num}: JLCPCB would put it {off:.2f} mm from its pad; correct turn or jlc_origin for {mpn[ref]} in components/audit.csv")
    return bad


def order_files(d: Dict[str, Any], board: str, tmp: str, places: Dict[str, Place]) -> None:
    name = d["name"]
    os.makedirs(OUT, exist_ok=True)
    plots = os.path.join(tmp, "gerbers")
    os.makedirs(plots)
    cli("pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask", "--no-protel-ext", "-o", plots + "/", board)
    cli("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "-o", plots + "/", board)
    with zipfile.ZipFile(os.path.join(OUT, f"{name}_gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(plots)):
            z.write(os.path.join(plots, f), f)
    fitted = [p for p in d["parts"] if p.in_bom and not p.dnp]
    rows: Dict[Any, List[Any]] = {}
    for p in fitted:
        rows.setdefault((p.fp.split(":")[1], p.lcsc, p.mpn.split(" (")[0]), []).append(p)
    with open(os.path.join(OUT, f"{name}_bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #", "MPN"])
        for (fp, lcsc, mpn), parts in rows.items():
            w.writerow([parts[0].value if len({p.value for p in parts}) == 1 else mpn, ",".join(p.ref for p in parts), fp, lcsc, mpn])
    one_way = {p.ref: audit.REVIEWS[p.mpn] for p in fitted if p.kind in audit.ONE_WAY}
    unseen = {ref: r for ref, r in one_way.items() if not r.turn_seen}
    for old in ("cpl", "cpl_UNCHECKED"):
        if os.path.exists(os.path.join(OUT, f"{name}_{old}.csv")):
            os.remove(os.path.join(OUT, f"{name}_{old}.csv"))
    cpl = f"{name}_cpl{'_UNCHECKED' if unseen else ''}.csv"
    names = {p.ref for p in fitted}
    with open(os.path.join(OUT, cpl), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref, q in places.items():
            w.writerow([ref, f"{q.x:.6f}mm", f"{q.y:.6f}mm", q.side, f"{q.turn:g}"])
    if set(places) != names:
        raise SystemExit(f"{name}: BOM and placement list different parts: {sorted(names ^ set(places))}")
    print(f"{name}: {len(fitted)} parts, {len(rows)} BOM lines, files in {OUT}")
    if unseen:
        print(f"  {cpl}: upload it to JLCPCB, check these in the preview, then put the date in turn_seen in components/audit.csv and run this again before paying")
    for r in {r.lcsc: r for r in unseen.values()}.values():
        print(f"    {','.join(ref for ref, x in unseen.items() if x.lcsc == r.lcsc)} ({r.lcsc}, turned {r.turn:g}): {r.look_for}. {r.turn_evidence}")


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")] or list(gen.BOARDS)
    for name in args:
        board = os.path.join(gen.HERE, name, name + ".kicad_pcb")
        d = gen.BOARDS[name]()
        tmp = tempfile.mkdtemp()
        try:
            bad = audit.problems(d) + problems(board, tmp) + moved(d, tmp, board)
            places = {} if bad else placements(d, board, tmp)
            bad += misplaced(d, board, places)
            if bad:
                raise SystemExit(f"{name}: not ready to order\n  " + "\n  ".join(bad))
            print(f"{name}: design rules, connections, netlist and part positions on both sides all pass")
            if "--check" not in sys.argv:
                order_files(d, board, tmp, places)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
