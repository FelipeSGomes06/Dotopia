"""Phase 3 · T02 — facial stability at SMALL projected sizes (Minecraft companions often cover few pixels).

  blender -b --factory-startup <composite.blend> --python scripts/validate/face_small_size.py -- OUT_DIR
        [--sizes 32,64,128] [--views front,three_quarter] [--frames 38:54,103:130,266:293]

Orthographic camera framed so that the BODY (1 m) covers S pixels on screen (S = 32 / 64 / 128). Two raster modes:
  aa     : 16 samples, Blackman-Harris 1.5 px (smooth, like a supersampled / MSAA renderer)
  hard   : 1 sample, filter 0.01 px (point sampling, like a renderer without anti-aliasing)
Runtime parts (variant B shading). Per eye window the FEATURE COVERAGE m = sum(clip((Lbody - L) / (Lbody - Leye), 0, 1))
(px of dark feature, sub-pixel aware) is measured; pixel connectivity is NOT used below 128 px (meaningless at a
few pixels). Criteria per size / view / mode:
  visible     : outside the blink windows m >= 0.5 * m(closed blink line) — the face never disappears
  no_flicker  : no isolated dip m(f) < 0.7 * min(m(f-1), m(f+1)) with m(f-1), m(f+1) >= 1 px
  separated   : the two eyes never merge (a body-coloured gap remains on the row between the eye centres)
  connected   : 128 px only, hard + aa: <= 1 component of >= 2 px per eye window (as the 512 px test)
Writes OUT_DIR/small_size.json and per size a contact strip PNG (nearest-neighbour upscale) for visual review.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  job lock
from dotopia import matvariant, outputs  # noqa: E402

ARGV = sys.argv[sys.argv.index("--") + 1:]
OUT = outputs.out_dir(Path(ARGV[0]).resolve())


def arg(n, d=None):
    return ARGV[ARGV.index(n) + 1] if n in ARGV else d


SC = bpy.context.scene
COMP = json.loads(SC["composition"])
SIZES = [int(x) for x in arg("--sizes", "32,64,128").split(",")]
VIEWS = arg("--views", "front,three_quarter").split(",")
FRAMES = []
for part in arg("--frames", "38:54,103:130,266:293").split(","):
    a, b = (int(x) for x in part.split(":"))
    FRAMES += list(range(a, b + 1))
BLINK = [(40, 52), (300, 312)]
LEYE = 0.018
FRAME_M = 1.6   # ortho scale (m): the body (1 m) covers S px when the image is round(1.6 * S) px


def setup():
    SC.render.engine = "CYCLES"
    SC.cycles.device = "CPU"
    SC.cycles.use_denoising = False
    SC.view_settings.view_transform = "Standard"
    SC.render.image_settings.file_format = "PNG"
    SC.render.image_settings.color_mode = "RGBA"
    SC.render.film_transparent = True
    bpy.data.collections["source"].hide_render = True
    bpy.data.collections["runtime"].hide_render = False
    bpy.data.collections["fur_shells"].hide_render = True
    for o in SC.objects:
        if o.name.startswith("acc_"):
            o.hide_render = True
        if o.type == "MESH" and matvariant.has_variants(o):
            matvariant.set_variant(o, "B")
    for n in ("light_key_sun", "light_softbox_glossy"):
        if n in bpy.data.objects:
            bpy.data.objects[n].hide_render = True


def centre(o):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    c = sum((o.matrix_world @ v.co for v in me.vertices), Vector()) / len(me.vertices)
    ev.to_mesh_clear()
    return c


def camera(view):
    eyes = [bpy.data.objects[f"eyes_oval_{s}_rt"] for s in ("left", "right")]
    body = [o for o in SC.objects if o.type == "MESH" and o.name.startswith("body_") and o.name.endswith("_rt")][0]
    SC.frame_set(1)
    bc = sum((body.matrix_world @ Vector(c) for c in body.bound_box), Vector()) / 8
    cd = bpy.data.cameras.new(f"small_{view}")
    cd.type = "ORTHO"
    cd.ortho_scale = FRAME_M
    cam = bpy.data.objects.new(f"small_{view}", cd)
    SC.collection.objects.link(cam)
    a = math.radians({"front": 0.0, "three_quarter": 35.0}[view])
    d = Vector((math.sin(a), -math.cos(a), 0.05)).normalized()
    cam.location = bc + d * 4.0
    cam.rotation_euler = (bc - cam.location).to_track_quat("-Z", "Y").to_euler()
    return cam, eyes


def lum(path):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    im = px.reshape(h, w, 4)[::-1].astype(float)
    bpy.data.images.remove(img)
    a = im[:, :, :3]
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return a @ np.array([0.2126, 0.7152, 0.0722]), im[:, :, 3], im


def components(mask, min_px=2):
    lab = np.zeros(mask.shape, int)
    sizes, n = [], 0
    for y, x in zip(*np.nonzero(mask)):
        if lab[y, x]:
            continue
        n += 1
        st, cnt = [(y, x)], 0
        lab[y, x] = n
        while st:
            cy, cx = st.pop()
            cnt += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n
                        st.append((yy, xx))
        sizes.append(cnt)
    return [s for s in sizes if s >= min_px]


def measure(path, eye_px, sep_px):
    L, A, im = lum(path)
    res = {}
    half = max(2, int(math.ceil(0.45 * sep_px)))
    covs = {}
    for side, (cx, cy) in eye_px.items():
        x0, x1 = max(0, int(cx - half)), min(L.shape[1], int(cx + half) + 1)
        y0, y1 = max(0, int(cy - half)), min(L.shape[0], int(cy + half) + 1)
        win, al = L[y0:y1, x0:x1], A[y0:y1, x0:x1]
        lb = np.percentile(win[al > 0.5], 90) if (al > 0.5).any() else 1.0
        cov = np.clip((lb - win) / max(lb - LEYE, 1e-3), 0, 1) * (al > 0.5)
        covs[side] = cov
        res[side] = {"coverage_px": round(float(cov.sum()), 3), "body_lum": round(float(lb), 4),
                     "components": len(components(cov > 0.5))}
    # separation: on the row(s) through the eye centres, the coverage minimum between the eyes stays < 0.5
    (lx, ly), (rx, ry) = eye_px["left"], eye_px["right"]
    xa, xb = sorted((int(round(lx)), int(round(rx))))
    yc = int(round(0.5 * (ly + ry)))
    rows = L[max(0, yc - 1):yc + 2, xa:xb + 1]
    lb = max(r["body_lum"] for r in res.values())
    cov_row = np.clip((lb - rows) / max(lb - LEYE, 1e-3), 0, 1).max(0)
    inner = cov_row[1:-1] if len(cov_row) > 2 else cov_row
    res["separated"] = bool(len(inner) and inner.min() < 0.5)
    return res, im


def main():
    setup()
    results, fails = {}, []
    for view in VIEWS:
        cam, eyes = camera(view)
        SC.camera = cam
        for S in SIZES:
            res_px = int(round(FRAME_M * S))
            SC.render.resolution_x = SC.render.resolution_y = res_px
            for mode in ("aa", "hard"):
                SC.cycles.samples = 16 if mode == "aa" else 1
                SC.cycles.filter_width = 1.5 if mode == "aa" else 0.01
                SC.cycles.seed = 0
                key = f"{view}:{S}:{mode}"
                series, strip = {}, []

                def shoot(fr, tag):
                    SC.frame_set(fr)
                    ep = {}
                    for s, e in zip(("left", "right"), eyes):
                        v = world_to_camera_view(SC, cam, centre(e))
                        ep[s] = (v.x * res_px, (1 - v.y) * res_px)
                    sep = math.dist(ep["left"], ep["right"])
                    p = OUT / f"{view}_{S}_{mode}_{tag}.png"
                    SC.render.filepath = str(p)
                    bpy.ops.render.render(write_still=True)
                    return measure(p, ep, sep)
                ref, _ = shoot(43, "ref_closed")
                for fr in FRAMES:
                    m, im = shoot(fr, f"{fr:04d}")
                    series[fr] = m
                    strip.append(im)
                cov = {s: np.array([series[f][s]["coverage_px"] for f in FRAMES]) for s in ("left", "right")}
                checks = {"visible": True, "no_flicker": True, "separated": True, "connected": True}
                detail = []
                for s in ("left", "right"):
                    for i, fr in enumerate(FRAMES):
                        inb = any(lo <= fr <= hi for lo, hi in BLINK)
                        if not inb and cov[s][i] < 0.5 * ref[s]["coverage_px"]:
                            checks["visible"] = False
                            detail.append(f"{fr}:{s}:vanish")
                        if 0 < i < len(FRAMES) - 1 and FRAMES[i - 1] == fr - 1 and FRAMES[i + 1] == fr + 1:
                            a_, b_ = cov[s][i - 1], cov[s][i + 1]
                            if min(a_, b_) >= 1.0 and cov[s][i] < 0.7 * min(a_, b_):
                                checks["no_flicker"] = False
                                detail.append(f"{fr}:{s}:flicker")
                        if S >= 128 and series[fr][s]["components"] > 1:
                            checks["connected"] = False
                            detail.append(f"{fr}:{s}:frag")
                for fr in FRAMES:
                    if not series[fr]["separated"]:
                        checks["separated"] = False
                        detail.append(f"{fr}:merged")
                if S < 128:
                    checks["connected"] = None
                ok = all(v is not False for v in checks.values())
                if not ok:
                    fails.append(key)
                results[key] = {"pass": ok, "checks": checks, "failures": detail[:40], "ref_closed": ref,
                                "coverage_px": {s: cov[s].round(3).tolist() for s in cov},
                                "coverage_min_px": {s: round(float(cov[s].min()), 3) for s in cov}}
                # contact strip: every 3rd frame, nearest x(256 / S) upscale
                k = max(1, 256 // S)
                tiles = [np.repeat(np.repeat(t, k, 0), k, 1) for t in strip[::3]]
                cols = 12
                rows = [np.concatenate(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols])), 1)
                        for i in range(0, len(tiles), cols)]
                T = np.concatenate(rows, 0)
                T = T[:, :, :3] * T[:, :, 3:4] + 0.10 * (1 - T[:, :, 3:4])
                H, Wd = T.shape[:2]
                o = bpy.data.images.new("strip", Wd, H, alpha=False)
                o.pixels.foreach_set(np.concatenate([T[::-1], np.ones((H, Wd, 1))], 2).astype(np.float32).ravel())
                o.filepath_raw = str(OUT / f"strip_{view}_{S}_{mode}.png")
                o.file_format = "PNG"
                o.save()
                bpy.data.images.remove(o)
                print("SMALL", COMP["name"], key, "PASS" if ok else "FAIL", checks, detail[:6], flush=True)
    out = {"composition": COMP["name"], "sizes_px_body": SIZES, "views": VIEWS, "frames": FRAMES,
           "modes": {"aa": "16 spp, filter 1.5 px", "hard": "1 spp, filter 0.01 px"},
           "criteria": __doc__.split("Criteria per size / view / mode:")[1].split("Writes")[0].strip(),
           "pass": not fails, "failures": fails, "results": results}
    (OUT / "small_size.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("SMALL_SIZE", COMP["name"], "PASS" if not fails else "FAIL", fails)


main()
