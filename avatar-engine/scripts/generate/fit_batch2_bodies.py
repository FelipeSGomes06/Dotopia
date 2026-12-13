"""Phase 3 · T03 — front silhouettes of the Batch II bodies (body_frog, body_heart, body_butterfly), fitted to the
ORIGINAL UI icons (ref_02) measured by scripts/validate/analyze_body_shapes.py --batch 2
(docs/specifications/data/body_batch2_analysis.json).

Why primitives and not the raw Fourier contour: a truncated Fourier series of a contour with concave notches rings
(T02 lesson: 60 curvature extrema on the triangle -> visible ripples under zebra / raking light). Each body is a SMALL
set of smooth primitives joined by a log-sum-exp smooth union (C-infinity: no curvature jump where parts meet), fitted
by soft-IoU to the measured contour. Units: half-width of the icon (centroid origin, x right, y up).

  heart     : two "uneven capsules" (lobe circle -> tip circle, one per side) joined by the smooth union
              -> rounded lobes, a soft central notch (the union's fillet), straight sides, a round lower tip
  butterfly : four lobe circles (upper pair, lower pair; mirror-symmetric) joined by the smooth union
              -> the measured 4 lobes in X, the four notches = fillets between neighbouring lobes
  frog      : squat superellipse (main body) + two circular top protrusions, smooth union (2D slice of the 3D
              sdf_body: superellipsoid + two spheres)

Heart and butterfly are star-shaped about their centroid (checked) -> stored as a radial table (`kind: radial_table`,
same evaluator as the T02 triangle) and meshed by the radial_body star field. The frog keeps its primitives
(`kind: blob_union`, sdf_body family): the protrusions need their own 3D volume.

  "C:/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/5.2/python/bin/python.exe" scripts/generate/fit_batch2_bodies.py
Writes source/bodies/body_<key>.params.json (+ fit record) and docs/specifications/data/body_batch2_fit.json.
Deterministic (fixed starts, Nelder-Mead)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
AN = json.loads((ROOT / "docs/specifications/data/body_batch2_analysis.json").read_text(encoding="utf-8"))
OUT = ROOT / "docs/specifications/data/body_batch2_fit.json"
G = np.linspace(-1.35, 1.35, 271)
X, Y = np.meshgrid(G, G[::-1])
EPS = 0.012


def target_contour(key, n=1440):
    icon = AN["bodies"][f"body_{key}"][0]
    c = np.array(icon["fourier_r_over_halfwidth"]["c_k_re_im"])
    ck = c[:, 0] + 1j * c[:, 1]
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = np.real(sum(ck[k] * np.exp(1j * k * th) for k in range(len(ck))))
    # mirror symmetry about the vertical axis (icons are symmetric up to pixel noise: mirror IoU 0.98-0.997)
    r_m = np.interp((math.pi - th) % (2 * math.pi), th, r, period=2 * math.pi)
    r = 0.5 * (r + r_m)
    return th, r, icon


def inside_polar(th, r):
    a = np.arctan2(Y, X) % (2 * math.pi)
    rr = np.hypot(X, Y)
    return rr <= np.interp(a, th, r, period=2 * math.pi)


def lse_min(ds, k):
    D = np.stack(ds, 0)
    m = D.min(0)
    return m - k * np.log(np.exp(-(D - m) / k).sum(0))


def circle(x, y, cx, cy, r):
    return np.hypot(x - cx, y - cy) - r


def uneven_capsule(x, y, ax, ay, ra, bx, by, rb):
    """Exact 2D distance to the convex hull of two circles (Quilez sdUncappedCone 2D, general orientation)."""
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    px, py = x - ax, y - ay
    u = px * ux + py * uy           # along the axis
    v = np.abs(-px * uy + py * ux)   # across
    b = (ra - rb) / L
    a = math.sqrt(max(1 - b * b, 1e-9))
    k = -b * v + a * u
    return np.where(k < 0, np.hypot(v, u) - ra, np.where(k > a * L, np.hypot(v, u - L) - rb, a * v + b * u - ra))


def ellipse(x, y, cx, cy, rx, ry):
    """Quilez's ellipse distance bound (exact on circles)."""
    qx, qy = (x - cx) / rx, (y - cy) / ry
    k0 = np.hypot(qx, qy)
    k1 = np.hypot(qx / rx, qy / ry)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def superellipse(x, y, a, b, n, yc):
    rho = ((np.abs(x) / a) ** n + (np.abs(y - yc) / b) ** n) ** (1.0 / n)
    return (rho - 1.0) * min(a, b)


MODELS = {
    "heart": {
        "names": ["lobe_x", "lobe_y", "lobe_r", "tip_y", "tip_r", "k"],
        "x0": [0.45, 0.25, 0.52, -0.62, 0.20, 0.06],
        "f": lambda p, x, y: lse_min([uneven_capsule(x, y, p[0], p[1], p[2], 0.0, p[3], p[4]),
                                      uneven_capsule(x, y, -p[0], p[1], p[2], 0.0, p[3], p[4])], p[5]),
    },
    "butterfly": {
        "names": ["up_x", "up_y", "up_rx", "up_ry", "lo_x", "lo_y", "lo_rx", "lo_ry", "k"],
        "x0": [0.47, 0.32, 0.465, 0.465, 0.535, -0.29, 0.466, 0.466, 0.06],
        "f": lambda p, x, y: lse_min([ellipse(x, y, p[0], p[1], p[2], p[3]), ellipse(x, y, -p[0], p[1], p[2], p[3]),
                                      ellipse(x, y, p[4], p[5], p[6], p[7]), ellipse(x, y, -p[4], p[5], p[6], p[7])], p[8]),
    },
    "frog": {
        "names": ["body_a", "body_b", "body_n", "body_yc", "bump_x", "bump_y", "bump_r", "k"],
        "x0": [1.0, 0.72, 2.4, -0.05, 0.44, 0.60, 0.29, 0.05],
        "f": lambda p, x, y: lse_min([superellipse(x, y, p[0], p[1], p[2], p[3]),
                                      circle(x, y, p[4], p[5], p[6]), circle(x, y, -p[4], p[5], p[6])], p[7]),
    },
}
BOUNDS = {"k": (0.01, 0.25), "body_n": (2.0, 4.0)}
# minimum fillet of the smooth union (LSE k, half-width units): the T03 brief asks for soft transitions / no seams; the
# unconstrained fit drives k to the sharp icon junctions (heart 0.010, frog 0.020 -> creases in 3D). Fit record keeps
# the unconstrained loss for comparison.
K_MIN = {"heart": 0.11, "frog": 0.045, "butterfly": 0.01}
# T03 heart: iteration 2 = k 0.05 -> 0.08 + smoothing 2 -> 3 deg (source excess 18 -> 4.1 deg, still > 3); iteration 3 = k 0.11 + 4 deg. With 0.05 the notch apex turned ~33 deg per
# source edge and failed the raw dihedral criterion of geo.surface_continuity (4.8 deg > 3 deg source, 8.4 > 8 runtime);
# the brief asks for a soft notch.


def soft_iou(fd, tgt):
    occ = 1.0 / (1.0 + np.exp(np.clip(fd / EPS, -50, 50)))
    inter = (occ * tgt).sum()
    return inter / (occ.sum() + tgt.sum() - inter)


def nelder_mead(fun, x0, step=0.04, iters=1400, tol=1e-9):
    n = len(x0)
    S = [np.array(x0, float)] + [np.array(x0, float) + step * np.eye(n)[i] for i in range(n)]
    F = [fun(s) for s in S]
    for _ in range(iters):
        o = np.argsort(F)
        S, F = [S[i] for i in o], [F[i] for i in o]
        if abs(F[-1] - F[0]) < tol:
            break
        c = np.mean(S[:-1], 0)
        xr = c + (c - S[-1])
        fr = fun(xr)
        if fr < F[0]:
            xe = c + 2 * (c - S[-1])
            fe = fun(xe)
            S[-1], F[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < F[-2]:
            S[-1], F[-1] = xr, fr
        else:
            xc = c + 0.5 * (S[-1] - c)
            fc = fun(xc)
            if fc < F[-1]:
                S[-1], F[-1] = xc, fc
            else:
                S = [S[0]] + [S[0] + 0.5 * (s - S[0]) for s in S[1:]]
                F = [F[0]] + [fun(s) for s in S[1:]]
    i = int(np.argmin(F))
    return S[i], F[i]


def model_contour(key, p, n=1440, cx=0.0, cy=0.0):
    """Polar boundary of the fitted model about (cx, cy): first sign change along each ray + star check."""
    f = MODELS[key]["f"]
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    s = np.linspace(0.0, 1.6, 3201)
    r = np.zeros(n)
    non_star = 0.0
    for i, t in enumerate(th):
        x, y = cx + s * math.cos(t), cy + s * math.sin(t)
        d = f(p, x, y)
        out = np.nonzero(d > 0)[0]
        j = out[0]
        r[i] = s[j - 1] + (s[j] - s[j - 1]) * (-d[j - 1]) / (d[j] - d[j - 1])
        ins_after = np.nonzero(d[j:] <= 0)[0]
        if len(ins_after):
            non_star = max(non_star, float(s[j + ins_after[-1]] - s[j]))
    return th, r, non_star


def centroid(key, p):
    d = MODELS[key]["f"](p, X, Y)
    m = d <= 0
    return float(X[m].mean()), float(Y[m].mean())


def curvature_stats(th, r):
    x, y = r * np.cos(th), r * np.sin(th)
    h = th[1] - th[0]
    dx, dy = (np.roll(x, -1) - np.roll(x, 1)) / (2 * h), (np.roll(y, -1) - np.roll(y, 1)) / (2 * h)
    ddx, ddy = (np.roll(x, -1) - 2 * x + np.roll(x, 1)) / h ** 2, (np.roll(y, -1) - 2 * y + np.roll(y, 1)) / h ** 2
    k = (dx * ddy - dy * ddx) / (dx * dx + dy * dy) ** 1.5
    dk = np.roll(k, -1) - k
    ext = int(((dk * np.roll(dk, 1)) < 0).sum())
    return {"curvature_min": round(float(k.min()), 4), "curvature_max": round(float(k.max()), 4),
            "curvature_extrema": ext}


def periodic_gauss(r, sigma_deg):
    n = len(r)
    if sigma_deg <= 0:
        return r
    s = sigma_deg / 360 * n
    k = np.arange(-int(4 * s) - 1, int(4 * s) + 2)
    w = np.exp(-0.5 * (k / s) ** 2)
    w /= w.sum()
    return sum(wi * np.roll(r, -ki) for ki, wi in zip(k, w))


def fit(key):
    th, rt, icon = target_contour(key)
    tgt = inside_polar(th, rt).astype(float)
    M = MODELS[key]
    names = M["names"]

    def fun(p):
        for nm, v in zip(names, p):
            lo, hi = BOUNDS.get(nm, (-2.0, 3.0))
            if nm == "k":
                lo = K_MIN[key]
            if not lo <= v <= hi:
                return 10.0
        if key == "heart" and (p[2] <= p[4] or p[4] <= 0.02):
            return 10.0
        return 1.0 - soft_iou(M["f"](p, X, Y), tgt)

    best = None
    x0 = np.array(M["x0"], float)
    if "k" in names:
        x0[names.index("k")] = max(x0[names.index("k")], K_MIN[key] * 1.2)
    for jit in (0.0, 0.03, -0.03):
        p, v = nelder_mead(fun, x0 * (1 + jit))
        p, v = nelder_mead(fun, p, step=0.01)
        if best is None or v < best[1]:
            best = (p, v)
    p, v = best
    cx, cy = centroid(key, p)
    th_m, r_m, non_star = model_contour(key, p, cx=cx, cy=cy)
    hard = (M["f"](p, X, Y) <= 0)
    iou_hard = float((hard & (tgt > 0.5)).sum() / ((hard | (tgt > 0.5)).sum()))
    # radial deviation model vs measured contour, both about their own centroid (target centroid = origin)
    r_t_about = np.interp(th_m, th, rt, period=2 * math.pi)
    rec = {"params": {nm: round(float(x), 6) for nm, x in zip(names, p)}, "soft_iou_loss": round(float(v), 6),
           "iou_vs_icon_contour": round(iou_hard, 5), "model_centroid_hw": [round(cx, 5), round(cy, 5)],
           "non_star_shaped_hw": round(non_star, 5),
           "radial_dev_hw": {"rms": round(float(np.sqrt(np.mean((r_m - r_t_about) ** 2))), 5),
                             "max": round(float(np.abs(r_m - r_t_about).max()), 5)},
           "curvature_model": curvature_stats(th_m, r_m), "curvature_icon_fourier": curvature_stats(th, rt),
           "width_rel_sphere_icon": icon["width_rel_sphere_icon"], "height_rel_sphere_icon": icon["height_rel_sphere_icon"],
           "aspect_icon": icon["aspect_w_over_h"]}
    w_m = r_m * np.abs(np.cos(th_m))
    rec["aspect_model"] = round(float((r_m * np.cos(th_m)).max() - (r_m * np.cos(th_m)).min())
                                / float((r_m * np.sin(th_m)).max() - (r_m * np.sin(th_m)).min()), 4)
    del w_m
    return p, rec, (th_m, r_m), (cx, cy)


def main():
    out = {"_doc": "Ajuste das silhuetas do Batch II (Fase 3 · T03). Unidades = meia-largura do ícone; origem = centróide."}
    if "--only" in sys.argv and OUT.exists():         # T03: refit one body, keep the other records
        out = json.loads(OUT.read_text(encoding="utf-8"))
    keys = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else ("heart", "butterfly", "frog")
    for key in keys:
        p, rec, (th_m, r_m), (cx, cy) = fit(key)
        hw = rec["width_rel_sphere_icon"] * 0.5          # metres (sphere icon diameter = 1 m)
        out[key] = rec
        pp = ROOT / f"source/bodies/body_{key}.params.json"
        old = json.loads(pp.read_text(encoding="utf-8")) if pp.exists() else {}
        if key in ("heart", "butterfly"):
            r_s = periodic_gauss(r_m, {"heart": 4.0, "butterfly": 0.75}[key])   # heart: capsule sides are G1 (circle->line)
            rec["curvature_table"] = curvature_stats(th_m, r_s)
            P = {"family": "radial_body", "kind": "radial_table", "scale_m": round(hw, 5),
                 "r0": round(float(r_s.mean()), 6), "radius_table_theta": [round(float(v), 6) for v in r_s],
                 "half_depth_m": old.get("half_depth_m", 0.34 if key == "heart" else 0.33),
                 "fade": old.get("fade", [0.0, 1.0]),
                 "primitives_2d": {"model": key, "params_hw": rec["params"], "centroid_shift_hw": [cx, cy]},
                 "_doc": ("silhueta = primitivas suaves (união log-sum-exp, C∞) ajustadas ao ícone ref_02 (scripts/generate/"
                          "fit_batch2_bodies.py); tabela radial de 1440 amostras em torno do centróide (suavização gaussiana "
                          "periódica: coração 4° (iteração 3; era 2°), borboleta 0,75°); profundidade = interpretação (sem vista lateral na referência)")}
        else:
            P = {"family": "sdf_body", "kind": "blob_union", "scale_m": round(hw, 5),
                 "params_hw": rec["params"], "centroid_shift_hw": [cx, cy],
                 "body_half_depth_m": old.get("body_half_depth_m", 0.40),
                 "bump_depth_scale": old.get("bump_depth_scale", 1.0),
                 "bump_forward_m": old.get("bump_forward_m", 0.03),
                 "_doc": ("sdf_body: superelipsóide (corpo) + 2 esferas (protuberâncias superiores) com união log-sum-exp; "
                          "silhueta frontal ajustada ao ícone ref_02; profundidades e avanço das protuberâncias = interpretação")}
        for k2 in ("mesh", "_doc_iterations"):
            if k2 in old:
                P[k2] = old[k2]
        pp.write_text(json.dumps(P, indent=2, ensure_ascii=False), encoding="utf-8")
        print("FIT", key, json.dumps({k: v for k, v in rec.items()}))
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


main()
