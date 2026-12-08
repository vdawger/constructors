"""Scripted 2-layer grid router (A*, 0.05 mm grid, 45-degree moves, vias) for the connections Freerouting left open.
Reads unconnected pairs from a kicad-cli DRC report, skips /GND (pours + stitch.py), adds tracks/vias to the board.
usage: python3 maze.py board.kicad_pcb drc.rpt"""
import sys, re, os, math, heapq, pcbnew, numpy as np
from scipy import ndimage
path, rpt = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(path)
RES = 0.05
CLR_DEF, CLR_PWR = 0.127, 0.127   # use the larger (Power) clearance everywhere: DRC takes the max of both items' classes
VIA_D, VIA_DR = 0.6, 0.3
EDGE_CLR = 0.3
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
NX, NY = int(round(pcbnew.ToMM(bb.GetWidth()) / RES)) + 1, int(round(pcbnew.ToMM(bb.GetHeight()) / RES)) + 1
LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu]
gx = X0 + RES * np.arange(NX); gy = Y0 + RES * np.arange(NY)
def ij(x, y): return int(round((y - Y0) / RES)), int(round((x - X0) / RES))
pwr = set()
ns = b.GetDesignSettings().m_NetSettings
def width_clr(netname):
    nc = b.FindNet(netname).GetNetClassName() if hasattr(b.FindNet(netname), "GetNetClassName") else ""
    return (0.25, CLR_PWR) if "Power" in nc else (0.15, CLR_DEF)
label = np.zeros((2, NY, NX), np.int32)   # net code of copper (-1 = no-net copper)
def window(x0, y0, x1, y1):
    i0, j0 = max(0, int((y0 - Y0) / RES) - 1), max(0, int((x0 - X0) / RES) - 1)
    i1, j1 = min(NY, int((y1 - Y0) / RES) + 2), min(NX, int((x1 - X0) / RES) + 2)
    return i0, i1, j0, j1
def paint_seg(L, ax, ay, bx, by, r, code):
    i0, i1, j0, j1 = window(min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)
    if i0 >= i1 or j0 >= j1: return
    X, Y = np.meshgrid(gx[j0:j1], gy[i0:i1])
    dx, dy = bx - ax, by - ay; ll = dx * dx + dy * dy
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / ll, 0, 1) if ll > 0 else 0
    d = np.hypot(X - (ax + t * dx), Y - (ay + t * dy))
    m = d <= r
    label[L, i0:i1, j0:j1][m] = code
def paint_rect(L, x0, y0, x1, y1, code):
    i0, i1, j0, j1 = window(x0, y0, x1, y1)
    X, Y = np.meshgrid(gx[j0:j1], gy[i0:i1])
    m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    label[L, i0:i1, j0:j1][m] = code
def mm(v): return pcbnew.ToMM(v)
def paint_item_pad(p):
    code = p.GetNetCode() or -1
    for k, L in enumerate(LAYERS):
        if not p.IsOnLayer(L): continue
        c = p.GetPosition(); s = p.GetSize()
        sx, sy = mm(s.x), mm(s.y)
        if int(round(p.GetOrientationDegrees())) % 180 == 90: sx, sy = sy, sx
        if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
            paint_seg(k, mm(c.x), mm(c.y), mm(c.x), mm(c.y), sx / 2, code)
        elif p.GetShape() == pcbnew.PAD_SHAPE_OVAL:
            r = min(sx, sy) / 2; dx, dy = (sx / 2 - r, 0) if sx > sy else (0, sy / 2 - r)
            paint_seg(k, mm(c.x) - dx, mm(c.y) - dy, mm(c.x) + dx, mm(c.y) + dy, r, code)
        else:
            paint_rect(k, mm(c.x) - sx / 2, mm(c.y) - sy / 2, mm(c.x) + sx / 2, mm(c.y) + sy / 2, code)
    if p.HasHole() and not p.IsOnCopperLayer():
        pass
    if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
        c = p.GetPosition(); r = mm(p.GetDrillSize().x) / 2 + 0.25 - CLR_DEF + 0.02   # hole clearance 0.25
        for k in (0, 1): paint_seg(k, mm(c.x), mm(c.y), mm(c.x), mm(c.y), r, -1)
def paint_track(t):
    code = t.GetNetCode() or -1
    if t.GetClass() == "PCB_VIA":
        c = t.GetPosition(); r = mm(t.GetWidth(pcbnew.F_Cu)) / 2
        for k in (0, 1): paint_seg(k, mm(c.x), mm(c.y), mm(c.x), mm(c.y), r, code)
    elif t.GetLayer() in LAYERS:
        k = LAYERS.index(t.GetLayer())
        paint_seg(k, mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()) / 2, code)
for p in b.GetPads(): paint_item_pad(p)
label_pad = label.copy()
for t in b.GetTracks(): paint_track(t)
# board edge (rect inset) and rule-area keepouts as -1 copper
inside = np.zeros((NY, NX), bool)
Xg, Yg = np.meshgrid(gx, gy)
inside = (Xg > X0 + EDGE_CLR - CLR_DEF) & (Xg < X0 + mm(bb.GetWidth()) - EDGE_CLR + CLR_DEF) & (Yg > Y0 + EDGE_CLR - CLR_DEF) & (Yg < Y0 + mm(bb.GetHeight()) - EDGE_CLR + CLR_DEF)
keep = np.zeros((NY, NX), bool); keepv = np.zeros((NY, NX), bool)
allz = list(b.Zones()) + [z for f in b.GetFootprints() for z in f.Zones()]
for z in allz:
    if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
        r = z.GetBoundingBox()
        def box_(m):
            return (Xg >= mm(r.GetLeft()) - m) & (Xg <= mm(r.GetRight()) + m) & (Yg >= mm(r.GetTop()) - m) & (Yg <= mm(r.GetBottom()) + m)
        if z.GetDoNotAllowTracks(): keep |= box_(0.15)
        if z.GetDoNotAllowVias(): keepv |= box_(VIA_D / 2 + 0.05)
# unconnected pairs
txt = open(rpt).read()
pairs = []
for blk in txt.split("[unconnected_items]")[1:]:
    pts = re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\): (.*?)\[(/[^\]]+)\]", blk.split("\n[")[0])
    if len(pts) >= 2 and (pts[0][3] != "/GND" or os.environ.get("MAZE_GND")):
        pairs.append((pts[0][3], (float(pts[0][0]), float(pts[0][1])), (float(pts[1][0]), float(pts[1][1]))))
print("open connections:", len(pairs))
SQ2 = math.sqrt(2)
MOVES = [(0, 1, 1), (1, 0, 1), (0, -1, 1), (-1, 0, 1), (1, 1, SQ2), (1, -1, SQ2), (-1, 1, SQ2), (-1, -1, SQ2)]
VIA_COST = 30
routed = 0
import os
first = [n for n in os.environ.get("MAZE_FIRST", "").split(",") if n]
pairs.sort(key=lambda p: (0 if p[0] in first else 1, -width_clr(p[0])[0]))
work = [(net, pa, pb, None) for net, pa, pb in pairs]
ripped = set(); failed = []
while work:
    net, pa, pb, wo = work.pop(0)
    code = b.FindNet(net).GetNetCode()
    w, clr = width_clr(net)
    if wo: w = wo
    need = w / 2 + clr + (0.03 if w < 0.14 else 0.055)
    own = label == code
    core = np.zeros_like(own)
    def core_rect(k, x0, y0, x1, y1):
        i0, i1, j0, j1 = window(x0, y0, x1, y1)
        X, Y = np.meshgrid(gx[j0:j1], gy[i0:i1]); core[k, i0:i1, j0:j1] |= (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    for p in b.GetPads():
        if p.GetNetCode() != code: continue
        c = p.GetPosition(); s_ = p.GetSize(); sx, sy = mm(s_.x), mm(s_.y)
        if int(round(p.GetOrientationDegrees())) % 180 == 90: sx, sy = sy, sx
        sh = min(0.12, sx / 2 - 0.03, sy / 2 - 0.03)
        for k, L in enumerate(LAYERS):
            if p.IsOnLayer(L): core_rect(k, mm(c.x) - sx / 2 + sh, mm(c.y) - sy / 2 + sh, mm(c.x) + sx / 2 - sh, mm(c.y) + sy / 2 - sh)
    for t in b.GetTracks():
        if t.GetNetCode() != code: continue
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition()
            for k in (0, 1): core_rect(k, mm(c.x) - 0.1, mm(c.y) - 0.1, mm(c.x) + 0.1, mm(c.y) + 0.1)
        else:
            k = LAYERS.index(t.GetLayer()); n = max(2, int(mm(t.GetLength()) / RES) + 1)
            for u in np.linspace(0, 1, n):
                x = mm(t.GetStart().x) + u * (mm(t.GetEnd().x) - mm(t.GetStart().x)); y = mm(t.GetStart().y) + u * (mm(t.GetEnd().y) - mm(t.GetStart().y))
                core_rect(k, x - 0.02, y - 0.02, x + 0.02, y + 0.02)
    blocked = (label != 0) & ~own
    dist = np.stack([ndimage.distance_transform_edt(~blocked[k]) * RES for k in (0, 1)])
    ok = (dist >= need) & inside & ~keep
    holes = np.zeros((NY, NX), bool)
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            i_, j_ = ij(mm(t.GetPosition().x), mm(t.GetPosition().y)); holes[max(0, i_):i_ + 1, max(0, j_):j_ + 1] = True
    for p in b.GetPads():
        if p.HasHole():
            i_, j_ = ij(mm(p.GetPosition().x), mm(p.GetPosition().y)); holes[max(0, i_):i_ + 1, max(0, j_):j_ + 1] = True
    hd = ndimage.distance_transform_edt(~holes) * RES
    vok0 = hd >= 0.3 + 0.25 + 0.15
    vok = vok0 & (np.minimum(dist[0], dist[1]) >= VIA_D / 2 + clr + 0.06) & inside & ~keep & ~keepv
    # components of own copper (vias join layers)
    lab, n = ndimage.label(core, structure=np.array([[[0,0,0],[0,1,0],[0,0,0]],[[0,1,0],[1,1,1],[0,1,0]],[[0,0,0],[0,1,0],[0,0,0]]]))
    def comp_at(p):
        i, j = ij(*p)
        for k in (0, 1):
            for di in range(-3, 4):
                for dj in range(-3, 4):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < NY and 0 <= jj < NX and lab[k, ii, jj]: return lab[k, ii, jj]
        return 0
    ca, cb = comp_at(pa), comp_at(pb)
    if not ca or not cb or ca == cb:
        print("skip", net, ca, cb); continue
    tgt = lab == cb
    ok |= tgt & inside
    h = ndimage.distance_transform_edt(~(tgt[0] | tgt[1]))
    src = np.argwhere(lab == ca)
    g = {}; prev = {}; pq = []
    for k, i, j in src:
        s = (int(k), int(i), int(j)); g[s] = 0; heapq.heappush(pq, (h[i, j], 0, s))
    found = None; it = 0
    while pq and it < 3_000_000:
        f, gc, s = heapq.heappop(pq); it += 1
        if gc > g.get(s, 1e18): continue
        k, i, j = s
        if tgt[k, i, j]: found = s; break
        for di, dj, c in MOVES:
            ii, jj = i + di, j + dj
            if 0 <= ii < NY and 0 <= jj < NX and ok[k, ii, jj]:
                ns_ = (k, ii, jj); ng = gc + c
                if ng < g.get(ns_, 1e18):
                    g[ns_] = ng; prev[ns_] = s; heapq.heappush(pq, (ng + h[ii, jj], ng, ns_))
        if vok[i, j] and not own[k, i, j]:
            ns_ = (1 - k, i, j); ng = gc + VIA_COST
            if ok[1 - k, i, j] and ng < g.get(ns_, 1e18):
                g[ns_] = ng; prev[ns_] = s; heapq.heappush(pq, (ng + h[i, j], ng, ns_))
    if not found:
        if w > 0.2 and it > 1500:
            print("retry narrower", net); work.append((net, pa, pb, 0.2)); continue
        if 0.127 < w <= 0.15:
            print("retry 0.127", net); work.append((net, pa, pb, 0.127)); continue
        print("FAILED", net, "expanded", it); failed.append(net)
        if os.environ.get("MAZE_SOFT"):
            # negotiated rip-up: foreign tracks/vias passable at a cost; rip only what the cheapest path crosses
            blockedS = (label_pad != 0) & (label_pad != code)
            distS = np.stack([ndimage.distance_transform_edt(~blockedS[k]) * RES for k in (0, 1)])
            okS = ((distS >= need) & inside & ~keep) | (tgt & inside)
            vokS = vok0 & (np.minimum(distS[0], distS[1]) >= VIA_D / 2 + clr + 0.06) & inside & ~keep & ~keepv
            g = {}; prev = {}; pq = []
            for k, i, j in src:
                s0 = (int(k), int(i), int(j)); g[s0] = 0; heapq.heappush(pq, (h[i, j], 0, s0))
            found = None; it2 = 0
            while pq and it2 < 3_000_000:
                f, gc, s0 = heapq.heappop(pq); it2 += 1
                if gc > g.get(s0, 1e18): continue
                k, i, j = s0
                if tgt[k, i, j]: found = s0; break
                for di, dj, c in MOVES:
                    ii, jj = i + di, j + dj
                    if 0 <= ii < NY and 0 <= jj < NX and okS[k, ii, jj]:
                        ns_ = (k, ii, jj); ng = gc + c + (0 if ok[k, ii, jj] else 15)
                        if ng < g.get(ns_, 1e18):
                            g[ns_] = ng; prev[ns_] = s0; heapq.heappush(pq, (ng + h[ii, jj], ng, ns_))
                if vokS[i, j] and not own[k, i, j]:
                    ns_ = (1 - k, i, j); ng = gc + VIA_COST + (0 if vok[i, j] else 40)
                    if okS[1 - k, i, j] and ng < g.get(ns_, 1e18):
                        g[ns_] = ng; prev[ns_] = s0; heapq.heappush(pq, (ng + h[i, j], ng, ns_))
            if found:
                pc = [found]
                while pc[-1] in prev: pc.append(prev[pc[-1]])
                hit = set()
                checks = [(k, i, j, need + 0.02, (k,)) for (k, i, j) in pc if not ok[k, i, j]]
                checks += [(a[0], a[1], a[2], VIA_D / 2 + clr + 0.08, (0, 1)) for a, c2 in zip(pc, pc[1:]) if a[0] != c2[0] and not vok[a[1], a[2]]]
                for (k, i, j, rr, ks) in checks:
                    P0 = pcbnew.VECTOR2I(pcbnew.FromMM(X0 + j * RES), pcbnew.FromMM(Y0 + i * RES))
                    for t in b.GetTracks():
                        if t.GetNetCode() == code: continue
                        for kk in ks:
                            if t.GetClass() != "PCB_VIA" and t.GetLayer() != LAYERS[kk]: continue
                            if t.GetEffectiveShape(LAYERS[kk]).Collide(pcbnew.SHAPE_CIRCLE(P0, pcbnew.FromMM(rr)), 0): hit.add(t.m_Uuid.AsString())
                for t in list(b.GetTracks()):
                    if t.m_Uuid.AsString() in hit: ripped.add(t.GetNetname()); b.Delete(t)
                print("nonok cells", sum(1 for (k,i,j) in pc if not ok[k,i,j]), "len", len(pc), "label vals", set(int(label[k,i,j]) for (k,i,j) in pc if not ok[k,i,j]))
                print("soft rip for", net, "->", len(hit), "items of", sorted(ripped))
                break   # board changed; rerun DRC + maze
            continue
        if os.environ.get("MAZE_NORIP"): continue
        # rip up foreign tracks/vias hugging the trapped end(s); clean_board removes the leftovers, next pass reroutes them
        for pt in (pa, pb):
            P0 = pcbnew.VECTOR2I(pcbnew.FromMM(pt[0]), pcbnew.FromMM(pt[1]))
            for t in list(b.GetTracks()):
                if t.GetNetname() in (net, "/GND"): continue
                d = (t.GetPosition() - P0).EuclideanNorm() if t.GetClass() == "PCB_VIA" else min((t.GetStart() - P0).EuclideanNorm(), (t.GetEnd() - P0).EuclideanNorm())
                if t.GetClass() != "PCB_VIA":
                    sh = t.GetEffectiveShape(); d = min(d, pcbnew.FromMM(5) if not sh.Collide(pcbnew.SHAPE_CIRCLE(P0, pcbnew.FromMM(0.8)), 0) else 0)
                if d < pcbnew.FromMM(0.8):
                    ripped.add(t.GetNetname()); b.Delete(t)
        continue
    pathc = [found]
    while pathc[-1] in prev: pathc.append(prev[pathc[-1]])
    pathc.reverse()
    # emit: split by layer, compress collinear
    netinfo = b.FindNet(net)
    def P(i, j): return pcbnew.VECTOR2I(pcbnew.FromMM(X0 + j * RES), pcbnew.FromMM(Y0 + i * RES))
    segs = []; cur = [pathc[0]]
    for s in pathc[1:]:
        if s[0] != cur[-1][0]:
            segs.append(cur); via = pcbnew.PCB_VIA(b); via.SetPosition(P(s[1], s[2])); via.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(VIA_D)) if False else via.SetWidth(pcbnew.FromMM(VIA_D)); via.SetDrill(pcbnew.FromMM(VIA_DR)); via.SetNet(netinfo); b.Add(via); paint_track(via); cur = [s]
        else: cur.append(s)
    segs.append(cur)
    for run in segs:
        k = run[0][0]
        pts = [run[0]]
        for a, c in zip(run[1:-1], run[2:]):
            d1 = (a[1] - pts[-1][1], a[2] - pts[-1][2]); d2 = (c[1] - a[1], c[2] - a[2])
            n1 = (np.sign(d1[0]), np.sign(d1[1])); n2 = (np.sign(d2[0]), np.sign(d2[1]))
            if n1 != n2: pts.append(a)
        if len(run) > 1: pts.append(run[-1])
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(a[1], a[2])); t.SetEnd(P(c[1], c[2])); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(LAYERS[k]); t.SetNet(netinfo); b.Add(t); paint_track(t)
    routed += 1; print("routed", net, "cells", len(pathc), "expanded", it)
pcbnew.SaveBoard(path, b)
print("maze routed", routed, "of", len(pairs), "failed", failed, "ripped", sorted(ripped))
open(path + ".maze_first", "w").write(",".join(failed))
