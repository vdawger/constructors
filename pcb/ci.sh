#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-../.venv/bin/python}"
export KICAD_CLI="${KICAD_CLI:-$(command -v kicad-cli || echo /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli)}"
OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT
"$PY" -m pyflakes audit.py board.py gen.py jlcpcb.py kigen.py drawings.py placement.py route.py netclasses.py check_netlist.py nora_lib.py remote_lib.py sexpr.py
python3 gen.py vehicle remote
for b in vehicle remote; do
  "$KICAD_CLI" sch erc --severity-all --exit-code-violations -o "$OUT/$b.rpt" "$b/$b.kicad_sch" 2>/dev/null \
    || { cat "$OUT/$b.rpt"; echo "ERC failed for $b"; exit 1; }
  echo "$b: ERC $(grep -o 'ERC messages: .*' "$OUT/$b.rpt")"
done
python3 check_netlist.py || { echo "Drawing and netlist disagree: fix the wires in drawings.py or the pin map in gen.py"; exit 1; }
python3 audit.py
python3 jlcpcb.py --check
git diff --exit-code -- vehicle remote lib \
  || { echo "Committed KiCad files differ from pcb/gen.py output: commit the regenerated files, and change the generator rather than the files"; exit 1; }
