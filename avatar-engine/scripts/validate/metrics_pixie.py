"""Compare a FRONT render of a bunny composite with ref_01 (Pixie) in the reference pixel grid.

  blender -b --python scripts/validate/metrics_pixie.py -- RENDER.png OUT.json [--ortho 1.85] [--centre-z 0.15]

Silhouette: pink pixels (same rule as analyze_pixie.py), holes filled, render area-averaged to the
reference scale; IoU over pixels not occluded by the earcups (reference 'valid' mask).
Colour: mean sRGB of the same regions sampled in analyze_pixie.py (R units), CIEDE2000 vs reference.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import color, imageops  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
render, out = Path(argv[0]).resolve(), Path(argv[1]).resolve()
ortho = float(argv[argv.index("--ortho") + 1]) if "--ortho" in argv else 1.85
cz = float(argv[argv.index("--centre-z") + 1]) if "--centre-z" in argv else 0.15
M = np.load(ROOT / "docs/specifications/data/pixie_masks.npz")
A = json.loads((ROOT / "docs/specifications/data/pixie_analysis.json").read_text(encoding="utf-8"))
REF, VALID = M["body_ears"], M["valid"]
CX, CY, RPX = float(M["cx"]), float(M["cy"]), float(M["R"])
img = imageops.load_png(render)
H, W = img.shape[:2]
rpx = W * 0.5 / ortho                     # render pixels per R
bcx, bcy = W / 2, H / 2 + cz * W / ortho  # body centre in render pixels (row grows downward)
pink = (img[..., 0] - img[..., 1]) > 0.12
pink = imageops.fill_holes(pink)
# area-average the render mask into the reference grid
hh, ww = REF.shape
yy, xx = np.mgrid[0:hh, 0:ww]
cov = np.zeros((hh, ww))
ss = 4
for oy in range(ss):
    for ox in range(ss):
        u = ((xx + (ox + 0.5) / ss - 0.5) - CX) / RPX     # R units
        v = ((yy + (oy + 0.5) / ss - 0.5) - CY) / RPX
        px = np.clip((bcx + u * rpx).astype(int), 0, W - 1)
        py = np.clip((bcy + v * rpx).astype(int), 0, H - 1)
        cov += pink[py, px]
cov /= ss * ss
a, b = cov[VALID] > 0.5, REF[VALID] > 0.5
iou = float((a & b).sum() / max((a | b).sum(), 1))
# colour regions (R units, x right, y up) - same definitions as analyze_pixie.py
regions = {"centre": (0.0, 0.0, 0.12), "upper_left": (-0.45, 0.45, 0.12), "upper_right": (0.45, 0.45, 0.12),
           "lower_left": (-0.45, -0.45, 0.12), "lower_right": (0.4, -0.55, 0.12), "bottom": (0.0, -0.75, 0.12),
           "top": (0.0, 0.7, 0.12)}
gy, gx = np.mgrid[0:H, 0:W]
res = {}
de = []
for name, (rx, ry, rr) in regions.items():
    m = ((gx - (bcx + rx * rpx)) ** 2 + (gy - (bcy - ry * rpx)) ** 2) < (rr * rpx) ** 2
    m &= (img[..., 0] - img[..., 1]) > 0.12
    if m.sum() < 10:
        continue
    c = img[m].mean(0)
    ref_hex = A["colour"]["pink_region_means"].get(name)
    entry = {"render": color.srgb_to_hex(c)}
    if ref_hex:
        rc = color.hex_to_srgb(ref_hex)
        d = float(color.delta_e_2000(color.srgb_to_lab(c), color.srgb_to_lab(rc)))
        entry.update({"ref": ref_hex, "dE2000": d})
        if d is not None:
            de.append(d)
    res[name] = entry
result = {"render": str(render), "iou_valid": round(iou, 4), "regions": res,
          "dE2000_mean": round(float(np.mean(de)), 2) if de else None}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2), encoding="utf-8")
print("PIXIE_METRICS", json.dumps(result))
