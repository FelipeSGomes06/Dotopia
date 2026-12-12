"""Phase 4 · T01 — facial stability at SMALL projected sizes, v2: VISIBLE-SURFACE IDENTIFICATION MASK.

  blender -b --factory-startup <composite.blend> --python scripts/validate/face_small_size_mask.py -- OUT_DIR
        [--sizes 32,64,128] [--views front,three_quarter] [--frames 38:54,103:130,266:293]
        [--control none|missing|flicker|fragmented] [--remeasure]

--remeasure: no rendering; re-measure the beauty/mask PNGs already in OUT_DIR (same cameras / frames). Used on
2026-12-11 after the noise-floor fix below, so finished renders were not repeated.
Noise floor (fix 2026-12-11): 8-bit PNG output is dithered by default (render.dither_intensity = 1), which put ~1 LSB
of noise on every mask pixel; summed over the image it reached 0.07 / 0.27 / 1.08 px at 32 / 64 / 128 px, the same
order as the closed line, and the negative control 'missing' PASSED (cov = ref = noise). Now dither = 0 and mask
values <= MASK_FLOOR (2/255, sRGB-encoded) count as 0. Thresholds unchanged.

Why v2: the T02 metric estimated the feature coverage from the BEAUTY luminance of an eye window
(m = sum(clip((Lbody - L) / (Lbody - Leye), 0, 1)), Lbody = 90th percentile of the window). Body shading (the
matcap highlight of the rounded polygon in the 3/4 view: window baseline 8.7 px vs 1.9 px on the other eye) leaked
into that estimate. v2 renders, for every frame, a second pass of the SAME camera / samples / filter / seed in which
every surface is a flat emission ID colour: R = face parts of the character's left side, G = right side,
B = inner layer (pupil) of either side, body / accessories = opaque black. The body still occludes by depth, so the
mask is exactly the anti-aliased coverage of the VISIBLE face surface; it is independent of body colour and shading.
Face parts are found generically: runtime mesh objects named eyes_* / expr_* (side from _left / _right, layer from
the object's custom property face_layer, default 'shape').

Criteria (same thresholds as T02, measured on the mask; per size / view / mode):
  visible     : outside the blink windows cov >= 0.5 * cov(closed blink line, frame 43) — the face never disappears
  no_flicker  : no isolated dip cov(f) < 0.7 * min(cov(f-1), cov(f+1)) with cov(f-1), cov(f+1) >= 1 px
  separated   : on the segment between the two eye centres the summed mask R+G drops below 0.5 (gap)
  connected   : 128 px only: <= 1 component of >= 2 px (mask > 0.5) per side
Beauty render: still rendered and kept in the contact strips (visual inspection); per side an INFORMATIVE contrast
(mean beauty luminance of the body pixels around the eye / of the face pixels, both + 0.05) is reported, no gate.
Pupil coverage (B) is reported for two-layer styles (informative).
Controls (--control): missing (face parts hidden) must fail 'visible'; flicker (face parts hidden on isolated
frames) must fail 'no_flicker'; fragmented (a horizontal band of every eye removed) must fail 'connected' at 128 px.
Writes OUT_DIR/small_size_mask.json and contact strips (beauty row over mask row).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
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
CONTROL = arg("--control", "none")
FRAMES = []
for part in arg("--frames", "38:54,103:130,266:293").split(","):
    a, b = (int(x) for x in part.split(":"))
    FRAMES += list(range(a, b + 1))
BLINK = [(40, 52), (300, 312)]
FLICKER_FRAMES = {110, 120, 280}          # control 'flicker': face hidden on these isolated frames
MASK_FLOOR = 2.0 / 255.0                   # sRGB-encoded mask values at or below this are dither noise (fix 2026-12-11)
REMEASURE = "--remeasure" in ARGV
FRAME_M = 1.6   # ortho scale (m): the body (1 m) covers S px when the image is round(1.6 * S) px


def face_parts():
    out = []
    for o in SC.objects:
        if o.type == "MESH" and o.name.endswith("_rt") and o.name.startswith(("eyes_", "expr_")):
            side = "left" if "_left" in o.name else "right"
            out.append((o, side, o.get("face_layer", "shape")))
    return out


def emission(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*rgb, 1.0)
    e.inputs["Strength"].default_value = 1.0
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def setup():
    SC.render.engine = "CYCLES"
    SC.cycles.device = "CPU"
    SC.cycles.use_denoising = False
    SC.view_settings.view_transform = "Standard"
    SC.render.image_settings.file_format = "PNG"
    SC.render.image_settings.color_mode = "RGBA"
    SC.render.film_transparent = True
    SC.render.dither_intensity = 0.0          # fix 2026-12-11: dither noise leaked into the summed mask coverage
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


def mask_materials():
    """beauty / mask material lists per visible mesh (slot order). Two-tone eyes (face_layers ['sclera', 'pupil'])
    get one ID per slot: the pupil slot adds B."""
    ids = {("left", False): (1, 0, 0), ("right", False): (0, 1, 0), ("left", True): (1, 0, 1), ("right", True): (0, 1, 1)}
    mats = {k: emission(f"mask_{k[0]}_{int(k[1])}", v) for k, v in ids.items()}
    black = emission("mask_black", (0, 0, 0))
    beauty, masked = {}, {}
    parts = {o.name: side for o, side, _ in face_parts()}
    for o in SC.objects:
        if o.type != "MESH":
            continue
        beauty[o.name] = [m for m in o.data.materials]
        if o.name in parts:
            layers = json.loads(o["face_layers"]) if "face_layers" in o else [o.get("face_layer", "shape")]
            masked[o.name] = [mats[(parts[o.name], ly == "pupil")] for ly in layers]
        else:
            masked[o.name] = [black] * max(1, len(o.data.materials))
    return beauty, masked


def apply_mats(table):
    for n, ms in table.items():
        matvariant.set_slots(SC.objects[n], ms)


def fragment_eyes():
    """control 'fragmented': remove a horizontal band (|v| < 22 % of the eye height) of every eye mesh."""
    for o, side, layer in face_parts():
        if not o.name.startswith("eyes_"):
            continue
        tv = Vector(o.get("blink_frame_tv", (0, 0, 1)))
        c = Vector(o.get("eye_centre_surface", (0, 0, 0)))
        bm = bmesh.new()
        bm.from_mesh(o.data)
        vs = [(v.co - c).dot(tv) for v in bm.verts]
        h = max(vs) - min(vs)
        cut = [f for f in bm.faces if abs(sum((v.co - c).dot(tv) for v in f.verts) / len(f.verts)) < 0.22 * h]
        bmesh.ops.delete(bm, geom=cut, context="FACES_ONLY")
        bm.to_mesh(o.data)
        bm.free()


def centre(objs):
    deps = bpy.context.evaluated_depsgraph_get()
    acc, n = Vector(), 0
    for o in objs:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        for v in me.vertices:
            acc += o.matrix_world @ v.co
            n += 1
        ev.to_mesh_clear()
    return acc / max(n, 1)


def camera(view):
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
    return cam


def load(path):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    im = px.reshape(h, w, 4)[::-1].astype(float)
    bpy.data.images.remove(img)
    return im


def lum(im):
    a = im[:, :, :3]
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return a @ np.array([0.2126, 0.7152, 0.0722])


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


def measure(beauty, mask, eye_px):
    """mask channels are linear emission values = AA coverage (Standard view transform, sRGB encoded PNG -> decode)."""
    m = mask[:, :, :3]
    m = np.where(m <= MASK_FLOOR + 1e-6, 0.0, m)      # dither noise floor (fix 2026-12-11)
    m = np.where(m <= 0.04045, m / 12.92, ((m + 0.055) / 1.055) ** 2.4)
    L = lum(beauty)
    A = beauty[:, :, 3]
    res = {}
    for side, ch in (("left", 0), ("right", 1)):
        cov = m[:, :, ch]
        face = cov > 0.5
        (cx, cy) = eye_px[side]
        r = 6 + int(0.02 * L.shape[0])
        yy, xx = np.mgrid[0:L.shape[0], 0:L.shape[1]]
        ring = ((yy - cy) ** 2 + (xx - cx) ** 2 <= r * r) & (m[:, :, :2].sum(2) < 0.02) & (A > 0.5)
        contrast = None
        if face.any() and ring.any():
            lf, lb = float(L[face].mean()), float(L[ring].mean())
            contrast = round((max(lf, lb) + 0.05) / (min(lf, lb) + 0.05), 3)
        res[side] = {"coverage_px": round(float(cov.sum()), 3),
                     "pupil_px": round(float((cov * m[:, :, 2]).sum()), 3),
                     "components": len(components(face)), "beauty_contrast": contrast}
    (lx, ly), (rx, ry) = eye_px["left"], eye_px["right"]
    n = max(2, int(math.dist((lx, ly), (rx, ry)) * 2))
    s = np.linspace(0.15, 0.85, n)
    xs, ys = lx + (rx - lx) * s, ly + (ry - ly) * s
    tot = m[:, :, 0] + m[:, :, 1]
    vals = [tot[min(max(int(round(y)), 0), tot.shape[0] - 1), min(max(int(round(x)), 0), tot.shape[1] - 1)]
            for x, y in zip(xs, ys)]
    res["separated"] = bool(min(vals) < 0.5)
    return res


def main():
    setup()
    if CONTROL == "fragmented":
        fragment_eyes()
    parts = face_parts()
    if CONTROL == "missing":
        for o, _, _ in parts:
            o.hide_render = True
    beauty_t, mask_t = mask_materials()
    sides = {s: [o for o, sd, _ in parts if sd == s and o.name.startswith("eyes_")] for s in ("left", "right")}
    results, fails = {}, []
    for view in VIEWS:
        cam = camera(view)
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
                    hide = CONTROL == "flicker" and fr in FLICKER_FRAMES
                    for o, _, _ in parts:
                        o.hide_render = hide or CONTROL == "missing"
                    ep = {}
                    for s in ("left", "right"):
                        v = world_to_camera_view(SC, cam, centre(sides[s]))
                        ep[s] = (v.x * res_px, (1 - v.y) * res_px)
                    pb, pm = OUT / f"{view}_{S}_{mode}_{tag}.png", OUT / f"{view}_{S}_{mode}_{tag}_mask.png"
                    if not (REMEASURE and pb.exists() and pm.exists()):
                        if REMEASURE:
                            raise SystemExit(f"REMEASURE_MISSING_PNG {pb.name}")
                        apply_mats(beauty_t)
                        SC.render.filepath = str(pb)
                        bpy.ops.render.render(write_still=True)
                        apply_mats(mask_t)
                        SC.render.filepath = str(pm)
                        bpy.ops.render.render(write_still=True)
                        apply_mats(beauty_t)
                    b, mk = load(pb), load(pm)
                    return measure(b, mk, ep), b, mk
                ref, _, _ = shoot(43, "ref_closed")
                for fr in FRAMES:
                    m, b, mk = shoot(fr, f"{fr:04d}")
                    series[fr] = m
                    strip.append((b, mk))
                cov = {s: np.array([series[f][s]["coverage_px"] for f in FRAMES]) for s in ("left", "right")}
                checks = {"visible": True, "no_flicker": True, "separated": True, "connected": True}
                detail = []
                for s in ("left", "right"):
                    for i, fr in enumerate(FRAMES):
                        inb = any(lo <= fr <= hi for lo, hi in BLINK)
                        if not inb and cov[s][i] < max(0.5 * ref[s]["coverage_px"], 1e-6):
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
                con = {s: [series[f][s]["beauty_contrast"] for f in FRAMES if series[f][s]["beauty_contrast"]] for s in ("left", "right")}
                results[key] = {"pass": ok, "checks": checks, "failures": detail[:40], "ref_closed": ref,
                                "coverage_px": {s: cov[s].round(3).tolist() for s in cov},
                                "coverage_min_px": {s: round(float(cov[s].min()), 3) for s in cov},
                                "pupil_px_min": {s: round(min(series[f][s]["pupil_px"] for f in FRAMES), 3) for s in cov},
                                "beauty_contrast_min": {s: (min(v) if v else None) for s, v in con.items()}}
                # contact strip: every 3rd frame, beauty row over mask row, nearest x(256 / S) upscale
                k = max(1, 256 // S)

                def up(t):
                    t = np.repeat(np.repeat(t, k, 0), k, 1)
                    return t[:, :, :3] * t[:, :, 3:4] + 0.10 * (1 - t[:, :, 3:4])
                tiles = [np.concatenate([up(b), up(mk)], 0) for b, mk in strip[::3]]
                cols = 12
                rows = [np.concatenate(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols])), 1)
                        for i in range(0, len(tiles), cols)]
                T = np.concatenate(rows, 0)
                H, Wd = T.shape[:2]
                o = bpy.data.images.new("strip", Wd, H, alpha=False)
                o.pixels.foreach_set(np.concatenate([T[::-1], np.ones((H, Wd, 1))], 2).astype(np.float32).ravel())
                o.filepath_raw = str(OUT / f"strip_{view}_{S}_{mode}.png")
                o.file_format = "PNG"
                o.save()
                bpy.data.images.remove(o)
                print("SMALLM", COMP["name"], CONTROL, key, "PASS" if ok else "FAIL", checks, detail[:6], flush=True)
    out = {"composition": COMP["name"], "control": CONTROL, "method": "visible-surface ID mask (v2, Phase 4 · T01)",
           "sizes_px_body": SIZES, "views": VIEWS, "frames": FRAMES,
           "face_parts": [[o.name, s, l] for o, s, l in parts],
           "modes": {"aa": "16 spp, filter 1.5 px", "hard": "1 spp, filter 0.01 px"},
           "mask_noise_floor_srgb": MASK_FLOOR, "remeasured_from_existing_png": REMEASURE,
           "criteria": __doc__.split("Criteria (")[1].split("Writes")[0].strip(),
           "pass": not fails, "failures": fails, "results": results}
    (OUT / "small_size_mask.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("SMALL_SIZE_MASK", COMP["name"], CONTROL, "PASS" if not fails else "FAIL", fails)


main()
