import json
import struct
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

import numpy as np
from shapely.geometry import MultiPoint

import params as P
from paths import Mesh, Vec3

CATEGORIES = ("electronics", "printed", "wood", "tpu", "hardware")
BURNT = "#5a3a1e"
SAME = 0.01
SAME_MM = 0.15
SAME_SPREAD = 0.02
ROUND = 1.03


class Shape(NamedTuple):
    volume: float
    area: float
    size: Tuple[float, ...]
    round: bool
    face: Vec3
    etched: bool
    spread: Tuple[float, ...] = ()


class Kind(NamedTuple):
    label: str
    category: str
    color: str
    shape: Shape
    pieces: List[List[str]]


def _normals(mesh: Mesh) -> Tuple[np.ndarray, np.ndarray]:
    v, tris = mesh
    t = v[tris]
    cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    twice = np.linalg.norm(cross, axis=1)
    return cross / np.maximum(twice, 1e-12)[:, None], twice / 2


def flat_normal(mesh: Mesh) -> np.ndarray:
    n, area = _normals(mesh)
    best, most = n[0], 0.0
    for i in np.argsort(-area)[:12]:
        facing = float(area[np.abs(n @ n[i]) > 0.999].sum())
        if facing > most * 1.001:
            best, most = n[i], facing
    return best


def etch_floor(mesh: Mesh, normal: np.ndarray) -> Tuple[np.ndarray, float]:
    v, tris = mesh
    n, _ = _normals(mesh)
    at = (v[tris] @ normal).mean(axis=1)
    lo, hi = float((v @ normal).min()), float((v @ normal).max())
    flat = np.abs(n @ normal) > 0.999
    top = flat & (np.abs(at - (hi - P.V05_ETCH_DEPTH)) < 0.05)
    bottom = flat & (np.abs(at - (lo + P.V05_ETCH_DEPTH)) < 0.05)
    return (top, 1.0) if top.sum() >= bottom.sum() else (bottom, -1.0)


def _flat_size(mesh: Mesh, normal: np.ndarray) -> Tuple[float, ...]:
    v = mesh[0]
    u = np.cross(normal, [0.0, 0.0, 1.0] if abs(normal[2]) < 0.9 else [1.0, 0.0, 0.0])
    u /= np.linalg.norm(u)
    w = np.cross(normal, u)
    ring = list(MultiPoint(np.c_[v @ u, v @ w]).minimum_rotated_rectangle.exterior.coords)
    sides = sorted((float(np.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(ring[:2], ring[1:3])), reverse=True)
    return (sides[0], sides[1], float(np.ptp(v @ normal)))


def _solid_size(v: np.ndarray) -> Tuple[Tuple[float, ...], bool]:
    lo, hi = v.min(axis=0), v.max(axis=0)
    ext = hi - lo
    for k in range(3):
        a, b = [i for i in range(3) if i != k]
        across = max(ext[a], ext[b])
        reach = 2 * float(np.hypot(v[:, a] - (lo[a] + hi[a]) / 2, v[:, b] - (lo[b] + hi[b]) / 2).max())
        if min(ext[a], ext[b]) * ROUND > across and reach < across * ROUND:
            return (float(across), float(ext[k])), True
    return tuple(sorted((float(e) for e in ext), reverse=True)), False


def _spread(meshes: Sequence[Mesh]) -> Tuple[float, ...]:
    """How far the surface reaches along its three main directions, which stays the same however the part is turned."""
    t = np.concatenate([v[tris] for v, tris in meshes])
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
    t = t - np.einsum("i,ij->j", area, t.mean(axis=1)) / area.sum()
    total = t.sum(axis=1)
    second = np.einsum("i,ikj,ikl->jl", area, t, t) + np.einsum("i,ij,il->jl", area, total, total)
    return tuple(float(v) for v in np.sqrt(np.linalg.eigvalsh(second / 12 / area.sum())))


def measure(meshes: Sequence[Mesh], flat: bool, centre: np.ndarray) -> Shape:
    volume = area = 0.0
    for v, tris in meshes:
        t = v[tris]
        volume += float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6)
        area += float(_normals((v, tris))[1].sum())
    if not flat:
        size, is_round = _solid_size(np.concatenate([v for v, _ in meshes]))
        return Shape(volume, area, size, is_round, (0.0, 0.0, 0.0), False, _spread(meshes))
    mesh = meshes[0]
    n = flat_normal(mesh)
    floor, side = etch_floor(mesh, n)
    if floor.any():
        n = n * side
    elif float((mesh[0].mean(axis=0) - centre) @ n) < 0:
        n = -n
    return Shape(volume, area, _flat_size(mesh, n), False, tuple(float(round(c, 4)) for c in n), bool(floor.any()))


def _same(a: Shape, b: Shape) -> bool:
    sized = len(a.size) == len(b.size) and all(abs(p - q) <= SAME_MM for p, q in zip(a.size, b.size))
    turned = bool(a.spread and b.spread) and all(abs(p - q) <= SAME_SPREAD for p, q in zip(a.spread, b.spread))
    return abs(a.volume - b.volume) <= SAME * max(a.volume, 1.0) and abs(a.area - b.area) <= SAME * a.area and (sized or turned)


def _end(name: str) -> Optional[str]:
    return next((e for e in ("front", "rear") if e in name.split("_")), None)


def kinds(pieces: Dict[str, List[str]], meshes: Dict[str, Mesh], labels: Dict[str, Tuple[str, str]], colors: Dict[str, str], where: str) -> List[Kind]:
    spots = np.concatenate([meshes[b][0] for bodies in pieces.values() for b in bodies])
    centre = (spots.min(axis=0) + spots.max(axis=0)) / 2
    out: List[Kind] = []
    for main, bodies in pieces.items():
        label, category = labels[main]
        shape = measure([meshes[b] for b in bodies], category == "wood", centre)
        twin = next((k for k in out if k.category == category and (k.label == label or category == "wood") and _same(k.shape, shape)), None)
        if twin:
            twin.pieces.append(bodies)
        else:
            out.append(Kind(label, category, colors[main], shape, [bodies]))
    named = []
    for k in out:
        end = _end(k.pieces[0][0])
        clash = sum(o.label == k.label for o in out) > 1
        named.append(k._replace(label=f"{k.label}, {end}") if clash and end else k)
    names = [k.label for k in named]
    twice = sorted({n for n in names if names.count(n) > 1})
    if twice:
        raise SystemExit(f"{where}: different parts share a name, so a buyer can't tell them apart: "
                         + "; ".join(f"{n}: {[k.pieces[0][0] for k in named if k.label == n]}" for n in twice))
    return sorted(named, key=lambda k: (CATEGORIES.index(k.category), k.label))


def _linear(color: str) -> List[float]:
    c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [round(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4, 5) for v in c] + [1.0]


def burn_etching(path: str, wood: Sequence[str], meshes: Dict[str, Mesh]) -> int:
    with open(path, "rb") as fh:
        raw = fh.read()
    n = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20:20 + n])
    size = struct.unpack("<I", raw[20 + n:24 + n])[0]
    blob = bytearray(raw[28 + n:28 + n + size])
    burnt = len(doc["materials"])
    doc["materials"].append({"name": "etched", "pbrMetallicRoughness": {"baseColorFactor": _linear(BURNT), "metallicFactor": 0, "roughnessFactor": 0.9}})
    done = 0

    def indices(tris: np.ndarray) -> int:
        data = tris.astype("<u4").tobytes()
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": 34963})
        blob.extend(data)
        doc["accessors"].append({"bufferView": len(doc["bufferViews"]) - 1, "componentType": 5125, "count": int(tris.size), "type": "SCALAR"})
        return len(doc["accessors"]) - 1

    while len(blob) % 4:
        blob.append(0)
    for node in doc["nodes"]:
        if node.get("name") not in wood or "mesh" not in node:
            continue
        verts, tris = meshes[node["name"]]
        floor, _ = etch_floor((verts, tris), flat_normal((verts, tris)))
        if not floor.any():
            continue
        prims, first, base = [], 0, 0
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            count = doc["accessors"][prim["indices"]]["count"] // 3
            own, mask = tris[first:first + count] - base, floor[first:first + count]
            first += count
            base += doc["accessors"][prim["attributes"]["POSITION"]]["count"]
            if not mask.any():
                prims.append(prim)
                continue
            if not mask.all():
                prims.append(dict(prim, indices=indices(own[~mask])))
            prims.append(dict(prim, indices=indices(own[mask]), material=burnt))
        doc["meshes"][node["mesh"]]["primitives"] = prims
        done += 1
    doc["buffers"][0]["byteLength"] = len(blob)
    head = json.dumps(doc, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(blob)))
        fh.write(struct.pack("<II", len(head), 0x4E4F534A) + head)
        fh.write(struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    return done
