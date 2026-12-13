"""Image analysis helpers shared by reference analysis and render metrics (numpy + bpy image IO).

Coordinate convention for analysed images: array[row, col, rgb] with row 0 at the TOP
(i.e. like the PNG on screen), values sRGB in [0, 1].
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

BG_SRGB = np.array([0x1E, 0x1E, 0x2E]) / 255.0  # app/editor background, also our render background
SAMPLE_POINTS = {  # reference-analysis §2-3: offsets in units of R, +x right, +y DOWN (image space)
    "center": (0.00, 0.00),
    "hl_upper_left": (-0.48, -0.53),
    "upper_left": (-0.30, -0.44),
    "top": (0.14, -0.62),
    "left": (-0.74, 0.27),
    "lower_right": (0.50, 0.62),
    "right": (0.67, 0.44),
    "bottom": (0.00, 0.80),
}


def load_png(path) -> np.ndarray:
    """Load PNG as float sRGB array [H, W, 3], row 0 = top. Uses bpy so no PIL is needed."""
    import bpy
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = "Non-Color"  # raw stored values (= sRGB-encoded bytes)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1, :, :3].astype(np.float64)


def save_png(arr: np.ndarray, path, name="tmp") -> None:
    """Save float sRGB [H, W, 3|4] (row 0 = top) as 8-bit PNG via bpy."""
    import bpy
    h, w = arr.shape[:2]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :arr.shape[2]] = arr
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def luminance(arr):
    return arr[..., 0] * 0.2126 + arr[..., 1] * 0.7152 + arr[..., 2] * 0.0722


def fill_holes(mask: np.ndarray) -> np.ndarray:
    """Fill enclosed holes (eyes): grow 'outside' from the image border through non-mask pixels
    (4-connected, iterative numpy dilation) and return everything not reachable."""
    outside = np.zeros_like(mask, dtype=bool)
    free = ~mask
    outside[0, :], outside[-1, :], outside[:, 0], outside[:, -1] = free[0, :], free[-1, :], free[:, 0], free[:, -1]
    while True:
        grown = outside.copy()
        grown[1:, :] |= outside[:-1, :]
        grown[:-1, :] |= outside[1:, :]
        grown[:, 1:] |= outside[:, :-1]
        grown[:, :-1] |= outside[:, 1:]
        grown &= free
        if (grown == outside).all():
            return ~outside
        outside = grown


def segment_body(img: np.ndarray):
    """Silhouette segmentation (documented method, used identically for reference and renders).

    1. d = Euclidean distance of each pixel to the known background colour #1E1E2E (sRGB).
    2. Hard mask = d > 0.25 (≈64/255), enclosed holes (the dark eyes) filled.
    3. Coverage (sub-pixel, anti-aliasing aware) = clip(d / d_edge, 0, 1) where d_edge is the median d
       of body pixels in the 0.80–0.95 R ring (the local body colour next to the edge); hole pixels = 1.
    4. Area-equivalent radius R = sqrt(sum(coverage)/pi); centre = coverage-weighted centroid.
    Returns (coverage, centre_xy, radius).
    """
    dist = np.linalg.norm(img - BG_SRGB, axis=-1)
    hard = fill_holes(dist > 0.25)
    rows, cols = np.nonzero(hard)
    cy0, cx0 = rows.mean(), cols.mean()
    r0 = np.sqrt(hard.sum() / np.pi)
    h, w = hard.shape
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.hypot(xx - cx0, yy - cy0)
    ring = hard & (rr > 0.80 * r0) & (rr < 0.95 * r0) & (dist > 0.25)
    d_edge = np.median(dist[ring])
    cov = np.clip(dist / d_edge, 0, 1)
    cov = np.where(hard & (dist <= 0.25), 1.0, cov)  # filled holes (eyes)
    cov = np.where(hard, np.maximum(cov, 0.0), cov)
    cov = np.where(rr > 1.3 * r0, 0.0, cov)  # ignore unrelated UI far away
    m = cov.sum()
    cx, cy = (cov * xx).sum() / m, (cov * yy).sum() / m
    radius = np.sqrt(m / np.pi)
    return cov, (cx, cy), radius


def canonical_mask(coverage: np.ndarray, centre, radius, size=256, extent=1.25) -> np.ndarray:
    """Resample a coverage map onto a canonical grid normalised by centre and radius
    (translation- and scale-invariant). Grid spans [-extent, extent] R. Bilinear sampling."""
    g = np.linspace(-extent, extent, size)
    gx, gy = np.meshgrid(g, g)
    return bilinear(coverage, centre[0] + gx * radius, centre[1] + gy * radius)


def bilinear(a: np.ndarray, x, y):
    h, w = a.shape[:2]
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    if a.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy)
            + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)


def iou(a: np.ndarray, b: np.ndarray, threshold=0.5) -> float:
    A, B = a >= threshold, b >= threshold
    return float((A & B).sum() / max((A | B).sum(), 1))


def sample_points(img, centre, radius, half=1):
    """Mean sRGB of a (2*half+1)^2 patch at each normalised sample point."""
    out = {}
    for name, (dx, dy) in SAMPLE_POINTS.items():
        x = int(round(centre[0] + dx * radius))
        y = int(round(centre[1] + dy * radius))
        out[name] = img[y - half:y + half + 1, x - half:x + half + 1].reshape(-1, 3).mean(axis=0)
    return out


def eye_blobs(img, mask, centre, radius, dark=0.35):
    """Dark connected blobs inside 0.85R. Returns list of dicts sorted left->right (image space):
    centroid (in R units relative to body centre, +y down), size (w,h in R), tilt_deg (principal axis
    vs vertical, + = top leaning to the image right), area_px."""
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w]
    inside = ((xx - centre[0]) ** 2 + (yy - centre[1]) ** 2) < (0.85 * radius) ** 2
    lum = luminance(img)
    weight = np.clip((dark + 0.15 - lum) / 0.3, 0, 1) * inside  # soft darkness weight for sub-pixel moments
    hard = (lum < dark) & inside
    labels = np.zeros((h, w), dtype=int)
    blobs, current = [], 0
    for r0, c0 in zip(*np.nonzero(hard)):
        if labels[r0, c0]:
            continue
        current += 1
        stack, pix = [(r0, c0)], []
        while stack:
            r, c = stack.pop()
            if r < 0 or r >= h or c < 0 or c >= w or labels[r, c] or not hard[r, c]:
                continue
            labels[r, c] = current
            pix.append((r, c))
            stack += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
        if len(pix) < 4:
            continue
        rs, cs = np.array(pix).T
        r_lo, r_hi, c_lo, c_hi = rs.min() - 2, rs.max() + 3, cs.min() - 2, cs.max() + 3
        wgt = weight[r_lo:r_hi, c_lo:c_hi]
        gy, gx = np.mgrid[r_lo:r_hi, c_lo:c_hi]
        m = wgt.sum()
        mx, my = (wgt * gx).sum() / m, (wgt * gy).sum() / m
        cxx = (wgt * (gx - mx) ** 2).sum() / m
        cyy = (wgt * (gy - my) ** 2).sum() / m
        cxy = (wgt * (gx - mx) * (gy - my)).sum() / m
        evals, evecs = np.linalg.eigh(np.array([[cxx, cxy], [cxy, cyy]]))
        major = evecs[:, 1]  # (x, y) of the larger eigenvalue
        if major[1] > 0:
            major = -major  # point "up" in image (y negative)
        tilt = float(np.degrees(np.arctan2(major[0], -major[1])))
        # ellipse full axes from second moments (uniform ellipse: var = a^2/4 along axis)
        minor_len, major_len = 4 * np.sqrt(evals[0]), 4 * np.sqrt(evals[1])
        blobs.append({
            "cx_R": float((mx - centre[0]) / radius), "cy_R": float((my - centre[1]) / radius),
            "w_R": float(minor_len / radius), "h_R": float(major_len / radius),
            "tilt_deg": tilt, "area_px": int(len(pix)),
        })
    blobs.sort(key=lambda b: b["cx_R"])
    return blobs


def write_json(path, data):
    import json
    Path(path).write_text(json.dumps(data, indent=2, default=float), encoding="utf-8")
