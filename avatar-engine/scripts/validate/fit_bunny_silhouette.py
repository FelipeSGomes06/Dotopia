"""Fit the observable (frontal) ear parameters of body_bunny to the Pixie silhouette (Phase 2).

Front silhouette of the SDF computed exactly by orthographic ray marching in numpy (no render):
a pixel is inside if min_y f(x, y, z) < 0, 4x4 supersampled -> coverage at reference resolution.
Objective = 1 - IoU(coverage, reference body+ears mask) over pixels NOT occluded by the earcups.
Optimised (Nelder-Mead): per ear centre x/z, radii x/z, lean. Fixed (not observable): body depth,
ear depth position y, ear thickness, back tilt.  --write stores the result in body_bunny.params.json.
Runs with plain Python + numpy (Blender's Python):  blender -b --python ... -- [--write]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import bunny  # noqa: E402

M = np.load(ROOT / "docs/specifications/data/pixie_masks.npz")
REF, VALID = M["body_ears"].astype(float), M["valid"]
CX, CY, RPX = float(M["cx"]), float(M["cy"]), float(M["R"])
OUT_IMG = ROOT / "previews/phase-02-pixie/analysis/silhouette_fit.png"
KEYS = [("centre", 0), ("centre", 2), ("radii", 0), ("radii", 2), ("lean_deg", None)]


def coverage(params, ss=3):
    f = bunny.bunny_sdf(params)
    H, W = REF.shape
    o = (np.arange(ss) + 0.5) / ss - 0.5
    cols, rows = np.meshgrid(np.arange(W), np.arange(H))
    xs = ((cols[..., None, None] + o[None, None, None, :]) - CX) / RPX * bunny.R  # metres, body-local x
    zs = (CY - (rows[..., None, None] + o[None, None, :, None])) / RPX * bunny.R
    xs, zs = np.broadcast_arrays(xs, zs)
    pts = np.stack([xs.ravel(), zs.ravel()], 1)
    # only rays that can hit (bounding box) are marched
    hit = np.zeros(len(pts), bool)
    cand = (np.abs(pts[:, 0]) < 0.75) & (pts[:, 1] > -0.6) & (pts[:, 1] < 1.0)
    idx = np.nonzero(cand)[0]
    ys = np.linspace(-0.55, 0.55, 90)
    for s in range(0, len(idx), 20000):
        sel = idx[s:s + 20000]
        P = np.repeat(pts[sel], len(ys), 0)
        Q = np.stack([P[:, 0], np.tile(ys, len(sel)), P[:, 1]], 1)
        d = f(Q).reshape(len(sel), len(ys))
        hit[sel] = d.min(1) < 0
    return hit.reshape(H, W, ss, ss).mean((2, 3))


def iou(cov):
    a, b = cov[VALID] > 0.5, REF[VALID] > 0.5
    return (a & b).sum() / max((a | b).sum(), 1)


def pack(params):
    v = []
    for ear in params["ears"].values():
        for k, i in KEYS:
            v.append(ear[k] if i is None else ear[k][i])
    return np.array(v)


def unpack(params, v):
    p = json.loads(json.dumps(params))
    it = iter(v)
    for ear in p["ears"].values():
        for k, i in KEYS:
            if i is None:
                ear[k] = float(next(it))
            else:
                ear[k][i] = float(next(it))
    return p


def nelder_mead(fun, x0, step, iters=120):
    n = len(x0)
    pts = [x0] + [x0 + np.eye(n)[i] * step[i] for i in range(n)]
    vals = [fun(p) for p in pts]
    for _ in range(iters):
        o = np.argsort(vals)
        pts, vals = [pts[i] for i in o], [vals[i] for i in o]
        c = np.mean(pts[:-1], 0)
        xr = c + (c - pts[-1])
        fr = fun(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1])
            fe = fun(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = fun(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                pts = [pts[0]] + [pts[0] + 0.5 * (p - pts[0]) for p in pts[1:]]
                vals = [vals[0]] + [fun(p) for p in pts[1:]]
    i = int(np.argmin(vals))
    return pts[i], vals[i]


def save_overlay(cov, path):
    sys.path.insert(0, str(ROOT / "scripts" / "lib"))
    from dotopia import imageops
    H, W = REF.shape
    img = np.zeros((H, W, 3)) + 0.12
    a, b = cov > 0.5, REF > 0.5
    img[a & b] = [0.85, 0.85, 0.85]
    img[a & ~b] = [1.0, 0.35, 0.2]   # model only
    img[~a & b] = [0.2, 0.6, 1.0]    # reference only
    img[~VALID] *= 0.4
    big = np.repeat(np.repeat(img, 6, 0), 6, 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    imageops.save_png(big, path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    params = bunny.load_params()
    x0 = pack(params)
    base = iou(coverage(params))
    print("FIT_START", round(base, 4))
    if "--optimise" in argv:
        step = np.array([0.04, 0.04, 0.03, 0.04, 4.0] * len(params["ears"]))
        best, val = nelder_mead(lambda v: 1 - iou(coverage(unpack(params, v), ss=2)), x0, step,
                                iters=int(argv[argv.index("--iters") + 1]) if "--iters" in argv else 100)
        params = unpack(params, best)
    cov = coverage(params)
    res = iou(cov)
    save_overlay(cov, OUT_IMG)
    print("FIT_RESULT", json.dumps({"iou_valid": round(res, 4), "ears": params["ears"]}))
    if "--write" in argv:
        p0 = bunny.load_params()
        p0["ears"] = {k: {kk: (np.round(vv, 4).tolist() if isinstance(vv, (list, float)) else vv) for kk, vv in e.items()}
                      for k, e in params["ears"].items()}
        bunny.PARAMS_PATH.write_text(json.dumps(p0, indent=2, ensure_ascii=False), encoding="utf-8")
        print("WROTE", bunny.PARAMS_PATH)


main()
