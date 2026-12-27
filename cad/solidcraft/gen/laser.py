import math
import os
from typing import Dict, List

import addons
import combo
import dump
import etch
import fork
import grab
import params as P
import playground
import remote
import skate
from flats import Flat, emit_etch, emit_flat
from nest import Placed, frame_for, nest
from sc import Script

K = P.KERF / 2
TOP = {"target": [0, 0, 0], "yaw": 0.0, "pitch": math.pi / 2, "distance": 800.0, "fov": 0.0}


def kits() -> Dict[str, List[Flat]]:
    raw = {"skateboard": skate.flats(), "loader": addons.loader_flats(), "dump": dump.flats(), "combo": combo.flats(), "forklift": fork.flats(), "grabber": grab.flats(),
           "wood_wheels": skate.wood_wheel_flats(), "remote": remote.flats(), "playground": playground.kit()}
    return {k: [p for f in fl for p in f.laser_parts()] for k, fl in raw.items()}


def part_frame(f: Flat):
    x0, y0, _, _ = f.bbox(K)
    return {"origin": [round(-x0 + 2.0, 6), round(-y0 + 2.0, 6), 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}


def etch_world(f: Flat, frame) -> List[List[etch.Pt]]:
    if not (f.etch or f.etch_text):
        return []
    o, x, y = frame["origin"], frame["x_dir"], frame["y_dir"]
    return [[(o[0] + u * x[0] + v * y[0], o[1] + u * x[1] + v * y[1]) for u, v in lp] for lp in etch.loops(f.etch_geom("far"))]


def sheet_engrave(placed: List[Placed]) -> List[List[etch.Pt]]:
    return [lp for pl in placed for lp in etch_world(pl.flat, frame_for(pl, K))]


def print_script(flats: List[Flat], outdir: str) -> Script:
    s = Script()
    for f in flats:
        s.cmd("file.new", name=f.name)
        emit_flat(s, f, {"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, f.name, P.PLY_T, "#2f7fc1", None, k=0.0, copy=0)
        s.cmd("file.export", path=os.path.join(outdir, f"{f.name}_x{f.qty}.stl"), bodies=[f.name], chord=0.02)
    return s


def part_script(kit: str, flats: List[Flat], outdir: str) -> Script:
    s = Script()
    for f in flats:
        s.cmd("file.new", name=f.name)
        emit_flat(s, f, part_frame(f), f.name, P.PLY_T, "#e3c99a", None, k=K, with_etch=False)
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
            emit_flat(s, pl.flat, frame_for(pl, K), f"{pl.flat.name}_{pl.copy + 1}", P.PLY_T, "#d9b77e", None, k=K, with_etch=False)
        s.cmd("file.export_view_dxf", camera=TOP, hidden="omit", curves="arcs", zero="origin", tolerance=0.01,
              path=os.path.join(outdir, f"{kit}_sheet{i}.dxf"))
        for pl in placed:
            emit_etch(s, pl.flat, frame_for(pl, K), f"{pl.flat.name}_{pl.copy + 1}", P.PLY_T, pl.copy)
        s.box("sheet_blank", 0, 0, -1.2, P.LASER_BED, P.LASER_BED, -0.2, color="#f4efe4")
        s.finish()
        s.cmd("file.save", path=os.path.join(save_dir, f"{kit}_sheet{i}.sc"))
        scripts.append((f"{kit}_sheet{i}", s, placed))
    return scripts
