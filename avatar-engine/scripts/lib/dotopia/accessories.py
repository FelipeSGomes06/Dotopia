"""acc_headphones generator (Phase 2). Pure numpy SDFs -> closed meshes via dotopia.sdf.

Shared (identical for every body): earcup shell + yoke definition (CUP), cushion cross-section,
materials. Shape-specific (from the body's attachment profile, `acc_headphones` block): cup
position, headband arc (plane, centre, radius) and the cushion inner face, which is CARVED by the
body's own SDF offset by `gap` (controlled geometry adaptation: the cushion meets the surface
without intersecting or floating, whatever the body shape).
Units: profile values in R (body radius 0.5 m); body-local axes (x = character's left, -y = front, z = up).
"""
from __future__ import annotations

import math

import numpy as np

from . import sdf

R = 0.5
# shared earcup definition (R units, cup-local: a = outward axis, radii in the plane)
CUP = {
    "shell_radii": [0.335, 0.27],     # (vertical, depth) half-axes of the oval shell
    "shell_half_thickness": 0.125,
    "shell_rounding": 0.075,
    "shell_offset": 0.17,             # reference for yoke / band end placement
    "dome_centre": 0.12, "dome_depth": 0.18, "dome_cut": 0.055, "dome_cut_round": 0.035,
    "cushion_radii": [0.30, 0.235],
    "cushion_half_thickness": 0.075,
    "cushion_rounding": 0.06,
    "cushion_offset": 0.035,
    "yoke_radius": 0.055,
    "frame_blend": 0.03,
}


def _cup_axes(side):
    a = np.array([float(side), 0.0, 0.0])  # outward
    return a


def cup_pivot(prof, side):
    """Yoke joint on top of the shell (T03): the cup swivels about the body's y axis through this point."""
    c = np.asarray(prof["cup_contact"], float) * R * np.array([side, 1, 1])
    return c + _cup_axes(side) * CUP["shell_offset"] * R * 0.55 + np.array([0, 0, CUP["shell_radii"][0] * R * 0.55])


def _tilt_frame(prof, side):
    """p -> untilted cup frame. Tilt (deg, profile `cup_tilt_deg`, default 0 = Phase 2 behaviour) turns the cup's
    outward axis upward by `tilt` (follows a slanted body side); rotation about y through cup_pivot."""
    t = math.radians(prof.get("cup_tilt_deg", 0.0))
    if abs(t) < 1e-9:
        return lambda p: p
    piv = cup_pivot(prof, side)
    c, s = math.cos(t), math.sin(t)
    M = np.array([[c, 0.0, side * s], [0.0, 1.0, 0.0], [-side * s, 0.0, c]])
    return lambda p: piv + (p - piv) @ M.T


def shell_sdf(prof, side):
    """Domed oval earcup: ellipsoid cut flat on the inner side (iteration 2: the puck read as too boxy)."""
    c = np.asarray(prof["cup_contact"], float) * R
    c = c * np.array([side, 1, 1])
    a = _cup_axes(side)
    centre = c + a * CUP["dome_centre"] * R
    radii = np.array([CUP["dome_depth"], CUP["shell_radii"][1], CUP["shell_radii"][0]]) * R
    inner = abs(c[0]) + CUP["dome_cut"] * R
    tf = _tilt_frame(prof, side)

    def f(p):
        p = tf(p)
        d = sdf.sd_ellipsoid(p, centre, radii)
        return sdf.smax(d, inner - side * p[:, 0], CUP["dome_cut_round"] * R)
    return f


def cushion_sdf(prof, side, body_f):
    c = np.asarray(prof["cup_contact"], float) * R * np.array([side, 1, 1])
    a = _cup_axes(side)
    centre = c + a * CUP["cushion_offset"] * R
    gap = prof.get("gap", 0.004) * R
    tf = _tilt_frame(prof, side)

    def f(p):
        d = sdf.sd_round_cylinder(tf(p), centre, a, CUP["cushion_radii"][0] * R, CUP["cushion_half_thickness"] * R,
                                  CUP["cushion_rounding"] * R, radius_y=CUP["cushion_radii"][1] * R)
        # carve: keep only what lies outside the body offset surface (smooth intersection, tiny radius)
        return sdf.smax(d, -(body_f(p) - gap), 0.01 * R)
    return f


def band_sdf(prof):
    """Circular arc (Phase 2) or, if the band has 'radius_z' (T03), an elliptical arc centred at the yoke
    height (vertical tangents at the yokes): hugs low and wide bodies (capsule) without floating high above
    them. Circle path unchanged -> sphere / bunny meshes identical."""
    b = prof["band"]
    if b.get("radius_z") is not None:
        return _band_ellipse(prof)
    y = b["plane_y"] * R
    centre = np.array([b["centre_xz"][0] * R, y, b["centre_xz"][1] * R])
    Ra = b["radius"] * R
    half_t = b["thickness"] * 0.5 * R
    half_w = b["width"] * 0.5 * R
    rnd = min(half_t, half_w) * 0.8
    # arc ends: the cup tops (yoke), angle measured from +x toward +z in the band plane
    cx = prof["cup_contact"][0] * R + CUP["shell_offset"] * R * 0.55
    top = prof["cup_contact"][2] * R + CUP["shell_radii"][0] * R * 0.7
    angs = [math.degrees(math.atan2(top - centre[2], s * cx - centre[0])) for s in (1, -1)]
    a0, a1 = min(angs), max(angs)

    def f(p):
        q = p - centre
        x, z, yy = q[:, 0], q[:, 2], q[:, 1]
        ang = np.degrees(np.arctan2(z, x))
        r = np.hypot(x, z)
        # cross-section: rounded rectangle (radial thickness x axial width)
        dr, dy = np.abs(r - Ra) - half_t + rnd, np.abs(yy) - half_w + rnd
        d2 = np.minimum(np.maximum(dr, dy), 0) + np.hypot(np.maximum(dr, 0), np.maximum(dy, 0)) - rnd
        # outside the angular range: add the tangential distance beyond the end (rounded cap)
        def wrap(a):
            return (a + 180.0) % 360.0 - 180.0
        inside = (ang >= a0) & (ang <= a1)
        over = np.where(inside, 0.0, np.minimum(np.abs(wrap(ang - a0)), np.abs(wrap(ang - a1))))
        tdist = np.radians(over) * r
        return np.where(over > 0, np.hypot(np.maximum(d2, 0), tdist) + np.minimum(d2, 0), d2)
    return f, (a0, a1)


def _band_ellipse(prof):
    b = prof["band"]
    y = b["plane_y"] * R
    cx0, cz0 = b["centre_xz"][0] * R, b["centre_xz"][1] * R
    ra, rc = b["radius"] * R, b["radius_z"] * R
    half_t = b["thickness"] * 0.5 * R
    half_w = b["width"] * 0.5 * R
    rnd = min(half_t, half_w) * 0.8

    def f(p):
        x, z, yy = p[:, 0] - cx0, p[:, 2] - cz0, p[:, 1] - y
        # IQ ellipse distance approximation: exact on the curve, smooth nearby
        k0 = np.hypot(x / ra, z / rc)
        k1 = np.hypot(x / (ra * ra), z / (rc * rc))
        d_curve = k0 * (k0 - 1.0) / np.maximum(k1, 1e-12)
        dr, dy = np.abs(d_curve) - half_t + rnd, np.abs(yy) - half_w + rnd
        d2 = np.minimum(np.maximum(dr, dy), 0) + np.hypot(np.maximum(dr, 0), np.maximum(dy, 0)) - rnd
        below = np.maximum(-z, 0.0)          # upper half only: rounded end below the yoke height
        return np.where(z < 0, np.hypot(np.maximum(d2, 0), below) + np.minimum(d2, 0), d2)
    return f, (0.0, 180.0)


def yoke_sdf(prof, side):
    """Short rounded stem joining the band end to the top of the shell."""
    c = np.asarray(prof["cup_contact"], float) * R * np.array([side, 1, 1])
    a = _cup_axes(side)
    centre = c + a * CUP["shell_offset"] * R * 0.55
    p0 = centre + np.array([0, 0, CUP["shell_radii"][0] * R * 0.55])
    p1 = centre + np.array([0, 0, CUP["shell_radii"][0] * R * 1.05])
    r = CUP["yoke_radius"] * R

    def f(p):
        ba = p1 - p0
        h = np.clip(((p - p0) @ ba) / (ba @ ba), 0, 1)
        return np.linalg.norm(p - p0 - h[:, None] * ba, axis=1) - r
    return f


def frame_sdf(prof):
    band, _ = band_sdf(prof)
    parts = [band, shell_sdf(prof, 1), shell_sdf(prof, -1), yoke_sdf(prof, 1), yoke_sdf(prof, -1)]
    k = CUP["frame_blend"] * R

    def f(p):
        d = parts[0](p)
        for g in parts[1:]:
            d = sdf.smin(d, g(p), k)
        return d
    return f


def bounds(prof, margin=0.06):
    b = prof["band"]
    xm = (abs(prof["cup_contact"][0]) + CUP["shell_offset"] + CUP["shell_half_thickness"] + 0.05) * R + margin
    ytop = (b["centre_xz"][1] + b.get("radius_z", b["radius"]) + b["thickness"]) * R + margin
    zbot = (prof["cup_contact"][2] - CUP["shell_radii"][0] - 0.05) * R - margin
    ym = max(CUP["shell_radii"][1] * R, b["width"] * R) + abs(prof["cup_contact"][1]) * R + margin
    yc = prof["cup_contact"][1] * R
    return [-xm, yc - ym, zbot], [xm, yc + ym, ytop]


def _non_manifold_edges(q):
    """Number of edges shared by more than two faces (quads / polygons as vertex-index rows)."""
    from collections import Counter
    cnt = Counter()
    for f in np.asarray(q):
        for a, b in zip(f, np.roll(f, -1)):
            cnt[(min(a, b), max(a, b))] += 1
    return sum(1 for n in cnt.values() if n > 2)


def build(prof, body_f, cell=0.006):
    """Return dict part -> (verts, quads) in body-local metres."""
    lo, hi = bounds(prof)
    out = {"frame": sdf.mesh(frame_sdf(prof), lo, hi, cell, relax_iters=2)}
    for side, name in ((1, "cushion_left"), (-1, "cushion_right")):
        c = np.asarray(prof["cup_contact"], float) * R * np.array([side, 1, 1])
        ext = np.array([CUP["cushion_half_thickness"] + 0.12, CUP["cushion_radii"][1] + 0.08,
                        CUP["cushion_radii"][0] + 0.08]) * R
        if prof.get("cup_tilt_deg", 0.0):   # tilted cup: enclose the rotated cushion box
            ext = np.full(3, float(np.linalg.norm(ext)))
        g = cushion_sdf(prof, side, body_f)
        v, q = sdf.mesh(g, c - ext, c + ext, cell * 0.8, relax_iters=2)
        if _non_manifold_edges(q):
            # T02 fallback (only when the standard mesh is non-manifold, so every existing manifold cushion stays
            # byte-identical): mesh in MIRRORED coordinates on the other cushion's grid, then mirror back. Generic for
            # any body; seen on the smoothed triangle (2 edges shared by > 2 faces, a sampling coincidence of the grid).
            # T04: also for the LEFT cushion (rosette: 2 such edges on the left); if the mirrored grid is still
            # non-manifold, a slightly finer cell (x0.97) is the last deterministic fallback.
            M = np.array([-1.0, 1.0, 1.0])
            v2, q2 = sdf.mesh(lambda p: g(p * M), c * M - ext, c * M + ext, cell * 0.8, relax_iters=2)
            v2, q2 = v2 * M, np.asarray(q2)[:, ::-1]
            if _non_manifold_edges(q2):
                v2, q2 = sdf.mesh(g, c - ext, c + ext, cell * 0.8 * 0.97, relax_iters=2)
            v, q = v2, q2
        out[name] = (v, q)
    return out
