#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-../../.venv/bin/python}"
"$PY" -m pyflakes build.py guide_export.py gen/*.py
"$PY" build.py "$@"
