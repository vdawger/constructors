import json
import re
import struct
from typing import Dict, List, NamedTuple, Sequence, Tuple

import numpy as np

PITCH = 0.1
CONTACT = 0.06
RUN_IN = 150.0
MIN_WIDTH = 0.25
ORIGIN = 1000.0 + PITCH * 0.3819
SPAN = int(2 * ORIGIN / PITCH)

Vec3 = Tuple[float, float, float]
Mesh = Tuple[np.ndarray, np.ndarray]


class Rays(NamedTuple):
    key: np.ndarray
    depth: np.ndarray


class Clash(NamedTuple):
    step: int
    part: str
    against: str
    width: float
    overlap: float

    def text(self) -> str:
        return f"step {self.step + 1}: {self.part} hits {self.against} on the way in ({self.width:.1f} mm wide, {self.overlap:.1f} mm deep)"


def load_meshes(path: str) -> Dict[str, Mesh]:
    with open(path, "rb") as fh:
        raw = fh.read()
    n = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20:20 + n])
    blob = raw[28 + n:]

    def read(i: int, dtype: str, width: int) -> np.ndarray:
        acc = doc["accessors"][i]
        at = doc["bufferViews"][acc["bufferView"]].get("byteOffset", 0) + acc.get("byteOffset", 0)
        return np.frombuffer(blob, dtype=dtype, count=acc["count"] * width, offset=at).reshape(-1, width)

    out: Dict[str, Mesh] = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        verts, tris, base = [], [], 0
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            v = read(prim["attributes"]["POSITION"], "<f4", 3).astype(float)
            kind = {5123: "<u2", 5125: "<u4"}[doc["accessors"][prim["indices"]]["componentType"]]
            tris.append(read(prim["indices"], kind, 1).reshape(-1, 3).astype(int) + base)
            verts.append(v)
            base += len(v)
        out[node["name"]] = (np.concatenate(verts), np.concatenate(tris))
    return out


def cast(mesh: Mesh, axis: int) -> Rays:
    v, tris = mesh
    u, w = [k for k in range(3) if k != axis]
    keys: List[np.ndarray] = []
    depths: List[np.ndarray] = []
    faces: List[np.ndarray] = []
    pu, pw, pd = ((v[:, u] + ORIGIN) / PITCH)[tris], ((v[:, w] + ORIGIN) / PITCH)[tris], v[:, axis][tris]
    area = (pu[:, 1] - pu[:, 0]) * (pw[:, 2] - pw[:, 0]) - (pu[:, 2] - pu[:, 0]) * (pw[:, 1] - pw[:, 0])
    for a, b, d, det in zip(pu, pw, pd, area):
        if abs(det) < 1e-6:
            continue
        i = np.arange(int(np.ceil(a.min())), int(np.floor(a.max())) + 1)
        j = np.arange(int(np.ceil(b.min())), int(np.floor(b.max())) + 1)
        if not len(i) or not len(j):
            continue
        gi, gj = i[:, None], j[None, :]
        l1 = ((gi - a[0]) * (b[2] - b[0]) - (a[2] - a[0]) * (gj - b[0])) / det
        l2 = ((a[1] - a[0]) * (gj - b[0]) - (gi - a[0]) * (b[1] - b[0])) / det
        hit = (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)
        if hit.any():
            keys.append((gi * SPAN + gj)[hit])
            depths.append((d[0] + l1 * (d[1] - d[0]) + l2 * (d[2] - d[0]))[hit])
            faces.append(np.full(int(hit.sum()), det > 0))
    if not keys:
        return Rays(np.empty(0, int), np.empty(0))
    key, face = np.concatenate(keys), np.concatenate(faces)
    depth = np.round(np.concatenate(depths), 4)
    order = np.lexsort((face, depth, key))
    key, depth, face = key[order], depth[order], face[order]
    new = np.r_[True, (key[1:] != key[:-1]) | (depth[1:] != depth[:-1]) | (face[1:] != face[:-1])]
    return Rays(key[new], depth[new])


def solid_spans(rays: Rays, sign: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    depth = rays.depth * sign
    order = np.lexsort((depth, rays.key))
    key, depth = rays.key[order], depth[order]
    first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    count = np.diff(np.r_[first, len(key)])
    place = np.arange(len(key)) - np.repeat(first, count)
    size = np.repeat(count, count)
    paired = size % 2 == 0
    enter = np.where(paired, place % 2 == 0, place == 0)
    leave = np.where(paired, place % 2 == 1, place == size - 1)
    return key[enter], depth[enter], depth[leave]


def _width(keys: np.ndarray) -> float:
    i, j = keys // SPAN, keys % SPAN
    grid = np.zeros((i.max() - i.min() + 3, j.max() - j.min() + 3), bool)
    grid[i - i.min() + 1, j - j.min() + 1] = True
    n = 0
    while grid.any():
        n += 1
        core = grid.copy()
        core[1:] &= grid[:-1]
        core[:-1] &= grid[1:]
        core[:, 1:] &= grid[:, :-1]
        core[:, :-1] &= grid[:, 1:]
        grid = core
    return (2 * n - 1) * PITCH


class PathCheck:
    def __init__(self, mesh: Dict[str, Mesh]):
        self.mesh = mesh
        self.box = {n: (v.min(axis=0), v.max(axis=0)) for n, (v, _) in self.mesh.items()}
        self.rays: Dict[Tuple[str, int], Rays] = {}
        self.turned: Dict[Vec3, Tuple[np.ndarray, "PathCheck"]] = {}

    def turn_to(self, way: Vec3) -> Tuple[np.ndarray, "PathCheck"]:
        if way not in self.turned:
            side = np.cross(np.eye(3)[int(np.argmin(np.abs(way)))], way)
            side /= np.linalg.norm(side)
            turn = np.array([way, side, np.cross(way, side)])
            self.turned[way] = turn, PathCheck({n: (v @ turn.T, tris) for n, (v, tris) in self.mesh.items()})
        return self.turned[way]

    def rays_of(self, name: str, axis: int) -> Rays:
        k = (name, axis)
        if k not in self.rays:
            self.rays[k] = cast(self.mesh[name], axis)
        return self.rays[k]

    def blocked(self, mover: str, at: np.ndarray, still: str, off: np.ndarray, way: Vec3, run: float) -> Tuple[float, float]:
        axis = int(np.argmax(np.abs(way)))
        if abs(way[axis]) < 0.9999:
            turn, tilted = self.turn_to(way)
            return tilted.blocked(mover, turn @ at, still, turn @ off, (1.0, 0.0, 0.0), run)
        sign = 1.0 if way[axis] > 0 else -1.0
        rel = off - at
        (alo, ahi), (blo, bhi) = self.box[mover], self.box[still]
        alo, ahi = alo.copy(), ahi.copy()
        if sign > 0:
            ahi[axis] += run
        else:
            alo[axis] -= run
        if (alo + CONTACT >= bhi + rel).any() or (blo + rel + CONTACT >= ahi).any():
            return 0.0, 0.0
        a, b = self.rays_of(mover, axis), self.rays_of(still, axis)
        if not len(a.key) or not len(b.key):
            return 0.0, 0.0
        u, w = [k for k in range(3) if k != axis]
        key = b.key + int(round(rel[u] / PITCH)) * SPAN + int(round(rel[w] / PITCH))
        ka, near, far = solid_spans(a, sign)
        rays, rank = np.unique(ka, return_inverse=True)
        at_ray = np.minimum(np.searchsorted(rays, key), len(rays) - 1)
        depth = (b.depth + rel[axis]) * sign
        span = np.searchsorted(rank * 2 * ORIGIN + near, at_ray * 2 * ORIGIN + depth - CONTACT) - 1
        known = np.maximum(span, 0)
        hit = (rays[at_ray] == key) & (span >= 0) & (rank[known] == at_ray) & (depth < far[known] + run - CONTACT)
        if not hit.any():
            return 0.0, 0.0
        return _width(np.unique(key[hit])), float((depth - near[known])[hit].max())


def check_guide(pc: PathCheck, doc: dict, fits: Sequence[Tuple[str, str, float]] = ()) -> List[Clash]:
    moves = {b: {m[0]: np.array(m[1:], float) for m in v["moves"]} for b, v in doc["bodies"].items()}

    def designed(part: str, other: str, width: float) -> bool:
        return any(width <= most and re.search(a, part) and re.search(b, other) for a, b, most in fits)

    def at(body: str, step: int) -> np.ndarray:
        return sum((o for k, o in moves[body].items() if k > step), np.zeros(3))

    out: List[Clash] = []
    placed: List[str] = list(doc["base"])
    for i, st in enumerate(doc["steps"]):
        carried = set(st["carry"])
        still = [b for b in placed if b not in carried]
        for part in st["carry"] + st["parts"]:
            if part in st["parts"]:
                still = [b for b in placed if b != part]
            off = moves[part][i]
            dist = float(np.linalg.norm(off))
            if dist > 0:
                way = tuple(off / dist)
                for other in still:
                    w, deep = pc.blocked(part, at(part, i), other, at(other, i), way, dist if st["onCar"] or at(part, i).any() else max(dist, RUN_IN))
                    if w >= MIN_WIDTH and not designed(part, other, w):
                        out.append(Clash(i, part, other, w, deep))
            if part not in placed:
                placed.append(part)
    return out


def check_lock(pc: PathCheck, doc: dict, pin: str, slide: float) -> List[str]:
    home = np.zeros(3)
    base = list(doc["base"])
    addon = [b for b in doc["bodies"] if b not in base and b != pin]

    def held(still: Sequence[str], way: Vec3, run: float) -> bool:
        return any(pc.blocked(a, home, s, home, way, run)[0] >= MIN_WIDTH for a in addon for s in still)

    up, front = (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)
    out = []
    if not held(base, up, slide):
        out.append("nothing on the base stops it lifting off")
    if not held([pin], front, slide):
        out.append(f"{pin} does not stop it sliding forward")
    if held(base, front, slide):
        out.append("it cannot slide forward with the pin out")
    return out
