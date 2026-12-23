"""Check a routed board and write its JLCPCB order files: Gerbers and drill in one zip, BOM and placement as CSV.
usage: jlcpcb.py [vehicle] [remote] [--check]    --check stops after the design-rule check and writes nothing"""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from typing import Any, Dict, List

import gen
from kigen import KICAD_CLI

OUT = os.path.join(gen.HERE, "jlcpcb")
LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
TURN = {"SOT-23": 180.0, "HTSSOP": 270.0, "CP_Elec": 180.0}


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
    rows = {r["Ref"]: (float(r["PosX"]), float(r["PosY"]), float(r["Rot"]) % 360) for r in csv.DictReader(open(pos))}
    sign = 1.0 if d["y_up"] else -1.0
    bad = []
    for p in d["parts"]:
        if not p.in_bom or p.side == "B":
            continue
        want = (gen.ORIGIN[0] + p.pos[0], -gen.ORIGIN[1] + sign * p.pos[1], p.fp_rot % 360)
        got = rows.get(p.ref)
        if got is None or max(abs(a - b) for a, b in zip(want, got)) > 0.01:
            bad.append(f"{p.ref}: gen.py says {want}, the board says {got}")
    return bad


def order_files(d: Dict[str, Any], board: str, tmp: str) -> None:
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
    pos = os.path.join(tmp, "pos.csv")
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp", "-o", pos, board)
    names = {p.ref for p in fitted}
    with open(os.path.join(OUT, f"{name}_cpl.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        placed = [r for r in csv.DictReader(open(pos)) if r["Ref"] in names]
        for r in placed:
            turn = next((t for k, t in TURN.items() if r["Package"].startswith(k)), 0.0)
            w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", "Top" if r["Side"] == "top" else "Bottom", f"{(float(r['Rot']) + turn) % 360:g}"])
    if {r["Ref"] for r in placed} != names:
        raise SystemExit(f"{name}: BOM and placement list different parts: {sorted(names ^ {r['Ref'] for r in placed})}")
    print(f"{name}: {len(fitted)} parts, {len(rows)} BOM lines, files in {OUT}")


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")] or list(gen.BOARDS)
    for name in args:
        board = os.path.join(gen.HERE, name, name + ".kicad_pcb")
        d = gen.BOARDS[name]()
        tmp = tempfile.mkdtemp()
        try:
            bad = problems(board, tmp) + moved(d, tmp, board)
            if bad:
                raise SystemExit(f"{name}: not ready to order\n  " + "\n  ".join(bad))
            print(f"{name}: design rules, connections, netlist and part positions all pass")
            if "--check" not in sys.argv:
                order_files(d, board, tmp)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
