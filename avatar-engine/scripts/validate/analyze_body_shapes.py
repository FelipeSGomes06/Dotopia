"""Measure the frontal silhouettes of body shapes in the ORIGINAL screenshots (Phase 3 · Batch I).

Sources (references/original, immutable):
  - ref_02 shape tab: flat 2D UI icons of every body (grey on a dark tile) -> outline only
  - ref_01 gallery: small 3D renders of presets (flower = white cloud preset, rounded triangle = yellow preset
    with glasses + bow tie) -> outline + eye placement (no capsule render exists in the references)

Method (deterministic):
  - soft foreground coverage alpha in [0,1] from the colour distance to the tile background (estimated on the crop
    border), with a body-colour classifier for the gallery renders (accessories / eyes are excluded and holes
    inside the body are filled)
  - width / height from the coverage profiles (sub-pixel), centroid and area from alpha
  - polar boundary r(theta) about the centroid (alpha = 0.5 crossing, bilinear sampling, 720 rays)
  - harmonics of r(theta)/mean (lobe count = dominant harmonic 3..10, amplitude, phase)
  - left/right mirror IoU about the vertical axis through the centroid
  - superellipse exponent fit |x/a|^n + |y/b|^n = 1 (capsule), corner circle fits (triangle)
  - eyes in gallery renders: dark components inside the body -> centres and sizes in units of the half-width
Units: pixels of the source image and normalised units (x right, y UP); 'half_width' = W/2.
Output: docs/specifications/data/body_batch1_analysis.json, previews/phase-03-bodies/analysis/*.png

  blender -b --factory-startup --python scripts/validate/analyze_body_shapes.py
"""
from __future__ import annotations
import sys as _s; from pathlib import Path as _P
_s.path.insert(0, str(_P(__file__).resolve().parents[2] / "scripts" / "lib")); import dotopia  # noqa: E401,F401  job lock (T03)

import json
import math
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "references/original"
BATCH = int(_s.argv[_s.argv.index("--batch") + 1]) if "--batch" in _s.argv else 1
OUT = ROOT / f"docs/specifications/data/body_batch{BATCH}_analysis.json"
VIS = ROOT / "previews/phase-03-bodies/analysis"
if BATCH > 1:   # Phase 3 · T03: isolated outputs of the active task
    from dotopia import outputs
    VIS = outputs.PREVIEWS / "analysis"
SOURCES_BATCH2 = {
    "body_frog": [("ref_02_editor_shape_tab_sphere_white.png", (402, 232, 490, 310), "icon"),
                  ("ref_01_gallery_pixie_presets_customs.png", (14, 335, 104, 420), "render_green")],
    "body_heart": [("ref_02_editor_shape_tab_sphere_white.png", (0, 330, 75, 415), "icon"),
                   ("ref_01_gallery_pixie_presets_customs.png", (326, 232, 414, 318), "render_magenta")],
    "body_butterfly": [("ref_02_editor_shape_tab_sphere_white.png", (88, 330, 178, 415), "icon")],
}
SOURCES = {
    "body_capsule": [("ref_02_editor_shape_tab_sphere_white.png", (298, 230, 388, 312), "icon")],
    "body_rounded_triangle": [("ref_02_editor_shape_tab_sphere_white.png", (195, 230, 285, 312), "icon"),
                              ("ref_01_gallery_pixie_presets_customs.png", (222, 232, 310, 318), "render_yellow")],
    "body_flower": [("ref_02_editor_shape_tab_sphere_white.png", (0, 230, 75, 312), "icon"),
                    ("ref_01_gallery_pixie_presets_customs.png", (120, 232, 208, 318), "render_white")],
}
SOURCES_BATCH3 = {   # Phase 3 · T04 (boxes checked on enlarged crops; tiles of the editor grid / gallery cards)
    "body_rosette": [("ref_02_editor_shape_tab_sphere_white.png", (298, 330, 385, 415), "icon"),
                     ("ref_01_gallery_pixie_presets_customs.png", (432, 232, 518, 318), "render_red")],
    "body_rounded_polygon": [("ref_02_editor_shape_tab_sphere_white.png", (403, 330, 490, 415), "icon"),
                             ("ref_01_gallery_pixie_presets_customs.png", (224, 335, 312, 422), "render_blue")],
    # diamond: the gallery render (yellow, 326..414 x 335..422) has a yellow cone hat + ball merged with the top of
    # the body and sunglasses across it -> not measurable as a silhouette; icon only (its left tip is ~1-2 px from
    # the screenshot edge -> left/right mirror symmetry is checked, the right half is intact)
    "body_rounded_diamond": [("ref_02_editor_shape_tab_sphere_white.png", (0, 434, 75, 520), "icon")],
}
if BATCH == 2:
    SOURCES = SOURCES_BATCH2  # noqa: F811
if BATCH == 3:
    SOURCES = SOURCES_BATCH3  # noqa: F811
REF_SPHERE = ("ref_02_editor_shape_tab_sphere_white.png", (97, 238, 169, 306), "icon")  # inside the selection outline  # scale reference


def load(name):
    im = bpy.data.images.load(str(REF / name))
    w, h = im.size
    px = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(px)
    a = px.reshape(h, w, im.channels)[::-1, :, :3].astype(float)  # row 0 = top
    bpy.data.images.remove(im)
    return a


def fill_holes(mask):
    """Fill background regions not connected to the crop border (eyes, glasses inside the body)."""
    h, w = mask.shape
    outside = np.zeros_like(mask)
    stack = [(y, x) for y in range(h) for x in (0, w - 1)] + [(y, x) for x in range(w) for y in (0, h - 1)]
    while stack:
        y, x = stack.pop()
        if 0 <= y < h and 0 <= x < w and not mask[y, x] and not outside[y, x]:
            outside[y, x] = True
            stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    return ~outside


def components(mask):
    lab = np.zeros(mask.shape, int)
    comps = []
    for y, x in zip(*np.nonzero(mask)):
        if lab[y, x]:
            continue
        n = len(comps) + 1
        stack, pts = [(y, x)], []
        lab[y, x] = n
        while stack:
            cy, cx = stack.pop()
            pts.append((cy, cx))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    stack.append((yy, xx))
        comps.append(np.array(pts))
    return comps


def coverage(crop, kind):
    border = np.concatenate([crop[0], crop[-1], crop[:, 0], crop[:, -1]])
    bg = np.median(border, axis=0)
    d = np.linalg.norm(crop - bg, axis=2)
    if kind == "icon":
        fg = np.percentile(d, 99)
        alpha = np.clip(d / fg, 0, 1)
        return alpha, None
    mx, mn = crop.max(2), crop.min(2)
    if kind == "render_yellow":
        body = (mx - mn > 0.25) & (crop[:, :, 0] > 0.35)          # saturated yellow fur
    elif kind == "render_green":                                   # T03: green fuzzy frog preset
        body = (crop[:, :, 1] > crop[:, :, 0] + 0.08) & (crop[:, :, 1] > crop[:, :, 2] + 0.08) & (crop[:, :, 1] > 0.25)
    elif kind == "render_red":                                     # T04: red fuzzy rosette preset
        body = (crop[:, :, 0] > crop[:, :, 1] + 0.15) & (crop[:, :, 0] > crop[:, :, 2] + 0.15) & (crop[:, :, 0] > 0.35)
    elif kind == "render_blue":                                    # T04: blue fuzzy polygon preset (beret on top)
        body = (crop[:, :, 2] > crop[:, :, 0] + 0.15) & (crop[:, :, 2] > 0.35)
    elif kind == "render_magenta":                                 # T03: magenta fuzzy heart preset
        body = (crop[:, :, 0] > 0.40) & (crop[:, :, 2] > 0.30) & (crop[:, :, 1] < crop[:, :, 0] - 0.15)
    else:
        body = (mn > 0.55)                                         # white / light-grey body
    solid = fill_holes(body)
    inner = solid & ~body
    # soft edge: body-coloured fraction near the boundary
    if kind in ("render_yellow", "render_green", "render_magenta", "render_red", "render_blue"):
        soft = np.clip((mx - mn - 0.05) / 0.25, 0, 1)
    else:
        soft = np.clip((mn - bg.min()) / (0.55 - bg.min()), 0, 1)
    alpha = np.where(solid, 1.0, soft * dilate(solid, 2))
    return alpha, inner


def dilate(m, r):
    out = m.copy()
    for _ in range(r):
        out = out | np.roll(out, 1, 0) | np.roll(out, -1, 0) | np.roll(out, 1, 1) | np.roll(out, -1, 1)
    return out


def bilinear(a, x, y):
    h, w = a.shape
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy
            + a[y0 + 1, x0 + 1] * fx * fy)


def polar(alpha, cx, cy, n=720):
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rmax = max(alpha.shape)
    rs = np.linspace(0, rmax, rmax * 8)
    r = np.zeros(n)
    for i, t in enumerate(th):
        xs, ys = cx + rs * math.cos(t), cy - rs * math.sin(t)       # y up
        v = bilinear(alpha, xs, ys)
        k = np.nonzero(v < 0.5)[0]
        k = k[k > 2]
        if len(k):
            j = k[0]
            r[i] = rs[j - 1] + (rs[j] - rs[j - 1]) * (v[j - 1] - 0.5) / max(v[j - 1] - v[j], 1e-6)
    return th, r


def superellipse_n(th, r, a, b):
    best = None
    for n in np.linspace(2.0, 8.0, 121):
        c, s = np.abs(np.cos(th)), np.abs(np.sin(th))
        rp = 1.0 / ((c / a) ** n + (s / b) ** n) ** (1 / n)
        e = float(np.sqrt(np.mean((rp - r) ** 2)))
        if best is None or e < best[1]:
            best = (float(n), e)
    return best


def fit_circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    sol, *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
    cx, cy, c = sol
    return float(cx), float(cy), float(math.sqrt(max(c + cx * cx + cy * cy, 0)))


def analyse(name, box, kind):
    img = load(name)
    x0, y0, x1, y1 = box
    crop = img[y0:y1, x0:x1]
    alpha, inner = coverage(crop, kind)
    W = float(alpha.sum(1).max())
    Hh = float(alpha.sum(0).max())
    ys, xs = np.mgrid[0:alpha.shape[0], 0:alpha.shape[1]]
    m = alpha.sum()
    cx, cy = float((xs * alpha).sum() / m), float((ys * alpha).sum() / m)
    solid = alpha > 0.5
    cols = np.nonzero(solid.any(0))[0]
    rows = np.nonzero(solid.any(1))[0]
    bx = (float(cols.min()), float(cols.max()))
    by = (float(rows.min()), float(rows.max()))
    bbox_cx, bbox_cy = (bx[0] + bx[1]) / 2, (by[0] + by[1]) / 2
    th, r = polar(alpha, cx, cy)
    rn = r / r.mean()
    F = np.fft.rfft(rn - 1.0) / len(rn) * 2
    harm = {int(k): round(float(abs(F[k])), 4) for k in range(1, 11)}
    lobes = int(max(range(3, 11), key=lambda k: abs(F[k])))
    phase_deg = float((-math.degrees(np.angle(F[lobes])) / lobes) % (360 / lobes))  # angle of a lobe peak from +x
    mir = alpha[:, ::-1]
    shift = int(round(2 * cx - (alpha.shape[1] - 1)))
    mir = np.roll(mir, shift, axis=1)
    iou = float(np.minimum(alpha, mir).sum() / max(np.maximum(alpha, mir).sum(), 1e-9))
    res = {"source": name, "box": box, "kind": kind, "width_px": round(W, 2), "height_px": round(Hh, 2),
           "aspect_w_over_h": round(W / Hh, 4), "area_px": round(float(m), 1),
           "fill_ratio_vs_bbox": round(float(m) / (W * Hh), 4),
           "centroid_minus_bbox_centre_y_up_rel_h": round(-(cy - bbox_cy) / Hh, 4),
           "mirror_iou_lr": round(iou, 4), "polar_mean_radius_px": round(float(r.mean()), 3),
           "polar_r_min_max_rel": [round(float(rn.min()), 4), round(float(rn.max()), 4)],
           "harmonics_rel": harm, "dominant_lobe_harmonic_3_10": lobes,
           "lobe_amplitude_rel": round(float(abs(F[lobes])), 4), "lobe_peak_angle_deg_from_right": round(phase_deg, 2)}
    # boundary points (normalised: centroid origin, half-width units, y up)
    hw = W / 2
    bxn, byn = r * np.cos(th) / hw, r * np.sin(th) / hw
    res["_boundary"] = np.c_[bxn, byn]
    res["polar_profile_r_over_halfwidth_every_10deg"] = [round(float(v), 4) for v in (r / hw)[::20]]
    Fr = np.fft.rfft(r / hw) / len(r)
    Fr[1:] *= 2
    res["fourier_r_over_halfwidth"] = {"_doc": "r(theta)/halfwidth = Re(sum_k c_k exp(i k theta)), theta from +x (right) CCW, y up",
                                       "c_k_re_im": [[round(float(c.real), 6), round(float(c.imag), 6)] for c in Fr[:49]]}
    n_se, e_se = superellipse_n(th, r, (bx[1] - bx[0] + 1) / 2, (by[1] - by[0] + 1) / 2)
    res["superellipse_n"] = round(n_se, 3)
    res["superellipse_rms_px"] = round(e_se, 3)
    if inner is not None:  # eyes = dark components inside the body
        dark = inner & (crop.max(2) < 0.25)
        comps = [c for c in components(dark) if len(c) >= 4]
        comps.sort(key=lambda c: c[:, 1].mean())
        eyes = []
        for c in comps:
            ey, ex = c[:, 0].mean(), c[:, 1].mean()
            eyes.append({"centre_rel_halfwidth": [round((ex - cx) / hw, 4), round(-(ey - cy) / hw, 4)],
                         "size_rel_halfwidth": [round((np.ptp(c[:, 1]) + 1) / hw, 4), round((np.ptp(c[:, 0]) + 1) / hw, 4)],
                         "pixels": int(len(c))})
        res["dark_components_inside_body"] = eyes
    res["_alpha"] = alpha
    res["_centre"] = (cx, cy)
    return res


def _hull(P):
    P = sorted(map(tuple, P))
    def half(pts):
        h = []
        for q in pts:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h
    lo, up = half(P), half(P[::-1])
    return np.array(lo[:-1] + up[:-1])


def shape_features(res, alpha):
    """T03 generic features: concavities (distance to the convex hull), lobes (circle fits on the convex arcs between
    concavities), top protrusions by scanline (run count per row), star-shapedness of the polar boundary."""
    B = res["_boundary"]
    H = _hull(B)
    seg_a, seg_b = H, np.roll(H, -1, 0)
    d = np.full(len(B), np.inf)
    for a, b in zip(seg_a, seg_b):
        ab = b - a
        t = np.clip(((B - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
        d = np.minimum(d, np.linalg.norm(B - (a + t[:, None] * ab), axis=1))
    th = np.degrees(np.arctan2(B[:, 1], B[:, 0])) % 360
    thr = 0.03
    concave = d > thr
    defects = []
    n = len(B)
    if concave.any() and not concave.all():
        start = int(np.argmin(concave))            # a non-concave index
        i = 0
        while i < n:
            k = (start + i) % n
            if concave[k]:
                j = i
                idx = []
                while j < n and concave[(start + j) % n]:
                    idx.append((start + j) % n)
                    j += 1
                idx = np.array(idx)
                m = idx[np.argmax(d[idx])]
                defects.append({"angle_deg": round(float(th[m]), 1), "depth_rel_halfwidth": round(float(d[m]), 4),
                                "span_deg": round(float(len(idx) * 360 / n), 1),
                                "deepest_point_rel_halfwidth": [round(float(B[m, 0]), 4), round(float(B[m, 1]), 4)],
                                "_idx": idx})
                i = j
            else:
                i += 1
    res["concavities"] = [{k: v for k, v in c.items() if k != "_idx"} for c in defects]
    # lobes: convex arcs between concavities -> circle fit on the points farther than 0.5 * thr from any concavity
    lobes = []
    if defects:
        cut = np.zeros(n, bool)
        for c in defects:
            cut[c["_idx"]] = True
        labels = np.zeros(n, int)
        lab = 0
        k0 = int(np.argmax(cut))
        for i in range(n):
            k = (k0 + i) % n
            if cut[k]:
                if i and not cut[(k - 1) % n]:
                    pass
                continue
            if cut[(k - 1) % n]:
                lab += 1
            labels[k] = lab
        for L in range(1, lab + 1):
            pts = B[labels == L]
            if len(pts) < 12:
                continue
            core = pts[len(pts) // 6: len(pts) - len(pts) // 6]
            cx_, cy_, r_ = fit_circle(*core.T)
            lobes.append({"centre_rel_halfwidth": [round(cx_, 4), round(cy_, 4)], "radius_rel_halfwidth": round(r_, 4),
                          "arc_deg": round(float(len(pts) * 360 / n), 1),
                          "mid_angle_deg": round(float(np.degrees(np.arctan2(*core[len(core) // 2][::-1])) % 360), 1)})
    res["lobes"] = lobes
    # top protrusions: runs per row from the top
    sol = alpha > 0.5
    rows = np.nonzero(sol.any(1))[0]
    hw = res["width_px"] / 2
    prof = []
    for y in rows:
        r_ = np.nonzero(sol[y])[0]
        runs = int(1 + (np.diff(r_) > 1).sum())
        prof.append(runs)
    prof = np.array(prof)
    two = np.nonzero(prof >= 2)[0]
    if len(two):
        y_gap_bottom = rows[two.max()]
        res["top_protrusions"] = {"count": int(prof.max()), "rows_with_two_runs": int(len(two)),
                                  "depth_rel_halfwidth": round(float((y_gap_bottom - rows[0] + 1) / hw), 4)}
    # star-shapedness: compare first vs last alpha crossing along each ray
    cx, cy = res["_centre"]
    worst = 0.0
    for t_ in np.linspace(0, 2 * math.pi, 360, endpoint=False):
        rs = np.linspace(0, max(alpha.shape), max(alpha.shape) * 8)
        v = bilinear(alpha, cx + rs * math.cos(t_), cy - rs * math.sin(t_))
        ins = np.nonzero(v >= 0.5)[0]
        out_ = np.nonzero(v < 0.5)[0]
        out_ = out_[out_ > 2]
        if len(ins) and len(out_):
            worst = max(worst, float(rs[ins.max()] - rs[out_[0]]))
    res["non_star_shaped_px"] = round(max(worst, 0.0), 3)


def polygon_corners(res, min_sep_deg=25.0):
    """T04: corners of a rounded polygon = peaks of the boundary turning rate (tangent-angle change per arc length,
    smoothed); per corner: polar angle from the centroid, circle-fit radius (+-10 deg of boundary), and per side the
    sagitta relative to the chord between the corner tangent points + the side normal direction."""
    B = res["_boundary"]
    n = len(B)
    d = np.roll(B, -1, 0) - B
    ds = np.linalg.norm(d, axis=1)
    tang = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    turn = np.diff(np.r_[tang, tang[0] + 2 * math.pi]) / np.maximum(ds, 1e-9)
    k = np.exp(-0.5 * (np.arange(-15, 16) / 5.0) ** 2)
    k /= k.sum()
    sm = np.convolve(np.r_[turn[-15:], turn, turn[:15]], k, "same")[15:-15]
    th = np.degrees(np.arctan2(B[:, 1], B[:, 0])) % 360
    sep = int(min_sep_deg / 360 * n)
    peaks = [i for i in range(n) if sm[i] == max(sm[(i + j) % n] for j in range(-sep, sep + 1)) and sm[i] > 2.0 * sm.mean()]
    corners = []
    for i in peaks:
        w = [(i + j) % n for j in range(-n // 36, n // 36 + 1)]
        cx_, cy_, r_ = fit_circle(B[w, 0], B[w, 1])
        corners.append({"polar_angle_deg": round(float(th[i]), 1), "turn_rate_peak": round(float(sm[i]), 3),
                        "radius_rel_halfwidth": round(r_, 4), "tip_rel_halfwidth": [round(float(B[i, 0]), 4), round(float(B[i, 1]), 4)]})
    corners.sort(key=lambda c: c["polar_angle_deg"])
    sides = []
    for a_, b_ in zip(corners, corners[1:] + corners[:1]):
        a0, a1 = a_["polar_angle_deg"], b_["polar_angle_deg"]
        span = (a1 - a0) % 360
        rel = (th - a0) % 360
        m = (rel > 0.25 * span) & (rel < 0.75 * span)
        Q = B[m]
        if len(Q) < 4:
            continue
        p0, p1 = Q[np.argmin(rel[m])], Q[np.argmax(rel[m])]
        tt = p1 - p0
        nrm = np.array([tt[1], -tt[0]]) / np.linalg.norm(tt)
        dev = (Q - p0) @ nrm
        sides.append({"between_deg": [a0, a1], "normal_dir_deg": round(float(np.degrees(np.arctan2(nrm[1], nrm[0])) % 360), 1),
                      "bulge_rel_chord_mid_half": round(float(dev.max() / np.linalg.norm(tt)), 4),
                      "length_rel_halfwidth": round(float(np.linalg.norm(B[int(np.argmin(np.abs(((th - a1 + 180) % 360) - 180)))]
                                                                         - B[int(np.argmin(np.abs(((th - a0 + 180) % 360) - 180)))])), 4)})
    return {"count": len(corners), "corners": corners, "sides": sides,
            "_doc": "picos da taxa de giro da tangente (suavizada); raio por ajuste de círculo em +-10 graus de contorno; "
                    "bulge = desvio máximo da metade central do lado sobre a corda dessa metade"}


def radial_lobes(res):
    """T04 rosette: lobes = local maxima of r(theta) (light periodic smoothing); spacing, amplitude, valley depth."""
    B = res["_boundary"]
    r = np.linalg.norm(B, axis=1)
    n = len(r)
    k = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
    k /= k.sum()
    s = np.convolve(np.r_[r[-6:], r, r[:6]], k, "same")[6:-6]
    th = np.degrees(np.arctan2(B[:, 1], B[:, 0])) % 360
    w = n // 60
    mx = [i for i in range(n) if s[i] == max(s[(i + j) % n] for j in range(-w, w + 1))]
    mn = [i for i in range(n) if s[i] == min(s[(i + j) % n] for j in range(-w, w + 1))]
    ang = np.sort(th[mx])
    gaps = np.diff(np.r_[ang, ang[0] + 360])
    return {"count": len(mx), "peak_angles_deg": [round(float(a), 1) for a in ang],
            "spacing_deg_mean_std": [round(float(gaps.mean()), 2), round(float(gaps.std()), 2)],
            "peak_r_mean_rel_halfwidth": round(float(s[mx].mean()), 4), "valley_r_mean_rel_halfwidth": round(float(s[mn].mean()), 4),
            "amplitude_peak_minus_valley_rel_mean_r": round(float((s[mx].mean() - s[mn].mean()) / r.mean()), 4),
            "valleys": len(mn)}


def corner_fits(res):
    """Rounded-triangle corners: circle fit to boundary points within +-22 deg of each corner direction."""
    P = res["_boundary"]
    ang = np.degrees(np.arctan2(P[:, 1], P[:, 0])) % 360
    out = {}
    for nm, a0 in (("apex", 90), ("bottom_left", 210), ("bottom_right", 330)):
        d = np.minimum(np.abs(ang - a0), 360 - np.abs(ang - a0))
        k = d < 22
        cx, cy, rr = fit_circle(P[k, 0], P[k, 1])
        out[nm] = {"corner_radius_rel_halfwidth": round(rr, 4), "circle_centre_rel_halfwidth": [round(cx, 4), round(cy, 4)]}
    # side bulge: max distance of the boundary between corners from the chord of the corner tangent points
    out["_doc"] = "raio do canto em unidades de meia-largura; centróide como origem, y para cima"
    return out


def edge_sagitta(res, a_from, a_to):
    P = res["_boundary"]
    ang = np.degrees(np.arctan2(P[:, 1], P[:, 0])) % 360
    rel = (ang - a_from) % 360
    span = (a_to - a_from) % 360
    k = rel < span
    Q = P[k]
    if len(Q) < 5:
        return None
    p0, p1 = Q[np.argmin(rel[k])], Q[np.argmax(rel[k])]
    t = p1 - p0
    nrm = np.array([-t[1], t[0]]) / np.linalg.norm(t)
    d = (Q - p0) @ nrm
    return round(float(np.abs(d).max() / np.linalg.norm(t)), 4)


def save_vis(name, res):
    VIS.mkdir(parents=True, exist_ok=True)
    a = res["_alpha"]
    s = 6
    big = np.repeat(np.repeat(a, s, 0), s, 1)
    rgb = np.stack([big * 0.6 + 0.1] * 3, -1)
    cx, cy = res["_centre"]
    hw = res["width_px"] / 2
    for x, y in res["_boundary"]:
        px, py = int((cx + x * hw) * s), int((cy - y * hw) * s)
        if 0 <= py < rgb.shape[0] and 0 <= px < rgb.shape[1]:
            rgb[max(0, py - 1):py + 2, max(0, px - 1):px + 2] = (1.0, 0.3, 0.2)
    for e in res.get("dark_components_inside_body", []):
        ex, ey = e["centre_rel_halfwidth"]
        px, py = int((cx + ex * hw) * s), int((cy - ey * hw) * s)
        rgb[max(0, py - 3):py + 4, max(0, px - 3):px + 4] = (0.2, 0.9, 0.3)
    h, w = rgb.shape[:2]
    G = np.ones((h, w, 4), np.float32)
    G[:, :, :3] = rgb[::-1]
    im = bpy.data.images.new(name, w, h)
    im.pixels.foreach_set(G.ravel())
    im.filepath_raw = str(VIS / f"{name}.png")
    im.file_format = "PNG"
    im.save()


def main():
    out = {"_doc": "Medições das silhuetas frontais nas capturas originais (ref_01/ref_02). Unidades: px da fonte e "
                   "meia-largura do corpo (x direita, y para cima, origem no centróide). Ícones da UI são 2D; "
                   "renders da galeria são 3D em ~70 px. Nenhuma vista lateral/traseira existe.",
           "bodies": {}}
    sph = analyse(*REF_SPHERE)
    out["scale_reference_sphere_icon"] = {k: v for k, v in sph.items() if not k.startswith("_")}
    for body, srcs in SOURCES.items():
        out["bodies"][body] = []
        for i, (name, box, kind) in enumerate(srcs):
            r = analyse(name, box, kind)
            r["width_rel_sphere_icon"] = round(r["width_px"] / sph["width_px"], 4)
            r["height_rel_sphere_icon"] = round(r["height_px"] / sph["height_px"], 4)
            if body == "body_rounded_triangle":
                r["corners"] = corner_fits(r)
                r["side_sagitta_rel_chord"] = {"left": edge_sagitta(r, 100, 200), "right": edge_sagitta(r, 340, 80),
                                               "bottom": edge_sagitta(r, 220, 320)}
            if body == "body_capsule":
                r["top_edge_sagitta_rel_chord"] = edge_sagitta(r, 60, 120)
                r["end_cap_circle_right"] = dict(zip(("cx", "cy", "r"), (round(v, 4) for v in fit_circle(
                    *r["_boundary"][(np.abs(np.degrees(np.arctan2(r["_boundary"][:, 1], r["_boundary"][:, 0]))) < 35)].T))))
            if BATCH > 1:
                shape_features(r, r["_alpha"])
            if body in ("body_rounded_polygon", "body_rounded_diamond"):
                r["polygon_corners"] = polygon_corners(r)
            if body == "body_rosette":
                r["radial_lobes"] = radial_lobes(r)
            save_vis(f"{body}_{i}_{kind}", r)
            out["bodies"][body].append({k: v for k, v in r.items() if not k.startswith("_")})
            print("SHAPE", body, kind, json.dumps({k: r[k] for k in ("aspect_w_over_h", "dominant_lobe_harmonic_3_10",
                                                                    "lobe_amplitude_rel", "mirror_iou_lr", "superellipse_n",
                                                                    "fill_ratio_vs_bbox", "width_rel_sphere_icon",
                                                                    "height_rel_sphere_icon", "concavities", "lobes",
                                                                    "top_protrusions", "non_star_shaped_px",
                                                                    "dark_components_inside_body", "radial_lobes") if k in r}))
            if "polygon_corners" in r:
                print("CORNERS", body, kind, json.dumps({k: v for k, v in r["polygon_corners"].items() if k != "_doc"}))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


main()
