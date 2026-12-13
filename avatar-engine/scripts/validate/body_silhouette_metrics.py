"""Front-silhouette correspondence for the Batch I bodies (Phase 3 · T01).

For every new body: front orthographic silhouette of the SOURCE and RUNTIME meshes (BVH ray casts on a grid),
IoU source<->runtime, and IoU of each against the ORIGINAL reference icon (ref_02), aligned by centroid at the
icon's scale (sphere icon diameter = 1 m). Also side / top silhouettes (no reference: reported, not compared).
Writes previews/phase-03-bodies/validation/silhouette_metrics.json and overlay PNGs
previews/phase-03-bodies/silhouette/<key>_overlay.png (reference = grey fill, runtime = red outline,
source = green outline), used by the reference comparison sheets.

  blender -b --factory-startup --python scripts/validate/body_silhouette_metrics.py [-- --bodies k1,k2]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  (job lock)
from dotopia import outputs  # noqa: E402  T02 output isolation

ANALYSIS = json.loads((ROOT / "docs/specifications/data/body_batch1_analysis.json").read_text(encoding="utf-8"))
for _B2 in (ROOT / "docs/specifications/data/body_batch2_analysis.json",    # Phase 3 · T03 (Batch II icons)
            ROOT / "docs/specifications/data/body_batch3_analysis.json"):   # Phase 3 · T04 (Batch III icons)
    if _B2.exists():
        ANALYSIS["bodies"].update(json.loads(_B2.read_text(encoding="utf-8"))["bodies"])
OUT = outputs.PREVIEWS / "validation/silhouette_metrics.json"
VIS = outputs.PREVIEWS / "silhouette"
SPHERE_PX = ANALYSIS["scale_reference_sphere_icon"]["width_px"]
REF_IMG = ROOT / "references/original/ref_02_editor_shape_tab_sphere_white.png"


def load_mesh(key, rt):
    name = f"body_{key}_rt" if rt else f"body_{key}"
    with bpy.data.libraries.load(str(ROOT / f"source/bodies/body_{key}.blend"), link=False) as (s, d):
        d.meshes = [name]
    me = d.meshes[0]
    v = [tuple(x.co) for x in me.vertices]
    p = [tuple(x.vertices) for x in me.polygons]
    bpy.data.meshes.remove(me)
    return BVHTree.FromPolygons(v, p), np.array(v)


def silhouette(bvh, plane, half=0.75, n=401):
    """Boolean grid (rows = up axis, top first)."""
    s = np.linspace(-half, half, n)
    m = np.zeros((n, n), bool)
    for i, up in enumerate(s[::-1]):
        for j, a in enumerate(s):
            if plane == "front":   # look along +y
                o, d = Vector((a, -2.0, up)), Vector((0, 1, 0))
            elif plane == "side":  # look along -x (character's left side)
                o, d = Vector((2.0, a, up)), Vector((-1, 0, 0))
            else:                  # top: look down
                o, d = Vector((a, -up, 2.0)), Vector((0, 0, -1))
            m[i, j] = bvh.ray_cast(o, d)[0] is not None
    return m, s


def iou(a, b):
    return float((a & b).sum() / max((a | b).sum(), 1))


def icon_alpha(box):
    im = bpy.data.images.load(str(REF_IMG))
    w, h = im.size
    ch = im.channels
    px = np.empty(w * h * ch, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    A = px.reshape(h, w, ch)[::-1, :, :3].astype(float)
    x0, y0, x1, y1 = box
    c = A[y0:y1, x0:x1]
    border = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    d = np.linalg.norm(c - np.median(border, 0), axis=2)
    return np.clip(d / np.percentile(d, 99), 0, 1)


def ref_mask_on_grid(key, s):
    """Reference icon alpha resampled onto the metric grid, centroid at the origin."""
    icon = ANALYSIS["bodies"][f"body_{key}"][0]
    a = icon_alpha(icon["box"])
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    cx, cy = (xs * a).sum() / a.sum(), (ys * a).sum() / a.sum()
    up, side = np.meshgrid(s[::-1], s, indexing="ij")
    px = cx + side * SPHERE_PX
    py = cy - up * SPHERE_PX
    ok = (px >= 0) & (px < a.shape[1] - 1) & (py >= 0) & (py < a.shape[0] - 1)
    x0, y0 = np.clip(px.astype(int), 0, a.shape[1] - 2), np.clip(py.astype(int), 0, a.shape[0] - 2)
    fx, fy = px - x0, py - y0
    v = (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy
         + a[y0 + 1, x0 + 1] * fx * fy)
    return (v > 0.5) & ok


def centroid_align(m, s):
    ys, xs = np.nonzero(m)
    return float(s[::-1][ys].mean()), float(s[xs].mean())


def outline(m):
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    return e


def shift(m, du, dx, s):
    step = s[1] - s[0]
    return np.roll(np.roll(m, int(round(du / step)), 0), -int(round(dx / step)), 1)


def save_overlay(path, ref, src, rt):
    h, w = ref.shape
    img = np.ones((h, w, 4), np.float32)
    img[:, :, :3] = 0.12
    img[ref, :3] = 0.55
    for m, col in ((outline(src), (0.25, 0.95, 0.35)), (outline(rt), (1.0, 0.25, 0.2))):
        img[m, :3] = col
    im = bpy.data.images.new(path.stem, w, h)
    im.pixels.foreach_set(img[::-1].ravel())
    im.filepath_raw = str(path)
    im.file_format = "PNG"
    im.save()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    keys = argv[argv.index("--bodies") + 1].split(",") if "--bodies" in argv else ["capsule", "rounded_triangle", "flower"]
    res = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    VIS.mkdir(parents=True, exist_ok=True)
    for key in keys:
        (bs, vs), (br, vr) = load_mesh(key, False), load_mesh(key, True)
        r = {}
        fs, s = silhouette(bs, "front")
        fr, _ = silhouette(br, "front")
        ref = ref_mask_on_grid(key, s)
        # body origin = centroid of the front silhouette by construction; re-centre all masks on their centroid
        cu, cx = centroid_align(fs, s)
        ru, rx = centroid_align(ref, s)
        ref_c = shift(ref, cu - ru, cx - rx, s)
        r["front_iou_source_runtime"] = iou(fs, fr)
        r["front_iou_source_reference"] = iou(fs, ref_c)
        r["front_iou_runtime_reference"] = iou(fr, ref_c)
        step = s[1] - s[0]
        for nm, m in (("source", fs), ("runtime", fr), ("reference", ref_c)):
            ys, xs = np.nonzero(m)
            r[f"front_bbox_m_{nm}"] = [round(float((xs.max() - xs.min() + 1) * step), 4), round(float((ys.max() - ys.min() + 1) * step), 4)]
        for plane in ("side", "top"):
            a, _ = silhouette(bs, plane)
            b, _ = silhouette(br, plane)
            r[f"{plane}_iou_source_runtime"] = iou(a, b)
            ys, xs = np.nonzero(a)
            r[f"{plane}_bbox_m_source"] = [round(float((xs.max() - xs.min() + 1) * step), 4), round(float((ys.max() - ys.min() + 1) * step), 4)]
        r["grid_step_m"] = float(step)
        save_overlay(VIS / f"{key}_overlay.png", ref_c, fs, fr)
        res[key] = r
        print("SILHOUETTE", key, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=2), encoding="utf-8")


main()
