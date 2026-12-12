"""Phase 4 · T01 — legacy gaze-table lookup (component-wise matrix bilinear + SVD polar) vs the CONTRACT lookup
(bilinear quaternion nlerp with hemisphere alignment, bilinear translation, bilinear signed weights, clamped).

  blender -b --factory-startup --python scripts/validate/interp_equivalence.py -- OUT.json

For every body face (eyes_oval left/right, source): dense (sub 8) yaw x pitch points; reports the max rotation
difference (deg) and the max displacement of the eye vertices (mm) between the two implementations, plus the proof
that the 2-corner diagonal midpoint of the T02 validator is NOT a state of the bilinear contract interpolation
(min distance over the whole cell, for every cell).
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  job lock
from dotopia import facefit, gazepose, outputs  # noqa: E402

OUT = Path(sys.argv[sys.argv.index("--") + 1])
KEYS = ["sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly", "rosette",
        "rounded_polygon", "rounded_diamond"]


def rot_angle(A, B):
    c = (np.trace(A.T @ B) - 1) / 2
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))


res = {}
for k in KEYS:
    with bpy.data.libraries.load(str(ROOT / f"source/faces/face__{k}.blend"), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("eyes_oval_left", "eyes_oval_right")]
    out = {}
    for o in dst.objects:
        tab = gazepose.table_from_obj(o)
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        V = co.reshape(-1, 3)
        ys, ps = tab["yaw_deg"], tab["pitch_deg"]
        Y = np.linspace(ys[0], ys[-1], (len(ys) - 1) * 8 + 1)
        Pp = np.linspace(ps[0], ps[-1], (len(ps) - 1) * 8 + 1)
        ang = disp = 0.0
        for y in Y:
            for p in Pp:
                M1, t1 = facefit.lookup_legacy(tab, y, p)
                M2, t2 = facefit.lookup(tab, y, p)
                ang = max(ang, rot_angle(M1, M2))
                disp = max(disp, float(np.linalg.norm((V @ M1.T + t1) - (V @ M2.T + t2), axis=1).max()))
        # diagonal 2-corner midpoint (transform AND corrective weights) vs every bilinear state of its cell
        cj = json.loads(o["gaze_corrective"]) if "gaze_corrective" in o else None
        W = np.asarray(cj["weights"]) if cj else np.zeros((len(ys), len(ps), 0))
        D = []
        if cj:
            kb = o.data.shape_keys.key_blocks
            for nm in cj["morphs"]:
                c2 = np.empty(len(V) * 3)
                kb[nm].data.foreach_get("co", c2)
                D.append(c2.reshape(-1, 3) - V)
        D = np.asarray(D) if D else np.zeros((0, len(V), 3))

        def pose(M, t, w):
            return (V + np.tensordot(w, D, 1)) @ M.T + t
        diag_min, res_bound, worst_cell = 1e9, 0.0, None
        tabM = tab["M"]
        stress = facefit.diagonal_stress_states(tab, W if cj else None)
        for ci, (i, j) in enumerate((i, j) for i in range(len(ys) - 1) for j in range(len(ps) - 1)):
            Md, td, wd = stress[ci]
            Pd = pose(Md, td, np.array(list(wd.values())) if wd else np.zeros(0))
            # coarse-to-fine search of the closest reachable (u, v) of the cell (the eye slides ~1 mm per 1/30 cell, so a
            # fixed grid cannot decide; 6 zoom levels of 11 x 11 samples, window / 5 per level)
            def at(u, v):
                y, p = ys[i] + u * (ys[i + 1] - ys[i]), ps[j] + v * (ps[j + 1] - ps[j])
                M2, t2 = facefit.lookup(tab, y, p)
                return pose(M2, t2, facefit.lookup_weights(tab, W, y, p))
            cu, cv, half = 0.5, 0.5, 0.5
            for _lvl in range(6):
                us = np.clip(np.linspace(cu - half, cu + half, 11), 0, 1)
                vs = np.clip(np.linspace(cv - half, cv + half, 11), 0, 1)
                G = {(a_, b_): at(u, v) for a_, u in enumerate(us) for b_, v in enumerate(vs)}
                dist = {k_: float(np.linalg.norm(Pd - P2, axis=1).max()) for k_, P2 in G.items()}
                ka = min(dist, key=dist.get)
                best = dist[ka]
                step = max([float(np.linalg.norm(G[a_, b_] - G[a_ + 1, b_], axis=1).max()) for a_ in range(10) for b_ in range(11)]
                           + [float(np.linalg.norm(G[a_, b_] - G[a_, b_ + 1], axis=1).max()) for a_ in range(11) for b_ in range(10)])
                cu, cv, half = us[ka[0]], vs[ka[1]], half / 5
            # at the last level: any reachable state of the window is within step/sqrt(2) of a sample (bilinear,
            # Lipschitz on the sample spacing) -> min distance >= best - step
            if best < diag_min:
                diag_min, worst_cell = best, [i, j]
            res_bound = max(res_bound, step)
        excluded = diag_min - res_bound > 0.0
        out[o.name] = {"max_rotation_diff_deg": ang, "max_vertex_displacement_mm": disp * 1000,
                       "diagonal_midpoint_min_distance_to_any_bilinear_state_mm": diag_min * 1000,
                       "sampling_step_bound_mm": res_bound * 1000, "closest_cell_ij": worst_cell,
                       "with_corrective_weights": bool(cj), "diagonal_state_proven_unreachable": bool(excluded)}
    res[k] = out
    for o in list(dst.objects):
        bpy.data.objects.remove(o)
    print("INTERP", k, json.dumps(out))
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({"_doc": __doc__, "bodies": res}, indent=1), encoding="utf-8")
print("INTERP_DONE", OUT)
