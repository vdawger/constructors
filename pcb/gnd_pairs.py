"""Write a DRC-style report pairing each GND SMD pad that sits on an untied pour fragment (no GND via/THT pad in it)
with the nearest GND via or THT pad, so maze.py (MAZE_GND=1) can route a GND track to it.
usage: python3 gnd_pairs.py board.kicad_pcb out.rpt"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); code = b.FindNet("/GND").GetNetCode()
anchors = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetCode() == code] + \
          [p.GetPosition() for p in b.GetPads() if p.HasHole() and p.GetNetCode() == code]
out = []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetCode() != code: continue
    L = z.GetLayer(); fp = z.GetFilledPolysList(L)
    for oi in range(fp.OutlineCount()):
        s = pcbnew.SHAPE_POLY_SET(); s.AddOutline(fp.Outline(oi))
        if any(s.Contains(a) for a in anchors): continue
        pads = [p for p in b.GetPads() if p.GetNetCode() == code and p.IsOnLayer(L) and s.Collide(p.GetEffectiveShape(L), 0)]
        if not pads: continue
        p = pads[0]; c = p.GetPosition()
        a = min(anchors, key=lambda v: (v - c).EuclideanNorm())
        f = lambda v: "%.4f mm, %.4f mm" % (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
        out.append("[unconnected_items]: Missing connection between items\n    Local override; error\n    @(%s): Pad %s [/GND] of %s on F.Cu\n    @(%s): Via [/GND] on F.Cu, B.Cu\n" % (f(c), p.GetNumber(), p.GetParentFootprint().GetReference(), f(a)))
open(sys.argv[2], "w").write("".join(out) + "\n[end]\n"); print("gnd pairs", len(out))
