import math
import os
from typing import List

import addons
import combo
import fork
import params as P
import skate
from flats import Flat, emit_flat
from nest import frame_for, nest
from sc import Script

K = P.KERF / 2
TOP = {"target": [0, 0, 0], "yaw": 0.0, "pitch": math.pi / 2, "distance": 800.0, "fov": 0.0}


def kits():
    return {"skateboard": skate.flats(), "loader": addons.loader_flats(), "dump": addons.dump_flats(), "combo": combo.flats(), "forklift": fork.flats(),
            "wood_wheels": skate.wood_wheel_flats()}


def print_script(flats: List[Flat], outdir: str) -> Script:
    s = Script()
    for f in flats:
        s.cmd("file.new", name=f.name)
        emit_flat(s, f, {"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, f.name, P.PLY_T, "#2f7fc1", None, k=0.0)
        s.cmd("file.export", path=os.path.join(outdir, f"{f.name}_x{f.qty}.stl"), bodies=[f.name], chord=0.02)
    return s


def part_script(kit: str, flats: List[Flat], outdir: str) -> Script:
    s = Script()
    for f in flats:
        s.cmd("file.new", name=f.name)
        x0, y0, _, _ = f.bbox(K)
        fr = {"origin": [round(-x0 + 2.0, 6), round(-y0 + 2.0, 6), 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}
        emit_flat(s, f, fr, f.name, P.PLY_T, "#e3c99a", None, k=K)
        s.cmd("file.export_view_dxf", camera=TOP, hidden="omit", curves="arcs", zero="origin", tolerance=0.01,
              path=os.path.join(outdir, f"{f.name}_x{f.qty}.dxf"))
    return s


def sheet_script(kit: str, flats: List[Flat], outdir: str, save_dir: str):
    sheets = nest(flats, K)
    scripts = []
    for i, placed in enumerate(sheets, 1):
        s = Script()
        s.cmd("file.new", name=f"{kit}_sheet{i}")
        for pl in placed:
            emit_flat(s, pl.flat, frame_for(pl, K), f"{pl.flat.name}_{pl.copy + 1}", P.PLY_T, "#d9b77e", None, k=K)
        s.cmd("file.export_view_dxf", camera=TOP, hidden="omit", curves="arcs", zero="origin", tolerance=0.01,
              path=os.path.join(outdir, f"{kit}_sheet{i}.dxf"))
        s.box("sheet_blank", 0, 0, -1.2, P.LASER_BED, P.LASER_BED, -0.2, color="#f4efe4")
        s.finish()
        s.cmd("file.save", path=os.path.join(save_dir, f"{kit}_sheet{i}.sc"))
        scripts.append((f"{kit}_sheet{i}", s, placed))
    return scripts
