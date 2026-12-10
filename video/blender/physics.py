import hashlib
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix


class Physics:
    def __init__(self, n_frames, fps, cache_dir, bake, scale=10.0, substeps=40, iterations=40):
        self.n = n_frames
        self.s = scale
        self.bake = bake
        self.cache_dir = cache_dir
        self.sc = bpy.data.scenes.new("phys")
        self.sc.render.fps = fps
        self.sc.frame_start = 1
        self.sc.frame_end = n_frames
        with bpy.context.temp_override(scene=self.sc):
            bpy.ops.rigidbody.world_add()
        w = self.sc.rigidbody_world
        w.substeps_per_frame = substeps
        w.solver_iterations = iterations
        w.point_cache.frame_start = 1
        w.point_cache.frame_end = n_frames
        self.sc.gravity = (0.0, 0.0, -9.81 * scale)
        self.actives = []
        self.objects = []
        self.digest = hashlib.sha1(f"v3 {n_frames} {scale} {substeps} {iterations}".encode())

    def scaled(self, m):
        out = m.copy()
        out.translation = m.translation * self.s
        return out

    def unscaled(self, m):
        out = m.copy()
        out.translation = m.translation / self.s
        return out

    def feed(self, *arrays):
        for a in arrays:
            self.digest.update(np.round(np.asarray(a, dtype=np.float64), 6).tobytes())

    def mesh_from(self, name, parts):
        bm = bmesh.new()
        for me, pre in parts:
            tmp = me.copy()
            tmp.transform(Matrix.Scale(self.s, 4) @ pre)
            bm.from_mesh(tmp)
            bpy.data.meshes.remove(tmp)
        out = bpy.data.meshes.new(name)
        bm.to_mesh(out)
        bm.free()
        self.feed([len(out.vertices)])
        return out

    def add(self, name, me, kind, **props):
        ob = bpy.data.objects.new(name, me)
        self.sc.collection.objects.link(ob)
        with bpy.context.temp_override(scene=self.sc, view_layer=self.sc.view_layers[0], object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.rigidbody.object_add(type=kind)
        rb = ob.rigid_body
        rb.use_margin = True
        self.digest.update(f"{name} {kind} {sorted(props.items())}".encode())
        for k, v in props.items():
            setattr(rb, k, v)
        self.objects.append(ob)
        return ob

    def static(self, name, objs, friction=0.6, restitution=0.1):
        parts = [(o.data, o.matrix_world.copy()) for o in objs if o.type == "MESH" and len(o.data.vertices)]
        for _, m in parts:
            self.feed(np.array(m))
        me = self.mesh_from(name, parts)
        return self.add(name, me, "PASSIVE", collision_shape="MESH", friction=friction, restitution=restitution, collision_margin=0.002 * self.s)

    def kinematic(self, name, parts, mats, friction=0.4, restitution=0.1):
        me = self.mesh_from(name, parts)
        ob = self.add(name, me, "PASSIVE", collision_shape="MESH", friction=friction, restitution=restitution, collision_margin=0.002 * self.s, kinematic=True)
        sm = [self.scaled(m) for m in mats]
        self.feed(np.array([np.array(m) for m in mats[::4]]))
        self.bake(ob, sm)
        return ob

    def active(self, name, me, m0, sleeping=False, friction=0.7, restitution=0.12):
        pm = self.mesh_from(name, [(me, Matrix.Identity(4))])
        ob = self.add(name, pm, "ACTIVE", collision_shape="CONVEX_HULL", mass=1.0, friction=friction, restitution=restitution,
                      collision_margin=0.0004 * self.s, linear_damping=0.08, angular_damping=0.25, use_deactivation=True,
                      use_start_deactivated=sleeping, deactivate_linear_velocity=0.004 * self.s, deactivate_angular_velocity=0.08)
        ob.matrix_world = self.scaled(m0)
        self.feed(np.array(m0), [float(sleeping)])
        self.actives.append(ob)
        return ob

    def run(self, f0=1):
        path = os.path.join(self.cache_dir, f"phys_{self.digest.hexdigest()[:16]}.npy")
        if os.path.exists(path):
            data = np.load(path)
        else:
            data = np.zeros((len(self.actives), self.n, 4, 4))
            dg = self.sc.view_layers[0].depsgraph
            for f in range(f0, self.n + 1):
                self.sc.frame_set(f)
                for i, ob in enumerate(self.actives):
                    data[i, f - 1] = np.array(self.unscaled(ob.evaluated_get(dg).matrix_world))
            for f in range(1, f0):
                data[:, f - 1] = data[:, f0 - 1]
            np.save(path, data)
        self.close()
        return [[Matrix(data[i, f].tolist()) for f in range(self.n)] for i in range(len(self.actives))]

    def close(self):
        for ob in self.objects:
            me = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
        bpy.data.scenes.remove(self.sc)
