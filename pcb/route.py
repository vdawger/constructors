"""Route a placed board with Freerouting. The bottom ground pour is offered as a plane, so ground pads only get a short track and a via.
usage (KiCad's Python): route.py <board.kicad_pcb>    FR_JAR points at freerouting-1.9.0.jar"""
import math
import os
import shutil
import subprocess
import sys
from typing import Any

import pcbnew
from board import DRILL, VIA
from kigen import HIGH_CURRENT_NETS, board_net
from netclasses import EDGE_CLEARANCE, setup_classes
from sexpr import find, find1, parse

HERE = os.path.dirname(os.path.abspath(__file__))
JAR = os.environ.get("FR_JAR") or os.path.join(HERE, "..", "tools", "freerouting.jar")
WIDTHS = (0.8, 0.7, 0.6, 0.5)
PASSES = (30, 20, 45, 30, 25, 35)


def export(path: str, dsn: str) -> None:
    b = pcbnew.LoadBoard(path)
    setup_classes(b)
    for z in [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetLayer() == pcbnew.F_Cu]:
        b.Delete(z)
    if not pcbnew.ExportSpecctraDSN(b, dsn):
        raise SystemExit("DSN export failed")


def bring_back(path: str, ses: str) -> None:
    b = pcbnew.LoadBoard(path)
    setup_classes(b)
    routes = find1(parse(open(ses).read()), "routes")
    unit = 1000 // int(find1(routes, "resolution")[2])
    at = lambda x, y: pcbnew.VECTOR2I(int(float(x)) * unit, -int(float(y)) * unit)
    have = {(v.GetPosition().x, v.GetPosition().y) for v in b.GetTracks() if v.GetClass() == "PCB_VIA"}
    for n in find(find1(routes, "network_out"), "net"):
        net = b.FindNet(str(n[1]))
        for wire in find(n, "wire"):
            _, layer, width, *xy = find1(wire, "path")
            pts = [at(x, y) for x, y in zip(xy[::2], xy[1::2])]
            for p, q in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(p)
                t.SetEnd(q)
                t.SetWidth(int(float(width)) * unit)
                t.SetLayer(b.GetLayerID(str(layer)))
                t.SetNet(net)
                b.Add(t)
        for via in find(n, "via"):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(at(via[2], via[3]))
            v.SetWidth(pcbnew.FromMM(VIA))
            v.SetDrill(pcbnew.FromMM(DRILL))
            v.SetNet(net)
            if all(math.hypot(v.GetPosition().x - x, v.GetPosition().y - y) > pcbnew.FromMM(DRILL) for x, y in have):
                b.Add(v)
    setup_classes(b)
    print("widened", widen(b))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    added = stitch(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)
    print("stitching vias", added)
    print("routed", path, "tracks", len(b.GetTracks()))


def widen(b: Any) -> str:
    """Grow each high-current track to the widest step that keeps its clearances, so only the last stretch into a fine-pitch pin stays narrow."""
    nets = {board_net(n) for n in HIGH_CURRENT_NETS}
    tracks = list(b.GetTracks())
    edges = [s.GetEffectiveShape() for s in b.GetDrawings() if s.GetLayer() == pcbnew.Edge_Cuts]
    holes = [p for p in b.GetPads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
    length = {0.4: 0.0, **{w: 0.0 for w in WIDTHS}}

    def fits(t: Any, width: float) -> bool:
        layer, net = t.GetLayer(), t.GetNetname()
        body = pcbnew.SHAPE_SEGMENT(t.GetStart(), t.GetEnd(), pcbnew.FromMM(width))
        copper = [i for i in tracks + list(b.GetPads()) if i.IsOnLayer(layer) and i.GetNetname() != net]
        if any(i.GetEffectiveShape(layer).Collide(body, pcbnew.FromMM(0.15)) for i in copper):
            return False
        if any(s.Collide(body, pcbnew.FromMM(EDGE_CLEARANCE)) for s in edges) or any(h.GetEffectiveShape(layer).Collide(body, pcbnew.FromMM(0.2)) for h in holes):
            return False
        return not any(z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.IsOnLayer(layer)
                       and z.Outline().Collide(pcbnew.SEG(t.GetStart(), t.GetEnd()), pcbnew.FromMM(width / 2)) for z in b.Zones())

    for t in tracks:
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() not in nets:
            continue
        width = next((w for w in WIDTHS if fits(t, w)), 0.4)
        t.SetWidth(pcbnew.FromMM(width))
        length[width] += pcbnew.ToMM(t.GetLength())
    return ", ".join(f"{w} mm: {mm:.0f} mm" for w, mm in sorted(length.items()))


def stitch(b: Any) -> int:
    """Tie the two ground pours together: one via in every separate patch of pour, then a coarse grid."""
    pours = {z.GetLayer(): z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if not z.GetIsRuleArea()}
    front, back = pours[pcbnew.F_Cu], pours[pcbnew.B_Cu]
    bans = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    gnd = b.FindNet("GND")
    placed = [v.GetPosition() for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND"]
    holes = [p for p in b.GetPads() if p.HasHole()]
    reach = pcbnew.FromMM(VIA / 2)
    step = pcbnew.FromMM(0.15)

    def inside(poly: Any, k: int, p: Any) -> bool:
        ring = [pcbnew.VECTOR2I(int(p.x + reach * math.cos(math.radians(a))), int(p.y + reach * math.sin(math.radians(a)))) for a in range(0, 360, 30)]
        return all(poly.Contains(q, k) for q in ring + [p])

    def free(p: Any) -> bool:
        return (all((p - v).EuclideanNorm() > pcbnew.FromMM(0.8) for v in placed) and not any(z.Outline().Contains(p) for z in bans)
                and all((p - h.GetPosition()).EuclideanNorm() > h.GetDrillSize().x // 2 + pcbnew.FromMM(0.8) for h in holes))

    def add(p: Any) -> None:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(p)
        v.SetWidth(pcbnew.FromMM(VIA))
        v.SetDrill(pcbnew.FromMM(DRILL))
        v.SetNet(gnd)
        b.Add(v)
        placed.append(p)

    count = 0
    for poly, other in ((front, back), (back, front)):
        for k in range(poly.OutlineCount()):
            if any(poly.Contains(v, k) for v in placed):
                continue
            box = poly.Outline(k).BBox()
            spots = (pcbnew.VECTOR2I(x, y) for x in range(box.GetLeft(), box.GetRight(), step) for y in range(box.GetTop(), box.GetBottom(), step))
            hit = next((p for p in spots if poly.Contains(p, k) and inside(poly, k, p) and inside(other, -1, p) and free(p)), None)
            if hit is not None:
                add(hit)
                count += 1
    box, pitch = b.GetBoardEdgesBoundingBox(), pcbnew.FromMM(6.0)
    for x in range(box.GetLeft() + pitch // 2, box.GetRight(), pitch):
        for y in range(box.GetTop() + pitch // 2, box.GetBottom(), pitch):
            p = pcbnew.VECTOR2I(x, y)
            if inside(front, -1, p) and inside(back, -1, p) and free(p):
                add(p)
                count += 1
    return count


def open_connections(path: str) -> int:
    b = pcbnew.LoadBoard(path)
    b.BuildConnectivity()
    return int(b.GetConnectivity().GetUnconnectedCount(False))


def main() -> None:
    path = sys.argv[1]
    dsn, ses, placed = (path.replace(".kicad_pcb", ext) for ext in (".dsn", ".ses", "_placed.kicad_pcb"))
    if "--import" in sys.argv:
        bring_back(path, ses)
        return
    shutil.copy(path, placed)
    left = -1
    for passes in PASSES:
        shutil.copy(placed, path)
        export(path, dsn)
        if os.path.exists(ses):
            os.remove(ses)
        subprocess.run(["java", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", str(passes), "-mt", "1", "-dct", "0"], check=False, timeout=600, capture_output=True)
        if not os.path.exists(ses):
            raise SystemExit("Freerouting wrote no session file")
        subprocess.run([sys.executable, os.path.abspath(__file__), path, "--import"], check=True)
        left = open_connections(path)
        print(passes, "passes:", left, "connections left open")
        if left == 0:
            break
    for f in (dsn, ses, placed):
        os.remove(f)
    if left:
        raise SystemExit(f"{left} connections left open after {len(PASSES)} tries: give the crowded parts more room in placement.py")


main()
