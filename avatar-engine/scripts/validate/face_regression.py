"""Render-based facial regression test (Phase 2 · T02): catches the T01 relax_in/relax_out fragmentation.

  blender -b --factory-startup <composite.blend> --python scripts/validate/face_regression.py -- OUT_DIR
        [--variant B|A] [--frames 40:52,105:128,268:291] [--views front,three_quarter,grazing] [--res 384]

For every frame and camera, renders the face (dark features on the body) and counts, per eye region, the
connected components of dark pixels (8-connectivity, >= MIN_PX px). Pass criteria per eye region:
  components <= 1         (a visible feature never splits into fragments)
  dark area   >= AREA_MIN of the closed-eye area at the same view (never disappears prematurely,
                          except in the blink-only window where the open eye legitimately thins)
Also usable on archived compositions (e.g. the T01 blend) to prove the test detects the old artifact.
"""
from __future__ import annotations
import sys as _s; from pathlib import Path as _P
_s.path.insert(0, str(_P(__file__).resolve().parents[2] / "scripts" / "lib")); import dotopia  # noqa: E401,F401  job lock (T03)

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ARGV = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(ARGV[0]).resolve()
from dotopia import matvariant, outputs  # noqa: E402
outputs.guard(OUT)                                     # T02: never write into sealed evidence
OUT.mkdir(parents=True, exist_ok=True)


def arg(n, d=None):
    return ARGV[ARGV.index(n) + 1] if n in ARGV else d


SC = bpy.context.scene
COMP = json.loads(SC["composition"])
VARIANT = arg("--variant", "B")
RES = int(arg("--res", 512))
VISIBLE_DEG = 72.0   # eyes whose surface normal is farther than this from the view direction are occluded by curvature
MIN_PX, AREA_MIN = 3, 0.6
DARK = 0.035   # linear luminance threshold: eye albedo (~0.01) vs body (>= 0.1 in the face region)


def setup():
    SC.render.engine = "CYCLES"
    SC.cycles.device = "CPU"
    SC.cycles.samples = int(arg("--samples", 8 if VARIANT == "B" else 24))   # T02: --samples / --seed for diagnosis only
    SC.cycles.seed = int(arg("--seed", 0))
    SC.cycles.use_denoising = VARIANT == "A"
    SC.render.resolution_x = SC.render.resolution_y = RES
    SC.view_settings.view_transform = "Standard"
    SC.render.image_settings.file_format = "PNG"
    SC.render.image_settings.color_mode = "RGBA"
    SC.render.film_transparent = True   # background must never count as a dark facial pixel
    src, rt = bpy.data.collections["source"], bpy.data.collections["runtime"]
    src.hide_render, rt.hide_render = VARIANT != "A", VARIANT != "B"
    bpy.data.collections["fur_shells"].hide_render = True
    for o in SC.objects:  # the test is about the face: accessories would enter the eye windows
        if o.name.startswith("acc_"):
            o.hide_render = True
    for o in SC.objects:
        if o.type == "MESH" and matvariant.has_variants(o):
            matvariant.set_variant(o, VARIANT)
    if VARIANT == "B":
        for n in ("light_key_sun", "light_softbox_glossy"):
            if n in bpy.data.objects:
                bpy.data.objects[n].hide_render = True
        SC.world = bpy.data.worlds.get("world_flat") or SC.world


def cameras():
    """front / three_quarter (35 deg) / grazing (68 deg) perspective close-ups of the face."""
    suffix = "_rt" if VARIANT == "B" else ""
    eyes = [next(o for o in bpy.data.objects if o.name.startswith("eyes_") and o.name.endswith(f"_{s}{suffix}"))
            for s in ("left", "right")]   # T01: any eye style (two-tone styles: the dark layer is what this test counts)
    c = sum((centre(e) for e in eyes), Vector()) / 2
    target = Vector((0.0, c.y, c.z))
    cams = {}
    for name, az in (("front", 0.0), ("three_quarter", 35.0), ("grazing", 68.0)):
        cd = bpy.data.cameras.new(f"regcam_{name}")
        cd.lens = 70
        cam = bpy.data.objects.new(f"regcam_{name}", cd)
        SC.collection.objects.link(cam)
        a = math.radians(az)
        d = Vector((math.sin(a), -math.cos(a), 0.05)).normalized()
        cam.location = target + d * 1.7
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cams[name] = cam
    return cams, eyes


def centre(e):
    """Eye window centre. Phase 4 · T02 fix: the eye's own centre on the surface ('eye_centre_surface', the anchor the
    closed line is built about) when the eye carries it; T01 used the vertex MEAN, which two-tone styles bias towards
    the dense, offset pupil disc (measured: grazing window 14 px above the closed line of the sphere Round eye -> the
    line was cut out of the window = false 'vanish'). Criteria unchanged."""
    if "eye_centre_surface" in e:
        return e.matrix_world @ Vector(tuple(e["eye_centre_surface"]))
    return e.matrix_world @ (sum((v.co for v in e.data.vertices), Vector()) / len(e.data.vertices))


def eye_regions(cam, eyes):
    """Pixel centre of each eye that faces the camera (normal within VISIBLE_DEG of the view ray)."""
    out = {}
    body = bpy.data.objects[[o.name for o in SC.objects if o.name.startswith("body_") and o.name.endswith("_rt")][0]]
    bc = body.matrix_world.translation
    for e in eyes:
        side = "left" if "_left" in e.name else "right"
        w = centre(e)
        n = (w - bc).normalized()
        p = world_to_camera_view(SC, cam, w)
        ALL_CENTRES[side] = (p.x * RES, (1 - p.y) * RES)   # window sizing uses both eyes, visible or not
        if math.degrees(n.angle((cam.matrix_world.translation - w).normalized())) > VISIBLE_DEG:
            continue
        out[side] = ALL_CENTRES[side]
    return out


ALL_CENTRES = {}


def load_lum(path):
    """Linear luminance; transparent (background) pixels -> +inf so they are never 'dark'."""
    img = bpy.data.images.load(str(path))
    w, h = img.size
    px = np.empty(w * h * img.channels, np.float32)
    img.pixels.foreach_get(px)
    ch = img.channels
    full = px.reshape(h, w, ch)[::-1].astype(float)
    bpy.data.images.remove(img)
    a = full[:, :, :3]
    alpha = full[:, :, 3] if ch == 4 else np.ones(a.shape[:2])
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    L = a @ np.array([0.2126, 0.7152, 0.0722])
    return np.where(alpha > 0.5, L, np.inf)


def components(mask):
    lab = np.zeros(mask.shape, int)
    n = 0
    sizes = []
    for y, x in zip(*np.nonzero(mask)):
        if lab[y, x]:
            continue
        n += 1
        stack, cnt = [(y, x)], 0
        lab[y, x] = n
        while stack:
            cy, cx = stack.pop()
            cnt += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n
                        stack.append((yy, xx))
        sizes.append(cnt)
    return [s for s in sizes if s >= MIN_PX]


def analyse(path, centres, half):
    L = load_lum(path)
    if len(ALL_CENTRES) == 2:  # window narrower than half the eye distance: never sees the neighbour feature
        (ax, ay), (bx, by) = ALL_CENTRES.values()
        half = min(half, 0.45 * ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5)
    res = {}
    for side, (cx, cy) in centres.items():
        x0, x1 = int(max(0, cx - half)), int(min(RES, cx + half))
        y0, y1 = int(max(0, cy - half * 0.8)), int(min(RES, cy + half * 0.8))
        comp = components(L[y0:y1, x0:x1] < DARK)
        if __import__("os").environ.get("FACE_REG_DEBUG"):
            print("FACE_REG_WINDOW", path.name, side, (x0, x1, y0, y1), len(comp), flush=True)
        res[side] = {"components": len(comp), "area_px": int(sum(comp))}
    return res


def frames_spec():
    spec = arg("--frames", "40:52,105:128,268:291")
    out = []
    for part in spec.split(","):
        a, b = (int(x) for x in part.split(":"))
        out += list(range(a, b + 1))
    return out


def main():
    setup()
    cams, eyes = cameras()
    views = arg("--views", "front,three_quarter,grazing").split(",")
    blink_windows = [(40, 52), (300, 312)]
    results, fails = {}, []
    for v in views:
        cam = cams[v]
        SC.camera = cam
        half = RES * 0.13
        # reference: closed-eye area at this view (blink fully closed, frame 40 + 3 in the showcase)
        SC.frame_set(43)
        p = OUT / f"{v}_ref_closed.png"
        SC.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        ref = analyse(p, eye_regions(cam, eyes), half)
        for fr in frames_spec():
            SC.frame_set(fr)
            p = OUT / f"{v}_{fr:04d}.png"
            SC.render.filepath = str(p)
            bpy.ops.render.render(write_still=True)
            a = analyse(p, eye_regions(cam, eyes), half)
            in_blink = any(lo <= fr <= hi for lo, hi in blink_windows)
            for side, r in a.items():
                if side not in ref:
                    continue
                r["fragmented"] = r["components"] > 1
                r["vanished"] = (not in_blink) and r["area_px"] < AREA_MIN * max(ref[side]["area_px"], 1)
                if r["fragmented"] or r["vanished"]:
                    fails.append(f"{v}:{fr}:{side}:{'frag' if r['fragmented'] else 'vanish'}")
            results[f"{v}:{fr}"] = a
    out = {"composition": COMP["name"], "variant": VARIANT, "frames": len(frames_spec()), "views": views,
           "dark_threshold_lin": DARK, "background_excluded_by_alpha": True, "visible_deg": VISIBLE_DEG, "accessories_hidden": True, "min_component_px": MIN_PX, "area_min_ratio": AREA_MIN,
           "pass": not fails, "failures": fails, "results": results}
    (OUT / "face_regression.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("FACE_REGRESSION", COMP["name"], VARIANT, "PASS" if not fails else "FAIL", len(fails), fails[:12])


main()
