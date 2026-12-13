"""Accessory shading metrics from paired renders (image + *_mask.png): luminance statistics on the
accessory pixels only (linear Rec.709).  lum_p95_p05 = rounded-volume / highlight readability,
lum_mean = overall darkness (must stay dark: no global brightening of black).

  blender -b --factory-startup --python scripts/validate/accessory_metrics.py -- OUT.json before=<dir> after=<dir> [views=zoom_front,three_quarter]
"""
from __future__ import annotations
import sys as _s; from pathlib import Path as _P
_s.path.insert(0, str(_P(__file__).resolve().parents[2] / "scripts" / "lib")); import dotopia  # noqa: E401,F401  job lock (T03)

import json
import sys
from pathlib import Path

import bpy
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(A[0])
kv = dict(x.split("=", 1) for x in A[1:])
VIEWS = kv.get("views", "zoom_front,three_quarter").split(",")


def load(p):
    im = bpy.data.images.load(str(p))
    w, h = im.size
    px = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(px)
    a = px.reshape(h, w, im.channels)[:, :, :3].astype(float)
    bpy.data.images.remove(im)
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def stats(d):
    res = {}
    for v in VIEWS:
        img, msk = Path(d).resolve() / f"{v}.png", Path(d).resolve() / f"{v}_mask.png"
        L = load(img) @ np.array([0.2126, 0.7152, 0.0722])
        m = load(msk).mean(2) > 0.9
        # erode 2 px (drop antialiased silhouette pixels that mix in the body/background)
        for _ in range(2):
            m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
        x = L[m]
        res[v] = {"pixels": int(m.sum()), "lum_mean": float(x.mean()), "lum_p05": float(np.percentile(x, 5)),
                  "lum_p95": float(np.percentile(x, 95)), "lum_p99": float(np.percentile(x, 99)),
                  "lum_p95_p05": float(np.percentile(x, 95) - np.percentile(x, 5))}
    agg = {k: float(np.mean([r[k] for r in res.values()])) for k in ("lum_mean", "lum_p95_p05", "lum_p99")}
    return {**agg, "views": res}


out = {"before": stats(kv["before"]), "after": stats(kv["after"])}
OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
print("ACC_METRICS", json.dumps({k: {kk: round(vv, 4) for kk, vv in v.items() if kk != "views"} for k, v in out.items()}))
