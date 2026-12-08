import sys, pcbnew
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from sexpr import parse, find, find1
from netclasses import setup_classes
def apply_netlist(b, netfile):
    """Equivalent of 'Update PCB from schematic' for net names (footprints already placed by gen.py)."""
    nl = parse(open(netfile).read())
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    nets = {}
    for n in find(find1(nl, "nets"), "net"):
        name = find1(n, "name")[1]
        if name not in nets:
            ni = b.FindNet(name)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni)
            nets[name] = ni
        for node in find(n, "node"):
            ref, pin = find1(node, "ref")[1], find1(node, "pin")[1]
            if ref in fps:
                for pad in fps[ref].Pads():
                    if pad.GetNumber() == pin:
                        pad.SetNet(nets[name])
for path in sys.argv[1:]:
    b = pcbnew.LoadBoard(path)
    apply_netlist(b, path.replace(".kicad_pcb", ".net"))
    setup_classes(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)
    print("netlist applied + zones filled", path)
