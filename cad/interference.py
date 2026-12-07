import re
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional, Sequence, Tuple

import cadquery as cq

from geom import Body

VOL_TOL = 0.01


@dataclass
class Hit:
    a: str
    b: str
    volume: float


@dataclass
class Gap:
    a: str
    b: str
    distance: float


def _bb(s: cq.Shape, grow: float = 0.0):
    b = s.BoundingBox()
    return (b.xmin - grow, b.ymin - grow, b.zmin - grow, b.xmax + grow, b.ymax + grow, b.zmax + grow)


def _overlap(a, b) -> bool:
    return all(a[i] <= b[i + 3] and b[i] <= a[i + 3] for i in range(3))


DESIGNED = {
    frozenset({"pinion10_left", "n20_left"}): "pinion D-bore on the N20 shaft",
    frozenset({"pinion10_right", "n20_right"}): "pinion D-bore on the N20 shaft",
    frozenset({"belt_left", "bearing623_left"}): "tensioner bearing preloads the belt (belt drawn undeflected)",
    frozenset({"belt_right", "bearing623_right"}): "tensioner bearing preloads the belt (belt drawn undeflected)",
}


def designed_contact(a: str, b: str) -> bool:
    pair = {a, b}
    if frozenset(pair) in DESIGNED:
        return True
    for n in pair:
        m = re.match(r"axle_(rear|front)_(left|right)$", n)
        if m:
            pos, side = m.groups()
            other = (pair - {n}).pop()
            allowed = {f"pulley_{pos}_{side}", f"wheel_hub_{pos}_{side}", f"wheel_{pos}_{side}"}
            if pos == "rear":
                allowed.add(f"gear20_{side}")
            if other in allowed:
                return True
    return False


def collisions(bodies: Sequence[Body], pairs: Optional[Iterable[Tuple[int, int]]] = None,
               skip: Callable[[str, str], bool] = designed_contact) -> List[Hit]:
    bbs = [_bb(b.shape, 0.01) for b in bodies]
    if pairs is None:
        pairs = [(i, j) for i in range(len(bodies)) for j in range(i + 1, len(bodies))]
    hits = []
    for i, j in pairs:
        a, b = bodies[i], bodies[j]
        if skip(a.name, b.name) or not _overlap(bbs[i], bbs[j]):
            continue
        v = a.shape.intersect(b.shape).Volume()
        if v > VOL_TOL:
            hits.append(Hit(a.name, b.name, v))
    return hits


def min_gaps(moving: Sequence[Body], fixed: Sequence[Body], reach: float = 6.0) -> List[Gap]:
    out = []
    fb = [_bb(f.shape, reach) for f in fixed]
    for m in moving:
        mb = _bb(m.shape, 0.0)
        for f, b in zip(fixed, fb):
            if not _overlap(mb, b):
                continue
            d = m.shape.distance(f.shape)
            out.append(Gap(m.name, f.name, d))
    out.sort(key=lambda g: g.distance)
    return out
