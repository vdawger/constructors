from dataclasses import dataclass
from typing import List, Sequence

import params as P
from flats import Flat


@dataclass
class Placed:
    flat: Flat
    copy: int
    rot: int
    dx: float
    dy: float


class MaxRects:
    def __init__(self, w: float, h: float):
        self.free = [(0.0, 0.0, w, h)]

    def insert(self, w: float, h: float):
        best = None
        for fx, fy, fw, fh in self.free:
            if w <= fw + 1e-9 and h <= fh + 1e-9:
                score = (min(fw - w, fh - h), fy, fx)
                if best is None or score < best[0]:
                    best = (score, fx, fy)
        if best is None:
            return None
        _, x, y = best
        out = []
        for fx, fy, fw, fh in self.free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                out.append((fx, fy, fw, fh))
                continue
            if x > fx:
                out.append((fx, fy, x - fx, fh))
            if x + w < fx + fw:
                out.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy:
                out.append((fx, fy, fw, y - fy))
            if y + h < fy + fh:
                out.append((fx, y + h, fw, fy + fh - y - h))
        keep = []
        for i, a in enumerate(out):
            inside = any(i != j and a[0] >= b[0] - 1e-9 and a[1] >= b[1] - 1e-9 and a[0] + a[2] <= b[0] + b[2] + 1e-9
                         and a[1] + a[3] <= b[1] + b[3] + 1e-9 and (a != b or i > j) for j, b in enumerate(out))
            if not inside:
                keep.append(a)
        self.free = keep
        return x, y


def nest(flats: Sequence[Flat], k: float) -> List[List[Placed]]:
    usable = P.LASER_BED - 2 * P.SHEET_MARGIN
    gap = P.NEST_GAP
    items = []
    for f in flats:
        x0, y0, x1, y1 = f.bbox(k)
        for c in range(f.qty):
            items.append((f, c, x1 - x0, y1 - y0))
    items.sort(key=lambda it: (max(it[2], it[3]), it[2] * it[3]), reverse=True)
    sheets = []
    for f, c, w, h in items:
        if max(w, h) > usable:
            raise ValueError(f"{f.name} does not fit the bed")
        done = False
        for mr, placed in sheets:
            for rot, (ww, hh) in ((0, (w, h)), (1, (h, w))):
                pos = mr.insert(ww + gap, hh + gap)
                if pos:
                    placed.append(Placed(f, c, rot, pos[0] + P.SHEET_MARGIN, pos[1] + P.SHEET_MARGIN))
                    done = True
                    break
            if done:
                break
        if not done:
            mr = MaxRects(usable + gap, usable + gap)
            pos = mr.insert(w + gap, h + gap)
            sheets.append((mr, [Placed(f, c, 0, pos[0] + P.SHEET_MARGIN, pos[1] + P.SHEET_MARGIN)]))
    return [p for _, p in sheets]


def frame_for(pl: Placed, k: float):
    x0, y0, x1, y1 = pl.flat.bbox(k)
    if pl.rot == 0:
        return {"origin": [round(pl.dx - x0, 6), round(pl.dy - y0, 6), 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}
    return {"origin": [round(pl.dx + y1, 6), round(pl.dy - x0, 6), 0], "x_dir": [0, 1, 0], "y_dir": [-1, 0, 0]}
