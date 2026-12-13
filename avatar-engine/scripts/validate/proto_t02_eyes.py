"""Phase 4 · T02 prototype (Stage B): eye patches of the given styles on one body, flat front-projected raster of the
open / half (linear) / closed / zero states, colour per face layer, plus triangle counts and quality numbers.
No build, no morph fitting: checks the generator (conform.outline_patch / eye_patch) quickly.

  blender -b --factory-startup --python scripts/validate/proto_t02_eyes.py -- OUT.png BODY style1,style2,... [rt]
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
src = (ROOT / "scripts/generate/avatar_components.py").read_text(encoding="utf-8")
src = src[:src.rfind("\nmain()")]
sys.argv = [sys.argv[0]]  # keep the module's argv parsing quiet
ns = {"__name__": "avatar_components_proto", "__file__": str(ROOT / "scripts/generate/avatar_components.py")}
exec(compile(src, "avatar_components.py", "exec"), ns)
args = ARGS = __import__("os").environ.get("PROTO_ARGS", "").split("|")
out, body, styles = args[0], args[1], args[2].split(",")
rt = len(args) > 3 and args[3] == "rt"

faces_def = ns["load_json"](ns["FACE_JSON"], ns["DEFAULT_FACES"])
fb = faces_def["bodies"][body]
R = ns["R"]
if body == "sphere":
    f = ns["sphere_f"]
elif body == "bunny":
    f = ns["bunny"].bunny_sdf(ns["bunny"].load_params())
else:
    f = ns["bodies"].field(body)

PX = 360
COL = {0: (0.13, 0.13, 0.13), 1: (0.13, 0.13, 0.13)}
BG = (0.93, 0.80, 0.80)


def raster(V2, faces, layer, light0, img, ox, oy, scale):
    """flat fill of triangles (painter by depth not needed: planar front patch); later faces paint over."""
    order = np.argsort([0 if light0 and lay == 0 else 1 for lay in layer], kind="stable")
    for i in order:
        tri = V2[faces[i]] * scale + np.array([ox, oy])
        lay = layer[i]
        c = (0.96, 0.96, 0.95) if (light0 and lay == 0) else (0.13, 0.13, 0.13)
        x0, y0 = np.floor(tri.min(0)).astype(int)
        x1, y1 = np.ceil(tri.max(0)).astype(int)
        if x1 < 0 or y1 < 0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        a, b, cc = tri
        d = (b[1] - cc[1]) * (a[0] - cc[0]) + (cc[0] - b[0]) * (a[1] - cc[1])
        if abs(d) < 1e-12:
            continue
        l1 = ((b[1] - cc[1]) * (xs - cc[0]) + (cc[0] - b[0]) * (ys - cc[1])) / d
        l2 = ((cc[1] - a[1]) * (xs - cc[0]) + (a[0] - cc[0]) * (ys - cc[1])) / d
        m = (l1 >= 0) & (l2 >= 0) & (1 - l1 - l2 >= 0)
        yy, xx = np.nonzero(m)
        yy, xx = yy + y0, xx + x0
        ok = (yy >= 0) & (yy < img.shape[0]) & (xx >= 0) & (xx < img.shape[1])
        img[yy[ok], xx[ok]] = c


rows = []
info = {}
for style in styles:
    eo = ns["style_params"](faces_def, fb, style)
    ex, ez = eo["centre_R"]
    segs, rings = (eo["rt_mesh"] if rt else (64, 6))
    e = ns["eye_patch_m"](f, (ex * R, ez * R), eo, eo["lift_runtime_m"] if rt else eo["lift_m"], segs, rings,
                          fb["face_yaw_deg"], 1)
    faces, layer = [], []
    for fc, lay in zip(e["faces"], e["layer"]):      # quads / n-gons -> fan triangles (same layer)
        for q in range(1, len(fc) - 1):
            faces.append([fc[0], fc[q], fc[q + 1]])
            layer.append(lay)
    faces = np.asarray(faces)
    two = len(eo["layers"]) > 1
    c0 = np.array([ex * R, ez * R])
    states = {"open": e["verts"], "half": 0.5 * (e["verts"] + e["blink"]), "closed": e["blink"],
              "zero": e["zero"]}
    if __import__("os").environ.get("PROTO_HALF"):   # half-blink candidates (flat front view)
        c_ = e["centre_lifted"]
        t_u, t_v, n_ = e["frame"]
        V0, VC = e["verts"], e["blink"]
        mid = 0.5 * (V0 + VC)
        eoT01 = dict(eo, closed_depth_m=0.0)
        eT01 = ns["eye_patch_m"](f, (ex * R, ez * R), eoT01, eo["lift_m"], segs, rings, fb["face_yaw_deg"], 1)
        u0 = (V0 - c_) @ t_u
        uc = (VC - c_) @ t_u
        def sq(k):
            return mid + np.outer((u0 + k * (uc - u0)) - (mid - c_) @ t_u, t_u)
        lid = ns["half_lid_target"](e, eo)
        states = {"open": V0, "A_T01_linear": 0.5 * (eT01["verts"] + eT01["blink"]), "B_T02_linear": mid,
                  "C_squash_k0.2": sq(0.2), "D_squash_k0": sq(0.0), "E_lid_l0.3": mid + 0.3 * (lid - mid),
                  "F_lid_l1": lid, "closed": VC}
    span = max(eo["width_R"], eo["height_R"]) * R * 1.25
    scale = PX / span
    row = np.zeros((PX, PX * len(states), 3)) + BG
    for j, (nm, P) in enumerate(states.items()):
        V2 = np.stack([P[:, 0] - c0[0], -(P[:, 2] - c0[1])], 1)
        raster(V2, faces, layer, two, row, PX * j + PX / 2, PX / 2, scale)
    rows.append(row)
    # quality: min triangle angle, behind-depth of the closed sclera, triangle count
    P = e["verts"]
    ang = []
    for t in faces:
        a, b, c = P[t]
        for p0, p1, p2 in ((a, b, c), (b, c, a), (c, a, b)):
            u, v = p1 - p0, p2 - p0
            ang.append(math.degrees(math.acos(np.clip(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-30), -1, 1))))
    beh = e.get("behind")
    info[style] = {"tris": int(len(faces)), "verts": int(len(P)), "layers": {str(k): int(layer.count(k)) for k in set(layer)},
                   "min_angle_deg": round(min(ang), 2), "p1_angle_deg": round(float(np.percentile(ang, 1)), 2),
                   "closed_behind_verts": int(beh.sum()) if beh is not None else 0,
                   "lift_err_open_mm": round(float(np.abs(f(P) - (eo["lift_runtime_m"] if rt else eo["lift_m"])).max()) * 1000, 4),
                   "closed_front_minus_behind_mm": (round(float(np.median(f(e["blink"][~beh])) - np.median(f(e["blink"][beh]))) * 1000, 4)
                                                    if beh is not None and beh.any() and (~beh).any() else None),
                   "size_mm": [round(float(np.ptp(P[:, 0])) * 1000, 1), round(float(np.ptp(P[:, 2])) * 1000, 1)]}
    print("PROTO", style, json.dumps(info[style]), flush=True)

img = np.concatenate(rows, 0)
H, W = img.shape[:2]
im = bpy.data.images.new("proto", W, H)
im.pixels.foreach_set(np.concatenate([img[::-1], np.ones((H, W, 1))], 2).astype(np.float32).ravel())
im.filepath_raw = out
im.file_format = "PNG"
im.save()
Path(out).with_suffix(".json").write_text(json.dumps(info, indent=1), encoding="utf-8")
print("PROTO_DONE", out)
