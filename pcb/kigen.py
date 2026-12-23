"""Generate a KiCad 9 schematic (.kicad_sch) + project files from a python netlist description."""
import os, re, uuid, math, json
from typing import Dict, List, Optional, Set, Tuple, Union
from sexpr import parse, dump, find, find1, Sym
HERE = os.path.dirname(os.path.abspath(__file__))
KICAD_SHARE = next((d for d in (os.environ.get("KICAD_SHARE", ""), "/usr/share/kicad", "/Applications/KiCad/KiCad.app/Contents/SharedSupport")
                    if d and os.path.isdir(os.path.join(d, "symbols"))), "/usr/share/kicad")
SYMDIR = os.path.join(KICAD_SHARE, "symbols")
NS = uuid.UUID("6f1c2b0e-6a43-4c1e-9a55-2f3d6c0b9e11")
_libcache = {}
def _lib(libname):
    if libname not in _libcache:
        path = os.path.join(HERE, "lib", "rokenbox.kicad_sym") if libname == "rokenbox" else os.path.join(SYMDIR, libname + ".kicad_sym")
        _libcache[libname] = parse(open(path).read())
    return _libcache[libname]
def _rename(e, old, new):
    if isinstance(e, list):
        if len(e) >= 2 and e[0] == "symbol" and isinstance(e[1], str) and e[1].startswith(old + "_"):
            e[1] = new + e[1][len(old):]
        for x in e:
            _rename(x, old, new)
def lib_symbol(lib_id):
    """Flattened lib symbol (list) named lib_id, plus its pins [(num,name,etype,x,y,ang)]."""
    libname, name = lib_id.split(":")
    lib = _lib(libname)
    syms = {s[1]: s for s in find(lib, "symbol")}
    s = syms[name]
    ext = find1(s, "extends")
    import copy
    if ext:
        base = copy.deepcopy(syms[ext[1]])
        _rename(base, ext[1], name)
        over = {p[1]: p for p in find(s, "property")}
        for i, x in enumerate(base):
            if isinstance(x, list) and x and x[0] == "property" and x[1] in over:
                base[i] = copy.deepcopy(over[x[1]])
        s = base
    else:
        s = copy.deepcopy(s)
    s[1] = lib_id
    pins = []
    def walk(e):
        for x in e:
            if isinstance(x, list) and x and x[0] == "pin":
                at = find1(x, "at"); nm = find1(x, "name"); nb = find1(x, "number")
                pins.append((nb[1], nm[1], str(x[1]), float(at[1]), float(at[2]), int(float(at[3]))))
            elif isinstance(x, list) and x and x[0] == "symbol":
                # only common (_0_) and unit 1 (_1_)
                m = re.search(r"_(\d+)_(\d+)$", x[1])
                if m and m.group(1) in ("0", "1"):
                    walk(x)
    walk(s)
    return s, pins
class Part:
    def __init__(self, ref, lib_id, value, fp, pins, lcsc="", mpn="", note="", pos=None, side="F", fp_rot=0, dnp=False):
        self.ref, self.lib_id, self.value, self.fp, self.pinmap = ref, lib_id, value, fp, pins
        self.lcsc, self.mpn, self.note, self.pos, self.side, self.fp_rot, self.dnp = lcsc, mpn, note, pos, side, fp_rot, dnp
        self.uuid, self.datasheet, self.in_bom = "", "", True
def _rot(px, py, r):
    c, s = round(math.cos(math.radians(r))), round(math.sin(math.radians(r)))
    return px * c - py * s, px * s + py * c
OUTDIR = {0: (-1, 0), 90: (0, -1), 180: (1, 0), 270: (0, 1)}
GRID = 1.27
PAPERS = {"A4": (297, 210), "A3": (420, 297)}
SYMBOL_NETS = {"GND": "power:GND", "+3V3": "power:+3V3", "VBAT": "power:+BATT", "VDD": "power:VDD"}
CHAR_W, TEXT_H = 0.95, 1.1
FONT = 1.27
SUPPLY_TEXT = 3.4
Pt = Tuple[float, float]
Box = Tuple[float, float, float, float]
def board_net(net: str) -> str:
    return net if net in SYMBOL_NETS else "/" + net
def _mm(v: float) -> float:
    return round(v * GRID, 4)
class Placed:
    def __init__(self, part: Part, x: float, y: float, rot: int, mirror: bool, ref_at: Optional[Tuple[float, float, str]],
                 val_at: Optional[Tuple[float, float, str]], show_value: bool):
        self.part, self.x, self.y, self.rot, self.mirror = part, x, y, rot, mirror
        self.show_value = show_value
        self.lib, raw = lib_symbol(part.lib_id)
        self.pins: Dict[str, Tuple[Pt, Pt]] = {}
        for num, _, _, px, py, ang in raw:
            out = OUTDIR[ang]
            self.pins[num] = (self.at(px / GRID, py / GRID), self.turn(float(out[0]), float(out[1])))
        xs, ys = [], []
        for gx, gy in _outline(self.lib):
            sx, sy = self.at(gx / GRID, gy / GRID)
            xs.append(sx); ys.append(sy)
        self.body: Box = (min(xs), min(ys), max(xs), max(ys)) if xs else (x - 1, y - 1, x + 1, y + 1)
        self.ref_at, self.val_at = self.fields(ref_at, val_at)
    def turn(self, px: float, py: float) -> Pt:
        rx, ry = _rot(px, py, self.rot)
        return (-rx if self.mirror else rx), -ry
    def at(self, px: float, py: float) -> Pt:
        tx, ty = self.turn(px, py)
        return round(self.x + tx, 3), round(self.y + ty, 3)
    def fields(self, ref_at, val_at):
        x0, y0, x1, y1 = self.body
        upright = self.pins and all(abs(d[0]) < 0.5 for _, d in self.pins.values())
        if upright:
            r, v = (x1 + 1, self.y - 1, "left"), (x1 + 1, self.y + 1, "left")
        else:
            r, v = (self.x, y0 - 1.2, "center"), (self.x, y1 + 1.2, "center")
        place = lambda o, d: (self.x + o[0], self.y + o[1], o[2]) if o else d
        return place(ref_at, r), place(val_at, v)
def _outline(lib) -> List[Pt]:
    pts: List[Pt] = []
    def walk(e):
        for q in e:
            if not isinstance(q, list) or not q:
                continue
            if q[0] in ("rectangle", "arc"):
                pts.extend((float(find1(q, k)[1]), float(find1(q, k)[2])) for k in ("start", "end"))
            elif q[0] == "circle":
                c, r = find1(q, "center"), float(find1(q, "radius")[1])
                pts.extend((float(c[1]) + sx * r, float(c[2]) + sy * r) for sx, sy in ((-1, -1), (1, 1)))
            elif q[0] == "polyline":
                pts.extend((float(p[1]), float(p[2])) for p in find(find1(q, "pts"), "xy"))
            elif q[0] == "symbol":
                walk(q)
    walk(lib)
    return pts
class Drawing:
    """Schematic drawing on a 1.27 mm grid. The parts' pin maps own the netlist; wires here only draw it, and check_netlist.py proves they agree."""
    def __init__(self, paper: str, parts: List[Part]):
        self.paper = paper
        self.parts = {p.ref: p for p in parts}
        self.placed: Dict[str, Placed] = {}
        self.wires: List[Tuple[Pt, Pt]] = []
        self.labels: List[Tuple[str, Pt, str]] = []
        self.symbols: List[Tuple[str, Pt]] = []
        self.flags: List[Pt] = []
        self.frames: List[Tuple[str, Box]] = []
        self.notes: List[Tuple[str, Pt]] = []
        self.wired: Set[Pt] = set()
    def put(self, ref: str, x: float, y: float, rot: int = 0, mirror: bool = False, ref_at=None, val_at=None, show_value: bool = True) -> None:
        if ref in self.placed:
            raise SystemExit(f"{ref} drawn twice")
        self.placed[ref] = Placed(self.parts[ref], x, y, rot, mirror, ref_at, val_at, show_value)
    def pin(self, name: str) -> Pt:
        ref, num = name.split(".")
        return self.placed[ref].pins[num][0]
    def wire(self, *path: Union[str, Pt]) -> None:
        pts: List[Pt] = []
        for q in path:
            p = self.pin(q) if isinstance(q, str) else q
            if isinstance(q, str):
                self.wired.add(p)
            if pts and pts[-1][0] != p[0] and pts[-1][1] != p[1]:
                pts.append((p[0], pts[-1][1]))
            pts.append(p)
        self.wires += [(a, b) for a, b in zip(pts, pts[1:]) if a != b]
    def label(self, net: str, x: float, y: float, side: str = "r") -> None:
        self.labels.append((net, (x, y), side))
    def supply(self, net: str, x: float, y: float) -> None:
        self.symbols.append((net, (x, y)))
    def flag(self, x: float, y: float) -> None:
        self.flags.append((x, y))
    def frame(self, title: str, x0: float, y0: float, x1: float, y1: float) -> None:
        self.frames.append((title, (x0, y0, x1, y1)))
    def note(self, lines: List[str], x: float, y: float) -> None:
        self.notes += [(t, (x, y + 2.4 * i)) for i, t in enumerate(lines)]
    def finish(self) -> List[Pt]:
        """Give every pin without a wire a supply symbol, a net label or a no-connect mark; return the no-connect points."""
        lost = sorted(set(self.parts) - set(self.placed))
        if lost:
            raise SystemExit("not drawn: " + ", ".join(lost))
        ncs: List[Pt] = []
        nets: Dict[Pt, Optional[str]] = {}
        for ref, pl in self.placed.items():
            for num, (p, (dx, dy)) in pl.pins.items():
                if num not in pl.part.pinmap:
                    raise SystemExit(f"{ref} pin {num} not assigned")
                net = pl.part.pinmap[num]
                if p in nets:
                    if nets[p] != net:
                        raise SystemExit(f"{ref}.{num} sits on a pin of another net")
                    continue
                nets[p] = net
                if net is None:
                    ncs.append(p)
                elif p not in self.wired:
                    self._terminate(net, p, dx, dy)
        return ncs
    def _terminate(self, net: str, p: Pt, dx: float, dy: float) -> None:
        end = (p[0] + 2 * dx, p[1] + 2 * dy)
        if net in SYMBOL_NETS:
            up = net != "GND"
            if dy == (-1 if up else 1):
                self.symbols.append((net, p))
                return
            self.wires.append((p, end))
            self.symbols.append((net, end))
            return
        if dy:
            raise SystemExit(f"{net}: vertical pin at {p} needs a drawn wire")
        self.wires.append((p, end))
        self.labels.append((net, end, "r" if dx > 0 else "l"))
    def junctions(self) -> List[Pt]:
        count: Dict[Pt, int] = {}
        ends = [e for w in self.wires for e in w]
        for e in ends:
            count[e] = count.get(e, 0) + 1
        for pl in self.placed.values():
            for p in {q for q, _ in pl.pins.values()}:
                count[p] = count.get(p, 0) + 1
        for p in [s[1] for s in self.symbols] + self.flags:
            count[p] = count.get(p, 0) + 1
        for p in count:
            count[p] += sum(2 for a, b in self.wires if p not in (a, b) and _on(p, a, b))
        return sorted(p for p, n in count.items() if n >= 3)
    def text_boxes(self) -> List[Tuple[str, Box]]:
        out: List[Tuple[str, Box]] = []
        def add(name: str, text: str, x: float, y: float, just: str, dy: float = 0.0) -> None:
            w = len(text) * CHAR_W
            x0 = {"left": x, "right": x - w, "center": x - w / 2}[just]
            out.append((name, (x0, y + dy - TEXT_H / 2, x0 + w, y + dy + TEXT_H / 2)))
        for ref, pl in self.placed.items():
            add(f"{ref} reference", ref, *pl.ref_at)
            if pl.show_value:
                add(f"{ref} value", pl.part.value, *pl.val_at)
        for net, (x, y), side in self.labels:
            add(f"label {net} at {x:g},{y:g}", net, x, y, "left" if side == "r" else "right", -0.75)
        for net, (x, y) in self.symbols:
            add(f"{net} symbol at {x:g},{y:g}", net, x, y + (SUPPLY_TEXT if net == "GND" else -SUPPLY_TEXT), "center")
        for text, (x, y) in self.notes:
            add(f"note {text[:20]!r}", text, x, y, "left")
        return out
    def check(self) -> None:
        """Fail when text sits on text, on a symbol or across a wire, when symbols overlap, or when anything leaves its frame."""
        bad: List[str] = []
        texts = self.text_boxes()
        bodies = [(r, pl.body) for r, pl in self.placed.items()]
        for i, (na, a) in enumerate(texts):
            bad += [f"{na} over {nb}" for nb, b in texts[i + 1:] if _hit(a, b)]
            bad += [f"{na} over {r}" for r, b in bodies if _hit(a, b)]
            bad += [f"{na} over the wire {p}-{q}" for p, q in self.wires if _hit(a, (min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])))]
        for i, (ra, a) in enumerate(bodies):
            bad += [f"{ra} over {rb}" for rb, b in bodies[i + 1:] if _hit(a, b)]
        for name, b in texts + bodies:
            inside = any(f[0] <= b[0] and f[1] <= b[1] and b[2] <= f[2] and b[3] <= f[3] for _, f in self.frames)
            if not inside and not name.startswith("note"):
                bad.append(f"{name} outside every frame")
        w, h = PAPERS[self.paper]
        for name, b in texts + [(t, f) for t, f in self.frames]:
            if min(b[0], b[1]) < 10 or b[2] > w / GRID - 10 or b[3] > h / GRID - 10 or (b[2] > (w - 118) / GRID and b[3] > (h - 42) / GRID):
                bad.append(f"{name} off the sheet or on the title block")
        if bad:
            raise SystemExit("drawing problems:\n  " + "\n  ".join(bad))
def _on(p: Pt, a: Pt, b: Pt) -> bool:
    return (a[0] == b[0] == p[0] and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])) or (a[1] == b[1] == p[1] and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]))
def _hit(a: Box, b: Box) -> bool:
    return a[0] < b[2] - 0.01 and b[0] < a[2] - 0.01 and a[1] < b[3] - 0.01 and b[1] < a[3] - 0.01
def _effects(size: float = FONT, just: str = "center", bold: bool = False, hide: bool = False, bottom: bool = False):
    font = [Sym("font"), [Sym("size"), size, size]] + ([[Sym("bold"), Sym("yes")]] if bold else [])
    words = [w for w in (just if just != "center" else "", "bottom" if bottom else "") if w]
    return [Sym("effects"), font] + ([[Sym("justify")] + [Sym(w) for w in words]] if words else []) + ([[Sym("hide"), Sym("yes")]] if hide else [])
def write_schematic(path: str, project: str, title: str, d: Drawing, rev: str, date: str) -> str:
    uid = lambda *k: str(uuid.uuid5(NS, "/".join([project] + [str(x) for x in k])))
    root = uid("root")
    ncs = d.finish()
    d.check()
    items, libsyms = [], {}
    for t, (x0, y0, x1, y1) in d.frames:
        items.append([Sym("rectangle"), [Sym("start"), _mm(x0), _mm(y0)], [Sym("end"), _mm(x1), _mm(y1)],
                      [Sym("stroke"), [Sym("width"), 0.2], [Sym("type"), Sym("dash")]], [Sym("fill"), [Sym("type"), Sym("none")]], [Sym("uuid"), uid("frame", t)]])
        items.append([Sym("text"), t, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), _mm(x0 + 1.5), _mm(y0 + 3), 0],
                      _effects(2.0, "left", bold=True, bottom=True), [Sym("uuid"), uid("title", t)]])
    for i, (t, (x, y)) in enumerate(d.notes):
        items.append([Sym("text"), t, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), _mm(x), _mm(y), 0], _effects(FONT, "left"), [Sym("uuid"), uid("note", i)]])
    for i, (a, b) in enumerate(d.wires):
        items.append([Sym("wire"), [Sym("pts"), [Sym("xy"), _mm(a[0]), _mm(a[1])], [Sym("xy"), _mm(b[0]), _mm(b[1])]],
                      [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]], [Sym("uuid"), uid("wire", i)]])
    for i, p in enumerate(d.junctions()):
        items.append([Sym("junction"), [Sym("at"), _mm(p[0]), _mm(p[1])], [Sym("diameter"), 0], [Sym("color"), 0, 0, 0, 0], [Sym("uuid"), uid("junction", i)]])
    for i, p in enumerate(ncs):
        items.append([Sym("no_connect"), [Sym("at"), _mm(p[0]), _mm(p[1])], [Sym("uuid"), uid("nc", i)]])
    for i, (net, (x, y), side) in enumerate(d.labels):
        items.append([Sym("label"), net, [Sym("at"), _mm(x), _mm(y), 0 if side == "r" else 180], _effects(FONT, "left" if side == "r" else "right", bottom=True),
                      [Sym("uuid"), uid("label", i)]])
    marks = [(f"#PWR{i + 1:02d}", SYMBOL_NETS[net], net, at) for i, (net, at) in enumerate(d.symbols)]
    marks += [(f"#FLG{i + 1:02d}", "power:PWR_FLAG", "PWR_FLAG", at) for i, at in enumerate(d.flags)]
    for ref, lib_id, value, (x, y) in marks:
        pl = Placed(Part(ref, lib_id, value, "", {}), x, y, 0, False, (0, 0, "center"), (0, SUPPLY_TEXT if value == "GND" else -SUPPLY_TEXT, "center"), value != "PWR_FLAG")
        items.append(_symbol(pl, uid, project, root, power=True))
        libsyms[lib_id] = pl.lib
    for pl in d.placed.values():
        items.append(_symbol(pl, uid, project, root))
        libsyms[pl.part.lib_id] = pl.lib
    doc = [Sym("kicad_sch"), [Sym("version"), Sym("20250114")], [Sym("generator"), "eeschema"], [Sym("generator_version"), "9.0"],
           [Sym("uuid"), root], [Sym("paper"), d.paper],
           [Sym("title_block"), [Sym("title"), title], [Sym("date"), date], [Sym("rev"), rev],
            [Sym("company"), "Constructors"], [Sym("comment"), 1, "Generated by pcb/gen.py: edit the generator, not this file"]],
           [Sym("lib_symbols")] + [libsyms[k] for k in sorted(libsyms)]] + items + [
           [Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]], [Sym("embedded_fonts"), Sym("no")]]
    with open(path, "w") as f:
        f.write(dump(doc) + "\n")
    return root
def _symbol(pl: Placed, uid, project: str, root: str, power: bool = False):
    p = pl.part
    p.uuid = uid("symbol", p.ref)
    sym = [Sym("symbol"), [Sym("lib_id"), p.lib_id], [Sym("at"), _mm(pl.x), _mm(pl.y), pl.rot]] + ([[Sym("mirror"), Sym("y")]] if pl.mirror else []) + [
           [Sym("unit"), 1], [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes" if p.in_bom and not power else "no")],
           [Sym("on_board"), Sym("no" if power else "yes")], [Sym("dnp"), Sym("yes" if p.dnp else "no")], [Sym("uuid"), p.uuid]]
    flip = pl.mirror != (pl.rot in (90, 180))
    swap = {"left": "right", "right": "left"} if flip else {}
    angle = 90 if pl.rot in (90, 270) else 0
    shown = {"Reference": (p.ref, pl.ref_at, power), "Value": (p.value, pl.val_at, not pl.show_value)}
    for k, (text, (x, y, just), hide) in shown.items():
        sym.append([Sym("property"), k, text, [Sym("at"), _mm(x), _mm(y), angle], _effects(FONT, swap.get(just, just), hide=hide)])
    for k, v in (("Footprint", p.fp), ("Datasheet", p.datasheet), ("LCSC", p.lcsc), ("MPN", p.mpn)):
        sym.append([Sym("property"), k, v, [Sym("at"), _mm(pl.x), _mm(pl.y), 0], _effects(FONT, hide=True)])
    for num in pl.pins:
        sym.append([Sym("pin"), num, [Sym("uuid"), uid("pin", p.ref, num)]])
    sym.append([Sym("instances"), [Sym("project"), project, [Sym("path"), "/" + root, [Sym("reference"), p.ref], [Sym("unit"), 1]]]])
    return sym
POWER_NETS = ["VBAT", "BAT_IN", "PSRC", "VIN_LDO", "CELL1P", "CELL2P", "MOT_L_A", "MOT_L_B", "MOT_R_A", "MOT_R_B", "MOT_AUX_A", "MOT_AUX_B",
              "ISEN1A", "ISEN1B", "ISEN2A", "BAT_SW"]
def write_project(d, name):
    with open(os.path.join(d, name + ".kicad_pro"), "w") as f:
        json.dump({"meta": {"filename": name + ".kicad_pro", "version": 1},
                   "board": {"design_settings": {"rules": {"min_clearance": 0.127, "min_track_width": 0.127, "min_via_diameter": 0.45,
                                                           "min_through_hole_diameter": 0.3, "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3}}},
                   "net_settings": {"meta": {"version": 4}, "classes": [
                       {"name": "Default", "clearance": 0.127, "track_width": 0.15, "via_diameter": 0.6, "via_drill": 0.3,
                        "diff_pair_gap": 0.25, "diff_pair_width": 0.2, "wire_width": 6, "bus_width": 12, "priority": 2147483647},
                       {"name": "Power", "clearance": 0.15, "track_width": 0.3, "via_diameter": 0.6, "via_drill": 0.3,
                        "diff_pair_gap": 0.25, "diff_pair_width": 0.2, "wire_width": 6, "bus_width": 12, "priority": 0}],
                       "netclass_patterns": [{"netclass": "Power", "pattern": board_net(n)} for n in POWER_NETS]}},
                  f, indent=2)
    with open(os.path.join(d, "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table (version 7)\n  (lib (name "rokenbox")(type "KiCad")(uri "${KIPRJMOD}/../lib/rokenbox.pretty")(options "")(descr "project footprints"))\n)\n')
    with open(os.path.join(d, "sym-lib-table"), "w") as f:
        f.write('(sym_lib_table (version 7)\n  (lib (name "rokenbox")(type "KiCad")(uri "${KIPRJMOD}/../lib/rokenbox.kicad_sym")(options "")(descr "project symbols"))\n)\n')
