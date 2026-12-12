"""DOTOPIA V1 release sprint (2026-12-12) — Crown (acc_crown) and Bow Tie (acc_bow_tie).

ONE canonical design per accessory (analytic SDF -> surface nets, like the headphones), fitted to every body by a
rigid transform + uniform scale (no per-body redesign). Blender axes: Z up, front -Y, body centred at the origin
(compositions add the hover height). Output:
  source/accessories/acc_crown.blend      acc_crown__<body> (source) + acc_crown__<body>_rt (runtime)
  source/accessories/acc_bow_tie.blend    acc_bow_tie__<body> + acc_bow_tie__<body>_rt
  source/accessories/acc_crown.attachment.json / acc_bow_tie.attachment.json  (per-body transform, glTF axes, + checks)
Fit rules (generic):
  crown   — seat on the top of the body: centre searched on the top (x offsets), axis = 50 % world up + 50 % surface
            normal; lowered along the axis until the band ring touches (gap GAP); largest scale of SCALES whose
            band sits evenly (outer-edge float <= SEAT_FLOAT) without touching anything else (bunny ears are in the SDF).
  bow tie — contract slot neck_front (front, below the face); front ray onto the surface; front of the bow = surface
            normal; pushed out until every vertex clears the body by GAP; largest scale whose knot stays within
            KNOT_FLOAT of the surface.
Checks per body: min distance to the source SDF and to the runtime body mesh, distance to both V1 faces (Oval, Dot:
source + runtime eyes and relaxed strokes), bunny ear keepouts. blender -b --factory-startup --python acc_v1.py [-- --bodies a,b]
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
import mathutils
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import bodies, bunny, conform, sdf  # noqa: E402
from dotopia.meshsdf import MeshSDF  # noqa: E402

BODIES = ["sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly", "rosette",
          "rounded_polygon", "rounded_diamond"]
GAP = 0.0015            # contact gap (m) between accessory and body
SEAT_FLOAT = 0.010      # crown: outer band edge may float at most this much anywhere around the ring
EMBED_MAX = 0.008      # crown: max sink of the band into the body (seat on soft / uneven tops)
KNOT_FLOAT = 0.008      # bow tie: back of the knot within this distance of the body
FACE_CLEAR = 0.008      # min distance accessory <-> any eye / relaxed stroke (both V1 faces)
SCALES = (1.0, 0.92, 0.85, 0.78, 0.7, 0.62, 0.55, 0.48, 0.42)
RT_TRIS = {"acc_crown": 1100, "acc_bow_tie": 700}

# ----------------------------------------------------------------------------------------------- designs
CROWN = {"ring_r": 0.165, "band_t": 0.027, "band_h": 0.066, "round": 0.011, "points": 5, "point_h": 0.080,
         "point_r0": 0.034, "point_r1": 0.013, "lean_deg": 9.0, "ball_r": 0.020, "blend": 0.013,
         "_iter": "it2 (2026-12-12): +40 % (it1 ring_r 0.118 ficou pequena demais nos renders); assento centrado preferido",
         "_doc": "coroa pequena de 5 pontas arredondadas com bolinhas (ref_05, ícone 'crown'); aro liso; dourada"}
BOW = {"wing_len": 0.165, "wing_h_out": 0.135, "wing_h_in": 0.048, "wing_t": 0.030, "round": 0.020,
       "knot": (0.040, 0.030, 0.044), "knot_front": 0.014, "pinch": 0.35, "blend": 0.012, "slot_drop": 1.25,
       "_iter": "it2 (2026-12-12): +65 % e 25 % mais baixa (it1 pequena e alta: lia como boca nos renders)",
       "_doc": "gravata-borboleta escura (ref_01: sapo e triângulo; ref_05: ícone no fundo do corpo); 2 asas "
               "arredondadas + nó central"}


def _round_cone(p, a, b, r1, r2):
    """IQ round cone between points a (radius r1) and b (radius r2)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ba = b - a
    l2 = ba @ ba
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    x2v = pa * l2 - np.outer(y, ba)
    x2 = np.einsum("ij,ij->i", x2v, x2v)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    out = (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - r1
    m1 = np.sign(z) * a2 * z2 > k
    out = np.where(m1, np.sqrt(x2 + z2) * il2 - r2, out)
    m2 = np.sign(y) * a2 * y2 < k
    out = np.where(m2, np.sqrt(x2 + y2) * il2 - r1, out)
    return out


def crown_sdf(c=CROWN):
    def f(p):
        r = np.hypot(p[:, 0], p[:, 1])
        q0 = np.abs(r - c["ring_r"]) - c["band_t"] / 2 + c["round"]
        q1 = np.abs(p[:, 2] - c["band_h"] / 2) - c["band_h"] / 2 + c["round"]
        band = np.minimum(np.maximum(q0, q1), 0) + np.hypot(np.maximum(q0, 0), np.maximum(q1, 0)) - c["round"]
        d = band
        for k in range(c["points"]):
            th = math.radians(-90 + 360 * k / c["points"])
            u = np.array([math.cos(th), math.sin(th), 0.0])
            lean = math.radians(c["lean_deg"])
            a = u * c["ring_r"] + np.array([0, 0, c["band_h"] * 0.55])
            b = a + (u * math.sin(lean) + np.array([0, 0, math.cos(lean)])) * c["point_h"]
            spike = _round_cone(p, a, b, c["point_r0"], c["point_r1"])
            ball = sdf.sd_sphere(p, b + (u * math.sin(lean) + np.array([0, 0, math.cos(lean)])) * c["ball_r"] * 0.9,
                                 c["ball_r"])
            d = sdf.smin(d, sdf.smin(spike, ball, c["blend"] * 0.6), c["blend"])
        return d
    lo = np.array([-1, -1, 0]) * (c["ring_r"] + 0.06) - np.array([0, 0, 0.01])
    hi = np.array([1, 1, 0]) * (c["ring_r"] + 0.06) + np.array([0, 0, c["band_h"] + c["point_h"] + 2.5 * c["ball_r"] + 0.01])
    return f, lo, hi


def bow_sdf(c=BOW):
    """bow faces -Y (front); local origin = back centre of the knot; spans X (width) and Z (height)."""
    def f(p):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        t = np.clip(x / c["wing_len"], 0, 1)
        half_h = c["wing_h_in"] / 2 + (c["wing_h_out"] - c["wing_h_in"]) / 2 * t ** 0.8
        # wing: rounded 'bow-tie' lobe in XZ (height grows outward), thickness wing_t, pinched near the knot
        dz = np.abs(z) - half_h + c["round"]
        dx = x - c["wing_len"] + c["round"]
        d2 = np.minimum(np.maximum(dx, dz), 0) + np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) - c["round"]
        th = c["wing_t"] * (1 - c["pinch"] * (1 - t)) / 2
        dy = np.abs(y + c["wing_t"] / 2) - th
        wing = np.minimum(np.maximum(d2, dy), 0) + np.hypot(np.maximum(d2, 0), np.maximum(dy, 0))
        knot = sdf.sd_ellipsoid(p, (0, -c["knot"][1] / 2 - c["knot_front"] * 0.5, 0), c["knot"])
        return sdf.smin(wing - 0.004, knot, c["blend"])
    w = c["wing_len"] + 0.03
    lo = np.array([-w, -c["wing_t"] - c["knot"][1] - 0.03, -c["wing_h_out"] / 2 - 0.03])
    hi = np.array([w, 0.03, c["wing_h_out"] / 2 + 0.03])
    return f, lo, hi


# ----------------------------------------------------------------------------------------------- helpers
def field(key):
    if key == "sphere":
        return lambda p: np.linalg.norm(np.atleast_2d(p), axis=1) - 0.5
    if key == "bunny":
        return bunny.bunny_sdf(bunny.load_params())
    return bodies.field(key)


def g2b(v):   # glTF (x, y up, z front) -> Blender (x, -z... ) : Blender = (x, -z, y)
    return np.array([v[0], -v[2], v[1]], float)


def b2g(v):
    return np.array([v[0], v[2], -v[1]], float)


def frame(axis, fwd_hint):
    """rotation matrix (columns = local x, y, z in body space) with local z = axis, local -y ~ fwd_hint."""
    z = axis / np.linalg.norm(axis)
    yv = -np.asarray(fwd_hint, float)
    yv = yv - z * (yv @ z)
    yv /= np.linalg.norm(yv)
    x = np.cross(yv, z)
    return np.stack([x, yv, z], 1)


def mat_quat(M):
    """rotation matrix -> quaternion (x, y, z, w)."""
    t = np.trace(M)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        return [(M[2, 1] - M[1, 2]) / s, (M[0, 2] - M[2, 0]) / s, (M[1, 0] - M[0, 1]) / s, 0.25 * s]
    i = int(np.argmax(np.diag(M)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1.0 + M[i, i] - M[j, j] - M[k, k]) * 2
    q = [0.0, 0.0, 0.0, 0.0]
    q[i] = 0.25 * s
    q[j] = (M[j, i] + M[i, j]) / s
    q[k] = (M[k, i] + M[i, k]) / s
    q[3] = (M[k, j] - M[j, k]) / s
    return q


def load_objects(path, names):
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]
    out = {}
    for o in dst.objects:
        if o is None:
            continue
        me = o.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        M = np.array(o.matrix_world)
        co = co @ M[:3, :3].T + M[:3, 3]
        out[o.name] = (co, [list(pp.vertices) for pp in me.polygons])
    return out


def face_points(key):
    """all eye + relaxed stroke vertices of both V1 faces (Oval, Dot), source and runtime, incl. their morph targets."""
    pts = []
    for path, st in ((ROOT / f"source/faces/face__{key}.blend", "eyes_oval"),
                     (ROOT / f"source/faces/styles/eyes_dot__{key}.blend", "eyes_dot")):
        names = [f"{p}_{s}{x}" for p in (st, "expr_relaxed_closed") for s in ("left", "right") for x in ("", "_rt")]
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.objects = [n for n in names if n in src.objects]
        for o in dst.objects:
            if o is None:
                continue
            M = np.array(o.matrix_world)
            keys = o.data.shape_keys.key_blocks if o.data.shape_keys else [None]
            for kb in keys:
                data = kb.data if kb is not None else o.data.vertices
                co = np.empty(len(data) * 3)
                data.foreach_get("co", co)
                pts.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def min_dist(a, b):
    if not len(a) or not len(b):
        return float("inf")
    best = np.inf
    for i in range(0, len(a), 512):
        d = np.linalg.norm(a[i:i + 512, None, :] - b[None, :, :], axis=2)
        best = min(best, float(d.min()))
    return best


def top_point(f, x, y):
    """first hit of a downward ray at (x, y)."""
    zs = np.linspace(1.4, -0.6, 801)
    v = f(np.stack([np.full_like(zs, x), np.full_like(zs, y), zs], 1))
    i = int(np.argmax(v < 0))
    if v[i] >= 0:
        return None
    lo, hi = zs[i], zs[i - 1]
    for _ in range(40):
        m = 0.5 * (lo + hi)
        if f(np.array([[x, y, m]]))[0] < 0:
            lo = m
        else:
            hi = m
    return np.array([x, y, 0.5 * (lo + hi)])


def lift_until(f, P, axis, gap, lo=-0.15, hi=0.25):
    """smallest offset t along axis with min f(P + t axis) >= gap (bisection; f monotone enough along the axis)."""
    if f(P + hi * axis).min() < gap:
        return None
    for _ in range(50):
        m = 0.5 * (lo + hi)
        if f(P + m * axis).min() >= gap:
            hi = m
        else:
            lo = m
    return hi


# ----------------------------------------------------------------------------------------------- fitting
def fit_crown(key, f, V, contract=None):
    """seat rule: the BAND (lower part of the ring) may sink up to EMBED_MAX into the body (a crown resting on a soft /
    uneven top, like any stylised hat); the points, balls and the upper band never touch (>= GAP). Lowest seat that
    satisfies both; accepted when the outer band edge floats <= SEAT_FLOAT everywhere around the ring."""
    c = CROWN
    best = first_off = None
    th = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    ring_out = np.stack([np.cos(th), np.sin(th), np.zeros_like(th)], 1) * (c["ring_r"] + c["band_t"] / 2 - 0.002)
    zc = c["band_h"] * 0.45
    band = V[V[:, 2] <= zc][::2]
    upper = V[V[:, 2] > zc][::2]
    # axis = w * surface normal + (1 - w) * world up; w 0.5 preferred, 0.85 (crown follows a sloped head) if needed
    grid = [(float(x), float(y), w) for w in (0.5, 0.85) for x in np.round(np.linspace(-0.16, 0.16, 9), 3)
            for y in (0.0, -0.06, 0.06, -0.12, -0.18)]
    for s in SCALES:
        cands = []
        for x0, y0, w in grid:
            tp = top_point(f, x0, y0)
            if tp is None:
                continue
            n = sdf.gradient(f, tp[None])[0]
            n /= np.linalg.norm(n)
            ax = n * w + np.array([0, 0, 1.0]) * (1 - w)
            ax /= np.linalg.norm(ax)
            Rm = frame(ax, (0, -1, 0))
            base = tp - ax * 0.06
            Pb, Pu = (band * s) @ Rm.T + base, (upper * s) @ Rm.T + base
            lo, hi = -0.1, 0.3
            def okay(t):
                return f(Pu + t * ax).min() >= GAP and f(Pb + t * ax).min() >= -EMBED_MAX
            if not okay(hi):
                continue
            for _ in range(45):
                m = 0.5 * (lo + hi)
                lo, hi = (lo, m) if okay(m) else (m, hi)
            t_min = hi
            # seat at zero MEDIAN float of the outer band edge (no deeper than needed), never below t_min
            Po = (ring_out * s) @ Rm.T + base
            lo2, hi2 = t_min, 0.3
            for _ in range(45):
                m = 0.5 * (lo2 + hi2)
                lo2, hi2 = (lo2, m) if np.median(f(Po + m * ax)) >= 0 else (m, hi2)
            pos = base + ax * max(t_min, hi2)
            fo = f((ring_out * s) @ Rm.T + pos)
            seat = float(fo.max())
            W = (V * s) @ Rm.T + pos
            cands.append({"scale": s, "x0": float(x0), "y0": float(y0), "axis_normal_weight": w, "pos": pos, "R": Rm,
                          "min_body_m": float(f(W).min()), "seat_float_m": seat, "seat_min_m": float(fo.min()),
                          "embed_m": float(-min(0.0, f(W).min())),
                          "ok": seat <= SEAT_FLOAT and all(v >= 1.0 for v in keepout_clear(contract or {}, W).values())})
        good = [cd for cd in cands if cd["ok"]]
        if os.environ.get("ACC_DEBUG"):
            for cd in sorted(cands, key=lambda cd: cd["seat_float_m"])[:4]:
                print("CAND", key, s, cd["x0"], cd["y0"], round(cd["seat_float_m"] * 1e3, 1), round(cd["embed_m"] * 1e3, 1),
                      {k: round(v, 2) for k, v in keepout_clear(contract or {}, (V * s) @ cd["R"].T + cd["pos"]).items()}, flush=True)
        if good:
            pick = min(good, key=lambda cd: (not (abs(cd["x0"]) <= 0.08 and abs(cd["y0"]) <= 0.06), cd["axis_normal_weight"],
                                             round(abs(cd["x0"]) + abs(cd["y0"]), 3), cd["seat_float_m"]))
            centred = abs(pick["x0"]) <= 0.08 and abs(pick["y0"]) <= 0.06
            if centred:
                return pick
            first_off = first_off or pick       # off-centre fit: keep looking for a CENTRED fit down to scale 0.7
            if s <= 0.7 + 1e-9:
                return first_off
        if cands and best is None:
            best = min(cands, key=lambda cd: cd["seat_float_m"])   # fallback (reported as not ok)
    return first_off or best


# per-body crown placement override (approved direction, Breno 2026-12-12): the frog wears the crown on ONE eye bump,
# tilted outward (asymmetric, charming), never over the eye or its expressions. side +1 = character's left (+X).
CROWN_BUMP = {"frog": {"side": 1.0, "tilt_out_deg": 18.0,
                       "_doc": "coroa sobre a protuberância do olho esquerdo do personagem, inclinada ~18° para fora"}}
PERCH_FLOAT = 0.012   # crown perched on a round bump: max float of the outer band edge


def fit_crown_bump(key, f, V, fp, side, tilt_deg):
    """crest of the eye bump on `side` (column search on a grid, one field call) -> axis = surface normal turned
    outward by tilt_deg -> same seat rule as fit_crown (band may sink <= EMBED_MAX, upper crown >= GAP) -> largest scale
    whose crown stays ABOVE the eye (every eye / blink / relaxed-stroke vertex on that side, + 3 mm) and >= FACE_CLEAR
    from all of them."""
    c = CROWN
    xs = np.linspace(0.06, 0.48, 43) * side
    ys = np.linspace(-0.32, 0.22, 28)
    zs = np.linspace(0.75, -0.1, 341)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    v = f(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)).reshape(X.shape)
    inside = v < 0
    zi = np.where(inside.any(2), inside.argmax(2), -1)
    ztop = np.where(zi >= 0, zs[np.clip(zi, 0, None)], -np.inf)
    a, b = np.unravel_index(int(np.argmax(ztop)), ztop.shape)
    crest = top_point(f, xs[a], ys[b])
    # seat on the OUTER flank of the bump where the surface itself leans outward by ~tilt_deg: axis = surface normal
    # there, so the ring rests evenly (an extra rotation on the crest made one side float 27-94 mm)
    flank = []
    for dx in np.arange(0.0, 0.2, 0.008):
        tp = top_point(f, crest[0] + side * dx, crest[1])
        if tp is None:
            break
        nn = sdf.gradient(f, tp[None])[0]
        nn /= np.linalg.norm(nn)
        flank.append((abs(math.degrees(math.atan2(nn[0] * side, nn[2])) - tilt_deg), tp, nn))
    _, seat_pt, n = min(flank, key=lambda q: q[0])
    ax = n
    tilt_real = math.degrees(math.atan2(n[0] * side, n[2]))
    Rm = frame(ax, (0, -1, 0))
    crest = seat_pt
    eye_side = fp[fp[:, 0] * side > 0]
    eye_top = float(eye_side[:, 2].max())
    th_ = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    ring_out = np.stack([np.cos(th_), np.sin(th_), np.zeros_like(th_)], 1) * (c["ring_r"] + c["band_t"] / 2 - 0.002)
    zc = c["band_h"] * 0.45
    band, upper = V[V[:, 2] <= zc][::2], V[V[:, 2] > zc][::2]
    best = None
    for s in SCALES:
        base = crest - ax * 0.06
        Pb, Pu = (band * s) @ Rm.T + base, (upper * s) @ Rm.T + base
        def okay(t):
            return f(Pu + t * ax).min() >= GAP and f(Pb + t * ax).min() >= -EMBED_MAX
        lo, hi = -0.1, 0.3
        if not okay(hi):
            continue
        for _ in range(45):
            m = 0.5 * (lo + hi)
            lo, hi = (lo, m) if okay(m) else (m, hi)
        t_min = hi
        Po = (ring_out * s) @ Rm.T + base
        lo2, hi2 = t_min, 0.3
        for _ in range(45):
            m = 0.5 * (lo2 + hi2)
            lo2, hi2 = (lo2, m) if np.median(f(Po + m * ax)) >= 0 else (m, hi2)
        pos = base + ax * max(t_min, hi2)
        W = (V * s) @ Rm.T + pos
        fo = f((ring_out * s) @ Rm.T + pos)
        dface = min_dist(W[::3], fp)
        above = float(W[:, 2].min() - eye_top)
        cand = {"scale": s, "x0": float(crest[0]), "y0": float(crest[1]), "axis_normal_weight": 1.0,
                "bump_crest_m": np.round(crest, 4).tolist(), "tilt_out_deg": round(tilt_real, 1), "pos": pos, "R": Rm,
                "seat_float_m": float(fo.max()), "seat_min_m": float(fo.min()), "embed_m": float(-min(0.0, f(W).min())),
                "crown_above_eye_m": above, "face_min_m": dface,
                "ok": float(fo.max()) <= PERCH_FLOAT and above >= 0.003 and dface >= FACE_CLEAR}
        print("BUMP_CAND", key, s, round(cand["seat_float_m"] * 1e3, 1), round(above * 1e3, 1), round(dface * 1e3, 1), cand["ok"], flush=True)
        if cand["ok"]:
            return cand
        if best is None or cand["seat_float_m"] < best["seat_float_m"]:
            best = cand
    return best


def fit_bow(key, f, V, contract):
    """slot heights tried in order (lower first: refs show the bow at the bottom of the body); per height, largest
    scale whose knot sits on the body. First height with a fit at scale >= 0.85 wins; otherwise the largest fitting
    scale over all heights (a concave notch at the lower height, e.g. the butterfly, falls back to the contract slot)."""
    c = BOW
    nf = contract["slots"].get("neck_front")
    base = g2b(nf["position"]) if nf else np.array([0.0, -0.4, -0.22])
    best, best_ok = None, None
    for drop in (c["slot_drop"], 1.12, 1.0):
        tgt = np.array([base[0], base[1], base[2] * drop])
        for s in SCALES:
            ys = np.linspace(-1.2, 0.6, 721)
            v = f(np.stack([np.zeros_like(ys), ys, np.full_like(ys, tgt[2])], 1))
            i = int(np.argmax(v < 0))
            lo_, hi_ = ys[i - 1], ys[i]
            for _ in range(40):
                m = 0.5 * (lo_ + hi_)
                if f(np.array([[0.0, m, tgt[2]]]))[0] < 0:
                    hi_ = m
                else:
                    lo_ = m
            sp = np.array([0.0, 0.5 * (lo_ + hi_), tgt[2]])
            n = sdf.gradient(f, sp[None])[0]
            n /= np.linalg.norm(n)
            z = np.array([0, 0, 1.0]) - n * n[2]
            z /= np.linalg.norm(z)
            yv = -n
            x = np.cross(yv, z)
            Rm = np.stack([x, yv, z], 1)
            W0 = (V * s) @ Rm.T
            t = lift_until(f, W0 + sp, n, GAP, lo=-0.05, hi=0.12)
            if t is None:
                continue
            pos = sp + n * t
            W = W0 + pos
            knot_back = pos + Rm @ np.array([0.0, 0.006, 0.0])   # back-most point of the knot (local +y = into the body)
            kf = float(f(knot_back[None])[0])
            dmin = float(f(W).min())
            cand = {"scale": s, "pos": pos, "R": Rm, "min_body_m": dmin, "knot_float_m": kf, "slot_m_blender": tgt.tolist(),
                    "slot_drop": drop, "ok": kf <= KNOT_FLOAT and dmin >= GAP - 2e-4}
            if cand["ok"]:
                if s >= 0.85 - 1e-9:
                    return cand
                if best_ok is None or s > best_ok["scale"]:
                    best_ok = cand
                break
            if best is None or kf < best["knot_float_m"]:
                best = cand
    return best_ok or best


# ----------------------------------------------------------------------------------------------- build
def mesh_object(name, v, q):
    ob = sdf.to_object(name, v, q)
    return ob


def runtime_copy(ob, tris):
    rt = ob.copy()
    rt.data = ob.data.copy()
    rt.name = rt.data.name = ob.name + "_rt"
    bpy.context.scene.collection.objects.link(rt)
    mod = rt.modifiers.new("dec", "DECIMATE")
    mod.ratio = min(1.0, tris / max(1, len(rt.data.polygons) * 2))
    bpy.context.view_layer.objects.active = rt
    bpy.ops.object.select_all(action="DESELECT")
    rt.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    rt.data.shade_smooth()
    return rt


def verts_of(o):
    co = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", co)
    M = np.array(o.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def tris_of(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def manifold(o):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return bad


def keepout_clear(contract, W):
    out = {}
    for nm, k in (contract.get("keepouts") or {}).items():
        c = np.asarray(k["centre_m_blender"], float)
        Rm = np.asarray(k["rotation_matrix"], float)
        q = (W - c) @ Rm
        r = np.asarray(k["radii_m"], float)
        out[nm] = float((np.linalg.norm(q / r, axis=1)).min())   # < 1 = inside the keepout ellipsoid
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    keys = argv[argv.index("--bodies") + 1].split(",") if "--bodies" in argv else BODIES
    which = argv[argv.index("--acc") + 1].split(",") if "--acc" in argv else ["acc_crown", "acc_bow_tie"]
    t0 = time.time()
    cell = {"acc_crown": 0.0032, "acc_bow_tie": 0.0028}
    for acc in which:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        g, lo, hi = crown_sdf() if acc == "acc_crown" else bow_sdf()
        V, Q = sdf.mesh(g, lo, hi, cell[acc], relax_iters=2)
        canon = mesh_object(f"{acc}__canonical", V, Q)
        canon_rt = runtime_copy(canon, RT_TRIS[acc])
        Vrt = verts_of(canon_rt)
        info = {"accessory": acc, "design": CROWN if acc == "acc_crown" else BOW, "gap_m": GAP,
                "canonical": {"tris": tris_of(canon), "tris_rt": tris_of(canon_rt), "non_manifold_edges": manifold(canon),
                              "non_manifold_edges_rt": manifold(canon_rt),
                              "bbox_m": [np.round(V.min(0), 4).tolist(), np.round(V.max(0), 4).tolist()]},
                "bodies": {}}
        for key in keys:
            t1 = time.time()
            f = field(key)
            contract = json.loads((ROOT / f"source/bodies/contracts/body_{key}.contract.json").read_text(encoding="utf-8"))
            if acc == "acc_crown" and key in CROWN_BUMP:
                ov = CROWN_BUMP[key]
                fit = fit_crown_bump(key, f, V, face_points(key), ov["side"], ov["tilt_out_deg"])
            else:
                fit = fit_crown(key, f, V, contract) if acc == "acc_crown" else fit_bow(key, f, V, contract)
            Rm, pos, s = fit["R"], fit["pos"], fit["scale"]
            # final step against the RUNTIME body mesh (faceted; differs from the SDF by a few mm): push out along the
            # accessory axis until the runtime accessory respects the same rule on the runtime body
            rtb = load_objects(ROOT / f"source/bodies/body_{key}.blend", [f"body_{key}_rt"])
            frt = MeshSDF(*rtb[f"body_{key}_rt"]) if rtb else None
            push = 0.0
            if frt is not None:
                ax_ = Rm[:, 2] if acc == "acc_crown" else -Rm[:, 1]
                Wr = (Vrt * s) @ Rm.T + pos
                if acc == "acc_crown":
                    zc = CROWN["band_h"] * 0.45
                    lowm = Vrt[:, 2] <= zc
                    def okr(t):
                        q = frt(Wr + t * ax_)
                        return q[lowm].min() >= -EMBED_MAX and q[~lowm].min() >= GAP * 0.5
                else:
                    def okr(t):
                        return frt(Wr + t * ax_).min() >= 0.0005
                if not okr(0.0):
                    lo_, hi_ = 0.0, 0.03
                    for _ in range(30):
                        m_ = 0.5 * (lo_ + hi_)
                        lo_, hi_ = (lo_, m_) if okr(m_) else (m_, hi_)
                    push = hi_
                    pos = pos + ax_ * push
                    fit["pos"] = pos
            M4 = np.eye(4)
            M4[:3, :3] = Rm * s
            M4[:3, 3] = pos
            for src_ob, suffix in ((canon, ""), (canon_rt, "_rt")):
                ob = src_ob.copy()
                ob.data = src_ob.data.copy()
                ob.name = ob.data.name = f"{acc}__{key}{suffix}"
                bpy.context.scene.collection.objects.link(ob)
                ob.data.transform(mathutils.Matrix(M4.tolist()))
                ob.matrix_world = mathutils.Matrix.Identity(4)
                ob["accessory"] = acc
                ob["fitted_body"] = key
                ob["bone"] = "head_anchor" if acc == "acc_crown" else "body"
            W = verts_of(bpy.data.objects[f"{acc}__{key}"])
            Wrt = verts_of(bpy.data.objects[f"{acc}__{key}_rt"])
            fp = face_points(key)
            rec = {"scale": s, "fit_ok": bool(fit["ok"]), "runtime_push_m": round(push, 5),
                   "min_body_distance_m": round(float(f(W).min()), 5),
                   "min_body_distance_rt_mesh_m": round(float(frt(Wrt).min()), 5) if frt else None,
                   "min_face_distance_m": round(min_dist(Wrt, fp), 5),
                   "face_clear_ok": min_dist(Wrt, fp) >= FACE_CLEAR,
                   "tris_rt": tris_of(bpy.data.objects[f"{acc}__{key}_rt"]),
                   # transform of the canonical mesh in BODY space: Blender axes and glTF axes (bone 'body')
                   "transform_blender": {"translation_m": np.round(pos, 6).tolist(), "rotation_matrix": np.round(Rm, 6).tolist(),
                                         "uniform_scale": s},
                   "transform_gltf_body_space": {"translation_m": np.round(b2g(pos), 6).tolist(),
                                                 "rotation_quat_xyzw": np.round(mat_quat(
                                                     np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]) @ Rm @
                                                     np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])), 6).tolist(),
                                                 "uniform_scale": s},
                   "build_s": round(time.time() - t1, 1)}
            for k_ in ("seat_float_m", "seat_min_m", "embed_m", "knot_float_m", "x0", "y0", "axis_normal_weight", "slot_m_blender", "slot_drop", "bump_crest_m", "tilt_out_deg", "crown_above_eye_m"):
                if k_ in fit:
                    rec[k_] = fit[k_] if not isinstance(fit[k_], float) else round(fit[k_], 5)
            ko = keepout_clear(contract, W)
            if ko:
                rec["keepout_min_norm"] = {k: round(v, 3) for k, v in ko.items()}
                rec["keepout_ok"] = all(v >= 1.0 for v in ko.values())
            rec["rt_clear_ok"] = (rec["min_body_distance_rt_mesh_m"] or 0) >= 0.0004
            if acc == "acc_crown":   # band seat allowed (<= EMBED_MAX); upper crown checked by the fit (>= GAP)
                rec["rt_clear_ok"] = (rec["min_body_distance_rt_mesh_m"] or 0) >= -EMBED_MAX - 0.0005
                body_ok = rec["min_body_distance_m"] >= -EMBED_MAX - 2e-4
            else:
                body_ok = rec["min_body_distance_m"] >= GAP - 2e-4
            rec["pass"] = bool(rec["fit_ok"] and rec["face_clear_ok"] and rec["rt_clear_ok"] and rec.get("keepout_ok", True)
                               and body_ok)
            info["bodies"][key] = rec
            print("ACC_FIT", acc, key, json.dumps({k: v for k, v in rec.items() if not k.startswith("transform")}), flush=True)
        for o in (canon, canon_rt):
            o.hide_render = True
        if "--merge" in argv:   # rebuild only `keys`; keep the other bodies' objects + records from the current files
            others = [k for k in BODIES if k not in keys]
            names = [f"{acc}__{k}{sfx}" for k in others for sfx in ("", "_rt")]
            with bpy.data.libraries.load(str(ROOT / f"source/accessories/{acc}.blend"), link=False) as (src, dst):
                dst.objects = [n for n in names if n in src.objects]
            for o in dst.objects:
                if o is not None:
                    bpy.context.scene.collection.objects.link(o)
            old = json.loads((ROOT / f"source/accessories/{acc}.attachment.json").read_text(encoding="utf-8"))
            for k in others:
                if k in old["bodies"]:
                    info["bodies"][k] = old["bodies"][k]
            info["bodies"] = {k: info["bodies"][k] for k in BODIES if k in info["bodies"]}
            info["merged_rebuild"] = {"rebuilt": keys, "kept_from_previous": others}
        info["build_s"] = round(time.time() - t0, 1)
        info["pass"] = all(r["pass"] for r in info["bodies"].values())
        dst_blend = ROOT / f"source/accessories/{acc}.blend"
        tmp_blend = dst_blend.with_name(f"{acc}.tmp_save.blend")   # merge mode: the target is an open library
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_blend))
        bpy.ops.wm.read_factory_settings(use_empty=True)
        os.replace(tmp_blend, dst_blend)
        (ROOT / f"source/accessories/{acc}.attachment.json").write_text(
            json.dumps(info, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
        print("ACC_BUILT", acc, "pass" if info["pass"] else "FAIL", info["build_s"], "s", flush=True)


main()
