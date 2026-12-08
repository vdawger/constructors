"""Remove autorouter stubs: track segments with an end that touches no pad, via or other track (iterate to a fixed point)."""
import pcbnew
def remove_dangling(b):
    removed = 0
    seen = set()
    for t in [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]:
        a, c = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
        key = (t.GetLayer(), t.GetNetCode(), min(a, c), max(a, c))
        if key in seen or a == c:
            b.Delete(t); removed += 1
        else:
            seen.add(key)
    while True:
        tracks = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA"]
        vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
        pads = list(b.GetPads())
        ends = {}
        for t in tracks:
            for p in (t.GetStart(), t.GetEnd()):
                ends.setdefault((t.GetLayer(), p.x, p.y), []).append(t)
        def connected(t, p):
            if len(ends[(t.GetLayer(), p.x, p.y)]) > 1: return True
            for v in vias:
                if v.GetNetCode() == t.GetNetCode() and (v.GetPosition() - p).EuclideanNorm() <= v.GetWidth(pcbnew.F_Cu) // 2: return True
            for pd in pads:
                if pd.GetNetCode() == t.GetNetCode() and pd.IsOnLayer(t.GetLayer()) and pd.HitTest(p): return True
            # mid-segment T junction
            for o in tracks:
                if o is not t and o.GetLayer() == t.GetLayer() and o.GetNetCode() == t.GetNetCode() and o.HitTest(p, 1): return True
            return False
        bad = [t for t in tracks if not (connected(t, t.GetStart()) and connected(t, t.GetEnd()))]
        # vias with nothing attached
        for v in vias:
            att = [t for t in tracks if t.GetNetCode() == v.GetNetCode() and ((t.GetStart() - v.GetPosition()).EuclideanNorm() < 1000 or (t.GetEnd() - v.GetPosition()).EuclideanNorm() < 1000)]
            if len({t.GetLayer() for t in att}) < 2 and v.GetNetname() != "/GND":
                if not any(p.GetNetCode() == v.GetNetCode() and p.HitTest(v.GetPosition()) for p in pads): bad.append(v)
        if not bad: return removed
        for t in bad: b.Delete(t); removed += 1
