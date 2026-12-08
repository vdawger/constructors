"""Tie every GND pour fragment on one layer to the pour on the other layer with a stitching via (0.6/0.3) placed
where the via fits entirely inside both fills. Fragments already holding a GND via / THT pad are skipped.
usage: python3 stitch_islands.py board.kicad_pcb"""
import sys, math, pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
gnd = b.FindNet("/GND"); code = gnd.GetNetCode()
zones = {z.GetLayer(): z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetCode() == code}
F, B = pcbnew.F_Cu, pcbnew.B_Cu
R = pcbnew.FromMM(0.3 + 0.03)
holes = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == "PCB_VIA"] + [p.GetPosition() for p in b.GetPads() if p.HasHole()]
keepv = [z for z in list(b.Zones()) + [z for f in b.GetFootprints() for z in f.Zones()] if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
def inside_fill(poly, v):
    for k in range(12):
        a = 2 * math.pi * k / 12
        q = pcbnew.VECTOR2I(int(v.x + R * math.cos(a)), int(v.y + R * math.sin(a)))
        if not poly.Contains(q): return False
    return poly.Contains(v)
added = 0
for La, Lb in ((F, B), (B, F)):
    fa = zones[La].GetFilledPolysList(La); fb = zones[Lb].GetFilledPolysList(Lb)
    for oi in range(fa.OutlineCount()):
        single = pcbnew.SHAPE_POLY_SET(); single.AddOutline(fa.Outline(oi))
        for hi in range(fa.HoleCount(oi)): single.AddHole(fa.Hole(oi, hi))
        tied = any(single.Contains(h) and (any(t.GetClass() == "PCB_VIA" and t.GetNetCode() == code and t.GetPosition() == h for t in b.GetTracks()) or any(p.HasHole() and p.GetNetCode() == code and p.GetPosition() == h for p in b.GetPads())) for h in holes)
        if tied: continue
        bb = single.BBox(); step = pcbnew.FromMM(0.2); placed = False
        y = bb.GetTop()
        while y <= bb.GetBottom() and not placed:
            x = bb.GetLeft()
            while x <= bb.GetRight():
                v = pcbnew.VECTOR2I(x, y)
                if inside_fill(single, v) and inside_fill(fb, v) and all((v - h).EuclideanNorm() >= pcbnew.FromMM(0.75) for h in holes) \
                   and not any(z.Outline().Collide(v, pcbnew.FromMM(0.35)) for z in keepv):
                    via = pcbnew.PCB_VIA(b); via.SetPosition(v); via.SetWidth(pcbnew.FromMM(0.6)); via.SetDrill(pcbnew.FromMM(0.3)); via.SetNet(gnd); b.Add(via)
                    holes.append(v); added += 1; placed = True; break
                x += step
            y += step
        if not placed: print("no via spot for", b.GetLayerName(La), "fragment", oi, "bbox mm", [round(pcbnew.ToMM(c), 2) for c in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("stitching vias added", added)
