"""Surface-conforming face features for ANY body given as a signed distance field (Phase 2).

Generalises the Phase 1 sphere-only eye patch (geometry.conformed_oval_patch):
  * placement: features are designed in the FRONT orthographic projection (how references are
    measured) and every vertex is put on the offset surface f = lift by marching the front ray;
  * blink: squash in the eye's local frame, then re-projection onto f = lift (no sphere math);
  * gaze: rigid rotation about a shape-specific pivot = centre of the sphere best fitted to the
    face region; validate() measures the clearance error that this approximation leaves on a
    non-spherical face (if it is too large the body needs per-vertex re-projection instead).
All coordinates body-local (origin = body centre, x = character's left, -y = front, z = up).
Face coordinates (fx, fz) are rotated by the face yaw: x = fx*cos(yaw) ... see face_to_body().
"""
from __future__ import annotations

import math

import numpy as np

from . import sdf


def normals(f, p):
    g = sdf.gradient(f, np.atleast_2d(p))
    return g / np.linalg.norm(g, axis=1, keepdims=True)


def front_surface(f, xz, lift=0.0, yaw_deg=0.0, y0=-1.5, y1=0.5, steps=200):
    """Points where the ray from the front (direction +y, rotated by yaw about z) first meets f = lift."""
    xz = np.atleast_2d(np.asarray(xz, float))
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    # ray origin in the yawed frame, then rotate to the body frame
    t = np.linspace(y0, y1, steps)
    out = np.empty((len(xz), 3))
    for i, (x, z) in enumerate(xz):
        loc = np.stack([np.full_like(t, x), t, np.full_like(t, z)], 1)
        P = np.stack([loc[:, 0] * c - loc[:, 1] * s, loc[:, 0] * s + loc[:, 1] * c, loc[:, 2]], 1)
        d = f(P) - lift
        k = int(np.argmax(d < 0))
        if d[k] >= 0:
            raise ValueError(f"front ray misses the surface at {x, z}")
        a, b = P[k - 1], P[k]
        for _ in range(40):  # bisection
            m = 0.5 * (a + b)
            if f(m[None])[0] - lift > 0:
                a = m
            else:
                b = m
        out[i] = 0.5 * (a + b)
    return out


def project_offset(f, p, lift, iters=8):
    for _ in range(iters):
        g = sdf.gradient(f, p)
        p = p - ((f(p) - lift) / np.maximum((g * g).sum(1), 1e-12))[:, None] * g
    return p


def local_frame(f, centre):
    """(t_u toward +x, t_v up-tangent, n outward) at a surface point of an arbitrary SDF."""
    n = normals(f, centre)[0]
    t_u = np.cross([0.0, 0.0, 1.0], n)
    t_u /= np.linalg.norm(t_u)
    if t_u[0] < 0:
        t_u = -t_u
    t_v = np.cross(n, t_u)
    if t_v[2] < 0:
        t_v = -t_v
    return t_u, t_v, n


def oval_patch(f, centre_xz, width, height, lift, segments=48, rings=5, blink_scale=0.07, yaw_deg=0.0,
               tilt_deg=0.0):
    """eyes_oval instance conformed to f. Returns dict(verts, faces, blink, centre, frame)."""
    cx, cz = centre_xz
    pts = [(cx, cz)]
    ca, sa = math.cos(math.radians(tilt_deg)), math.sin(math.radians(tilt_deg))
    for r in range(1, rings + 1):
        k = (r / rings) ** 0.85
        for s in range(segments):
            a = 2 * math.pi * s / segments
            u, v = math.cos(a) * width * 0.5 * k, math.sin(a) * height * 0.5 * k
            pts.append((cx + u * ca - v * sa, cz + u * sa + v * ca))
    V = front_surface(f, pts, lift, yaw_deg)
    faces = [[0, 1 + s, 1 + (s + 1) % segments] for s in range(segments)]
    for r in range(rings - 1):
        a0, b0 = 1 + r * segments, 1 + (r + 1) * segments
        for s in range(segments):
            n_ = (s + 1) % segments
            faces.append([a0 + s, b0 + s, b0 + n_, a0 + n_])
    faces = orient(V, faces, f)
    centre = V[0]
    t_u, t_v, n = local_frame(f, centre)
    out = {"verts": V, "faces": faces, "centre_lifted": centre, "frame": (t_u, t_v, n),
           "centre_surface": project_offset(f, centre[None], 0.0)[0]}
    if blink_scale is not None:
        d = V - centre
        u, v, w = d @ t_u, d @ t_v, d @ n
        squash = centre + np.outer(u, t_u) + np.outer(v * blink_scale, t_v) + np.outer(w, n)
        out["blink"] = project_offset(f, squash, lift)
    return out


def ribbon(f, centreline_xz, widths, lift, samples=64, across=3, yaw_deg=0.0, cap=6):
    """Closed-eye stroke: a strip of variable width along a front-projected centreline, conformed to f.
    Ends are rounded by a fan of `cap` segments. Returns dict(verts, faces, spine)."""
    cl = np.asarray(centreline_xz, float)
    wd = np.asarray(widths, float)
    # resample by arc length with a Catmull-Rom-like smooth (cumulative chord + cubic interpolation)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]
    s = np.linspace(0, seg[-1], samples)
    x = np.interp(s, seg, cl[:, 0])
    z = np.interp(s, seg, cl[:, 1])
    w = np.interp(s, seg, wd)
    for _ in range(4):  # light smoothing of the polyline (keeps end points)
        x[1:-1] = 0.25 * x[:-2] + 0.5 * x[1:-1] + 0.25 * x[2:]
        z[1:-1] = 0.25 * z[:-2] + 0.5 * z[1:-1] + 0.25 * z[2:]
    tx, tz = np.gradient(x), np.gradient(z)
    L = np.hypot(tx, tz)
    nx, nz = -tz / L, tx / L  # 2D normal of the stroke (front projection)
    pts2 = []
    rows = []
    for i in range(samples):
        row = []
        for j in range(across):
            o = (j / (across - 1) - 0.5) * w[i]
            row.append(len(pts2))
            pts2.append((x[i] + nx[i] * o, z[i] + nz[i] * o))
        rows.append(row)
    faces = []
    for i in range(samples - 1):
        for j in range(across - 1):
            faces.append([rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]])
    # rounded caps: half-disc fans at both ends
    for end, sign in ((0, -1), (samples - 1, 1)):
        tdir = np.array([tx[end], tz[end]]) / L[end] * sign
        ndir = np.array([nx[end], nz[end]])
        ring = [rows[end][0]]
        for k in range(1, cap):
            a = math.pi * k / cap
            v = (-math.cos(a) * ndir + math.sin(a) * tdir) * w[end] * 0.5
            ring.append(len(pts2))
            pts2.append((x[end] + v[0], z[end] + v[1]))
        ring.append(rows[end][-1])
        mid = rows[end][across // 2]  # the middle spine vertex is the fan centre
        for k in range(len(ring) - 1):
            if mid not in (ring[k], ring[k + 1]):
                faces.append([mid, ring[k], ring[k + 1]])
    V = front_surface(f, pts2, lift, yaw_deg)
    faces = orient(V, faces, f)
    spine = V[[r[across // 2] for r in rows]]
    return {"verts": V, "faces": faces, "spine": spine, "spine_xz": np.stack([x, z], 1), "width": w}


def orient(V, faces, f):
    """Make every face normal point away from the body (outward)."""
    out = []
    for fc in faces:
        p = V[fc]
        nrm = np.cross(p[1] - p[0], p[2] - p[0])
        g = normals(f, p.mean(0)[None])[0]
        out.append(list(fc) if nrm @ g >= 0 else list(fc)[::-1])
    return out


def fit_sphere(points):
    """Least-squares sphere through points -> (centre, radius, rms residual)."""
    P = np.asarray(points, float)
    A = np.c_[2 * P, np.ones(len(P))]
    b = (P * P).sum(1)
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    c = sol[:3]
    r = math.sqrt(sol[3] + c @ c)
    res = np.linalg.norm(P - c, axis=1) - r
    return c, r, float(np.sqrt((res ** 2).mean()))


def face_region_points(f, centre_xz_list, radius, yaw_deg=0.0, n=9):
    """Surface samples covering the region swept by the eyes under gaze (front projection)."""
    pts = []
    for cx, cz in centre_xz_list:
        for gx in np.linspace(-radius, radius, n):
            for gz in np.linspace(-radius, radius, n):
                if gx * gx + gz * gz <= radius * radius:
                    pts.append((cx + gx, cz + gz))
    return front_surface(f, pts, 0.0, yaw_deg)


def rotation(yaw_deg, pitch_deg):
    """Gaze rotation: yaw about +z (positive = toward the character's left, +x), pitch about +x (up)."""
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    Rz = np.array([[math.cos(y), math.sin(y), 0], [-math.sin(y), math.cos(y), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    return Rx @ Rz


def gaze_clearance(f, verts, pivot, lift, yaws=(-12, 0, 12), pitches=(-8, 0, 8)):
    """Max |f - lift| of eye vertices rotated rigidly about the pivot (metres)."""
    worst = 0.0
    for yv in yaws:
        for pv in pitches:
            Rm = rotation(yv, pv)
            q = (verts - pivot) @ Rm.T + pivot
            worst = max(worst, float(np.abs(f(q) - lift).max()))
    return worst


# ------------------------------------------------------------------ modular eye styles (Phase 4 · T01, generic)
def eye_patch(f, centre_xz, style, lift, segments=48, rings=5, yaw_deg=0.0, side_sign=1):
    """Any eye style from its metadata (faces.params 'eye_styles'), conformed to f like oval_patch.

    style keys (R already applied: metres): width, height (outer silhouette, front projection), blink_scale,
    layers: ["shape"] (one tone) or ["sclera", "pupil"] (two tones, ONE mesh, per-face layer index -> material slot),
    pupil_d (diameter), pupil_offset ([fx, fz] fraction of width / height, from the eye centre),
    pupil_offset_mirror (False: both pupils offset in the same screen direction, as the reference),
    closed_width (closed-line length).
    Two-tone construction (front plane): pupil disc (rings / 2) + sclera annulus whose rings run, per angle about the
    pupil centre, from the pupil rim to the outer ellipse -> no overlap between layers (no depth fighting), one
    shared rim. Closed state ('blink' target): the PUPIL spreads over the closed line (dark line, like every other
    closed eye of the collection) and every sclera vertex goes to the closed-line rim point of its own angle, so each
    sclera face collapses to a segment (zero area, never drawn over the line). 'zero': closed line at zero height.
    Returns dict(verts, faces, layer, blink, zero, centre_lifted, frame, centre_surface)."""
    cx, cz = centre_xz
    W, H = style["width"], style["height"]
    layers = style.get("layers", ["shape"])
    if len(layers) == 1:
        e = oval_patch(f, centre_xz, W, H, lift, segments, rings, style.get("blink_scale", 0.07), yaw_deg)
        t_u, t_v, n = e["frame"]
        d = e["blink"] - e["centre_lifted"]
        e["zero"] = project_offset(f, e["centre_lifted"] + np.outer(d @ t_u, t_u) + np.outer(d @ n, n), lift)
        e["layer"] = [0] * len(e["faces"])
        return e
    pd = style["pupil_d"]
    ox, oz = style.get("pupil_offset", (0.0, 0.0))
    sx = side_sign if style.get("pupil_offset_mirror", False) else 1.0
    px, pz = cx + sx * ox * W, cz + oz * H
    # T02: with a boundary band the pupil gives one ring to the sclera (same triangle count): the band took one
    # sclera ring and the wider sclera faces sagged 0.24 mm deeper over the faceted runtime body (measured, sphere)
    rp = rings_p = max(2, rings // 2 - (1 if float(style.get("rim_width", 0.0)) > 0 and rings >= 5 and style.get("rim_ring_from_pupil", True) else 0))
    rs = max(2, rings - rings_p + 1)
    th = 2 * math.pi * np.arange(segments) / segments
    a, b = W / 2, H / 2
    pts = [(px, pz)]
    for r in range(1, rp + 1):                      # pupil disc
        k = (r / rp) ** 0.85
        for t in th:
            pts.append((px + math.cos(t) * pd / 2 * k, pz + math.sin(t) * pd / 2 * k))
    rim = 1 + (rp - 1) * segments                   # first vertex of the pupil rim ring
    outer = []
    for t in th:                                    # ray from the pupil centre to the outer ellipse
        dx, dz = math.cos(t), math.sin(t)
        ux, uz = (px - cx) / a, (pz - cz) / b
        A_, B_, C_ = (dx / a) ** 2 + (dz / b) ** 2, 2 * (ux * dx / a + uz * dz / b), ux * ux + uz * uz - 1
        s = (-B_ + math.sqrt(B_ * B_ - 4 * A_ * C_)) / (2 * A_)
        outer.append((px + dx * s, pz + dz * s))
    dep_split = float(style.get("closed_depth", 0.0)) > 0
    if dep_split:   # T02: the sclera gets its OWN copy of the pupil rim ring (split edge; coincident while open)
        rim_copy = len(pts)
        for i in range(segments):
            pts.append(pts[rim + i])
    rim_w = float(style.get("rim_width", 0.0))       # T02: optional sclera boundary band (layer 2), metres
    # sclera rings (the rim is shared with the pupil). T02 boundary band: the band REPLACES the outermost regular
    # band (same ring count -> same triangle budget): regular rings up to the band's inner edge, then the ellipse
    for r in range(1, rs):
        for i, t in enumerate(th):
            p0 = (px + math.cos(t) * pd / 2, pz + math.sin(t) * pd / 2)
            if rim_w > 0 and rs > 2:
                L_ = math.hypot(outer[i][0] - p0[0], outer[i][1] - p0[1])
                kr = 1.0 - min(0.5, rim_w / max(L_, 1e-9))
                k = kr * r / (rs - 2) if r < rs - 1 else 1.0
            else:
                k = r / (rs - 1)
            pts.append((p0[0] + (outer[i][0] - p0[0]) * k, p0[1] + (outer[i][1] - p0[1]) * k))
    V = front_surface(f, pts, lift, yaw_deg)
    faces, layer = [], []
    for s in range(segments):
        faces.append([0, 1 + s, 1 + (s + 1) % segments]); layer.append(1)
    for r in range(rp - 1):
        a0, b0 = 1 + r * segments, 1 + (r + 1) * segments
        for s in range(segments):
            n_ = (s + 1) % segments
            faces.append([a0 + s, b0 + s, b0 + n_, a0 + n_]); layer.append(1)
    s0 = 1 + rp * segments + (segments if dep_split else 0)
    rows = [rim_copy if dep_split else rim] + [s0 + r * segments for r in range(rs - 1)]
    for j, (a0, b0) in enumerate(zip(rows[:-1], rows[1:])):
        band = 2 if (rim_w > 0 and rs > 2 and j == len(rows) - 2) else 0
        for s in range(segments):
            n_ = (s + 1) % segments
            faces.append([a0 + s, b0 + s, b0 + n_, a0 + n_]); layer.append(band)
    faces = orient(V, faces, f)
    # closed line about the EYE centre (not the pupil): pupil vertex (rho, theta) -> closed ellipse (rho, theta).
    # Sclera vertices (outside the shared rim): T01 sent them to the closed rim point of their angle (zero-area faces
    # ON the dark line: coplanar -> light specks inside the closed line once correctives / bulge opened them, T01
    # regression). Phase 4 · T02: style key 'closed_depth' (> 0) sends them INSIDE the line (centre segment,
    # SCLERA_INSIDE of the closed half-width) and BEHIND it (lift - closed_depth): whatever area they keep is hidden
    # by the dark line in front. closed_depth 0 / absent = T01 behaviour.
    cw, ch = style.get("closed_width", W) / 2, H * style.get("blink_scale", 0.07) / 2
    dep = float(style.get("closed_depth", 0.0))
    cl, zr = [(cx, cz)], [(cx, cz)]
    ce = float(style.get("closed_exp", 2.0))   # T02: superellipse closed line (> 2: fuller tips, AA-stable)
    for r in range(1, rp + 1):
        k = (r / rp) ** 0.85
        for t in th:
            ux_, uz_ = _sexp(t, ce)
            cl.append((cx + ux_ * cw * k, cz + uz_ * ch * k))
            zr.append((cx + ux_ * cw * k, cz))
    n_front = len(cl)
    if dep_split:   # rim copy: closed = the pupil rim's closed point (hidden later by depth only)
        cl += cl[rim:rim + segments]
        zr += zr[rim:rim + segments]
    for r in range(1, rs):
        for t in th:
            if dep > 0:
                cl.append((cx + math.cos(t) * cw * SCLERA_INSIDE, cz))
                zr.append((cx + math.cos(t) * cw * SCLERA_INSIDE, cz))
            else:
                cl.append((cx + math.cos(t) * cw, cz + math.sin(t) * ch))
                zr.append((cx + math.cos(t) * cw, cz))
    # the eye centre (not a vertex in two-tone meshes) defines the frame / anchor: projected eye centre
    centre = front_surface(f, [(cx, cz)], lift, yaw_deg)[0]
    t_u, t_v, n = local_frame(f, centre)
    blink = front_surface(f, cl, lift, yaw_deg)
    zero = front_surface(f, zr, lift, yaw_deg)
    if dep > 0:
        blink[n_front:] = front_surface(f, cl[n_front:], lift - dep, yaw_deg)
        zero[n_front:] = front_surface(f, zr[n_front:], lift - dep, yaw_deg)
    twins = np.stack([rim_copy + np.arange(segments), rim + np.arange(segments)], 1) if dep_split else np.zeros((0, 2), int)
    return {"verts": V, "faces": faces, "layer": layer, "blink": blink, "zero": zero, "centre_lifted": centre,
            "frame": (t_u, t_v, n), "centre_surface": project_offset(f, centre[None], 0.0)[0],
            "behind": np.r_[np.zeros(n_front, bool), np.ones(len(cl) - n_front, bool)] if dep > 0 else np.zeros(len(cl), bool),
            "twins": twins}


def _sexp(t, e):
    c, s_ = math.cos(t), math.sin(t)
    return (math.copysign(abs(c) ** (2 / e), c), math.copysign(abs(s_) ** (2 / e), s_)) if e != 2.0 else (c, s_)


SCLERA_INSIDE = 0.8   # T02: closed two-tone eye -> hidden sclera spans 80 % of the closed line (inside the dark line)


# ------------------------------------------------------------- generic outlines (Phase 4 · T02, any silhouette)
def shape_poly(spec, n=96, side_sign=1):
    """2D outline (metres, eye-local: +u = body +x = screen right, +v = up) from a metadata shape spec (already in
    metres). kinds: superellipse {w, h, n_exp}, winged {w_body, h_body, wing_len, wing_root, wing_tip, wing_v, tilt_deg}
    (wing points OUTWARD: +u * side_sign), tee {w_bar, h_bar, w_stem, h_stem, r_corner}. Returns (N, 2) CCW."""
    k = spec["kind"]
    off = np.asarray(spec.get("offset", (0.0, 0.0)), float)
    if k == "superellipse":
        a, b, e = spec["w"] / 2, spec["h"] / 2, float(spec.get("n_exp", 2.0))
        t = 2 * np.pi * np.arange(n) / n
        c, s_ = np.cos(t), np.sin(t)
        P = np.stack([a * np.sign(c) * np.abs(c) ** (2 / e), b * np.sign(s_) * np.abs(s_) ** (2 / e)], 1)
    elif k == "winged":
        a, b = spec["w_body"] / 2, spec["h_body"] / 2
        L, tr, tt, zw = spec["wing_len"], spec["wing_root"] / 2, spec["wing_tip"] / 2, spec.get("wing_v", 0.0)
        tl = math.tan(math.radians(spec.get("tilt_deg", 0.0)))
        # body ellipse (CCW from the wing side), the arc between the wing's root edges is replaced by the wing
        t = 2 * np.pi * np.arange(n) / n
        E = np.stack([a * np.cos(t), b * np.sin(t)], 1)
        keep = ~((E[:, 1] < zw + tr) & (E[:, 1] > zw - tr) & (E[:, 0] > 0))
        root_top = np.array([a * math.sqrt(max(0.0, 1 - ((zw + tr) / b) ** 2)), zw + tr])
        root_bot = np.array([a * math.sqrt(max(0.0, 1 - ((zw - tr) / b) ** 2)), zw - tr])
        # wing end (T02 it. 2): rounded-rectangle end, corner radius rcn = tip_corner * tt (1 = semicircular cap,
        # the it. 1 look read as a bulb; the ref_03 icon wing ends blunt)
        rcn = float(spec.get("tip_corner", 1.0)) * tt
        x_tip = max(root_top[0], root_bot[0]) + max(L - rcn, 0.0)   # the end reaches +L
        cz = zw + tl * L
        cap = ([np.array([x_tip, cz + tt - rcn]) + rcn * np.array([math.sin(q), math.cos(q)]) for q in np.linspace(0, math.pi / 2, 5)]
               + [np.array([x_tip, cz - tt + rcn]) + rcn * np.array([math.sin(q), math.cos(q)]) for q in np.linspace(math.pi / 2, math.pi, 5)])
        if rcn >= tt - 1e-12:
            cap = [np.array([x_tip, cz]) + tt * np.array([math.sin(q), math.cos(q)]) for q in np.linspace(0, math.pi, 9)]
        wing = [root_bot, *[np.array([root_bot[0] + (x_tip - root_bot[0]) * q, zw - tr + (tr - tt) * q + tl * L * q])
                            for q in (0.33, 0.66)], *cap[::-1], *[np.array([root_top[0] + (x_tip - root_top[0]) * q,
                                                                             zw + tr - (tr - tt) * q + tl * L * q])
                                                                   for q in (0.66, 0.33)], root_top]
        # ellipse from just above the wing (CCW: +u side up, over the top, down the far side, back under) then wing
        idx = np.nonzero(keep)[0]
        start = idx[np.argmax((E[idx, 1] > zw) & (E[idx, 0] > 0) & (np.r_[False, ~keep[:-1]][idx]))] if (~keep).any() else 0
        order = [(start + i) % n for i in range(n) if keep[(start + i) % n]]
        P = np.vstack([E[order], np.array(wing)])
        P[:, 0] *= side_sign
        if side_sign < 0:
            P = P[::-1]
    elif k == "tee":
        wb, hb, ws, hs, rc = spec["w_bar"] / 2, spec["h_bar"], spec["w_stem"] / 2, spec["h_stem"], spec.get("r_corner", 0.0)
        top = hb / 2
        pts = []
        # bar: rounded rectangle corners (top-left -> bottom-left -> stem -> bottom-right -> top-right) CCW
        def arc(cxy, r, a0, a1, m=5):
            return [cxy + r * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(a0, a1, m)]
        pts += arc(np.array([-wb + rc, top - rc]), rc, math.pi / 2, math.pi)
        pts += arc(np.array([-wb + rc, -top + rc]), rc, math.pi, 1.5 * math.pi)
        # stem: half super-ellipse below the bar (left side down, bottom, right side up)
        for q in np.linspace(math.pi, 2 * math.pi, 15):
            c_, s_ = math.cos(q), math.sin(q)
            pts.append(np.array([ws * np.sign(c_) * abs(c_) ** 0.8, -top + hs * np.sign(s_) * abs(s_) ** 0.8]))
        pts += arc(np.array([wb - rc, -top + rc]), rc, 1.5 * math.pi, 2 * math.pi)
        pts += arc(np.array([wb - rc, top - rc]), rc, 0.0, math.pi / 2)
        P = np.array(pts)
        keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-9]
        P = P[keep]
    else:
        raise ValueError(f"unknown outline kind {k}")
    return P + off


def _perimeter(P):
    return float(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum())


def _resample(P, h):
    """closed polyline -> points with spacing <= h (original corners kept)."""
    out = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        m = max(1, int(math.ceil(np.linalg.norm(b - a) / h)))
        out += [a + (b - a) * j / m for j in range(m)]
    return np.array(out)


def _inside(poly, pts):
    x, y = pts[:, 0], pts[:, 1]
    ins = np.zeros(len(pts), bool)
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        c = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / ((y1 - y0) + 1e-30) + x0)
        ins ^= c
    return ins


def _seg_dist(polys, pts):
    d = np.full(len(pts), np.inf)
    for P in polys:
        A, B = P, np.roll(P, -1, 0)
        for a, b in zip(A, B):
            ab = b - a
            t = np.clip(((pts - a) @ ab) / max(ab @ ab, 1e-30), 0, 1)
            d = np.minimum(d, np.linalg.norm(pts - (a + t[:, None] * ab), axis=1))
    return d


def _ray_radius(P, c, th):
    """distance from c to the outline P along direction th (P star-shaped about c)."""
    d = np.array([math.cos(th), math.sin(th)])
    best = 0.0
    for a, b in zip(P, np.roll(P, -1, 0)):
        M = np.array([d, a - b]).T
        if abs(np.linalg.det(M)) < 1e-18:
            continue
        t, s_ = np.linalg.solve(M, a - c)
        if t > 0 and -1e-9 <= s_ <= 1 + 1e-9:
            best = max(best, t)
    return best


def outline_patch(f, centre_xz, style, lift, h, yaw_deg=0.0, side_sign=1):
    """Generic eye of ANY silhouette (metadata outlines), conformed to f like eye_patch (Phase 4 · T02).

    style (metres): regions [{"layer", "shape" (shape_poly spec), "centre" (feature centre, eye-local)}]; region 0 is the
    base silhouette (one tone: the eye; two tones: the sclera), regions 1.. are dark features inside it. Planar mesh:
    constrained Delaunay triangulation (mathutils) of the resampled outlines + an interior hex grid of spacing h ->
    every boundary is an edge chain, features share their rim vertices with the base (no overlap, no depth fighting).
    Closed states about the closed axis (eye-local v = closed_axis_v):
      one tone : blink = vertical squash to the closed height (keeps the silhouette's length: winged -> line with its
                 flick, tee -> the bar becomes the line); zero = zero height;
      two tones: feature vertex (rho, theta about its feature centre, rho normalised by the feature outline) -> the
                 closed ellipse (rho, theta) -> a dark line; secondary features spread to a shorter line slightly behind;
                 base (sclera) vertices -> INSIDE the line and BEHIND it (closed_depth): hidden by the dark line.
    Returns dict(verts, faces, layer, blink, zero, centre_lifted, frame, centre_surface, behind)."""
    import mathutils.geometry as mg
    cx, cz = centre_xz
    regs = style["regions"]
    polys = [shape_poly(r["shape"], n=int(r.get("n", 96)), side_sign=side_sign if r.get("mirror", False) else 1) for r in regs]
    # T02: boundary vertex count from the metadata ('n' per region, chosen for source / runtime by the caller);
    # without 'n', resample at 0.6 h (source default)
    # (straight edges of a shape — tee bar — carry no points of their own: resample at perimeter / n, corners kept)
    samp = [_resample(P, _perimeter(P) / int(r["n"])) if "n" in r else _resample(P, h * 0.6) for r, P in zip(regs, polys)]
    base = polys[0]
    lo, hi = base.min(0), base.max(0)
    grid = []
    dy = h * math.sqrt(3) / 2
    for j, y in enumerate(np.arange(lo[1], hi[1] + dy, dy)):
        for x in np.arange(lo[0] + (h / 2 if j % 2 else 0.0), hi[0] + h, h):
            grid.append((x, y))
    grid = np.array(grid)
    grid = grid[_inside(base, grid)]
    grid = grid[_seg_dist(samp, grid) > 0.45 * h]
    rim_w = float(style.get("rim_width", 0.0)) if style.get("two_tone", len(regs) > 1) else 0.0
    if rim_w > 0:   # T02: sclera boundary band = base outline minus its inward offset (layer style['rim_layer'])
        B = samp[0]
        tng = np.roll(B, -1, 0) - np.roll(B, 1, 0)
        nrm = np.stack([tng[:, 1], -tng[:, 0]], 1)
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-30
        if not _inside(base, B - nrm * rim_w)[::max(1, len(B) // 16)].all():
            nrm = -nrm
        samp = samp + [B - nrm * rim_w]
        grid = grid[_seg_dist([samp[-1]], grid) > 0.45 * h]
    coords, faces_in, n0 = [], [], 0
    for S in samp:
        coords += [tuple(p) for p in S]
        faces_in.append(list(range(n0, n0 + len(S))))
        n0 += len(S)
    coords += [tuple(p) for p in grid]
    vo, _e, fo, _ov, _oe, of = mg.delaunay_2d_cdt(coords, [], faces_in, 1, h * 1e-3, True)
    UV = np.array([[v[0], v[1]] for v in vo])
    tris, layer = [], []
    nreg = len(regs)
    for fc, orig in zip(fo, of):
        if len(fc) != 3:
            continue
        tris.append(list(fc))
        inner = [i for i in orig if 1 <= i < nreg]
        if inner:
            layer.append(regs[max(inner)]["layer"])
        elif rim_w > 0 and nreg not in orig:
            layer.append(style.get("rim_layer", 2))
        else:
            layer.append(regs[0]["layer"])
    two = style.get("two_tone", len(regs) > 1)
    twins = np.zeros((0, 2), int)
    if two and float(style.get("closed_depth", 0.0)) > 0:
        # T02: light (base / rim) faces get their OWN copies of the vertices they share with dark features (split
        # edge; coincident while open) -> in the closed state no light face ramps up to the dark line
        fl = [i for i, (fc, lay) in enumerate(zip(tris, layer)) if lay != regs[0]["layer"] and lay != style.get("rim_layer", 2)]
        dark_v = set(v for i in fl for v in tris[i])
        cp = {}
        for i, (fc, lay) in enumerate(zip(tris, layer)):
            if i in set(fl):
                continue
            for j, v in enumerate(fc):
                if v in dark_v:
                    if v not in cp:
                        cp[v] = len(UV) + len(cp)
                    tris[i][j] = cp[v]
        if cp:
            orig = np.array(sorted(cp, key=cp.get))
            UV = np.vstack([UV, UV[orig]])
            twins = np.stack([np.array([cp[o] for o in orig]), orig], 1)
    V = front_surface(f, UV + np.array([cx, cz]), lift, yaw_deg)
    faces = orient(V, tris, f)
    W = hi[0] - lo[0]
    Hh = hi[1] - lo[1]
    z0 = float(style.get("closed_axis_v", 0.0))
    cw = style.get("closed_width", W) / 2
    ch = style.get("closed_height", Hh * style.get("blink_scale", 0.07)) / 2
    dep = float(style.get("closed_depth", 0.0))
    behind = np.zeros(len(UV), bool)
    if not two:
        bs = (2 * ch) / max(Hh, 1e-9)
        cl = np.stack([UV[:, 0], z0 + (UV[:, 1] - z0) * bs], 1)
        zr = np.stack([UV[:, 0], np.full(len(UV), z0)], 1)
    else:
        # which feature owns each vertex (rim vertices belong to the feature: they stay in front)
        owner = np.full(len(UV), -1)
        for fc, lay, orig in zip(tris, layer, [o for fc_, o in zip(fo, of) if len(fc_) == 3]):
            inner = [i for i in orig if 1 <= i < nreg]
            if inner:
                owner[fc] = max(inner)
        twin_of = {int(c): int(o) for c, o in twins}
        cl = np.zeros_like(UV)
        zr = np.zeros_like(UV)
        for i, (u, v) in enumerate(UV):
            k = owner[twin_of[i]] if i in twin_of else owner[i]
            if k >= 1:
                c = np.asarray(regs[k].get("centre", polys[k].mean(0)), float)
                d = np.array([u, v]) - c
                rho = float(np.linalg.norm(d))
                th = math.atan2(d[1], d[0]) if rho > 1e-12 else 0.0
                rr = _ray_radius(polys[k], c, th) if rho > 1e-12 else 1.0
                q = min(1.0, rho / max(rr, 1e-12)) * (1.0 if k == 1 else SECONDARY_SPREAD)
                ux_, uz_ = _sexp(th, float(style.get("closed_exp", 2.0)))
                cl[i] = (cw * q * ux_, z0 + ch * q * uz_)
                zr[i] = (cw * q * ux_, z0)
                behind[i] = (k > 1 or i in twin_of) and dep > 0
            else:
                cl[i] = zr[i] = (np.clip(u / (W / 2), -1, 1) * cw * SCLERA_INSIDE, z0)
                behind[i] = dep > 0
    off = np.array([cx, cz])
    blink = front_surface(f, cl + off, lift, yaw_deg)
    zero = front_surface(f, zr + off, lift, yaw_deg)
    if behind.any():
        dpt = np.where(behind, dep, 0.0)
        for depth in sorted(set(dpt[behind].round(9))):
            m = behind & (np.abs(dpt - depth) < 1e-12)
            blink[m] = front_surface(f, cl[m] + off, lift - depth, yaw_deg)
            zero[m] = front_surface(f, zr[m] + off, lift - depth, yaw_deg)
    centre = front_surface(f, [(cx, cz)], lift, yaw_deg)[0]
    t_u, t_v, n = local_frame(f, centre)
    return {"verts": V, "faces": faces, "layer": layer, "blink": blink, "zero": zero, "centre_lifted": centre,
            "frame": (t_u, t_v, n), "centre_surface": project_offset(f, centre[None], 0.0)[0], "behind": behind,
            "uv": UV, "twins": twins}


SECONDARY_SPREAD = 0.5   # T02: secondary dark features (starry sparkle) close to half the line, behind the main one
