import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S  # noqa: E402

MM = S.MM
CELL = S.LV["deck_l"]
LEVEL = S.LEVEL
T = S.LV["t"]
DIRS = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
NODE = 60.0
PITCH = S.LV["grid"]


def rotz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def surf(k):
    return T + LEVEL * k


class Pieces:
    def __init__(self):
        self.kit = S.Kit()
        self.n = 0
        meshes, _ = S.import_glb("kit", "kit_long")
        portal = list(S.META["kit"]["roles"]).index("portal")
        long = meshes.pop("kit_long_1_0")
        long.data.transform(Matrix.Translation((-portal * S.META["kit_pitch"] * MM, 0, 0)))
        for c in list(long.users_collection):
            c.objects.unlink(long)
        self.kit.src["long"] = long
        for o in meshes.values():
            bpy.data.objects.remove(o)

    def loose(self, role, at_m, rot=0.0, tilt=0.0):
        return self.put(role, Matrix.Translation(at_m) @ rotz(rot) @ Matrix.Rotation(math.radians(tilt), 4, "X"))

    def put(self, role, m):
        ob = self.kit.src[role].copy()
        ob.name = f"{role}_{self.n}"
        self.n += 1
        S.link(ob)
        ob.matrix_world = m
        return ob


class Grid:
    def __init__(self, pieces, at=(0.0, 0.0, 0.0), rot=0.0, name="grid"):
        self.p = pieces
        self.name = name
        self.m0 = Matrix.Translation(at) @ rotz(rot)
        self.decks = {}
        self.ramps = {}

    def world(self, i, j, k=0, dz=0.0):
        return self.m0 @ Vector((i * CELL * MM, j * CELL * MM, (surf(k) + dz) * MM))

    def put(self, role, x, y, z, h=0.0):
        return self.p.put(role, self.m0 @ Matrix.Translation((x * MM, y * MM, z * MM)) @ rotz(h))

    def deck(self, i, j, k):
        self.decks.setdefault((i, j), set()).add(k)
        return self

    def clear(self, i, j):
        self.decks.pop((i, j), None)
        self.ramps.pop((i, j), None)
        return self

    def area(self, i0, i1, j0, j1, k):
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                self.deck(i, j, k)
        return self

    def ramp(self, i, j, k, h):
        self.ramps[(i, j)] = (k, h)
        return self

    def run(self, i, j, k, h, n, down=False):
        di, dj = DIRS[h]
        for s in range(n):
            if down:
                self.ramp(i + s * di, j + s * dj, k - 1 - s, (h + 180) % 360)
            else:
                self.ramp(i + s * di, j + s * dj, k + s, h)
        return i + n * di, j + n * dj, k - n if down else k + n

    def height(self, x, y):
        cell = (round(x / CELL), round(y / CELL))
        r = self.ramps.get(cell)
        if r:
            k, h = r
            dx, dy = DIRS[h]
            u = (x - cell[0] * CELL) * dx + (y - cell[1] * CELL) * dy + CELL / 2
            return S.ramp_z(u, surf(k), surf(k + 1))
        d = self.decks.get(cell)
        return surf(max(d)) if d else 0.0

    def top(self, cell):
        r = self.ramps.get(cell)
        d = self.decks.get(cell)
        return r, (max(d) if d else None)

    def validate(self):
        bad = []
        for (i, j), (k, h) in self.ramps.items():
            di, dj = DIRS[h]
            for nb, need, end in (((i - di, j - dj), k, "low"), ((i + di, j + dj), k + 1, "high")):
                r, d = self.top(nb)
                ok = (d == need) or (r is not None and r[1] == h and (r[0] + 1 == need if end == "low" else r[0] == need)) or (end == "low" and need == 0 and r is None and d is None)
                if not ok:
                    bad.append(f"{self.name} ramp {(i, j)} k{k} h{h} {end} end meets {nb} ramp={r} deck={d}")
            d = self.decks.get((i, j))
            if d and max(d) >= k:
                bad.append(f"{self.name} ramp {(i, j)} k{k} has a deck at or above it: {sorted(d)}")
        for line in bad:
            print("WARN", line, flush=True)
        return bad

    def legs(self, cx, cy, pts, b, t, ground):
        if ground:
            for x, y in pts:
                self.put("foot", x, y, 0.0)
        lv = b
        while lv < t:
            step = 1 if (t - lv) % 2 else 2
            for x, y in pts:
                self.put(f"pylon_{step}", x, y, surf(lv))
            lv += step
            if lv < t:
                self.put("deck", cx, cy, surf(lv))

    def column(self, i, j):
        cx, cy = i * CELL, j * CELL
        corners = [(cx + sx * NODE, cy + sy * NODE) for sx in (-1, 1) for sy in (-1, 1)]
        r = self.ramps.get((i, j))
        tops = set(self.decks.get((i, j), ()))
        if r and r[0] > 0:
            tops.add(r[0] - 1)
        prev = None
        for t in sorted(tops):
            if prev is None:
                if t > 0:
                    self.legs(cx, cy, corners, 0, t, True)
            else:
                self.legs(cx, cy, corners, prev, t, False)
            self.put("deck", cx, cy, surf(t))
            prev = t
        if not r:
            return
        k, h = r
        dx, dy = DIRS[h]
        px, py = -dy, dx
        lo = [(cx - NODE * dx + s * NODE * px, cy - NODE * dy + s * NODE * py) for s in (-1, 1)]
        hi = [(cx + NODE * dx + s * NODE * px, cy + NODE * dy + s * NODE * py) for s in (-1, 1)]
        if k == 0:
            for x, y in hi:
                self.put("foot", x, y, 0.0)
                self.put("pylon_1", x, y, surf(0))
        else:
            for x, y in lo:
                self.put("pylon_1", x, y, surf(k - 1))
            for x, y in hi:
                self.put("pylon_2", x, y, surf(k - 1))
        self.put("ramp", cx - CELL / 2 * dx, cy - CELL / 2 * dy, surf(k), h)

    def build(self):
        self.validate()
        for cell in sorted(set(self.decks) | set(self.ramps)):
            self.column(*cell)
        return self

    def battlements(self, i0, i1, j0, j1, k, sides="nesw", gates=(), corners=True):
        x0, x1 = i0 * CELL - NODE, i1 * CELL + NODE
        y0, y1 = j0 * CELL - NODE, j1 * CELL + NODE
        z = surf(k)
        for (x, y), pair in (((x0, y0), "sw"), ((x1, y0), "se"), ((x0, y1), "nw"), ((x1, y1), "ne")):
            if corners and all(c in sides for c in pair):
                self.put("pylon_2", x, y, z)
        lines = {"s": ((x0, y0), (1, 0), (0, 1)), "n": ((x0, y1), (1, 0), (0, -1)), "w": ((x0, y0), (0, 1), (1, 0)), "e": ((x1, y0), (0, 1), (-1, 0))}
        for side in sides:
            (sx, sy), (ux, uy), (ix, iy) = lines[side]
            n = round(((x1 - x0) if ux else (y1 - y0)) / PITCH)
            free = []
            for q in range(1, n):
                x, y = sx + ux * q * PITCH, sy + uy * q * PITCH
                cell = (round((x + ix * NODE) / CELL), round((y + iy * NODE) / CELL))
                free.append(None if cell in gates else (x, y))
            last, q = "P", 0
            while q < len(free):
                a, b = free[q], (free[q + 1] if q + 1 < len(free) else None)
                if a is not None and last == "P" and b is not None:
                    self.put("long", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z, 0.0 if ux else 90.0)
                    last, q = "L", q + 2
                    continue
                if a is not None and last == "L":
                    self.put("pylon_2", a[0], a[1], z)
                last, q = "P", q + 1

    def plan(self):
        cells = set(self.decks) | set(self.ramps)
        i0, i1 = min(c[0] for c in cells), max(c[0] for c in cells)
        j0, j1 = min(c[1] for c in cells), max(c[1] for c in cells)
        arrows = {0: ">", 90: "^", 180: "<", 270: "v"}
        rows = []
        for j in range(j1, j0 - 1, -1):
            row = []
            for i in range(i0, i1 + 1):
                r, d = self.top((i, j))
                row.append(f"{arrows[r[1]]}{r[0]:<3d}" if r else (f"#{d:<3d}" if d is not None else " .  "))
            rows.append(f"{j:4d} " + "".join(row))
        print(f"{self.name} plan (x {i0}..{i1})", flush=True)
        print("\n".join(rows), flush=True)


def mat(name, hexc, rough=0.5, metal=0.0, coat=0.0):
    return S.MATS.principled(name, S.hex_lin(hexc), rough=rough, metal=metal, coat=coat)


def box(name, size_mm, loc_mm, m, bevel=0.0, rot=0.0):
    return S.box(name, tuple(v * MM for v in size_mm), tuple(v * MM for v in loc_mm), m, bevel=bevel * MM, rot=math.radians(rot))


def cyl(name, r, h, loc_mm, m, r2=None, segs=48, bevel=0.0):
    return S.cyl(name, r * MM, h * MM, tuple(v * MM for v in loc_mm), m, r2=None if r2 is None else r2 * MM, segs=segs, bevel=bevel * MM)


def ball(name, scale_mm, loc_mm, m, rot=(0, 0, 0)):
    return S.ellipsoid(name, tuple(v * MM for v in scale_mm), tuple(v * MM for v in loc_mm), m, rot=rot)


STATIC = []


def vehicle(name, at_m, rot=0.0, tag=None):
    meshes, _ = S.import_glb(name, tag or f"{name}_{len(bpy.data.objects)}")
    objs = list(meshes.values())
    lo, hi = S.bbox(objs)
    root = S.empty(f"{tag or name}_root")
    root.rotation_mode = "XYZ"
    for o in objs:
        o.parent = root
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    root.matrix_world = Matrix.Translation(at_m) @ rotz(rot) @ Matrix.Translation(-c)
    STATIC.append(root)
    return root


def lights(sky=1.3, sun_dir=(-0.6, 0.5, 0.55), sun_energy=5.0, sun_color=(1.0, 0.95, 0.88), fill=None):
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.82, 0.88, 0.97, 1)
    bg.inputs["Strength"].default_value = sky
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = sun_energy
    sun.angle = math.radians(4.0)
    sun.color = sun_color
    so = S.link(bpy.data.objects.new("sun", sun))
    d = Vector(sun_dir).normalized()
    so.rotation_mode = "QUATERNION"
    so.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
    for f in fill or ():
        loc, size, energy, color = f
        lt = bpy.data.lights.new("fill", "AREA")
        lt.shape = "RECTANGLE"
        lt.size, lt.size_y = size
        lt.energy = energy
        lt.color = color
        fo = S.link(bpy.data.objects.new("fill", lt))
        fo.location = loc
        fo.visible_camera = False
        fo.visible_glossy = False


def wall_with_windows(name, axis, at, span, height, thick, m, windows, frame_m):
    a0, a1 = span
    holes = sorted(windows)
    cuts = [a0]
    for w0, w1, _, _ in holes:
        cuts += [w0, w1]
    cuts.append(a1)

    def put(nm, c0, c1, z0, z1):
        if c1 - c0 < 1e-6 or z1 - z0 < 1e-6:
            return
        mid, ln = (c0 + c1) / 2, c1 - c0
        if axis == "x":
            S.box(nm, (ln, thick, z1 - z0), (mid, at, (z0 + z1) / 2), m)
        else:
            S.box(nm, (thick, ln, z1 - z0), (at, mid, (z0 + z1) / 2), m)

    for k in range(0, len(cuts), 2):
        put(f"{name}_solid_{k}", cuts[k], cuts[k + 1], 0.0, height)
    for n, (w0, w1, z0, z1) in enumerate(holes):
        put(f"{name}_sill_{n}", w0, w1, 0.0, z0)
        put(f"{name}_head_{n}", w0, w1, z1, height)
        for c in (w0, w1):
            put(f"{name}_jamb_{n}_{c}", c - 0.025, c + 0.025, z0, z1)
        for z in (z0, z1):
            if axis == "x":
                S.box(f"{name}_rail_{n}_{z}", (w1 - w0, 0.06, 0.05), ((w0 + w1) / 2, at, z), frame_m)
            else:
                S.box(f"{name}_rail_{n}_{z}", (0.06, w1 - w0, 0.05), (at, (w0 + w1) / 2, z), frame_m)
        mids = max(1, round((w1 - w0) / 0.9))
        for q in range(1, mids):
            c = w0 + (w1 - w0) * q / mids
            if axis == "x":
                S.box(f"{name}_mullion_{n}_{q}", (0.04, 0.06, z1 - z0), (c, at, (z0 + z1) / 2), frame_m)
            else:
                S.box(f"{name}_mullion_{n}_{q}", (0.06, 0.04, z1 - z0), (at, c, (z0 + z1) / 2), frame_m)


def camera(target_m, az, el, dist_m, lens, fstop, focus_m=None, shift=(0.0, 0.0)):
    cd = bpy.data.cameras.new("cam")
    cd.sensor_width = 36.0
    cd.sensor_fit = "HORIZONTAL"
    cd.lens = lens
    cd.clip_start = 0.01
    cd.clip_end = 60.0
    cd.shift_x, cd.shift_y = shift
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cam = S.link(bpy.data.objects.new("cam", cd))
    tg = Vector(target_m)
    a, e = math.radians(az), math.radians(el)
    pos = tg + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * dist_m
    cam.matrix_world = Matrix.LocRotScale(pos, (tg - pos).to_track_quat("-Z", "Y"), None)
    cd.dof.focus_distance = focus_m or dist_m
    bpy.context.scene.camera = cam
    return cam


def render(opts):
    sc = bpy.context.scene
    S.setup_render(opts["engine"], int(opts["pct"]), int(opts["samples"]), opts["out"], (1920, 1080, 1.0))
    sc.cycles.adaptive_threshold = 0.02 if opts["engine"] == "CYCLES" else 0.0
    if opts.get("save"):
        bpy.ops.wm.save_as_mainfile(filepath=opts["save"])
    os.makedirs(os.path.dirname(opts["out"]), exist_ok=True)
    bpy.ops.render.render(write_still=True)
