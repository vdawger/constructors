"""Delete short tracks that DRC flags as track_dangling (stubs left by rip-up/reroute). usage: fix_dangling.py board rpt"""
import sys, re, pcbnew
path, rpt = sys.argv[1:3]
b = pcbnew.LoadBoard(path)
hits = re.findall(r"\[track_dangling\].*?\n.*?\n\s+@\(([\d.]+) mm, ([\d.]+) mm\): Track \[([^\]]+)\] on (\S+), length ([\d.]+) mm", open(rpt).read())
n = 0
for x, y, net, layer, L in hits:
    P = pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))
    for t in list(b.GetTracks()):
        if t.GetClass() == "PCB_VIA" or t.GetNetname() != net or b.GetLayerName(t.GetLayer()) != layer: continue
        if abs(pcbnew.ToMM(t.GetLength()) - float(L)) < 0.002 and (t.GetStart() == P or t.GetEnd() == P or (t.GetPosition() - P).EuclideanNorm() < pcbnew.FromMM(0.6)):
            b.Delete(t); n += 1; break
pcbnew.SaveBoard(path, b); print("deleted", n, "of", len(hits))
