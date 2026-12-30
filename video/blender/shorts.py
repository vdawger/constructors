import json
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diorama_kit as K  # noqa: E402
import dioramas as D  # noqa: E402
import scene as S  # noqa: E402
from physics import Physics  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MM, FPS = S.MM, S.FPS
END = 13.0
TAP = 0.25
PRESS_A, POWER_A = 1.3, 0.5
PRESS_B, POWER_B = 7.1, 6.75
SHOTS = (2.45, 6.65, 7.95, 10.6)
DRIVE_MM_S = 85.0
TURN_DEG_S = 80.0
FRAME = S.FRAMES["portrait"]
CLOSE_SCALE = 0.8
WIDE_SCALE = 1.0
REMOTE_SCALE = 0.65
WIDE_TILT = 14.0
CHANNEL = {"dump": 1, "loader": 2, "combo": 3, "forklift": 4, "grabber": 5}
SLIDE = 3.0 * MM
KIT = ("deck_", "ramp_", "pylon_", "foot_", "long_", "portal_")


def frame(t):
    return int(round(t * FPS)) + 1


def taps(t0, ch):
    return [t0 + n * TAP for n in range(ch)]


def emission(m):
    return m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


def key(sock, fr, val):
    sock.default_value = val
    sock.keyframe_insert("default_value", frame=fr)


class Rig(S.Vehicle):
    def __init__(self, name, tl, grid):
        super().__init__(name, tl, S.GRAY[CHANNEL[name]], name == "loader")
        self.grid = grid

    def move(self, t0, t1, pts, heading=None, reverse=False):
        x, y, _ = self.pose_at(t0)
        seg = [(x, y)] + [tuple(p) for p in pts]
        mm = sum(math.dist(seg[i], seg[i + 1]) for i in range(len(seg) - 1))
        if mm / (t1 - t0) > DRIVE_MM_S:
            raise ValueError(f"{self.name} drives {mm:.0f} mm in {t1 - t0:.2f} s at {t0}: shorten it to {DRIVE_MM_S * (t1 - t0):.0f} mm or less")
        super().move(t0, t1, pts, heading, reverse)

    def turn(self, t0, t1, h0, h1):
        if abs(h1 - h0) / (t1 - t0) > TURN_DEG_S:
            raise ValueError(f"{self.name} turns {abs(h1 - h0):.0f} deg in {t1 - t0:.2f} s at {t0}: give it {abs(h1 - h0) / TURN_DEG_S:.2f} s or more")
        super().turn(t0, t1, h0, h1)

    def matrix_at(self, t):
        x, y, h = self.pose_at(t)
        hr = math.radians(h)
        fx, fy = math.cos(hr), math.sin(hr)
        zf = self.grid.height(x + fx * 43.5, y + fy * 43.5)
        zr = self.grid.height(x - fx * 46.5, y - fy * 46.5)
        pitch = math.atan2(zf - zr, 90.0)
        z = zr + (zf - zr) * 46.5 / 90.0
        m = self.grid.m0 @ Matrix.Translation((x * MM, y * MM, z * MM)) @ Matrix.Rotation(hr, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y")
        return m, (x, y, h)

    def hold(self, u):
        self.act(0.0, 0.001, u, u)

    def follow(self, off=(0.0, 0.0, 30.0), window=0.25):
        def fn(t):
            acc = Vector((0, 0, 0))
            for j in range(7):
                m, _ = self.matrix_at(max(0.0, min(END, t + window * (j / 3 - 1))))
                acc += m @ (Vector(off) * MM)
            return acc / 7
        return fn

    def select(self, t):
        fr = frame(t)
        for m, lit in self.leds:
            sock = emission(m)
            for k, val in ((1, 6.0), (fr, 6.0), (fr + 3, 40.0), (fr + 12, 12.0), (fr + 24, 40.0), (fr + 60, 6.0)):
                key(sock, k, val * lit)
        lo, hi = S.bbox(list(self.meshes.values()), Matrix.Identity(4))
        ring = S.make_ring(f"{self.name}_ring", lo, hi, 16.0 * MM, 22.0 * MM)
        ring.parent = self.root
        ring.location = (0, 0, 0.6 * MM)
        glow = ring.data.materials[0].node_tree.nodes["glow"].outputs[0]
        for k, val in ((1, 0.0), (fr + 3, 0.0), (fr + 10, 1.0), (fr + int(2.6 * FPS), 1.0), (fr + int(3.6 * FPS), 0.0)):
            key(glow, k, val)

    def dump_tailgate(self):
        occ = f"{self.name}_tailgate:1"
        bodies = self.bodies_in(occ)
        rods = [o for o in bodies if "rod" in o.name] or bodies
        lo, hi = S.bbox(rods, Matrix.Identity(4))
        hinge = (lo + hi) / 2 if rods is not bodies else Vector(((lo.x + hi.x) / 2, 0.0, hi.z))
        mats = []
        for i, u in enumerate(self.us):
            th = math.radians(min(60.0, max(0.0, 1.5 * (self.motion.joint("Bed hinge", u) - 12.0))))
            mats.append(self.occ_mats[occ][i] @ Matrix.Translation(hinge) @ Matrix.Rotation(th, 4, "Y") @ Matrix.Translation(-hinge))
        self.occ_mats[occ] = mats
        self.occ_empties[occ].animation_data_clear()
        S.bake_matrices(self.occ_empties[occ], mats)

    def rise_u(self, occ, p, rise_mm):
        for i in range(401):
            u = i / 400
            if (self.motion.at(occ, u) @ p).z - p.z >= rise_mm * MM:
                return u
        return 1.0

    def rear_x(self, below_mm):
        return min(vt.co.x for o in self.meshes.values() for vt in o.data.vertices if vt.co.z < below_mm * MM) / MM

    def box_of(self, occ, i):
        return S.bbox(self.bodies_in(occ), self.world_of(occ, i))


class Remote:
    def __init__(self, tag, at_m, yaw, power_t, ch, press_t):
        meshes, _ = S.import_glb("remote", tag)
        root = S.empty(f"{tag}_root")
        root.matrix_basis = Matrix.Translation(at_m) @ K.rotz(yaw)
        for o in meshes.values():
            o.parent = root
        self.yaw = yaw
        leds = [meshes[f"remote_led_d{i}"] for i in range(1, 5)]
        lo, hi = S.bbox(leds)
        self.led = (lo + hi) / 2
        mats = []
        for i, o in enumerate(leds):
            m = S.MATS.emissive(f"{tag}_led_{i}", S.hex_lin("#ff3a20" if i == 0 else "#29e06a"), 0.0, base=(0.8, 0.85, 0.8, 1))
            o.data.materials.clear()
            o.data.materials.append(m)
            mats.append(emission(m))
        fp = frame(power_t)
        for k, val in ((1, 0.0), (fp, 0.0), (fp + 2, 90.0)):
            key(mats[0], k, val)
        slide = meshes["remote_slide"]
        for k, dx in ((1, 0.0), (fp - 4, 0.0), (fp, SLIDE)):
            slide.location = (dx, 0, 0)
            slide.keyframe_insert("location", index=0, frame=k)
        sw = meshes["remote_switch_sw8"]
        for bit in range(3):
            key(mats[bit + 1], 1, 0.0)
        self.taps = taps(press_t, ch)
        for n, t in enumerate(self.taps):
            f = frame(t)
            for df, dz in ((-2, 0.0), (0, -0.4 * MM), (1, -0.4 * MM), (3, 0.0)):
                sw.location = (0, 0, dz)
                sw.keyframe_insert("location", index=2, frame=f + df)
            for bit in range(3):
                key(mats[bit + 1], f, 90.0 if (S.GRAY[n] >> bit) & 1 else 0.0)
                key(mats[bit + 1], f + 1, 90.0 if (S.GRAY[n + 1] >> bit) & 1 else 0.0)

    @property
    def picked(self):
        return self.taps[-1]


class Props:
    def __init__(self):
        self.cargo = S.Cargo()
        self.free = {role: list(ps) for role, ps in self.cargo.pieces.items()}
        keep = {o.name for ps in self.free.values() for o in ps}
        for o in [o for o in bpy.data.objects if o.name.startswith("cargo:") and o.name not in keep]:
            bpy.data.objects.remove(o)

    def take(self, role, n=1):
        out, self.free[role] = self.free[role][:n], self.free[role][n:]
        return out

    def blocks(self, n):
        out = []
        for role in ("loose_blocks", "loader_blocks"):
            out += self.take(role, n - len(out))
        return out

    def drop_unused(self):
        for ps in self.free.values():
            for o in ps:
                me = o.data
                bpy.data.objects.remove(o)
                bpy.data.meshes.remove(me)


def rest_of(o):
    return Matrix.Translation(Vector(o["rest"]))


def carried(v, occ, tl, hold, rest, u_c):
    i_in, i_out = frame(hold[0]) - 1, frame(hold[1]) - 1
    inv = v.motion.at(occ, u_c).inverted()
    out = []
    for i in range(tl.n):
        k = min(max(i, i_in), i_out)
        out.append(v.root_mats[k] @ v.motion.at(occ, max(v.us[k], u_c)) @ inv @ rest)
    return out


class Ground:
    def __init__(self, base, *others):
        self.m0 = base.m0
        self.grids = [(base, 0.0, 0.0, 0.0)] + [(g, *((g.m0.translation - base.m0.translation) / MM)) for g in others]

    def height(self, x, y):
        best = None
        for g, ox, oy, oz in self.grids:
            lx, ly = x - ox, y - oy
            cell = (round(lx / K.CELL), round(ly / K.CELL))
            if cell in g.decks or cell in g.ramps:
                z = g.height(lx, ly) + oz
                best = z if best is None else max(best, z)
        return 0.0 if best is None else best


def ground(grid, name="phys_ground"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = grid.m0
    return ob


def kit_near(center, radius):
    return [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(KIT) and (o.matrix_world.translation - center).length < radius]


class Load:
    def __init__(self, tl, rigs, statics):
        self.tl, self.rigs, self.statics = tl, rigs, statics
        self.spawn = []
        self.crate = None

    def scoop(self, rig, occ, blocks, slots, nudge=(3.0, 0.0, 3.0), lift=20.5):
        m = rig.root_mats[0] @ rig.motion.at(occ, rig.us[0]) @ rig.motion.at(occ, 0.0).inverted()
        for n, o in enumerate(blocks):
            x, y, z = slots[n % len(slots)]
            p = Vector((x + nudge[0], y + nudge[1], z + nudge[2] + lift * (n // len(slots)))) * MM
            self.spawn.append((o, m @ Matrix.Translation(p) @ Euler((0, 0, 0.15 * (n % 3 - 1))).to_matrix().to_4x4()))

    def lay(self, grid, blocks, spots):
        for n, (o, (x, y)) in enumerate(zip(blocks, spots)):
            self.spawn.append((o, grid.m0 @ Matrix.Translation((x * MM, y * MM, (grid.height(x, y) + 2.5) * MM)) @ K.rotz(9.0 * (n % 4) - 13.0)))

    def into(self, crate_mats, crate, blocks, floor_mm=12.0):
        m = crate_mats[0]
        for n, o in enumerate(blocks):
            dx, dy = (-16.0 if n % 2 else 16.0), (-16.0 if (n // 2) % 2 else 16.0)
            self.spawn.append((o, m @ Matrix.Translation((dx * MM, dy * MM, (floor_mm + 21.0 * (n // 4)) * MM)) @ K.rotz(7.0 * n)))

    def on(self, rig, blocks):
        for o in blocks:
            self.spawn.append((o, rig.root_mats[0] @ rest_of(o) @ Matrix.Translation((0, 0, 2.5 * MM))))

    def colliders(self, ph, n, frames=None):
        wedges = {("loader", "loader_bucket:1"): "loader_bucket_floor", ("combo", "combo_scoop:1"): "combo_scoop_floor"}
        for v in self.rigs:
            for occ, parts in v.collider_parts().items():
                mats = [v.world_of(occ, frames[i] if frames else i) for i in range(n)]
                if (v.name, occ) in wedges:
                    ph.kinematic(f"{v.name}_{occ}_lip", [(S.lip_wedge(v, wedges[(v.name, occ)]), Matrix.Identity(4))], mats, friction=S.LIP_FRICTION)
                ph.kinematic(f"{v.name}_{occ}", parts, mats, friction=S.FRICTION.get(occ, 0.4))
        if self.crate:
            o, ms = self.crate
            ph.kinematic("crate", [(o.data, Matrix.Identity(4))], [ms[frames[i] if frames else i] for i in range(n)], friction=0.5)

    def run(self):
        pre = Physics(60, FPS, S.CACHE, S.bake_matrices)
        pre.static("pre_world", self.statics)
        self.colliders(pre, 60, frames=[0] * 60)
        for o, m in self.spawn:
            pre.active(o.name, o.data, m)
        settled = [ms[-1] for ms in pre.run()]
        ph = Physics(self.tl.n, FPS, S.CACHE, S.bake_matrices)
        ph.static("world", self.statics)
        self.colliders(ph, self.tl.n)
        for (o, _), m in zip(self.spawn, settled):
            ph.active(o.name, o.data, m)
        for (o, _), ms in zip(self.spawn, ph.run()):
            S.bake_matrices(o, ms)


class Short:
    def __init__(self, scene, music, tagline):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.tl = S.Timeline(END)
        sc = bpy.context.scene
        sc.render.fps = FPS
        sc.frame_start, sc.frame_end = 1, self.tl.n
        self.grids = D.SCENES[scene]()
        for root in K.STATIC:
            for o in [root] + list(root.children_recursive):
                bpy.data.objects.remove(o)
        K.STATIC.clear()
        self.props = Props()
        self.v = {}
        self.music, self.tagline = music, tagline

    def rig(self, name, grid, at, heading):
        v = Rig(name, self.tl, grid)
        v.at_rest(at, heading)
        self.v[name] = v
        return v

    def bake(self):
        for v in self.v.values():
            v.bake(self.tl)
        if "dump" in self.v:
            self.v["dump"].dump_tailgate()
        bands = [(v, b) for v in self.v.values() for b in v.track_bands()]
        n = self.tl.n

        def roll(scene, depsgraph=None):
            i = min(max(scene.frame_current - 1, 0), n - 1)
            for v, b in bands:
                b.apply(v.roll[b.side][i] * MM)
        bpy.app.handlers.frame_change_pre.append(roll)

    def shots(self, remote_a, a, remote_b, b, wide):
        sc = bpy.context.scene
        t0, t1, t2, t3 = SHOTS
        for name, s0, s1, r in (("remote_a", 0.0, t0, remote_a), ("remote_b", t1, t2, remote_b)):
            led = r.led
            S.make_shot(sc, name, s0, s1, lambda t, led=led: led, [(s0, r.yaw - 128), (s1, r.yaw - 104)], [(s0, 44), (s1, 36)],
                        [(s0, 300), (s1, 185)], [(s0, 140), (s1, 82)], 2.8, REMOTE_SCALE, 0.0)
        for name, s0, s1, (target, az, el, dist, width, fstop) in (("a", t0, t1, a), ("b", t2, t3, b)):
            S.make_shot(sc, name, s0, s1, target, az, el, dist, width, fstop, CLOSE_SCALE, 0.0)
        target, az, el, dist, width, fstop = wide
        S.make_shot(sc, "wide", t3, END, target, az, [(t, e + WIDE_TILT) for t, e in el], dist, width, fstop, WIDE_SCALE, 0.0)

    def finish(self):
        self.props.drop_unused()


def mix(f, g, w):
    return lambda t: f(t).lerp(g(t), w)


def fixed(p):
    return lambda t: p


def layers():
    sh = Short("layers", 11.7, "Collaborative fun")
    g = sh.grids["g"]
    du = sh.rig("dump", g, (250.0, 160.0), 90.0)
    ld = sh.rig("loader", g, (0.0, 0.0), 0.0)
    body = [o for n, o in ld.meshes.items() if ld.occ_of.get(n) not in ld.occ_empties]
    _, front = S.bbox(body, Matrix.Identity(4))
    lo, hi = S.bbox(list(du.meshes.values()), Matrix.Identity(4))
    blo, bhi = S.bbox([du.meshes["dump_floor"]], Matrix.Identity(4))
    reach_x = 250.0 - max(-lo.y, hi.y) / MM - front.x / MM - 1.0
    lane = 160.0 + (blo.x + bhi.x) / 2 / MM
    ld.drive = []
    ld.at_rest((reach_x - 110.0, lane), 0.0)
    ld.hold(S.LOADER_LEVEL)
    ld.move(1.9, 3.0, [(reach_x - 40.0, lane)])
    ld.act(3.0, 3.4, S.LOADER_LEVEL, S.LOADER_CARRY)
    ld.move(3.4, 3.9, [(reach_x, lane)])
    ld.act(3.9, 4.6, S.LOADER_CARRY, 1.0)
    ld.act(4.7, 4.85, 1.0, 0.94)
    ld.act(4.85, 5.0, 0.94, 1.0)
    ld.act(5.1, 5.5, 1.0, S.LOADER_CARRY)
    ld.move(5.6, 6.8, [(reach_x - 100.0, lane)], reverse=True)
    ld.act(6.0, 6.6, S.LOADER_CARRY, 0.3)
    ld.move(9.6, 12.9, [(reach_x - 360.0, lane)], reverse=True)
    ld.act(10.4, 11.4, 0.3, 0.0)
    du.turn(7.2, 8.4, 90.0, 0.0)
    du.move(8.5, 11.0, [(450.0, 160.0)])
    du.act(11.1, 12.1, 0.0, 1.0)
    du.act(12.4, 12.95, 1.0, 0.55)
    fk = sh.rig("forklift", g, (450.0, 960.0), 0.0)
    fk.move(9.0, 12.9, [(700.0, 960.0)])
    fk.act(10.8, 12.0, 0.0, 0.6)
    cb = sh.rig("combo", g, (520.0, 800.0), 180.0)
    cb.move(6.5, 12.9, [(40.0, 800.0)])
    gb = sh.rig("grabber", g, (160.0, -600.0), 90.0)
    gb.move(8.0, 12.9, [(160.0, -200.0)])
    gb.act(11.0, 12.2, 0.0, 0.5)
    sh.bake()
    ra = Remote("remote_a", (-0.66, -0.42, 0.006), 35.0, POWER_A, CHANNEL["loader"], PRESS_A)
    rb = Remote("remote_b", (0.45, -0.45, 0.006), -30.0, POWER_B, CHANNEL["dump"], PRESS_B)
    ld.select(ra.picked)
    du.select(rb.picked)
    load = Load(sh.tl, [ld, du], [ground(g)] + kit_near(g.world(3, 1, 2), 0.9))
    bucket = [tuple(Vector(o["rest"]) / MM) for o in sh.props.cargo.pieces["loader_blocks"]]
    load.scoop(ld, "loader_bucket:1", sh.props.blocks(2), bucket)
    bed = sh.props.take("dump_blocks", 8)
    load.on(du, [bed[i] for i in (0, 2, 4, 5, 7)])
    sh.props.free["dump_blocks"] = [bed[i] for i in (1, 3, 6)]
    load.run()
    a = mix(ld.follow((60.0, 0.0, 40.0)), du.follow((0.0, 0.0, 40.0)), 0.5)
    sh.shots(ra, (a, [(SHOTS[0], -112), (SHOTS[1], -84)], [(SHOTS[0], 18), (SHOTS[1], 24)], [(SHOTS[0], 720), (SHOTS[1], 620)],
                  [(SHOTS[0], 520), (SHOTS[1], 440)], 4.0),
             rb, (du.follow((0.0, 0.0, 40.0), 0.4), [(SHOTS[2], -100), (SHOTS[3], -70)], [(SHOTS[2], 20), (SHOTS[3], 26)],
                  [(SHOTS[2], 700), (SHOTS[3], 1250)], [(SHOTS[2], 520), (SHOTS[3], 900)], 4.0),
             (fixed(g.world(3, 2, 3)), [(SHOTS[3], -118), (END, -100)], [(SHOTS[3], 27), (END, 30)], [(SHOTS[3], 2300), (END, 2500)],
              [(SHOTS[3], 1700), (END, 1800)], 8.0))
    sh.finish()
    return sh


def lift_crate(sh, fk, t_lift, t_down_end):
    crate = sh.props.take("crate")[0]
    p = Vector((0.12, 0, 0))
    u_c = fk.rise_u(S.FORK_CARRIAGE, p, S.FORK["pickup"])
    mats = carried(fk, S.FORK_CARRIAGE, sh.tl, (t_lift, t_down_end), rest_of(crate), u_c)
    S.bake_matrices(crate, mats)
    return crate, mats


def fork_u(fk, rise):
    return fk.rise_u(S.FORK_CARRIAGE, Vector((0.12, 0, 0)), rise)


def grab_pylon(sh, gb, t_close, t_open_end):
    py = sh.props.take("loose_pylons")[0]
    py["rest"] = sh.props.cargo.pieces["grab_pylon"][0]["rest"]
    u_g = gb.rise_u("grab_carriage:1", Vector(py["rest"]), S.META["grab_drop"])
    S.bake_matrices(py, carried(gb, "grab_carriage:1", sh.tl, (t_close, t_open_end), rest_of(py), u_g))
    return py


def spiral():
    sh = Short("spiral", 0.9, "Rewarding creativity")
    g = sh.grids["g"]
    du = sh.rig("dump", g, (-240.0, 0.0), 180.0)
    du.move(1.4, 3.6, [(-60.0, 0.0)], reverse=True)
    du.act(3.9, 5.1, 0.0, 1.0)
    du.act(5.7, 6.5, 1.0, 0.2)
    du.move(11.0, 12.9, [(-170.0, 0.0)])
    ld = sh.rig("loader", g, (480.0, 480.0), 180.0)
    ld.move(7.6, 12.9, [(80.0, 480.0)])
    ld.act(8.2, 9.4, 0.0, S.LOADER_LEVEL)
    gb = sh.rig("grabber", g, (480.0, -480.0), 90.0)
    gb.move(7.0, 12.9, [(480.0, -80.0)])
    fk = sh.rig("forklift", g, (-640.0, -480.0), 0.0)
    fk.move(8.0, 12.9, [(-240.0, -480.0)])
    fk.act(11.0, 12.2, 0.0, 0.5)
    sh.bake()
    ra = Remote("remote_a", (-0.55, -0.85, 0.006), 15.0, POWER_A, CHANNEL["dump"], PRESS_A)
    rb = Remote("remote_b", (0.95, -0.72, 0.006), -25.0, POWER_B, CHANNEL["loader"], PRESS_B)
    du.select(ra.picked)
    ld.select(rb.picked)
    load = Load(sh.tl, [du], [ground(g)] + kit_near(g.world(0, 0, 18), 0.7))
    bed = sh.props.take("dump_blocks", 8)
    load.on(du, [bed[i] for i in (0, 2, 4, 5, 7)])
    sh.props.free["dump_blocks"] = [bed[i] for i in (1, 3, 6)]
    load.run()
    t0, t1, t2, t3 = SHOTS
    sh.shots(ra, (du.follow((-20.0, 0.0, 50.0), 0.4), [(t0, -104), (t1, -80)], [(t0, 46), (t1, 42)], [(t0, 720), (t1, 640)], [(t0, 540), (t1, 470)], 4.0),
             rb, (ld.follow((40.0, 0.0, 40.0), 0.4), [(t2, 100), (t3, 72)], [(t2, 18), (t3, 24)], [(t2, 650), (t3, 1300)], [(t2, 480), (t3, 950)], 4.0),
             (fixed(Vector((0.0, -0.05, 0.38))), [(t3, -122), (END, -104)], [(t3, 27), (END, 25)], [(t3, 3300), (END, 3500)], [(t3, 2500), (END, 2650)], 8.0))
    sh.finish()
    return sh


def bunks():
    sh = Short("bunks", 24.3, "Build with the whole family")
    g, bed = sh.grids["g"], sh.grids["bed"]
    floor = Ground(g, bed)
    fk = sh.rig("forklift", floor, (160.0 + S.FORK["crate_x"], 800.0), 180.0)
    u_up = fork_u(fk, S.FORK["pickup"] + 14.0)
    fk.act(2.35, 2.85, 0.0, u_up)
    fk.move(3.0, 5.2, [(457.0, 800.0)], reverse=True)
    fk.act(5.3, 5.9, u_up, 0.0)
    fk.move(6.0, 6.9, [(530.0, 800.0)], reverse=True)
    cb = sh.rig("combo", floor, (0.0, 600.0), 90.0)
    cb.move(7.6, 10.1, [(0.0, 800.0)])
    cb.turn(10.2, 11.4, 90.0, 0.0)
    cb.move(11.5, 12.6, [(80.0, 800.0)])
    cb.act(11.9, 12.9, 0.0, S.META["combo_tip"])
    du = sh.rig("dump", floor, (-1280.0, 0.0), 0.0)
    du.move(8.5, 12.9, [(-920.0, 0.0)])
    gb = sh.rig("grabber", floor, (560.0, 1040.0), 0.0)
    gb.move(9.0, 12.9, [(800.0, 1040.0)])
    gb.act(10.5, 11.8, 0.0, 0.6)
    sh.bake()
    lift_crate(sh, fk, 2.35, 5.9)
    ra = Remote("remote_a", (0.05, -0.2, 0.0), 20.0, POWER_A, CHANNEL["forklift"], PRESS_A)
    rb = Remote("remote_b", (0.7, 1.02, 1.2325), 200.0, POWER_B, CHANNEL["combo"], PRESS_B)
    fk.select(ra.picked)
    cb.select(rb.picked)
    t0, t1, t2, t3 = SHOTS
    sh.shots(ra, (fk.follow((40.0, 0.0, 40.0), 0.4), [(t0, -100), (t1, -78)], [(t0, 18), (t1, 22)], [(t0, 640), (t1, 600)], [(t0, 480), (t1, 440)], 4.0),
             rb, (cb.follow((40.0, 0.0, 40.0), 0.4), [(t2, -135), (t3, -100)], [(t2, 20), (t3, 24)], [(t2, 750), (t3, 1250)], [(t2, 550), (t3, 900)], 4.0),
             (fixed(Vector((0.35, 0.55, 0.4))), [(t3, -122), (END, -104)], [(t3, 20), (END, 18)], [(t3, 2700), (END, 2900)], [(t3, 2400), (END, 2550)], 8.0))
    sh.finish()
    return sh


def lotr():
    sh = Short("lotr", 45.9, "Quality collaboration")
    g = sh.grids["g"]
    gb = sh.rig("grabber", g, (-300.0, -160.0), 0.0)
    gb.move(2.2, 3.2, [(-220.0, -160.0)])
    gb.act(3.3, 3.9, 0.0, S.META["grab_closed_u"])
    gb.act(4.0, 4.5, S.META["grab_closed_u"], 1.0)
    gb.move(4.6, 5.9, [(-110.0, -160.0)])
    gb.act(6.0, 6.6, 1.0, 0.0)
    gb.move(11.4, 12.5, [(-150.0, -160.0)], reverse=True)
    ld = sh.rig("loader", g, (-520.0, -320.0), 0.0)
    ld.move(7.6, 10.0, [(-320.0, -320.0)])
    ld.act(8.0, 9.0, 0.0, S.LOADER_LEVEL)
    ld.turn(10.1, 11.3, 0.0, 90.0)
    ld.move(11.4, 12.7, [(-320.0, -220.0)])
    du = sh.rig("dump", g, (-640.0, 0.0), 0.0)
    du.move(9.0, 12.9, [(-400.0, 0.0)])
    fk = sh.rig("forklift", g, (800.0, -320.0), 180.0)
    fk.move(8.5, 12.9, [(440.0, -320.0)])
    fk.act(10.0, 11.0, 0.0, 0.4)
    cb = sh.rig("combo", g, (950.0, -480.0), 180.0)
    cb.move(8.0, 12.9, [(550.0, -480.0)])
    sh.bake()
    grab_pylon(sh, gb, 3.3, 6.65)
    ra = Remote("remote_a", (-0.7, -0.45, 0.75), 10.0, POWER_A, CHANNEL["grabber"], PRESS_A)
    rb = Remote("remote_b", (1.12, -0.25, 0.75), 88.0, POWER_B, CHANNEL["loader"], PRESS_B)
    gb.select(ra.picked)
    ld.select(rb.picked)
    t0, t1, t2, t3 = SHOTS
    sh.shots(ra, (gb.follow((80.0, 0.0, 40.0), 0.4), [(t0, -98), (t1, -78)], [(t0, 22), (t1, 26)], [(t0, 680), (t1, 640)], [(t0, 500), (t1, 460)], 4.0),
             rb, (ld.follow((40.0, 0.0, 40.0), 0.4), [(t2, -125), (t3, -100)], [(t2, 20), (t3, 24)], [(t2, 700), (t3, 1300)], [(t2, 500), (t3, 950)], 4.0),
             (fixed(Vector((0.0, 0.05, 0.95))), [(t3, -110), (END, -94)], [(t3, 20), (END, 18)], [(t3, 3000), (END, 3200)], [(t3, 2700), (END, 2850)], 8.0))
    sh.finish()
    return sh


def kitchen():
    sh = Short("kitchen", 64.0, "")
    g, c = sh.grids["g"], sh.grids["c"]
    cb = sh.rig("combo", g, (-560.0, -480.0), 0.0)
    cb.move(2.0, 3.7, [(-430.0, -480.0)])
    cb.act(3.9, 4.9, 0.0, S.META["combo_tip"])
    cb.move(5.2, 6.8, [(-300.0, -480.0)])
    cb.act(10.8, 11.8, S.META["combo_tip"], 0.0)
    fk = sh.rig("forklift", g, (-560.0, -160.0), 0.0)
    u_up = fork_u(fk, 20.0)
    fk.act(8.0, 8.5, 0.0, u_up)
    fk.move(8.7, 12.9, [(-220.0, -160.0)])
    du = sh.rig("dump", g, (1920.0, -160.0), 90.0)
    du.move(9.0, 12.9, [(1920.0, 170.0)])
    ld = sh.rig("loader", g, (1920.0, 960.0), 180.0)
    ld.move(9.5, 12.9, [(1640.0, 960.0)])
    gb = sh.rig("grabber", c, (1000.0, 720.0), 0.0)
    gb.move(9.0, 12.9, [(1150.0, 720.0)])
    gb.act(10.2, 11.4, 0.0, 0.6)
    sh.bake()
    crate, crate_mats = lift_crate(sh, fk, 8.0, END)
    ra = Remote("remote_a", (-1.0, -1.2, 0.0), 10.0, POWER_A, CHANNEL["combo"], PRESS_A)
    rb = Remote("remote_b", (0.5, 0.02, 0.88), -10.0, POWER_B, CHANNEL["forklift"], PRESS_B)
    cb.select(ra.picked)
    fk.select(rb.picked)
    load = Load(sh.tl, [cb], [ground(g)] + kit_near(g.world(-2, -2, 0), 0.6))
    load.crate = (crate, crate_mats)
    load.lay(g, sh.props.blocks(6), [(-470.0 + 32.0 * (n // 2), -496.0 + 32.0 * (n % 2)) for n in range(6)])
    load.into(crate_mats, crate, sh.props.take("dump_blocks", 4))
    load.run()
    t0, t1, t2, t3 = SHOTS
    sh.shots(ra, (cb.follow((60.0, 0.0, 40.0), 0.4), [(t0, -102), (t1, -80)], [(t0, 20), (t1, 24)], [(t0, 620), (t1, 580)], [(t0, 440), (t1, 420)], 4.0),
             rb, (fk.follow((60.0, 0.0, 40.0), 0.4), [(t2, -125), (t3, -85)], [(t2, 20), (t3, 24)], [(t2, 700), (t3, 1300)], [(t2, 500), (t3, 950)], 4.0),
             (fixed(Vector((-0.2, -0.3, 0.35))), [(t3, -122), (END, -106)], [(t3, 26), (END, 24)], [(t3, 3300), (END, 3500)], [(t3, 2700), (END, 2850)], 8.0))
    sh.finish()
    return sh


SHORTS = {"layers": layers, "spiral": spiral, "bunks": bunks, "lotr": lotr, "kitchen": kitchen}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"short": "layers", "engine": "CYCLES", "pct": 100, "samples": 64, "frames": "", "out": "", "redo": ""}
    for i in range(0, len(argv), 2):
        opts[argv[i].lstrip("-")] = argv[i + 1]
    opts["out"] = opts["out"] or os.path.join(HERE, "out", f"short_{opts['short']}_frames")
    return opts


def frame_list(spec, n):
    if spec in ("", "all"):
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
    sh = SHORTS[opts["short"]]()
    sc = bpy.context.scene
    S.setup_render(opts["engine"], int(opts["pct"]), int(opts["samples"]), opts["out"], FRAME)
    frames = frame_list(opts["frames"], sh.tl.n)
    redo = set(frame_list(opts["redo"], sh.tl.n)) if opts["redo"] else set()
    os.makedirs(opts["out"], exist_ok=True)
    with open(os.path.join(opts["out"], "short.json"), "w") as fh:
        json.dump({"music": sh.music, "tagline": sh.tagline, "frames": sh.tl.n, "size": FRAME}, fh)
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
