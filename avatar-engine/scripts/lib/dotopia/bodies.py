"""Body shape registry (Phase 3 · Batch I): analytic fields of the new catalog bodies. Pure numpy.

Every body is an implicit surface f(p) < 0 inside, body-local metres (origin = body centre = centroid of the
front silhouette; x = character's left, -y = front, z = up; Blender axes). `field(key)` returns a
distance-normalised field (f / |grad f|: metric near the surface, required by face lifts, cushion carving and
clearance); `raw(key)` the cheaper un-normalised one for meshing.

Families (ADR-0001 extended, T03):
  * sdf_body / swept   body_capsule — sphere-swept horizontal segment with a SMOOTH clamp (no curvature jump
                       where the caps meet the straight part), elliptical cross-section (depth != height)
  * radial_body / star body_rounded_triangle, body_flower — star-shaped bodies: the front silhouette is a
                       Fourier series r(theta) MEASURED on the original UI icon (docs/specifications/data/
                       body_batch1_analysis.json), only the harmonics allowed by the shape's symmetry
                       (triangle: 3k, mirror-symmetric about the vertical; flower: 6k with the measured phase).
                       3D: ellipsoidal depth profile (r / rho)^2 + (y / T)^2 = 1 per direction, with the
                       silhouette modulation faded toward the front centre (smootherstep of r / rho): the
                       silhouette is exact, the face is a smooth dome (no pole pinch, no crease).
  * T03 (Batch II, scripts/generate/fit_batch2_bodies.py — smooth primitives fitted to the ref_02 icons):
      radial_body / radial_table  body_heart, body_butterfly — star field above, silhouette = radial table of a
                       log-sum-exp union of 2D primitives (heart: two uneven capsules; butterfly: four lobe ellipses)
      sdf_body / blob_union       body_frog — 3D log-sum-exp union (C-infinity) of a superellipsoid body and two
                       spherical top protrusions; its y = 0 slice is the fitted 2D silhouette
  * T04 (Batch III, scripts/generate/fit_batch3_bodies.py — smooth constructions fitted to the ref_02 icons):
      radial_body / radial_table  body_rosette (soft union of a core disc + 12 lobe discs), body_rounded_polygon
                       (regular hexagon rotated 15 deg (+) disc), body_rounded_diamond (square at 45 deg (+) disc)
Parameters: source/bodies/body_<key>.params.json (derived once from the analysis by derive_params()).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from . import sdf

R = 0.5
ROOT = Path(__file__).resolve().parents[3]
ANALYSIS = ROOT / "docs/specifications/data/body_batch1_analysis.json"
PARAM_DIR = ROOT / "source/bodies"
BATCH1 = ("capsule", "rounded_triangle", "flower")
BATCH2 = ("frog", "heart", "butterfly")          # Phase 3 · T03
BATCH3 = ("rosette", "rounded_polygon", "rounded_diamond")   # Phase 3 · T04
NEW_BODIES = BATCH1 + BATCH2 + BATCH3


# ------------------------------------------------------------------------------------- parameters

def derive_params(key: str) -> dict:
    """Rules documented in docs/specifications/body-<key>-spec.md. Scale: sphere icon diameter = 1 m."""
    a = json.loads(ANALYSIS.read_text(encoding="utf-8"))
    icon = a["bodies"][f"body_{key}"][0]
    hw = icon["width_rel_sphere_icon"] * 0.5                     # half-width in metres
    if key == "capsule":
        cap = icon["end_cap_circle_right"]                      # in half-width units, centroid origin
        b = cap["r"] * hw                                        # cap radius = half-height
        return {"family": "sdf_body", "kind": "swept_capsule", "half_width_m": round(hw, 5),
                "half_height_m": round(icon["height_rel_sphere_icon"] * 0.5, 5), "cap_radius_m": round(b, 5),
                "half_depth_m": 0.335, "soft_clamp_m": 0.07, "belly": 0.03,
                "_doc": "half_depth, soft_clamp e belly = interpretação (sem vista lateral/superior na referência)"}
    c = np.array(icon["fourier_r_over_halfwidth"]["c_k_re_im"])
    ck = c[:, 0] + 1j * c[:, 1]
    if key == "rounded_triangle":
        # mirror symmetry about the vertical axis: cos(k (theta - 90deg)) terms only, k = 3m
        harm = [[k, round(float((ck[k] * np.exp(1j * k * math.pi / 2)).real), 6), 0.0] for k in range(3, 37, 3)]
        return {"family": "radial_body", "kind": "fourier_star", "scale_m": round(hw, 5), "r0": round(float(ck[0].real), 6),
                "harmonics_k_cos_sin_about_up": harm, "half_depth_m": 0.37, "fade": [0.0, 1.0],
                "_doc": "silhueta = Fourier do ícone (k múltiplo de 3, simétrica); profundidade = interpretação"}
    if key == "flower":
        rend = a["bodies"]["body_flower"][1]
        c2 = np.array(rend["fourier_r_over_halfwidth"]["c_k_re_im"])
        ck2 = c2[:, 0] + 1j * c2[:, 1]
        harm = []
        for k in range(6, 37, 6):  # 6-fold: amplitude from the icon, phase = circular mean of icon + gallery render
            ph = np.angle(ck[k] / abs(ck[k]) + ck2[k] / abs(ck2[k]))
            v = abs(ck[k]) * np.exp(1j * ph) * np.exp(1j * k * math.pi / 2)   # express about the up direction
            harm.append([k, round(float(v.real), 6), round(float(-v.imag), 6)])
        return {"family": "radial_body", "kind": "fourier_star", "scale_m": round(hw, 5), "r0": round(float(ck[0].real), 6),
                "harmonics_k_cos_sin_about_up": harm, "half_depth_m": 0.42, "fade": [0.5, 1.0],
                "_doc": "silhueta = Fourier do ícone (k múltiplo de 6, fase medida: lóbulos a 45°+60°n); profundidade = interpretação"}
    raise KeyError(key)


def load_params(key: str) -> dict:
    p = PARAM_DIR / f"body_{key}.params.json"
    if not p.exists():
        p.write_text(json.dumps(derive_params(key), indent=2, ensure_ascii=False), encoding="utf-8")
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------ fields

def _smootherstep(s):
    s = np.clip(s, 0.0, 1.0)
    return s * s * s * (s * (6 * s - 15) + 10)


def star_radius(P: dict, theta):
    """Front silhouette radius (metres) at front-plane angle theta (from +x toward +z).
    T02: P["radius_table_theta"] (uniform samples over theta in [0, 2pi)) -> periodic Catmull-Rom; else Fourier."""
    if "radius_table_theta" in P:
        tab = np.asarray(P["radius_table_theta"], float)
        n = len(tab)
        u = (np.asarray(theta, float) % (2 * math.pi)) / (2 * math.pi) * n
        i = np.floor(u).astype(int)
        s = u - i
        p0, p1, p2, p3 = (tab[(i + k) % n] for k in (-1, 0, 1, 2))
        r = 0.5 * (2 * p1 + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3)
        return r * P["scale_m"]
    phi = theta - math.pi / 2  # about the up direction
    r = np.full_like(theta, P["r0"], dtype=float)
    for k, a, b in P["harmonics_k_cos_sin_about_up"]:
        r = r + a * np.cos(k * phi) + b * np.sin(k * phi)
    return r * P["scale_m"]


def star_field(P: dict):
    T = P["half_depth_m"]
    rbar = P["r0"] * P["scale_m"]
    f0, f1 = P.get("fade", [0.0, 1.0])
    puff = P.get("depth_puff", 0.0)   # explored in T03 iter-02 (pumpkin look, rejected); 0 = off for every body

    def f(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        r = np.hypot(x, z)
        th = np.arctan2(z, x)
        rho = star_radius(P, th)
        w = _smootherstep((r / rho - f0) / (f1 - f0))
        rho_eff = rbar + (rho - rbar) * w
        T_eff = T * (rho_eff / rbar) ** puff if puff else T
        q = np.sqrt((r / rho_eff) ** 2 + (y / T_eff) ** 2)
        return (q - 1.0) * np.minimum(rho_eff, T)   # rough metric scale (normalised later)
    return f


def _ellipsoid(p, c, r):
    """Quilez's ellipsoid distance bound (exact on spheres)."""
    q = (p - c) / r
    k0 = np.linalg.norm(q, axis=1)
    k1 = np.linalg.norm(q / r, axis=1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def puff_field(P: dict):
    """EXPLORED in T03 iter-02 and REJECTED for the flower (reads as a cluster of spheres); no catalogue body uses it.
    Smooth union (log-sum-exp, radius k) of a central ellipsoid and N spherical-ish lobes on a
    ring in the front plane. Valleys become concave fillets rounded in every direction (cloud puffs), never seams;
    the front silhouette is fitted to the measured Fourier contour (fit RMS in params `_fit`)."""
    n = int(P["lobe_count"])
    c = np.array([P["core_radius_m"], P["core_half_depth_m"], P["core_radius_m"]])
    a = P["lobe_radius_m"]
    ra = np.array([a, a * P.get("lobe_depth_scale", 1.0), a])
    ph = np.radians(P["lobe_phase_deg"])
    cen = [np.array([P["lobe_offset_m"] * np.cos(ph + 2 * np.pi * i / n), 0.0,
                     P["lobe_offset_m"] * np.sin(ph + 2 * np.pi * i / n)]) for i in range(n)]
    k = P["smooth_k_m"]

    def f(p):
        D = np.stack([_ellipsoid(p, np.zeros(3), c)] + [_ellipsoid(p, q, ra) for q in cen], 1)
        m = D.min(1, keepdims=True)
        return (m[:, 0] - k * np.log(np.exp(-(D - m) / k).sum(1)))
    return f


def _lse(ds, k):
    D = np.stack(ds, 1)
    m = D.min(1, keepdims=True)
    return m[:, 0] - k * np.log(np.exp(-(D - m) / k).sum(1))


def blob_field(P: dict):
    """T03 body_frog: superellipsoid (front-plane superellipse a, b, n; elliptical depth) + two ellipsoidal top
    protrusions, smooth union by log-sum-exp (C-infinity, fillet ~ k). Origin = centroid of the front silhouette."""
    hw = P["scale_m"]
    q = P["params_hw"]
    sx, sz = (np.asarray(P.get("centroid_shift_hw", [0.0, 0.0])) * hw).tolist()
    a, b, n, zc = q["body_a"] * hw, q["body_b"] * hw, q["body_n"], q["body_yc"] * hw - sz
    c = P["body_half_depth_m"]
    bx, bz, br = q["bump_x"] * hw, q["bump_y"] * hw - sz, q["bump_r"] * hw
    rad = np.array([br, br * P.get("bump_depth_scale", 1.0), br])
    fwd = P.get("bump_forward_m", 0.0)
    k = q["k"] * hw
    s = min(a, b, c)

    def f(p):
        x, y, z = p[:, 0] + sx, p[:, 1], p[:, 2]
        rf = ((np.abs(x) / a) ** n + (np.abs(z - zc) / b) ** n) ** (1.0 / n)
        body = (np.sqrt(rf * rf + (y / c) ** 2) - 1.0) * s
        bumps = [_ellipsoid(np.stack([x, y, z], 1), np.array([sg * bx, -fwd, bz]), rad) for sg in (1.0, -1.0)]
        return _lse([body] + bumps, k)
    return f


def capsule_field(P: dict):
    b = P["cap_radius_m"]
    c0 = P["half_depth_m"]
    k = P["soft_clamp_m"]
    # g(u) = 0.5 (u + sqrt(u^2 + k^2)) reaches b at u = b - k^2 / (4 b): shift L to keep the measured half-width
    L = P["half_width_m"] - (b - k * k / (4 * b))
    belly = P.get("belly", 0.0)

    def f(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        u = np.abs(x) - L
        g = 0.5 * (u + np.sqrt(u * u + k * k))
        c = c0 * (1.0 + belly * (1.0 - _smootherstep(np.abs(x) / P["half_width_m"])))
        return np.sqrt(g * g + z * z + (y * b / c) ** 2) - b
    return f


def raw(key: str):
    P = load_params(key)
    if P["kind"] == "swept_capsule":
        return capsule_field(P)
    if P["kind"] == "puff_union":
        return puff_field(P)
    if P["kind"] == "blob_union":
        return blob_field(P)
    return star_field(P)


def normalised(f, eps=1e-4):
    def g(p):
        p = np.atleast_2d(np.asarray(p, float))
        v = f(p)
        gr = sdf.gradient(f, p, eps)
        return v / np.maximum(np.linalg.norm(gr, axis=1), 1e-9)
    return g


def field(key: str):
    return normalised(raw(key))


def bounds(key: str, margin=0.08):
    P = load_params(key)
    if P["kind"] == "swept_capsule":
        ext = np.array([P["half_width_m"], P["half_depth_m"] * (1 + P.get("belly", 0)), P["half_height_m"]])
    elif P["kind"] == "blob_union":
        hw, q = P["scale_m"], P["params_hw"]
        ext = np.array([max(q["body_a"], q["bump_x"] + q["bump_r"]) * hw + 0.02,
                        max(P["body_half_depth_m"], P.get("bump_forward_m", 0.0) + q["bump_r"] * hw) + 0.02,
                        max(abs(q["body_yc"]) + q["body_b"], q["bump_y"] + q["bump_r"]) * hw + 0.03])
    elif P["kind"] == "puff_union":
        e = max(P["core_radius_m"], P["lobe_offset_m"] + P["lobe_radius_m"])
        ext = np.array([e, max(P["core_half_depth_m"], P["lobe_radius_m"] * P.get("lobe_depth_scale", 1.0)), e])
    else:
        th = np.linspace(0, 2 * math.pi, 1441)
        rho = star_radius(P, th)
        ext = np.array([np.abs(rho * np.cos(th)).max(), P["half_depth_m"], np.abs(rho * np.sin(th)).max()])
    return -(ext + margin), ext + margin


def front_silhouette(key: str, n=720):
    """Analytic front silhouette polyline (x, z) — for source/runtime/reference comparisons."""
    P = load_params(key)
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    if P["kind"] in ("swept_capsule", "puff_union", "blob_union"):
        f = raw(key)
        out = []
        for t in th:
            d = np.array([math.cos(t), 0.0, math.sin(t)])
            s = np.linspace(0, 1.0, 2001)
            v = f(np.outer(s, d))
            i = int(np.argmax(v > 0))
            out.append(d[[0, 2]] * s[i])
        return np.array(out)
    rho = star_radius(P, th)
    return np.stack([rho * np.cos(th), rho * np.sin(th)], 1)
