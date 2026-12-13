"""Measure the 8 eye-style icons of references/original/ref_03_editor_eyes_tab.png (Phase 4 · T02, numpy in Blender).

  blender -b --factory-startup --python scripts/validate/measure_eye_icons.py -- OUT_DIR
Per icon: grey icon disc (centre, radius R from its area), light eye pixels split left/right, per-eye bbox / centroid /
area in R, dark interior features (pixels darker than the disc inside each eye's bbox) with bbox / centroid, plus a
row-profile string per eye (ASCII, for the spec). Writes OUT_DIR/eye_icons.json and x10 nearest-neighbour crops.
Icons are 2D UI drawings: light pixels = the eye shape (rendered dark for one-tone styles, as the oval: T01 calibration).
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else ROOT / "previews/phase-04-task-02/reference"
OUT.mkdir(parents=True, exist_ok=True)
SRC = ROOT / "references/original/ref_03_editor_eyes_tab.png"
CELLS = {"eyes_winged": (5, 233), "eyes_oval": (111, 233), "eyes_starry": (217, 233), "eyes_vertical_pupil": (323, 233),
         "eyes_dot": (429, 233), "eyes_round": (5, 340), "eyes_ringed": (111, 340), "eyes_half_lidded": (217, 340)}
BOX = 93

img = bpy.data.images.load(str(SRC))
w, h = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]   # top-left origin
lum = (0.2126 * px[..., 0] + 0.7152 * px[..., 1] + 0.0722 * px[..., 2]) * 255.0


def save_crop(name, x0, y0, ww, hh, k=10):
    sub = px[y0:y0 + hh, x0:x0 + ww]
    big = np.repeat(np.repeat(sub, k, 0), k, 1)
    im = bpy.data.images.new(name, big.shape[1], big.shape[0])
    rgba = np.concatenate([big[::-1], np.ones(big.shape[:2] + (1,), np.float32)], 2)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = str(OUT / f"{name}.png")
    im.file_format = "PNG"
    im.save()


res = {}
for style, (x0, y0) in CELLS.items():
    L = lum[y0:y0 + BOX, x0:x0 + BOX]
    disc = L > 75                      # grey disc + eyes (cell background ~45)
    ys, xs = np.nonzero(disc)
    cx, cy = xs.mean(), ys.mean()
    Rr = float(np.sqrt(disc.sum() / np.pi))
    light = L > 165
    eyes = {}
    for side, m in (("screen_left", xs < cx), ("screen_right", xs >= cx)):
        ly, lx = np.nonzero(light & (np.arange(BOX)[None, :] < cx if side == "screen_left" else np.arange(BOX)[None, :] >= cx))
        if not len(lx):
            continue
        bx0, bx1, by0, by1 = lx.min(), lx.max(), ly.min(), ly.max()
        sub = L[by0:by1 + 1, bx0:bx1 + 1]
        dark = sub < 70
        dy, dx = np.nonzero(dark)
        # sub-pixel coverage (grey disc ~ 0, white ~ 1): effective width / height = max row / column coverage sum
        grey = float(np.median(L[disc & ~light]))
        cov = np.clip((L[max(by0 - 2, 0):by1 + 3, max(bx0 - 3, 0):bx1 + 4] - grey) / (245.0 - grey), 0, 1)
        e_cov = {"coverage_width_R": round(float(cov.sum(1).max()) / Rr, 3), "coverage_height_R": round(float(cov.sum(0).max()) / Rr, 3),
                 "coverage_area_R2": round(float(cov.sum()) / Rr ** 2, 4)}
        prof = ["".join("#" if v > 165 else ("o" if v < 70 else ("+" if v > 120 else ".")) for v in row) for row in sub]
        e = {"bbox_px": [int(bx0), int(by0), int(bx1 - bx0 + 1), int(by1 - by0 + 1)],
             "size_R": [round((bx1 - bx0 + 1) / Rr, 3), round((by1 - by0 + 1) / Rr, 3)],
             "centroid_R": [round((lx.mean() - cx) / Rr, 3), round(-(ly.mean() - cy) / Rr, 3)],
             "bbox_centre_R": [round(((bx0 + bx1) / 2 - cx) / Rr, 3), round(-((by0 + by1) / 2 - cy) / Rr, 3)],
             "light_area_R2": round(float(light[by0:by1 + 1, bx0:bx1 + 1].sum()) / Rr ** 2, 4),
             "profile": prof, **e_cov}
        if len(dx):
            e["dark"] = {"pixels": int(dark.sum()), "bbox_px": [int(dx.min()), int(dy.min()), int(dx.max() - dx.min() + 1), int(dy.max() - dy.min() + 1)],
                         "centroid_in_eye_frac": [round((dx.mean() + 0.5) / sub.shape[1] - 0.5, 3), round(0.5 - (dy.mean() + 0.5) / sub.shape[0], 3)]}
        eyes[side] = e
    res[style] = {"icon_cell_px": [x0, y0, BOX, BOX], "disc_centre_px": [round(cx + x0, 2), round(cy + y0, 2)],
                  "disc_radius_px": round(Rr, 2), "eyes": eyes}
    ex0 = int(cx - 0.7 * Rr)
    save_crop(f"ref03_{style}_x10", x0 + ex0, y0 + int(cy - 0.45 * Rr), int(1.4 * Rr), int(0.75 * Rr))
    print("ICON", style, json.dumps({k: v for k, v in res[style].items() if k != "eyes"}),
          json.dumps({s: {k: v for k, v in e.items() if k != "profile"} for s, e in eyes.items()}), flush=True)
(OUT / "eye_icons.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print("EYE_ICONS_DONE")
