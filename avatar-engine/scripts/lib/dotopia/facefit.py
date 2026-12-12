"""Facial clearance under COMBINED animation (Phase 3 · T01, asset-level fix of the T02 risk).

T02 measured a positive but thin clearance between runtime eyes and the runtime body in combined frames
(sphere 0.053 mm, bunny 0.099 mm): linear morph paths (blink) cut the curved / faceted surface, and the
rigid gaze rotation about a fitted pivot does not follow a non-spherical (or faceted) surface exactly.

Method — controlled adaptive lift, per vertex, verified state by state:
  1. enumerate the states a face vertex can reach: every morph path of the expression contract
     (eyes: blink 0->1, hide 0->1 at blink 1; stroke: vanish, line<->mid, mid->arc) sampled along the path,
     COMBINED with the gaze range (yaw x pitch grid inside the contract limits, both roll couplings)
  2. clearance of every vertex in every state against the field it is fitted to (analytic SDF for source,
     MeshSDF of the runtime triangles for runtime)
  3. deficit_i = max(0, target - min_state clearance_i); deficits are dilated + averaged over the 1-ring
     (smooth, never smaller than the raw deficit at a vertex after dilation) and added along the surface
     normal to the base AND every morph target (the morph deltas are unchanged -> expression shapes unchanged)
  4. repeat until min >= target (max 4 passes). Nominal lift elsewhere is untouched.
Positions body-local (Blender axes). Gaze: G = Rz(yaw) @ Rx(-pitch) about the pivot (eyes_gaze bone,
dotopia golden_sphere.apply_gaze), eye roll about the eye normal = -2.8 deg per yaw deg (both signs tested).
"""
from __future__ import annotations

import math

import numpy as np

from . import conform, sdf

TARGET_M = 0.0006          # proposed minimum clearance in EVERY state (normalised scale, D = 1 m) — see report
ROLL_PER_YAW = 2.8


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])


def gaze_transforms(pivot, eye_centre, eye_normal, yaw_limit=12.0, pitch_limit=8.0, ny=7, np_=5):
    """List of (M, t): world = M @ v + t (roll about the eye normal, then gaze about the pivot)."""
    pivot, c = np.asarray(pivot, float), np.asarray(eye_centre, float)
    out = []
    for yaw in np.linspace(-yaw_limit, yaw_limit, ny):
        for pitch in np.linspace(-pitch_limit, pitch_limit, np_):
            G = _rz(math.radians(yaw)) @ _rx(math.radians(-pitch))
            for sgn in ((1.0, -1.0) if yaw else (1.0,)):
                Rr = sdf.rot_matrix(eye_normal, sgn * -ROLL_PER_YAW * yaw)
                M = G @ Rr
                t = G @ (c - Rr @ c - pivot) + pivot
                out.append((M, t))
    return out


def eye_state_weights(n=9, bulge=False):
    """bulge (T03, optional per body): the 'blink_bulge' morph rides with blink at weight BULGE(blink)."""
    s = np.linspace(0, 1, n)
    out = [{"blink": b, "hide": 0.0} for b in s] + [{"blink": 1.0, "hide": h} for h in s[1:]]
    if bulge:
        for w in out:
            w["blink_bulge"] = bulge_weight(w["blink"])
    return out


def bulge_weight(blink):
    """T03 blink_bulge coupling: 4·b·(1−b) (1 at half blink, 0 open and closed). A linear blink path is a CHORD:
    on strongly curved relief (frog protrusions, radius ~15 cm, eye ~13 cm tall) it sags ~2.6 mm into the body at
    half blink; the bulge morph = conformed half-blink − linear half-blink restores it (renderer: same formula)."""
    return 4.0 * blink * (1.0 - blink)


def stroke_state_weights(n=9):
    s = np.linspace(0, 1, n)
    return ([{"relax_mid": 0.0, "relax_line": 1.0, "relax_vanish": v} for v in s]
            + [{"relax_mid": m, "relax_line": 1.0 - m, "relax_vanish": 0.0} for m in s[1:]]
            + [{"relax_mid": m, "relax_line": 0.0, "relax_vanish": 0.0} for m in s[:-1]])   # s[:-1]: includes REST (T03 fix)


def blend(base, keys, w):
    p = base.copy()
    for k, v in w.items():
        if v:
            if k.endswith(HALF_SUFFIX) and k not in keys:   # T01: optional half twins
                continue
            p += v * (keys[k] - base)
    return p


def _centroid_op(faces, n):
    """(C, members): C @ verts = face centroids; members[i] = vertex ids of face i."""
    rows, cols, vals = [], [], []
    for i, f in enumerate(faces):
        for a in f:
            rows.append(i); cols.append(a); vals.append(1.0 / len(f))
    C = np.zeros((len(faces), n))
    C[rows, cols] = vals
    return C, [np.asarray(f, int) for f in faces]


def min_clearance(field, base, keys, weights, transforms, faces=None):
    """Per-vertex minimum of field(position) over all (morph state x gaze transform).
    A transform may carry corrective morph weights as a 3rd element (T02): (M, t, {morph: weight}).
    faces (T03, optional; adaptive_lift uses it only for bodies with faces.params 'lift_centroids'): also sample every
    face CENTROID (morphs and rigid transforms are linear, so the centroid of the
    transformed face = transformed centroid) and charge its clearance to the face's vertices. On strongly curved
    relief (frog protrusions) the chord of a face sags towards the body although all its vertices clear it."""
    worst = np.full(len(base), np.inf)
    C = members = None
    if faces is not None and len(faces):
        C, members = _centroid_op(faces, len(base))
    for w in weights:
        for tr in transforms:
            M, t = tr[0], tr[1]
            p = blend(base, keys, {**w, **coupled(tr[2], w)} if len(tr) > 2 else w) @ M.T + t
            worst = np.minimum(worst, field(p))
            if C is not None:
                dc = field(C @ p)
                fv = np.full(len(base), np.inf)
                np.minimum.at(fv, np.concatenate(members), np.repeat(dc, [len(m) for m in members]))
                worst = np.minimum(worst, fv)
    return worst


def _ring(faces, n):
    nb = [set([i]) for i in range(n)]
    for f in faces:
        for a in f:
            nb[a].update(f)
    return [np.fromiter(s, int) for s in nb]


def adaptive_lift(field, base, keys, faces, weights, transforms, target=TARGET_M, max_pass=4, margin=0.00005,
                  centroids=False):
    """Returns (base', keys', report). Offsets along the field normal at the base position."""
    base = np.asarray(base, float).copy()
    keys = {k: np.asarray(v, float).copy() for k, v in keys.items()}
    n = conform.normals(field, base)
    ring = _ring(faces, len(base))
    cf = faces if centroids else None     # T03 optional per body (faces.params 'lift_centroids'): face centroids too
    before = min_clearance(field, base, keys, weights, transforms, cf)
    total = np.zeros(len(base))
    cur = before
    passes = 0
    while cur.min() < target and passes < max_pass:
        passes += 1
        d = np.maximum(0.0, target + margin - cur)
        d = np.array([d[r].max() for r in ring])        # dilate
        d = np.array([d[r].mean() for r in ring])       # smooth
        d = np.maximum(d, np.maximum(0.0, target + margin - cur))
        total += d
        off = n * d[:, None]
        base += off
        for k in keys:
            keys[k] += off
        cur = min_clearance(field, base, keys, weights, transforms, cf)
    rep = {"target_m": target, "min_before_m": float(before.min()), "min_after_m": float(cur.min()),
           "passes": passes, "max_added_lift_m": float(total.max()), "verts_raised": int((total > 0).sum()),
           "verts": len(base), "states_checked": len(weights) * len(transforms)}
    return base, keys, rep


def max_float(field, base, transforms, lift, keys=None):
    """How far ABOVE its nominal lift an (open) eye floats over the gaze range — 'detached' look indicator.
    keys: corrective morph targets (absolute positions) when the transforms carry weights (T02)."""
    worst = 0.0
    for tr in transforms:
        p = blend(base, keys, tr[2]) if keys is not None and len(tr) > 2 else base
        worst = max(worst, float((field(p @ tr[0].T + tr[1]) - lift).max()))
    return worst


# ------------------------------------------------------------------- surface-slide gaze (T03, generic)
# Rigid rotation about one pivot only follows a SPHERE (measured T03: flower 2.6 mm, triangle 4 mm, capsule 13 mm
# off the surface at 6 deg). Generic replacement, identical to the approved rotation on the sphere:
#   the eye centre moves in the FRONT plane by the displacement a rotation of the normalised sphere (R_REF) would
#   produce, is projected back onto the body (front ray), and the eye frame is carried rigidly by the minimal
#   rotation n0 -> n1 plus the measured roll coupling about n1. One rigid transform per eye and gaze state
#   (eye bones: location + rotation); the shape of the eye is untouched. Contract: slots.eyes.gaze.table.
R_REF = 0.5


def _align(n0, n1):
    n0, n1 = n0 / np.linalg.norm(n0), n1 / np.linalg.norm(n1)
    v = np.cross(n0, n1)
    s, c = np.linalg.norm(v), float(n0 @ n1)
    if s < 1e-12:
        return np.eye(3)
    return sdf.rot_matrix(v / s, math.degrees(math.atan2(s, c)))


def surface_gaze(f, centre_xz, yaw, pitch, yaw_face_deg=0.0, roll_per_yaw=ROLL_PER_YAW):
    """(M, t) in body space (world = M @ v + t) for one eye whose rest centre (front plane) is centre_xz."""
    x0, z0 = centre_xz
    a0 = math.asin(max(-0.95, min(0.95, x0 / R_REF)))
    e0 = math.asin(max(-0.95, min(0.95, z0 / R_REF)))
    x1 = x0 + R_REF * (math.sin(a0 + math.radians(yaw)) - math.sin(a0))
    z1 = z0 + R_REF * (math.sin(e0 + math.radians(pitch)) - math.sin(e0))
    p0, p1 = conform.front_surface(f, [(x0, z0), (x1, z1)], 0.0, yaw_face_deg)
    n0, n1 = conform.normals(f, np.array([p0, p1]))
    M = sdf.rot_matrix(n1, -roll_per_yaw * yaw) @ _align(n0, n1)
    return M, p1 - M @ p0


def gaze_table(f, centre_xz, yaw_limit, pitch_limit, ny=9, np_=7, yaw_face_deg=0.0, roll_per_yaw=ROLL_PER_YAW):
    yaws = np.linspace(-yaw_limit, yaw_limit, ny)
    pitches = np.linspace(-pitch_limit, pitch_limit, np_)
    tab = [[surface_gaze(f, centre_xz, y, p, yaw_face_deg, roll_per_yaw) for p in pitches] for y in yaws]
    return {"yaw_deg": yaws.tolist(), "pitch_deg": pitches.tolist(), "M": tab, "roll_per_yaw": roll_per_yaw}


def table_transforms(table, half_steps=True):
    """All grid transforms (+ midpoints between neighbours, linear blend = what an interpolating renderer does)."""
    tab = table["M"]
    out = [m for row in tab for m in row]
    if half_steps:
        ny, np_ = len(tab), len(tab[0])
        for i in range(ny):
            for j in range(np_):
                for di, dj in ((1, 0), (0, 1), (1, 1)):
                    if i + di < ny and j + dj < np_:
                        (Ma, ta), (Mb, tb) = tab[i][j], tab[i + di][j + dj]
                        Mm = 0.5 * (Ma + Mb)
                        U, _, Vt = np.linalg.svd(Mm)
                        out.append((U @ Vt, 0.5 * (ta + tb)))
    return out


def _cell(table, yaw, pitch):
    """Contract cell lookup: clamp (yaw, pitch) to the table range, cell (i, j), local (u, v) in [0, 1]."""
    ys, ps = np.asarray(table["yaw_deg"]), np.asarray(table["pitch_deg"])
    yaw = float(np.clip(yaw, ys[0], ys[-1]))
    pitch = float(np.clip(pitch, ps[0], ps[-1]))
    i = int(np.clip(np.searchsorted(ys, yaw) - 1, 0, len(ys) - 2))
    j = int(np.clip(np.searchsorted(ps, pitch) - 1, 0, len(ps) - 2))
    u = float(np.clip((yaw - ys[i]) / (ys[i + 1] - ys[i]), 0, 1))
    v = float(np.clip((pitch - ps[j]) / (ps[j + 1] - ps[j]), 0, 1))
    return i, j, u, v


def _mat_from_quat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def lookup(table, yaw, pitch):
    """CONTRACT interpolation (Phase 4 · T01; the one the renderer implements, see handoff):
      1. clamp yaw / pitch to the table range (no extrapolation); cell (i, j) and local (u, v) as in _cell;
      2. bilinear weights w00 = (1-u)(1-v), w10 = u(1-v), w01 = (1-u)v, w11 = uv;
      3. rotation: quaternions of the 4 corners, each sign-aligned to the (i, j) corner (dot >= 0), weighted sum,
         normalised (bilinear nlerp);
      4. translation: bilinear;  corrective weights (lookup_weights): bilinear, signed, not clamped.
    Used by the build, the validators and the gaze clip sampling. lookup_legacy = the T01–T04 implementation."""
    i, j, u, v = _cell(table, yaw, pitch)
    tab = table["M"]
    q0 = _quat(np.asarray(tab[i][j][0]))
    q = np.zeros(4)
    t = 0
    for (a, b), w in (((i, j), (1 - u) * (1 - v)), ((i + 1, j), u * (1 - v)), ((i, j + 1), (1 - u) * v), ((i + 1, j + 1), u * v)):
        qa = _quat(np.asarray(tab[a][b][0]))
        q = q + w * (qa if qa @ q0 >= 0 else -qa)
        t = t + w * tab[a][b][1]
    return _mat_from_quat(q / np.linalg.norm(q)), t


def lookup_legacy(table, yaw, pitch):
    """T01–T04 reference implementation: component-wise bilinear matrix + SVD polar re-orthonormalisation."""
    ys, ps, tab = np.asarray(table["yaw_deg"]), np.asarray(table["pitch_deg"]), table["M"]
    i = int(np.clip(np.searchsorted(ys, yaw) - 1, 0, len(ys) - 2))
    j = int(np.clip(np.searchsorted(ps, pitch) - 1, 0, len(ps) - 2))
    u = float(np.clip((yaw - ys[i]) / (ys[i + 1] - ys[i]), 0, 1))
    v = float(np.clip((pitch - ps[j]) / (ps[j + 1] - ps[j]), 0, 1))
    M = t = 0
    for (a, b), w in (((i, j), (1 - u) * (1 - v)), ((i + 1, j), u * (1 - v)), ((i, j + 1), (1 - u) * v), ((i + 1, j + 1), u * v)):
        M = M + w * tab[a][b][0]
        t = t + w * tab[a][b][1]
    U, _, Vt = np.linalg.svd(M)
    return U @ Vt, t


def table_json(table, to_gltf=True):
    """Serialisable table: per state translation (m) + quaternion (x, y, z, w); glTF axes if to_gltf."""
    C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float) if to_gltf else np.eye(3)
    rows = []
    for row in table["M"]:
        r = []
        for M, t in row:
            Mg, tg = C @ M @ C.T, C @ t
            r.append([*np.round(tg, 6).tolist(), *np.round(_quat(Mg), 6).tolist()])
        rows.append(r)
    return {"yaw_deg": [round(x, 4) for x in table["yaw_deg"]], "pitch_deg": [round(x, 4) for x in table["pitch_deg"]],
            "roll_per_yaw_deg": table.get("roll_per_yaw", ROLL_PER_YAW),
            "transform_t_xyz_q_xyzw": rows,
            "_doc": "transformação do olho (e do traço) no espaço do corpo: p' = R(q) p + t; p relativo ao bone 'body'"}


def _quat(M):
    w = math.sqrt(max(0.0, 1 + M[0, 0] + M[1, 1] + M[2, 2])) / 2
    if w > 1e-6:
        return np.array([(M[2, 1] - M[1, 2]) / (4 * w), (M[0, 2] - M[2, 0]) / (4 * w), (M[1, 0] - M[0, 1]) / (4 * w), w])
    i = int(np.argmax(np.diag(M)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(max(0.0, 1 + M[i, i] - M[j, j] - M[k, k])) * 2
    q = np.zeros(4)
    q[i] = s / 4
    q[j] = (M[j, i] + M[i, j]) / s
    q[k] = (M[k, i] + M[i, k]) / s
    q[3] = (M[k, j] - M[j, k]) / s
    return q


# ------------------------------------------------------------- corrective gaze morphs (Phase 3 · T02, generic)
# The rigid surface-slide transform puts the eye centre on the surface and aligns the normal there, but a rigid
# decal cannot follow a curvature that changes under it (triangle: up to 1.75 mm float at +-4/3 deg). Corrective
# morphs bend the decal back: for every gaze grid state the IDEAL eye-local delta keeps each vertex at its rest
# clearance (3 Newton steps along the field normal). Experiment (report): 4 DIRECTIONAL morphs (left/right/up/down)
# cannot represent those deltas on the triangle (the deviation is not separable in yaw x pitch; corner morphs make
# it worse); a 4-morph BASIS (principal components of the ideal deltas, weights per grid state) does.
# The basis weights are tabulated on the SAME yaw x pitch grid as the gaze table: the renderer interpolates them
# bilinearly exactly like the transforms. Weights are signed, normalised to [-1, 1]; all-zero at rest gaze.
CORR_PREFIX = "gaze_corr_"
# Coupling with the expression morphs. Iteration 2 scaled the correctives by (1 - blink): no penetration at blink 1,
# but the uncorrected closed line still needed ~1 mm of adaptive lift (= float at rest). Iteration 3 (kept): every
# corrective has a CLOSED twin, fitted to the closed geometry (eye: blink line; stroke: closed-eye line), and the
# expression state splits the gaze weight linearly between them:
#   c = clamp(blink + relax_line + relax_vanish + 0.5 * relax_mid, 0, 1)      (closed fraction; linear in the morphs)
#   weight(gaze_corr_i) = w_i(yaw, pitch) * (1 - c)      weight(gaze_corr_i_closed) = w_i(yaw, pitch) * c
# relax_mid = midpoint of arc and line -> half closed. Eyes only have blink/hide (hide happens at blink 1), strokes
# only relax_*. Generic: two multiplications in the renderer.
CLOSED_SUFFIX = "_closed"
# Phase 4 · T01 — HALF twin (optional, eyes that have blink_bulge on bodies with correctives): large eye styles collapse
# far (sclera rim -> closed line); halfway, neither the open nor the closed corrective fits the moving geometry
# (butterfly, vertical pupil, 8/6 deg: -4.4 mm). The half twin carries (ideal half-blink deltas - linear mix of the
# open / closed twins at c = 0.5); weight w_i * 4c(1-c) (same shape as blink_bulge): exact at c = 0, 0.5, 1.
HALF_SUFFIX = "_half"


def closed_fraction(w):
    return float(np.clip(w.get("blink", 0.0) + w.get("relax_line", 0.0) + w.get("relax_vanish", 0.0)
                         + 0.5 * w.get("relax_mid", 0.0), 0.0, 1.0))


def coupling(w):
    """kept for reports: the OPEN share of the corrective weight."""
    return 1.0 - closed_fraction(w)


def coupled(cw, w):
    c = closed_fraction(w)
    out = {}
    for k, v in cw.items():
        out[k] = v * (1.0 - c)
        out[k + CLOSED_SUFFIX] = v * c
        out[k + HALF_SUFFIX] = v * 4.0 * c * (1.0 - c)   # T01: used only by meshes that HAVE half twins (blend skips)
    return out


def ideal_deltas(field, base, table, steps=3):
    """(ny, np, n, 3) eye-local deltas keeping field(M (v + d) + t) == field(v) for every grid state."""
    v = np.asarray(base, float)
    c0 = field(v)
    out = []
    for row in table["M"]:
        r = []
        for M, t in row:
            d = np.zeros_like(v)
            for _ in range(steps):
                q = (v + d) @ M.T + t
                d -= (conform.normals(field, q) * (field(q) - c0)[:, None]) @ M
            r.append(d)
        out.append(r)
    return np.array(out)


def corrective_basis(field, base, table, k=4):
    """Principal-component basis of the ideal deltas. Returns (targets_delta (k, n, 3), weights (ny, np, k))."""
    D = ideal_deltas(field, base, table)
    ny, np_, n = D.shape[:3]
    X = D.reshape(ny * np_, -1)
    _, _, Vt = np.linalg.svd(X, full_matrices=False)
    B = Vt[:k]
    W = X @ B.T
    s = np.abs(W).max(0)
    s[s < 1e-12] = 1.0
    return (B * s[:, None]).reshape(k, n, 3), (W / s).reshape(ny, np_, k)


def corrective_weights_joint(meshes, table, k=4):
    """Shared weights for several meshes of one eye bone [(field, base), ...] (source + runtime eye): principal
    components of the stacked, per-mesh RMS-normalised ideal deltas. Returns weights (ny, np, k) in [-1, 1]."""
    blocks = []
    for field, base in meshes:
        D = ideal_deltas(field, base, table)
        X = D.reshape(D.shape[0] * D.shape[1], -1)
        blocks.append(X / (np.sqrt((X ** 2).mean()) + 1e-12))
    X = np.concatenate(blocks, 1)
    _, _, Vt = np.linalg.svd(X, full_matrices=False)
    W = X @ Vt[:k].T
    s = np.abs(W).max(0)
    s[s < 1e-12] = 1.0
    ny, np_ = len(table["M"]), len(table["M"][0])
    return (W / s).reshape(ny, np_, k)


def fit_corrective_targets(field, base, table, weights):
    """Targets for ANOTHER mesh driven by the same weights (runtime eye, strokes): least squares on its ideal deltas."""
    D = ideal_deltas(field, base, table)
    ny, np_, n = D.shape[:3]
    Wf = weights.reshape(ny * np_, -1)
    B, *_ = np.linalg.lstsq(Wf, D.reshape(ny * np_, -1), rcond=None)
    return B.reshape(-1, n, 3)


def corr_names(k, closed=False, half=False):
    return [f"{CORR_PREFIX}{i}{HALF_SUFFIX if half else (CLOSED_SUFFIX if closed else '')}" for i in range(k)]


def table_states(table, weights=None, half_steps=True, sub=2):
    """LEGACY for sub <= 2 (T02–T04 validator: nodes + 2-corner midpoints, incl. the diagonal ones that the bilinear
    contract never produces) — use contract_states(). Like table_transforms, with corrective weights attached.
    sub > 2 (T02): every (k/sub, l/sub) point of every cell through the bilinear renderer lookup (denser verification:
    the dense validation found off-node minima below the node / midpoint ones)."""
    tab = table["M"]
    ny, np_ = len(tab), len(tab[0])
    names = corr_names(weights.shape[2]) if weights is not None else []

    def wd(w):
        return {nm: float(x) for nm, x in zip(names, w)}
    W = weights if weights is not None else np.zeros((ny, np_, 0))
    if sub > 2:
        ys = np.linspace(table["yaw_deg"][0], table["yaw_deg"][-1], (ny - 1) * sub + 1)
        ps = np.linspace(table["pitch_deg"][0], table["pitch_deg"][-1], (np_ - 1) * sub + 1)
        out = []
        for y in ys:
            for p_ in ps:
                M, t = lookup(table, y, p_)
                out.append((M, t, wd(lookup_weights(table, W, y, p_)) if names else {}))
        return out
    out = [(tab[i][j][0], tab[i][j][1], wd(W[i, j])) for i in range(ny) for j in range(np_)]
    if half_steps:
        for i in range(ny):
            for j in range(np_):
                for di, dj in ((1, 0), (0, 1), (1, 1)):
                    if i + di < ny and j + dj < np_:
                        (Ma, ta), (Mb, tb) = tab[i][j], tab[i + di][j + dj]
                        U, _, Vt = np.linalg.svd(0.5 * (Ma + Mb))
                        out.append((U @ Vt, 0.5 * (ta + tb), wd(0.5 * (W[i, j] + W[i + di, j + dj]))))
    return out


CONTRACT_SUB = 4   # Phase 4 · T01: validation density of the contract interpolation (nodes, 1/4, 1/2, 3/4 of every cell)


def contract_states(table, weights=None, sub=CONTRACT_SUB):
    """THE state set every build / validator uses (Phase 4 · T01): (M, t, {gaze_corr_i: w}) at every (k/sub, l/sub)
    point of every cell, evaluated through the contract interpolation (lookup / lookup_weights). Includes the nodes,
    the edge midpoints and the 4-corner cell centres; every state is reachable by the renderer."""
    return table_states(table, weights, sub=max(int(sub), 3))


def diagonal_stress_states(table, weights=None):
    """DIAGNOSTIC stress test only (T02–T04 validator): 2-corner averages of diagonal neighbours (i, j) / (i+1, j+1)
    — transform AND corrective weights. Not a state of the bilinear contract (interp_equivalence.py measures the
    distance to the nearest reachable state); reported apart, never part of the gate."""
    tab = table["M"]
    ny, np_ = len(tab), len(tab[0])
    names = corr_names(weights.shape[2]) if weights is not None else []
    W = weights if weights is not None else np.zeros((ny, np_, 0))
    out = []
    for i in range(ny - 1):
        for j in range(np_ - 1):
            (Ma, ta), (Mb, tb) = tab[i][j], tab[i + 1][j + 1]
            U, _, Vt = np.linalg.svd(0.5 * (Ma + Mb))
            out.append((U @ Vt, 0.5 * (ta + tb), {nm: float(x) for nm, x in zip(names, 0.5 * (W[i, j] + W[i + 1, j + 1]))}))
    return out


def lookup_weights(table, weights, yaw, pitch):
    """Bilinear interpolation of the corrective weights (same grid / clamping as lookup; signed, not clamped)."""
    i, j, u, v = _cell(table, yaw, pitch)
    W = np.asarray(weights)
    return ((1 - u) * (1 - v) * W[i, j] + u * (1 - v) * W[i + 1, j] + (1 - u) * v * W[i, j + 1] + u * v * W[i + 1, j + 1])


def corrective_json(table, weights, half=False):
    extra = {"morphs_half": corr_names(weights.shape[2], half=True),
             "coupling_half": "w(gaze_corr_i_half) = w_i*4*c*(1-c) (Phase 4 · T01, only meshes listing morphs_half)"} if half else {}
    return {**extra, "morphs": corr_names(weights.shape[2]), "morphs_closed": corr_names(weights.shape[2], True),
            "coupling": "c = clamp(blink + relax_line + relax_vanish + 0.5*relax_mid, 0, 1); "
                        "w(gaze_corr_i) = w_i*(1-c); w(gaze_corr_i_closed) = w_i*c",
            "yaw_deg": [round(x, 4) for x in table["yaw_deg"]],
            "pitch_deg": [round(x, 4) for x in table["pitch_deg"]],
            "weights": np.round(weights, 5).tolist(), "interpolation": "bilinear", "weight_range": [-1.0, 1.0],
            "_doc": "pesos dos morphs corretivos por estado da grade (yaw x pitch x morph); interpolar como a tabela "
                    "de transformações; mesmos nomes de morph no olho e no traço do mesmo lado"}
