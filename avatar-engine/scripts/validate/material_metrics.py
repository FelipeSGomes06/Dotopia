"""Colour-independent material metrics on front renders (Phase 2 · T02).

  blender -b --factory-startup --python scripts/validate/material_metrics.py -- SPEC.json OUT.json

SPEC = {"sets": {"<set name>": {"framing": "sphere_bare|bunny|sphere", "images": {"<colour>": "path.png"},
                                 "reference": "<set name of the smooth renders, same body/framing>"}}}
Per image (body regions in units of R, image x right / y up, chosen clear of eyes/strokes/headphones):
  L_core      mean luminance (Rec.709, linear) of the lower-centre region
  chroma_core mean chroma (|rgb - mean|, linear) of the same region
  volume      (L_lit - L_shadow) / L_core            -> rounded-volume cue
  grain       std of (L - blur_3px(L)) / mean(L) in a flat patch  -> high-frequency grain
Per set: luminance-normalised shading correlation between colours (colour independence) and, against
the reference set, L ratio and chroma ratio per colour (brightness / saturation relative to mat_smooth).
"""
from __future__ import annotations
import sys as _s; from pathlib import Path as _P
_s.path.insert(0, str(_P(__file__).resolve().parents[2] / "scripts" / "lib")); import dotopia  # noqa: E401,F401  job lock (T03)

import json
import sys
from pathlib import Path

import bpy
import numpy as np

FRAMING = {"sphere_bare": (0.0, 1.4), "sphere": (0.03, 1.7), "bunny": (0.15, 1.85)}  # (centre_z, ortho)
REGIONS = {"core": (0.0, -0.45, 0.16), "lit": (-0.50, 0.50, 0.12), "shadow": (0.45, -0.50, 0.12)}
GRAIN = (-0.10, -0.30, 0.22)
R = 0.5


def load(path):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    px = np.empty(w * h * img.channels, np.float32)
    img.pixels.foreach_get(px)
    a = px.reshape(h, w, img.channels)[::-1, :, :3].astype(float)  # row 0 = top, sRGB values
    bpy.data.images.remove(img)
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)  # -> linear


def body_px(framing, res):
    cz, ortho = FRAMING[framing]
    return res / 2, res / 2 + cz / ortho * res, R / ortho * res   # cx, cy (row, from top), radius px


def mask(shape, cx, cy, rad, x, y, r):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    return (xx - (cx + x * rad)) ** 2 + (yy - (cy - y * rad)) ** 2 <= (r * rad) ** 2


def lum(a):
    return a @ np.array([0.2126, 0.7152, 0.0722])


def blur(L, s=3):
    k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2)
    k /= k.sum()
    out = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, L)
    return np.apply_along_axis(lambda c: np.convolve(c, k, "same"), 0, out)


def stats(path, framing):
    a = load(path)
    cx, cy, rad = body_px(framing, a.shape[1])
    L = lum(a)
    out = {}
    for n, (x, y, r) in REGIONS.items():
        m = mask(L.shape, cx, cy, rad, x, y, r)
        out[f"L_{n}"] = float(L[m].mean())
        if n == "core":
            rgb = a[m]
            out["chroma_core"] = float(np.abs(rgb - rgb.mean(1, keepdims=True)).mean())
            out["rgb_core"] = rgb.mean(0).round(4).tolist()
    out["volume"] = (out["L_lit"] - out["L_shadow"]) / max(out["L_core"], 1e-6)
    m = mask(L.shape, cx, cy, rad, *GRAIN)
    hp = (L - blur(L))[m]
    out["grain"] = float(hp.std() / max(L[m].mean(), 1e-6))
    # shading profile for colour independence: luminance in the whole body disc, normalised
    disc = mask(L.shape, cx, cy, rad, 0.0, 0.0, 0.92)
    out["_profile"] = (L[disc] / max(L[disc].mean(), 1e-6))
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    spec = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    res = {}
    for name, s in spec["sets"].items():
        per = {c: stats(p, s["framing"]) for c, p in s["images"].items() if Path(p).exists()}
        cols = list(per)
        corr = {}
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                corr[f"{cols[i]}-{cols[j]}"] = float(np.corrcoef(per[cols[i]]["_profile"], per[cols[j]]["_profile"])[0, 1])
        res[name] = {"per_colour": {c: {k: v for k, v in d.items() if not k.startswith("_")} for c, d in per.items()},
                     "colour_correlation": corr, "min_correlation": min(corr.values()) if corr else None,
                     "grain_mean": float(np.mean([d["grain"] for d in per.values()])) if per else None,
                     "volume_mean": float(np.mean([d["volume"] for d in per.values()])) if per else None}
    for name, s in spec["sets"].items():
        ref = res.get(s.get("reference", ""), None)
        if not ref:
            continue
        ratios = {}
        for c, d in res[name]["per_colour"].items():
            r = ref["per_colour"].get(c)
            if r:
                ratios[c] = {"L_ratio": d["L_core"] / max(r["L_core"], 1e-6),
                             "chroma_ratio": d["chroma_core"] / max(r["chroma_core"], 1e-6)}
        res[name]["vs_reference"] = ratios
        if ratios:
            res[name]["L_ratio_mean"] = float(np.mean([v["L_ratio"] for v in ratios.values()]))
            res[name]["chroma_ratio_mean"] = float(np.mean([v["chroma_ratio"] for v in ratios.values()]))
            res[name]["L_ratio_spread"] = float(np.ptp([v["L_ratio"] for v in ratios.values()]))
    Path(argv[1]).write_text(json.dumps(res, indent=2), encoding="utf-8")
    for name, r in res.items():
        print("MATMETRIC", name, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                                             if k in ("min_correlation", "grain_mean", "volume_mean", "L_ratio_mean",
                                                      "chroma_ratio_mean", "L_ratio_spread")}))


main()
