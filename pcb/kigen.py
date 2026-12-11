"""Generate a KiCad 9 schematic (.kicad_sch) + project files from a python netlist description."""
import os, re, uuid, math, json
from sexpr import parse, dump, find, find1, Sym
HERE = os.path.dirname(os.path.abspath(__file__))
KICAD_SHARE = next((d for d in (os.environ.get("KICAD_SHARE", ""), "/usr/share/kicad", "/Applications/KiCad/KiCad.app/Contents/SharedSupport")
                    if d and os.path.isdir(os.path.join(d, "symbols"))), "/usr/share/kicad")
SYMDIR = os.path.join(KICAD_SHARE, "symbols")
NS = uuid.UUID("6f1c2b0e-6a43-4c1e-9a55-2f3d6c0b9e11")
_libcache = {}
def U():
    return str(uuid.uuid4())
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
    def __init__(self, ref, lib_id, value, fp, pins, lcsc="", mpn="", note="", rot=0, pos=None, side="F", fp_rot=0, dnp=False):
        self.ref, self.lib_id, self.value, self.fp, self.pinmap = ref, lib_id, value, fp, pins
        self.lcsc, self.mpn, self.note, self.rot, self.pos, self.side, self.fp_rot, self.dnp = lcsc, mpn, note, rot, pos, side, fp_rot, dnp
        self.uuid = U()
def _rot(px, py, r):
    c, s = round(math.cos(math.radians(r))), round(math.sin(math.radians(r)))
    return px * c - py * s, px * s + py * c
def _snap(v, g=1.27):
    return round(round(v / g) * g, 4)
OUTDIR = {0: (-1, 0), 90: (0, -1), 180: (1, 0), 270: (0, 1)}  # lib pin angle -> outward dir (lib frame, y up)
PAPERS = [("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594)]
def _footprint_box(pts, pinmap):
    lab = max([len(str(pinmap.get(n) or "")) for n, *_ in pts] + [3]) * 1.15 + 4
    xs = [a[1] for a in pts] + [0]; ys = [a[2] for a in pts] + [0]
    wl = -min(xs) + (lab if any(a[3] == 0 for a in pts) else 4) + 2
    wr = max(xs) + (lab if any(a[3] == 180 for a in pts) else 4) + 2
    ht = max(ys) + (lab if any(a[3] == 270 for a in pts) else 6)
    hb = -min(ys) + (lab if any(a[3] == 90 for a in pts) else 6)
    return wl, max(wl + wr, 30), ht, ht + hb
def _flow(entries, width):
    x, y, rowh, out, used_w = 0.0, 0.0, 0.0, [], 0.0
    for p, s, pts in entries:
        wl, w, ht, h = _footprint_box(pts, p.pinmap)
        if x > 0 and x + w > width:
            x = 0.0; y += rowh + 4; rowh = 0.0
        out.append((p, s, pts, x + wl, y + ht))
        x += w + 2; rowh = max(rowh, h); used_w = max(used_w, x)
    return out, used_w, y + rowh
def write_schematic(path, project, title, parts, flags, groups, notes=(), rev="", date=""):
    uid = lambda *k: str(uuid.uuid5(NS, "/".join([project] + [str(x) for x in k])))
    root = uid("root")
    libsyms, items = {}, []
    allparts = list(parts) + [Part(f"#FLG{i+1:02d}", "power:PWR_FLAG", "PWR_FLAG", "", {"1": n}) for i, n in enumerate(flags)]
    for p in allparts:
        p.uuid = uid("symbol", p.ref)
        if not getattr(p, "group", None):
            p.group = groups[0][0]
    blocks = []
    for key, gtitle, width in groups:
        entries = []
        for p in allparts:
            if p.group != key:
                continue
            s, pins = lib_symbol(p.lib_id)
            libsyms[p.lib_id] = s
            entries.append((p, s, [(num, *_rot(px, py, p.rot), (ang + p.rot) % 360) for num, nm, et, px, py, ang in pins]))
        if not entries:
            continue
        placed, w, h = _flow(entries, width)
        blocks.append((key, gtitle, placed, max(w, len(gtitle) * 2.2), h))
    PAD, HEAD, GAP, MARGIN = 4.0, 8.0, 8.0, 15.0
    for paper, paper_w, paper_h in PAPERS:
        x, y, rowh, layout = MARGIN, MARGIN + 10, 0.0, []
        for b in blocks:
            bw, bh = b[3] + 2 * PAD, b[4] + 2 * PAD + HEAD
            if x > MARGIN and x + bw > paper_w - MARGIN:
                x = MARGIN; y += rowh + GAP; rowh = 0.0
            layout.append((b, x, y, bw, bh)); x += bw + GAP; rowh = max(rowh, bh)
        bottom = y + rowh
        if x <= paper_w - MARGIN + GAP and bottom + 14 + 4.5 * len(notes) + MARGIN <= paper_h:
            break
    else:
        raise SystemExit(f"schematic overflow on {paper}")
    pins_used = {}
    for (key, gtitle, placed, _, _), bx, by, bw, bh in layout:
        items.append([Sym("rectangle"), [Sym("start"), _snap(bx), _snap(by)], [Sym("end"), _snap(bx + bw), _snap(by + bh)],
                      [Sym("stroke"), [Sym("width"), 0.3], [Sym("type"), Sym("dash")]], [Sym("fill"), [Sym("type"), Sym("none")]], [Sym("uuid"), uid("block", key)]])
        items.append([Sym("text"), gtitle, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), _snap(bx + PAD), _snap(by + PAD + 3), 0],
                      [Sym("effects"), [Sym("font"), [Sym("size"), 2.5, 2.5], [Sym("bold"), Sym("yes")]], [Sym("justify"), Sym("left"), Sym("bottom")]],
                      [Sym("uuid"), uid("title", key)]])
        for p, s, pts, lx, ly in placed:
            X, Y = _snap(bx + PAD + lx), _snap(by + PAD + HEAD + ly)
            _place(items, pins_used, uid, project, root, p, pts, X, Y)
    ny = bottom + 14
    for i, n in enumerate(notes):
        items.append([Sym("text"), n, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), MARGIN, _snap(ny), 0],
                      [Sym("effects"), [Sym("font"), [Sym("size"), 1.8, 1.8]], [Sym("justify"), Sym("left"), Sym("bottom")]], [Sym("uuid"), uid("note", i)]])
        ny += 4.5
    doc = [Sym("kicad_sch"), [Sym("version"), Sym("20250114")], [Sym("generator"), "eeschema"], [Sym("generator_version"), "9.0"],
           [Sym("uuid"), root], [Sym("paper"), paper],
           [Sym("title_block"), [Sym("title"), title], [Sym("date"), date], [Sym("rev"), rev],
            [Sym("company"), "Constructors"], [Sym("comment"), 1, "Generated by pcb/gen.py: edit the generator, not this file"]],
           [Sym("lib_symbols")] + [libsyms[k] for k in sorted(libsyms)]] + items + [
           [Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]], [Sym("embedded_fonts"), Sym("no")]]
    with open(path, "w") as f:
        f.write(dump(doc) + "\n")
    return root
def _place(items, pins_used, uid, project, root, p, pts, X, Y):
    isflag = p.ref.startswith("#")
    props = [("Reference", p.ref), ("Value", p.value), ("Footprint", p.fp), ("Datasheet", getattr(p, "datasheet", "")),
             ("LCSC", p.lcsc), ("MPN", p.mpn)]
    sx = [a[1] for a in pts] or [0]
    sym = [Sym("symbol"), [Sym("lib_id"), p.lib_id], [Sym("at"), X, Y, p.rot], [Sym("unit"), 1],
           [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("no" if isflag or not getattr(p, "in_bom", True) else "yes")],
           [Sym("on_board"), Sym("no" if isflag else "yes")], [Sym("dnp"), Sym("yes" if p.dnp else "no")], [Sym("uuid"), p.uuid]]
    for i, (k, v) in enumerate(props):
        if k in ("Reference", "Value"):
            hide = isflag and k == "Reference"
            if p.lib_id.endswith((":R", ":C", ":C_Polarized", ":L")):
                ax, ay = (X + max(sx) + 1.5, Y - 1.3 + 2.6 * i) if p.rot in (0, 180) else (X, Y - 2.4 + 4.8 * i)
            elif p.lib_id.startswith("rokenbox:"):
                ax, ay = X, Y - 34 - 2.5 * i
            elif p.lib_id.startswith("Driver_Motor"):
                ax, ay = X + 8, Y + 15 + 2.5 * i
            elif p.lib_id.startswith("Regulator"):
                ax, ay = X + 2.54, Y - 8 - 2.5 * i
            elif p.lib_id.startswith(("Motor:", "Transistor_FET:")):
                ax, ay = X + 4, Y - 1.3 + 2.6 * i
            else:
                ax, ay = X, Y - 5.0 + 2.0 * i
            eff = [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]]
            if hide:
                eff.append([Sym("hide"), Sym("yes")])
            sym.append([Sym("property"), k, v, [Sym("at"), _snap(ax, 0.01), _snap(ay, 0.01), 0], eff])
        else:
            sym.append([Sym("property"), k, v, [Sym("at"), X, Y, 0], [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]], [Sym("hide"), Sym("yes")]]])
    for num, *_ in pts:
        sym.append([Sym("pin"), num, [Sym("uuid"), uid("pin", p.ref, num)]])
    sym.append([Sym("instances"), [Sym("project"), project, [Sym("path"), "/" + root, [Sym("reference"), p.ref], [Sym("unit"), 1]]]])
    items.append(sym)
    for num, rx, ry, ang in pts:
        px, py = round(X + rx, 4), round(Y - ry, 4)
        if num not in p.pinmap:
            raise SystemExit(f"{p.ref} pin {num} not assigned")
        net = p.pinmap[num]
        if (px, py) in pins_used:
            if pins_used[(px, py)] != net:
                raise SystemExit(f"stacked pin conflict {p.ref}.{num}")
            continue
        pins_used[(px, py)] = net
        if net is None:
            items.append([Sym("no_connect"), [Sym("at"), px, py], [Sym("uuid"), uid("nc", p.ref, num)]])
            continue
        dx, dy = OUTDIR[ang]
        ex, ey = round(px + dx * 2.54, 4), round(py - dy * 2.54, 4)
        items.append([Sym("wire"), [Sym("pts"), [Sym("xy"), px, py], [Sym("xy"), ex, ey]],
                      [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]], [Sym("uuid"), uid("wire", p.ref, num)]])
        la = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
        just = [Sym("justify"), Sym("left" if la in (0, 270) else "right"), Sym("bottom")]
        items.append([Sym("label"), net, [Sym("at"), ex, ey, la], [Sym("fields_autoplaced"), Sym("yes")],
                      [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]], just], [Sym("uuid"), uid("label", p.ref, num)]])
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
                       "netclass_patterns": [{"netclass": "Power", "pattern": "/" + n} for n in POWER_NETS]}},
                  f, indent=2)
    with open(os.path.join(d, "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table (version 7)\n  (lib (name "rokenbox")(type "KiCad")(uri "${KIPRJMOD}/../lib/rokenbox.pretty")(options "")(descr "project footprints"))\n)\n')
    with open(os.path.join(d, "sym-lib-table"), "w") as f:
        f.write('(sym_lib_table (version 7)\n  (lib (name "rokenbox")(type "KiCad")(uri "${KIPRJMOD}/../lib/rokenbox.kicad_sym")(options "")(descr "project symbols"))\n)\n')
