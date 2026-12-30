"""Build a placed, unrouted KiCad board from a gen.py design. Runs in KiCad's own Python."""
import math
import os
from typing import Any, Dict, List, Tuple

import pcbnew
from kigen import KICAD_SHARE
from netclasses import setup_classes

HERE = os.path.dirname(os.path.abspath(__file__))
FPDIR = os.path.join(KICAD_SHARE, "footprints")
HEIGHTS = {"R": 0.6, "C": 1.4, "CP": 5.5, "D": 1.3, "LED": 0.7, "Q": 1.2, "LDO": 1.2, "DRV": 1.2, "U": 2.0, "SW": 1.5, "SPDTS": 1.5}
VIA, DRILL = 0.5, 0.3
Pt = Tuple[float, float]
Box = Tuple[float, float, float, float]
mm = pcbnew.FromMM


def near(a: Box, b: Box, slack: float = 0.1) -> bool:
    return a[0] < b[2] - slack and b[0] < a[2] - slack and a[1] < b[3] - slack and b[1] < a[3] - slack


def box_edges(x0: float, y0: float, x1: float, y1: float) -> List[Tuple[Pt, Pt]]:
    return [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]


class Board:
    def __init__(self, d: Dict[str, Any], origin: Pt, drawn: Dict[Tuple[str, str], str]):
        self.d, self.b, self.drawn = d, pcbnew.BOARD(), drawn
        self.ox, self.oy = origin
        self.sign = -1.0 if d["y_up"] else 1.0
        self.nets: Dict[str, Any] = {}
        self.fps: Dict[str, Any] = {}

    def at(self, x: float, y: float) -> Any:
        return pcbnew.VECTOR2I(mm(self.ox + x), mm(self.oy + self.sign * y))

    def net(self, name: str) -> Any:
        if name not in self.nets:
            self.nets[name] = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(self.nets[name])
        return self.nets[name]

    def parts(self) -> None:
        for p in self.d["parts"]:
            if not p.fp:
                continue
            lib, name = p.fp.split(":")
            folder = os.path.join(HERE, "lib", "rokenbox.pretty") if lib == "rokenbox" else os.path.join(FPDIR, lib + ".pretty")
            fp = pcbnew.FootprintLoad(folder, name)
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            fp.SetReference(p.ref)
            fp.SetValue(p.value)
            fp.SetPath(pcbnew.KIID_PATH("/" + p.uuid))
            fp.SetDNP(p.dnp)
            fp.SetExcludedFromBOM(not p.in_bom)
            fp.SetExcludedFromPosFiles(not p.in_bom)
            self.b.Add(fp)
            fp.SetPosition(self.at(*p.pos))
            fp.SetOrientationDegrees(p.fp_rot)
            fp.Reference().SetLayer(pcbnew.F_Fab)
            fp.SetLocalClearance(None)
            if p.kind in ("U", "DRV"):
                fp.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            if p.side == "B":
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            for pad in fp.Pads():
                num = pad.GetNumber()
                if num and num not in p.pinmap:
                    raise SystemExit(f"{p.ref} pad {num} is not in the schematic")
                if (p.ref, num) in self.drawn:
                    pad.SetNet(self.net(self.drawn[(p.ref, num)]))
            for field, value in (("LCSC", p.lcsc), ("MPN", p.mpn), ("Datasheet", p.datasheet)):
                fp.SetField(field, value)
                fp.GetField(field).SetVisible(False)
            self.fps[p.ref] = fp

    def edge(self, a: Pt, c: Pt) -> None:
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        s.SetStart(self.at(*a))
        s.SetEnd(self.at(*c))
        self.b.Add(s)

    def corner(self, cx: float, cy: float, r: float, a0: float) -> None:
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        s.SetArcGeometry(*[self.at(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (a0, a0 + 45, a0 + 90)])
        self.b.Add(s)

    def outline(self) -> List[Pt]:
        """Draw every cut edge and return the outer boundary for the ground pour."""
        for loop in self.d["loops"]:
            for a, c in zip(loop, loop[1:] + loop[:1]):
                self.edge(a, c)
        if self.d["loops"]:
            return max(self.d["loops"], key=lambda lp: max(x for x, _ in lp) - min(x for x, _ in lp))
        w, h, r = self.d["size"][0] / 2, self.d["size"][1] / 2, self.d["corner"]
        for a, c in (((-w + r, -h), (w - r, -h)), ((w, -h + r), (w, h - r)), ((w - r, h), (-w + r, h)), ((-w, h - r), (-w, -h + r))):
            self.edge(a, c)
        for cx, cy, a0 in ((w - r, -h + r, 270.0), (w - r, h - r, 0.0), (-w + r, h - r, 90.0), (-w + r, -h + r, 180.0)):
            self.corner(cx, cy, r, a0)
        for slot in self.d["slots"]:
            for a, c in box_edges(*slot):
                self.edge(a, c)
        return [(-w, -h), (w, -h), (w, h), (-w, h)]

    def pegs(self) -> None:
        for i, (x, y, dia) in enumerate(self.d["pegs"]):
            fp = pcbnew.FOOTPRINT(self.b)
            fp.SetReference(f"PEG{i + 1}")
            fp.Reference().SetVisible(False)
            fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
            fp.SetPosition(self.at(x, y))
            pad = pcbnew.PAD(fp)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
            pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetSize(pcbnew.VECTOR2I(mm(dia), mm(dia)))
            pad.SetDrillSize(pcbnew.VECTOR2I(mm(dia), mm(dia)))
            pad.SetLayerSet(pad.UnplatedHoleMask())
            pad.SetPosition(self.at(x, y))
            fp.Add(pad)
            self.b.Add(fp)

    def zone(self, name: str, pts: List[Pt], layer: int) -> Any:
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        z.SetZoneName(name)
        o = z.Outline()
        o.NewOutline()
        for x, y in pts:
            o.Append(self.at(x, y))
        self.b.Add(z)
        return z

    def keepouts(self) -> None:
        for name, (x0, y0, x1, y1), layers, tracks, vias, pour in self.d["keepouts"]:
            for side in layers:
                z = self.zone(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], pcbnew.F_Cu if side == "F" else pcbnew.B_Cu)
                z.SetIsRuleArea(True)
                z.SetDoNotAllowTracks(tracks)
                z.SetDoNotAllowVias(vias)
                z.SetDoNotAllowZoneFills(pour)
                z.SetDoNotAllowPads(False)
                z.SetDoNotAllowFootprints(False)

    def ground(self, boundary: List[Pt]) -> None:
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            z = self.zone("GND", boundary, layer)
            z.SetNet(self.net("GND"))
            z.SetMinThickness(mm(0.2))
            z.SetLocalClearance(mm(0.2))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            z.SetThermalReliefGap(mm(0.2))
            z.SetThermalReliefSpokeWidth(mm(0.3))
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        for ref, spots in self.d["ground_vias"].items():
            fp = self.fps[ref]
            c, a = fp.GetPosition(), math.radians(fp.GetOrientationDegrees())
            for x, y in ((x, -y if fp.IsFlipped() else y) for x, y in spots):
                v = pcbnew.PCB_VIA(self.b)
                v.SetPosition(pcbnew.VECTOR2I(c.x + mm(x * math.cos(a) + y * math.sin(a)), c.y + mm(-x * math.sin(a) + y * math.cos(a))))
                v.SetWidth(mm(VIA))
                v.SetDrill(mm(DRILL))
                v.SetNet(self.net("GND"))
                self.b.Add(v)

        for ref, links in self.d.get("ground_links", {}).items():
            for a, c in links:
                t = pcbnew.PCB_TRACK(self.b)
                t.SetStart(self.fps[ref].FindPadByNumber(a).GetPosition())
                t.SetEnd(self.fps[ref].FindPadByNumber(c).GetPosition())
                t.SetWidth(mm(0.2))
                t.SetLayer(self.fps[ref].GetLayer())
                t.SetNet(self.net("GND"))
                self.b.Add(t)

    def text(self, s: str, x: float, y: float, h: float, back: bool = False) -> None:
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
        t.SetMirrored(back)
        t.SetPosition(self.at(x, y))
        t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h)))
        t.SetTextThickness(mm(h * 0.15))
        self.b.Add(t)

    def silk(self) -> None:
        self.text(*self.d["back_text"], back=True)
        for kind, *args in self.d["silk"]:
            if kind == "text":
                self.text(*args)
                continue
            sh = pcbnew.PCB_SHAPE(self.b)
            sh.SetLayer(pcbnew.F_SilkS)
            if kind == "ring":
                x, y, r, w = args
                sh.SetShape(pcbnew.SHAPE_T_CIRCLE)
                sh.SetCenter(self.at(x, y))
                sh.SetEnd(self.at(x + r, y))
                sh.SetWidth(mm(w))
            elif kind == "rect":
                x0, y0, x1, y1, w = args
                sh.SetShape(pcbnew.SHAPE_T_RECT)
                sh.SetStart(self.at(x0, y0))
                sh.SetEnd(self.at(x1, y1))
                sh.SetWidth(mm(w))
            else:
                sh.SetShape(pcbnew.SHAPE_T_POLY)
                sh.SetFilled(True)
                sh.SetWidth(0)
                sh.SetPolyPoints([self.at(*q) for q in args[0]])
            self.b.Add(sh)

    def check(self) -> None:
        """Stop if a part sits where another part of the car needs the room."""
        kinds = {p.ref: p.kind for p in self.d["parts"]}
        boxes: Dict[str, Box] = {}
        for ref, fp in self.fps.items():
            c = fp.GetCourtyard(pcbnew.B_CrtYd if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd).BBox()
            ys = sorted(self.sign * (pcbnew.ToMM(v) - self.oy) for v in (c.GetTop(), c.GetBottom()))
            boxes[ref] = (pcbnew.ToMM(c.GetLeft()) - self.ox, ys[0], pcbnew.ToMM(c.GetRight()) - self.ox, ys[1])
        bad: List[str] = []
        for r in sorted(boxes):
            tall = HEIGHTS.get(kinds[r])
            if tall is not None:
                bad += [f"{r} ({tall} mm tall) sits at the {n}, which leaves {room:.1f} mm" for n, rect, room in self.d["blocked"]
                        if tall > room and near(boxes[r], rect)]
        if bad:
            raise SystemExit("placement problems:\n  " + "\n  ".join(bad))


def stackup(path: str, mask: str, silk: str, finish: str) -> None:
    """Store the order's colours and finish in the board file; KiCad's Python cannot set them."""
    side = lambda s: (f'(layer "{s}.SilkS" (type "{"Top" if s == "F" else "Bottom"} Silk Screen") (color "{silk}"))',
                      f'(layer "{s}.Mask" (type "{"Top" if s == "F" else "Bottom"} Solder Mask") (color "{mask}") (thickness 0.01))',
                      f'(layer "{s}.Cu" (type "copper") (thickness 0.035))')
    core = '(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))'
    text = open(path).read()
    if text.count("(setup") != 1 or "(stackup" in text:
        raise SystemExit(f"{path}: cannot place the stackup")
    with open(path, "w") as f:
        f.write(text.replace("(setup", "(setup (stackup " + " ".join([*side("F"), core, *reversed(side("B"))]) + f' (copper_finish "{finish}") (dielectric_constraints no))'))


def build(d: Dict[str, Any], path: str, origin: Pt, drawn: Dict[Tuple[str, str], str]) -> None:
    k = Board(d, origin, drawn)
    k.b.SetFileName(path)
    k.parts()
    k.pegs()
    k.keepouts()
    k.ground(k.outline())
    k.silk()
    k.b.GetTitleBlock().SetTitle(d["title"])
    k.b.GetTitleBlock().SetRevision(d["rev"])
    setup_classes(k.b)
    pcbnew.SaveBoard(path, k.b)
    if "look" in d:
        stackup(path, *d["look"])
    k.check()
