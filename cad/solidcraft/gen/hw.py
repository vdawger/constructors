from collections import Counter
from typing import Callable, Dict, Tuple

import g2
import params as P
from sc import Script
from shapely.geometry import Polygon

HEAD_H = 1.8
LENGTHS = (6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100)

USED: Counter = Counter()


def lead_gear_x(s: Script, body: str, teeth: int, at: Tuple[float, float], turn: float, lead_x: float, back_x: float, color: str, group: str) -> None:
    outline = Polygon([g2.rot(q, (0.0, 0.0), turn) for q in g2.involute_gear(P.G_MOD, teeth, 0.0)])
    way = 1 if back_x > lead_x else -1
    layer, depth = P.V05_GEAR_LEAD
    n = round(depth / layer)
    full = lead_x + way * depth

    def prism(op: Callable[..., None], shape: Polygon, a: float, b: float, **look: str) -> None:
        loop = [(y + at[0], z + at[1]) for y, z in g2.simplify(list(shape.exterior.coords)[:-1], 1e-4)]
        op(body, {"origin": [min(a, b), 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, [loop], t=abs(b - a), **look)

    prism(s.prism, outline, full, back_x, color=color, group=group)
    for k in range(n):
        prism(s.join_prism, outline.buffer(-layer * (k + 1), join_style=2), full - way * layer * (k + 1), full - way * (layer * k - 0.01))


def reset() -> None:
    USED.clear()


def table() -> Dict[str, int]:
    return dict(sorted(USED.items()))
