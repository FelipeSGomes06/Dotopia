"""Surface-slide gaze on the rig (Phase 3 · T01): eye bones driven by the per-eye gaze table stored on the
face objects (dotopia.facefit). Shared by compose_dotopia (animation clips) and render_avatar (static poses)."""
from __future__ import annotations

import json
import math

import numpy as np
from mathutils import Matrix

from . import facefit


def table_from_obj(obj):
    js = json.loads(obj["gaze_table"])
    M = []
    for row in js["transform_t_xyz_q_xyzw"]:
        r = []
        for tx, ty, tz, qx, qy, qz, qw in row:
            r.append((np.array(_qmat(qx, qy, qz, qw)), np.array([tx, ty, tz])))
        M.append(r)
    return {"yaw_deg": js["yaw_deg"], "pitch_deg": js["pitch_deg"], "M": M}


def _qmat(x, y, z, w):
    n = math.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def eye_object(scene_objects, side):
    """Phase 4 · T01: the SOURCE eye object of a side, any eye style (eyes_<style>_<side>, carries the gaze table)."""
    o = scene_objects.get(f"eyes_oval_{side}")
    if o is not None:
        return o
    return next((x for x in scene_objects if x.name.startswith("eyes_") and x.name.endswith(f"_{side}")
                 and "gaze_table" in x), None)


def tables(scene_objects):
    out = {}
    for side in ("left", "right"):
        o = eye_object(scene_objects, side)
        if o is not None and "gaze_table" in o:
            out[side] = table_from_obj(o)
    return out


def apply(arm, tabs, yaw, pitch, body_height):
    """Pose eye_left / eye_right so that the face parts follow the surface (eyes_gaze stays at rest)."""
    for side, tab in tabs.items():
        M, t = facefit.lookup(tab, yaw, pitch)
        T = Matrix.Identity(4)
        for i in range(3):
            for j in range(3):
                T[i][j] = float(M[i][j])
        h = np.array([0.0, 0.0, body_height])
        tt = t + h - M @ h                               # body space -> armature space (body centre at H)
        for i in range(3):
            T[i][3] = float(tt[i])
        bone = arm.data.bones[f"eye_{side}"]
        pb = arm.pose.bones[f"eye_{side}"]
        pb.rotation_mode = "QUATERNION"
        pb.matrix_basis = bone.matrix_local.inverted() @ T @ bone.matrix_local


def bake_keys(keys, step=2):
    """(frame, yaw, pitch) keys -> dense samples: smoothstep between keys (hold/move/hold like auto-clamped
    Bezier), one sample every `step` frames inside moves; holds keep only their end keys."""
    out = []
    for (f0, y0, p0), (f1, y1, p1) in zip(keys[:-1], keys[1:]):
        if (y0, p0) == (y1, p1):
            out.append((f0, y0, p0))
            continue
        for f in range(f0, f1, step):
            s = (f - f0) / (f1 - f0)
            s = s * s * (3 - 2 * s)
            out.append((f, y0 + (y1 - y0) * s, p0 + (p1 - p0) * s))
    out.append(keys[-1])
    return out


# ------------------------------------------------------------------ corrective gaze morphs (Phase 3 · T02)
def correctives(scene_objects):
    """side -> (table grid dict, weights (ny, np, k), [mesh objects carrying the gaze_corr_* shape keys])."""
    out = {}
    for side in ("left", "right"):
        o = eye_object(scene_objects, side)
        if o is None or "gaze_corrective" not in o:
            continue
        js = json.loads(o["gaze_corrective"])
        objs = [x for x in scene_objects if x.type == "MESH" and "gaze_corrective" in x and f"_{side}" in x.name
                and x.data.shape_keys]
        out[side] = ({"yaw_deg": js["yaw_deg"], "pitch_deg": js["pitch_deg"]}, np.asarray(js["weights"]), js["morphs"], objs)
    return out


def corrective_weights(corr, yaw, pitch):
    """side -> {morph: weight} (bilinear on the grid, like the transform table)."""
    return {side: dict(zip(names, facefit.lookup_weights(grid, W, yaw, pitch).tolist()))
            for side, (grid, W, names, _) in corr.items()}


def apply_correctives(corr, yaw, pitch):
    """Static pose: corrective weights for this gaze, split open / closed by the CURRENT expression weights."""
    for side, w in corrective_weights(corr, yaw, pitch).items():
        for o in corr[side][3]:
            kbs = o.data.shape_keys.key_blocks
            state = {k: kbs[k].value for k in ("blink", "relax_mid", "relax_line", "relax_vanish") if k in kbs}
            for nm, v in facefit.coupled(w, state).items():
                if nm in kbs:
                    kbs[nm].value = float(v)
