from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import params as P
from flats import Flat, Rect, emit_flat
from sc import Script, frame_xy, frame_xz, frame_yz

T = P.PLY_T
C = P.SLOT_CLR
TAB = P.TAB_LEN
BODY = "#e3c99a"
TRIM = "#cfae78"
BEACON = "#ff8c1a"
STACK = "#3b4046"


def slot(x0: float, y0: float, x1: float, y1: float) -> Rect:
    return (x0 - C / 2, y0 - C / 2, x1 + C / 2, y1 + C / 2)


@dataclass
class Shell:
    name: str
    code: str
    kit: str
    x0: float
    x1: float
    hy: float
    z0: float
    z1: float
    side_z0: Optional[float] = None
    front: bool = True
    rear: bool = True
    roof_ov: float = 1.0
    roof_x: Optional[Tuple[float, float]] = None
    end_tab_y: float = 0.0
    tab: float = TAB
    windows: Dict[str, List[Rect]] = field(default_factory=dict)

    @property
    def sz0(self) -> float:
        return self.z0 if self.side_z0 is None else self.side_z0

    @property
    def wall_top(self) -> float:
        return self.z1 - T

    def side_tabs_x(self) -> Tuple[float, float]:
        a = self.x0 + (T if self.rear else 0.0)
        b = self.x1 - (T if self.front else 0.0)
        return a + 0.25 * (b - a), a + 0.75 * (b - a)

    def end_tabs_y(self) -> Tuple[float, float]:
        y = self.end_tab_y or 0.5 * (self.hy - T)
        if y + self.tab / 2 > self.hy - T:
            raise ValueError(f"{self.name}: end tab at y {y} reaches past the end panel edge {self.hy - T}")
        return -y, y

    def end_xs(self) -> List[Tuple[str, float]]:
        out = []
        if self.front:
            out.append(("front", self.x1 - T))
        if self.rear:
            out.append(("rear", self.x0))
        return out

    def roof_xs(self) -> Tuple[float, float]:
        return self.roof_x if self.roof_x else (self.x0 - self.roof_ov, self.x1 + self.roof_ov)

    def side(self) -> Flat:
        f = Flat(f"{self.name}_side", f"{self.code}-SIDE", qty=2, kit=self.kit)
        f.add_rects.append((self.x0, self.sz0, self.x1, self.wall_top))
        if self.side_z0 is None:
            f.add_rects += [(x - self.tab / 2, self.z0 - T, x + self.tab / 2, self.z0 + 1.0) for x in self.side_tabs_x()]
        f.add_rects += [(x - self.tab / 2, self.wall_top - 1.0, x + self.tab / 2, self.z1) for x in self.side_tabs_x()]
        f.cut_rects += self.windows.get("side", [])
        f.etch_faces = ("near", "far")
        return f

    def end(self, which: str) -> Flat:
        f = Flat(f"{self.name}_{which}", f"{self.code}-{which[0].upper()}", kit=self.kit)
        w = self.hy - T
        f.add_rects.append((-w, self.z0, w, self.wall_top))
        f.add_rects += [(y - self.tab / 2, self.z0 - T, y + self.tab / 2, self.z0 + 1.0) for y in self.end_tabs_y()]
        f.add_rects.append((-self.tab / 2, self.wall_top - 1.0, self.tab / 2, self.z1))
        f.cut_rects += self.windows.get(which, [])
        f.etch_faces = ("far",) if which == "front" else ("near",)
        return f

    def roof(self) -> Flat:
        f = Flat(f"{self.name}_roof", f"{self.code}-ROOF", kit=self.kit)
        rx0, rx1 = self.roof_xs()
        hy = self.hy + self.roof_ov
        f.add_rects.append((rx0, -hy, rx1, hy))
        f.cut_rects += [slot(x - self.tab / 2, sy * self.hy - (T if sy > 0 else 0.0), x + self.tab / 2, sy * self.hy + (T if sy < 0 else 0.0))
                        for x in self.side_tabs_x() for sy in (1, -1)]
        f.cut_rects += [slot(x, -self.tab / 2, x + T, self.tab / 2) for _, x in self.end_xs()]
        f.cut_rects += self.windows.get("roof", [])
        f.etch_faces = ("far",)
        return f

    def base_slots(self) -> List[Rect]:
        out: List[Rect] = []
        if self.side_z0 is None:
            out += [slot(x - self.tab / 2, sy * self.hy - (T if sy > 0 else 0.0), x + self.tab / 2, sy * self.hy + (T if sy < 0 else 0.0))
                    for x in self.side_tabs_x() for sy in (1, -1)]
        out += [slot(x, y - self.tab / 2, x + T, y + self.tab / 2) for _, x in self.end_xs() for y in self.end_tabs_y()]
        return out

    def flats(self) -> Dict[str, Flat]:
        out = {"side": self.side(), "roof": self.roof()}
        for which, _ in self.end_xs():
            out[which] = self.end(which)
        return out

    def emit(self, s: Script, parts: Dict[str, Flat], group: str, color: str = BODY) -> None:
        sd = parts["side"]
        for side, fr in ((1, frame_xz(self.hy - T, T)), (-1, frame_xz(-self.hy, T))):
            emit_flat(s, sd, fr, f"{sd.name}_{'left' if side > 0 else 'right'}", T, color, group, copy=0 if side > 0 else 1)
        for which, x in self.end_xs():
            emit_flat(s, parts[which], frame_yz(x), parts[which].name, T, color, group)
        emit_flat(s, parts["roof"], frame_xy(self.wall_top), parts["roof"].name, T, TRIM, group)


def emit_beacon(s: Script, name: str, x: float, y: float, z: float, group: str) -> None:
    s.cyl_z(name, x, y, P.V05_BODY_PEG_D, z - T, z + 0.01, color=BEACON, group=group)
    s.cyl_z(name, x, y, 7.0, z, z + 2.0, op="join")
    s.cyl_z(name, x, y, 5.6, z + 2.0, z + 6.0, op="join")


def emit_stack(s: Script, name: str, x: float, y: float, z: float, h: float, group: str) -> None:
    s.cyl_z(name, x, y, P.V05_BODY_PEG_D, z - T, z + 0.01, color=STACK, group=group)
    s.cyl_z(name, x, y, 5.0, z, z + h, op="join")
    s.cyl_z(name, x, y, 6.2, z + h - 2.0, z + h, op="join")
    s.cyl_z(name, x, y, 3.2, z + h - 6.0, z + h + 0.1, op="cut")
