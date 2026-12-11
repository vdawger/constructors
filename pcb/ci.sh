#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-../.venv/bin/python}"
KICAD_CLI="${KICAD_CLI:-$(command -v kicad-cli || echo /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli)}"
OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT
"$PY" -m pyflakes gen.py kigen.py nora_lib.py raytac_lib.py sexpr.py
python3 gen.py vehicle remote
for b in vehicle remote; do
  rm -f "$b/${b}_BOM_JLC.csv"
  "$KICAD_CLI" sch erc --severity-all --exit-code-violations -o "$OUT/$b.rpt" "$b/$b.kicad_sch" 2>/dev/null \
    || { cat "$OUT/$b.rpt"; echo "ERC failed for $b"; exit 1; }
  echo "$b: ERC $(grep -o 'ERC messages: .*' "$OUT/$b.rpt")"
done
git diff --exit-code -- vehicle remote lib \
  || { echo "Committed KiCad files differ from pcb/gen.py output: commit the regenerated files, and change the generator rather than the files"; exit 1; }
