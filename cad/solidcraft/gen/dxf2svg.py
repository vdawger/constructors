import math
import sys
from typing import List, Optional, Tuple

import ezdxf

CUT = "#ff0000"
ENGRAVE = "#0000ff"
ENGRAVE_LAYER = "ENGRAVE"


def _fmt(v: float) -> str:
    return f"{v:.3f}"


def add_engrave(path: str, loops: List[List[Tuple[float, float]]]) -> None:
    if not loops:
        return
    doc = ezdxf.readfile(path)
    if ENGRAVE_LAYER not in doc.layers:
        doc.layers.add(ENGRAVE_LAYER, color=5)
    msp = doc.modelspace()
    for lp in loops:
        msp.add_lwpolyline(lp, close=True, dxfattribs={"layer": ENGRAVE_LAYER})
    doc.saveas(path)


def engrave_loops(path: str) -> List[List[Tuple[float, float]]]:
    doc = ezdxf.readfile(path)
    return [[(p[0], p[1]) for p in e.get_points("xy")] for e in doc.modelspace() if e.dxftype() == "LWPOLYLINE" and e.dxf.layer == ENGRAVE_LAYER]


def entities(path: str):
    doc = ezdxf.readfile(path)
    out = []
    for e in doc.modelspace():
        if e.dxf.layer == ENGRAVE_LAYER:
            continue
        t = e.dxftype()
        if t == "LINE":
            out.append(("L", (e.dxf.start.x, e.dxf.start.y, e.dxf.end.x, e.dxf.end.y)))
        elif t == "CIRCLE":
            out.append(("C", (e.dxf.center.x, e.dxf.center.y, e.dxf.radius)))
        elif t == "ARC":
            out.append(("A", (e.dxf.center.x, e.dxf.center.y, e.dxf.radius, e.dxf.start_angle, e.dxf.end_angle)))
        elif t == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in e.get_points("xy")]
            out.append(("P", (pts, bool(e.closed))))
    return out


def bounds(ents) -> Tuple[float, float, float, float]:
    xs: List[float] = []
    ys: List[float] = []
    for k, v in ents:
        if k == "L":
            xs += [v[0], v[2]]
            ys += [v[1], v[3]]
        elif k in ("C", "A"):
            xs += [v[0] - v[2], v[0] + v[2]]
            ys += [v[1] - v[2], v[1] + v[2]]
        else:
            xs += [p[0] for p in v[0]]
            ys += [p[1] for p in v[0]]
    return min(xs), min(ys), max(xs), max(ys)


def to_svg(dxf_path: str, svg_path: str, size: Optional[Tuple[float, float]] = None, margin: float = 2.0) -> Tuple[float, float]:
    ents = entities(dxf_path)
    x0, y0, x1, y1 = bounds(ents)
    if size:
        w, h = size
        ox, oy = 0.0, 0.0
    else:
        w, h = x1 - x0 + 2 * margin, y1 - y0 + 2 * margin
        ox, oy = margin - x0, margin - y0

    def X(x):
        return x + ox

    def Yf(y):
        return h - (y + oy)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{_fmt(w)}mm" height="{_fmt(h)}mm" viewBox="0 0 {_fmt(w)} {_fmt(h)}">']
    if size:
        parts.append(f'<rect x="0" y="0" width="{_fmt(w)}" height="{_fmt(h)}" fill="none" stroke="#999999" stroke-width="0.2" stroke-dasharray="2,2"/>')
    parts.append(f'<g fill="none" stroke="{CUT}" stroke-width="0.1" id="cut">')
    for k, v in ents:
        if k == "L":
            parts.append(f'<line x1="{_fmt(X(v[0]))}" y1="{_fmt(Yf(v[1]))}" x2="{_fmt(X(v[2]))}" y2="{_fmt(Yf(v[3]))}"/>')
        elif k == "C":
            parts.append(f'<circle cx="{_fmt(X(v[0]))}" cy="{_fmt(Yf(v[1]))}" r="{_fmt(v[2])}"/>')
        elif k == "A":
            cx, cy, r, a0, a1 = v
            sweep = (a1 - a0) % 360.0 or 360.0
            p0 = (cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
            p1 = (cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1)))
            large = 1 if sweep > 180 else 0
            parts.append(f'<path d="M {_fmt(X(p0[0]))},{_fmt(Yf(p0[1]))} A {_fmt(r)},{_fmt(r)} 0 {large} 0 {_fmt(X(p1[0]))},{_fmt(Yf(p1[1]))}"/>')
        else:
            pts, closed = v
            d = " L ".join(f"{_fmt(X(x))},{_fmt(Yf(y))}" for x, y in pts)
            parts.append(f'<path d="M {d}{" Z" if closed else ""}"/>')
    parts.append("</g>")
    eng = engrave_loops(dxf_path)
    if eng:
        d = " ".join("M " + " L ".join(f"{_fmt(X(x))},{_fmt(Yf(y))}" for x, y in lp) + " Z" for lp in eng)
        parts.append(f'<g fill="{ENGRAVE}" stroke="none" id="engrave"><path fill-rule="evenodd" d="{d}"/></g>')
    parts.append("</svg>")
    with open(svg_path, "w") as fh:
        fh.write("\n".join(parts) + "\n")
    return w, h


if __name__ == "__main__":
    to_svg(sys.argv[1], sys.argv[2])
