"""Connect GND pads that the pours did not reach: add a GND via (0.6/0.3) next to the pad + a short track, refill.
usage: python3 stitch.py board.kicad_pcb drc.rpt   (drc.rpt from kicad-cli pcb drc)"""
import sys, re, math, pcbnew
path, rpt = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(path)
gnd = b.FindNet("/GND")
txt = open(rpt).read()
want = set()
for blk in txt.split("[unconnected_items]")[1:]:
    for m in re.finditer(r"Pad (\S+) \[/GND\] of (\S+) on", blk.split("\n[")[0]):
        want.add((m.group(2), m.group(1)))
VIA_D, VIA_DR, CLR = pcbnew.FromMM(0.6), pcbnew.FromMM(0.3), pcbnew.FromMM(0.16)
edge = b.GetBoardEdgesBoundingBox()
def free(shape, layers, margin=CLR, pt=None):
    for t in b.GetTracks():
        if t.GetNetCode() == gnd.GetNetCode(): continue
        if t.GetClass() == "PCB_VIA" or t.GetLayer() in layers:
            if t.GetEffectiveShape().Collide(shape, margin): return False
    for p in b.GetPads():
        if p.GetNetCode() == gnd.GetNetCode(): continue
        for L in layers:
            if p.IsOnLayer(L) and p.GetEffectiveShape(L).Collide(shape, margin): return False
        if p.HasHole() and p.GetEffectiveHoleShape().Collide(shape, margin + pcbnew.FromMM(0.1)): return False
    for z in b.Zones():
        if pt is not None and z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Collide(pt, pcbnew.FromMM(0.4)):
            return False
    return True
added = 0
fps = {f.GetReference(): f for f in b.GetFootprints()}
for ref, num in sorted(want):
    pad = [p for p in fps[ref].Pads() if p.GetNumber() == num][0]
    layer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
    c = pad.GetPosition(); fc = fps[ref].GetPosition()
    base_ang = math.atan2(c.y - fc.y, c.x - fc.x) if (c - fc).EuclideanNorm() > 1000 else 0
    done = False
    for dist in (0.9, 1.1, 1.3, 1.6, 2.0, 2.5):
        for k in range(16):
            a = base_ang + (k // 2 + 1) // 1 * (1 if k % 2 else -1) * math.pi / 8 if k else base_ang
            v = pcbnew.VECTOR2I(int(c.x + pcbnew.FromMM(dist) * math.cos(a)), int(c.y + pcbnew.FromMM(dist) * math.sin(a)))
            if not edge.Contains(v) or min(v.x - edge.GetLeft(), edge.GetRight() - v.x, v.y - edge.GetTop(), edge.GetBottom() - v.y) < pcbnew.FromMM(0.8):
                continue
            vs = pcbnew.SHAPE_CIRCLE(v, VIA_D // 2)
            seg = pcbnew.SHAPE_SEGMENT(c, v, pcbnew.FromMM(0.25))
            if free(vs, [pcbnew.F_Cu, pcbnew.B_Cu], pt=v) and free(seg, [layer]):
                via = pcbnew.PCB_VIA(b); via.SetPosition(v); via.SetWidth(VIA_D); via.SetDrill(VIA_DR); via.SetNet(gnd); b.Add(via)
                t = pcbnew.PCB_TRACK(b); t.SetStart(c); t.SetEnd(v); t.SetWidth(pcbnew.FromMM(0.25)); t.SetLayer(layer); t.SetNet(gnd); b.Add(t)
                added += 1; done = True; break
        if done: break
    if not done: print("no stitch spot for", ref, num)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("GND pads wanted", len(want), "stitched", added)
