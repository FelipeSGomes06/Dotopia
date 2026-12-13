"""sdf_body family (ADR-0001): analytic signed distance fields + smooth unions -> closed quad mesh.

Why analytic numpy SDFs (and not only the geometry-node SDF grid nodes validated in Phase 0):
exact, tunable blend radius (polynomial smooth-min), an analytic field that is reused for vertex
re-projection, eye/accessory conforming and cushion carving, and fully deterministic output.
The geometry-node path (Mesh to SDF Grid / SDF Grid Boolean / Fillet / Grid to Mesh) stays available.

Pipeline: sample f on a regular grid -> naive surface nets (one vertex per sign-changing cell, one
quad per sign-changing grid edge; closed 2-manifold for a closed surface away from the grid border)
-> Newton projection of every vertex onto f = 0 -> tangential Laplacian relaxation + re-projection.
All functions take/return numpy arrays of shape (N, 3); f(p) < 0 inside.
"""
from __future__ import annotations

import numpy as np


# ------------------------------------------------------------------------------------- primitives

def rot_matrix(axis, angle_deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.radians(angle_deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def sd_sphere(p, c, r):
    return np.linalg.norm(p - np.asarray(c), axis=1) - r


def sd_ellipsoid(p, c, radii, rot=None):
    """Bound-correct approximation (IQ): exact on the surface, smooth gradient. rot maps local->world."""
    q = p - np.asarray(c)
    if rot is not None:
        q = q @ rot  # world -> local (rot is orthonormal)
    r = np.asarray(radii, float)
    k0 = np.linalg.norm(q / r, axis=1)
    k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-12)


def sd_round_cylinder(p, c, axis, radius, half_height, rounding, radius_y=None):
    """Rounded cylinder along `axis` (unit), elliptical cross-section allowed via radius_y (2nd axis)."""
    axis = np.asarray(axis, float)
    axis /= np.linalg.norm(axis)
    up = np.array([0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(up, axis)
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    q = p - np.asarray(c)
    h = q @ axis
    a, b = q @ u, q @ v
    ry = radius_y if radius_y is not None else radius
    # elliptical radial distance (approximate, exact on the boundary)
    rr = np.sqrt((a / radius) ** 2 + (b / ry) ** 2)
    radial = (rr - 1.0) * min(radius, ry) - 0.0
    d = np.stack([radial + rounding, np.abs(h) - half_height + rounding], 1)
    return np.minimum(np.maximum(d[:, 0], d[:, 1]), 0.0) + np.linalg.norm(np.maximum(d, 0.0), axis=1) - rounding


def sd_arc_tube(p, centre, plane_u, plane_v, arc_radius, tube_radius, angle_from_deg, angle_to_deg):
    """Tube of radius tube_radius around a circular arc (centre, radius) in the plane (u, v);
    angles measured from +u toward +v. Ends are rounded (capsule-like)."""
    u = np.asarray(plane_u, float)
    v = np.asarray(plane_v, float)
    n = np.cross(u, v)
    q = p - np.asarray(centre)
    x, y, z = q @ u, q @ v, q @ n
    ang = np.degrees(np.arctan2(y, x))
    a0, a1 = angle_from_deg, angle_to_deg
    inside = (ang >= a0) & (ang <= a1)
    rxy = np.hypot(x, y)
    d_in = np.sqrt((rxy - arc_radius) ** 2 + z ** 2) - tube_radius
    ends = []
    for a in (a0, a1):
        e = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]) * arc_radius
        ends.append(np.sqrt((x - e[0]) ** 2 + (y - e[1]) ** 2 + z ** 2) - tube_radius)
    return np.where(inside, d_in, np.minimum(ends[0], ends[1]))


# -------------------------------------------------------------------------------------- operators

def smin(a, b, k):
    """Polynomial smooth minimum (blend radius k)."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def gradient(f, p, eps=1e-4):
    g = np.empty_like(p)
    for i in range(3):
        d = np.zeros(3)
        d[i] = eps
        g[:, i] = (f(p + d) - f(p - d)) / (2 * eps)
    return g


# ---------------------------------------------------------------------------------------- meshing

_CORNERS = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
_EDGES = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]


def surface_nets(f, bmin, bmax, cell):
    """Naive surface nets. Returns verts (N,3) and quads (M,4) with outward orientation."""
    bmin, bmax = np.asarray(bmin, float), np.asarray(bmax, float)
    n = np.ceil((bmax - bmin) / cell).astype(int) + 1
    xs = [bmin[i] + np.arange(n[i]) * cell for i in range(3)]
    X, Y, Z = np.meshgrid(*xs, indexing="ij")
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    G = np.empty(len(P))
    for s in range(0, len(P), 400000):
        G[s:s + 400000] = f(P[s:s + 400000])
    G = G.reshape(n)
    if (G[0] < 0).any() or (G[-1] < 0).any() or (G[:, 0] < 0).any() or (G[:, -1] < 0).any() or (G[:, :, 0] < 0).any() or (G[:, :, -1] < 0).any():
        raise ValueError("surface touches the sampling box: enlarge bounds")
    nc = n - 1
    cg = [G[c[0]:c[0] + nc[0], c[1]:c[1] + nc[1], c[2]:c[2] + nc[2]] for c in _CORNERS]
    ins = np.stack([g < 0 for g in cg])
    active = ins.any(0) & ~ins.all(0)
    idx = -np.ones(nc, int)
    idx[active] = np.arange(active.sum())
    ai = np.argwhere(active)
    acc = np.zeros((len(ai), 3))
    cnt = np.zeros(len(ai))
    for e0, e1 in _EDGES:
        g0, g1 = cg[e0][active], cg[e1][active]
        m = (g0 < 0) != (g1 < 0)
        t = np.where(m, g0 / np.where(m, g0 - g1, 1.0), 0.0)
        p0 = ai + _CORNERS[e0]
        p1 = ai + _CORNERS[e1]
        pt = p0 + (p1 - p0) * t[:, None]
        acc[m] += pt[m]
        cnt[m] += 1
    verts = bmin + acc / cnt[:, None] * cell
    quads = []
    ins_g = G < 0
    for axis in range(3):
        o = [1 if a == axis else 0 for a in range(3)]
        a0 = ins_g[:n[0] - o[0], :n[1] - o[1], :n[2] - o[2]]
        a1 = ins_g[o[0]:, o[1]:, o[2]:]
        ch = a0 != a1
        e = np.argwhere(ch)
        oth = [a for a in range(3) if a != axis]
        ok = np.all([(e[:, a] >= 1) & (e[:, a] <= nc[a] - 1) for a in oth], 0)
        e = e[ok]
        flip = a0[tuple(e.T)]
        c = []
        for d1, d2 in ((0, 0), (1, 0), (1, 1), (0, 1)):
            cc = e.copy()
            cc[:, oth[0]] -= 1 - d1
            cc[:, oth[1]] -= 1 - d2
            c.append(idx[tuple(cc.T)])
        q = np.stack(c, 1)
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    quads = np.concatenate(quads)
    # orientation: make every face normal agree with the field gradient
    fc = verts[quads].mean(1)
    fn = np.cross(verts[quads[:, 2]] - verts[quads[:, 0]], verts[quads[:, 3]] - verts[quads[:, 1]])
    g = gradient(f, fc)
    bad = (fn * g).sum(1) < 0
    quads[bad] = quads[bad][:, ::-1]
    return verts, quads


def project(f, v, iters=6):
    """Newton steps onto f = 0 along the gradient."""
    for _ in range(iters):
        g = gradient(f, v)
        v = v - (f(v) / np.maximum((g * g).sum(1), 1e-12))[:, None] * g
    return v


def relax(f, v, quads, iters=3, lam=0.5):
    """Tangential Laplacian smoothing + re-projection (improves quad shape, keeps the surface)."""
    nv = len(v)
    e = np.concatenate([quads[:, [0, 1]], quads[:, [1, 2]], quads[:, [2, 3]], quads[:, [3, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=nv).astype(float)
    for _ in range(iters):
        s = np.zeros_like(v)
        np.add.at(s, e[:, 0], v[e[:, 1]])
        lap = s / deg[:, None] - v
        n = gradient(f, v)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        lap -= n * (lap * n).sum(1, keepdims=True)
        v = project(f, v + lam * lap, 4)
    return v


def mesh(f, bmin, bmax, cell, relax_iters=3):
    v, q = surface_nets(f, bmin, bmax, cell)
    v = project(f, v, 8)
    v = relax(f, v, q, relax_iters)
    return v, q


def to_object(name, verts, faces, smooth=True):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.validate()
    me.update()
    if smooth:
        me.shade_smooth()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj
