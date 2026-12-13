"""Shared numpy glTF/GLB reader + helpers (moved verbatim from validate_golden.py, Phase 2).
validate_golden.py keeps its own copy untouched (Phase 1 regression baseline)."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

COMP = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16, 5120: np.int8}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path: Path):
        data = path.read_bytes()
        magic, ver, length = struct.unpack_from("<III", data, 0)
        assert magic == 0x46546C67 and ver == 2
        off, chunks = 12, {}
        while off < length:
            clen, ctype = struct.unpack_from("<II", data, off)
            chunks[ctype] = data[off + 8: off + 8 + clen]
            off += 8 + clen
        self.j = json.loads(chunks[0x4E4F534A])
        self.bin = chunks.get(0x004E4942, b"")
        self.parent = {}
        for i, n in enumerate(self.j["nodes"]):
            for ch in n.get("children", []):
                self.parent[ch] = i
        self.index = {n.get("name"): i for i, n in enumerate(self.j["nodes"])}

    def acc(self, idx):
        a = self.j["accessors"][idx]
        dt = np.dtype(COMP[a["componentType"]])
        k = NCOMP[a["type"]]
        if "bufferView" in a:
            bv = self.j["bufferViews"][a["bufferView"]]
            start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
            stride = bv.get("byteStride", 0)
            if stride and stride != dt.itemsize * k:
                arr = np.ndarray((a["count"], k), dtype=dt, buffer=self.bin, offset=start, strides=(stride, dt.itemsize))
            else:
                arr = np.frombuffer(self.bin, dtype=dt, count=a["count"] * k, offset=start).reshape(a["count"], k)
            arr = arr.astype(np.float64)
        else:
            arr = np.zeros((a["count"], k))
        if "sparse" in a:
            sp = a["sparse"]
            ibv = self.j["bufferViews"][sp["indices"]["bufferView"]]
            idt = np.dtype(COMP[sp["indices"]["componentType"]])
            ind = np.frombuffer(self.bin, dtype=idt, count=sp["count"],
                                offset=ibv.get("byteOffset", 0) + sp["indices"].get("byteOffset", 0))
            vbv = self.j["bufferViews"][sp["values"]["bufferView"]]
            val = np.frombuffer(self.bin, dtype=dt, count=sp["count"] * k,
                                offset=vbv.get("byteOffset", 0) + sp["values"].get("byteOffset", 0)).reshape(-1, k)
            arr = arr.copy()
            arr[ind] = val
        return arr

    @staticmethod
    def quat_mat(q):
        x, y, z, w = q
        return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

    def local(self, i, over=None):
        n = self.j["nodes"][i]
        if "matrix" in n and not over:
            return np.array(n["matrix"]).reshape(4, 4).T
        over = over or {}
        t = over.get("translation", n.get("translation", [0, 0, 0]))
        r = over.get("rotation", n.get("rotation", [0, 0, 0, 1]))
        s = over.get("scale", n.get("scale", [1, 1, 1]))
        M = np.eye(4)
        M[:3, :3] = self.quat_mat(r) @ np.diag(s)
        M[:3, 3] = t
        return M

    def sample(self, s, t):
        inp = self.acc(s["input"])[:, 0]
        out = self.acc(s["output"])
        interp = s.get("interpolation", "LINEAR")
        nk = len(inp)
        out = out.reshape(nk, -1) if interp != "CUBICSPLINE" else out.reshape(nk, 3, -1)[:, 1]
        if t <= inp[0]:
            return out[0]
        if t >= inp[-1]:
            return out[-1]
        i1 = int(np.searchsorted(inp, t, side="right"))
        i0 = i1 - 1
        u = (t - inp[i0]) / (inp[i1] - inp[i0])
        if interp == "STEP":
            return out[i0]
        a, b = out[i0], out[i1]
        if out.shape[1] == 4 and "rot" in s.get("_path", ""):
            if a.dot(b) < 0:
                b = -b
            q = a * (1 - u) + b * u
            return q / np.linalg.norm(q)
        return a * (1 - u) + b * u

    def anim_state(self, name, t):
        over, weights = {}, {}
        if name is None:
            return over, weights
        anim = next(a for a in self.j["animations"] if a["name"] == name)
        for ch in anim["channels"]:
            s = dict(anim["samplers"][ch["sampler"]])
            s["_path"] = "rot" if ch["target"]["path"] == "rotation" else ch["target"]["path"]
            v = self.sample(s, t)
            node, path = ch["target"]["node"], ch["target"]["path"]
            if path == "weights":
                weights[node] = v
            else:
                over.setdefault(node, {})[path] = v.tolist()
        return over, weights

    def world(self, i, over):
        M = self.local(i, over.get(i))
        p = self.parent.get(i)
        return M if p is None else self.world(p, over) @ M

    def duration(self, name):
        anim = next(a for a in self.j["animations"] if a["name"] == name)
        return max(self.j["accessors"][s["input"]]["max"][0] for s in anim["samplers"])

    def mesh_world(self, node_name, anim=None, t=0.0, with_normals=False):
        i = self.index[node_name]
        over, weights = self.anim_state(anim, t)
        M = self.world(i, over)
        mesh = self.j["meshes"][self.j["nodes"][i]["mesh"]]
        pts, nrm = [], []
        w = weights.get(i, self.j["nodes"][i].get("weights", mesh.get("weights")))
        for prim in mesh["primitives"]:
            p = self.acc(prim["attributes"]["POSITION"])
            n = self.acc(prim["attributes"]["NORMAL"])
            for k, tg in enumerate(prim.get("targets", [])):
                wk = float(w[k]) if w is not None and len(w) > k else 0.0
                if wk:
                    p = p + wk * self.acc(tg["POSITION"])
                    if "NORMAL" in tg:
                        n = n + wk * self.acc(tg["NORMAL"])
            pts.append(p @ M[:3, :3].T + M[:3, 3])
            nw = n @ np.linalg.inv(M[:3, :3])  # normal matrix (inverse transpose)
            nrm.append(nw)
        P = np.concatenate(pts)
        if with_normals:
            return P, np.concatenate(nrm)
        return P


def to_gltf(a):
    a = np.asarray(a)
    return np.stack([a[:, 0], a[:, 2], -a[:, 1]], axis=1)


def hausdorff(A, B):
    def one(X, Y):
        best = np.empty(len(X))
        for s in range(0, len(X), 512):
            d = ((X[s:s + 512, None, :] - Y[None, :, :]) ** 2).sum(-1)
            best[s:s + 512] = np.sqrt(d.min(axis=1))
        return best.max()
    return max(one(A, B), one(B, A))


