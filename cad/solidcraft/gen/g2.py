import math
from typing import List, Sequence, Tuple

Pt = Tuple[float, float]
ARC_STEP_DEG = 3.0


def circle_pts(x: float, y: float, r: float, step: float = ARC_STEP_DEG) -> List[Pt]:
    n = max(16, int(math.ceil(360.0 / step)))
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def d_shape(x: float, y: float, r: float, flat: float, n: int = 48) -> List[Pt]:
    a = math.acos(flat / r)
    t0, t1 = math.pi / 2 + a, math.pi / 2 - a + 2 * math.pi
    return [(x + r * math.cos(t0 + (t1 - t0) * i / n), y + r * math.sin(t0 + (t1 - t0) * i / n)) for i in range(n + 1)]


def convex_hull(points: Sequence[Pt]) -> List[Pt]:
    pts = sorted(set((round(px, 6), round(py, 6)) for px, py in points))
    if len(pts) <= 2:
        return list(pts)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower: List[Pt] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 1e-12:
            lower.pop()
        lower.append(p)
    upper: List[Pt] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 1e-12:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def simplify(pts: Sequence[Pt], tol: float = 1e-4) -> List[Pt]:
    out: List[Pt] = []
    for p in pts:
        if out and math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) < 0.02:
            continue
        out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 0.02:
        out.pop()
    changed = True
    while changed and len(out) > 3:
        changed = False
        for i in range(len(out)):
            a, b, c = out[i - 1], out[i], out[(i + 1) % len(out)]
            area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
            if area < tol:
                out.pop(i)
                changed = True
                break
    return out


def hull_shape(discs: Sequence[Tuple[float, float, float]], points: Sequence[Pt] = (), grow: float = 0.0) -> List[Pt]:
    pts: List[Pt] = []
    for x, y, r in discs:
        pts += circle_pts(x, y, r + grow)
    for x, y in points:
        pts.append((x, y))
    if grow and points:
        cx = sum(p[0] for p in points) / len(points)
        cy = sum(p[1] for p in points) / len(points)
        pts = [p for p in pts if p not in points]
        for x, y in points:
            pts.append((x + math.copysign(grow, x - cx), y + math.copysign(grow, y - cy)))
    return simplify(convex_hull(pts))


def rect_pts(x0: float, y0: float, x1: float, y1: float) -> List[Pt]:
    a, b = min(x0, x1), max(x0, x1)
    c, d = min(y0, y1), max(y0, y1)
    return [(a, c), (b, c), (b, d), (a, d)]


def offset_convex(pts: Sequence[Pt], d: float) -> List[Pt]:
    if abs(d) < 1e-12:
        return list(pts)
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        nx, ny = sgn * dy / L, -sgn * dx / L
        lines.append(((a[0] + d * nx, a[1] + d * ny), (dx, dy)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-12:
            out.append(p2)
            continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + t * d1[0], p1[1] + t * d1[1]))
    return out


def rot(p: Pt, c: Pt, a: float) -> Pt:
    ca, sa = math.cos(a), math.sin(a)
    dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + ca * dx - sa * dy, c[1] + sa * dx + ca * dy)


def bbox(pts: Sequence[Pt]):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def involute_gear(module: float, teeth: int, shift: float = 0.0, pressure_deg: float = 20.0,
                  backlash: float = 0.1, n_flank: int = 8) -> List[Pt]:
    def inv(a):
        return math.tan(a) - a
    alpha = math.radians(pressure_deg)
    rp = module * teeth / 2
    rb = rp * math.cos(alpha)
    ra = rp + module * (1 + shift)
    rf = rp - module * (1.25 - shift)
    s_pitch = module * (math.pi / 2 + 2 * shift * math.tan(alpha)) - backlash
    half = s_pitch / (2 * rp)
    step = 2 * math.pi / teeth
    r0 = max(rb, rf)
    flank = []
    for i in range(n_flank + 1):
        r = r0 + (ra - r0) * i / n_flank
        ar = math.acos(min(1.0, rb / r))
        flank.append((r, half + inv(alpha) - inv(ar)))
    pts: List[Pt] = []
    for k in range(teeth):
        c = k * step
        seq = []
        prev_end = (c - step) + flank[0][1]
        start = c - flank[0][1]
        for j in range(1, 4):
            seq.append((rf, prev_end + (start - prev_end) * j / 4))
        if rf < r0:
            seq.append((rf, start))
        seq += [(r, c - h) for r, h in flank]
        seq += [(r, c + h) for r, h in reversed(flank)]
        if rf < r0:
            seq.append((rf, c + flank[0][1]))
        pts += [(r * math.cos(a), r * math.sin(a)) for r, a in seq]
    return simplify(pts, 1e-6)


def hexagon(x: float, y: float, af: float) -> List[Pt]:
    r = af / math.sqrt(3)
    return [(x + r * math.cos(math.radians(30 + 60 * k)), y + r * math.sin(math.radians(30 + 60 * k))) for k in range(6)]


def lego_cross_rects(size: float = 4.85, arm: float = 1.85):
    h, a = size / 2, arm / 2
    return [(-h, -a, h, a), (-a, -h, a, h)]


def rect_loops(adds: Sequence[Tuple[float, float, float, float]], cuts: Sequence[Tuple[float, float, float, float]] = ()) -> List[List[Pt]]:
    def norm(r):
        return (min(r[0], r[2]), min(r[1], r[3]), max(r[0], r[2]), max(r[1], r[3]))
    adds = [norm(r) for r in adds]
    cuts = [norm(r) for r in cuts]
    xs = sorted(set(round(v, 6) for r in adds + cuts for v in (r[0], r[2])))
    ys = sorted(set(round(v, 6) for r in adds + cuts for v in (r[1], r[3])))
    nx, ny = len(xs) - 1, len(ys) - 1

    def inside(rs, cx, cy):
        return any(r[0] - 1e-9 <= cx <= r[2] + 1e-9 and r[1] - 1e-9 <= cy <= r[3] + 1e-9 for r in rs)
    cov = [[False] * ny for _ in range(nx)]
    for i in range(nx):
        cx = 0.5 * (xs[i] + xs[i + 1])
        for j in range(ny):
            cy = 0.5 * (ys[j] + ys[j + 1])
            cov[i][j] = inside(adds, cx, cy) and not inside(cuts, cx, cy)

    def c(i, j):
        return 0 <= i < nx and 0 <= j < ny and cov[i][j]
    edges = {}
    for i in range(nx):
        for j in range(ny):
            if not cov[i][j]:
                continue
            if not c(i, j - 1):
                edges[(i, j)] = (i + 1, j)
            if not c(i + 1, j):
                edges[(i + 1, j)] = edges.get((i + 1, j)) or (i + 1, j + 1)
            if not c(i, j + 1):
                edges.setdefault((i + 1, j + 1), (i, j + 1))
            if not c(i - 1, j):
                edges.setdefault((i, j + 1), (i, j))
    seg = []
    for i in range(nx):
        for j in range(ny):
            if not cov[i][j]:
                continue
            if not c(i, j - 1):
                seg.append(((i, j), (i + 1, j)))
            if not c(i + 1, j):
                seg.append(((i + 1, j), (i + 1, j + 1)))
            if not c(i, j + 1):
                seg.append(((i + 1, j + 1), (i, j + 1)))
            if not c(i - 1, j):
                seg.append(((i, j + 1), (i, j)))
    nxt = {}
    for a, b in seg:
        nxt.setdefault(a, []).append(b)
    loops = []
    used = set()
    for a, b in seg:
        if (a, b) in used:
            continue
        loop = [a]
        cur, prev = b, a
        used.add((a, b))
        while cur != a:
            loop.append(cur)
            cands = [n for n in nxt[cur] if (cur, n) not in used]
            if len(cands) > 1:
                dx, dy = cur[0] - prev[0], cur[1] - prev[1]

                def turn(n):
                    ex, ey = n[0] - cur[0], n[1] - cur[1]
                    return -(dx * ey - dy * ex)
                cands.sort(key=turn)
            n = cands[0]
            used.add((cur, n))
            prev, cur = cur, n
        pts = [(xs[i], ys[j]) for i, j in loop]
        out = []
        for k in range(len(pts)):
            p0, p1, p2 = pts[k - 1], pts[k], pts[(k + 1) % len(pts)]
            if abs((p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0])) > 1e-12:
                out.append(p1)
        loops.append(out)
    return loops
