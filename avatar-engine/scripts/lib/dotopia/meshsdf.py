"""Signed distance to a triangulated mesh (Phase 2 · T02).

The analytic SDF describes the SOURCE surface; the optimised runtime mesh deviates from it (chord sag,
remeshing). Runtime facial components must be fitted to the runtime triangles themselves: this callable
has the same interface as dotopia.sdf fields (f(P: (N,3)) -> (N,)) so dotopia.conform works unchanged.
Sign from the nearest face normal (meshes are closed with outward normals: validated).
"""
from __future__ import annotations

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


class MeshSDF:
    def __init__(self, verts, polys):
        self.verts = np.asarray(verts, float)
        self.polys = [list(map(int, p)) for p in polys]
        self.bvh = BVHTree.FromPolygons([tuple(v) for v in self.verts.tolist()], self.polys)

    @classmethod
    def from_object(cls, obj, matrix=None):
        me = obj.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        if matrix is not None:
            M = np.asarray(matrix)
            co = co @ M[:3, :3].T + M[:3, 3]
        return cls(co, [list(p.vertices) for p in me.polygons])

    def __call__(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        out = np.empty(len(P))
        for i, p in enumerate(P):
            v = Vector(p)
            loc, nrm, _idx, d = self.bvh.find_nearest(v)
            out[i] = d if (v - loc).dot(nrm) >= 0 else -d
        return out
