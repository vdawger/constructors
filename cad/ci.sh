#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-../.venv/bin/python}"
"$PY" -m pyflakes ./*.py
"$PY" build.py "$@"
git -C .. status --short -- laser cad/reports cad/stl cad/renders
