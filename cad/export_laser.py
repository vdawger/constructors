import os
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

import ezdxf
from shapely.affinity import rotate as srotate
from shapely.affinity import translate as stranslate
from shapely.geometry import Polygon, box

import geom as G
import params as P

ezdxf.options.write_fixed_meta_data_for_testing = True

CUT_RGB = "#ff0000"
ENGRAVE_RGB = "#0000ff"


@dataclass
class Placed:
    flat: G.Flat
    copy: int
    rot: int
    dx: float
    dy: float


def _oriented(flat: G.Flat, rot: int):
    rings, circles = flat.cut_rings(P.KERF)
    g = Polygon(rings[0], rings[1:])
    if rot:
        g = srotate(g, 90, origin=(0, 0))
        circles = [(-y, x, d) for x, y, d in circles]
    x0, y0, _, _ = g.bounds
    g = stranslate(g, -x0, -y0)
    circles = [(x - x0, y - y0, d) for x, y, d in circles]
    return g, circles


def _label_spot(g: Polygon, text: str):
    c = g.representative_point()
    for h in (3.0, 2.2, 1.6):
        w = 0.62 * h * len(text)
        for px, py in ((c.x, c.y), (g.centroid.x, g.centroid.y)):
            b = box(px - w / 2, py - h / 2, px + w / 2, py + h / 2)
            if g.buffer(-0.6).contains(b):
                return px, py, h
    return None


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
        self._split(x, y, w, h)
        return x, y

    def _split(self, x, y, w, h):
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
        pruned = []
        for i, a in enumerate(out):
            contained = False
            for j, b in enumerate(out):
                if i != j and a[0] >= b[0] - 1e-9 and a[1] >= b[1] - 1e-9 and a[0] + a[2] <= b[0] + b[2] + 1e-9 and a[1] + a[3] <= b[1] + b[3] + 1e-9:
                    if a != b or i > j:
                        contained = True
                        break
            if not contained:
                pruned.append(a)
        self.free = pruned


def nest(flats: Sequence[G.Flat]) -> List[List[Placed]]:
    usable = P.LASER_BED - 2 * P.SHEET_MARGIN
    gap = P.NEST_GAP
    items = []
    for f in flats:
        for k in range(f.qty):
            g, _ = _oriented(f, 0)
            x0, y0, x1, y1 = g.bounds
            items.append((f, k, x1 - x0, y1 - y0))
    items.sort(key=lambda it: (max(it[2], it[3]), it[2] * it[3]), reverse=True)
    sheets: List[Tuple[MaxRects, List[Placed]]] = []
    for f, k, w, h in items:
        if max(w, h) > usable or min(w, h) > usable:
            raise ValueError(f"{f.name} does not fit the {P.LASER_BED:.0f} mm bed")
        done = False
        for mr, placed in sheets:
            for rot, (ww, hh) in ((0, (w, h)), (1, (h, w))):
                pos = mr.insert(ww + gap, hh + gap)
                if pos:
                    placed.append(Placed(f, k, rot, pos[0] + P.SHEET_MARGIN, pos[1] + P.SHEET_MARGIN))
                    done = True
                    break
            if done:
                break
        if not done:
            mr = MaxRects(usable + gap, usable + gap)
            pos = mr.insert(w + gap, h + gap)
            sheets.append((mr, [Placed(f, k, 0, pos[0] + P.SHEET_MARGIN, pos[1] + P.SHEET_MARGIN)]))
    return [p for _, p in sheets]


def _sheet_geometry(placed: Sequence[Placed]):
    out = []
    for pl in placed:
        g, circles = _oriented(pl.flat, pl.rot)
        g = stranslate(g, pl.dx, pl.dy)
        circles = [(x + pl.dx, y + pl.dy, d) for x, y, d in circles]
        out.append((pl, g, circles))
    return out


def _svg(path: str, geoms, size: Tuple[float, float], frame: bool) -> None:
    w, h = size
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{h:.3f}mm" viewBox="0 0 {w:.3f} {h:.3f}">']
    if frame:
        lines.append(f'<rect x="0" y="0" width="{w:.3f}" height="{h:.3f}" fill="none" stroke="#999999" stroke-width="0.2" stroke-dasharray="2,2"/>')
    lines.append(f'<g fill="none" stroke="{CUT_RGB}" stroke-width="0.1" id="cut">')
    for _, g, circles in geoms:
        for ring in [g.exterior] + list(g.interiors):
            pts = " L ".join(f"{x:.3f},{h - y:.3f}" for x, y in ring.coords)
            lines.append(f'<path d="M {pts} Z"/>')
        for x, y, d in circles:
            lines.append(f'<circle cx="{x:.3f}" cy="{h - y:.3f}" r="{d / 2:.3f}"/>')
    lines.append("</g>")
    lines.append(f'<g fill="{ENGRAVE_RGB}" stroke="none" font-family="Helvetica, Arial, sans-serif" id="engrave">')
    for item, g, _ in geoms:
        flat = item.flat if isinstance(item, Placed) else item
        spot = _label_spot(g, flat.label)
        if spot:
            x, y, th = spot
            lines.append(f'<text x="{x:.2f}" y="{h - y + th * 0.35:.2f}" font-size="{th:.2f}" text-anchor="middle">{flat.label}</text>')
    lines.append("</g></svg>")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")


def _dxf(path: str, geoms) -> None:
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=1)
    doc.layers.add("ENGRAVE", color=5)
    msp = doc.modelspace()
    for item, g, circles in geoms:
        for ring in [g.exterior] + list(g.interiors):
            msp.add_lwpolyline([(x, y) for x, y in list(ring.coords)[:-1]], close=True, dxfattribs={"layer": "CUT"})
        for x, y, d in circles:
            msp.add_circle((x, y), d / 2, dxfattribs={"layer": "CUT"})
        flat = item.flat if isinstance(item, Placed) else item
        spot = _label_spot(g, flat.label)
        if spot:
            x, y, th = spot
            t = msp.add_text(flat.label, height=th, dxfattribs={"layer": "ENGRAVE"})
            t.set_placement((x, y), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    doc.saveas(path)


def export_kit(kit: str, flats: Sequence[G.Flat], root: str) -> Dict[str, object]:
    pdir = os.path.join(root, "parts", kit)
    sdir = os.path.join(root, "sheets")
    os.makedirs(pdir, exist_ok=True)
    os.makedirs(sdir, exist_ok=True)
    for f in flats:
        g, circles = _oriented(f, 0)
        x0, y0, x1, y1 = g.bounds
        g = stranslate(g, 2.0, 2.0)
        circles = [(x + 2.0, y + 2.0, d) for x, y, d in circles]
        stem = f"{f.name}_x{f.qty}"
        geoms = [(f, g, circles)]
        size = (x1 - x0 + 4.0, y1 - y0 + 4.0)
        _svg(os.path.join(pdir, stem + ".svg"), geoms, size, False)
        _dxf(os.path.join(pdir, stem + ".dxf"), geoms)
    sheets = nest(flats)
    names = []
    for i, placed in enumerate(sheets, 1):
        geoms = _sheet_geometry(placed)
        stem = f"{kit}_sheet{i}"
        _svg(os.path.join(sdir, stem + ".svg"), geoms, (P.LASER_BED, P.LASER_BED), True)
        _dxf(os.path.join(sdir, stem + ".dxf"), geoms)
        names.append(stem)
    used = sum(f.cleaned().area * f.qty for f in flats)
    return {"kit": kit, "sheets": sheets, "names": names, "parts": sum(f.qty for f in flats),
            "unique": len(flats), "area_mm2": used}


def preview_png(kits: Sequence[Dict[str, object]], out: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    allsheets = [(k["kit"], i + 1, s) for k in kits for i, s in enumerate(k["sheets"])]
    n = len(allsheets)
    cols = min(4, n)
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 4.4 * rows), squeeze=False)
    colors = {"skateboard": "#e3c99a", "loader": "#d9b77e", "dump": "#cfae78"}
    for ax in axes.flat:
        ax.axis("off")
    for ax, (kit, idx, placed) in zip(axes.flat, allsheets):
        ax.add_patch(plt.Rectangle((0, 0), P.LASER_BED, P.LASER_BED, fc="#f7f3ea", ec="#8a8a8a", lw=0.8, ls="--"))
        for pl, g, circles in _sheet_geometry(placed):
            verts, codes = [], []
            for ring in [g.exterior] + list(g.interiors):
                cs = list(ring.coords)
                verts += cs
                codes += [Path.MOVETO] + [Path.LINETO] * (len(cs) - 2) + [Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(verts, codes), fc=colors.get(kit, "#e3c99a"), ec="#b3261e", lw=0.5))
            for x, y, d in circles:
                ax.add_patch(plt.Circle((x, y), d / 2, fc="#f7f3ea", ec="#b3261e", lw=0.3))
            spot = _label_spot(g, pl.flat.label)
            if spot:
                ax.text(spot[0], spot[1], pl.flat.label, ha="center", va="center", fontsize=4.2, color="#1f3a93")
        used = sum(g.area for _, g, _ in _sheet_geometry(placed))
        ax.set_title(f"{kit} sheet {idx}  ({len(placed)} parts, {100 * used / P.LASER_BED ** 2:.0f}% used)", fontsize=9)
        ax.set_xlim(-4, P.LASER_BED + 4)
        ax.set_ylim(-4, P.LASER_BED + 4)
        ax.set_aspect("equal")
    fig.suptitle(f"Constructors {P.V04}: 3 mm birch plywood on {P.LASER_BED:.0f} x {P.LASER_BED:.0f} mm sheets (kerf {P.KERF} mm compensated)", fontsize=11)
    fig.tight_layout()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, dpi=170)
    plt.close(fig)


def fits_bed(flat: G.Flat) -> bool:
    g, _ = _oriented(flat, 0)
    x0, y0, x1, y1 = g.bounds
    lim = P.LASER_BED - 2 * P.SHEET_MARGIN
    return (x1 - x0) <= lim and (y1 - y0) <= lim
