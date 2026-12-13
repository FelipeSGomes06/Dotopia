"""Phase 3 · T04 — where does the runtime eye float come from? (generic; used on the frog).

  blender -b --factory-startup --python scripts/validate/diagnose_runtime_face.py -- KEY OUT.json [BODY_BLEND]

Decomposes the runtime facial float/clearance of body KEY into separately measured contributions:
  body_rt   : chord sag of the runtime BODY facets vs the analytic surface, inside the facial contact region
              (eye patch + gaze slide + stroke) and elsewhere (dense barycentric samples per triangle)
  eye_rt    : chord sag of the runtime EYE / STROKE triangles (interior samples vs their own vertices) and their
              edge lengths; vertex-only vs triangle-interior clearance against the runtime body
  lift      : adaptive lift added by the build (components.json record)
  gaze      : float over the gaze table (same states as the build) measured against the runtime MESH and against
              the ANALYTIC surface (+ runtime lift): if the mesh figure >> analytic figure, the runtime body
              approximation dominates
  curvature : principal radius of the analytic surface at the eye centre (sphere fit of the contact region)
BODY_BLEND (optional) = an alternative body .blend (runtime mesh candidates, iteration probes).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import bodies, conform, facefit, outputs  # noqa: E402
from dotopia.meshsdf import MeshSDF  # noqa: E402

R = 0.5
argv = sys.argv[sys.argv.index("--") + 1:]
KEY, OUT = argv[0], Path(argv[1])
BODY_BLEND = Path(argv[2]) if len(argv) > 2 and not argv[2].startswith("--") else ROOT / f"source/bodies/body_{KEY}.blend"
FACES = json.loads((ROOT / "source/faces/faces.params.json").read_text(encoding="utf-8"))
fb, eo, st = FACES["bodies"][KEY], FACES["eyes_oval"], FACES["expr_relaxed_closed"]


def load_mesh(path, name):
    with bpy.data.libraries.load(str(path), link=False) as (_s, d):
        d.meshes = [name]
    me = d.meshes[0]
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    V = co.reshape(-1, 3)
    F = [list(p.vertices) for p in me.polygons]
    keys = {}
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks[1:]:
            k = np.empty(len(me.vertices) * 3)
            kb.data.foreach_get("co", k)
            keys[kb.name] = k.reshape(-1, 3)
    return V, F, keys


def tris(F):
    out = []
    for f in F:
        for i in range(1, len(f) - 1):
            out.append((f[0], f[i], f[i + 1]))
    return np.array(out)


BARY = np.array([(a, b, 1 - a - b) for a in np.linspace(0, 1, 7) for b in np.linspace(0, 1, 7) if a + b <= 1 + 1e-9])
BARY_IN = BARY[(BARY > 0.02).all(1)]


def interior(V, T):
    """(n_tri, n_samples, 3) interior points."""
    return np.einsum("sk,tkd->tsd", BARY_IN, V[T])


def edges_len(V, T):
    e = np.concatenate([V[T[:, 0]] - V[T[:, 1]], V[T[:, 1]] - V[T[:, 2]], V[T[:, 2]] - V[T[:, 0]]])
    return np.linalg.norm(e, axis=1)


if KEY == "sphere":       # T04: strict runtime measurements for all 11 bodies (sphere / bunny are not in bodies.py)
    def f(p):
        p = np.atleast_2d(np.asarray(p, float))
        return np.linalg.norm(p, axis=1) - 0.5
elif KEY == "bunny":
    from dotopia import bunny as _bunny
    f = _bunny.bunny_sdf(_bunny.load_params())
else:
    f = bodies.field(KEY)
Vb, Fb, _ = load_mesh(BODY_BLEND, f"body_{KEY}_rt")
Tb = tris(Fb)
f_rt = MeshSDF(Vb, Fb)
ex, ez = fb["eye_centre_R"]
res = {"key": KEY, "body_blend": (BODY_BLEND.relative_to(ROOT).as_posix() if BODY_BLEND.is_relative_to(ROOT) else BODY_BLEND.name), "body_rt_tris": int(len(Tb)),
       "lift_runtime_m": eo["lift_runtime_m"], "stroke_lift_runtime_m": st["lift_runtime_m"]}

# contact region: front points within (eye half-height + gaze slide + stroke margin) of each eye centre
centres = [conform.front_surface(f, [(sg * ex * R, ez * R)], 0.0, fb.get("face_yaw_deg", 0.0))[0] for sg in (1, -1)]
rad = eo["height_R"] * R * 0.5 + 0.03
cen_b = Vb[Tb].mean(1)
d_c = np.min([np.linalg.norm(cen_b - c, axis=1) for c in centres], 0)
region = d_c < rad
S = interior(Vb, Tb)
sag = f(S.reshape(-1, 3)).reshape(S.shape[:2]).min(1)            # < 0: facet interior below the analytic surface
vert_err = np.abs(f(Vb))
res["body_rt"] = {
    "contact_region_radius_m": round(rad, 4), "tris_in_contact_region": int(region.sum()),
    "edge_len_contact_m": {"mean": round(float(edges_len(Vb, Tb[region]).mean()), 4),
                           "max": round(float(edges_len(Vb, Tb[region]).max()), 4)},
    "edge_len_elsewhere_m": {"mean": round(float(edges_len(Vb, Tb[~region]).mean()), 4)},
    "facet_sag_contact_m": {"max": round(float(-sag[region].min()), 6), "p95": round(float(np.percentile(-sag[region], 95)), 6)},
    "facet_sag_elsewhere_m": {"max": round(float(-sag[~region].min()), 6)},
    "vertex_projection_error_max_m": round(float(vert_err.max()), 7)}
# curvature at the eye: sphere fit of the analytic surface around the eye centre
pts = conform.face_region_points(f, [(ex * R, ez * R)], eo["height_R"] * R * 0.6, fb.get("face_yaw_deg", 0.0))
c_, r_, _rms = conform.fit_sphere(pts)
res["curvature"] = {"sphere_fit_radius_eye_region_m": None if r_ is None else round(float(r_), 4)}

if "--body-only" in argv:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print("DIAG", json.dumps(res))
    sys.exit(0)
comp = json.loads((outputs.PREVIEWS / "components.json").read_text(encoding="utf-8")) if (outputs.PREVIEWS / "components.json").exists() else {}
face_blend = ROOT / f"source/faces/face__{KEY}.blend"
lim = comp.get(f"gaze_{KEY}", {}).get("limits_deg") or fb.get("gaze_correctives", {}).get("limits") or [6, 4, 0]
corr = fb.get("gaze_correctives")
gy, gp = tuple((corr or {}).get("grid", [7, 5]))
res["gaze_limits_deg"] = lim
for side, sg in (("left", 1),):
    c2 = (sg * ex * R, ez * R)
    table = facefit.gaze_table(f, c2, lim[0], lim[1], gy, gp, fb.get("face_yaw_deg", 0.0), lim[2] if len(lim) > 2 else 0.0)
    W = None
    if corr:
        pair = [(fld, conform.oval_patch(fld, c2, eo["width_R"] * R, eo["height_R"] * R, lf, sg_, rg_, None,
                                         fb.get("face_yaw_deg", 0.0))["verts"])
                for fld, lf, sg_, rg_ in ((f, eo["lift_m"], 64, 6), (f_rt, eo["lift_runtime_m"], 32, 2))]
        if corr.get("joint_strokes", True):   # same joint fit as avatar_components.build_face (strokes share W)
            ref_c_ = np.asarray(st.get("template_eye_centre_R", fb["eye_centre_R"]), float)
            s_f = (min(1.0, ex / ref_c_[0]) if st.get("scale_with_eye_spacing") else 1.0) * fb.get("stroke_scale", 1.0)
            cl_ = (np.array([ex, ez]) + (np.asarray(st["centreline_R"]) - ref_c_) * s_f
                   + np.asarray(fb["stroke_offset_R"])) * np.array([sg, 1.0]) * R
            pair += [(fld, conform.ribbon(fld, cl_, np.asarray(st["width_R"]) * R * np.sqrt(s_f), lf, smp, 3,
                                          fb.get("face_yaw_deg", 0.0))["verts"])
                     for fld, lf, smp in ((f, st["lift_m"], 72), (f_rt, st["lift_runtime_m"], 28))]
        W = facefit.corrective_weights_joint(pair, table, corr["basis"])
        T = facefit.table_states(table, W, sub=int(corr.get("verify_sub", 2)))
    else:
        T = facefit.table_states(table, None, sub=int(fb.get("verify_sub", 2)))
    for mesh, lift in ((f"eyes_oval_{side}_rt", eo["lift_runtime_m"]), (f"expr_relaxed_closed_{side}_rt", st["lift_runtime_m"])):
        V, F, K = load_mesh(face_blend, mesh)
        Te = tris(F)
        ck = {k: v for k, v in K.items() if k.startswith(facefit.CORR_PREFIX)} or None
        Si = interior(V, Te)
        own = np.einsum("sk,tk->ts", BARY_IN, f(V)[Te])                 # linear interp of the vertex values
        chord = (f(Si.reshape(-1, 3)).reshape(Si.shape[:2]) - own).min(1)
        rec = {"verts": len(V), "tris": int(len(Te)),
               "edge_len_m": {"mean": round(float(edges_len(V, Te).mean()), 4), "max": round(float(edges_len(V, Te).max()), 4)},
               "own_chord_sag_vs_analytic_m": round(float(-chord.min()), 6),
               "rest_vertex_clearance_rt_m": round(float(f_rt(V).min()), 6),
               "rest_interior_clearance_rt_m": round(float(f_rt(Si.reshape(-1, 3)).min()), 6),
               "rest_vertex_float_rt_m": round(float((f_rt(V) - lift).max()), 6),
               "rest_vertex_float_analytic_m": round(float((f(V) - lift).max()), 6)}
        if mesh.startswith("eyes"):
            rec["gaze_float_vs_runtime_mesh_m"] = round(facefit.max_float(f_rt, V, T, lift, ck), 6)
            rec["gaze_float_vs_analytic_m"] = round(facefit.max_float(f, V, T, lift, ck), 6)
            # per-ring breakdown of the rest float (centre / inner ring / outer ring)
            fr = f_rt(V) - lift
            seg = (len(V) - 1) // 2
            rec["rest_float_by_ring_m"] = {"centre": round(float(fr[0]), 6), "ring1_max": round(float(fr[1:1 + seg].max()), 6),
                                           "ring2_max": round(float(fr[1 + seg:].max()), 6)}
        a_l = comp.get(f"face__{KEY}", {}).get(mesh, {}).get("adaptive_lift")
        if a_l:
            rec["adaptive_lift_build"] = {k: a_l[k] for k in ("min_before_m", "min_after_m", "max_added_lift_m", "verts_raised")}
        res[mesh] = rec
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
print("DIAG", json.dumps(res))
