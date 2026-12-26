import json
import math
from typing import Dict, List, Optional, Sequence, Tuple

import g2

Vec = Tuple[float, float, float]
PRINTED = "#1f1f22"


def r6(v: float) -> float:
    return round(float(v), 6)


def frame_xy(z0: float) -> Dict[str, list]:
    return {"origin": [0, 0, r6(z0)], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}


def frame_xz(y0: float, t: float) -> Dict[str, list]:
    return {"origin": [0, r6(y0 + t), 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}


def frame_yz(x0: float) -> Dict[str, list]:
    return {"origin": [r6(x0), 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}


def frame_custom(origin: Vec, xd: Vec, yd: Vec) -> Dict[str, list]:
    return {"origin": [r6(v) for v in origin], "x_dir": [r6(v) for v in xd], "y_dir": [r6(v) for v in yd]}


class Script:
    def __init__(self):
        self.cmds: List[dict] = []
        self.n = 0
        self.bodies: List[str] = []
        self.colors: Dict[str, str] = {}
        self.groups: Dict[str, List[str]] = {}
        self.z_lift = 0.0

    def cmd(self, command: str, **params) -> None:
        if command == "joint.create" and self.z_lift:
            for end in ("a", "b"):
                if "point" in params.get(end, {}):
                    x, y, z = params[end]["point"]
                    params[end] = dict(params[end], point=[x, y, r6(z + self.z_lift)])
        self.cmds.append({"command": command, "params": params})

    def lift(self, dz: float) -> None:
        if self.z_lift:
            raise ValueError("the model is already lifted")
        self.move(list(self.bodies), [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, dz])
        self.z_lift = dz

    def uid(self, base: str) -> str:
        self.n += 1
        return f"{base}_{self.n}"

    def _register(self, body: str, color: str, group: Optional[str]) -> None:
        if body not in self.bodies:
            self.bodies.append(body)
        self.colors[body] = color
        if group:
            self.groups.setdefault(group, [])
            if body not in self.groups[group]:
                self.groups[group].append(body)

    def sketch_loops(self, frame, loops: Sequence[Sequence[g2.Pt]], circles: Sequence[Tuple[float, float, float]] = (), name: Optional[str] = None) -> str:
        nm = name or self.uid("S")
        self.cmd("sketch.create", plane=frame, name=nm)
        for lp in loops:
            self.cmd("sketch.line", points=[[r6(x), r6(y)] for x, y in lp], closed=True)
        for x, y, d in circles:
            self.cmd("sketch.circle.center", center=[r6(x), r6(y)], radius=r6(d / 2))
        self.cmd("sketch.finish")
        return nm

    def extrude(self, sketch: str, distance: float, op: str, body: Optional[str] = None, targets: Optional[List[str]] = None,
                through_all: bool = False, direction: Optional[str] = None) -> None:
        p = {"sketch": sketch, "distance": r6(distance), "operation": op, "name": self.uid("F")}
        if body and op == "new":
            p["body_name"] = body
        if targets:
            p["targets"] = targets
        if through_all:
            p["through_all"] = True
        if direction:
            p["direction"] = direction
        self.cmds.append({"command": "solid.extrude", "params": p})

    def prism(self, body: str, frame, loops, circles=(), t: float = 3.0, color: str = "#e3c99a", group: Optional[str] = None) -> None:
        s = self.sketch_loops(frame, loops, circles)
        self.extrude(s, t, "new", body=body)
        self._register(body, color, group)

    def join_prism(self, body: str, frame, loops, t: float, circles=()) -> None:
        s = self.sketch_loops(frame, loops, circles)
        self.extrude(s, t, "join", targets=[body])

    def cut_prism(self, body: str, frame, loops, circles=(), t: Optional[float] = None) -> None:
        if not loops and not circles:
            return
        s = self.sketch_loops(frame, loops, circles)
        if t is None:
            self.extrude(s, 1.0, "cut", targets=[body], through_all=True, direction="symmetric")
        else:
            self.extrude(s, t, "cut", targets=[body])

    def box(self, body: str, x0, y0, z0, x1, y1, z1, op: str = "new", color: str = PRINTED, group: Optional[str] = None) -> None:
        a = (min(x0, x1), min(y0, y1), min(z0, z1))
        b = (max(x0, x1), max(y0, y1), max(z0, z1))
        p = {"length": r6(b[0] - a[0]), "width": r6(b[1] - a[1]), "height": r6(b[2] - a[2]), "corner": [r6(v) for v in a], "operation": op}
        if op == "new":
            p["body_name"] = body
            self._register(body, color, group)
        else:
            p["targets"] = [body]
        self.cmds.append({"command": "solid.box", "params": p})

    def cyl(self, body: str, base: Vec, axis: Vec, d: float, h: float, op: str = "new", color: str = PRINTED, group: Optional[str] = None) -> None:
        p = {"radius": r6(d / 2), "height": r6(h), "base": [r6(v) for v in base], "axis": [r6(v) for v in axis], "operation": op}
        if op == "new":
            p["body_name"] = body
            self._register(body, color, group)
        else:
            p["targets"] = [body]
        self.cmds.append({"command": "solid.cylinder", "params": p})

    def cyl_y(self, body, x, z, d, y0, y1, op="new", color=PRINTED, group=None):
        a, b = min(y0, y1), max(y0, y1)
        self.cyl(body, (x, a, z), (0, 1, 0), d, b - a, op, color, group)

    def cone_y(self, body, x, z, d0, d1, y0, y1, op="new", color=PRINTED, group=None):
        self.cyl(body, (x, y0, z), (0, 1 if y1 > y0 else -1, 0), d0, abs(y1 - y0), op, color, group)
        self.cmds[-1]["command"] = "solid.cone"
        self.cmds[-1]["params"]["top_radius"] = r6(d1 / 2)

    def cyl_x(self, body, y, z, d, x0, x1, op="new", color=PRINTED, group=None):
        a, b = min(x0, x1), max(x0, x1)
        self.cyl(body, (a, y, z), (1, 0, 0), d, b - a, op, color, group)

    def cyl_z(self, body, x, y, d, z0, z1, op="new", color=PRINTED, group=None):
        a, b = min(z0, z1), max(z0, z1)
        self.cyl(body, (x, y, a), (0, 0, 1), d, b - a, op, color, group)

    def cone_z(self, body, x, y, d0, d1, z0, z1, op="new", color=PRINTED, group=None):
        self.cyl(body, (x, y, z0), (0, 0, 1), d0, z1 - z0, op, color, group)
        self.cmds[-1]["command"] = "solid.cone"
        self.cmds[-1]["params"]["top_radius"] = r6(d1 / 2)

    def move(self, bodies: List[str], matrix: List[float]) -> None:
        self.cmd("solid.move", bodies=bodies, matrix=[r6(v) for v in matrix])

    def rot_xz_matrix(self, cx: float, cz: float, deg: float, dx: float = 0.0, dz: float = 0.0) -> List[float]:
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        tx = cx - c * cx + s * cz + dx
        tz = cz - s * cx - c * cz + dz
        return [c, 0, -s, tx, 0, 1, 0, 0, s, 0, c, tz]

    def finish(self, bodies: Optional[List[str]] = None) -> None:
        by_color: Dict[str, List[str]] = {}
        for b in self.bodies if bodies is None else bodies:
            by_color.setdefault(self.colors[b], []).append(b)
        for color, bodies in by_color.items():
            self.cmd("appearance.assign", bodies=bodies, color=color)

    def dump(self, path: str) -> None:
        with open(path, "w") as fh:
            json.dump({"commands": self.cmds}, fh, indent=0)
