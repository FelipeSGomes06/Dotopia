"""Phase 3 · T04 — fit the Batch III silhouettes (body_rosette, body_rounded_polygon, body_rounded_diamond) to the
measured ref_02 UI icons (docs/specifications/data/body_batch3_analysis.json) and write radial_table params.

Constructions (all smooth by design, no truncated Fourier series -> no ripple / crease):
  * rounded_polygon : convex polygon (free side normals + offsets, irregular as measured) (+) disc rc  (Minkowski sum:
                      convex, G1 at the corner tangent points; periodic Gaussian smoothing of the radial table
                      removes the curvature step) -> 6 sides fitted, no symmetry imposed (the icon is a rotated,
                      irregular hexagon, ~point-symmetric)
  * rounded_diamond : square at 45 deg (side normals fixed at the measured 45/135/225/315 deg) (+) disc rc, mirror
                      symmetric about the vertical (upper / lower offsets free, vertical offset free)
  * rosette         : soft union (log-sum-exp, C-infinity) of a core disc and 12 equal lobe discs on a ring, one lobe
                      at the top (measured peaks every 30.0 deg incl. 0/90/180/270) -> 12-fold + mirror symmetric,
                      rounded valleys whose softness t is fitted
Radial table: 1440 samples of r(theta)/halfwidth about the icon centroid (theta from +x toward +z, front view).
3D (dotopia.bodies.star_field): ellipsoidal depth profile per direction, half_depth_m and fade = interpretation
(no side view exists in the references).

  "<blender>/5.2/python/bin/python.exe" scripts/generate/fit_batch3_bodies.py [key ...]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "docs/specifications/data/body_batch3_analysis.json"
N = 1440
TH = np.linspace(0, 2 * math.pi, N, endpoint=False)


def target(icon):
    c = np.array(icon["fourier_r_over_halfwidth"]["c_k_re_im"])
    ck = c[:, 0] + 1j * c[:, 1]
    k = np.arange(len(ck))
    return np.real((ck[None, :] * np.exp(1j * k[None, :] * TH[:, None])).sum(1))


def nelder_mead(f, x0, step, iters=3000, tol=1e-10):
    n = len(x0)
    S = [np.array(x0, float)] + [np.array(x0, float) + np.eye(n)[i] * step[i] for i in range(n)]
    F = [f(s) for s in S]
    for _ in range(iters):
        o = np.argsort(F)
        S, F = [S[i] for i in o], [F[i] for i in o]
        if abs(F[-1] - F[0]) < tol:
            break
        c = np.mean(S[:-1], 0)
        xr = c + (c - S[-1]); fr = f(xr)
        if fr < F[0]:
            xe = c + 2 * (c - S[-1]); fe = f(xe)
            S[-1], F[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < F[-2]:
            S[-1], F[-1] = xr, fr
        else:
            xc = c + 0.5 * (S[-1] - c); fc = f(xc)
            if fc < F[-1]:
                S[-1], F[-1] = xc, fc
            else:
                S = [S[0]] + [S[0] + 0.5 * (s - S[0]) for s in S[1:]]
                F = [F[0]] + [f(s) for s in S[1:]]
    i = int(np.argmin(F))
    return S[i], F[i]


def ray_bisect(inside_fn, rmax=2.0, it=48):
    lo, hi = np.zeros(N), np.full(N, rmax)
    d = np.stack([np.cos(TH), np.sin(TH)], 1)
    for _ in range(it):
        m = 0.5 * (lo + hi)
        ins = inside_fn(d * m[:, None])
        lo, hi = np.where(ins, m, lo), np.where(ins, hi, m)
    return 0.5 * (lo + hi)


# ------------------------------------------------------------------ rounded convex polygon (Minkowski sum)

def poly_vertices(normals_deg, h):
    a = np.radians(np.asarray(normals_deg, float))
    o = np.argsort(a % (2 * math.pi))
    a, h = a[o] % (2 * math.pi), np.asarray(h, float)[o]
    n = np.stack([np.cos(a), np.sin(a)], 1)
    V = []
    for i in range(len(a)):
        j = (i + 1) % len(a)
        A = np.array([n[i], n[j]])
        V.append(np.linalg.solve(A, [h[i], h[j]]))
    return np.array(V), n, h


def dist_convex(P, V, n, h):
    out = (P @ n.T - h[None, :]).max(1) > 0
    d = np.full(len(P), np.inf)
    for i in range(len(V)):
        a, b = V[i], V[(i + 1) % len(V)]
        ab = b - a
        t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
    return np.where(out, d, 0.0)


def rounded_polygon_r(normals_deg, h_outer, rc, off):
    V, n, h = poly_vertices(normals_deg, np.asarray(h_outer) - rc)
    if np.any(np.isnan(V)) or (h <= 0).any():
        return None
    # convexity of the inner polygon: every vertex inside every half-plane
    if ((V @ n.T - h[None, :]) > 1e-9).any():
        return None
    o = np.asarray(off, float)
    return ray_bisect(lambda P: dist_convex(P + o, V, n, h) <= rc)


# ------------------------------------------------------------------------------ rosette (soft union)

def rosette_r(R0, Rc, rl, t, lobes=12, phase_deg=90.0):
    ang = np.radians(phase_deg) + np.arange(lobes) * 2 * math.pi / lobes
    C = np.stack([Rc * np.cos(ang), Rc * np.sin(ang)], 1)

    def inside(P):
        ds = [np.linalg.norm(P, axis=1) - R0] + [np.linalg.norm(P - c, axis=1) - rl for c in C]
        D = np.array(ds)
        m = D.min(0)
        return (m - t * np.log(np.exp(-(D - m) / t).sum(0))) <= 0
    return ray_bisect(inside)


# --------------------------------------------------------------------------------------- utilities

def smooth_periodic(r, sigma_deg):
    if sigma_deg <= 0:
        return r
    s = sigma_deg / 360 * N
    k = np.arange(-int(4 * s) - 1, int(4 * s) + 2)
    w = np.exp(-0.5 * (k / s) ** 2)
    w /= w.sum()
    return np.array([np.dot(w, r[(i + k) % N]) for i in range(N)])


def curvature(r):
    x, y = r * np.cos(TH), r * np.sin(TH)
    dx, dy = np.gradient(np.r_[x[-2:], x, x[:2]])[2:-2], np.gradient(np.r_[y[-2:], y, y[:2]])[2:-2]
    ddx, ddy = np.gradient(np.r_[dx[-2:], dx, dx[:2]])[2:-2], np.gradient(np.r_[dy[-2:], dy, dy[:2]])[2:-2]
    k = (dx * ddy - dy * ddx) / np.maximum((dx * dx + dy * dy) ** 1.5, 1e-12)
    ext = int(((np.diff(np.sign(np.diff(np.r_[k, k[0]]))) != 0)).sum())
    return k, ext


def centroid_shift(r):
    """Area centroid of the polar curve (table must be about the centroid)."""
    A = 0.5 * np.sum(r * r) * (2 * math.pi / N)
    cx = np.sum(r ** 3 * np.cos(TH)) * (2 * math.pi / N) / 3 / A
    cy = np.sum(r ** 3 * np.sin(TH)) * (2 * math.pi / N) / 3 / A
    return cx, cy


def recentre(r):
    """Re-sample the curve about its own area centroid."""
    cx, cy = centroid_shift(r)
    P = np.stack([r * np.cos(TH) - cx, r * np.sin(TH) - cy], 1)
    ang = np.arctan2(P[:, 1], P[:, 0]) % (2 * math.pi)
    rr = np.linalg.norm(P, axis=1)
    o = np.argsort(ang)
    a2, r2 = ang[o], rr[o]
    return np.interp(TH, np.r_[a2 - 2 * math.pi, a2, a2 + 2 * math.pi], np.r_[r2, r2, r2]), (cx, cy)


# ------------------------------------------------------------------------------------------- fits

def fit_polygon(icon):
    T = target(icon)
    cor = icon["polygon_corners"]
    n0 = [s["normal_dir_deg"] for s in cor["sides"]]
    # initial offsets: support of the target curve along each normal
    P = np.stack([T * np.cos(TH), T * np.sin(TH)], 1)
    h0 = [float((P @ [math.cos(math.radians(a)), math.sin(math.radians(a))]).max()) for a in n0]
    rc0 = float(np.mean([c["radius_rel_halfwidth"] for c in cor["corners"]]))
    k = len(n0)

    def unpack(x):
        return x[:k], x[k:2 * k], x[2 * k], x[2 * k + 1:2 * k + 3]

    def loss(x):
        nd, h, rc, off = unpack(x)
        if rc <= 0.05:
            return 1e3
        r = rounded_polygon_r(nd, h, rc, off)
        return 1e3 if r is None else float(np.mean((r - T) ** 2))
    x0 = np.r_[n0, h0, rc0, 0.0, 0.0]
    x, _ = nelder_mead(loss, x0, np.r_[[3.0] * k, [0.02] * k, 0.03, 0.01, 0.01], iters=4000)
    nd, h, rc, off = unpack(x)
    return {"construction": "convex polygon (+) disc (Minkowski sum)", "side_normals_deg": [round(float(v), 3) for v in nd],
            "side_offsets_rel_halfwidth": [round(float(v), 5) for v in h], "corner_radius_rel_halfwidth": round(float(rc), 5),
            "offset_rel_halfwidth": [round(float(v), 5) for v in off]}, rounded_polygon_r(nd, h, rc, off), T


def fit_diamond(icon):
    T0 = target(icon)
    T = 0.5 * (T0 + np.interp((math.pi - TH) % (2 * math.pi), np.r_[TH, 2 * math.pi], np.r_[T0, T0[0]]))  # mirror avg
    nd = [45.0, 135.0, 225.0, 315.0]

    def loss(x):
        hu, hl, rc, dz = x
        if rc <= 0.05:
            return 1e3
        r = rounded_polygon_r(nd, [hu, hu, hl, hl], rc, [0.0, dz])
        return 1e3 if r is None else float(np.mean((r - T) ** 2))
    P = np.stack([T * np.cos(TH), T * np.sin(TH)], 1)
    hu0 = float((P @ [math.sqrt(.5), math.sqrt(.5)]).max())
    hl0 = float((P @ [math.sqrt(.5), -math.sqrt(.5)]).max())
    rc0 = float(np.mean([c["radius_rel_halfwidth"] for c in icon["polygon_corners"]["corners"]]))
    x, _ = nelder_mead(loss, [hu0, hl0, rc0, 0.0], [0.02, 0.02, 0.03, 0.01])
    hu, hl, rc, dz = x
    return {"construction": "square at 45 deg (+) disc (Minkowski sum), mirror-symmetric about the vertical",
            "side_normals_deg": nd, "side_offsets_rel_halfwidth": [round(float(v), 5) for v in (hu, hu, hl, hl)],
            "corner_radius_rel_halfwidth": round(float(rc), 5), "offset_rel_halfwidth": [0.0, round(float(dz), 5)],
            "target": "icon profile averaged with its left/right mirror (left tip 1-2 px from the screenshot edge)"}, \
        rounded_polygon_r(nd, [hu, hu, hl, hl], rc, [0.0, dz]), T0


def fit_rosette(icon):
    T = target(icon)
    lob = icon["radial_lobes"]

    t_min = T_MIN

    def loss(x):
        R0, Rc, rl, t = x
        if min(R0, rl, t) <= 0.005 or Rc <= 0 or t < t_min:
            return 1e3
        return float(np.mean((rosette_r(R0, Rc, rl, t) - T) ** 2))
    pk, vl = lob["peak_r_mean_rel_halfwidth"], lob["valley_r_mean_rel_halfwidth"]
    x, _ = nelder_mead(loss, [vl - 0.02, pk - 0.14, 0.14, max(0.02, t_min + 0.005)], [0.02, 0.02, 0.02, 0.01], iters=1500)
    R0, Rc, rl, t = x
    return {"construction": "soft union (log-sum-exp) of a core disc + 12 lobe discs on a ring, lobe at the top",
            "lobes": 12, "lobe_phase_deg": 90.0, "core_radius_rel_halfwidth": round(float(R0), 5),
            "ring_radius_rel_halfwidth": round(float(Rc), 5), "lobe_radius_rel_halfwidth": round(float(rl), 5),
            "softness_rel_halfwidth": round(float(t), 5), "softness_floor_rel_halfwidth": t_min}, rosette_r(R0, Rc, rl, t), T


CFG = {
    "rounded_polygon": {"fit": fit_polygon, "sigma": 2.5, "half_depth_m": 0.37, "fade": [0.0, 1.0]},
    "rounded_diamond": {"fit": fit_diamond, "sigma": 2.5, "half_depth_m": 0.36, "fade": [0.0, 1.0]},
    "rosette": {"fit": fit_rosette, "sigma": 0.5, "half_depth_m": 0.40, "fade": [0.5, 1.0]},
}


T_MIN = float(sys.argv[sys.argv.index("--t-min") + 1]) if "--t-min" in sys.argv else 0.0
DRY = "--dry" in sys.argv


def main():
    a = json.loads(ANALYSIS.read_text(encoding="utf-8"))
    keys = [k for k in sys.argv[1:] if k in CFG] or list(CFG)
    for key in keys:
        cfg = CFG[key]
        icon = a["bodies"][f"body_{key}"][0]
        hw = icon["width_rel_sphere_icon"] * 0.5
        con, r_fit, T = cfg["fit"](icon)
        rms, mx = float(np.sqrt(np.mean((r_fit - T) ** 2))), float(np.abs(r_fit - T).max())
        r_s = smooth_periodic(r_fit, cfg["sigma"])
        r_c, shift = recentre(r_s)
        kap, ext = curvature(r_c)
        rms_s = float(np.sqrt(np.mean((smooth_periodic(r_fit, cfg["sigma"]) - T) ** 2)))
        pp = ROOT / f"source/bodies/body_{key}.params.json"
        old = json.loads(pp.read_text(encoding="utf-8")) if pp.exists() else {}
        P = {"family": "radial_body", "kind": "radial_table", "scale_m": round(hw, 5), "r0": round(float(r_c.mean()), 6),
             "radius_table_theta": [round(float(v), 6) for v in r_c], "half_depth_m": cfg["half_depth_m"],
             "fade": cfg["fade"],
             "smooth_construction": dict(con, smoothing_sigma_deg=cfg["sigma"],
                                         fit_rms_rel_halfwidth=round(rms, 5), fit_rms_m=round(rms * hw, 5),
                                         fit_max_dev_m=round(mx * hw, 5), smoothed_rms_m=round(rms_s * hw, 5),
                                         recentred_by_rel_halfwidth=[round(float(v), 5) for v in shift],
                                         curvature_extrema=ext, curvature_min=round(float(kap.min()), 4),
                                         curvature_max=round(float(kap.max()), 4)),
             "_doc": "Fase 3 · T04: silhueta = construção suave ajustada ao ícone ref_02 (scripts/generate/fit_batch3_bodies.py); "
                     "tabela radial de 1440 amostras em torno do centróide; profundidade (half_depth_m, fade) = interpretação "
                     "(sem vista lateral/superior/traseira na referência)",
             "mesh": old.get("mesh", {"source_cell_m": 0.01, "runtime_target_faces": 1900})}
        for k_, v_ in old.items():
            if k_.startswith("_doc_") or k_ in ("_iterations",):
                P[k_] = v_
        if not DRY:
            pp.write_text(json.dumps(P, indent=2, ensure_ascii=False), encoding="utf-8")
        print("FIT", key, json.dumps({k: v for k, v in P["smooth_construction"].items()}))


main()
