"""Avatar system validation (Phase 2 · T02; generic successor of validate_pixie.py).

  blender -b --factory-startup --python scripts/validate/validate_avatar.py
Output: previews/phase-03-bodies/validation/validation_avatar.json (T02 run kept in phase-02-avatar-system)

Covers every composition of compose_dotopia.COMBOS: geometry, budgets, rig vs generic contract,
facial conformity (source -> analytic SDF, runtime -> runtime MESH), per-frame no-penetration of the
facial features through the whole showcase (blink, gaze, relax_in/out, idle body motion combined),
facial coverage continuity in transitions, render-based fragmentation regression (face_regression.py
output), accessory clearance through the shared clearance module (contract keepouts + secondary
motion extremes), accessory shading, shared material graphs and colour tests (material_metrics.py
output), modular sharing, experimental GLBs, Phase 1 regression.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "generate"))
from dotopia import bodies, bunny, clearance, conform, expressions, facefit, gazepose, glb  # noqa: E402
from dotopia import outputs  # noqa: E402  T02 output isolation
from dotopia.meshsdf import MeshSDF  # noqa: E402

PREV = ROOT / "previews/phase-02-avatar-system"          # T02 evidence (material / accessory metrics, T01 detection)
P3 = outputs.PREVIEWS                  # T03 outputs (this run)
OUT = P3 / "validation/validation_avatar.json"
COMPS = ROOT / "source/composites"
R, H = 0.5, 0.75
RES = {"checks": {}, "info": {}}
BUNNY_F = bunny.bunny_sdf(bunny.load_params())
FACES = json.loads((ROOT / "source/faces/faces.params.json").read_text(encoding="utf-8"))
ALL = ["avatar_sphere_white_smooth", "preset_pixie", "avatar_sphere_coral_smooth", "avatar_sphere_blue_fuzzy",
       "avatar_bunny_purple_smooth_hp", "avatar_bunny_lime_smooth", "test_sphere_pink_fuzzy_hp"]
NEW = {"capsule": ["avatar_capsule_white_smooth", "avatar_capsule_teal_smooth_hp", "avatar_capsule_cyan_fuzzy",
                   "avatar_capsule_magenta_fuzzy_relaxed"],
       "rounded_triangle": ["avatar_triangle_white_smooth", "avatar_triangle_coral_smooth_hp", "avatar_triangle_yellow_fuzzy",
                            "avatar_triangle_blue_fuzzy_relaxed"],
       "flower": ["avatar_flower_white_smooth", "avatar_flower_purple_smooth_hp", "avatar_flower_lime_fuzzy",
                  "avatar_flower_pink_fuzzy_relaxed"],
       # Phase 3 · T03 (Batch II)
       "frog": ["avatar_frog_white_smooth", "avatar_frog_lime_smooth_hp", "avatar_frog_teal_fuzzy",
                "avatar_frog_yellow_fuzzy_relaxed"],
       "heart": ["avatar_heart_white_smooth", "avatar_heart_pink_smooth_hp", "avatar_heart_magenta_fuzzy",
                 "avatar_heart_coral_fuzzy_relaxed"],
       "butterfly": ["avatar_butterfly_white_smooth", "avatar_butterfly_blue_smooth_hp", "avatar_butterfly_purple_fuzzy",
                     "avatar_butterfly_cyan_fuzzy_relaxed"],
       # Phase 3 · T04 (Batch III)
       "rosette": ["avatar_rosette_white_smooth", "avatar_rosette_teal_smooth_hp", "avatar_rosette_coral_fuzzy",
                   "avatar_rosette_purple_fuzzy_relaxed"],
       "rounded_polygon": ["avatar_polygon_white_smooth", "avatar_polygon_yellow_smooth_hp", "avatar_polygon_blue_fuzzy",
                           "avatar_polygon_lime_fuzzy_relaxed"],
       "rounded_diamond": ["avatar_diamond_white_smooth", "avatar_diamond_magenta_smooth_hp", "avatar_diamond_yellow_fuzzy",
                           "avatar_diamond_cyan_fuzzy_relaxed"]}
ALL += [c for v in NEW.values() for c in v]
KEY_OF = {c: k for k, v in NEW.items() for c in v}
MAX_ADDED_LIFT = 0.006   # sanity bound for the adaptive lift (m)
# Phase 3 · T03 — runtime gaze tolerance (ChatGPT review of T02): the 1 mm objective stays the STRICT target; a
# provisional PRODUCTION ceiling of 1.5 mm applies to the runtime eye only, with positive clearance (checked by the
# clearance checks) — exceptions listed in RES["provisional_exceptions"]; final acceptance = Minecraft integration.
STRICT_FLOAT_M = 0.0010
PROVISIONAL_RUNTIME_FLOAT_M = 0.0015
STRICT_PREFIX = "face.gaze_float_within_target_with_correctives."


def sphere_f(p):
    return np.linalg.norm(p, axis=1) - R


SDF = {"bunny": BUNNY_F, "sphere": sphere_f, **{k: bodies.field(k) for k in bodies.NEW_BODIES}}


def check(name, ok, **info):
    RES["checks"][name] = {"pass": bool(ok), **{k: _clean(v) for k, v in info.items()}}
    print(("PASS " if ok else "FAIL ") + name, json.dumps({k: _clean(v) for k, v in info.items()})[:240])


def _clean(v):
    if isinstance(v, (np.floating, float)):
        return float(f"{float(v):.6g}")
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, np.ndarray):
        return [_clean(x) for x in v.tolist()]
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    return v


def open_blend(name):
    bpy.ops.wm.open_mainfile(filepath=str(COMPS / f"{name}.blend"))
    return json.loads(bpy.context.scene["composition"])


def contract(key):
    return json.loads((ROOT / f"source/bodies/contracts/body_{key}.contract.json").read_text(encoding="utf-8"))


def local_verts(obj, key=None):
    me = obj.data
    co = np.empty(len(me.vertices) * 3)
    (me.shape_keys.key_blocks[key].data if key else me.vertices).foreach_get("co", co)
    return co.reshape(-1, 3)


def topo(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    areas = np.array([f.calc_area() for f in bm.faces])
    vol = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in bm.faces) / 3.0
    r = {"tris": sum(len(f.verts) - 2 for f in bm.faces),
         "non_manifold": sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary),
         "boundary": sum(1 for e in bm.edges if e.is_boundary),
         "non_contiguous": sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous),
         "degenerate": int((areas < 1e-10).sum()), "min_face_area": float(areas.min()), "signed_volume": vol,
         "euler": len(bm.verts) - len(bm.edges) + len(bm.faces)}
    bm.free()
    return r


def mesh_hash(obj):
    return hashlib.sha256(local_verts(obj).round(7).tobytes()).hexdigest()[:16]


def stop_anim():
    arm = bpy.data.objects["rig_dotopia"]
    arm.animation_data.action = None
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.shape_keys and o.data.shape_keys.animation_data:
            o.data.shape_keys.animation_data.action = None
    bpy.context.scene.frame_set(1)


# --------------------------------------------------------------------------------------- geometry

BUDGET = {"body_bunny_rt": 4000, "body_sphere_rt": 4000, "body_capsule_rt": 4000, "body_rounded_triangle_rt": 4000,
          "body_flower_rt": 4000, "body_frog_rt": 4000, "body_heart_rt": 4000, "body_butterfly_rt": 4000,
          "body_rosette_rt": 4000, "body_rounded_polygon_rt": 4000, "body_rounded_diamond_rt": 4000, "eyes_oval_left_rt": 128, "eyes_oval_right_rt": 128,
          "expr_relaxed_closed_left_rt": 160, "expr_relaxed_closed_right_rt": 160}
EYE_STYLE_BUDGET_1T, EYE_STYLE_BUDGET_2T = 128, 288   # Phase 4 · T01: runtime eye (per eye) one-tone / two-tone styles
BUDGET_HP = {"frame": 1000, "cushion_left": 300, "cushion_right": 300}
# Phase 3 · T04 — explicit, limited budget exceptions (spec §4: allowed when justified; reported as EXCEPTIONS, the
# nominal limit stays in BUDGET). frog: local refinement of the runtime body under the eyes (runtime facial float)
BUDGET_EXCEPTIONS = {"body_frog_rt": {"nominal": 4000, "granted": 4500,
                                      "reason": "T04: refino local do corpo runtime sob os olhos (flutuação runtime 2,53 -> 0,94 mm); 4.432 tris = +472 sobre a T03, 432 acima do nominal"}}


def geometry_checks(comp_name, key):
    open_blend(comp_name)
    tps = {}
    closed = [f"body_{key}_rt"] + ([f"body_{key}"] if key != "sphere" else []) + \
        [o.name for o in bpy.data.objects if o.name.startswith("acc_")]
    for n in closed:
        t = topo(bpy.data.objects[n])
        tps[n] = t
        check(f"geo.closed.{comp_name}.{n}", t["non_manifold"] == 0 and t["boundary"] == 0 and t["non_contiguous"] == 0
              and t["degenerate"] == 0 and t["euler"] == 2 and t["signed_volume"] > 0, tris=t["tris"], euler=t["euler"])
    for n in [o.name for o in bpy.data.objects if o.name.startswith(("eyes_", "expr_"))]:   # T01: any eye style
        t = topo(bpy.data.objects[n])
        tps[n] = t
        check(f"geo.sheet.{comp_name}.{n}", t["non_manifold"] == 0 and t["non_contiguous"] == 0 and t["degenerate"] == 0,
              tris=t["tris"])
    f = SDF[key]
    for n in (f"body_{key}", f"body_{key}_rt"):
        o = bpy.data.objects[n]
        fc = np.array([p.center for p in o.data.polygons])
        fn = np.array([p.normal for p in o.data.polygons])
        agree = float(((fn * conform.normals(f, fc)).sum(1) > 0).mean())
        check(f"geo.normals_outward.{comp_name}.{n}", agree > 0.999, agreement=agree)
        check(f"geo.on_surface.{comp_name}.{n}", float(np.abs(f(local_verts(o))).max()) < 1e-5,
              vert_abs_max_m=float(np.abs(f(local_verts(o))).max()))
    bud = {**{k: v for k, v in BUDGET.items() if k in tps},
           **{n: (EYE_STYLE_BUDGET_2T if "face_layers" in bpy.data.objects[n] else EYE_STYLE_BUDGET_1T)
              for n in tps if n.startswith("eyes_") and n.endswith("_rt") and n not in BUDGET},
           **{n: BUDGET_HP[n.split("_")[2] if "frame" in n else "_".join(n.split("__")[0].split("_")[2:4])]
              for n in tps if n.startswith("acc_") and n.endswith("_rt")}}
    exc = {n: dict(BUDGET_EXCEPTIONS[n], tris=tps[n]["tris"]) for n in bud if n in BUDGET_EXCEPTIONS
           and bud[n] < tps[n]["tris"] <= BUDGET_EXCEPTIONS[n]["granted"]}
    over = {n: (tps[n]["tris"], b) for n, b in bud.items() if tps[n]["tris"] > b and n not in exc}
    check(f"budget.runtime.{comp_name}", not over, over=over, exceptions=exc,
          total_runtime_tris=sum(tps[n]["tris"] for n in tps if n.endswith("_rt")))
    if exc:
        RES.setdefault("exceptions", {})[f"budget.runtime.{comp_name}"] = exc
    RES["info"].setdefault("polycount", {})[comp_name] = {n: t["tris"] for n, t in tps.items()}


def rig_checks(comp_name, key):
    open_blend(comp_name)
    arm = bpy.data.objects["rig_dotopia"]
    expected = {"root": None, "hover": "root", "body_motion": "hover", "body": "body_motion", "face": "body",
                "eyes_gaze": "face", "eye_left": "eyes_gaze", "eye_right": "eyes_gaze", "glasses_anchor": "face",
                "head_anchor": "body", "left_anchor": "body", "right_anchor": "body", "bottom_anchor": "body",
                "secondary_motion": "body"}
    got = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
    check(f"rig.hierarchy.{comp_name}", got == expected, bones=len(got))
    c = contract(key)

    def b(v):
        return Vector((v[0], -v[2], v[1] + H))
    d = (arm.data.bones["eyes_gaze"].head_local - b(c["slots"]["eyes"]["gaze"]["pivot_position"])).length
    errs = {n: (arm.data.bones[n].head_local - b(c["anchors"][n]["position"])).length
            for n in ("glasses_anchor", "head_anchor", "left_anchor", "right_anchor", "bottom_anchor")}
    check(f"rig.matches_contract.{comp_name}", d < 1e-6 and max(errs.values()) < 1e-6, gaze_pivot_m=d, anchors_m=errs)


# ------------------------------------------------------------------------------------------ face

def fields(key, comp_name=None):
    """(source field, runtime field) for a body: analytic SDF and the runtime MESH of the composition."""
    rt = MeshSDF.from_object(bpy.data.objects[f"body_{key}_rt"])
    return SDF[key], rt


def conformity_checks(comp_name, key):
    open_blend(comp_name)
    f_src, f_rt = fields(key)
    eo, st = FACES["eyes_oval"], FACES["expr_relaxed_closed"]
    arm = bpy.data.objects["rig_dotopia"]
    pivot = np.array(arm.data.bones["eyes_gaze"].head_local) - np.array([0, 0, H])
    res = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith(("eyes_", "expr_")):
            continue
        rt = o.name.endswith("_rt")
        f = f_rt if rt else f_src
        le = eo["lift_runtime_m" if rt else "lift_m"]
        ls = st["lift_runtime_m" if rt else "lift_m"]
        side = "left" if "_left" in o.name else "right"
        eo_obj = gazepose.eye_object(bpy.data.objects, side)          # T01: any eye style
        tab = gazepose.table_from_obj(eo_obj)
        Wc = np.asarray(json.loads(eo_obj["gaze_corrective"])["weights"]) if "gaze_corrective" in eo_obj else None
        # Phase 4 · T01: the CONTRACT state set (bilinear quaternion nlerp + bilinear signed weights, sub 4) — the
        # same implementation as the build and the exported contract; the T02–T04 2-corner diagonal midpoints are
        # not renderer states (interp_equivalence.py) and are kept as a separate diagnostic stress test below
        T = facefit.contract_states(tab, Wc)
        T_stress = facefit.diagonal_stress_states(tab, Wc)
        ckeys = {nm: local_verts(o, nm) for nm in (facefit.corr_names(Wc.shape[2]) + facefit.corr_names(Wc.shape[2], True)
                                                    + facefit.corr_names(Wc.shape[2], half=True) if Wc is not None else [])
                 if nm in o.data.shape_keys.key_blocks}   # T01: half twins only where present
        if o.name.startswith("eyes_"):
            v, bl, hd = local_verts(o), local_verts(o, "blink"), local_verts(o, "hide")
            states = {"rest": v, "blink": bl, "hidden_state": bl + hd - v}
            # T03: half blink (the linear path is a chord; before T03 only its end points were checked here)
            bb = (local_verts(o, "blink_bulge") - v) if o.data.shape_keys and "blink_bulge" in o.data.shape_keys.key_blocks else 0.0
            states["half_blink"] = 0.5 * (v + bl) + bb
            lift = le
        else:
            v = local_verts(o)
            mid, line, van = (local_verts(o, k) for k in ("relax_mid", "relax_line", "relax_vanish"))
            states = {"rest": v, "mid": mid, "line": line, "vanished_state": line + van - v}
            lift = ls
        r = {"fitted_to": "runtime mesh" if rt else "analytic SDF"}
        for nm, P in states.items():
            d = f(P)
            r[nm] = {"min_m": float(d.min()), "max_above_lift_m": float((d - lift).max())}
        coup = {"rest": {}, "blink": {"blink": 1.0}, "hidden_state": {"blink": 1.0}, "half_blink": {"blink": 0.5},
                "mid": {"relax_mid": 1.0},
                "line": {"relax_line": 1.0}, "vanished_state": {"relax_line": 1.0, "relax_vanish": 1.0}}

        def at(P, tr, st="rest"):   # T02 coupling: open / closed twins split by the expression state
            return P + sum((w * (ckeys[nm] - v) for nm, w in facefit.coupled(tr[2], coup[st]).items() if nm in ckeys),
                           np.zeros_like(v))
        # T02: gaze x EVERY morph state (combined gaze + blink / relax), correctives included
        r["gaze_table_min_clearance_m"] = min(float(f(at(P, tr, st) @ tr[0].T + tr[1]).min())
                                              for st, P in states.items() for tr in T)
        r["diagnostic_diagonal_stress_min_clearance_m"] = min(float(f(at(P, tr, st) @ tr[0].T + tr[1]).min())
                                                               for st, P in states.items() for tr in T_stress)
        r["gaze_max_float_above_lift_m"] = max(float((f(at(v, tr) @ tr[0].T + tr[1]) - lift).max()) for tr in T)
        # T03: clearance at the CENTROID of every rendered triangle (the vertex checks above miss the chord sag of a
        # face over strongly curved relief; found by the render regression on the frog protrusions)
        o.data.calc_loop_triangles()
        tri = np.array([lt.vertices[:] for lt in o.data.loop_triangles], int)
        r["gaze_table_min_clearance_tri_centroid_m"] = min(
            float(f((at(P, tr, st) @ tr[0].T + tr[1])[tri].mean(axis=1)).min()) for st, P in states.items() for tr in T)
        r["gaze_correctives"] = sorted(ckeys)
        res[o.name] = r
    tol = 2e-5
    tgt = facefit.TARGET_M

    def ok_states(r):
        return all(r[k]["min_m"] >= tgt - tol and r[k]["max_above_lift_m"] <= MAX_ADDED_LIFT for k in r
                   if isinstance(r[k], dict)) and r["gaze_table_min_clearance_m"] >= tgt - tol
    eye_ok = all(ok_states(r) for n, r in res.items() if n.startswith("eyes"))
    cen = {n: round(r["gaze_table_min_clearance_tri_centroid_m"], 6) for n, r in res.items()}
    check(f"face.triangle_centroid_clearance_all_states.{comp_name}", min(cen.values()) > 0.0,
          min_m=cen, target_m=tgt, kind="no_penetration",
          note="centroides dos triângulos renderizados, todos os estados × olhar; passa se > 0 (sem penetração); "
               "valores abaixo do alvo de 0,6 mm ficam registrados")
    RES["info"].setdefault("tri_centroid_clearance_m", {})[comp_name] = cen
    check(f"face.triangle_centroid_clearance_target.{comp_name}", min(cen.values()) >= tgt - tol, min_m=cen,
          target_m=tgt, kind="strict_target")
    corr = {n: r for n, r in res.items() if r["gaze_correctives"]}
    if corr:   # T02 PoC requirement: open eye within 1 mm of its rest lift over the whole gaze range (source AND runtime)
        fl = {n: r["gaze_max_float_above_lift_m"] for n, r in corr.items() if n.startswith("eyes")}
        check(f"face.gaze_float_within_target_with_correctives.{comp_name}", max(fl.values()) <= STRICT_FLOAT_M + 1e-6,
              target_m=STRICT_FLOAT_M, float_m=fl, kind="strict_target")
    # T03 provisional production acceptance (every body): source eye <= 1 mm, runtime eye <= 1.5 mm
    fl_all = {n: r["gaze_max_float_above_lift_m"] for n, r in res.items() if n.startswith("eyes")}
    src_ok = all(v <= STRICT_FLOAT_M + 1e-6 for n, v in fl_all.items() if not n.endswith("_rt"))
    rt_ok = all(v <= PROVISIONAL_RUNTIME_FLOAT_M + 1e-6 for n, v in fl_all.items() if n.endswith("_rt"))
    check(f"face.gaze_float_provisional_production.{comp_name}", src_ok and rt_ok, source_target_m=STRICT_FLOAT_M,
          runtime_ceiling_m=PROVISIONAL_RUNTIME_FLOAT_M, float_m=fl_all, kind="provisional",
          note="teto provisório aprovado na revisão da T02; clearance positiva verificada nos checks face.*_clearance_*")
    exc = {n: v for n, v in fl_all.items() if n.endswith("_rt") and STRICT_FLOAT_M < v <= PROVISIONAL_RUNTIME_FLOAT_M}
    if exc:
        RES.setdefault("provisional_exceptions", {})[comp_name] = {n: round(v, 6) for n, v in exc.items()}
    RES["info"].setdefault("gaze_float_m", {})[comp_name] = {n: r["gaze_max_float_above_lift_m"] for n, r in res.items()
                                                             if n.startswith("eyes")}
    st_ok = all(ok_states(r) for n, r in res.items() if n.startswith("expr"))
    RES["info"].setdefault("diagnostic_diagonal_stress_min_clearance_m", {})[comp_name] = {
        n: round(r["diagnostic_diagonal_stress_min_clearance_m"], 6) for n, r in res.items()}
    check(f"face.eyes_clearance_target_all_morphs_and_gaze.{comp_name}", eye_ok, target_m=tgt, details={n: r for n, r in res.items() if n.startswith("eyes")})
    check(f"face.stroke_clearance_target_all_morphs_and_gaze.{comp_name}", st_ok, target_m=tgt, details={n: r for n, r in res.items() if n.startswith("expr")})
    check(f"face.runtime_fitted_to_runtime_mesh.{comp_name}",
          all(r["fitted_to"] == "runtime mesh" for n, r in res.items() if n.endswith("_rt")))
    check(f"face.lift_order.{comp_name}", st["lift_m"] > eo["lift_m"] > 0 and st["lift_runtime_m"] > eo["lift_runtime_m"] > 0,
          eye=[eo["lift_m"], eo["lift_runtime_m"]], stroke=[st["lift_m"], st["lift_runtime_m"]])


def raster_area(tris2d, lo, hi, n=160):
    """Union area (cells) of 2D triangles on an n x n grid over [lo, hi]."""
    g = np.zeros((n, n), bool)
    xs = np.linspace(lo[0], hi[0], n)
    ys = np.linspace(lo[1], hi[1], n)
    X, Y = np.meshgrid(xs, ys)
    for a, b, c in tris2d:
        mn, mx = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
        ix = (xs >= mn[0]) & (xs <= mx[0])
        iy = (ys >= mn[1]) & (ys <= mx[1])
        if not ix.any() or not iy.any():
            continue
        sx, sy = X[np.ix_(iy, ix)], Y[np.ix_(iy, ix)]
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-14:
            continue
        l1 = ((b[1] - c[1]) * (sx - c[0]) + (c[0] - b[0]) * (sy - c[1])) / d
        l2 = ((c[1] - a[1]) * (sx - c[0]) + (a[0] - c[0]) * (sy - c[1])) / d
        inside = (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)
        g[np.ix_(iy, ix)] |= inside
    return int(g.sum())


def transition_checks(comp_name, key):
    """Every showcase frame (blink, gaze, relax_in/out, idle body motion and ear sway combined):
    no facial vertex below the body (source: SDF, runtime: runtime mesh); visible facial area per eye
    never drops below 60 % of the closed-eye area outside blinks (no premature disappearance)."""
    open_blend(comp_name)
    f_src, f_rt = fields(key)
    sc = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    body = {False: bpy.data.objects[f"body_{key}"], True: bpy.data.objects[f"body_{key}_rt"]}
    feats = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("eyes_", "expr_"))]
    worst, worst_at = {}, {}
    area = {}
    for fr in range(1, 361):
        sc.frame_set(fr)
        deps = bpy.context.evaluated_depsgraph_get()
        for o in feats:
            rt = o.name.endswith("_rt")
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            M = np.array(body[rt].matrix_world.inverted() @ o.matrix_world)
            co = np.array([v.co[:] for v in me.vertices])
            P = co @ M[:3, :3].T + M[:3, 3]
            polys = [list(p.vertices) for p in me.polygons]
            ev.to_mesh_clear()
            d = float((f_rt if rt else f_src)(P).min())
            if d < worst.get(o.name, 1e9):
                worst[o.name], worst_at[o.name] = d, fr
            if rt:  # front-projected area (body-local x,z) per side, union of eye + stroke
                side = "left" if "_left" in o.name else "right"
                tris = [(P[p[0]][[0, 2]], P[p[i]][[0, 2]], P[p[i + 1]][[0, 2]]) for p in polys for i in range(1, len(p) - 1)]
                area.setdefault((fr, side), []).extend(tris)
    min_clear = min(worst.values())
    check(f"face.no_penetration_all_showcase_frames.{comp_name}", min_clear > 0.0,
          min_clearance_m=min_clear, worst_per_object_m=worst, worst_frame=worst_at)
    check(f"face.clearance_target_all_showcase_frames.{comp_name}", min_clear >= facefit.TARGET_M - 2e-5,
          target_m=facefit.TARGET_M, min_clearance_m=min_clear)
    sg = {"left": 1, "right": -1}
    ex, ez = FACES["bodies"][key]["eye_centre_R"]
    cov = {}
    style_eye = {s: gazepose.eye_object(bpy.data.objects, s) for s in sg}
    for (fr, side), tris in area.items():
        if style_eye[side].name.startswith("eyes_oval"):
            cx = sg[side] * ex * R
            cov[(fr, side)] = raster_area(tris, (cx - 0.20, ez * R - 0.12), (cx + 0.20, ez * R + 0.12))
        else:   # T01: window around THIS style's eye (taller styles: vertical pupil 0.51 R)
            c = style_eye[side]["eye_centre_surface"]
            cov[(fr, side)] = raster_area(tris, (c[0] - 0.22, c[2] - 0.18), (c[0] + 0.22, c[2] + 0.18))
    blink = set(range(40, 53)) | set(range(300, 313))
    ref = {s: cov[(43, s)] for s in ("left", "right")}  # closed eye (blink fully shut)
    ratio = {s: min(cov[(fr, s)] / max(ref[s], 1) for fr in range(1, 361) if fr not in blink) for s in ref}
    trans = {s: [cov[(fr, s)] for fr in range(105, 128)] for s in ref}
    check(f"face.coverage_continuous_in_transitions.{comp_name}", min(ratio.values()) >= 0.6,
          min_area_ratio_vs_closed_eye=ratio, closed_eye_cells=ref, relax_in_cells=trans)


def face_regression_checks():
    runs = [("preset_pixie", "B"), ("preset_pixie", "A"), ("avatar_sphere_white_smooth", "B"),
            ("avatar_capsule_magenta_fuzzy_relaxed", "B"), ("avatar_triangle_blue_fuzzy_relaxed", "B"),
            ("avatar_flower_pink_fuzzy_relaxed", "B"), ("avatar_capsule_white_smooth", "B"),
            ("avatar_triangle_white_smooth", "B"), ("avatar_flower_white_smooth", "B"),
            # Phase 3 · T03 (Batch II) — added after the final chain showed the list did not cover them
            ("avatar_frog_white_smooth", "B"), ("avatar_heart_white_smooth", "B"),
            ("avatar_butterfly_white_smooth", "B"), ("avatar_frog_yellow_fuzzy_relaxed", "B"),
            ("avatar_heart_coral_fuzzy_relaxed", "B"), ("avatar_butterfly_cyan_fuzzy_relaxed", "B"),
            # Phase 3 · T04 (Batch III)
            ("avatar_rosette_white_smooth", "B"), ("avatar_polygon_white_smooth", "B"), ("avatar_diamond_white_smooth", "B"),
            ("avatar_rosette_purple_fuzzy_relaxed", "B"), ("avatar_polygon_lime_fuzzy_relaxed", "B"),
            ("avatar_diamond_cyan_fuzzy_relaxed", "B")]
    for comp, v in runs:
        if True:
            p = P3 / f"face_regression/{comp}_{v}/face_regression.json"
            if not p.exists():
                check(f"face.render_regression.{comp}.{v}", False, reason="face_regression.py output missing")
                continue
            d = json.loads(p.read_text(encoding="utf-8"))
            check(f"face.render_regression.{comp}.{v}", d["pass"], frames=d["frames"], views=d["views"],
                  failures=d["failures"][:10])
    diag = {r: P3 / f"face_regression/diag_flower_f113_res{r}/face_regression.json" for r in (768, 1024)}
    if all(q.exists() for q in diag.values()):   # T03 diagnosis of the 512 px flower failure (frames 110-116)
        dd = {r: json.loads(q.read_text(encoding="utf-8")) for r, q in diag.items()}
        check("face.render_regression_flower_f113_highres_diagnostic", all(d["pass"] for d in dd.values()),
              results={r: {"pass": d["pass"], "frames": d["frames"], "failures": d["failures"]} for r, d in dd.items()},
              note="diagnóstico: NÃO substitui os checks de 512 px, que continuam reprovados")
    p = P3 / "face_regression/task01_pixie_golden_B/face_regression.json"
    if p.exists():  # the test must DETECT the T01 artifact (proves it is a real regression test)
        d = json.loads(p.read_text(encoding="utf-8"))
        check("face.render_regression_detects_task01_artifact", not d["pass"], task01_failures=len(d["failures"]),
              examples=d["failures"][:6])


# ----------------------------------------------------------------------------------- accessories

def accessory_checks(comp_name, key):
    open_blend(comp_name)
    stop_anim()
    c = contract(key)
    f_src = SDF[key]
    parts = {o.name: o for o in bpy.data.objects if o.name.startswith("acc_")}
    if not parts:
        return
    cl = clearance.check_composition(key, c, R)   # same gate as compose_dotopia (iterative workflow)
    check(f"acc.clearance_via_contract.{comp_name}", cl["ok"], min_gap_m=cl["min_gap_m"], states=cl["states"],
          details=cl["details"])
    cush = {n: float(f_src(local_verts(o)).min()) for n, o in parts.items() if "cushion" in n and not n.endswith("_rt")}
    check(f"acc.cushion_contact.{comp_name}", all(0.0015 <= v <= 0.006 for v in cush.values()), min_m=cush)
    comp = open_blend(comp_name)
    arm = bpy.data.objects["rig_dotopia"]
    sc = bpy.context.scene
    dev, ref = 0.0, None
    o = next(x for x in bpy.data.objects if x.name.startswith("acc_") and "frame" in x.name and not x.name.endswith("_rt"))
    for fr in range(1, 361, 17):
        sc.frame_set(fr)
        rel = (arm.matrix_world @ arm.pose.bones["body"].matrix).inverted() @ o.matrix_world
        ref = ref or rel.copy()
        dev = max(dev, max(abs(a - b) for ra, rb in zip(rel, ref) for a, b in zip(ra, rb)))
    check(f"acc.rigid_follow_body.{comp_name}", dev < 1e-5, max_matrix_dev=dev, composition=comp["name"])


def accessory_shading_checks():
    """Runtime accessory material: own colour (independent of the body), neutral highlight term present,
    identical across compositions (purple smooth bunny vs pink fuzzy bunny vs pink fuzzy sphere)."""
    sig = {}
    for comp in ("preset_pixie", "avatar_bunny_purple_smooth_hp", "test_sphere_pink_fuzzy_hp"):
        open_blend(comp)
        for m in bpy.data.materials:
            if m.name.startswith("mat_hp_") and m.name.endswith("__matcap"):
                alb = next(nd for nd in m.node_tree.nodes if nd.label == "albedo").inputs[7].default_value[:3]
                sig.setdefault(m.name, set()).add((m.get("shader_model"), round(m.get("spec_level", -1), 4),
                                                   tuple(round(x, 5) for x in alb)))
    same = all(len(v) == 1 for v in sig.values()) and len(sig) == 2
    split = all(next(iter(v))[0] == "matcap_split" and next(iter(v))[1] > 0 for v in sig.values())
    check("acc.shading_shared_and_independent_of_body", same and split, materials={k: list(v) for k, v in sig.items()})
    p = PREV / "accessory_shading/accessory_metrics.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        a, b = d["after"], d["before"]
        check("acc.runtime_volume_readability", a["lum_p95_p05"] > 2.0 * b["lum_p95_p05"] and a["lum_mean"] < 0.08,
              before=b, after=a, note="contraste de volume ↑ sem clarear o preto (luminância média baixa)")


# ------------------------------------------------------------------------------------- animation

def anim_checks():
    open_blend("preset_pixie")
    acts = {a.name for a in bpy.data.actions}
    need = ["idle", "gaze", "showcase"] + [f"{c}__{o}" for c in ("blink", "relax_in", "relax_out", "showcase")
                                           for o in ("eyes_oval_left", "eyes_oval_left_rt")] + \
           [f"{c}__{o}" for c in ("relax_in", "relax_out", "showcase") for o in ("expr_relaxed_closed_left_rt",)] + \
           ["idle__body_bunny", "showcase__body_bunny", "idle__body_bunny_rt"]
    missing = [n for n in need if n not in acts]
    check("anim.clips_present", not missing, missing=missing, total_actions=len(acts))
    sc = bpy.context.scene
    arm = bpy.data.objects["rig_dotopia"]
    eye = bpy.data.objects["eyes_oval_left_rt"].data.shape_keys
    stroke = bpy.data.objects["expr_relaxed_closed_left_rt"].data.shape_keys
    body = bpy.data.objects["body_bunny"].data.shape_keys
    morphs = expressions.EYE_MORPHS + expressions.STROKE_MORPHS

    def state(fr):
        sc.frame_set(fr)
        s = {k: (eye if k in expressions.EYE_MORPHS else stroke).key_blocks[k].value for k in morphs}
        s.update(earL=body.key_blocks["ear_left_sway"].value, earR=body.key_blocks["ear_right_sway"].value,
                 hover=tuple(arm.pose.bones["hover"].location))
        return s
    s1, s361 = state(1), state(361)
    loop_err = max(abs(s1[k] - s361[k]) for k in morphs + ["earL", "earR"])
    loop_err = max(loop_err, max(abs(a - b) for a, b in zip(s1["hover"], s361["hover"])))
    check("anim.showcase_loops", loop_err < 2e-3, error=loop_err)
    for fr, exp in ((200, "expr_relaxed_closed"), (60, "expr_neutral"), (43, "expr_blink")):
        s = state(fr)
        err = max(abs(s[k] - v) for k, v in expressions.EXPR_STATE[exp].items())
        check(f"anim.state_{exp}_at_f{fr}", err < 1e-3, error=err)
    ears = [state(f)[k] for f in range(1, 361, 5) for k in ("earL", "earR")]
    check("anim.ear_sway_restrained", min(ears) >= -1e-3 and max(ears) <= 0.45, min=min(ears), max=max(ears),
          max_deg=max(ears) * bunny.load_params().get("ear_sway_deg", 8.0))
    vals = [state(f) for f in range(1, 361)]
    over = max(max(v[k] for v in vals) for k in morphs)
    under = min(min(v[k] for v in vals) for k in morphs)
    check("anim.morph_weights_bounded", under >= -0.02 and over <= 1.02, min=under, max=over)


# ------------------------------------------------------------------------------------- materials

def material_checks():
    sig = {}
    for comp in ("preset_pixie", "avatar_sphere_blue_fuzzy", "test_sphere_pink_fuzzy_hp"):
        open_blend(comp)
        for m in bpy.data.materials:
            if m.name.startswith("mat_fuzzy__") and m.node_tree:
                kind = m.name.split("__")[-1]
                sig.setdefault(kind, set()).add((tuple(sorted(n.bl_idname for n in m.node_tree.nodes)), len(m.node_tree.links)))
    check("mat.fuzzy_graph_independent_of_colour_and_body", all(len(v) == 1 for v in sig.values()) and len(sig) == 2,
          variants={k: len(v) for k, v in sig.items()})
    p = PREV / "material/final/material_metrics.json"
    if not p.exists():
        check("mat.metrics_present", False, reason="material_metrics.json (final) missing")
        return
    m = json.loads(p.read_text(encoding="utf-8"))
    b = json.loads((PREV / "material/before/material_metrics.json").read_text(encoding="utf-8"))
    for body in ("sphere", "bunny"):
        rf, rb = m[f"B_{body}_fuzzy"], b[f"B_{body}_fuzzy"]
        check(f"mat.runtime_colour_independence.{body}", rf["min_correlation"] > 0.97,
              min_correlation=rf["min_correlation"], colours=len(rf["per_colour"]))
        check(f"mat.runtime_less_grain.{body}", rf["grain_mean"] < 0.6 * rb["grain_mean"],
              grain_before=rb["grain_mean"], grain_after=rf["grain_mean"])
        check(f"mat.runtime_more_volume.{body}", rf["volume_mean"] > rb["volume_mean"],
              volume_before=rb["volume_mean"], volume_after=rf["volume_mean"])
        af, ab = m[f"A_{body}_fuzzy"], b[f"A_{body}_fuzzy"]
        check(f"mat.source_brighter_more_saturated.{body}",
              af["L_ratio_mean"] > ab["L_ratio_mean"] and af["chroma_ratio_mean"] > ab["chroma_ratio_mean"],
              L_ratio_before=ab["L_ratio_mean"], L_ratio_after=af["L_ratio_mean"],
              chroma_ratio_before=ab["chroma_ratio_mean"], chroma_ratio_after=af["chroma_ratio_mean"])
    RES["info"]["material_metrics_final"] = {k: {kk: v for kk, v in d.items() if kk != "per_colour"} for k, d in m.items()}


# ----------------------------------------------------------------------------------------- modular

def modular_checks():
    names = ("body_bunny", "body_bunny_rt", "eyes_oval_left_rt", "expr_relaxed_closed_left_rt", "acc_headphones_frame__bunny_rt")
    open_blend("preset_pixie")
    ref = {n: mesh_hash(bpy.data.objects[n]) for n in names}
    got = {}
    for c in ("avatar_bunny_purple_smooth_hp", "avatar_bunny_lime_smooth"):
        open_blend(c)
        got[c] = {n: mesh_hash(bpy.data.objects[n]) for n in names if n in bpy.data.objects}
    sp = {}
    for c in ("avatar_sphere_white_smooth", "avatar_sphere_coral_smooth", "avatar_sphere_blue_fuzzy", "test_sphere_pink_fuzzy_hp"):
        open_blend(c)
        sp[c] = {n: mesh_hash(bpy.data.objects[n]) for n in ("body_sphere_rt", "eyes_oval_left_rt")}
    ok_b = all(v[n] == ref[n] for v in got.values() for n in v)
    ok_s = len({json.dumps(v, sort_keys=True) for v in sp.values()}) == 1
    check("modular.bunny_components_shared", ok_b and "acc_headphones_frame__bunny_rt" in got["avatar_bunny_purple_smooth_hp"])
    check("modular.sphere_components_shared", ok_s)
    RES["info"]["mesh_hashes"] = {"preset_pixie": ref, **got, **sp}
    # T03: each new body — the 4 compositions share body / face meshes (only colour, material, accessory, expression vary)
    sig = {}
    for key, comps in NEW.items():
        hs = {}
        for c in comps:
            open_blend(c)
            hs[c] = {n: mesh_hash(bpy.data.objects[n]) for n in (f"body_{key}", f"body_{key}_rt", "eyes_oval_left_rt",
                                                                 "expr_relaxed_closed_left_rt")}
            for m in bpy.data.materials:
                if m.name.startswith(("mat_fuzzy__", "mat_smooth__")) and m.node_tree:
                    kind = m.name.split("__")[0] + "__" + m.name.split("__")[-1]
                    sig.setdefault(kind, set()).add((tuple(sorted(nd.bl_idname for nd in m.node_tree.nodes)),
                                                     len(m.node_tree.links)))
        check(f"modular.components_shared.{key}", len({json.dumps(v, sort_keys=True) for v in hs.values()}) == 1,
              compositions=len(hs))
        RES["info"]["mesh_hashes"].update(hs)
    check("mat.graph_independent_of_colour_and_body.batch1", all(len(v) == 1 for v in sig.values()),
          variants={k: len(v) for k, v in sig.items()})


# --------------------------------------------------------------------------------------------- glb

def glb_checks():
    exp = outputs.EXPORTS
    info = json.loads((exp / "exports.json").read_text(encoding="utf-8")) if (exp / "exports.json").exists() else {}
    if "preset_pixie" not in info:   # Phase 4 · T01: the oval GLB set is not re-exported -> check the delivered T04 set
        exp = outputs.dirs("phase-03/task-04")["exports"]
        info = json.loads((exp / "exports.json").read_text(encoding="utf-8"))
        RES["info"]["oval_glb_source"] = str(exp.relative_to(ROOT))
    summary = {}
    for name, e in info.items():
        if not isinstance(e, dict) or "path" not in e:
            continue
        g = glb.Glb(ROOT / e["path"])
        meshes = {n["name"]: n for n in g.j["nodes"] if "mesh" in n}
        anims = sorted(a["name"] for a in g.j.get("animations", []))
        targets = {n: g.j["meshes"][node["mesh"]].get("extras", {}).get("targetNames", []) for n, node in meshes.items()}
        summary[name] = {"bytes": e["bytes"], "meshes": sorted(meshes), "animations": anims, "morph_targets": targets}
        missing = [o for o in e["objects"] if o not in meshes]
        check(f"glb.objects.{name}", not missing, missing=missing)
    full = {"preset_pixie": "bunny", "avatar_capsule_teal_smooth_hp": "capsule",
            "avatar_triangle_coral_smooth_hp": "rounded_triangle", "avatar_flower_purple_smooth_hp": "flower",
            "avatar_frog_lime_smooth_hp": "frog", "avatar_heart_pink_smooth_hp": "heart",
            "avatar_butterfly_blue_smooth_hp": "butterfly", "avatar_rosette_teal_smooth_hp": "rosette",
            "avatar_polygon_yellow_smooth_hp": "rounded_polygon", "avatar_diamond_magenta_smooth_hp": "rounded_diamond"}
    need = {"idle", "gaze", "blink", "relax_in", "relax_out", "showcase"}
    for comp, key in full.items():
        open_blend(comp)
        g = glb.Glb(exp / f"{comp}.experimental.glb")
        worst = {}
        # frames: rest, gaze extremes of the showcase (eye bones move on the surface table), relax, idle
        for oname in (f"body_{key}_rt", "eyes_oval_left_rt", "eyes_oval_right_rt", "expr_relaxed_closed_right_rt",
                      f"acc_headphones_frame__{key}_rt"):
            for fr in (1, 75, 115, 160, 200):
                bpy.context.scene.frame_set(fr)
                deps = bpy.context.evaluated_depsgraph_get()
                o = bpy.data.objects[oname]
                ev = o.evaluated_get(deps)
                me = ev.to_mesh()
                B = np.array([o.matrix_world @ v.co for v in me.vertices])
                ev.to_mesh_clear()
                worst[f"{oname}@{fr}"] = glb.hausdorff(g.mesh_world(oname, anim="showcase", t=(fr - 1) / 30.0), glb.to_gltf(B))
        check(f"glb.showcase_matches_blender.{comp}", max(worst.values()) < 2e-4, max_hausdorff_m=max(worst.values()),
              hausdorff_m=worst)
        names = summary[comp]["morph_targets"]
        cn = [n for n in (names.get("eyes_oval_left_rt") or []) if n.startswith(facefit.CORR_PREFIX)]   # T02 correctives
        ok = names.get("eyes_oval_left_rt") == expressions.EYE_MORPHS + (["blink_bulge"] if FACES["bodies"][key].get("blink_bulge") else []) + cn and             names.get("expr_relaxed_closed_left_rt") == expressions.STROKE_MORPHS + cn and             (len(cn) == (8 if FACES["bodies"][key].get("gaze_correctives") else 0)) and             (sorted(names.get("body_bunny_rt") or []) == ["ear_left_sway", "ear_right_sway"] if key == "bunny" else True)
        check(f"glb.morph_targets_preserved.{comp}", ok, targets=names)
        check(f"glb.clips_present.{comp}", need <= set(summary[comp]["animations"]), clips=summary[comp]["animations"])
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(exp / f"{comp}.experimental.glb"))
        shapes = {pb.custom_shape for o in bpy.data.objects if o.type == "ARMATURE" for pb in o.pose.bones if pb.custom_shape}
        meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in shapes]
        keys = {o.name: [k.name for k in o.data.shape_keys.key_blocks[1:]] for o in meshes if o.data.shape_keys}
        check(f"glb.reimport_blender.{comp}", len(meshes) == 8 and len(keys) == (5 if key == "bunny" else 4), meshes=len(meshes),
              ignored_bone_shapes=sorted(s.name for s in shapes), shape_keys=keys,
              note="reimportação no Blender NÃO estabelece compatibilidade com o Minecraft")
    RES["info"]["glb"] = summary


def regression_checks():
    base = json.loads((ROOT / "previews/phase-02-pixie/phase1_baseline_hashes.json").read_text(encoding="utf-8"))
    diff = {}
    for e in base:
        p = ROOT / e["path"]
        cur = hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else None
        if cur is None or not cur.startswith(str(e["sha256"]).upper()[:12]):
            diff[e["path"]] = {"baseline": e["sha256"], "now": cur}
    check("regression.phase1_files_unchanged", not diff, changed=diff, files=len(base))
    v = P3 / "validation/regression_validate_golden.json"
    if v.exists():
        c = json.loads(v.read_text(encoding="utf-8"))["checks"]
        n_ok = sum(1 for x in c.values() if x.get("pass"))
        check("regression.validate_golden", n_ok == len(c), passed=n_ok, total=len(c))
    else:
        check("regression.validate_golden", False, reason="fresh validate_golden run missing")


def body_quality_checks():
    """T03: per new body — surface continuity (dihedral angles of the runtime mesh / normal jumps of the source),
    degenerate triangles, silhouette correspondence (body_silhouette_metrics.json), contract schema validation."""
    sil = json.loads((P3 / "validation/silhouette_metrics.json").read_text(encoding="utf-8")) \
        if (P3 / "validation/silhouette_metrics.json").exists() else {}
    for key, comps in NEW.items():
        open_blend(comps[0])
        for n in (f"body_{key}", f"body_{key}_rt"):
            o = bpy.data.objects[n]
            me = o.data
            fn = np.array([p.normal for p in me.polygons])
            adj = {}
            for p in me.polygons:
                for e in p.edge_keys:
                    adj.setdefault(e, []).append(p.index)
            pairs = np.array([v for v in adj.values() if len(v) == 2])
            ang = np.degrees(np.arccos(np.clip((fn[pairs[:, 0]] * fn[pairs[:, 1]]).sum(1), -1, 1)))
            areas = np.array([p.area for p in me.polygons])
            # seam / crease detector independent of tessellation: dihedral minus the change of the ANALYTIC normal
            # between the two face centres (a seam = mesh turns where the intended surface does not)
            fc = np.array([p.center for p in me.polygons])
            an = conform.normals(SDF[key], fc)
            aang = np.degrees(np.arccos(np.clip((an[pairs[:, 0]] * an[pairs[:, 1]]).sum(1), -1, 1)))
            excess = ang - aang
            lim = 8.0 if n.endswith("_rt") else 3.0
            check(f"geo.surface_continuity.{key}.{n}", float(excess.max()) < lim, max_excess_deg=float(excess.max()),
                  p99_excess_deg=float(np.percentile(excess, 99)), limit_deg=lim, max_dihedral_deg=float(ang.max()),
                  p99_dihedral_deg=float(np.percentile(ang, 99)), max_analytic_turn_deg=float(aang.max()),
                  note="T03: critério bruto de diedro (fonte < 4°, runtime < 12°) substituído — depende da tesselação; "
                       "valores brutos mantidos aqui")
            check(f"geo.no_degenerate_faces.{key}.{n}", float(areas.min()) > 1e-9, min_face_area_m2=float(areas.min()))
        s = sil.get(key)
        if s is None:
            check(f"geo.silhouette_correspondence.{key}", False, reason="silhouette_metrics.json missing")
        else:
            check(f"geo.silhouette_correspondence.{key}", s["front_iou_source_runtime"] > 0.98 and
                  s["front_iou_source_reference"] > 0.93, **s)
    p = P3 / "validation/contracts_validation.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        check("contract.schema_all_bodies", d.get("pass", False) and len(d.get("files", {})) >= 8,
              files=list(d.get("files", {})))
    else:
        check("contract.schema_all_bodies", False, reason="validate_contracts output missing")


# ------------------------------------------------------------------------- Phase 4 · T01 eye styles
STYLE_COMPS = None


def style_comps():
    """(composition, body key, style) for the 33 eye-style validation compositions (compose_dotopia COMBOS)."""
    comps = json.loads((outputs.PREVIEWS / "compositions.json").read_text(encoding="utf-8"))["_combos"]
    bk = {"body_" + k: k for k in ["sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly",
                                   "rosette", "rounded_polygon", "rounded_diamond"]}
    return [(n, bk[c["body"]], c["eyes"]) for n, c in comps.items()
            if isinstance(c, dict) and c.get("eyes", "eyes_oval") != "eyes_oval" and n.startswith("eyes_")]


def style_face_checks(comp, key, style):
    """morph sets, left/right separation over the gaze range (rest / half blink / closed; relaxed strokes)."""
    open_blend(comp)
    objs = {o.name: o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith((style, "expr_"))}
    bulge = {}
    ok_m = True
    names = {}
    for n, o in objs.items():
        kb = [k.name for k in o.data.shape_keys.key_blocks[1:]]
        names[n] = kb
        corr = [k for k in kb if k.startswith(facefit.CORR_PREFIX)]
        base = [k for k in kb if not k.startswith(facefit.CORR_PREFIX)]
        if n.startswith(style):
            bulge[n] = "blink_bulge" in base
            ok_m &= base == expressions.EYE_MORPHS + (["blink_bulge"] if bulge[n] else [])
        else:
            ok_m &= base == expressions.STROKE_MORPHS
        ok_m &= len(corr) in (0, 8, 12)   # 12 = open + closed + half twins (T01)
    check(f"style.morph_sets.{comp}", ok_m, morphs=names, blink_bulge=bulge)
    # two-tone: 2 material slots and both layers present
    tt = {n: (len(o.data.materials), sorted({p.material_index for p in o.data.polygons}), len(json.loads(o["face_layers"])))
          for n, o in objs.items() if "face_layers" in o}
    check(f"style.layers.{comp}", all(v[0] == v[2] and v[1] == list(range(v[2])) and v[2] in (2, 3) for v in tt.values()),
          slots_and_indices=tt,
          note="olhos de dois tons: 1 malha, 1 slot por camada (esclera, pupila [, borda da esclera em corpo claro, T02]), "
               "todas presentes; vazio = estilo de um tom")
    # Phase 4 · T02: closed two-tone eye -> every light (sclera / rim) vertex below the dark line SURFACE (vertices,
    # edge midpoints, centroids of dark faces), at blink = 1 and, on corrective bodies, at every gaze-table node with
    # its closed corrective weights. Fails = light specks inside the closed line (T01 defect)
    hid = {}
    fs, frt = fields(key, comp)
    for n, o in objs.items():
        if "face_layers" not in o:
            continue
        lays = json.loads(o["face_layers"])
        dark_slot = [i for i, l_ in enumerate(lays) if not l_.startswith("sclera")]
        fld = frt if n.endswith("_rt") else fs
        base, B = local_verts(o), local_verts(o, "blink")
        mi = np.empty(len(o.data.polygons), np.int32)
        o.data.polygons.foreach_get("material_index", mi)
        polys = [list(p.vertices) for p in o.data.polygons]
        dark_v = sorted({v for p, m in zip(polys, mi) if m in dark_slot for v in p})
        light_only = sorted({v for p, m in zip(polys, mi) if m not in dark_slot for v in p} - set(dark_v))
        states = [B]
        if "gaze_corrective" in o:
            gc = json.loads(o["gaze_corrective"])
            K = [local_verts(o, k) - base for k in gc["morphs_closed"]]
            for row in gc["weights"]:
                for w in row:
                    states.append(B + sum(wi * Ki for wi, Ki in zip(w, K)))
        worst = 1.0
        for S in states:
            pts = [S[dark_v]]
            for p, m in zip(polys, mi):
                if m in dark_slot:
                    P = S[p]
                    pts.append(P.mean(0)[None])
                    pts.append(0.5 * (P + np.roll(P, -1, 0)))
            h_dark = float(fld(np.concatenate(pts)).min())
            worst = min(worst, h_dark - float(fld(S[light_only]).max()))
        hid[n] = {"min_depth_below_dark_m": round(worst, 6), "states": len(states), "light_only_verts": len(light_only)}
    if hid:
        check(f"style.closed_light_hidden.{comp}", min(v["min_depth_below_dark_m"] for v in hid.values()) >= 0.0001,
              per_eye=hid, threshold_m=0.0001,
              note="T02: olho de 2 tons fechado — todo vértice claro (esclera/borda) >= 0,1 mm abaixo da superfície da "
                   "linha escura (vértices, meios de aresta, centróides), em blink=1 e em cada nó da tabela de olhar "
                   "com os corretivos fechados")
    gap = {}
    for rt in (False, True):
        sfx = "_rt" if rt else ""
        L, Rr = objs[f"{style}_left{sfx}"], objs[f"{style}_right{sfx}"]
        tl, tr = gazepose.table_from_obj(objs[f"{style}_left"]), gazepose.table_from_obj(objs[f"{style}_right"])
        ys, ps = tl["yaw_deg"], tl["pitch_deg"]
        worst = 1e9
        for st in ({}, {"blink": 0.5}, {"blink": 1.0}):
            vl = local_verts(L) + sum((w * (local_verts(L, k) - local_verts(L)) for k, w in st.items()), 0)
            vr = local_verts(Rr) + sum((w * (local_verts(Rr, k) - local_verts(Rr)) for k, w in st.items()), 0)
            for y in np.linspace(ys[0], ys[-1], 9):
                for p_ in np.linspace(ps[0], ps[-1], 7):
                    Ml, tl_ = facefit.lookup(tl, y, p_)
                    Mr, tr_ = facefit.lookup(tr, y, p_)
                    a, b = vl @ Ml.T + tl_, vr @ Mr.T + tr_
                    worst = min(worst, float(np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(2)).min()))
        sl, sr = objs[f"expr_relaxed_closed_left{sfx}"], objs[f"expr_relaxed_closed_right{sfx}"]
        a, b = local_verts(sl), local_verts(sr)
        gap[f"eyes{sfx}"] = worst
        gap[f"relaxed_strokes{sfx}"] = float(np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(2)).min())
    check(f"style.left_right_separation.{comp}", min(gap.values()) > 0.01, min_distance_m=gap, threshold_m=0.01,
          note="olhos (repouso, meio-piscar, fechado) × grade de olhar 9×7 e traços relaxados; > 1 cm = sem contato")
    RES["info"].setdefault("style_lr_gap_m", {})[comp] = gap


def style_glb_checks():
    exp = outputs.EXPORTS
    info = json.loads((exp / "exports.json").read_text(encoding="utf-8"))
    for comp, key, style in style_comps():
        e = info.get(comp)
        if not e:
            check(f"glb.exported.{comp}", False, reason="missing export")
            continue
        g = glb.Glb(ROOT / e["path"])
        meshes = {n["name"]: n for n in g.j["nodes"] if "mesh" in n}
        check(f"glb.objects.{comp}", all(o in meshes for o in e["objects"]), objects=sorted(meshes))
        open_blend(comp)
        worst = {}
        for oname in (f"body_{key}_rt", f"{style}_left_rt", f"{style}_right_rt", "expr_relaxed_closed_right_rt"):
            for fr in (1, 75, 115, 160, 200):
                bpy.context.scene.frame_set(fr)
                deps = bpy.context.evaluated_depsgraph_get()
                o = bpy.data.objects[oname]
                ev = o.evaluated_get(deps)
                me = ev.to_mesh()
                B = np.array([o.matrix_world @ v.co for v in me.vertices])
                ev.to_mesh_clear()
                worst[f"{oname}@{fr}"] = glb.hausdorff(g.mesh_world(oname, anim="showcase", t=(fr - 1) / 30.0), glb.to_gltf(B))
        check(f"glb.showcase_matches_blender.{comp}", max(worst.values()) < 2e-4, max_hausdorff_m=max(worst.values()))
        tn = {n: g.j["meshes"][node["mesh"]].get("extras", {}).get("targetNames", []) for n, node in meshes.items()}
        prims = {n: len(g.j["meshes"][node["mesh"]]["primitives"]) for n, node in meshes.items()}
        two = "face_layers" in bpy.data.objects[f"{style}_left_rt"]
        ok = tn.get(f"{style}_left_rt", [])[:2] == expressions.EYE_MORPHS and \
            tn.get("expr_relaxed_closed_left_rt", [])[:3] == expressions.STROKE_MORPHS and \
            prims.get(f"{style}_left_rt") == (2 if two else 1)
        check(f"glb.morphs_and_primitives.{comp}", ok, targets=tn, primitives=prims)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(ROOT / e["path"]))
        shapes = {pb.custom_shape for o in bpy.data.objects if o.type == "ARMATURE" for pb in o.pose.bones if pb.custom_shape}
        ms = [o for o in bpy.data.objects if o.type == "MESH" and o not in shapes]
        mats = {o.name: len(o.data.materials) for o in ms}
        check(f"glb.reimport_blender.{comp}", len(ms) == 5, meshes=len(ms), materials=mats, bytes=e["bytes"],
              note="reimportação no Blender NÃO estabelece compatibilidade com o Minecraft")
        RES["info"].setdefault("style_glb_bytes", {})[comp] = e["bytes"]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--eye-styles" in argv:   # Phase 4 · T01: the 33 eye-style compositions (+ GLB of the style exports)
        sel = argv[argv.index("--eye-styles") + 1]
        for comp, key, style in style_comps():
            if sel != "all" and style not in sel.split(","):
                continue
            geometry_checks(comp, key)
            rig_checks(comp, key)
            conformity_checks(comp, key)
            transition_checks(comp, key)
            style_face_checks(comp, key, style)
            print("STYLE_VALIDATED", comp, sum(c["pass"] for c in RES["checks"].values()), "/", len(RES["checks"]), flush=True)
        if "--glb" in argv:
            style_glb_checks()
        n, ok = len(RES["checks"]), sum(c["pass"] for c in RES["checks"].values())
        strict = {k: c for k, c in RES["checks"].items() if k.startswith(STRICT_PREFIX)}
        RES["summary"] = {"passed": ok, "total": n, "failed": [k for k, c in RES["checks"].items() if not c["pass"]],
                          "strict": {"passed": sum(c["pass"] for c in strict.values()), "total": len(strict)},
                          "production_gate": {"passed": sum(c["pass"] for k, c in RES["checks"].items() if not k.startswith(STRICT_PREFIX)),
                                              "total": n - len(strict)}}
        out = outputs.PREVIEWS / "validation" / "validation_eye_styles.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(RES, indent=2, ensure_ascii=False), encoding="utf-8")
        print("EYE_STYLE_VALIDATION", ok, "/", n, out)
        return
    if "--conformity-only" in argv:   # Phase 4 · T01: targeted face conformity run (no other check groups)
        for comp in argv[argv.index("--conformity-only") + 1].split(","):
            conformity_checks(comp, KEY_OF.get(comp) or ("bunny" if "bunny" in comp or comp == "preset_pixie" else "sphere"))
        out = outputs.PREVIEWS / "validation" / "conformity_targeted.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(RES, indent=2, ensure_ascii=False), encoding="utf-8")
        print("CONFORMITY", sum(c["pass"] for c in RES["checks"].values()), "/", len(RES["checks"]), out)
        return
    for comp in ALL:
        key = KEY_OF.get(comp) or ("bunny" if "bunny" in comp or comp == "preset_pixie" else "sphere")
        geometry_checks(comp, key)
        rig_checks(comp, key)
        conformity_checks(comp, key)
        accessory_checks(comp, key)
    trans = [("preset_pixie", "bunny"), ("avatar_sphere_white_smooth", "sphere")] + \
        [(c, k) for k, v in NEW.items() for c in (v[0], v[3])]
    for comp, key in trans:
        transition_checks(comp, key)
    body_quality_checks()
    face_regression_checks()
    accessory_shading_checks()
    anim_checks()
    material_checks()
    modular_checks()
    glb_checks()
    regression_checks()
    n = len(RES["checks"])
    ok = sum(1 for c in RES["checks"].values() if c["pass"])
    RES["summary"] = {"passed": ok, "total": n, "failed": [k for k, c in RES["checks"].items() if not c["pass"]]}
    # T03: strict objective vs provisional production gate, reported separately (no hidden failures)
    strict = {k: c for k, c in RES["checks"].items() if k.startswith(STRICT_PREFIX)}
    prod = {k: c for k, c in RES["checks"].items() if not k.startswith(STRICT_PREFIX)}
    RES["summary"]["strict_gaze_target_1mm"] = {"passed": sum(c["pass"] for c in strict.values()), "total": len(strict),
                                                "failed": [k for k, c in strict.items() if not c["pass"]]}
    RES["summary"]["production_gate_with_provisional_tolerance"] = {
        "passed": sum(c["pass"] for c in prod.values()), "total": len(prod),
        "failed": [k for k, c in prod.items() if not c["pass"]]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(RES, indent=2, ensure_ascii=False), encoding="utf-8")
    print("AVATAR_VALIDATION", ok, "/", n)


main()
