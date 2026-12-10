import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
MM = 0.001
TABLE_Z = 0.42
FPS = 24
random.seed(7)


def load_meta() -> dict:
    with open(os.path.join(CACHE, "meta.json")) as fh:
        return json.load(fh)


META = load_meta()
LV = META["levels"]
TOP1, TOP2, RAMP_RUN, LANDING = LV["top1"], LV["top2"], LV["ramp_run"], LV["landing"]


def srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h: str):
    h = h.lstrip("#")
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


PALETTE = {
    "#e3c99a": "ply", "#cfae78": "ply_dark", "#d9b77e": "ply", "#2f7fc1": "pla_blue", "#f2b705": "pla_yellow", "#3b4046": "pla_dark",
    "#3a3f47": "pla_dark", "#2b2b2b": "tpu", "#9aa1ab": "steel", "#f2f0e6": "nylon", "#c0392b": "motor", "#1e7a3c": "pcb", "#222831": "ic",
    "#39424e": "cell", "#d8eef7": "clear", "#29c45a": "led_g", "#ffb000": "led_a", "#e0402a": "led_r", "#1d1d1d": "silk", "#ff8c1a": "beacon",
    "#444444": "pla_dark", "#555555": "pla_dark", "#999999": "steel", "#f4efe4": "nylon",
}
PAL_LIN = [(hex_lin(h), k) for h, k in PALETTE.items()]


def nearest_kind(rgba) -> str:
    return min(PAL_LIN, key=lambda p: sum((a - b) ** 2 for a, b in zip(p[0][:3], rgba[:3])))[1]


class Mats:
    def __init__(self):
        self.cache = {}

    def principled(self, name, color, rough=0.5, metal=0.0, coat=0.0, spec=0.5):
        m = bpy.data.materials.new(name)
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Specular IOR Level"].default_value = spec
        return m

    def wood(self, name, light, dark, scale, char=None, rough=0.62, grain_axis="X", distortion=6.0):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        n, ln = nt.nodes, nt.links
        bsdf = n["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = rough
        tc = n.new("ShaderNodeTexCoord")
        noise = n.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale * 0.08
        noise.inputs["Detail"].default_value = 3.0
        ln.new(tc.outputs["Object"], noise.inputs["Vector"])
        wave = n.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = grain_axis
        wave.inputs["Scale"].default_value = scale
        wave.inputs["Distortion"].default_value = distortion
        wave.inputs["Detail"].default_value = 2.0
        ln.new(tc.outputs["Object"], wave.inputs["Vector"])
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = dark
        ramp.color_ramp.elements[1].color = light
        ramp.color_ramp.elements[0].position = 0.15
        ramp.color_ramp.elements[1].position = 0.85
        mix = n.new("ShaderNodeMath")
        mix.operation = "MULTIPLY_ADD"
        ln.new(wave.outputs["Fac"], mix.inputs[0])
        mix.inputs[1].default_value = 0.7
        ln.new(noise.outputs["Fac"], mix.inputs[2])
        ln.new(mix.outputs[0], ramp.inputs["Fac"])
        col = ramp.outputs["Color"]
        if char:
            attr = n.new("ShaderNodeAttribute")
            attr.attribute_name = "char"
            attr.attribute_type = "GEOMETRY"
            mx = n.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            ln.new(attr.outputs["Fac"], mx.inputs["Factor"])
            ln.new(col, mx.inputs[6])
            mx.inputs[7].default_value = char
            col = mx.outputs[2]
            rm = n.new("ShaderNodeMapRange")
            ln.new(attr.outputs["Fac"], rm.inputs["Value"])
            rm.inputs["To Min"].default_value = rough
            rm.inputs["To Max"].default_value = 0.85
            ln.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
        ln.new(col, bsdf.inputs["Base Color"])
        bump = n.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.08
        bump.inputs["Distance"].default_value = 0.0002
        ln.new(wave.outputs["Fac"], bump.inputs["Height"])
        ln.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    def printed(self, name, color, rough=0.42):
        m = self.principled(name, color, rough=rough, spec=0.45)
        nt = m.node_tree
        n, ln = nt.nodes, nt.links
        tc = n.new("ShaderNodeTexCoord")
        sep = n.new("ShaderNodeSeparateXYZ")
        ln.new(tc.outputs["Object"], sep.inputs["Vector"])
        mul = n.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 2 * math.pi / 0.0002
        ln.new(sep.outputs["Z"], mul.inputs[0])
        sn = n.new("ShaderNodeMath")
        sn.operation = "SINE"
        ln.new(mul.outputs[0], sn.inputs[0])
        bump = n.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.04
        bump.inputs["Distance"].default_value = 0.00004
        ln.new(sn.outputs[0], bump.inputs["Height"])
        ln.new(bump.outputs["Normal"], n["Principled BSDF"].inputs["Normal"])
        return m

    def emissive(self, name, color, strength=0.0, base=None):
        m = self.principled(name, base or color, rough=0.25)
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = strength
        return m

    def get(self, kind):
        if kind in self.cache:
            return self.cache[kind]
        birch, birch_d = hex_lin("#ead7b0"), hex_lin("#cdb184")
        mk = {
            "ply": lambda: self.wood("plywood", birch, birch_d, 160.0, char=hex_lin("#5b3b22")),
            "ply_dark": lambda: self.wood("plywood_dark", hex_lin("#dcc093"), hex_lin("#bf9d68"), 160.0, char=hex_lin("#55361f")),
            "pla_blue": lambda: self.printed("pla_blue", hex_lin("#2f7fc1")),
            "pla_yellow": lambda: self.printed("pla_yellow", hex_lin("#f2b705")),
            "pla_dark": lambda: self.printed("pla_dark", hex_lin("#3b4046")),
            "beacon": lambda: self.printed("pla_orange", hex_lin("#ff8c1a")),
            "tpu": lambda: self.principled("tpu", hex_lin("#262626"), rough=0.75, spec=0.3),
            "steel": lambda: self.principled("steel", hex_lin("#b6bcc4"), rough=0.32, metal=1.0),
            "nylon": lambda: self.principled("nylon", hex_lin("#f2f0e6"), rough=0.5),
            "motor": lambda: self.principled("motor", hex_lin("#b8b8b8"), rough=0.3, metal=1.0),
            "pcb": lambda: self.principled("pcb", hex_lin("#1e6b3a"), rough=0.32, coat=0.3),
            "ic": lambda: self.principled("ic", hex_lin("#1b1f26"), rough=0.4),
            "cell": lambda: self.principled("cell", hex_lin("#39424e"), rough=0.35, coat=0.5),
            "silk": lambda: self.principled("silk", hex_lin("#f4f4f0"), rough=0.5),
            "clear": lambda: self.clear(),
            "led_g": lambda: self.emissive("led_g", hex_lin("#29c45a"), 0.0),
            "led_a": lambda: self.emissive("led_a", hex_lin("#ffb000"), 0.0),
            "led_r": lambda: self.emissive("led_r", hex_lin("#e0402a"), 0.0),
        }[kind]
        m = mk()
        self.cache[kind] = m
        return m

    def clear(self):
        m = self.principled("lightpipe", (0.9, 0.95, 1.0, 1.0), rough=0.05)
        m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.9
        return m


MATS = Mats()


def base_name(n):
    head, _, tail = n.rpartition(".")
    return head if head and tail.isdigit() else n


def import_glb(name, prefix=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CACHE, f"{name}.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    meshes, occ = {}, {}
    for o in new:
        if o.type != "MESH":
            continue
        b = base_name(o.name)
        if o.parent is not None:
            occ[b] = base_name(o.parent.name)
        mw = o.matrix_world.copy()
        if o.data.users > 1:
            o.data = o.data.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)
        o.name = f"{prefix}:{b}" if prefix else b
        meshes[b] = o
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    for o in meshes.values():
        restyle(o)
    return meshes, occ


def restyle(o):
    for i, slot in enumerate(o.material_slots):
        m = slot.material
        if m is None or m.name.startswith(("plywood", "pla_", "tpu", "steel", "nylon", "motor", "pcb", "ic", "cell", "silk", "lightpipe", "led_")):
            continue
        bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
        rgba = tuple(bsdf.inputs["Base Color"].default_value) if bsdf else tuple(m.diffuse_color)
        kind = nearest_kind(rgba)
        o.material_slots[i].material = MATS.get(kind)
        o["kind"] = kind
        if kind.startswith("ply"):
            mark_char(o)
    for p in o.data.polygons:
        p.use_smooth = False


def mark_char(o):
    me = o.data
    n = len(me.polygons)
    if n == 0 or "char" in me.attributes:
        return
    normals = np.zeros(n * 3)
    me.polygons.foreach_get("normal", normals)
    normals = normals.reshape(n, 3)
    area = np.zeros(n)
    me.polygons.foreach_get("area", area)
    d = normals[int(np.argmax(area))]
    char = (np.abs(normals @ d) < 0.5).astype(np.float32)
    at = me.attributes.new("char", "FLOAT", "FACE")
    at.data.foreach_set("value", char)


def merge(objs, name):
    keep = objs[0]
    with bpy.context.temp_override(active_object=keep, selected_editable_objects=list(objs), selected_objects=list(objs)):
        bpy.ops.object.join()
    keep.name = name
    return keep


def bbox(objs, mat=None):
    bpy.context.view_layer.update()
    pts = []
    for o in objs:
        n = len(o.data.vertices)
        if n == 0:
            continue
        co = np.zeros(n * 3)
        o.data.vertices.foreach_get("co", co)
        m = np.array(mat or o.matrix_world)
        co = co.reshape(n, 3) @ m[:3, :3].T + m[:3, 3]
        pts.append(co.min(axis=0))
        pts.append(co.max(axis=0))
    arr = np.array(pts)
    return Vector(arr.min(axis=0)), Vector(arr.max(axis=0))


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def empty(name, parent=None):
    e = bpy.data.objects.new(name, None)
    link(e)
    e.parent = parent
    e.rotation_mode = "QUATERNION"
    return e


def to_world(x, y, z=0.0):
    return Vector((x * MM, y * MM, TABLE_Z + z * MM))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def smoother(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def height(x, y):
    t = LV["t"]
    if -RAMP_RUN - 200 <= x <= -200 and 0 <= y <= 160:
        return ramp_z(x - (-RAMP_RUN - 200), t, TOP1)
    if -400 <= x < -RAMP_RUN - 200 and 0 <= y <= 160:
        return 0.0
    if -RAMP_RUN <= x <= 0 and 0 <= y <= 160:
        return ramp_z(x + RAMP_RUN, TOP1, TOP2)
    if 0 <= x <= 200 and 0 <= y <= 160:
        return TOP2
    if 200 <= x <= 200 + RAMP_RUN and -160 <= y <= 0:
        return ramp_z(200 + RAMP_RUN - x, t, TOP1)
    if 200 + RAMP_RUN < x <= 400 and -160 <= y <= 0:
        return 0.0
    if -200 <= x <= 200 and -160 <= y <= 160:
        return TOP1
    if -600 <= x <= 600 and -320 <= y <= 320:
        return t
    return 0.0


def ramp_z(u, z0, z1):
    if u <= LANDING:
        return z0
    if u >= RAMP_RUN - LANDING:
        return z1
    return z0 + (z1 - z0) * (u - LANDING) / (RAMP_RUN - 2 * LANDING)


class Timeline:
    def __init__(self, seconds):
        self.n = int(round(seconds * FPS)) + 1
        self.times = [i / FPS for i in range(self.n)]


def bake_matrices(obj, mats, frame0=1):
    if all(m == mats[0] for m in mats):
        obj.matrix_basis = mats[0]
        return
    obj.rotation_mode = "QUATERNION"
    locs, quats, prev = [], [], None
    for m in mats:
        loc, q, _ = m.decompose()
        if prev is not None and prev.dot(q) < 0:
            q = -q
        prev = q
        locs.append(loc)
        quats.append(q)
    channels = [("location", i, [v[i] for v in locs]) for i in range(3)] + [("rotation_quaternion", i, [v[i] for v in quats]) for i in range(4)]
    bake_channels(obj, channels, frame0)


def bake_channels(idblock, channels, frame0=1, data_prefix=""):
    ad = idblock.animation_data or idblock.animation_data_create()
    act = ad.action
    if act is None:
        act = bpy.data.actions.new(f"{idblock.name}_act")
        ad.action = act
        if ad.action_slot is None:
            slot = act.slots.new(idblock.id_type, idblock.name)
            ad.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, ad.action_slot)
    for path, idx, vals in channels:
        fc = cb.fcurves.new(data_prefix + path, index=idx)
        keep = [0] + [i for i in range(1, len(vals) - 1) if abs(vals[i] - vals[i - 1]) > 1e-9 or abs(vals[i + 1] - vals[i]) > 1e-9] + [len(vals) - 1]
        fc.keyframe_points.add(len(keep))
        co = []
        for i in keep:
            co += [frame0 + i, vals[i]]
        fc.keyframe_points.foreach_set("co", co)
        fc.keyframe_points.foreach_set("interpolation", [1] * len(keep))
        fc.update()


class Motion:
    def __init__(self, name):
        with open(os.path.join(CACHE, f"{name}_motion.json")) as fh:
            d = json.load(fh)
        self.n = d["samples"]
        self.joints = d["joints"]
        self.occ = {}
        for k, rows in d["occurrences"].items():
            mats = []
            for r in rows:
                o, x, y, z = r[0:3], r[3:6], r[6:9], r[9:12]
                m = Matrix(((x[0], y[0], z[0], o[0] * MM), (x[1], y[1], z[1], o[1] * MM), (x[2], y[2], z[2], o[2] * MM), (0, 0, 0, 1)))
                mats.append(m)
            self.occ[k] = mats

    def at(self, occ, u):
        mats = self.occ[occ]
        f = min(max(u, 0.0), 1.0) * (self.n - 1)
        i = min(int(f), self.n - 2)
        a = f - i
        l0, q0, _ = mats[i].decompose()
        l1, q1, _ = mats[i + 1].decompose()
        return Matrix.LocRotScale(l0.lerp(l1, a), q0.slerp(q1, a), None)

    def joint(self, name, u):
        v = self.joints[name]
        f = min(max(u, 0.0), 1.0) * (self.n - 1)
        i = min(int(f), self.n - 2)
        return v[i] + (v[i + 1] - v[i]) * (f - i)


SPIN_KEYS = ("wheel_rim", "wheel_tyre", "pulley_", "axle_front", "axle_rear", "track_sprocket", "drive_gear")


class Vehicle:
    def __init__(self, name, tl, channel, tracked=False):
        self.name = name
        self.tl = tl
        self.channel = channel
        self.meshes, self.occ_of = import_glb(name, name)
        self.root = empty(f"{name}_root")
        self.motion = Motion(name) if os.path.exists(os.path.join(CACHE, f"{name}_motion.json")) else None
        self.occ_empties = {}
        if self.motion:
            for occ in self.motion.occ:
                self.occ_empties[occ] = empty(f"{name}_{occ}", self.root)
        self.pivots = {}
        rest = {}
        for bname, o in self.meshes.items():
            occ = self.occ_of.get(bname)
            if occ in self.occ_empties:
                o.parent = self.occ_empties[occ]
            elif bname.startswith(SPIN_KEYS) and not bname.startswith("axle_front_lego"):
                pos = "rear" if "_rear" in bname or bname.startswith("drive_gear") else "front"
                side = "left" if bname.endswith("left") else "right"
                rest.setdefault((pos, side), []).append(o)
            else:
                o.parent = self.root
        self.wheel_r = META["wheel_r"]
        for key, objs in rest.items():
            ref = [o for o in objs if o.name.startswith(("wheel_rim", "track_sprocket", "pulley_"))] or objs
            lo, hi = bbox(ref)
            c = (lo + hi) / 2
            pv = empty(f"{name}_spin_{key[0]}_{key[1]}", self.root)
            pv.matrix_basis = Matrix.Translation((c.x, 0.0, c.z))
            pv["side"] = key[1]
            for o in objs:
                o.parent = pv
                o.matrix_parent_inverse = Matrix.Translation((-c.x, 0.0, -c.z))
            self.pivots[key] = pv
        if tracked:
            self.wheel_r = 21.49
        self.drive = []
        self.acts = []
        self.leds = []
        self.setup_leds()

    def setup_leds(self):
        pattern = [(self.channel >> b) & 1 for b in range(3)]
        for i in range(4):
            o = self.meshes.get(f"light_pipe_{i}")
            if o is None:
                continue
            m = MATS.emissive(f"{self.name}_pipe_{i}", hex_lin("#ff4a2a" if i == 0 else "#29e06a"), 0.0, base=(0.9, 0.95, 0.9, 1.0))
            o.data.materials.clear()
            o.data.materials.append(m)
            on = 1.0 if i == 0 else float(pattern[i - 1])
            self.leds.append((m, on))

    def at_rest(self, pos, heading):
        self.drive.append(("hold", 0.0, 0.0, [pos], heading))

    def move(self, t0, t1, pts, heading=None, reverse=False):
        self.drive.append(("move", t0, t1, pts, (heading, reverse)))

    def turn(self, t0, t1, h0, h1):
        self.drive.append(("turn", t0, t1, None, (h0, h1)))

    def act(self, t0, t1, u0, u1, ease=smooth):
        self.acts.append((t0, t1, u0, u1, ease))

    def u_at(self, t):
        u = 0.0
        for t0, t1, u0, u1, ease in sorted(self.acts):
            if t >= t1:
                u = u1
            elif t >= t0:
                u = u0 + (u1 - u0) * ease((t - t0) / (t1 - t0))
        return u

    def pose_at(self, t):
        x, y = self.drive[0][3][0]
        h = self.drive[0][4]
        for kind, t0, t1, pts, extra in self.drive[1:]:
            if t < t0:
                break
            a = 1.0 if t >= t1 else smooth((t - t0) / (t1 - t0))
            if kind == "turn":
                h = extra[0] + (extra[1] - extra[0]) * a
                continue
            seg = [(x, y)] + [tuple(p) for p in pts]
            lens = [math.dist(seg[i], seg[i + 1]) for i in range(len(seg) - 1)]
            total = sum(lens)
            s = a * total
            for i, ln in enumerate(lens):
                if s <= ln or i == len(lens) - 1:
                    f = s / ln if ln > 0 else 1.0
                    px = seg[i][0] + (seg[i + 1][0] - seg[i][0]) * f
                    py = seg[i][1] + (seg[i + 1][1] - seg[i][1]) * f
                    dh = math.degrees(math.atan2(seg[i + 1][1] - seg[i][1], seg[i + 1][0] - seg[i][0]))
                    break
                s -= ln
            heading, rev = extra
            h = heading if heading is not None else (dh + 180.0 if rev else dh)
            if t >= t1:
                x, y = seg[-1]
            else:
                x, y = px, py
        return x, y, h

    def matrix_at(self, t):
        x, y, h = self.pose_at(t)
        hr = math.radians(h)
        fx, fy = math.cos(hr), math.sin(hr)
        zf = height(x + fx * 43.5, y + fy * 43.5)
        zr = height(x - fx * 46.5, y - fy * 46.5)
        pitch = math.atan2(zf - zr, 90.0)
        z = zr + (zf - zr) * 46.5 / 90.0
        return Matrix.Translation(to_world(x, y, z)) @ Matrix.Rotation(hr, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y"), (x, y, h)

    def bake(self, tl):
        mats, poses = [], []
        for t in tl.times:
            m, p = self.matrix_at(t)
            mats.append(m)
            poses.append(p)
        self.root_mats = mats
        bake_matrices(self.root, mats)
        if self.motion:
            self.us = [self.u_at(t) for t in tl.times]
            self.occ_mats = {}
            for occ, e in self.occ_empties.items():
                ms = [self.motion.at(occ, u) for u in self.us]
                self.occ_mats[occ] = ms
                bake_matrices(e, ms)
        dist = {"left": [0.0], "right": [0.0]}
        for i in range(1, len(poses)):
            (x0, y0, h0), (x1, y1, h1) = poses[i - 1], poses[i]
            hr = math.radians(h0)
            ds = (x1 - x0) * math.cos(hr) + (y1 - y0) * math.sin(hr)
            dh = math.radians(h1 - h0) * 50.0
            dist["left"].append(dist["left"][-1] + ds - dh)
            dist["right"].append(dist["right"][-1] + ds + dh)
        for (pos, side), pv in self.pivots.items():
            base = pv.matrix_basis.copy()
            bake_matrices(pv, [base @ Matrix.Rotation(d / self.wheel_r, 4, "Y") for d in dist[side]])

    def world_of(self, occ, frame_index, rest=Matrix.Identity(4)):
        m = self.root_mats[frame_index]
        if occ:
            m = m @ self.occ_mats[occ][frame_index]
        return m @ rest

    def bodies_in(self, occ):
        return [o for n, o in self.meshes.items() if self.occ_of.get(n) == occ]


def solid(name, verts_fn, loc, mat, bevel=0.0, segs=3, rot=0.0, coll=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts_fn(bm)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me), coll)
    ob.location = loc
    ob.rotation_euler.z = rot
    if bevel:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segs
        mod.limit_method = "ANGLE"
        mod.harden_normals = True
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = bool(bevel)
    return ob


def box(name, size, loc, mat, bevel=0.0, segs=3, rot=0.0):
    def fn(bm):
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    return solid(name, fn, loc, mat, bevel, segs, rot)


def cyl(name, r, h, loc, mat, r2=None, segs=48, bevel=0.0):
    def fn(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = solid(name, fn, loc, mat, bevel)
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def ellipsoid(name, scale, loc, mat, rot=(0, 0, 0)):
    def fn(bm):
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    ob = solid(name, fn, loc, mat)
    ob.rotation_euler = rot
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def room_materials():
    m = {}
    m["wall"] = MATS.principled("wall", (0.86, 0.85, 0.83, 1), rough=0.92, spec=0.3)
    m["ceiling"] = MATS.principled("ceiling", (0.9, 0.9, 0.9, 1), rough=0.95, spec=0.2)
    m["oak"] = MATS.wood("walnut", (0.30, 0.17, 0.09, 1), (0.16, 0.085, 0.045, 1), 30.0, rough=0.38, grain_axis="Y", distortion=2.5)
    m["floor"] = floor_material()
    m["metal"] = MATS.principled("black_metal", (0.02, 0.02, 0.02, 1), rough=0.35, metal=1.0)
    m["frame"] = MATS.principled("window_frame", (0.015, 0.015, 0.016, 1), rough=0.4)
    m["fabric"] = fabric("fabric", (0.20, 0.215, 0.19, 1))
    m["cushion"] = fabric("cushion", (0.26, 0.275, 0.24, 1))
    m["rug"] = fabric("rug", (0.50, 0.47, 0.42, 1), bump=0.35)
    m["chair"] = fabric("chair", (0.42, 0.20, 0.11, 1))
    m["ceramic"] = MATS.principled("ceramic", (0.82, 0.8, 0.76, 1), rough=0.3)
    m["clay"] = MATS.principled("clay", (0.55, 0.3, 0.2, 1), rough=0.8)
    m["leaf"] = MATS.principled("leaf", (0.05, 0.2, 0.05, 1), rough=0.45, coat=0.2)
    m["shade"] = MATS.principled("lampshade", (0.9, 0.86, 0.78, 1), rough=0.8)
    m["art1"] = MATS.principled("art1", (0.75, 0.42, 0.22, 1), rough=0.9)
    m["art2"] = MATS.principled("art2", (0.15, 0.25, 0.35, 1), rough=0.9)
    m["art3"] = MATS.principled("art3", (0.85, 0.8, 0.7, 1), rough=0.9)
    m["book1"] = MATS.principled("book1", (0.2, 0.32, 0.28, 1), rough=0.7)
    m["book2"] = MATS.principled("book2", (0.75, 0.66, 0.5, 1), rough=0.7)
    return m


def fabric(name, color, bump=0.15):
    m = MATS.principled(name, color, rough=0.95, spec=0.25)
    n, ln = m.node_tree.nodes, m.node_tree.links
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Sheen Weight"].default_value = 0.4
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 900.0
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump
    b.inputs["Distance"].default_value = 0.001
    ln.new(noise.outputs["Fac"], b.inputs["Height"])
    ln.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def floor_material():
    m = MATS.wood("floor", (0.50, 0.36, 0.23, 1), (0.34, 0.23, 0.14, 1), 18.0, rough=0.42, grain_axis="Y", distortion=2.5)
    n, ln = m.node_tree.nodes, m.node_tree.links
    bsdf = n["Principled BSDF"]
    brick = n.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.002
    brick.inputs["Brick Width"].default_value = 1.4
    brick.inputs["Row Height"].default_value = 0.19
    brick.offset = 0.37
    brick.inputs["Color1"].default_value = (1, 1, 1, 1)
    brick.inputs["Color2"].default_value = (0.82, 0.8, 0.78, 1)
    brick.inputs["Mortar"].default_value = (0.35, 0.3, 0.25, 1)
    tc = n.new("ShaderNodeTexCoord")
    ln.new(tc.outputs["Object"], brick.inputs["Vector"])
    src = bsdf.inputs["Base Color"].links[0].from_socket
    mul = n.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    ln.new(src, mul.inputs[6])
    ln.new(brick.outputs["Color"], mul.inputs[7])
    ln.new(mul.outputs[2], bsdf.inputs["Base Color"])
    return m


def build_room():
    m = room_materials()
    box("floor", (8.0, 7.2, 0.1), (0, 0.1, -0.05), m["floor"])
    box("ceiling", (8.0, 7.2, 0.1), (0, 0.1, 2.85), m["ceiling"])
    nw, ww = 3.0, -3.6
    box("wall_n_l", (0.6, 0.2, 2.8), (-3.3, nw + 0.1, 1.4), m["wall"])
    box("wall_n_r", (1.1, 0.2, 2.8), (3.05, nw + 0.1, 1.4), m["wall"])
    box("wall_n_top", (5.6, 0.2, 0.2), (-0.2, nw + 0.1, 2.75), m["wall"])
    box("wall_w_l", (0.2, 1.4, 2.8), (ww - 0.1, -2.5, 1.4), m["wall"])
    box("wall_w_top", (0.2, 4.4, 0.2), (ww - 0.1, 0.9, 2.75), m["wall"])
    box("wall_e", (0.2, 7.2, 2.8), (3.7, 0.1, 1.4), m["wall"])
    box("wall_s", (8.0, 0.2, 2.8), (0, -3.3, 1.4), m["wall"])
    for x in (-3.0, -1.6, -0.2, 1.2, 2.5):
        box(f"mullion_n_{x}", (0.05, 0.08, 2.65), (x, nw + 0.02, 1.325), m["frame"])
    for z in (0.02, 2.3, 2.63):
        box(f"rail_n_{z}", (5.6, 0.08, 0.04), (-0.2, nw + 0.02, z), m["frame"])
    for y in (-1.3, 0.1, 1.5, 3.0):
        box(f"mullion_w_{y}", (0.08, 0.05, 2.65), (ww + 0.02, y, 1.325), m["frame"])
    for z in (0.02, 2.3, 2.63):
        box(f"rail_w_{z}", (0.08, 4.4, 0.04), (ww + 0.02, 0.9, z), m["frame"])
    box("rug", (2.7, 1.9, 0.012), (0.0, 0.15, 0.006), m["rug"], bevel=0.004)
    box("table_top", (1.4, 0.8, 0.038), (0, 0, TABLE_Z - 0.019), m["oak"], bevel=0.012, segs=4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(f"table_leg_{sx}{sy}", 0.016, TABLE_Z - 0.038, (sx * 0.56, sy * 0.28, (TABLE_Z - 0.038) / 2), m["metal"], r2=0.011)
    sofa(m, (0.0, 1.62), 0.0)
    chair(m, (1.85, -0.15), math.radians(90))
    box("sideboard", (0.46, 1.9, 0.56), (3.33, 0.6, 0.33), m["oak"], bevel=0.008)
    for sy in (-1, 1):
        for sx in (-1, 1):
            cyl(f"sideboard_leg_{sx}{sy}", 0.012, 0.05, (3.33 + sx * 0.18, 0.6 + sy * 0.88, 0.025), m["metal"])
    cyl("vase", 0.07, 0.3, (3.35, 1.25, 0.76), m["ceramic"], r2=0.045, bevel=0.01)
    for i, (c, h) in enumerate((("book1", 0.24), ("book2", 0.21), ("book1", 0.26))):
        box(f"book_{i}", (0.16, 0.035, h), (3.35, 0.1 + i * 0.04, 0.61 + h / 2), m[c], bevel=0.003)
    box("art_back", (0.03, 1.3, 0.9), (3.585, 0.6, 1.55), m["art3"], bevel=0.004)
    box("art_a", (0.01, 0.5, 0.5), (3.565, 0.38, 1.58), m["art1"])
    ellipsoid("art_b", (0.005, 0.22, 0.22), (3.56, 0.85, 1.46), m["art2"])
    plant(m, (-3.05, 2.45))
    cyl("lamp_base", 0.14, 0.02, (-1.55, 1.75, 0.01), m["metal"])
    cyl("lamp_pole", 0.012, 1.5, (-1.55, 1.75, 0.76), m["metal"])
    cyl("lamp_shade", 0.21, 0.3, (-1.55, 1.75, 1.55), m["shade"], r2=0.17, segs=64)
    cyl("side_table", 0.24, 0.02, (1.95, 0.75, 0.52), m["oak"], bevel=0.005)
    cyl("side_table_leg", 0.018, 0.51, (1.95, 0.75, 0.255), m["metal"])
    cyl("side_table_cup", 0.04, 0.09, (1.92, 0.7, 0.575), m["ceramic"], r2=0.035)


def sofa(m, at, rot):
    x, y = at
    box("sofa_base", (2.3, 0.95, 0.2), (x, y, 0.2), m["fabric"], bevel=0.03, segs=4)
    box("sofa_back", (2.3, 0.22, 0.48), (x, y + 0.37, 0.54), m["fabric"], bevel=0.06, segs=5)
    for sx in (-1, 1):
        box(f"sofa_arm_{sx}", (0.2, 0.95, 0.36), (x + sx * 1.05, y, 0.42), m["fabric"], bevel=0.06, segs=5)
    for i in (-1, 1):
        box(f"sofa_seat_{i}", (0.94, 0.72, 0.16), (x + i * 0.47, y - 0.08, 0.38), m["cushion"], bevel=0.06, segs=5)
        box(f"sofa_pillow_{i}", (0.42, 0.14, 0.38), (x + i * 0.62, y + 0.2, 0.62), m["cushion"], bevel=0.06, segs=5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(f"sofa_leg_{sx}{sy}", 0.018, 0.1, (x + sx * 1.05, y + sy * 0.38, 0.05), m["oak"], r2=0.012)


def chair(m, at, rot):
    x, y = at
    c, s = math.cos(rot), math.sin(rot)

    def p(dx, dy, z):
        return (x + c * dx - s * dy, y + s * dx + c * dy, z)
    box("chair_seat", (0.8, 0.78, 0.16), p(0, 0, 0.34), m["chair"], bevel=0.05, segs=5, rot=rot)
    box("chair_back", (0.8, 0.16, 0.42), p(0, 0.33, 0.6), m["chair"], bevel=0.06, segs=5, rot=rot)
    for sx in (-1, 1):
        box(f"chair_arm_{sx}", (0.12, 0.74, 0.22), p(sx * 0.4, 0.0, 0.48), m["chair"], bevel=0.05, segs=5, rot=rot)
        for sy in (-1, 1):
            cyl(f"chair_leg_{sx}{sy}", 0.016, 0.26, p(sx * 0.33, sy * 0.3, 0.13), m["oak"], r2=0.01)


def plant(m, at):
    x, y = at
    cyl("plant_pot", 0.22, 0.46, (x, y, 0.23), m["ceramic"], r2=0.17, bevel=0.01)
    cyl("plant_soil", 0.2, 0.01, (x, y, 0.45), m["clay"])
    rng = random.Random(3)
    for i in range(26):
        a = rng.uniform(0, 2 * math.pi)
        h = rng.uniform(0.7, 1.7)
        r = rng.uniform(0.05, 0.35) * (h / 1.7)
        cx, cy = x + r * math.cos(a), y + r * math.sin(a)
        cyl(f"plant_stem_{i}", 0.006, h - 0.45, (x + r * 0.4 * math.cos(a), y + r * 0.4 * math.sin(a), 0.45 + (h - 0.45) / 2), m["leaf"], segs=8)
        ellipsoid(f"plant_leaf_{i}", (0.14, 0.09, 0.012), (cx, cy, h), m["leaf"], rot=(rng.uniform(-0.5, 0.5), rng.uniform(-0.7, 0.2), a))


def build_lights():
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.82, 0.88, 0.97, 1)
    bg.inputs["Strength"].default_value = 1.6
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 6.0
    sun.angle = math.radians(3.5)
    sun.color = (1.0, 0.95, 0.88)
    so = link(bpy.data.objects.new("sun", sun))
    d = Vector((-0.75, 0.55, 0.42)).normalized()
    so.rotation_mode = "QUATERNION"
    so.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
    for name, loc, size, rot in (("portal_n", (-0.2, 3.05, 1.33), (5.6, 2.65), (math.radians(-90), 0, 0)),
                                 ("portal_w", (-3.65, 0.9, 1.33), (4.4, 2.65), (math.radians(-90), 0, math.radians(90)))):
        lt = bpy.data.lights.new(name, "AREA")
        lt.shape = "RECTANGLE"
        lt.size, lt.size_y = size
        lt.energy = 0.0
        lt.cycles.is_portal = True
        lo = link(bpy.data.objects.new(name, lt))
        lo.location = loc
        lo.rotation_euler = rot
    fill = bpy.data.lights.new("fill", "AREA")
    fill.shape = "RECTANGLE"
    fill.size, fill.size_y = 3.0, 2.4
    fill.energy = 110.0
    fill.color = (1.0, 0.98, 0.95)
    fo = link(bpy.data.objects.new("fill", fill))
    fo.location = (0.4, -0.6, 2.7)
    fo.visible_camera = False
    fill2 = bpy.data.lights.new("window_glow", "AREA")
    fill2.shape = "RECTANGLE"
    fill2.size, fill2.size_y = 5.0, 2.2
    fill2.energy = 220.0
    fill2.color = (0.92, 0.95, 1.0)
    f2 = link(bpy.data.objects.new("window_glow", fill2))
    f2.location = (-0.2, 2.9, 1.4)
    f2.rotation_euler = (math.radians(-90), 0, 0)
    f2.visible_camera = False
    f2.visible_glossy = False


GRAY = [n ^ (n >> 1) for n in range(8)]
PRESSES = [(2.2, 1), (12.2, 2), (21.7, 3), (31.2, 4), (40.7, 5), (50.2, 6)]
REMOTE_AT = (-470.0, -356.0, 8.0)
DURATION = 67.0
LOOP = (68.0, 72.0)


def build_site():
    meshes, _ = import_glb("site", "site")
    for o in meshes.values():
        o.matrix_world = Matrix.Translation((0, 0, TABLE_Z))
    return meshes


class Cargo:
    def __init__(self):
        self.meshes, _ = import_glb("cargo", "cargo")
        self.roles = META["cargo"]["roles"]
        self.pieces = {}
        for role, plist in self.roles.items():
            self.pieces[role] = []
            for i, bodies in enumerate(plist):
                objs = [self.meshes[b] for b in bodies if b in self.meshes]
                self.pieces[role].append(recenter(merge(objs, f"{role}_{i}")))

    def loose(self, role, i, x, y, yaw, z=None):
        o = self.pieces[role][i]
        zz = height(x, y) if z is None else z
        o.matrix_world = Matrix.Translation(to_world(x, y, zz)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        return o


def recenter(o):
    lo, hi = bbox([o])
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    o.data.transform(Matrix.Translation(-c))
    o.matrix_world = Matrix.Identity(4)
    o["rest"] = c
    return o


def rest_of(o):
    return Matrix.Translation(Vector(o["rest"]))


def carried(v, occ, tl, hold, rest_fn, u_c=0.0):
    t_in, t_out = hold
    i_in, i_out = int(round(t_in * FPS)), int(round(t_out * FPS))
    occ_c_inv = v.motion.at(occ, u_c).inverted()
    out = []
    for i, t in enumerate(tl.times):
        k = min(max(i, i_in), i_out)
        u = max(v.us[k], u_c)
        out.append(v.root_mats[k] @ v.motion.at(occ, u) @ occ_c_inv @ rest_fn(k))
    return out


def tumble(m_exit, vel, t_exit, ground_fn, yaw, tl, settle=0.25, spin=1.0):
    loc0, q0, _ = m_exit.decompose()
    g = 9.81
    z_end = ground_fn(loc0.x, loc0.y)
    dz = loc0.z - z_end
    vz = vel.z
    t_fall = (vz + math.sqrt(max(vz * vz + 2 * g * dz, 0.0))) / g
    land = Vector((loc0.x + vel.x * t_fall, loc0.y + vel.y * t_fall, z_end))
    z_end = ground_fn(land.x, land.y)
    slide = Vector((vel.x, vel.y, 0.0)) * 0.06
    q1 = Matrix.Rotation(math.radians(yaw), 4, "Z").to_quaternion()

    def at(t):
        if t <= t_exit:
            return None
        s = t - t_exit
        if s < t_fall:
            p = Vector((loc0.x + vel.x * s, loc0.y + vel.y * s, loc0.z + vz * s - 0.5 * g * s * s))
            p.z = max(p.z, z_end)
            q = q0.slerp(q1, min(1.0, (s / t_fall) ** 0.7 * spin))
            return Matrix.LocRotScale(p, q, None)
        a = smooth((s - t_fall) / settle)
        p = Vector((land.x, land.y, z_end)) + slide * a
        return Matrix.LocRotScale(p, q1, None)
    return at


class Show:
    def __init__(self):
        self.tl = Timeline(DURATION)
        sc = bpy.context.scene
        sc.render.fps = FPS
        sc.frame_start = 1
        sc.frame_end = self.tl.n
        build_room()
        build_lights()
        self.site = build_site()
        self.cargo = Cargo()
        self.v = {}
        specs = (("skateboard", 1, False), ("loader", 2, True), ("dump", 3, False), ("combo", 4, False), ("forklift", 5, False), ("grabber", 6, False))
        for name, ch, tracked in specs:
            self.v[name] = Vehicle(name, self.tl, GRAY[ch], tracked)
        self.choreograph()
        for v in self.v.values():
            v.bake(self.tl)
        self.cargo_motion()
        self.remote()
        self.rings()
        self.leds()
        self.cameras()

    def choreograph(self):
        v = self.v
        sk = v["skateboard"]
        sk.at_rest((-540.0, 80.0), 0.0)
        sk.move(5.0, 10.5, [(-380.0, 80.0), (-200.0, 80.0), (-160.0, 80.0), (0.0, 80.0), (80.0, 76.0)])
        ld = v["loader"]
        ld.at_rest((-330.0, -245.0), 0.0)
        ld.move(14.2, 16.4, [(-230.0, -245.0)])
        ld.act(16.7, 19.7, 0.0, 1.0)
        ld.move(19.9, 21.0, [(-250.0, -245.0)], reverse=True)
        ld.act(61.0, 64.0, 1.0, 0.55)
        du = v["dump"]
        du.at_rest((550.0, -80.0), 180.0)
        du.move(23.2, 27.0, [(360.0, -80.0), (200.0, -80.0), (-40.0, -80.0)])
        du.act(27.3, 29.4, 0.0, 1.0)
        du.act(29.9, 31.6, 1.0, 0.0)
        cb = v["combo"]
        cb.at_rest((180.0, -270.0), 0.0)
        cb.move(32.6, 34.0, [(300.0, -270.0)])
        cb.act(34.2, 36.2, 0.0, 0.36, ease=smooth)
        cb.act(36.4, 38.8, 0.36, 1.0, ease=smooth)
        cb.act(39.2, 40.4, 1.0, 0.36)
        fk = v["forklift"]
        fk.at_rest((540.0, 250.0), 180.0)
        fk.move(42.0, 43.6, [(420.0, 250.0)])
        fk.act(43.8, 45.3, 0.0, 0.5)
        fk.move(45.5, 47.6, [(290.0, 250.0)])
        fk.act(47.8, 49.0, 0.5, 0.0)
        fk.move(49.2, 50.4, [(380.0, 250.0)], reverse=True)
        gb = v["grabber"]
        gb.at_rest((-260.0, 250.0), 180.0)
        gb.move(51.5, 52.6, [(-310.0, 250.0)])
        gb.act(52.8, 54.0, 0.0, 1.0)
        gb.move(54.2, 56.4, [(-400.0, 250.0)])
        gb.act(56.6, 57.8, 1.0, 0.0)
        gb.move(58.0, 59.2, [(-330.0, 250.0)], reverse=True)
        sk.turn(60.0, 61.5, 0.0, 30.0)

    def cargo_motion(self):
        c, v, tl = self.cargo, self.v, self.tl
        rng = random.Random(11)
        for i, (x, y, yaw) in enumerate(((-60, -300, 10), (-35, -255, 50), (-70, -210, 20), (-20, -215, 70), (-5, -290, 35), (-45, -335, 5))):
            c.loose("loose_blocks", 4 + i, x, y, yaw)
        c.loose("loose_blocks", 10, -40.0, -255.0, 5.0, z=16.0 + LV["t"])
        for i, (x, y, yaw) in enumerate(((450.0, -250.0, 15.0), (490.0, -205.0, 60.0), (515.0, -265.0, 30.0))):
            c.loose("loose_blocks", 11 + i, x, y, yaw)
        for i, (x, y, yaw) in enumerate(((60.0, 330.0, 0.0), (-150.0, 330.0, 20.0))):
            c.loose("loose_pylons", i, x, y, yaw)
        c.loose("loose_pylons", 2, 140.0, -340.0, 10.0)
        ld = v["loader"]
        lift_in = 0.5
        for o in c.pieces["loader_blocks"]:
            def ld_rest(k, o=o):
                dz = 4.0 * MM * (1.0 - smooth((self.tl.times[k] - (16.4 - lift_in)) / lift_in))
                return Matrix.Translation((0, 0, -dz)) @ rest_of(o)
            bake_matrices(o, carried(ld, "loader_bucket:1", tl, (16.4, DURATION), ld_rest))
        self.slide_out(v["dump"], "dump_bed:1", c.pieces["dump_blocks"], -95.0, rng)
        cb = v["combo"]
        sc_lo, sc_hi = bbox(cb.bodies_in("combo_scoop:1"), Matrix.Identity(4))
        bd_lo, bd_hi = bbox(cb.bodies_in("combo_bed:1"), Matrix.Identity(4))
        scoop_blocks = [c.pieces["loose_blocks"][i] for i in (0, 1)]
        for k, o in enumerate(scoop_blocks):
            y = (-15.5 if k == 0 else 15.5) * MM
            in_scoop = Matrix.Translation(((sc_lo.x + sc_hi.x) / 2 + 0.004, y, sc_lo.z + 0.0045))
            in_bed = Matrix.Translation(((bd_lo.x + bd_hi.x) / 2 + (0.02 if k == 0 else -0.01), y * 1.1, bd_lo.z + 0.0045))
            self.combo_path(cb, o, in_scoop, in_bed, k, rng)
        for k, i in enumerate((2, 3)):
            o = c.pieces["loose_blocks"][i]
            o.matrix_world = Matrix.Translation(to_world(380.0 + 40 * k, -330.0 + 25 * k, 0.0)) @ Matrix.Rotation(0.4 * k, 4, "Z")
        fk = v["forklift"]
        u_c = self.u_for_rise(fk, "fork_carriage:1", Vector((0.12, 0, 0)), 2.5)
        for o in c.pieces["crate"] + c.pieces["crate_blocks"]:
            bake_matrices(o, carried(fk, "fork_carriage:1", tl, (43.6, 49.2), lambda k, o=o: rest_of(o), u_c))
        gb = v["grabber"]
        py = c.pieces["grab_pylon"][0]
        u_g = self.u_for_rise(gb, "grab_carriage:1", Vector(py["rest"]), META["grab_drop"])
        bake_matrices(py, carried(gb, "grab_carriage:1", tl, (52.6, 58.0), lambda k: rest_of(py), u_g))

    def u_for_rise(self, v, occ, p, rise_mm):
        for i in range(401):
            u = i / 400
            if (v.motion.at(occ, u) @ p).z - p.z >= rise_mm * MM:
                return u
        return 1.0

    def slide_out(self, v, occ, blocks, exit_x, rng):
        tl = self.tl
        us = v.us
        thr = 0.62 * max(v.motion.joints["Bed hinge"])
        i_rel = next(i for i, u in enumerate(us) if v.motion.joint("Bed hinge", u) >= thr)
        for n, o in enumerate(sorted(blocks, key=lambda b: b["rest"][0])):
            rest = rest_of(o)
            cx = o["rest"][0]
            delay = 0.05 * (n // 2) + rng.uniform(0.0, 0.05)
            i0 = min(i_rel + int(round(delay * FPS)), len(us) - 1)
            acc = 2.6
            dist = cx - exit_x * MM
            t_slide = math.sqrt(2 * dist / acc)
            mats = []
            for i, t in enumerate(tl.times):
                if i <= i0:
                    mats.append(v.world_of(occ, i, rest))
                    continue
                s = (i - i0) / FPS
                if s < t_slide:
                    mats.append(v.world_of(occ, i, Matrix.Translation((-0.5 * acc * s * s, 0, 0)) @ rest))
                    continue
                break
            i_exit = len(mats) - 1
            m_exit = mats[-1]
            prev = mats[-2] if len(mats) > 1 else m_exit
            vel = (m_exit.to_translation() - prev.to_translation()) * FPS
            yaw = math.degrees(m_exit.to_euler().z) + rng.uniform(-35, 35)
            fn = tumble(m_exit, vel, tl.times[i_exit], lambda x, y: TABLE_Z + height(x / MM, (y) / MM) * MM, yaw, tl)
            for t in tl.times[len(mats):]:
                mats.append(fn(t))
            bake_matrices(o, mats)

    def combo_path(self, cb, o, in_scoop, in_bed, k, rng):
        tl = self.tl
        t_arrive = 34.0
        i_arrive = int(round(t_arrive * FPS))
        scoop_deg = [cb.motion.joint("Scoop pivot", u) for u in cb.us]
        top = max(scoop_deg)
        i_pour = next((i for i, d in enumerate(scoop_deg) if d >= 0.8 * top), len(scoop_deg) - 1)
        i_pour += 2 * k
        n_pour = int(0.45 * FPS)
        bed_deg = [cb.motion.joint("Bed hinge", u) for u in cb.us]
        i_tip = next((i for i, d in enumerate(bed_deg) if d >= 0.7 * max(bed_deg)), len(bed_deg) - 1) + 3 * k
        mats = []
        for i, t in enumerate(tl.times):
            if i <= i_arrive:
                dz = 0.004 * (1.0 - smooth((t - (t_arrive - 0.4)) / 0.4))
                mats.append(cb.world_of("combo_scoop:1", i_arrive, in_scoop) @ Matrix.Translation((0, 0, -dz)) if t > t_arrive - 0.4 else
                            cb.world_of("combo_scoop:1", i_arrive, in_scoop) @ Matrix.Translation((0, 0, -0.004)))
            elif i <= i_pour:
                mats.append(cb.world_of("combo_scoop:1", i, in_scoop))
            elif i <= i_pour + n_pour:
                a = (i - i_pour) / n_pour
                ma = cb.world_of("combo_scoop:1", i, in_scoop)
                mb = cb.world_of("combo_bed:1", i, in_bed)
                la, qa, _ = ma.decompose()
                lb, qb, _ = mb.decompose()
                p = la.lerp(lb, smooth(a))
                p.z += 0.03 * math.sin(math.pi * a)
                mats.append(Matrix.LocRotScale(p, qa.slerp(qb, smooth(a)), None))
            elif i <= i_tip:
                mats.append(cb.world_of("combo_bed:1", i, in_bed))
            else:
                break
        acc = 1.8
        i0 = len(mats) - 1
        bed_lo, _ = bbox(cb.bodies_in("combo_bed:1"), Matrix.Identity(4))
        dist = in_bed.to_translation().x - bed_lo.x + 0.01
        t_slide = math.sqrt(2 * dist / acc)
        while len(mats) < len(tl.times):
            i = len(mats)
            s = (i - i0) / FPS
            if s >= t_slide:
                break
            mats.append(cb.world_of("combo_bed:1", i, in_bed @ Matrix.Translation((-0.5 * acc * s * s, 0, 0))))
        m_exit = mats[-1]
        vel = (m_exit.to_translation() - mats[-2].to_translation()) * FPS
        yaw = math.degrees(m_exit.to_euler().z) + rng.uniform(-40, 40)
        fn = tumble(m_exit, vel, tl.times[len(mats) - 1], lambda x, y: TABLE_Z + height(x / MM, y / MM) * MM, yaw, tl)
        for t in tl.times[len(mats):]:
            mats.append(fn(t))
        bake_matrices(o, mats)

    def remote(self):
        meshes, _ = import_glb("remote", "remote")
        x, y, yaw = REMOTE_AT
        self.remote_mat = Matrix.Translation(to_world(x, y, 0.0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        root = empty("remote_root")
        root.matrix_basis = self.remote_mat
        for o in meshes.values():
            o.parent = root
        self.remote_meshes = meshes
        leds = [meshes[f"remote_led_d{i}"] for i in range(1, 5)]
        lo, hi = bbox(leds)
        self.remote_led = (lo + hi) / 2
        lo, hi = bbox(list(meshes.values()))
        self.remote_center = (lo + hi) / 2
        self.remote_led_mats = []
        for i, o in enumerate(leds):
            m = MATS.emissive(f"remote_led_{i}", hex_lin("#ff3a20" if i == 0 else "#29e06a"), 0.0, base=(0.8, 0.85, 0.8, 1))
            o.data.materials.clear()
            o.data.materials.append(m)
            self.remote_led_mats.append(m)
        sw = meshes["remote_switch_sw8"]
        f = [int(round(t * FPS)) + 1 for t, _ in PRESSES]
        for fr in f:
            for df, dz in ((-3, 0.0), (0, -0.0004), (3, -0.0004), (6, 0.0)):
                sw.location = (0, 0, dz)
                sw.keyframe_insert("location", index=2, frame=fr + df)

    def leds(self):
        on = 90.0
        pwr = self.remote_led_mats[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for fr, val in ((1, 0.0), (int(0.3 * FPS), 0.0), (int(0.6 * FPS), on)):
            pwr.default_value = val
            pwr.keyframe_insert("default_value", frame=fr)
        for bit in range(3):
            sock = self.remote_led_mats[bit + 1].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
            sock.default_value = 0.0
            sock.keyframe_insert("default_value", frame=1)
            for t, ch in PRESSES:
                fr = int(round(t * FPS)) + 1
                val = on if (GRAY[ch] >> bit) & 1 else 0.0
                sock.default_value = sock.default_value
                sock.keyframe_insert("default_value", frame=fr)
                sock.default_value = val
                sock.keyframe_insert("default_value", frame=fr + 2)
        base = 6.0
        for name, v in self.v.items():
            t_sel = next(t for t, ch in PRESSES if GRAY[ch] == v.channel)
            fr = int(round(t_sel * FPS)) + 1
            for m, lit in v.leds:
                sock = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
                keys = [(1, base * lit), (fr, base * lit), (fr + 3, 40.0 * lit), (fr + int(0.5 * FPS), 12.0 * lit), (fr + int(1.0 * FPS), 40.0 * lit),
                        (fr + int(2.5 * FPS), base * lit)]
                for k, val in keys:
                    sock.default_value = val
                    sock.keyframe_insert("default_value", frame=k)

    def rings(self):
        for name, v in self.v.items():
            lo, hi = bbox([o for o in v.meshes.values()], Matrix.Identity(4))
            ring = make_ring(f"{name}_ring", lo, hi, 16.0 * MM, 22.0 * MM)
            ring.parent = v.root
            ring.location = (0, 0, 0.6 * MM)
            glow = ring.data.materials[0].node_tree.nodes["glow"].outputs[0]
            t_sel = next(t for t, ch in PRESSES if GRAY[ch] == v.channel)
            fr = int(round(t_sel * FPS)) + 1
            for k, val in ((1, 0.0), (fr + 3, 0.0), (fr + 10, 1.0), (fr + int(2.6 * FPS), 1.0), (fr + int(3.6 * FPS), 0.0)):
                glow.default_value = val
                glow.keyframe_insert("default_value", frame=k)

    def vehicle_target(self, name, off=(0.0, 0.0, 30.0), window=0.25):
        v = self.v[name]

        def fn(t):
            acc = Vector((0, 0, 0))
            n = 7
            for j in range(n):
                tt = t + window * (j / (n - 1) * 2 - 1)
                m, _ = v.matrix_at(max(0.0, min(DURATION, tt)))
                acc += m @ Vector((off[0] * MM, off[1] * MM, off[2] * MM))
            return acc / n
        return fn

    def cameras(self):
        sc = bpy.context.scene
        yaw = REMOTE_AT[2]
        led = self.remote_led

        def remote_t(t):
            return led
        shots = [("intro", 0.0, 3.5, remote_t, [(0.0, yaw - 135), (3.5, yaw - 100)], [(0.0, 16), (3.5, 36)], [(0.0, 330), (3.5, 175)],
                  [(0.0, 160), (3.5, 82)], 2.8)]
        for n, (t, ch) in enumerate(PRESSES[1:]):
            side = -1 if n % 2 else 1
            shots.append((f"remote_{ch}", t - 0.7, t + 0.8, remote_t, [(t - 0.7, yaw - 90 + side * 28), (t + 0.8, yaw - 90 + side * 12)],
                          [(t - 0.7, 44), (t + 0.8, 38)], [(t - 0.7, 200), (t + 0.8, 165)], [(t - 0.7, 88), (t + 0.8, 74)], 2.8))
        vt = self.vehicle_target
        shots += [
            ("skateboard", 3.5, 11.5, vt("skateboard"), [(3.5, -95), (6.0, -80), (11.5, -50)], [(3.5, 14), (6.0, 20), (11.5, 32)],
             [(3.5, 1500), (6.0, 380), (11.5, 520)], [(3.5, 300), (6.0, 300), (11.5, 420)], 5.6),
            ("loader", 13.0, 21.0, vt("loader", (60.0, 0.0, 30.0)), [(13.0, -20), (15.2, -35), (21.0, -60)], [(13.0, 10), (15.2, 16), (21.0, 22)],
             [(13.0, 1400), (15.2, 400), (21.0, 460)], [(13.0, 380), (15.2, 380), (21.0, 460)], 5.6),
            ("dump", 22.5, 30.5, vt("dump"), [(22.5, -60), (24.8, -75), (27.5, -60), (30.5, -25)], [(22.5, 12), (24.8, 18), (30.5, 26)],
             [(22.5, 1500), (24.8, 450), (27.5, 480), (30.5, 540)], [(22.5, 420), (24.8, 420), (30.5, 500)], 5.6),
            ("combo", 32.0, 40.0, vt("combo"), [(32.0, -130), (34.5, -105), (40.0, -85)], [(32.0, 8), (34.5, 14), (40.0, 18)],
             [(32.0, 1300), (34.5, 420), (40.0, 470)], [(32.0, 420), (34.5, 420), (40.0, 470)], 5.6),
            ("forklift", 41.5, 49.5, vt("forklift", (40.0, 0.0, 30.0)), [(41.5, 40), (44.0, 60), (49.5, 95)], [(41.5, 12), (44.0, 18), (49.5, 24)],
             [(41.5, 1400), (44.0, 430), (49.5, 480)], [(41.5, 430), (44.0, 430), (49.5, 480)], 5.6),
            ("grabber", 51.0, 59.0, vt("grabber", (60.0, 0.0, 25.0)), [(51.0, 150), (53.5, 130), (59.0, 105)], [(51.0, 12), (53.5, 18), (59.0, 22)],
             [(51.0, 1400), (53.5, 400), (59.0, 460)], [(51.0, 400), (53.5, 400), (59.0, 460)], 5.6),
        ]
        g_t = vt("grabber", (60.0, 0.0, 25.0))
        center = to_world(0.0, 0.0, 50.0)
        room = Vector((0.0, 0.2, TABLE_Z + 0.02))

        def final_t(t):
            a = smoother((t - 59.0) / 4.0)
            b = smoother((t - 62.0) / 5.0)
            p = g_t(min(t, 59.2)).lerp(center, a)
            return p.lerp(room, b)
        shots.append(("final", 59.0, DURATION, final_t, [(59.0, 105), (62.0, 190), (67.0, 305)], [(59.0, 22), (63.0, 20), (67.0, 23)],
                      [(59.0, 460), (62.0, 1000), (67.0, 3300)], [(59.0, 460), (62.0, 900), (67.0, 2900)], 8.0))
        shots.append(("loop", LOOP[0], LOOP[1], lambda t: to_world(10.0, -10.0, 45.0), [(LOOP[0], -78), (LOOP[1], -52)], [(LOOP[0], 31), (LOOP[1], 27)],
                      1150, 980, 8.0))
        for name, t0, t1, target, az, el, dist, width, fstop in shots:
            make_shot(sc, name, t0, t1, target, az, el, dist, width, fstop)


def param(keys, t):
    if isinstance(keys, (int, float)):
        return float(keys)
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * smoother((t - t0) / (t1 - t0))
    return keys[-1][1]


def make_shot(sc, name, t0, t1, target, az, el, dist, width, fstop):
    cd = bpy.data.cameras.new(f"cam_{name}")
    cd.sensor_width = 36.0
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.004
    cd.clip_end = 40.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cam = link(bpy.data.objects.new(f"cam_{name}", cd))
    i0, i1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    mats, lens, focus = [], [], []
    for i in range(i0, i1 + 1):
        t = i / FPS
        tg = target(t)
        a, e, d = math.radians(param(az, t)), math.radians(param(el, t)), param(dist, t)
        pos = tg + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * d * MM
        q = (tg - pos).to_track_quat("-Z", "Y")
        mats.append(Matrix.LocRotScale(pos, q, None))
        lens.append(max(12.0, min(200.0, 36.0 * d / param(width, t))))
        focus.append(d * MM)
    bake_matrices(cam, mats, frame0=i0 + 1)
    bake_channels(cd, [("lens", 0, lens), ("dof.focus_distance", 0, focus)], frame0=i0 + 1)
    mk = sc.timeline_markers.new(name, frame=i0 + 1)
    mk.camera = cam
    if sc.camera is None:
        sc.camera = cam


def make_ring(name, lo, hi, margin, band):
    x0, y0, x1, y1 = lo.x - margin, lo.y - margin, hi.x + margin, hi.y + margin
    r = min(0.035, (x1 - x0) / 4, (y1 - y0) / 4)
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for k in range(13):
            a = math.radians(a0 + 90 * k / 12)
            pts.append((cx, cy, a))
    bm = bmesh.new()
    inner, outer = [], []
    for cx, cy, a in pts:
        inner.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), 0)))
        outer.append(bm.verts.new((cx + (r + band) * math.cos(a), cy + (r + band) * math.sin(a), 0)))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((inner[i], inner[j], outer[j], outer[i]))
        for loop in f.loops:
            loop[uv_layer].uv = (0.0, 0.0 if loop.vert in inner else 1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    m = bpy.data.materials.new(f"{name}_mat")
    nt = m.node_tree
    n_, ln = nt.nodes, nt.links
    for nd in list(n_):
        if nd.type != "OUTPUT_MATERIAL":
            n_.remove(nd)
    out = next(nd for nd in n_ if nd.type == "OUTPUT_MATERIAL")
    uv = n_.new("ShaderNodeUVMap")
    sep = n_.new("ShaderNodeSeparateXYZ")
    ln.new(uv.outputs["UV"], sep.inputs["Vector"])
    inv = n_.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    ln.new(sep.outputs["Y"], inv.inputs[1])
    pw = n_.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.2
    ln.new(inv.outputs[0], pw.inputs[0])
    glow = n_.new("ShaderNodeValue")
    glow.name = "glow"
    glow.outputs[0].default_value = 0.0
    fac = n_.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    ln.new(pw.outputs[0], fac.inputs[0])
    ln.new(glow.outputs[0], fac.inputs[1])
    em = n_.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.15, 1.0, 0.35, 1)
    em.inputs["Strength"].default_value = 6.0
    tr = n_.new("ShaderNodeBsdfTransparent")
    mix = n_.new("ShaderNodeMixShader")
    ln.new(fac.outputs[0], mix.inputs["Fac"])
    ln.new(tr.outputs[0], mix.inputs[1])
    ln.new(em.outputs[0], mix.inputs[2])
    ln.new(mix.outputs[0], out.inputs["Surface"])
    ob.data.materials.append(m)
    ob.visible_shadow = False
    return ob


def setup_render(engine, pct, samples, out_path):
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, pct
    r.filepath = out_path
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = -0.2
    if engine == "CYCLES":
        r.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        c = sc.cycles
        c.device = "GPU"
        c.samples = samples
        c.use_adaptive_sampling = True
        c.adaptive_threshold = 0.03
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.max_bounces = 6
        c.diffuse_bounces = 3
        c.glossy_bounces = 3
        c.transmission_bounces = 4
        c.sample_clamp_indirect = 6.0
        c.caustics_reflective = False
        c.caustics_refractive = False
        c.use_light_tree = True
    else:
        r.engine = "BLENDER_EEVEE"
        e = sc.eevee
        e.taa_render_samples = samples
        e.use_raytracing = True
        e.use_shadows = True
        e.use_fast_gi = True
        e.fast_gi_method = "GLOBAL_ILLUMINATION"
    compositor(sc)


def compositor(sc):
    ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    try:
        gl.inputs["Type"].default_value = "Bloom"
    except (TypeError, ValueError):
        gl.inputs["Type"].default_value = "BLOOM"
    gl.inputs["Threshold"].default_value = 3.0
    gl.inputs["Strength"].default_value = 0.6
    gl.inputs["Size"].default_value = 0.35
    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out.inputs[0])


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"engine": "CYCLES", "pct": 100, "samples": 64, "frames": "", "out": os.path.join(HERE, "out", "frames"), "save": ""}
    for i in range(0, len(argv), 2):
        opts[argv[i].lstrip("-")] = argv[i + 1]
    return opts


def frame_list(spec, n):
    if not spec:
        return list(range(1, n + 1))
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def main():
    opts = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    show = Show()
    sc = bpy.context.scene
    setup_render(opts["engine"], int(opts["pct"]), int(opts["samples"]), opts["out"])
    if opts["save"]:
        bpy.ops.wm.save_as_mainfile(filepath=opts["save"])
    frames = frame_list(opts["frames"], show.tl.n)
    os.makedirs(opts["out"], exist_ok=True)
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(opts["out"], f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
