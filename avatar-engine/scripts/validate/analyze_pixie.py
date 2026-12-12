"""Measure the Pixie (bunny + pink + fuzzy + headphones, closed relaxed eyes) in ref_01 (Phase 2).

Method (documented, deterministic):
  - crop the hero render of ref_01 (top of the gallery, ~110 px tall), estimate background from the crop border
  - classify pixels: pink (r - g > 0.12), dark-neutral (headphones / eye lines: low chroma, darker or
    differently-tinted than the blue-grey background), background
  - BODY: robust algebraic circle + axis-aligned ellipse fit on the pink silhouette boundary, using only
    boundary directions that are not ears (top cone excluded) and not occluded by the earcups (side bands
    excluded). Everything above/beside the fit is NOT measured, only inferred.
  - EARS: pink pixels outside the fitted body disc (dilated 1.5 px) -> connected components -> centroid,
    principal axis (2nd moments), length/width, tip, base.
  - HEADPHONES: dark-neutral components outside the body disc: two cups (largest side components) and the
    band (thin arc above); band thickness = area / centreline length.
  - EYES: dark components inside the body disc -> per-eye centreline (column-wise mean row) in units of R.
  - COLOUR: pink statistics (percentiles, region means); FUZZ: high-frequency luminance residual
    (pixel - 3x3 box blur) std + silhouette edge transition width.
All lengths are in units of the fitted body radius R (x right, y UP from body centre) unless noted.
Output: docs/specifications/data/pixie_analysis.json + previews/phase-02-pixie/analysis/pixie_labels.png
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import color, imageops  # noqa: E402

REF = ROOT / "references/original/ref_01_gallery_pixie_presets_customs.png"
CROP = (10, 150, 210, 350)  # rows y0:y1, cols x0:x1 (row 0 = top)
OUT = ROOT / "docs/specifications/data/pixie_analysis.json"
LABELS = ROOT / "previews/phase-02-pixie/analysis/pixie_labels.png"


def components(mask):
    """4-connected components (BFS; images here are tiny)."""
    lab = np.zeros(mask.shape, int)
    n = 0
    H, W = mask.shape
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        lab[y0, x0] = n
        while stack:
            y, x = stack.pop()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    stack.append((yy, xx))
    return lab, n


def fit_circle(x, y):
    A = np.stack([x, y, np.ones_like(x)], 1)
    b = x * x + y * y
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    cx, cy = c[0] / 2, c[1] / 2
    return cx, cy, math.sqrt(c[2] + cx * cx + cy * cy)


def fit_ellipse_axis(x, y):
    """Axis-aligned ellipse  a x^2 + b y^2 + c x + d y = 1."""
    A = np.stack([x * x, y * y, x, y], 1)
    p, *_ = np.linalg.lstsq(A, np.ones_like(x), rcond=None)
    a, b, c, d = p
    cx, cy = -c / (2 * a), -d / (2 * b)
    k = 1 + a * cx * cx + b * cy * cy
    return cx, cy, math.sqrt(k / a), math.sqrt(k / b)


def moments(ys, xs):
    cy, cx = ys.mean(), xs.mean()
    cov = np.cov(np.stack([xs - cx, -(ys - cy)]))  # x right, y up
    w, v = np.linalg.eigh(cov)
    major = v[:, 1]
    if major[1] < 0:
        major = -major
    ang = math.degrees(math.atan2(major[0], major[1]))  # 0 = vertical, + = leaning to image right
    return cx, cy, ang, 4 * math.sqrt(w[1]), 4 * math.sqrt(w[0])


def main():
    img = imageops.load_png(REF)
    y0, y1, x0, x1 = CROP
    c = img[y0:y1, x0:x1]
    H, W = c.shape[:2]
    border = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    bg = np.median(border, axis=0)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    dist_bg = np.linalg.norm(c - bg, axis=2)
    pink = (r - g) > 0.12
    pink = imageops.fill_holes(pink) & ~((r - g) <= 0.12) | pink  # keep pure pink; holes analysed separately
    chroma_bg = (bg[2] - (bg[0] + bg[1]) / 2)
    chroma = b - (r + g) / 2
    neutral = (np.abs(chroma) < 0.5 * chroma_bg + 0.01) & ~pink & (dist_bg > 0.03)
    # ---- body fit on visible boundary
    filled = imageops.fill_holes(pink | neutral & False)
    filled = imageops.fill_holes(pink)
    edge = filled & ~(np.roll(filled, 1, 0) & np.roll(filled, -1, 0) & np.roll(filled, 1, 1) & np.roll(filled, -1, 1))
    ey, ex = np.nonzero(edge)
    # rough centre: centroid of the lower 70% of the pink mass
    ys, xs = np.nonzero(filled)
    cy0, cx0 = np.percentile(ys, 60), xs.mean()
    ang = np.degrees(np.arctan2(-(ey - cy0), ex - cx0))  # 90 = up
    # exclude the top cone (ears) and the side bands touched by the earcups
    near_cup = np.zeros_like(ey, bool)
    # earcups: rows where the dark-neutral region on one side of the body is wide (band is ~4 px wide)
    lab_n = np.zeros(neutral.shape, int)
    cups = []
    for side, cid in ((-1, 1), (1, 2)):
        sel = neutral & ((xs_side := np.arange(W)[None, :] - cx0) * side > 0)
        wide = np.array([sel[y].sum() for y in range(H)]) >= 7
        cm = sel & wide[:, None]
        lab_ = components(cm)[0]
        if lab_.max():
            big = np.argmax(np.bincount(lab_.ravel())[1:]) + 1
            cm = lab_ == big
            lab_n[cm] = cid
            yy, xx = np.nonzero(cm)
            cups.append((cid, yy, xx))
    cups = sorted(cups, key=lambda t: t[2].mean())
    for _, yy, xx in cups:
        d = np.min(np.hypot(ey[:, None] - yy[None, :], ex[:, None] - xx[None, :]), axis=1)
        near_cup |= d < 2.5
    keep = (ang < 35) & (ang > -215 + 360 - 360) | (ang > 145) | (ang < -0)
    keep = ~((ang > 35) & (ang < 145)) & ~near_cup
    cx, cy, R = fit_circle(ex[keep].astype(float), ey[keep].astype(float))
    for _ in range(3):  # robust: drop outliers > 1.5 px
        res = np.abs(np.hypot(ex - cx, ey - cy) - R)
        k2 = keep & (res < 1.5)
        cx, cy, R = fit_circle(ex[k2].astype(float), ey[k2].astype(float))
    ecx, ecy, erx, ery = fit_ellipse_axis(ex[k2].astype(float), ey[k2].astype(float))
    resid = np.hypot(ex[k2] - cx, ey[k2] - cy) - R
    # ---- ears = pink outside dilated disc
    yy, xx = np.mgrid[0:H, 0:W]
    disc = np.hypot(xx - cx, yy - cy) <= R + 1.5
    raw_ears = pink & ~disc & (yy < cy)
    # the headband crosses the ears: fill each column between its top-most ear pixel and the disc
    ears_mask = np.zeros_like(raw_ears)
    for x in range(W):
        rows = np.nonzero(raw_ears[:, x])[0]
        if len(rows) >= 2:
            col = np.zeros(H, bool)
            col[rows.min():int(cy)] = True
            ears_mask[:, x] = col & ~disc[:, x] & (pink[:, x] | neutral[:, x])
    # split the two ears at the valley of the column-height profile between the two peaks
    height = np.array([(np.nonzero(ears_mask[:, x])[0].size and (cy - R - np.nonzero(ears_mask[:, x])[0].min())) or 0 for x in range(W)], float)
    cols_e = np.nonzero(height > 0)[0]
    lo_, hi_ = cols_e.min(), cols_e.max()
    mid = lo_ + 0.25 * (hi_ - lo_), lo_ + 0.75 * (hi_ - lo_)
    split = int(mid[0] + np.argmin(height[int(mid[0]):int(mid[1]) + 1]))
    lab_e = np.where(ears_mask, np.where(xx < split, 1, 2), 0)
    ne = 2
    ears = []
    for i in range(1, ne + 1):
        ys_, xs_ = np.nonzero(lab_e == i)
        if len(ys_) < 25:
            continue
        mx, my, a, L, Wd = moments(ys_, xs_)
        top = int(np.argmin(ys_))
        ears.append({
            "area_px": int(len(ys_)), "area_R2": len(ys_) / R ** 2,
            "centroid_R": [(mx - cx) / R, (cy - my) / R],
            "tip_R": [(xs_[top] - cx) / R, (cy - ys_[top]) / R],
            "lean_deg": a, "length_visible_R": L / R, "width_R": Wd / R,
            "max_height_above_body_top_R": (cy - R - ys_.min()) / R,
            "base_x_range_R": [float((xs_[ys_ >= ys_.max() - 1].min() - cx) / R), float((xs_[ys_ >= ys_.max() - 1].max() - cx) / R)],
        })
    ears.sort(key=lambda e: e["centroid_R"][0])
    # ---- headphones
    hp = {}
    names = ["cup_image_left", "cup_image_right"]
    for nm, (_, yy_, xx_) in zip(names, cups):
        hp[nm] = {"centre_R": [(xx_.mean() - cx) / R, (cy - yy_.mean()) / R],
                  "width_R": (xx_.max() - xx_.min() + 1) / R, "height_R": (yy_.max() - yy_.min() + 1) / R,
                  "bbox_R": [(xx_.min() - cx) / R, (cy - yy_.max()) / R, (xx_.max() - cx) / R, (cy - yy_.min()) / R],
                  "area_px": int(len(yy_))}
    cup_ids = {t[0] for t in cups}
    band = neutral & ~np.isin(lab_n, list(cup_ids)) & ~disc & (yy < cy)
    by, bx = np.nonzero(band)
    if len(by):
        # centreline: per column topmost-run mean
        cols = np.unique(bx)
        cl = np.array([[x, by[bx == x].mean()] for x in cols])
        bcx, bcy, bR = fit_circle(cl[:, 0], cl[:, 1])
        thick = np.array([(bx == x).sum() for x in cols])
        hp["band"] = {"arc_centre_R": [(bcx - cx) / R, (cy - bcy) / R], "arc_radius_R": bR / R,
                      "apex_R": [(cl[np.argmin(cl[:, 1]), 0] - cx) / R, (cy - cl[:, 1].min()) / R],
                      "thickness_R_median": float(np.median(thick)) / R, "x_span_R": [(cols.min() - cx) / R, (cols.max() - cx) / R],
                      "pixels": int(len(by))}
    # ---- eyes (dark inside disc)
    dark_in = (imageops.luminance(c) < 0.18) & (np.hypot(xx - cx, yy - cy) < 0.85 * R) & ~(yy > cy + 0.3 * R)
    lab_d, nd = components(dark_in)
    eyes = []
    for i in range(1, nd + 1):
        ys_, xs_ = np.nonzero(lab_d == i)
        if len(ys_) < 8:
            continue
        cols = np.unique(xs_)
        line = [[(x - cx) / R, (cy - ys_[xs_ == x].mean()) / R, (ys_[xs_ == x].max() - ys_[xs_ == x].min() + 1) / R] for x in cols]
        eyes.append({"centroid_R": [(xs_.mean() - cx) / R, (cy - ys_.mean()) / R], "width_R": (xs_.max() - xs_.min() + 1) / R,
                     "height_R": (ys_.max() - ys_.min() + 1) / R, "area_px": int(len(ys_)),
                     "centreline_R_x_y_thickness": line})
    eyes.sort(key=lambda e: e["centroid_R"][0])
    # ---- colour + fuzz
    inner = pink & (np.hypot(xx - cx, yy - cy) < 0.85 * R) & ~dark_in
    pix = c[inner]
    lum = imageops.luminance(c)
    blur = sum(np.roll(np.roll(lum, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    hf = (lum - blur)[inner & np.roll(inner, 1, 0) & np.roll(inner, -1, 0) & np.roll(inner, 1, 1) & np.roll(inner, -1, 1)]
    def region(dx, dy, rad=0.12):
        m = inner & (np.hypot(xx - (cx + dx * R), yy - (cy - dy * R)) < rad * R)
        return color.srgb_to_hex(c[m].mean(0)) if m.any() else None
    regions = {"centre": region(0, 0), "upper_left": region(-0.45, 0.45), "upper_right": region(0.45, 0.45),
               "lower_left": region(-0.45, -0.45), "lower_right": region(0.4, -0.55), "bottom": region(0, -0.75),
               "top": region(0.0, 0.7)}
    q = np.percentile(imageops.luminance(pix), [5, 50, 95])
    sorted_idx = np.argsort(imageops.luminance(pix))
    pct = {p: color.srgb_to_hex(pix[sorted_idx[int(p / 100 * (len(pix) - 1))]]) for p in (5, 25, 50, 75, 95)}
    # edge transition (bottom arc): distance band where pink coverage goes 10%->90%
    prof = []
    for t in np.linspace(-0.25, 0.25, 21):
        rr = R * (1 + t)
        ang_s = np.radians(np.linspace(-150, -30, 60))  # bottom arc (y down image)
        px_ = cx + rr * np.cos(ang_s)
        py_ = cy - rr * np.sin(ang_s)
        v = [pink[int(round(y_)), int(round(x_))] if 0 <= int(round(y_)) < H and 0 <= int(round(x_)) < W else 0 for x_, y_ in zip(px_, py_)]
        prof.append(float(np.mean(v)))
    prof = np.array(prof)
    ts = np.linspace(-0.25, 0.25, 21)
    t90 = ts[np.argmax(prof < 0.9)] if (prof < 0.9).any() else None
    t10 = ts[np.argmax(prof < 0.1)] if (prof < 0.1).any() else None
    result = {
        "reference": REF.name, "crop_rows_cols": CROP, "background_srgb": color.srgb_to_hex(bg),
        "body": {"centre_px_in_crop": [cx, cy], "radius_px": R, "fit_residual_rms_px": float(np.sqrt((resid ** 2).mean())),
                 "ellipse_semi_axes_R": [erx / R, ery / R], "ellipse_centre_offset_R": [(ecx - cx) / R, (cy - ecy) / R],
                 "boundary_points_used": int(k2.sum()), "boundary_points_total": int(len(ey)),
                 "note": "top cone 35-145 deg (ears) and earcup-adjacent boundary excluded; depth NOT observable"},
        "ears": ears, "headphones": hp, "eyes": eyes,
        "colour": {"pink_region_means": regions, "pink_luminance_percentiles": [float(x) for x in q],
                   "pink_percentile_colours": pct, "pink_mean": color.srgb_to_hex(pix.mean(0)),
                   "swatch_color_pink": "#FA71AB"},
        "fuzz": {"hf_luminance_std": float(hf.std()), "hf_luminance_p95_abs": float(np.percentile(np.abs(hf), 95)),
                 "edge_profile_t": ts.tolist(), "edge_profile_cov": prof.tolist(),
                 "edge_transition_R": [t90, t10], "note": "t = (r/R - 1); 0.9 -> 0.1 coverage band = fuzzy edge width"},
        "uncertainty": {"px_per_R": R, "one_px_in_R": 1 / R,
                        "note": "low resolution (~2 px per 0.05R), JPEG-like softening, fur edge and headphone occlusion; "
                                "body depth, ear thickness, back of head and headphone depth are not observable"},
    }
    OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    # masks for silhouette fitting: body+ears (band gaps filled), valid = not occluded by the earcups
    body_ears = imageops.fill_holes(pink | ears_mask)
    cupm = lab_n > 0
    grown = cupm.copy()
    for _ in range(2):
        grown = grown | np.roll(grown, 1, 0) | np.roll(grown, -1, 0) | np.roll(grown, 1, 1) | np.roll(grown, -1, 1)
    np.savez(OUT.with_name("pixie_masks.npz"), body_ears=body_ears, valid=~grown, cx=cx, cy=cy, R=R,
             crop=np.array(CROP))
    # label image (x6 nearest) with fitted circle
    lab_img = np.zeros((H, W, 3)) + bg
    lab_img[pink] = [0.95, 0.45, 0.70]
    lab_img[ears_mask] = [1.0, 0.85, 0.2]
    lab_img[neutral] = [0.2, 0.8, 0.9]
    for cid, _, _ in cups:
        lab_img[lab_n == cid] = [0.1, 0.4, 1.0]
    lab_img[dark_in & (lab_d > 0)] = [0.0, 0.0, 0.0]
    big = np.repeat(np.repeat(lab_img, 6, 0), 6, 1)
    t = np.linspace(0, 2 * np.pi, 2000)
    for rr, col in ((R, [1, 1, 1]),):
        px_ = ((cx + rr * np.cos(t)) * 6 + 3).astype(int)
        py_ = ((cy + rr * np.sin(t)) * 6 + 3).astype(int)
        ok = (px_ >= 0) & (px_ < W * 6) & (py_ >= 0) & (py_ < H * 6)
        big[py_[ok], px_[ok]] = col
    big[(ey[k2] * 6 + 3), (ex[k2] * 6 + 3)] = [1, 0, 0]
    LABELS.parent.mkdir(parents=True, exist_ok=True)
    imageops.save_png(np.concatenate([np.repeat(np.repeat(c, 6, 0), 6, 1), big], axis=1), LABELS)
    print("PIXIE", json.dumps({"R_px": round(R, 2), "rms": round(result["body"]["fit_residual_rms_px"], 2),
                               "ellipse": [round(v, 3) for v in result["body"]["ellipse_semi_axes_R"]],
                               "ears": [{k: (np.round(v, 3).tolist() if isinstance(v, (list, float)) else v) for k, v in e.items()} for e in ears],
                               "hp": {k: {kk: (np.round(vv, 3).tolist() if isinstance(vv, (list, float)) else vv) for kk, vv in v.items()} for k, v in hp.items()},
                               "eyes": [{k: (np.round(v, 3).tolist() if isinstance(v, (list, float)) else v) for k, v in e.items() if k != "centreline_R_x_y_thickness"} for e in eyes],
                               "colour": result["colour"]["pink_region_means"], "pct": pct,
                               "fuzz": {k: result["fuzz"][k] for k in ("hf_luminance_std", "edge_transition_R")}}))


main()
