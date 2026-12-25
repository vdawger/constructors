import json
import struct
from typing import Dict, List

import numpy as np

COMPONENT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC3": 3}
QUANTUM = 1e-7


def _read(path: str):
    with open(path, "rb") as fh:
        data = fh.read()
    n = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20:20 + n]), data[28 + n:]


def _accessor(doc: dict, blob: bytes, i: int) -> np.ndarray:
    a = doc["accessors"][i]
    v = doc["bufferViews"][a["bufferView"]]
    dt, w = np.dtype(COMPONENT[a["componentType"]]), WIDTH[a["type"]]
    if v.get("byteStride", dt.itemsize * w) != dt.itemsize * w:
        raise SystemExit("lumps: interleaved GLB buffers are not supported")
    out = np.frombuffer(blob, dt, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0))
    return out.reshape(-1, w) if w > 1 else out


def _solids(pts: np.ndarray, tris: np.ndarray) -> int:
    _, ids = np.unique(np.round(pts / QUANTUM).astype(np.int64), axis=0, return_inverse=True)
    t = ids.reshape(-1)[tris]
    label = np.arange(ids.max() + 1)
    while True:
        low = label[t].min(axis=1)
        nxt = label.copy()
        for k in range(3):
            np.minimum.at(nxt, t[:, k], low)
        nxt = nxt[nxt]
        if np.array_equal(nxt, label):
            break
        label = nxt
    a, b, c = (pts[tris[:, k]].astype(np.float64) for k in range(3))
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    own = label[t[:, 0]]
    return int(sum(vol[own == r].sum() > 0 for r in np.unique(own)))


def count(glb: str) -> Dict[str, int]:
    doc, blob = _read(glb)
    out: Dict[str, int] = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        pts: List[np.ndarray] = []
        tris: List[np.ndarray] = []
        base = 0
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            p = _accessor(doc, blob, prim["attributes"]["POSITION"])
            tris.append(_accessor(doc, blob, prim["indices"]).astype(np.int64).reshape(-1, 3) + base)
            pts.append(p)
            base += len(p)
        out[node["name"]] = _solids(np.concatenate(pts), np.concatenate(tris))
    return out
