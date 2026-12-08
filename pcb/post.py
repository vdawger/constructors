"""In-place silk fix for routed boards (copper untouched): U4 silk outline opened at the antenna end (matches the library footprint). Idempotent."""
import sys, pcbnew
OPEN = {"NORA-B226": (5.32, -6.6, 6.37), "AN54LQ-P05": (4.87, -5.4, 6.97)}
for path in sys.argv[1:]:
    b = pcbnew.LoadBoard(path)
    fp = b.FindFootprintByReference("U4")
    x, yt, yb = OPEN[fp.GetFPID().GetLibItemName().wx_str()]
    assert abs(fp.GetOrientationDegrees()) < 0.01
    old = [g for g in fp.GraphicalItems() if g.GetClass() == "PCB_SHAPE" and (
           (g.GetLayer() == pcbnew.F_SilkS and g.GetShape() in (pcbnew.SHAPE_T_RECT, pcbnew.SHAPE_T_SEGMENT)) or
           (g.GetLayer() == pcbnew.F_Fab and g.GetShape() == pcbnew.SHAPE_T_RECT and g.GetWidth() == pcbnew.FromMM(0.12)))]
    p = fp.GetPosition()
    for a, c in (((-x, yt), (-x, yb)), ((-x, yb), (x, yb)), ((x, yb), (x, yt))):
        s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(pcbnew.FromMM(0.12))
        s.SetStart(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(a[0]), p.y + pcbnew.FromMM(a[1])))
        s.SetEnd(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(c[0]), p.y + pcbnew.FromMM(c[1]))); fp.Add(s)
    for g in old:
        fp.Remove(g)
    pcbnew.SaveBoard(path, b); print("U4 silk opened", path, "replaced", len(old))
