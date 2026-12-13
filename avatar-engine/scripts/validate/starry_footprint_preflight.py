# Phase 4 · T02 (2026-12-12) — Starry footprint preflight. Run with Blender's bundled Python (numpy), no Blender process:
#   <blender>/5.2/python/bin/python.exe scripts/validate/starry_footprint_preflight.py body[,body..]
"""footprint preflight (geometry only, no Blender): Starry vs Round per body and scale.
miss = outline points the front ray misses; cos = min front-facing normal over the footprint;
sag = max depth spread of the footprint about its best-fit plane (mm) -> curvature the eye must follow."""
import sys, json, math
sys.path.insert(0, "scripts/lib")
import numpy as np
from dotopia import bodies, conform, bunny
R = 0.5
fd = json.load(open("source/faces/faces.params.json", encoding="utf-8"))
def field(k):
    if k == "sphere":
        return lambda p: np.linalg.norm(np.atleast_2d(p), axis=1) - 0.5
    if k == "bunny":
        return bunny.bunny_sdf(bunny.load_params())
    return bodies.field(k)
def metrics(f, fb, sd, s, yaw):
    k = fb.get("eye_style_scale", 1.0) * s
    o = fb.get("style_offset_scale", 1.0)
    ex, ez = fb["eye_centre_R"]
    cx, cz = (ex + sd["dx_R"] * o) * R, (ez + sd["dz_R"] * o) * R
    w, h = sd["width_R"] * R * k, sd["height_R"] * R * k
    ne = sd.get("outline", {}).get("regions", [{}])[0].get("shape", {}).get("n_exp", 2.0)
    t = np.linspace(0, 2 * math.pi, 96, endpoint=False)
    c, sn = np.cos(t), np.sin(t)
    u = 0.5 * w * np.sign(c) * np.abs(c) ** (2 / ne); v = 0.5 * h * np.sign(sn) * np.abs(sn) ** (2 / ne)
    g = np.stack(np.meshgrid(np.linspace(-.5, .5, 9), np.linspace(-.5, .5, 9)), -1).reshape(-1, 2) * [w, h]
    pts = np.concatenate([np.stack([u, v], 1), g]) + [cx, cz]
    miss, P = 0, []
    for q in pts:
        try:
            P.append(conform.front_surface(f, [q], 0.0, yaw)[0])
        except ValueError:
            miss += 1
    if miss:
        return {"miss": miss}
    P = np.array(P); n = conform.normals(f, P)
    A = np.c_[P[:, 0], P[:, 2], np.ones(len(P))]
    coef = np.linalg.lstsq(A, P[:, 1], rcond=None)[0]
    res = P[:, 1] - A @ coef
    return {"miss": 0, "cos": round(float((-n[:, 1]).min()), 3), "sag_mm": round(float(np.ptp(res)) * 1e3, 1),
            "top_z": round(cz + 0.5 * h, 3)}
for b in sys.argv[1].split(","):
    fb = fd["bodies"][b]; f = field(b); yaw = fb.get("face_yaw_deg", 0.0)
    rr = metrics(f, fb, fd["eye_styles"]["eyes_round"], 1.0, yaw)
    out = {s: metrics(f, fb, fd["eye_styles"]["eyes_starry"], s, yaw) for s in (1.0, 0.9, 0.85, 0.8, 0.75, 0.7)}
    print(b, "ROUND", rr, "| STARRY", json.dumps(out))
