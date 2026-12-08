"""Generate KiCad 9 schematic (.kicad_sch) + project files from a python netlist description."""
import os, re, uuid, math, json
from sexpr import parse, dump, find, find1, Sym, q
SYMDIR = "/usr/share/kicad/symbols"
HERE = os.path.dirname(os.path.abspath(__file__))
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
def write_schematic(path, project, title, parts, flags, paper="A2", paper_w=594, paper_h=420, notes=()):
    root = U()
    libsyms, items = {}, []
    # layout: flow placement
    x0, y0, x, y, rowh = 20.0, 30.0, 20.0, 30.0, 0
    placed = []
    allparts = list(parts) + [Part(f"#FLG{i+1:02d}", "power:PWR_FLAG", "PWR_FLAG", "", {"1": n}) for i, n in enumerate(flags)]
    for p in allparts:
        s, pins = lib_symbol(p.lib_id)
        libsyms[p.lib_id] = s
        pts = []
        for num, nm, et, px, py, ang in pins:
            rx, ry = _rot(px, py, p.rot)
            pts.append((num, rx, ry, (ang + p.rot) % 360))
        lab = max([len(str(p.pinmap.get(n) or "")) for n, *_ in pts] + [3]) * 1.15 + 4
        xs = [a[1] for a in pts] + [0]; ys = [a[2] for a in pts] + [0]
        wl = -min(xs) + (lab if any(a[3] == 0 for a in pts) else 4) + 2
        wr = max(xs) + (lab if any(a[3] == 180 for a in pts) else 4) + 2
        ht = max(ys) + (lab if any(a[3] == 270 for a in pts) else 6)
        hb = -min(ys) + (lab if any(a[3] == 90 for a in pts) else 6)
        w = max(wl + wr, 30); h = ht + hb
        if x + w > paper_w - 15:
            x = x0; y += rowh + 6; rowh = 0
        X, Y = _snap(x + wl), _snap(y + ht)
        placed.append((p, s, pts, X, Y))
        x += w + 4; rowh = max(rowh, h)
    if y + rowh > paper_h - 20:
        raise SystemExit(f"schematic overflow ({y+rowh:.0f} mm) - use bigger paper")
    pins_used = {}
    for p, s, pts, X, Y in placed:
        props = [("Reference", p.ref), ("Value", p.value), ("Footprint", p.fp), ("Datasheet", ""),
                 ("LCSC", p.lcsc), ("MPN", p.mpn)]
        isflag = p.ref.startswith("#")
        sx = [a[1] for a in pts] or [0]
        sym = [Sym("symbol"), [Sym("lib_id"), p.lib_id], [Sym("at"), X, Y, p.rot], [Sym("unit"), 1],
               [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("no" if isflag or not getattr(p, "in_bom", True) else "yes")],
               [Sym("on_board"), Sym("no" if isflag else "yes")], [Sym("dnp"), Sym("yes" if p.dnp else "no")], [Sym("uuid"), p.uuid]]
        for i, (k, v) in enumerate(props):
            hide = k not in ("Reference", "Value") or isflag and k == "Reference"
            if k in ("Reference", "Value"):
                ax = X + max(sx) + 1.5 if p.rot in (90, 270) or p.lib_id.endswith((":R", ":C")) else X
                ay = Y - 3.0 - 2.0 * (1 - i) if not p.lib_id.endswith((":R", ":C")) else Y - 2.6 + 2.6 * i - 1.3
                if p.lib_id.endswith((":R", ":C")):
                    ax, ay = X, Y - 2.4 + 4.8 * i if p.rot in (90, 270) else Y
                if p.lib_id.startswith("rokenbox:"):
                    ax, ay = X, Y - 34 - 2.5 * i
                if p.lib_id.startswith(("Driver_Motor", "Regulator")):
                    ax, ay = X + 2.54, Y - (20 + 2.5 * i if "Driver" in p.lib_id else 8 + 2.5 * i)
                eff = [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]]
                if hide: eff.append([Sym("hide"), Sym("yes")])
                sym.append([Sym("property"), k, v, [Sym("at"), ax, ay, 0], eff])
            else:
                sym.append([Sym("property"), k, v, [Sym("at"), X, Y, 0], [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]], [Sym("hide"), Sym("yes")]]])
        for num, *_ in pts:
            sym.append([Sym("pin"), num, [Sym("uuid"), U()]])
        sym.append([Sym("instances"), [Sym("project"), project, [Sym("path"), "/" + root, [Sym("reference"), p.ref], [Sym("unit"), 1]]]])
        items.append(sym)
        for num, rx, ry, ang in pts:
            px, py = round(X + rx, 4), round(Y - ry, 4)
            if num not in p.pinmap:
                raise SystemExit(f"{p.ref} pin {num} not assigned")
            net = p.pinmap[num]
            key = (px, py)
            if key in pins_used:
                if pins_used[key] != net:
                    raise SystemExit(f"stacked pin conflict {p.ref}.{num}")
                continue
            pins_used[key] = net
            if net is None:
                items.append([Sym("no_connect"), [Sym("at"), px, py], [Sym("uuid"), U()]])
                continue
            dx, dy = OUTDIR[ang]
            ex, ey = round(px + dx * 2.54, 4), round(py - dy * 2.54, 4)
            items.append([Sym("wire"), [Sym("pts"), [Sym("xy"), px, py], [Sym("xy"), ex, ey]],
                          [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]], [Sym("uuid"), U()]])
            la = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
            just = [Sym("justify"), Sym("left" if la in (0, 270) else "right"), Sym("bottom")]
            items.append([Sym("label"), net, [Sym("at"), ex, ey, la], [Sym("fields_autoplaced"), Sym("yes")],
                          [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]], just], [Sym("uuid"), U()]])
    ny = paper_h - 12 - 4 * len(notes)
    for n in notes:
        items.append([Sym("text"), n, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), 20, ny, 0],
                      [Sym("effects"), [Sym("font"), [Sym("size"), 1.8, 1.8]], [Sym("justify"), Sym("left"), Sym("bottom")]], [Sym("uuid"), U()]])
        ny += 4
    doc = [Sym("kicad_sch"), [Sym("version"), Sym("20250114")], [Sym("generator"), "eeschema"], [Sym("generator_version"), "9.0"],
           [Sym("uuid"), root], [Sym("paper"), paper],
           [Sym("title_block"), [Sym("title"), title], [Sym("date"), "2026-12-04"], [Sym("rev"), "v0 (first pass, unrouted)"],
            [Sym("company"), "Rokenbox-style RC system"]],
           [Sym("lib_symbols")] + list(libsyms.values())] + items + [
           [Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]], [Sym("embedded_fonts"), Sym("no")]]
    with open(path, "w") as f:
        f.write(dump(doc) + "\n")
    return root
POWER_NETS = ["VBAT", "BAT_IN", "PSRC", "MOT_L_A", "MOT_L_B", "MOT_R_A", "MOT_R_B", "FRONT_MA", "FRONT_MB", "REAR_MA", "REAR_MB",
              "ISEN1A", "ISEN1B", "ISEN2A", "ISEN2B", "BAT_SW"]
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
