"""Phase 3 · T02 — experiment: generic corrective gaze morphs (gaze_left/right/up/down) on top of the surface-slide
gaze table. Pure geometry (analytic SDF of the body), no scene changes.

  blender -b --factory-startup --python scripts/validate/gaze_corrective_experiment.py -- OUT_JSON [body ...]

Per eye: rest patch v (as build_face), per gaze grid state s the rigid table transform (M, t). The IDEAL corrective
delta (eye-local, i.e. BEFORE the bone transform, as a glTF morph) keeps every vertex at its rest clearance:
    delta_s = argmin | f(M (v + delta) + t) - f(v) |, solved by 3 Newton steps along the field normal.
Cardinal morphs = delta at (+-yaw_lim, 0) and (0, +-pitch_lim). A state is reconstructed as
    delta ~ a * delta_yawside + b * delta_pitchside   (+ optional corner morph c * delta_corner)
with weights from (i) a per-state least-squares table or (ii) an analytic drive w = |u|^p.
Metrics over the grid AND the half-step midpoints (bilinear renderer): float above nominal lift, deviation below
rest clearance (penetration side), edge-length distortion.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  job lock
from dotopia import bodies, conform, facefit  # noqa: E402

R = 0.5
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = Path(argv[0]) if argv else ROOT / "previews/phase-03-task-02/gaze_corrective/experiment.json"
KEYS = argv[1:] or ["rounded_triangle"]
FACES = json.loads((ROOT / "source/faces/faces.params.json").read_text(encoding="utf-8"))
EO = FACES["eyes_oval"]
CANDS = [(12.0, 8.0, 2.8), (12.0, 8.0, 0.0), (10.0, 7.0, 0.0), (8.0, 6.0, 0.0), (6.0, 4.0, 0.0), (4.0, 3.0, 0.0)]


def ideal_delta(f, v, c0, M, t, steps=3):
    d = np.zeros_like(v)
    for _ in range(steps):
        q = (v + d) @ M.T + t
        err = f(q) - c0
        n = conform.normals(f, q)
        d -= (n * err[:, None]) @ M          # world normal -> eye-local (M^T n), row form
    return d


def edges(faces):
    s = set()
    for fc in faces:
        for a, b in zip(fc, fc[1:] + fc[:1]):
            s.add((min(a, b), max(a, b)))
    return np.array(sorted(s))


def svd_avg(Ma, Mb):
    U, _, Vt = np.linalg.svd(0.5 * (Ma + Mb))
    return U @ Vt


def evaluate(f, v, c0, E, L0, states, mode):
    """states: list of (M, t, delta_total). Returns metrics."""
    fl, dv, dist = -1.0, 1.0, 0.0
    for M, t, d in states:
        q = (v + d) @ M.T + t
        c = f(q)
        fl = max(fl, float((c - EO["lift_m"]).max()))
        dv = min(dv, float((c - c0).min()))
        L = np.linalg.norm(q[E[:, 0]] - q[E[:, 1]], axis=1)
        dist = max(dist, float(np.abs(L / L0 - 1).max()))
    return {"mode": mode, "max_float_above_lift_m": round(fl, 6), "min_dev_below_rest_m": round(dv, 6),
            "max_edge_distortion": round(dist, 5)}


def run_eye(f, centre, yaw_face, lim):
    e = conform.oval_patch(f, centre, EO["width_R"] * R, EO["height_R"] * R, EO["lift_m"], 64, 6, None, yaw_face)
    v, E = e["verts"], edges(e["faces"])
    c0 = f(v)
    L0 = np.linalg.norm(v[E[:, 0]] - v[E[:, 1]], axis=1)
    tab = facefit.gaze_table(f, centre, lim[0], lim[1], 7, 5, yaw_face, lim[2])
    ys, ps, T = np.array(tab["yaw_deg"]), np.array(tab["pitch_deg"]), tab["M"]
    ny, np_ = len(ys), len(ps)
    iy0, ip0 = ny // 2, np_ // 2
    D = [[ideal_delta(f, v, c0, *T[i][j]) for j in range(np_)] for i in range(ny)]
    # yaw>0 = Rz(+yaw): eye centre moves to +x = character's LEFT (Blender, character faces -Y)
    card = {"gaze_left": D[-1][ip0], "gaze_right": D[0][ip0], "gaze_down": D[iy0][0], "gaze_up": D[iy0][-1]}
    corner = {}
    for (i, j), nm in (((ny - 1, np_ - 1), "left_up"), ((ny - 1, 0), "left_down"), ((0, np_ - 1), "right_up"), ((0, 0), "right_down")):
        a, b = card["gaze_left" if i else "gaze_right"], card["gaze_up" if j else "gaze_down"]
        corner[nm] = D[i][j] - a - b

    def side(i, j):
        a = card["gaze_left"] if ys[i] > 0 else card["gaze_right"]
        b = card["gaze_up"] if ps[j] > 0 else card["gaze_down"]
        return a, b

    # (i) least-squares weights per grid state
    W = np.zeros((ny, np_, 2))
    for i in range(ny):
        for j in range(np_):
            a, b = side(i, j)
            A = np.stack([a.ravel(), b.ravel()], 1)
            if ys[i] == 0:
                A[:, 0] = 0
            if ps[j] == 0:
                A[:, 1] = 0
            sol, *_ = np.linalg.lstsq(A, D[i][j].ravel(), rcond=None)
            W[i, j] = sol
    # (ii) analytic drive exponent from the cardinal rows
    us = np.abs(ys[ys != 0]) / lim[0]
    wy = np.array([W[i, ip0, 0] for i in range(ny) if ys[i] != 0])
    p_exp = float(np.polyfit(np.log(us), np.log(np.clip(wy, 1e-6, None)), 1)[0]) if len(us) > 2 else 1.0

    def drive(i, j, kind):
        if kind == "table":
            return W[i, j]
        if kind == "linear":
            return np.array([abs(ys[i]) / lim[0], abs(ps[j]) / lim[1]])
        return np.array([(abs(ys[i]) / lim[0]) ** p_exp, (abs(ps[j]) / lim[1]) ** p_exp])

    def corner_w(i, j):
        return (abs(ys[i]) / lim[0]) * (abs(ps[j]) / lim[1])

    def corner_d(i, j):
        if ys[i] == 0 or ps[j] == 0:
            return 0.0
        return corner[("left" if ys[i] > 0 else "right") + "_" + ("up" if ps[j] > 0 else "down")]

    def states(kind, use_corner=False):
        cell = {}
        for i in range(ny):
            for j in range(np_):
                a, b = side(i, j)
                w = drive(i, j, kind) if kind != "none" else np.zeros(2)
                d = w[0] * a + w[1] * b
                if use_corner:
                    d = d + corner_w(i, j) * corner_d(i, j)
                cell[i, j] = (T[i][j][0], T[i][j][1], d)
        out = list(cell.values())
        for i in range(ny):              # half steps: transforms averaged, morph deltas averaged (= weights averaged)
            for j in range(np_):
                for di, dj in ((1, 0), (0, 1), (1, 1)):
                    if i + di < ny and j + dj < np_:
                        A_, B_ = cell[i, j], cell[i + di, j + dj]
                        out.append((svd_avg(A_[0], B_[0]), 0.5 * (A_[1] + B_[1]), 0.5 * (A_[2] + B_[2])))
        return out

    res = [evaluate(f, v, c0, E, L0, states(k), k) for k in ("none", "linear", "power", "table")]
    res.append(evaluate(f, v, c0, E, L0, states("table", True), "table+corner"))
    res.append(evaluate(f, v, c0, E, L0, states("power", True), "power+corner"))
    mags = {k: round(float(np.linalg.norm(d, axis=1).max()), 6) for k, d in {**card, **corner}.items()}
    return {"limits": list(lim), "drive_exponent": round(p_exp, 3),
            "ls_weights_cardinal_yaw": [round(float(W[i, ip0, 0]), 4) for i in range(ny)],
            "ls_weights_cardinal_pitch": [round(float(W[iy0, j, 1]), 4) for j in range(np_)],
            "ls_weights_corner_ab": [round(float(x), 4) for x in W[-1, -1]],
            "delta_max_norm_m": mags, "results": res}


out = {}
for key in KEYS:
    f = bodies.field(key) if key != "sphere" else (lambda p: np.linalg.norm(p, axis=1) - R)
    fb = FACES["bodies"][key]
    ex, ez = fb["eye_centre_R"]
    out[key] = {}
    for lim in CANDS:
        tag = f"{lim[0]:g}/{lim[1]:g}/roll{lim[2]:g}"
        out[key][tag] = {s: run_eye(f, (sg * ex * R, ez * R), fb["face_yaw_deg"], lim) for s, sg in (("left", 1), ("right", -1))}
        best = {r["mode"]: r for r in out[key][tag]["left"]["results"]}
        print("GAZECORR", key, tag, {m: (r["max_float_above_lift_m"], r["min_dev_below_rest_m"], r["max_edge_distortion"])
                                      for m, r in best.items()}, "p=", out[key][tag]["left"]["drive_exponent"], flush=True)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
print("GAZECORR_DONE", OUT)
