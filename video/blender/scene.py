import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from physics import Physics

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
MM = 0.001
TABLE_Z = 0.326
RUG_T = 0.006
FPS = 24
random.seed(7)


def load_meta() -> dict:
    with open(os.path.join(CACHE, "meta.json")) as fh:
        return json.load(fh)


META = load_meta()
LV = META["levels"]
TOP1, TOP2, RAMP_RUN, LANDING = LV["top1"], LV["top2"], LV["ramp_run"], LV["landing"]
FLOOR = (RUG_T - TABLE_Z) / MM
LEVEL = TOP2 - TOP1
HALF_L, HALF_W = LV["deck_l"] / 2, LV["deck_w"] / 2
CLIMB_TOP = (-500.0, -400.0)


def climb_layout():
    r, hl, hw = RAMP_RUN, HALF_L, HALF_W
    top_x, top_y = CLIMB_TOP
    c0 = top_y - hw - 3 * r
    d5 = (top_x, c0 - hw)
    b0 = d5[0] - hl - 2 * r
    d3 = (b0 - hl, d5[1])
    a0 = d3[1] + hw + 3 * r
    ramps = (tuple(((d3[0], a0 - i * r), 270.0, 1 + i) for i in range(3)) + tuple(((b0 + i * r, d3[1]), 0.0, 4 + i) for i in range(2))
             + tuple(((top_x, c0 + i * r), 90.0, 6 + i) for i in range(3)))
    decks = ((d3[0], d3[1], 3), (d5[0], d5[1], 5), (top_x, top_y, 8))
    seams = (tuple((d3[0], a0 - (i + 1) * r, 270.0, i + 1, n) for i, n in enumerate((1, 2, 3)))
             + tuple((b0 + i * r, d3[1], 0.0, 3 + i, n) for i, n in enumerate((1, 3, 1)))
             + tuple((top_x, c0 + i * r, 90.0, 5 + i, n) for i, n in enumerate((3, 3, 3, 1))))
    columns = ((d3[0] - hl + 20.0, d3[1] - hw + 20.0, 3, 2), (d5[0] + hl - 20.0, d5[1] - hw + 20.0, 5, 2))
    return ramps, decks, seams, columns, a0


RAMPS, DECKS, SEAMS, COLUMNS, CLIMB_START = climb_layout()


def seam_z(k):
    return FLOOR + LEVEL * k


def srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h: str):
    h = h.lstrip("#")
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


PALETTE = {
    "#e3c99a": "ply", "#cfae78": "ply_dark", "#d9b77e": "ply", "#1f1f22": "pla_black", "#f2b705": "pla_yellow", "#3b4046": "pla_dark",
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
            "pla_black": lambda: self.printed("pla_black", hex_lin("#1f1f22"), rough=0.62),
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
    _, side = np.unique(np.round(np.abs(normals), 2), axis=0, return_inverse=True)
    facing = int(np.argmax(np.bincount(side.ravel(), weights=area)))
    d = normals[int(np.argmax(np.where(side.ravel() == facing, area, 0.0)))]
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
    for cx, cy, k in DECKS:
        if abs(x - cx) <= HALF_L and abs(y - cy) <= HALF_W:
            return seam_z(k) + t
    for (x0, y0), h, k in RAMPS:
        ux, uy = math.cos(math.radians(h)), math.sin(math.radians(h))
        u = (x - x0) * ux + (y - y0) * uy
        w = (y - y0) * ux - (x - x0) * uy
        if 0 <= u <= RAMP_RUN and abs(w) <= HALF_W:
            return ramp_z(u, seam_z(k - 1) + t, seam_z(k) + t)
    if abs(x) <= 700 and abs(y) <= 400:
        return table_height(x, y)
    return FLOOR


def table_height(x, y):
    t = LV["t"]
    dl, dw = 2 * HALF_L, 2 * HALF_W
    yx, yy = LV["yard"]
    if -RAMP_RUN - dl <= x <= -dl and 0 <= y <= dw:
        return ramp_z(x + RAMP_RUN + dl, t, TOP1)
    if -RAMP_RUN <= x <= 0 and 0 <= y <= dw:
        return ramp_z(x + RAMP_RUN, TOP1, TOP2)
    if 0 <= x <= dl and 0 <= y <= dw:
        return TOP2
    if dl <= x <= dl + RAMP_RUN and -dw <= y <= 0:
        return ramp_z(dl + RAMP_RUN - x, t, TOP1)
    if -dl <= x <= dl and -dw <= y <= dw:
        return TOP1
    if -yx <= x <= yx and -yy <= y <= yy:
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


def densify(me, max_len):
    bm = bmesh.new()
    bm.from_mesh(me)
    while True:
        long = [e for e in bm.edges if e.calc_length() > max_len]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
    bm.to_mesh(me)
    bm.free()


class TrackBand:
    def __init__(self, obj, side, rear, front, zc, pitch_r):
        self.obj, self.side = obj, side
        densify(obj.data, 2.0 * MM)
        self.xr, self.xf, self.zc, self.r0 = rear, front, zc, pitch_r
        n = len(obj.data.vertices)
        co = np.zeros(n * 3)
        obj.data.vertices.foreach_get("co", co)
        self.co = co.reshape(n, 3)
        x, z = self.co[:, 0], self.co[:, 2]
        straight = front - rear
        self.loop = 2 * straight + 2 * math.pi * pitch_r
        arc_f, arc_r = np.arctan2(z - zc, x - front), np.mod(np.arctan2(z - zc, x - rear), 2 * math.pi)
        top, bottom = (x > rear) & (x < front) & (z >= zc), (x > rear) & (x < front) & (z < zc)
        self.s = np.where(top, x - rear, np.where(bottom, straight + math.pi * pitch_r + front - x,
                          np.where(x >= front, straight + pitch_r * (math.pi / 2 - arc_f), 2 * straight + math.pi * pitch_r + pitch_r * (1.5 * math.pi - arc_r))))
        self.r = np.where(top, z - zc, np.where(bottom, zc - z, np.where(x >= front, np.hypot(x - front, z - zc), np.hypot(x - rear, z - zc))))

    def apply(self, d):
        L, r0 = self.xf - self.xr, self.r0
        s = np.mod(self.s + d, self.loop)
        a1, a2, a3 = L, L + math.pi * r0, 2 * L + math.pi * r0
        phi_f = math.pi / 2 - (s - a1) / r0
        phi_r = 1.5 * math.pi - (s - a3) / r0
        x = np.select([s < a1, s < a2, s < a3], [self.xr + s, self.xf + self.r * np.cos(phi_f), self.xf - (s - a2)], self.xr + self.r * np.cos(phi_r))
        z = np.select([s < a1, s < a2, s < a3], [self.zc + self.r, self.zc + self.r * np.sin(phi_f), self.zc - self.r], self.zc + self.r * np.sin(phi_r))
        co = self.co.copy()
        co[:, 0], co[:, 2] = x, z
        self.obj.data.vertices.foreach_set("co", co.ravel())
        self.obj.data.update()


DOCK_SLIDE_S = 0.3
PIN_RISE, PIN_S = 30.0, 0.35
SPIN_KEYS = ("wheel_rear", "wheel_front", "drive_hub", "axle_front")


class Vehicle:
    def __init__(self, name, tl, channel, tracked=False, rest_u=0.0):
        self.name = name
        self.rest_u = rest_u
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
            elif bname.startswith(SPIN_KEYS):
                pos = "front" if "_front" in bname else "rear"
                side = "left" if bname.endswith("left") else "right"
                rest.setdefault((pos, side), []).append(o)
            else:
                o.parent = self.root
        self.wheel_r = META["wheel_r"]
        for key, objs in rest.items():
            lo, hi = bbox(objs)
            c = (lo + hi) / 2
            pv = empty(f"{name}_spin_{key[0]}_{key[1]}", self.root)
            pv.matrix_basis = Matrix.Translation((c.x, 0.0, c.z))
            pv["side"] = key[1]
            for o in objs:
                o.parent = pv
                o.matrix_parent_inverse = Matrix.Translation((-c.x, 0.0, -c.z))
            self.pivots[key] = pv
        if tracked:
            self.wheel_r = META["track_r"]
        self.drive = []
        self.acts = []
        self.leds = []
        self.top = set()
        self.mount_spec = None
        self.mount_mats = None
        self.setup_leds()

    def mount_top(self, t0, t1, rise):
        self.top = {c for c in set(self.occ_of.values()) if c.startswith(f"{self.name}_")}
        self.mount = empty(f"{self.name}_mount", self.root)
        self.mount_spec = (t0, t1, rise)
        self.pin = empty(f"{self.name}_pin", self.mount)
        f0 = int(round(t0 * FPS)) + 1
        for occ in self.top:
            if occ in self.occ_empties:
                self.occ_empties[occ].parent = self.mount
        for bname, o in self.meshes.items():
            if self.occ_of.get(bname) in self.top:
                if self.occ_of[bname] not in self.occ_empties:
                    o.parent = self.pin if bname.endswith("_lock_pin") else self.mount
                for fr, hide in ((1, True), (f0, False)):
                    o.hide_render = hide
                    o.keyframe_insert("hide_render", frame=fr)

    def setup_leds(self):
        pattern = [(self.channel >> b) & 1 for b in range(3)]
        for i in range(4):
            o = self.meshes.get(f"led_{i}")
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
        u = self.rest_u
        for t0, t1, u0, u1, ease in sorted(self.acts):
            if t >= t1:
                u = u1
            elif t >= t0:
                u = u0 + (u1 - u0) * ease((t - t0) / (t1 - t0))
        return u

    def lift_at(self, i):
        return (self.rest_u - self.us[i]) / self.rest_u if self.rest_u else self.us[i]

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
            total = sum(math.dist(seg[i], seg[i + 1]) for i in range(len(seg) - 1))
            s = a * total
            px, py = along(seg, s)
            ax, ay = along(seg, min(total, s + TANGENT_SPAN))
            bx, by = along(seg, max(0.0, s - TANGENT_SPAN))
            dh = math.degrees(math.atan2(ay - by, ax - bx))
            heading, rev = extra
            want = heading if heading is not None else (dh + 180.0 if rev else dh)
            h += ((want - h + 180.0) % 360.0 - 180.0) * min(1.0, s / TANGENT_SPAN)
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
        if self.mount_spec:
            t0, t1, rise = self.mount_spec
            slide = META["dock_slide"]
            self.mount_mats = [Matrix.Translation((slide * MM * (1.0 - smooth((t - t1 - 0.05) / DOCK_SLIDE_S)), 0, rise * MM * (1.0 - smoother((t - t0) / (t1 - t0)))))
                               for t in tl.times]
            bake_matrices(self.mount, self.mount_mats)
            t_pin = t1 + 0.1 + DOCK_SLIDE_S
            bake_matrices(self.pin, [Matrix.Translation((0, 0, PIN_RISE * MM * (1.0 - smooth((t - t_pin) / PIN_S)))) for t in tl.times])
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
            dh = math.radians((h1 - h0 + 180.0) % 360.0 - 180.0) * 50.0
            dist["left"].append(dist["left"][-1] + ds - dh)
            dist["right"].append(dist["right"][-1] + ds + dh)
        self.roll = dist
        for (pos, side), pv in self.pivots.items():
            base = pv.matrix_basis.copy()
            bake_matrices(pv, [base @ Matrix.Rotation(d / self.wheel_r, 4, "Y") for d in dist[side]])

    def world_of(self, occ, frame_index, rest=Matrix.Identity(4)):
        m = self.root_mats[frame_index]
        if occ in self.top:
            m = m @ self.mount_mats[frame_index]
        if occ in self.occ_mats:
            m = m @ self.occ_mats[occ][frame_index]
        return m @ rest

    def collider_parts(self, skip=("screw", "nylock", "bushing", "nut", "washer", "_ring", "pin", "pcb", "battery", "motor", "gear",
                                   "bearing", "led", "ic_", "cell", "switch", "wire", "magnet")):
        groups = {}
        for bname, o in self.meshes.items():
            if any(k in bname for k in skip) or o.parent is not None and o.parent.name.startswith(f"{self.name}_spin"):
                continue
            groups.setdefault(self.occ_of.get(bname), []).append((o.data, Matrix.Identity(4)))
        return groups

    def track_bands(self):
        out = []
        for side in ("left", "right"):
            o = self.meshes.get(f"track_band_{side}")
            if o is None:
                continue
            rear, front = (self.pivots[(pos, side)].matrix_basis.translation for pos in ("rear", "front"))
            out.append(TrackBand(o, side, rear.x, front.x, (rear.z + front.z) / 2, self.wheel_r * MM))
        return out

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
    m["rug"] = fabric("rug", (0.40, 0.37, 0.33, 1), bump=0.35)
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
    box("rug", (3.0, 2.4, RUG_T), (-0.1, -0.1, RUG_T / 2), m["rug"], bevel=0.003)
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


class Kit:
    def __init__(self):
        meshes, _ = import_glb("kit", "kit")
        roles = META["kit"]["roles"]
        self.src = {}
        for i, (role, plist) in enumerate(roles.items()):
            o = merge([meshes[b] for b in plist[0] if b in meshes], f"kit_{role}")
            o.data.transform(Matrix.Translation((-i * META["kit_pitch"] * MM, 0, 0)))
            for c in list(o.users_collection):
                c.objects.unlink(o)
            self.src[role] = o
        self.n = 0

    def place(self, role, x, y, z, heading=0.0):
        ob = self.src[role].copy()
        ob.name = f"climb_{role}_{self.n}"
        self.n += 1
        link(ob)
        ob.matrix_world = Matrix.Translation(to_world(x, y, z)) @ Matrix.Rotation(math.radians(heading), 4, "Z")
        return ob


def build_climb():
    kit = Kit()
    t = LV["t"]
    surf, rest = [], []
    for (x0, y0), h, k in RAMPS:
        surf.append(kit.place("ramp", x0, y0, seam_z(k - 1) + t, h))
    for cx, cy, k in DECKS:
        surf.append(kit.place("deck", cx, cy, seam_z(k) + t))
    for i, (x, y, h, k, n) in enumerate(SEAMS):
        base = seam_z(k - n)
        if k > n:
            rest += book_stack(f"books_{i}", x, y, base - FLOOR, random.Random(20 + i), h + 90.0)
        lx, ly = -math.sin(math.radians(h)), math.cos(math.radians(h))
        for sgn in (-1, 1):
            cx, cy = x + sgn * 60.0 * lx, y + sgn * 60.0 * ly
            rest.append(kit.place("foot", cx, cy, base, h))
            if n > 1:
                rest.append(kit.place(f"pylon_{n - 1}", cx, cy, base + t, h))
            rest.append(kit.place("portal", cx, cy, seam_z(k) - LEVEL + t, h))
        if n > 1:
            rest.append(kit.place("deck", x, y, seam_z(k) - LEVEL + t, h))
    for i, (x, y, k, n) in enumerate(COLUMNS):
        base = seam_z(k - n)
        rest += book_stack(f"column_books_{i}", x, y, base - FLOOR, random.Random(40 + i), 0.0, 0.55)
        rest.append(kit.place("foot", x, y, base))
        rest.append(kit.place(f"pylon_{n}", x, y, base + t))
    return surf, rest


BOOK_COLORS = ("#2f4a3a", "#a4472e", "#26344d", "#c89b3c", "#6b6f72", "#7a2e35", "#3d5f6e", "#b8a98a")


def book_stack(name, cx, cy, total, rng, rot0=0.0, size=1.0):
    n = max(1, round(total / 34.0))
    hs = [rng.uniform(28.0, 40.0) for _ in range(n)]
    k = total / sum(hs)
    hs = [h * k for h in hs]
    pages = MATS.principled("pages", (0.86, 0.82, 0.72, 1), rough=0.85, spec=0.2)
    objs = []
    z = FLOOR
    for i, h in enumerate(hs):
        w, d = size * rng.uniform(235.0, 275.0), size * rng.uniform(172.0, 188.0)
        bx, by = cx + rng.uniform(-6.0, 6.0) * size, cy + rng.uniform(-4.0, 4.0) * size
        rot = math.radians(rot0 + rng.uniform(-3.0, 3.0)) + (math.pi if rng.random() < 0.5 else 0.0)
        cover = MATS.principled(f"{name}_cover_{i}", hex_lin(rng.choice(BOOK_COLORS)), rough=0.72, spec=0.3)
        c, s_ = math.cos(rot), math.sin(rot)

        def at(dx, dy, dz, bx=bx, by=by, z=z, c=c, s_=s_):
            return to_world(bx + c * dx - s_ * dy, by + s_ * dx + c * dy, z + dz)
        b = 2.6
        objs.append(box(f"{name}_{i}_bottom", (w * MM, d * MM, b * MM), at(0, 0, b / 2), cover, bevel=0.0006, segs=2, rot=rot))
        objs.append(box(f"{name}_{i}_top", (w * MM, d * MM, b * MM), at(0, 0, h - b / 2), cover, bevel=0.0006, segs=2, rot=rot))
        objs.append(box(f"{name}_{i}_spine", (w * MM, b * MM, h * MM), at(0, -d / 2 + b / 2, h / 2), cover, bevel=0.0008, segs=2, rot=rot))
        objs.append(box(f"{name}_{i}_pages", ((w - 6) * MM, (d - 4) * MM, (h - 2 * b) * MM), at(0, 0.5, h / 2), pages, rot=rot))
        z += h
    return objs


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
PRESSES = [(2.2, 1), (13.0, 2), (25.6, 1), (47.2, 3), (55.5, 4), (65.3, 5)]
REMOTE_AT = (-800.0, -610.0, 25.0)
DURATION = 83.5
LOOP = (84.5, 88.5)
FRAMES = {"landscape": (1920, 1080), "portrait": (1080, 1920)}
CLOSE, ROOMY = (0.66, 13), (0.8, 13)
PORTRAIT = {"intro": ([(0.9, 0.78), (3.2, 1.05)], 6), "remote": (1.15, 6), "climb_wide": (0.84, 14), "combo": (0.92, 15), "forklift": ROOMY, "grabber": ROOMY,
            "final": (ROOMY[0], [(74.1, ROOMY[1]), (79.0, 20)])}


def reframe(aspect, name):
    if aspect == "landscape":
        return 1.0, 0.0
    return PORTRAIT.get("remote" if name.startswith("remote") else name, CLOSE)


PARK = (DECKS[0][0], CLIMB_START + 159.0)
HEAP = (PARK[0] - 230.0, -50.0)
LOADER_CARRY = 0.8
LOADER_IN = 35.0
LIP_REACH = 40.0
COMBO_IN, COMBO_LANE = 62.0, -232.0
FRICTION = {"combo_scoop:1": 0.2, "loader_bucket:1": 0.45, "dump_bed:1": 0.85}
LIP_FRICTION = 0.02
LOADER_LEVEL = 0.72
TIP_AT = (-440.0, -230.0)
PHYS_END = 64.0
FORK = META["fork"]
FORK_DRIVE_IN = 126.0
FORK_CARRIAGE = "fork_head:1"
GRAB_CARRIAGE = "grab_head:1"
MID = (-450.0, -450.0, -150.0)


def build_site():
    meshes, _ = import_glb("site", "site")
    unseen = {n for piece in META["site"]["roles"].get("collider_only", []) for n in piece}
    for b, o in meshes.items():
        o.matrix_world = Matrix.Translation((0, 0, TABLE_Z))
        o.hide_render = b in unseen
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


TANGENT_SPAN = 12.0


def along(seg, s):
    for i in range(len(seg) - 1):
        ln = math.dist(seg[i], seg[i + 1])
        if s <= ln or i == len(seg) - 2:
            f = s / ln if ln > 0 else 1.0
            return seg[i][0] + (seg[i + 1][0] - seg[i][0]) * f, seg[i][1] + (seg[i + 1][1] - seg[i][1]) * f
        s -= ln
    return seg[-1]


def bezier(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(1, n + 1):
        t = i / n
        w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        pts.append(tuple(sum(wk * p[j] for wk, p in zip(w, (p0, p1, p2, p3))) for j in (0, 1)))
    return pts


def lip_wedge(v, body):
    lo, hi = bbox([v.meshes[body]], Matrix.Identity(4))
    x0, x1 = hi.x - 2 * MM, hi.x + LIP_REACH * MM
    y0, y1 = lo.y + MM, hi.y - MM
    zt, zb = hi.z, -1.5 * MM
    me = bpy.data.meshes.new(f"{body}_wedge")
    me.from_pydata([(x0, y0, zt), (x0, y1, zt), (x1, y1, zb), (x1, y0, zb), (x0, y0, zb), (x0, y1, zb)], [],
                   [(0, 1, 2, 3), (4, 3, 2, 5), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)])
    return me


class Show:
    def __init__(self, aspect="landscape"):
        self.aspect = aspect
        self.frame = FRAMES[aspect]
        self.tl = Timeline(DURATION)
        sc = bpy.context.scene
        sc.render.fps = FPS
        sc.frame_start = 1
        sc.frame_end = self.tl.n
        build_room()
        build_lights()
        self.climb, self.towers = build_climb()
        self.site = build_site()
        self.cargo = Cargo()
        self.v = {}
        for name, ch, tracked in (("dump", 1, False), ("loader", 2, True), ("combo", 3, False), ("forklift", 4, False), ("grabber", 5, False)):
            self.v[name] = Vehicle(name, self.tl, GRAY[ch], tracked, META["combo_rest"] if name == "combo" else 0.0)
        self.v["dump"].mount_top(6.9, 8.4, 230.0)
        self.choreograph()
        for v in self.v.values():
            v.bake(self.tl)
        self.cargo_motion()
        self.run_tracks()
        self.remote()
        self.rings()
        self.leds()
        self.cameras()

    def run_tracks(self):
        bands = [(v, b) for v in self.v.values() for b in v.track_bands()]

        def roll(scene, depsgraph=None):
            i = min(max(scene.frame_current - 1, 0), self.tl.n - 1)
            for v, b in bands:
                b.apply(v.roll[b.side][i] * MM)
        bpy.app.handlers.frame_change_pre.append(roll)

    def loader_reach(self):
        ld, du = self.v["loader"], self.v["dump"]
        body = [o for n, o in ld.meshes.items() if ld.occ_of.get(n) not in ld.occ_empties]
        _, front = bbox(body, Matrix.Identity(4))
        lo, hi = bbox(list(du.meshes.values()), Matrix.Identity(4))
        blo, bhi = bbox([du.meshes["dump_floor"]], Matrix.Identity(4))
        return PARK[0] - max(-lo.y, hi.y) / MM - front.x / MM - 1.0, PARK[1] - (blo.x + bhi.x) / 2 / MM

    def choreograph(self):
        v = self.v
        du = v["dump"]
        du.at_rest((-900.0, 60.0), 270.0)
        du.move(3.8, 6.4, [(-900.0, -120.0)])
        du.move(9.2, 12.2, bezier((-900.0, -120.0), (-900.0, -240.0), (PARK[0], PARK[1] + 130.0), PARK))
        du.move(26.5, 31.0, [DECKS[0][:2]])
        du.turn(31.1, 32.0, 270.0, 360.0)
        du.move(32.1, 35.0, [DECKS[1][:2]])
        du.turn(35.1, 36.0, 0.0, 90.0)
        du.move(36.1, 40.6, [(CLIMB_TOP[0], TIP_AT[1])])
        du.turn(40.8, 41.8, 90.0, 180.0)
        du.move(42.0, 42.8, [TIP_AT], reverse=True)
        du.act(43.0, 44.8, 0.0, 1.0)
        du.move(45.2, 46.0, [(TIP_AT[0] - 80.0, TIP_AT[1])])
        du.act(46.1, 47.4, 1.0, 0.0)
        out = (TIP_AT[0] - 95.0, TIP_AT[1])
        du.move(74.2, 74.9, [out])
        du.turn(75.0, 76.2, 180.0, 270.0)
        du.move(76.3, 83.5, bezier(out, (out[0], out[1] - 70.0), (CLIMB_TOP[0], out[1] - 100.0), (CLIMB_TOP[0], CLIMB_TOP[1] - 20.0))
                + [(CLIMB_TOP[0], CLIMB_TOP[1] - 360.0)])
        ld = v["loader"]
        dump_x, dump_y = self.loader_reach()
        ld.at_rest((HEAP[0], HEAP[1] - 180.0), 90.0)
        ld.move(13.9, 15.1, [(HEAP[0], HEAP[1] - LOADER_IN)])
        ld.act(15.1, 15.8, 0.0, 0.3)
        clear = (HEAP[0], HEAP[1] - 170.0)
        back = (HEAP[0] - 220.0, dump_y)
        ld.move(15.9, 16.6, [clear], reverse=True)
        arc = bezier(clear, (clear[0], clear[1] - 130.0), (back[0] + 110.0, dump_y), back)
        ld.move(16.7, 19.5, arc, reverse=True)
        ld.move(19.6, 20.9, [(dump_x - 120.0, dump_y)])
        ld.act(21.0, 21.6, 0.3, LOADER_LEVEL)
        ld.move(21.65, 22.05, [(dump_x - 70.0, dump_y)])
        ld.act(22.1, 22.6, LOADER_LEVEL, LOADER_CARRY)
        ld.move(22.65, 23.15, [(dump_x, dump_y)])
        ld.act(23.2, 23.9, LOADER_CARRY, 1.0)
        ld.act(24.0, 24.2, 1.0, 0.94)
        ld.act(24.2, 24.4, 0.94, 1.0)
        ld.act(24.5, 24.9, 1.0, LOADER_CARRY)
        ld.move(25.0, 25.6, [(dump_x - 120.0, dump_y)], reverse=True)
        ld.act(25.4, 26.1, LOADER_CARRY, 0.3)
        fk = v["forklift"]
        place = (-2 * HALF_L - FORK["edge_x"], -HALF_W)
        pick = (place[0] - FORK_DRIVE_IN, place[1])
        crate = (pick[0] + FORK["crate_x"], pick[1])
        cb = v["combo"]
        dump_y = crate[1] - FORK["crate_hw"] - 1.0 + self.rear_x(cb, FORK["crate_top"] + 2.0)
        cb.at_rest((crate[0] + 150.0, COMBO_LANE), 180.0)
        cb.move(48.2, 50.0, [(crate[0] - COMBO_IN, COMBO_LANE)])
        rest = META["combo_rest"]
        cb.act(50.1, 51.0, rest, 0.0)
        cb.act(51.3, 52.4, 0.0, rest)
        cb.move(51.2, 51.7, [(crate[0], COMBO_LANE)], reverse=True)
        cb.turn(51.8, 52.4, 180.0, 270.0)
        cb.move(52.5, 53.0, [(crate[0], dump_y)], reverse=True)
        cb.act(53.1, 53.9, rest, 1.0)
        cb.act(54.3, 55.0, 1.0, rest)
        cb.move(55.1, 56.4, bezier((crate[0], dump_y), (crate[0], dump_y - 50.0), (crate[0] + 80.0, -255.0), (crate[0] + 190.0, -255.0)))
        pick_h, touch_h = FORK["pickup"], FORK["pickup"] + TOP1 - LV["t"]
        u_lift, u_clear, u_place = (self.u_for_rise(fk, FORK_CARRIAGE, Vector((0.12, 0, 0)), h) for h in (pick_h + 8.0, touch_h + 10.0, touch_h - 3.5))
        fk.at_rest((pick[0] - 136.0, pick[1]), 0.0)
        fk.move(56.5, 57.6, [pick])
        fk.act(57.7, 58.2, 0.0, u_lift)
        fk.act(58.3, 59.3, u_lift, u_clear)
        fk.move(59.4, 60.6, [place])
        fk.act(60.7, 61.5, u_clear, u_place)
        fk.move(61.6, 62.6, [(pick[0] - 20.0, pick[1])], reverse=True)
        fk.act(62.7, 63.7, u_place, 0.0)
        lane = 240.0
        fk.move(75.8, 76.6, [(-490.0, pick[1])], reverse=True)
        fk.turn(77.2, 78.2, 0.0, 90.0)
        fk.move(78.3, 83.5, bezier((-490.0, pick[1]), (-490.0, lane - 60.0), (-450.0, lane), (-320.0, lane)) + [(-100.0, lane)])
        self.crate_lift = (57.7, 60.7, touch_h)
        gb = v["grabber"]
        reach = self.cargo.pieces["grab_pylon"][0]["rest"][0] / MM
        node = (2 * HALF_L - LV["grid"] / 2, HALF_W - LV["grid"] / 2)
        place = (node[0] - reach, node[1])
        gb.at_rest((-260.0, 250.0), 180.0)
        gb.move(66.4, 67.3, [(-310.0, 250.0)])
        gb.act(67.4, 68.4, 0.0, META["grab_closed_u"])
        gb.act(68.5, 69.1, META["grab_closed_u"], 1.0)
        gb.move(69.2, 73.4, bezier((-310.0, 250.0), (-470.0, 250.0), (-560.0, place[1]), (-440.0, place[1])) + [place])
        gb.act(73.5, 74.4, 1.0, 0.0)
        gb.move(74.6, 80.0, [(-320.0, place[1])], reverse=True)
        gb.move(80.7, 82.1, [(-480.0, place[1])], reverse=True)
        gb.turn(82.2, 83.5, 0.0, 180.0)
        self.pylon_hold = (67.4, 74.45)

    def cargo_motion(self):
        c, v, tl = self.cargo, self.v, self.tl
        lb = c.pieces["loose_blocks"]
        decor = ((3, 60.0, -290.0, 10.0, None), (8, 90.0, -250.0, 50.0, None), (9, 88.0, -252.0, 5.0, 16.0 + LV["t"]),
                 (10, 450.0, -250.0, 15.0, None), (11, 490.0, -205.0, 60.0, None), (12, 515.0, -265.0, 30.0, None), (13, -660.0, -150.0, 25.0, None))
        for i, x, y, yaw, z in decor:
            c.loose("loose_blocks", i, x, y, yaw, z)
        for i, (x, y, yaw) in enumerate(((60.0, 330.0, 0.0), (-150.0, 330.0, 20.0), (140.0, -340.0, 10.0))):
            c.loose("loose_pylons", i, x, y, yaw)
        heap = c.pieces["loader_blocks"] + c.pieces["dump_blocks"] + [lb[i] for i in range(4, 8)]
        fk = v["forklift"]
        t_in, t_lower, touch_h = self.crate_lift
        p = Vector((0.12, 0, 0))
        u_c, u_touch = (self.u_for_rise(fk, FORK_CARRIAGE, p, h) for h in (FORK["pickup"], touch_h))
        i_out = next(i for i in range(int(round(t_lower * FPS)), tl.n) if fk.us[i] <= u_touch)
        crate = c.pieces["crate"][0]
        crate_mats = carried(fk, FORK_CARRIAGE, tl, (t_in, i_out / FPS), lambda k: rest_of(crate), u_c)
        bake_matrices(crate, crate_mats)
        self.physics(heap, crate, crate_mats)
        for i in range(3):
            c.loose("loose_blocks", i, 480.0 + 30.0 * i, -300.0, 20.0 * i)
        fk = v["forklift"]
        gb = v["grabber"]
        py = c.pieces["grab_pylon"][0]
        u_g = self.u_for_rise(gb, GRAB_CARRIAGE, Vector(py["rest"]), META["grab_drop"])
        bake_matrices(py, carried(gb, GRAB_CARRIAGE, tl, self.pylon_hold, lambda k: rest_of(py), u_g))

    def physics(self, heap, crate, crate_mats):
        tl, v = self.tl, self.v
        rng = random.Random(5)
        pre = Physics(72, FPS, CACHE, bake_matrices)
        pre.static("ground", [bpy.data.objects["rug"]])
        slots = [(i, j, 0) for i in (-1, 0, 1) for j in (-1, 0, 1)] + [(i, j, 1) for i in (-0.5, 0.5) for j in (-0.5, 0.5)] + [(0, 0, 2)]
        for o, (i, j, k) in zip(heap, slots):
            x, y = HEAP[0] + 30.0 * i + rng.uniform(-3, 3), HEAP[1] + 30.0 * j + rng.uniform(-3, 3)
            rot = Euler((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, 2 * math.pi))).to_matrix().to_4x4()
            pre.active(o.name, o.data, Matrix.Translation(to_world(x, y, FLOOR + 2.0 + 24.0 * k)) @ rot)
        settled = [ms[-1] for ms in pre.run()]
        n = int(round(PHYS_END * FPS)) + 1
        ph = Physics(n, FPS, CACHE, bake_matrices)
        ph.static("world", [bpy.data.objects["rug"], bpy.data.objects["table_top"]] + self.climb + list(self.site.values()))
        wedges = {("loader", "loader_bucket:1"): "loader_bucket_floor", ("combo", "combo_scoop:1"): "combo_scoop_floor"}
        for name in ("loader", "dump", "combo"):
            vv = v[name]
            for occ, parts in vv.collider_parts().items():
                mats = [vv.world_of(occ, i) for i in range(n)]
                if (name, occ) in wedges:
                    tucked = [m @ Matrix.Translation((-LIP_REACH * MM * smooth((vv.lift_at(i) - 0.08) / 0.15), 0, 0)) for i, m in enumerate(mats)]
                    ph.kinematic(f"{name}_{occ}_lip", [(lip_wedge(vv, wedges[(name, occ)]), Matrix.Identity(4))], tucked, friction=LIP_FRICTION)
                ph.kinematic(f"{name}_{occ}", parts, mats, friction=FRICTION.get(occ, 0.4))
        ph.kinematic("crate", [(crate.data, Matrix.Identity(4))], crate_mats[:n], friction=0.5)
        for o, m in zip(heap, settled):
            ph.active(o.name, o.data, m, sleeping=True)
        for o, ms in zip(heap, ph.run()):
            bake_matrices(o, ms + [ms[-1]] * (tl.n - n))

    def rear_x(self, v, below_mm):
        return min(vt.co.x for o in v.meshes.values() for vt in o.data.vertices if vt.co.z < below_mm * MM) / MM

    def u_for_rise(self, v, occ, p, rise_mm):
        for i in range(401):
            u = i / 400
            if (v.motion.at(occ, u) @ p).z - p.z >= rise_mm * MM:
                return u
        return 1.0

    def remote(self):
        meshes, _ = import_glb("remote", "remote")
        x, y, yaw = REMOTE_AT
        self.remote_mat = Matrix.Translation(to_world(x, y, FLOOR)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        root = empty("remote_root")
        root.matrix_basis = self.remote_mat
        for o in meshes.values():
            o.parent = root
        self.remote_meshes = meshes
        leds = [meshes[f"remote_led_d{i}"] for i in range(1, 5)]
        lo, hi = bbox(leds)
        self.remote_led = (lo + hi) / 2
        self.remote_led_mats = []
        for i, o in enumerate(leds):
            m = MATS.emissive(f"remote_led_{i}", hex_lin("#ff3a20" if i == 0 else "#29e06a"), 0.0, base=(0.8, 0.85, 0.8, 1))
            o.data.materials.clear()
            o.data.materials.append(m)
            self.remote_led_mats.append(m)
        sw = meshes["remote_switch_sw8"]
        for t, _ in PRESSES:
            fr = int(round(t * FPS)) + 1
            for df, dz in ((-3, 0.0), (0, -0.0004), (3, -0.0004), (6, 0.0)):
                sw.location = (0, 0, dz)
                sw.keyframe_insert("location", index=2, frame=fr + df)

    def selections(self, v):
        return [int(round(t * FPS)) + 1 for t, ch in PRESSES if GRAY[ch] == v.channel]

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
                sock.keyframe_insert("default_value", frame=fr)
                sock.default_value = on if (GRAY[ch] >> bit) & 1 else 0.0
                sock.keyframe_insert("default_value", frame=fr + 2)
        base = 6.0
        for v in self.v.values():
            sels = self.selections(v)
            for m, lit in v.leds:
                sock = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
                keys = [(1, base * lit)]
                for fr in sels:
                    keys += [(fr, base * lit), (fr + 3, 40.0 * lit), (fr + int(0.5 * FPS), 12.0 * lit), (fr + int(1.0 * FPS), 40.0 * lit),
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
            keys = [(1, 0.0)]
            for fr in self.selections(v):
                keys += [(fr + 3, 0.0), (fr + 10, 1.0), (fr + int(2.6 * FPS), 1.0), (fr + int(3.6 * FPS), 0.0)]
            for k, val in keys:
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

        body = self.remote_mat @ Vector((0.0, 0.0, 15.0 * MM))

        def remote_t(t):
            return led

        def intro_t(t):
            return body.lerp(led, smoother((t - 0.9) / 2.3))
        shots = [("intro", 0.0, 3.5, intro_t, [(0.0, yaw - 125), (0.9, yaw - 118), (3.2, yaw - 100)], [(0.0, 42), (0.9, 40), (3.2, 36)],
                  [(0.0, 420), (0.9, 400), (3.2, 175)], [(0.0, 190), (0.9, 180), (3.2, 70)], 5.6)]
        for n, (t, ch) in enumerate(PRESSES[1:]):
            side = -1 if n % 2 else 1
            shots.append((f"remote_{n}", t - 0.7, t + 0.8, remote_t, [(t - 0.7, yaw - 90 + side * 28), (t + 0.8, yaw - 90 + side * 12)],
                          [(t - 0.7, 44), (t + 0.8, 38)], [(t - 0.7, 200), (t + 0.8, 165)], [(t - 0.7, 88), (t + 0.8, 74)], 2.8))
        vt = self.vehicle_target
        shots += [
            ("assemble", 3.5, 12.3, vt("dump", (0.0, 0.0, 45.0)), [(3.5, 150), (6.4, 175), (8.7, 190), (12.3, 215)],
             [(3.5, 10), (6.4, 18), (8.7, 20), (12.3, 22)], [(3.5, 1500), (6.4, 520), (8.7, 560), (12.3, 640)],
             [(3.5, 300), (6.4, 380), (8.7, 380), (12.3, 480)], 5.6),
            ("loader", 13.7, 24.9, vt("loader", (60.0, 0.0, 30.0)), [(13.7, 120), (15.5, 105), (18.0, 125), (21.0, 150), (24.9, 135)],
             [(13.7, 10), (15.5, 14), (18.0, 18), (21.0, 22), (24.9, 26)], [(13.7, 1400), (15.5, 480), (18.0, 560), (21.0, 600), (24.9, 640)],
             [(13.7, 420), (15.5, 420), (18.0, 480), (21.0, 540), (24.9, 580)], 5.6),
            ("climb_a", 26.3, 31.1, vt("dump"), [(26.3, 150), (31.1, 185)], [(26.3, 12), (31.1, 22)], [(26.3, 1300), (27.6, 560), (31.1, 620)],
             [(26.3, 420), (27.6, 460), (31.1, 520)], 5.6),
            ("climb_wide", 31.1, 36.1, lambda t: to_world((DECKS[0][0] + DECKS[1][0]) / 2, DECKS[0][1] + 2 * HALF_W, seam_z(3)), [(31.1, -80), (36.1, -60)], [(31.1, 18), (36.1, 22)],
             [(31.1, 1500), (36.1, 1350)], [(31.1, 1100), (36.1, 1000)], 8.0),
            ("climb_b", 36.1, 41.0, vt("dump"), [(36.1, -20), (41.0, 10)], [(36.1, 18), (41.0, 26)], [(36.1, 620), (41.0, 560)],
             [(36.1, 500), (41.0, 460)], 5.6),
            ("tip", 41.0, 47.2, vt("dump"), [(41.0, -60), (47.2, -100)], [(41.0, 22), (47.2, 26)], [(41.0, 520), (47.2, 500)],
             [(41.0, 440), (47.2, 440)], 5.6),
            ("combo", 47.9, 54.9, vt("combo", (-40.0, 0.0, 40.0)), [(47.9, -70), (50.5, -100), (52.6, -165), (54.9, -175)],
             [(47.9, 16), (50.5, 22), (52.6, 30), (54.9, 32)], [(47.9, 1300), (49.0, 480), (52.6, 520), (54.9, 500)],
             [(47.9, 420), (49.0, 420), (52.6, 460), (54.9, 440)], 5.6),
            ("forklift", 56.2, 64.6, vt("forklift", (60.0, 0.0, 40.0)), [(56.2, -78), (58.7, -88), (64.6, -100)], [(56.2, 14), (58.7, 18), (64.6, 24)],
             [(56.2, 1400), (58.7, 430), (64.6, 480)], [(56.2, 430), (58.7, 430), (64.6, 480)], 5.6),
            ("grabber", 66.0, 74.1, vt("grabber", (60.0, 0.0, 25.0)), [(66.0, 150), (68.5, 130), (71.0, 115), (74.1, 85)], [(66.0, 12), (68.5, 18), (74.1, 26)],
             [(66.0, 1400), (68.5, 400), (74.1, 460)], [(66.0, 400), (68.5, 400), (74.1, 460)], 5.6),
        ]
        g_t = vt("grabber", (60.0, 0.0, 25.0))
        center = to_world(*MID)

        def final_t(t):
            return g_t(min(t, 74.3)).lerp(center, smoother((t - 74.1) / 6.0))
        shots.append(("final", 74.1, DURATION, final_t, [(74.1, 85), (77.1, 170), (DURATION, 232)], [(74.1, 22), (78.1, 24), (DURATION, 27)],
                      [(74.1, 460), (77.1, 1100), (DURATION, 3500)], [(74.1, 460), (77.1, 1000), (DURATION, 3000)], 8.0))
        shots.append(("loop", LOOP[0], LOOP[1], lambda t: center, [(LOOP[0], 218), (LOOP[1], 246)], [(LOOP[0], 25), (LOOP[1], 23)],
                      [(LOOP[0], 2900), (LOOP[1], 2700)], 2300, 8.0))
        for name, t0, t1, target, az, el, dist, width, fstop in shots:
            make_shot(sc, name, t0, t1, target, az, el, dist, width, fstop, *reframe(self.aspect, name))


def param(keys, t):
    if isinstance(keys, (int, float)):
        return float(keys)
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * smoother((t - t0) / (t1 - t0))
    return keys[-1][1]


def make_shot(sc, name, t0, t1, target, az, el, dist, width, fstop, scale, lift):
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
        a, e, d = math.radians(param(az, t)), math.radians(param(el, t) + param(lift, t)), param(dist, t)
        pos = tg + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * d * MM
        q = (tg - pos).to_track_quat("-Z", "Y")
        mats.append(Matrix.LocRotScale(pos, q, None))
        lens.append(max(12.0, min(200.0, 36.0 * d / (param(width, t) * param(scale, t)))))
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


def setup_render(engine, pct, samples, out_path, frame=FRAMES["landscape"]):
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = frame[0], frame[1], pct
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
    opts = {"engine": "CYCLES", "pct": 100, "samples": 64, "frames": "", "out": os.path.join(HERE, "out", "frames"), "save": "", "aspect": "landscape", "redo": ""}
    for i in range(0, len(argv), 2):
        opts[argv[i].lstrip("-")] = argv[i + 1]
    return opts


def frame_list(spec, n):
    named = {"": range(1, n + 1), "main": range(1, n + 1), "loop": range(int(round(LOOP[0] * FPS)) + 1, int(round(LOOP[1] * FPS)) + 2),
             "sheet": [int(round(k * DURATION / 28 * FPS)) + 1 for k in range(28)]}
    if spec in named:
        return list(named[spec])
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
    show = Show(opts["aspect"])
    sc = bpy.context.scene
    setup_render(opts["engine"], int(opts["pct"]), int(opts["samples"]), opts["out"], show.frame)
    if opts["save"]:
        bpy.ops.wm.save_as_mainfile(filepath=opts["save"])
    frames = frame_list(opts["frames"], show.tl.n)
    redo = set(frame_list(opts["redo"], show.tl.n)) if opts["redo"] else set()
    os.makedirs(opts["out"], exist_ok=True)
    for f in frames:
        done = os.path.join(opts["out"], f"f_{f:04d}.png")
        if os.path.exists(done) and f not in redo:
            continue
        sc.frame_set(f)
        sc.render.filepath = os.path.join(opts["out"], f"partial_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        os.replace(sc.render.filepath, done)


if __name__ == "__main__":
    main()
