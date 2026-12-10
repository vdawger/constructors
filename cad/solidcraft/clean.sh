#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
rm -rf build designs scripts renders reports stl laser
rm -f ../../video/constructors_v05_*.mp4 ../../video/constructors_playground_*.mp4
