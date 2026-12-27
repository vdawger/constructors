import re
from typing import Dict, List, NamedTuple, Sequence, Set, Tuple

import numpy as np

from paths import ORIGIN, PITCH, SPAN, PathCheck, solid_spans

GAP = 0.16
INSET = 0.05
CELL = 5
FILLED = 0.5
LEAST = 2.0
SPREAD = 2.0 * ORIGIN


class Film(NamedTuple):
    axis: int
    sign: int
    at: float
    u0: float
    w0: float
    u1: float
    w1: float

    def area(self) -> float:
        return (self.u1 - self.u0) * (self.w1 - self.w0)


class Joint(NamedTuple):
    a: str
    b: str
    on_a: List[Film]
    on_b: List[Film]


def _faces(pc: PathCheck, name: str, axis: int, sign: float) -> Tuple[np.ndarray, np.ndarray]:
    key, near, far = solid_spans(pc.rays_of(name, axis), sign)
    return key * SPREAD + near, key * SPREAD + far


def _films(key: np.ndarray, depth: np.ndarray, axis: int, sign: int) -> List[Film]:
    step = PITCH * CELL
    u, w = key // SPAN // CELL, key % SPAN // CELL
    level = np.round(depth / PITCH).astype(np.int64)
    out: List[Film] = []
    for lv in np.unique(level):
        here = level == lv
        cells, count = np.unique(np.c_[u[here], w[here]], axis=0, return_counts=True)
        full = {(int(a), int(b)) for (a, b), n in zip(cells, count) if n >= FILLED * CELL * CELL}
        for a0, b0 in sorted(full):
            if (a0, b0) not in full:
                continue
            b1 = b0
            while (a0, b1 + 1) in full:
                b1 += 1
            a1 = a0
            while all((a1 + 1, b) in full for b in range(b0, b1 + 1)):
                a1 += 1
            full -= {(a, b) for a in range(a0, a1 + 1) for b in range(b0, b1 + 1)}
            out.append(Film(axis, sign, round(float(lv * PITCH), 2), round(a0 * step - ORIGIN, 2), round(b0 * step - ORIGIN, 2),
                            round((a1 + 1) * step - ORIGIN, 2), round((b1 + 1) * step - ORIGIN, 2)))
    return out


def touching(pc: PathCheck, a: str, b: str) -> Tuple[List[Film], List[Film]]:
    (alo, ahi), (blo, bhi) = pc.box[a], pc.box[b]
    if (alo > bhi + GAP).any() or (blo > ahi + GAP).any():
        return [], []
    on_a: List[Film] = []
    on_b: List[Film] = []
    for axis in range(3):
        for sign in (1, -1):
            _, leave = _faces(pc, a, axis, sign)
            enter, _ = _faces(pc, b, axis, sign)
            if not len(leave) or not len(enter):
                continue
            leave, enter = np.sort(leave), np.sort(enter)
            i = np.minimum(np.searchsorted(enter, leave - INSET), len(enter) - 1)
            hit = (enter[i] >= leave - INSET) & (enter[i] - leave <= GAP)
            key = np.floor((leave[hit] + ORIGIN) / SPREAD).astype(np.int64)
            on_a += _films(key, (leave[hit] - key * SPREAD) * sign, axis, sign)
            on_b += _films(key, (enter[i][hit] - key * SPREAD) * sign, axis, -sign)
    return on_a, on_b


def joints(pc: PathCheck, rigid: Dict[str, str], wood: Set[str], extra: Sequence[Tuple[str, str]]) -> List[Joint]:
    names = sorted(rigid)
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            both = a in wood and b in wood and rigid[a] == rigid[b]
            if not both and not any((re.search(x, a) and re.search(y, b)) or (re.search(x, b) and re.search(y, a)) for x, y in extra):
                continue
            on_a, on_b = touching(pc, a, b)
            if sum(f.area() for f in on_a) >= LEAST:
                out.append(Joint(a, b, on_a, on_b))
    return out


def buried(pc: PathCheck, name: str, films: Sequence[Film]) -> float:
    hidden = total = 0.0
    for f in films:
        u, w = [k for k in range(3) if k != f.axis]
        mid = {u: (f.u0 + f.u1) / 2, w: (f.w0 + f.w1) / 2}
        ku, kw = (int(round((mid[k] + ORIGIN) / PITCH)) for k in (u, w))
        key, near, _ = solid_spans(pc.rays_of(name, f.axis), f.sign)
        ahead = near[key == ku * SPAN + kw]
        total += f.area()
        if (ahead > f.at * f.sign + 2 * GAP).any():
            hidden += f.area()
    return hidden / total if total else 1.0


def kind(j: Joint, wood: Set[str]) -> str:
    return "wood" if j.a in wood and j.b in wood else "epoxy"
