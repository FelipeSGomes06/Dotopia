"""Avatar component builder (Phase 2; generic since T02 — formerly pixie_components.py):
bodies (sphere, bunny; T03: capsule, rounded_triangle, flower), face instances (eyes_oval + expr_relaxed_closed) per body, acc_headphones per
body, shared runtime material resources, generic body attachment contracts. Every component is saved
in its own .blend and described by JSON; compositions (scripts/compose/compose_dotopia.py) append them.

  blender -b --factory-startup --python scripts/generate/avatar_components.py [-- --bodies k1,k2]
  (--bodies limits the BODY + FACE + CONTRACT rebuild to those keys; headphones are rebuilt for every body)

Outputs
  source/bodies/body_bunny.blend, body_sphere.blend   source + runtime (_rt) bodies, ear groups + sway morphs
  source/bodies/contracts/body_<key>.contract.json    generic attachment contract (T02)
  source/bodies/body_bunny.attachment.json            legacy profile (T01 format, kept for compatibility)
  source/faces/face__bunny.blend, face__sphere.blend   eyes + relaxed-closed strokes: source fitted to the
                                                       analytic SDF, runtime (_rt) fitted to the runtime MESH
  source/accessories/acc_headphones.blend  acc_headphones_frame__{bunny,sphere}, cushions (carved per body)
  source/materials/...                     textures + matcaps (dotopia.materials.build_runtime_resources)
  previews/phase-02-avatar-system/components.json
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

import bpy
import bmesh
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "generate"))
from dotopia import accessories, bodies, bunny, conform, contract, expressions, facefit, fuzzy, geometry, materials, sdf  # noqa: E402
from dotopia import outputs  # noqa: E402  T02 output isolation
from dotopia.meshsdf import MeshSDF  # noqa: E402
import golden_sphere as gs  # noqa: E402  (guarded main: reuse constants)

R = 0.5
OUT_INFO = outputs.PREVIEWS / "components.json"   # T03 (T02 path was overwritten once by the T03 rebuild — see report)
CONTRACT_DIR = ROOT / "source/bodies/contracts"
RT_FIELD: dict = {}   # body key -> MeshSDF of the runtime body mesh
FACE_JSON = ROOT / "source/faces/faces.params.json"
FUZZY_JSON = ROOT / "source/materials/mat_fuzzy.params.json"
INFO: dict = {}

# ------------------------------------------------------------------------------- face definitions
# Relaxed closed stroke, measured on ref_01 (docs/specifications/data/pixie_analysis.json, eye centrelines),
# symmetrised about the face centre; character's LEFT eye (+x) template, R units, (fx, fz) + width.
DEFAULT_FACES = {
    "_doc": "Instâncias faciais por corpo. eyes_oval = estilo neutro PROVISÓRIO (Phase 1); expr_relaxed_closed medido na ref_01.",
    "eyes_oval": {"width_R": gs.S["eye_w_R_mean"], "height_R": gs.S["eye_h_R_mean"], "blink_scale": 0.07,
                  "lift_m": gs.EYE_LIFT},
    "expr_relaxed_closed": {
        "centreline_R": [[0.11, 0.215], [0.16, 0.18], [0.22, 0.163], [0.30, 0.16], [0.36, 0.172], [0.42, 0.212],
                         [0.47, 0.255], [0.53, 0.285], [0.60, 0.312]],
        "width_R": [0.050, 0.058, 0.064, 0.066, 0.068, 0.078, 0.082, 0.066, 0.040],
        "lift_m": 0.0018, "lift_runtime_m": 0.0024, "template_eye_centre_R": [0.355, 0.23], "scale_with_eye_spacing": True},
    "bodies": {
        "bunny": {"face_yaw_deg": 3.0, "eye_centre_R": [0.355, 0.23], "stroke_offset_R": [0.0, 0.0],
                  "_doc": "yaw 3°: ponto médio dos olhos da ref_01 a +0,05R (interpretação: leve giro da cabeça)"},
        "sphere": {"face_yaw_deg": 0.0, "eye_centre_R": [gs.S["eye_separation_R_mean"] / 2, gs.S["eye_y_R_mean_up"]],
                   "stroke_offset_R": [0.0, 0.0],
                   "_doc": "olhos idênticos ao Golden Sphere; traço relaxado posicionado pela regra genérica (relativo ao olho, escala pelo espaçamento)"},
    },
}


def load_json(path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(default, indent=2, ensure_ascii=False), encoding="utf-8")
    return default


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0


def save(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    for o in bpy.data.objects:
        o.use_fake_user = False
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def _obj_lists(name, verts, faces, smooth):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(verts).tolist(), [], [list(map(int, f)) for f in faces])
    me.validate()
    me.update()
    if smooth:
        me.shade_smooth()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def topo(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    r = {"verts": len(bm.verts), "faces": len(bm.faces), "tris": sum(len(f.verts) - 2 for f in bm.faces),
         "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
         "boundary_edges": sum(1 for e in bm.edges if e.is_boundary),
         "euler": len(bm.verts) - len(bm.edges) + len(bm.faces)}
    bm.free()
    return r


def set_key(obj, name, coords):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.shape_key_add(name=name, from_mix=False)
    kb.data.foreach_set("co", np.asarray(coords, float).ravel())
    return kb


def verts_of(obj):
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


# ---------------------------------------------------------------------------------------- body

def mirror_runtime_x(rt, f):
    """T03 optional (per body, mesh.runtime_mirror_x): keep the +x half (character's left) of the runtime remesh and
    mirror it, so a mirror-symmetric body gets a mirror-symmetric runtime mesh (QuadriFlow is not symmetric: on the
    frog the right protrusion was faceted differently and the right runtime eye needed 3.8 mm of lift vs 1.05 mm)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(rt.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
    bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis="X", merge_dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(rt.data)
    bm.free()
    v = sdf.project(f, verts_of(rt), 8)
    v[np.abs(v[:, 0]) < 1e-5, 0] = 0.0
    rt.data.vertices.foreach_set("co", v.ravel())
    rt.data.update()
    rt.data.shade_smooth()


def refine_runtime_region(rt, f, key, spec):
    """T04 optional (per body, mesh.runtime_refine): localized runtime density. Faces whose centroid lies within
    spec['radius_m'] of a facial contact centre (each eye centre of faces.params projected on the front surface) are
    subdivided (cuts, grid fill); neighbouring faces that receive an edge midpoint are triangulated (no T-junctions);
    every vertex is re-projected onto the analytic surface. Rest of the mesh unchanged. Measured reason (T04
    diagnosis, scripts/validate/diagnose_runtime_face.py): on the frog the runtime facets under the eyes sagged up
    to 2.3 mm below the surface (3.8 cm edges on a 15 cm protrusion), which forced a 1.5 mm adaptive lift."""
    import bmesh
    faces_def = load_json(FACE_JSON, DEFAULT_FACES)
    fb = faces_def["bodies"][key]
    ex, ez = fb["eye_centre_R"]
    yaw = fb.get("face_yaw_deg", 0.0)
    xs = np.linspace(-ex * R, ex * R, 9) if spec.get("bridge") else np.array([ex * R, -ex * R])
    # bridge (T04 iteration 3): the region also covers the valley between the eyes, so its border never crosses
    # the concave crease between the protrusions (a fine/coarse border there: dihedral excess 25 deg)
    eye_c = conform.front_surface(f, [(ex * R, ez * R)], 0.0, yaw)[0]
    # intermediate centres: nearest surface point of (x, eye depth, eye height) — the front ray between the frog's
    # protrusions misses the body (the same gap as the eyewear bridge)
    centres = sdf.project(f, np.array([(x_, eye_c[1], eye_c[2]) for x_ in xs]), 12)
    rad = float(spec["radius_m"])
    bm = bmesh.new()
    bm.from_mesh(rt.data)
    n0 = sum(len(fc.verts) - 2 for fc in bm.faces)
    rx = float(spec.get("radius_x_m", rad))
    rdn = float(spec.get("radius_down_m", rad))

    def inside(co):
        # T04: optional elliptic region in the front (x, z) plane, longer downwards (radius_down_m) so the border
        # leaves the protrusion fillet and lands on the lower-curvature body (iteration 1 border sat on the fillet)
        co = np.array(co)
        if spec.get("shape", "sphere") == "sphere":     # iteration 1 (kept): 3D distance to an eye centre
            return min(np.linalg.norm(co - c) for c in centres) < rad
        for c in centres:                                # iteration 3 probes: elliptic region in the front plane
            dx, dz = (co[0] - c[0]) / rx, (co[2] - c[2]) / (rdn if co[2] < c[2] else rad)
            if dx * dx + dz * dz < 1.0 and co[1] < 0.0:
                return True
        return False
    sel = [fc for fc in bm.faces if inside(fc.calc_center_median())]
    edges = list({e for fc in sel for e in fc.edges})
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=int(spec.get("cuts", 1)), use_grid_fill=True)
    ngons = [fc for fc in bm.faces if len(fc.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    band = float(spec.get("band_m", 0.0))
    relaxed = 0
    if band > 0:
        # T04 iteration 3: grade the fine/coarse border (iteration 1 left an abrupt 4x size jump on the protrusion
        # fillet: dihedral excess 13.8 deg). Triangulate a band around the region, relax its vertices in the tangent
        # plane (umbrella operator, re-projected each step), beautify the band edges.
        def dist(co):
            return min(np.linalg.norm(np.array(co) - c) for c in centres)
        bfaces = [fc for fc in bm.faces if dist(fc.calc_center_median()) < rad + band]
        bmesh.ops.triangulate(bm, faces=bfaces, quad_method="BEAUTY", ngon_method="BEAUTY")
        bverts = [vv for vv in bm.verts if dist(vv.co) < rad + band]
        bm.verts.ensure_lookup_table()
        for _ in range(int(spec.get("relax_iters", 8))):
            P = np.array([vv.co for vv in bverts])
            Q = np.array([np.mean([e.other_vert(vv).co for e in vv.link_edges], 0) for vv in bverts])
            nrm = conform.normals(f, P)
            dlt = 0.5 * (Q - P)
            dlt -= nrm * (dlt * nrm).sum(1)[:, None]
            P2 = sdf.project(f, P + dlt, 8)
            for vv, co in zip(bverts, P2):
                vv.co = co
        bfaces = [fc for fc in bm.faces if dist(fc.calc_center_median()) < rad + band]
        bedges = list({e for fc in bfaces for e in fc.edges if all(dist(v_.co) < rad + band for v_ in e.verts)})
        bmesh.ops.beautify_fill(bm, faces=bfaces, edges=bedges)
        relaxed = len(bverts)
    bm.to_mesh(rt.data)
    bm.free()
    v = sdf.project(f, verts_of(rt), 8)
    rt.data.vertices.foreach_set("co", v.ravel())
    rt.data.update()
    return {"radius_m": rad, "radius_x_m": rx, "radius_down_m": rdn, "bridge": bool(spec.get("bridge")),
            "cuts": int(spec.get("cuts", 1)),
            "faces_selected": len(sel), "band_m": band,
            "band_verts_relaxed": relaxed, "relax_iters": int(spec.get("relax_iters", 8)) if band > 0 else 0,
            "tris_before": int(n0), "tris_after": int(sum(len(p.vertices) - 2 for p in rt.data.polygons)),
            "centres_m": np.round(centres, 4).tolist()}


def adaptive_runtime(rt, f, key, spec):
    """T04 optional (per body, mesh.runtime_adaptive): graded runtime density. The QuadriFlow remesh is made denser
    (spec['dense_target_faces']) and then reduced by quadric-error collapse (Decimate COLLAPSE, X symmetry) to
    spec['target_tris']; a vertex group protects the facial contact region (weight 1 inside radius_m of each eye
    centre, smooth falloff over falloff_m) so the face keeps its density and the reduction happens elsewhere,
    graded by curvature (QEM keeps small facets where the surface turns fast). Vertices are re-projected onto the
    analytic surface. Replaces the abrupt fine/coarse border of runtime_refine (T04 iteration 1: dihedral excess
    13.8 deg at that border, limit 8)."""
    faces_def = load_json(FACE_JSON, DEFAULT_FACES)
    fb = faces_def["bodies"][key]
    ex, ez = fb["eye_centre_R"]
    centres = conform.front_surface(f, [(sg * ex * R, ez * R) for sg in (1, -1)], 0.0, fb.get("face_yaw_deg", 0.0))
    V = verts_of(rt)
    d = np.min([np.linalg.norm(V - c, axis=1) for c in centres], 0)
    r0, fo = float(spec["radius_m"]), float(spec.get("falloff_m", 0.05))
    s = np.clip((d - r0) / fo, 0.0, 1.0)
    w = 1.0 - s * s * (3 - 2 * s)
    vg = rt.vertex_groups.new(name="face_keep")
    for i, wi in enumerate(w):
        if wi > 0:
            vg.add([i], float(wi), "REPLACE")
    n0 = sum(len(p.vertices) - 2 for p in rt.data.polygons)
    mod = rt.modifiers.new("dec", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = float(spec["target_tris"]) / n0
    mod.vertex_group = "face_keep"
    mod.invert_vertex_group = True
    mod.vertex_group_factor = float(spec.get("vertex_group_factor", 10.0))
    mod.use_symmetry = True
    mod.symmetry_axis = "X"
    bpy.context.view_layer.objects.active = rt
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if rt.vertex_groups.get("face_keep") is not None:
        rt.vertex_groups.remove(rt.vertex_groups["face_keep"])
    v = sdf.project(f, verts_of(rt), 8)
    rt.data.vertices.foreach_set("co", v.ravel())
    rt.data.update()
    return {"dense_tris": int(n0), "tris_after": int(sum(len(p.vertices) - 2 for p in rt.data.polygons)),
            "radius_m": r0, "falloff_m": fo, "vertex_group_factor": mod.vertex_group_factor}


def remesh_runtime(src, f, target_faces, name="body_bunny_rt"):
    rt = src.copy()
    rt.data = src.data.copy()
    rt.name = rt.data.name = name
    bpy.context.scene.collection.objects.link(rt)
    bpy.ops.object.select_all(action="DESELECT")
    rt.select_set(True)
    bpy.context.view_layer.objects.active = rt
    method = "quadriflow"
    try:
        res = bpy.ops.object.quadriflow_remesh(target_faces=target_faces, use_mesh_symmetry=False,
                                               use_preserve_sharp=False, use_preserve_boundary=False, seed=0)
        if "FINISHED" not in res or len(rt.data.polygons) < target_faces * 0.5:
            raise RuntimeError(res)
    except Exception as exc:  # noqa: BLE001
        method = f"decimate (quadriflow failed: {exc})"
        mod = rt.modifiers.new("dec", "DECIMATE")
        mod.ratio = target_faces * 2 / max(1, sum(len(p.vertices) - 2 for p in rt.data.polygons))
        bpy.ops.object.modifier_apply(modifier=mod.name)
    v = sdf.project(f, verts_of(rt), 8)
    rt.data.vertices.foreach_set("co", v.ravel())
    rt.data.update()
    rt.data.shade_smooth()
    return rt, method


def add_ear_data(obj, P):
    v = verts_of(obj)
    w = bunny.ear_weight(P, v)
    for name, wt in w.items():
        vg = obj.vertex_groups.new(name=name)
        for i in np.nonzero(wt > 1e-4)[0]:
            vg.add([int(i)], float(wt[i]), "REPLACE")
    keys = {}
    for name, wt in w.items():
        pivot, axis = bunny.ear_pivot(P, name)
        side = 1.0 if P["ears"][name]["centre"][0] > 0.2 else -1.0  # ear_left sits at +x
        ang = math.radians(P.get("ear_sway_deg", 8.0)) * side
        Rm = sdf.rot_matrix([0, 1, 0], math.degrees(ang))
        moved = (v - pivot) @ Rm.T + pivot
        keys[name] = set_key(obj, f"{name}_sway", v + wt[:, None] * (moved - v))
        keys[name].value = 0.0
    return {n: {"pivot_m": bunny.ear_pivot(P, n)[0].round(4).tolist(), "verts_weighted": int((w[n] > 1e-4).sum())}
            for n in w}


def build_body_bunny():
    new_scene()
    P = bunny.load_params()
    f = bunny.bunny_sdf(P)
    t0 = time.time()
    cell = P["mesh"]["source_cell_R"] * R * 1.33
    v, q = sdf.mesh(f, [-0.7, -0.7, -0.7], [0.75, 0.7, 1.05], cell, relax_iters=4)
    src = sdf.to_object("body_bunny", v, q)
    t_src = time.time() - t0
    rt, method = remesh_runtime(src, f, P["mesh"]["runtime_target_faces"])
    ears = {}
    for o in (src, rt):
        ears[o.name] = add_ear_data(o, P)
        fuzzy.box_uv(o)
    # surface error of both meshes against the analytic SDF (vertices and face centres)
    err = {}
    for o in (src, rt):
        vv = verts_of(o)
        fc = np.array([np.mean(vv[list(p.vertices)], 0) for p in o.data.polygons])
        err[o.name] = {"vert_abs_max_m": float(np.abs(f(vv)).max()), "face_centre_abs_max_m": float(np.abs(f(fc)).max())}
    INFO["body_bunny"] = {"source_cell_m": cell, "source_build_s": round(t_src, 1), "runtime_method": method,
                          "topology": {o.name: topo(o) for o in (src, rt)}, "sdf_error": err, "ears": ears}
    RT_FIELD["bunny"] = MeshSDF.from_object(rt)
    save(ROOT / "source/bodies/body_bunny.blend")
    return P, f


def build_body_sphere():
    """radial_body sphere for the avatar compositions (the Phase 1 Golden Sphere file stays untouched)."""
    new_scene()
    body = geometry.mesh_object_from_bmesh("body_sphere", geometry.quad_sphere_bmesh(R, cuts=24))
    sub = body.modifiers.new("subdiv_render", "SUBSURF")
    sub.levels, sub.render_levels = 1, 2
    rt = geometry.mesh_object_from_bmesh("body_sphere_rt", geometry.quad_sphere_bmesh(R, cuts=14))
    for o in (body, rt):
        fuzzy.box_uv(o)
    RT_FIELD["sphere"] = MeshSDF.from_object(rt)
    vv = verts_of(rt)
    fc = np.array([np.mean(vv[list(p.vertices)], 0) for p in rt.data.polygons])
    INFO["body_sphere"] = {"topology": {o.name: topo(o) for o in (body, rt)},
                           "runtime_face_centre_sag_max_m": float(np.abs(sphere_f(fc)).max())}
    save(ROOT / "source/bodies/body_sphere.blend")


def build_body_generic(key):
    """T03 bodies (dotopia.bodies): source = surface nets of the analytic field (same cell as the bunny),
    runtime = quadriflow remesh re-projected onto the field."""
    new_scene()
    P = bodies.load_params(key)
    f_raw, f = bodies.raw(key), bodies.field(key)
    t0 = time.time()
    lo, hi = bodies.bounds(key)
    cell = P.get("mesh", {}).get("source_cell_m", 0.012)
    v, q = sdf.mesh(f_raw, lo, hi, cell, relax_iters=4)
    src = sdf.to_object(f"body_{key}", v, q)
    t_src = time.time() - t0
    rt, method = remesh_runtime(src, f_raw, P.get("mesh", {}).get("runtime_target_faces", 1850), f"body_{key}_rt")
    refine = None
    if P.get("mesh", {}).get("runtime_adaptive"):      # T04: graded density (dense remesh + protected QEM collapse)
        refine = adaptive_runtime(rt, f_raw, key, P["mesh"]["runtime_adaptive"])
        method += f" (dense) + QEM collapse, face kept (r {refine['radius_m']} m)"
    elif P.get("mesh", {}).get("runtime_refine"):        # T04: localized density in the facial contact region
        refine = refine_runtime_region(rt, f_raw, key, P["mesh"]["runtime_refine"])
        method += f" + local refine (r {refine['radius_m']} m)"
    if P.get("mesh", {}).get("runtime_mirror_x"):
        mirror_runtime_x(rt, f_raw)
        method += " + mirror_x (+x half)"
    for o in (src, rt):
        fuzzy.box_uv(o)
    err = {}
    for o in (src, rt):
        vv = verts_of(o)
        fc = np.array([np.mean(vv[list(pp.vertices)], 0) for pp in o.data.polygons])
        err[o.name] = {"vert_abs_max_m": float(np.abs(f(vv)).max()), "face_centre_abs_max_m": float(np.abs(f(fc)).max())}
    INFO[f"body_{key}"] = {"family": P["family"], "kind": P["kind"], "source_cell_m": cell, "source_build_s": round(t_src, 1),
                           "runtime_method": method, "topology": {o.name: topo(o) for o in (src, rt)}, "sdf_error": err,
                           **({"runtime_refine": refine} if refine else {})}
    RT_FIELD[key] = MeshSDF.from_object(rt)
    save(ROOT / f"source/bodies/body_{key}.blend")
    return P, f


def body_side_x(f, z, y=0.0, x_max=1.2):
    """Outermost +x surface point at height z (plane y): march from outside."""
    xs = np.linspace(x_max, 0.0, 1201)
    d = f(np.stack([xs, np.full_like(xs, y), np.full_like(xs, z)], 1))
    i = int(np.argmax(d < 0))
    return float(xs[i]) if d[i] < 0 else 0.0


def headphone_fit_generic(f, cz=0.06, clearance=0.025, min_gap_m=0.004):
    """Shape fit for bodies without ears (T03). Cups: contact at the widest point of the body inside the cup's
    vertical span (a slanted side never cuts the shell). Band: elliptical arc centred at the yoke height, apex
    `clearance` (R) above the body top, raised until the whole arc clears the body by min_gap (R units out)."""
    hv = accessories.CUP["shell_radii"][0]
    C = accessories.CUP
    f_body = f

    def f(p):   # mirror-symmetric envelope: the headphones are symmetric, the body may not be (flower: 15° turn)
        p = np.atleast_2d(p)
        return np.minimum(f_body(p), f_body(p * np.array([-1.0, 1.0, 1.0])))
    # T03 iter-02: the cup swivels about its yoke joint (cup_tilt_deg). For each candidate tilt the contact x is solved
    # by bisection (deepest point of the body under the cushion's inner face sits at the standard carve depth); the
    # chosen tilt minimises the largest cushion-to-body distance (no floating rim) while the shell keeps >= min_gap_m
    # from the body. Vertical sides give ~0 (sphere-like), a slanted side (triangle) a matching tilt; local bumps
    # (flower lobes) cannot drive the shell into the body.
    x0 = body_side_x(f, cz * R)
    gap_m = 0.004 * R
    pen = (C["cushion_offset"] - C["cushion_half_thickness"]) * R      # inner face relative to the contact plane
    uu, vv = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 15))
    keep = uu ** 2 + vv ** 2 <= 1.0
    disk = np.stack([np.zeros(keep.sum()), uu[keep] * C["cushion_radii"][1] * R, vv[keep] * C["cushion_radii"][0] * R], 1)
    th, ph = np.meshgrid(np.linspace(0, math.pi, 13), np.linspace(0, 2 * math.pi, 25))
    shell_unit = np.stack([np.cos(th).ravel(), (np.sin(th) * np.cos(ph)).ravel(), (np.sin(th) * np.sin(ph)).ravel()], 1)
    shell_r = np.array([C["dome_depth"], C["shell_radii"][1], C["shell_radii"][0]]) * R

    def to_world(pts, cx_m, tilt):
        piv = accessories.cup_pivot({"cup_contact": [cx_m / R, 0.0, cz]}, 1)
        t = math.radians(tilt)
        Mi = np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]])  # cup -> world
        return piv + (pts - piv) @ Mi.T

    def solve(tilt):
        def inner_min(cx_m):
            return float(f(to_world(disk + np.array([cx_m + pen, 0.0, cz * R]), cx_m, tilt)).min())
        lo_x, hi_x = 0.5 * x0, x0 + 0.3 * R
        for _ in range(40):
            mid = 0.5 * (lo_x + hi_x)
            lo_x, hi_x = (mid, hi_x) if inner_min(mid) < gap_m + pen else (lo_x, mid)
        cx_m = 0.5 * (lo_x + hi_x)
        face = f(to_world(disk + np.array([cx_m + pen, 0.0, cz * R]), cx_m, tilt)) - pen   # distance beyond the face
        sh = shell_unit * shell_r + np.array([cx_m + C["dome_centre"] * R, 0.0, cz * R])
        sh[:, 0] = np.maximum(sh[:, 0], cx_m + C["dome_cut"] * R)          # dome + its flat inner (cut) face
        return cx_m, float(face.max()), float(f(to_world(sh, cx_m, tilt)).min())

    cands = []
    for tilt in np.arange(-35.0, 35.01, 2.5):
        cx_m, float_max, shell_min = solve(float(tilt))
        cands.append((float(tilt), cx_m, float_max, shell_min))
    ok = [c for c in cands if c[3] >= min_gap_m] or cands
    tilt, cx_m, cup_float, shell_min = min(ok, key=lambda c: (round(c[2], 4), abs(c[0])))
    cx = cx_m / R
    x_e = cx + accessories.CUP["shell_offset"] * 0.55
    z_e = cz + hv * 0.7
    half_t = 0.096 / 2
    xs = np.linspace(-x_e, x_e, 121) * R
    tops = []
    for x in xs:
        zz = np.linspace(1.2, -0.2, 1401)
        d = f(np.stack([np.full_like(zz, x), np.zeros_like(zz), zz], 1))
        k = int(np.argmax(d < 0))
        tops.append(zz[k] if d[k] < 0 else -1.0)
    z_top = max(tops) / R
    c = z_top + clearance + half_t - z_e
    for _ in range(40):
        a = np.linspace(0, math.pi, 181)
        pts = np.stack([x_e * np.cos(a), np.zeros_like(a), z_e + c * np.sin(a)], 1) * R
        nrm = np.stack([np.cos(a) / x_e, np.zeros_like(a), np.sin(a) / c], 1)
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        inner = pts - nrm * half_t * R
        g = f(inner[(a > 0.2) & (a < math.pi - 0.2)]).min()
        if g >= min_gap_m:
            break
        c += 0.01
    # T03: the check above samples only the band's centre plane (y = 0). A body with relief in front of / behind that
    # plane (frog protrusions) can still reach the band's full width (0.13 R). Second pass over the whole width; it
    # only raises the arc when the centre-plane fit is not enough, so bodies that already clear stay byte-identical.
    width_raised = 0
    for _ in range(60):
        a = np.linspace(0, math.pi, 181)
        nrm = np.stack([np.cos(a) / x_e, np.zeros_like(a), np.sin(a) / c], 1)
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        sel = (a > 0.2) & (a < math.pi - 0.2)
        gw = min(float(f(np.stack([x_e * np.cos(a), np.full_like(a, yy), z_e + c * np.sin(a)], 1)[sel] * R
                         - nrm[sel] * half_t * R).min()) for yy in np.linspace(-0.065, 0.065, 7))
        if gw >= min_gap_m:
            break
        c += 0.01
        width_raised += 1
    if width_raised:
        g = gw
    return {"cup_contact": [round(cx, 4), 0.0, cz], "gap": 0.004, "cup_tilt_deg": round(tilt, 2),
            "band": {"plane_y": 0.0, "centre_xz": [0.0, round(z_e, 4)], "radius": round(x_e, 4), "radius_z": round(c, 4),
                     "thickness": 0.096, "width": 0.13},
            "fit": {"body_top_R": round(z_top, 4), "band_inner_min_gap_m": round(float(g), 5), "clearance_R": clearance,
                    "cup_contact_x_R": round(cx, 4), "cup_tilt_deg": round(tilt, 2), "side_x_at_cup_R": round(x0 / R, 4),
                    "cushion_max_distance_m": round(cup_float, 5), "shell_min_gap_m": round(shell_min, 5),
                    "tilt_candidates": [[c[0], round(c[2], 5), round(c[3], 5)] for c in cands]},
            **({"band_width_raise_R": round(0.01 * width_raised, 3)} if width_raised else {}),
            "_doc": "R units, eixos Blender do corpo. T03: copo inclinado pela normal lateral (giro no engate do garfo), "
                    "contato por bissecção na face interna da almofada; "
                    "banda = arco elíptico (tangente vertical nos garfos), ápice a `clearance` acima do topo."}


def fitted_pivot(f, faces_def, key):
    fb = faces_def["bodies"][key]
    ex, ez = fb["eye_centre_R"]
    region = conform.face_region_points(f, [(sg * ex * R, ez * R) for sg in (1, -1)], 0.28 * R, fb["face_yaw_deg"])
    return conform.fit_sphere(region)


def write_bunny_profile(P, f, faces_def):
    """Attachment profile (glTF axes like the sphere profile) + Phase 2 blocks: gaze pivot, headphones."""
    fb = faces_def["bodies"]["bunny"]
    yaw = fb["face_yaw_deg"]
    ex, ez = fb["eye_centre_R"]
    eyes = {s: conform.front_surface(f, [(sg * ex * R, ez * R)], 0.0, yaw)[0] for s, sg in (("left", 1), ("right", -1))}
    region = conform.face_region_points(f, [(sg * ex * R, ez * R) for sg in (1, -1)], 0.28 * R, yaw)
    c, r, rms = conform.fit_sphere(region)
    front = conform.front_surface(f, [(0.0, ez * R)], 0.0, yaw)[0]

    def n_of(p):
        return conform.normals(f, p[None])[0]

    def g(v):
        return [round(float(v[0]), 6), round(float(v[2]), 6), round(float(-v[1]), 6)]
    top = np.array([0.0, 0.0, R])  # top of the body sphere, between the ear bases
    anchors = {"eye_left": eyes["left"], "eye_right": eyes["right"], "glasses_anchor": front,
               "head_anchor": top, "left_anchor": np.array([R, 0, 0]), "right_anchor": np.array([-R, 0, 0]),
               "bottom_anchor": np.array([0, 0, -R])}
    prof = {
        "body": "body_bunny", "family": "sdf_body", "profile_version": "0.2.0-experimental",
        "space": "relative to bone 'body' (body centre); glTF axes: Y up, +Z front; 1 unit = 1 block",
        "body_center_height": gs.H,
        "anchors": {k: {"position": g(v), "surface_normal": g(n_of(v)) if k not in ("head_anchor",) else [0, 1, 0],
                        "rotation_deg": [0, 0, 0], "scale": [1, 1, 1]} for k, v in anchors.items()},
        "gaze": {"pivot": "eyes_gaze", "pivot_position": g(c), "method": "rigid rotation about the centre of the sphere fitted to the face region",
                 "face_fit_radius_m": round(r, 5), "face_fit_rms_m": rms, "yaw_limit_deg": 12, "pitch_limit_deg": 8,
                 "eye_roll_per_yaw_deg": gs.GAZE_ROLL_PER_YAW},
        "face": {"yaw_deg": yaw, "eye_centre_R": fb["eye_centre_R"], "stroke_offset_R": fb["stroke_offset_R"]},
        "blink": {"morph_target": "blink", "closed_scale": faces_def["eyes_oval"]["blink_scale"], "method": "local squash + re-projection onto the body SDF"},
        "expressions": {"expr_relaxed_closed": {"morphs": expressions.contract()["morphs"], "see": "contracts/body_bunny.contract.json"}},
        "secondary_motion": {"morphs": ["ear_left_sway", "ear_right_sway"], "vertex_groups": ["ear_left", "ear_right"],
                             "sway_deg_at_weight_1": P.get("ear_sway_deg", 8.0)},
        "acc_headphones": headphone_fit(f),
        "overrides": {}, "forbidden": [],
    }
    (ROOT / "source/bodies/body_bunny.attachment.json").write_text(json.dumps(prof, indent=2, ensure_ascii=False), encoding="utf-8")
    return prof, c


BUNNY_BAND = {"centre_xz": [0.0, 0.10], "radius": 1.157, "thickness": 0.096, "width": 0.13}  # front view: measured (ref_01)


def headphone_fit(f, clearance=0.03):
    """Shape-specific headphone fit for the bunny: the band must pass IN FRONT of the ears (ref_01).
    Its plane is derived from the body SDF: front-most surface under the band's front-view footprint
    (arc of radius r +- thickness/2), minus half the band width, minus a clearance (R units)."""
    b = BUNNY_BAND
    pts = []
    for a in np.radians(np.linspace(20, 160, 141)):
        for dr in (-0.5, 0.0, 0.5):
            r = (b["radius"] + dr * b["thickness"]) * R
            x, z = b["centre_xz"][0] * R + r * math.cos(a), b["centre_xz"][1] * R + r * math.sin(a)
            # front ray only where it can hit the body (inside its front-view silhouette)
            ys = np.linspace(-0.6, 0.6, 600)
            d = f(np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1))
            if (d < 0).any():
                pts.append(ys[int(np.argmax(d < 0))])
    y_front = min(pts) / R
    plane_y = round(y_front - b["width"] / 2 - clearance, 4)
    cz = 0.06
    cx = round(math.sqrt(1 - plane_y ** 2 - cz ** 2), 4)
    return {"cup_contact": [cx, plane_y, cz], "gap": 0.004, "band": {"plane_y": plane_y, **b},
            "fit": {"front_most_surface_under_band_R": round(y_front, 4), "clearance_R": clearance},
            "_doc": "R units, eixos Blender do corpo. Plano da banda derivado do SDF: passa à frente das orelhas (ref_01)."}


SPHERE_HP = {"cup_contact": [0.998, 0.0, 0.06], "gap": 0.004,
             "band": {"plane_y": 0.0, "centre_xz": [0.0, -0.23], "radius": 1.29, "thickness": 0.096, "width": 0.13}}


def sphere_f(p):
    return np.linalg.norm(p, axis=1) - R


# ---------------------------------------------------------------------------------------- face

def _squash(e, f, lift, scale):
    c = e["centre_lifted"]
    t_u, t_v, n = e["frame"]
    d = e["verts"] - c
    u, v, w = d @ t_u, d @ t_v, d @ n
    return conform.project_offset(f, c + np.outer(u, t_u) + np.outer(v * scale, t_v) + np.outer(w, n), lift)


BULGE_SAG_M = 0.0003   # Phase 4 · T01: enable blink_bulge when the linear half blink sags more than this below the lift
CORR_TABLES = {}   # T02: body -> {eye_left/right: corrective weight table} (contract)


def grid_of(fb):
    """gaze table grid (yaw x pitch nodes): 7 x 5 (T01); bodies with correctives may ask for a denser one (T02)."""
    g = (fb.get("gaze_correctives") or {}).get("grid")
    return (int(g[0]), int(g[1])) if g else (7, 5)


# T02 negative control: '--face-variant t01closed' rebuilds a two-tone face with the T01 closed mapping (sclera collapsed
# onto the closed rim, no split rim, no hidden depth, linear half blink, elliptic line) into <style>__<body>__t01closed
FACE_VARIANT = sys.argv[sys.argv.index("--face-variant") + 1] if "--face-variant" in sys.argv else ""
FACE_VARIANT_SFX = f"__{FACE_VARIANT}" if FACE_VARIANT else ""
T01_CLOSED_OVERRIDE = {"closed_depth_m": 0.0, "rim_R": 0.0, "half_shape": None, "closed_exp": 2.0}


def style_params(faces_def, fb, style):
    """Phase 4 · T01: eye style metadata (R units) -> builder parameters; eyes_oval keeps its T01–T04 definition."""
    eo = faces_def["eyes_oval"]
    if style == "eyes_oval":
        return {**eo, "layers": ["shape"], "closed_w_R": eo["width_R"], "closed_h_R": eo["height_R"] * eo["blink_scale"],
                "centre_R": tuple(fb["eye_centre_R"])}
    sd = faces_def["eye_styles"][style]
    if FACE_VARIANT == "t01closed":
        sd = {**sd, **T01_CLOSED_OVERRIDE}
    # T02 recovery: optional per-(body, style) size factor (bodies.<b>.style_scale; Starry footprint fit rule)
    k = fb.get("eye_style_scale", 1.0) * fb.get("style_scale", {}).get(style, 1.0)
    o = fb.get("style_offset_scale", 1.0)
    ex, ez = fb["eye_centre_R"]
    rim = sd.get("rim_R", 0.0) if len(sd["layers"]) > 1 else 0.0   # T02: sclera boundary band (layer 'sclera_rim')
    return {**sd, "width_R": sd["width_R"] * k, "height_R": sd["height_R"] * k,
            "layers": list(sd["layers"]) + (["sclera_rim"] if rim > 0 else []), "rim_R": rim * k,
            "pupil_d_R": sd.get("pupil_d_R", 0.0) * k, "blink_scale": sd["closed_height_R"] * k / (sd["height_R"] * k),
            "closed_w_R": sd["closed_width_R"] * k, "closed_h_R": sd["closed_height_R"] * k,
            "lift_m": eo["lift_m"], "lift_runtime_m": eo["lift_runtime_m"],
            "centre_R": (ex + sd["dx_R"] * o, ez + sd["dz_R"] * o),
            # runtime eye resolution (segments, rings); default = the oval's 32 x 2. Outline styles (T02): (-1, -1)
            # marks the runtime build (triangulation spacing mesh_h_R[1]); the source uses mesh_h_R[0]
            "rt_mesh": (-1, -1) if "outline" in sd else tuple(sd.get("runtime_mesh", (32, 2))),
            "scale_k": k}


def _shape_m(spec, scale):
    """outline shape spec in R -> metres (every length key and the offset; exponents / angles unchanged)."""
    out = {}
    for k_, v in spec.items():
        if k_ in ("kind", "n_exp", "tilt_deg"):
            out[k_] = v
        elif k_ == "offset":
            out[k_] = [x * scale for x in v]
        else:
            out[k_] = v * scale
    return out


def eye_patch_m(field, centre, eo, lift, segs, rings, yaw, sg):
    """generic eye patch in metres (conform.eye_patch); eyes_oval -> conform.oval_patch (unchanged);
    Phase 4 · T02: styles with an 'outline' -> conform.outline_patch (any silhouette, metadata regions)."""
    if eo["layers"] == ["shape"] and "dx_R" not in eo:
        e = conform.oval_patch(field, centre, eo["width_R"] * R, eo["height_R"] * R, lift, segs, rings, eo["blink_scale"], yaw)
        e["layer"] = [0] * len(e["faces"])
        return e
    dep = float(eo.get("closed_depth_m", 0.0))
    if "outline" in eo:
        sc = R * eo.get("scale_k", 1.0)
        ol = eo["outline"]
        rt_ = (segs, rings) == (-1, -1)
        st = {"regions": [{**{k_: v_ for k_, v_ in r.items() if k_ != "n"}, "shape": _shape_m(r["shape"], sc),
                           **({"n": r["n"][1 if rt_ else 0]} if "n" in r else {}),
                           **({"centre": [x * sc for x in r["centre"]]} if "centre" in r else {})} for r in ol["regions"]],
              "two_tone": ol.get("two_tone", len(eo["layers"]) > 1), "closed_axis_v": ol.get("closed_axis_v", 0.0) * sc,
              "closed_width": eo["closed_w_R"] * R, "closed_height": eo["closed_h_R"] * R, "closed_depth": dep,
              "rim_width": eo.get("rim_R", 0.0) * R, "closed_exp": eo.get("closed_exp", 2.0)}
        h = eo["mesh_h_R"][1 if (segs, rings) == (-1, -1) else 0] * sc
        return conform.outline_patch(field, centre, st, lift, h, yaw, sg)
    st = {"width": eo["width_R"] * R, "height": eo["height_R"] * R, "blink_scale": eo["blink_scale"],
          "layers": eo["layers"], "pupil_d": eo.get("pupil_d_R", 0.0) * R, "pupil_offset": eo.get("pupil_offset", (0, 0)),
          "pupil_offset_mirror": eo.get("pupil_offset_mirror", False), "closed_width": eo["closed_w_R"] * R,
          "closed_depth": dep, "rim_width": eo.get("rim_R", 0.0) * R, "closed_exp": eo.get("closed_exp", 2.0),
          "rim_ring_from_pupil": eo.get("rim_ring_from_pupil", True)}
    return conform.eye_patch(field, centre, st, lift, segs, rings, yaw, sg)


HALF_LID = {"rise": 0.25, "cut": 0.10}   # T02 half-blink 'lid': lower part rises 25 % of its way, top cut at +0.10 H
HALF_LID_LAMBDAS = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0)
HALF_LID_SAG_M = 0.00055


def half_target(e, eo):
    """Phase 4 · T02: half-blink target of a two-tone eye (faces.params 'half_shape').
    'squash' (adopted): the eye squashes vertically as ONE drawing (vertical = linear midpoint) while every vertex
    keeps its OPEN horizontal position (+ HALF_SQUASH_K of its way to the closed one): the pupil keeps its place and
    proportion inside the sclera (T01: the linear midpoint pulled pupil and sclera to different centres -> 'drop'
    shape, pupil flattened against the top). 'lid': see half_lid_target (prototype, geometrically limited)."""
    if eo.get("half_shape") == "lid":
        return half_lid_target(e, eo)
    c = e["centre_lifted"]
    t_u = e["frame"][0]
    mid = 0.5 * (e["verts"] + e["blink"])
    u0 = (e["verts"] - c) @ t_u
    uc = (e["blink"] - c) @ t_u
    return mid + np.outer(u0 + HALF_SQUASH_K * (uc - u0) - (mid - c) @ t_u, t_u)


HALF_SQUASH_K = 0.0


def choose_half_lambda(f, f_rt, eo, ex, ez, yaw):
    """ONE strength lambda per (style, body) for the half target (same on both eyes, source and runtime): the
    largest HALF_LID_LAMBDAS entry whose 4c(1-c) blink path stays within the budget (HALF_LID_SAG_M below the lift,
    or the plain path's own dip + 0.1 mm on the faceted runtime) on all 4 parts."""
    best, rep = 1.0, {}
    for sg in (1, -1):
        for nm, fld, le, sr in (("src", f, eo["lift_m"], (64, 6)), ("rt", f_rt, eo["lift_runtime_m"], eo.get("rt_mesh", (32, 2)))):
            e = eye_patch_m(fld, (sg * ex * R, ez * R), eo, le, *sr, yaw, sg)
            mid = 0.5 * (e["verts"] + e["blink"])
            tgt = half_target(e, eo)
            def dip(lam):
                bk = conform.project_offset(fld, mid + lam * (tgt - mid), le) - mid
                return min(float(fld(e["verts"] + c_ * (e["blink"] - e["verts"]) + 4 * c_ * (1 - c_) * bk).min())
                           for c_ in (0.125, 0.25, 0.375, 0.625, 0.75, 0.875))
            d0 = dip(0.0)
            lam_ok = 0.0
            for lam in HALF_LID_LAMBDAS:
                if lam > best:
                    continue
                d = dip(lam)
                if d >= min(le - HALF_LID_SAG_M, d0 - 0.0001):
                    lam_ok = lam
                    break
            best = min(best, lam_ok)
            rep[f"{'left' if sg > 0 else 'right'}_{nm}"] = {"lambda_ok": lam_ok, "dip_lambda0_m": round(d0 - le, 6),
                                                            "dip_lambda1_m": round(dip(1.0) - le, 6)}
    return best, rep


def half_lid_target(e, eo):
    """Phase 4 · T02: natural half blink of a two-tone eye (T01: the linear half state squeezed the pupil INSIDE the
    sclera). The renderer keeps the contract w(blink_bulge) = 4c(1-c), so at c = 0.5 the eye shows EXACTLY this
    target: the upper lid comes down to a flat edge at +cut*H above the closed line and crops whatever is above it
    (pupil included, like an eyelid), the lower part rises 'rise' of its way to the closed line (rise 0.25 keeps the
    lower edge monotonic along the 4c(1-c) path: no dip below the open eye). Local eye frame (t_v = eye up)."""
    c = e["centre_lifted"]
    t_v = e["frame"][1]
    v = (e["verts"] - c) @ t_v
    vc = (e["blink"] - c) @ t_v
    H = float(np.ptp(v))
    vt = np.minimum(v + HALF_LID["rise"] * (vc - v), vc + HALF_LID["cut"] * H)
    return e["verts"] + np.outer(vt - v, t_v)


def hide_closed_sclera(field, base, blink, hide, beh, faces, eo):
    """Phase 4 · T02 fix of the T01 closed-line specks (two-tone eyes). Closed state only (open state untouched).
    1. the dark (front) vertices of the closed line are levelled to their highest closed height (raise only: the
       adaptive lift left them up to ~0.25 mm apart, and the light faces that share the dark rim ramp up to it);
    2. the dark SURFACE is sampled (vertices, edge midpoints, centroids of the dark faces: chords of long closed faces
       sag below their vertices) and every hidden (light) vertex goes closed_depth below its lowest point;
    3. the hidden vertices' zero state = their closed state (they never come back in front).
    Measured before the fix: sclera 0.2 mm below the lowest dark VERTEX still showed through (ramps from the rim)."""
    blink = blink.copy()
    zero = blink + hide - base
    front = ~beh
    dark_f = [fc for fc in faces if all(front[v] for v in fc)]
    h_top = float(field(blink[front]).max())
    blink[front] = conform.project_offset(field, blink[front], h_top)
    pts = [blink[front]]
    for fc in dark_f:
        P = blink[list(fc)]
        pts.append(P.mean(0)[None])
        pts.append(0.5 * (P + np.roll(P, -1, 0)))
    h_surf = float(field(np.concatenate(pts)).min())
    dep = float(eo.get("closed_depth_m", 0.0002))
    h_hid = h_surf - dep
    raise_ = max(0.0, facefit.TARGET_M + 0.0001 - h_hid)   # never below the clearance target (whole line goes up)
    if raise_ > 0:
        h_top += raise_
        h_hid += raise_
        blink[front] = conform.project_offset(field, blink[front], h_top)
    blink[beh] = conform.project_offset(field, blink[beh], h_hid)
    zero[beh] = conform.project_offset(field, zero[beh], h_hid)   # own zero point (on the line), hidden depth
    rep = {"front_level_m": round(h_top, 6), "dark_surface_min_m": round(h_surf + raise_, 6), "hidden_m": round(h_hid, 6),
           "closed_depth_m": dep, "raised_m": round(raise_, 6), "hidden_verts": int(beh.sum())}
    return blink, zero + base - blink, rep


def build_face(body_key, f, f_rt, faces_def, pivot, limits=(12.0, 8.0, 2.8), style="eyes_oval"):
    """Source features fitted to the analytic SDF, runtime (_rt) features fitted to the runtime mesh.
    Morphs (dotopia.expressions): eyes blink/hide, stroke relax_mid/relax_line/relax_vanish, all ON the surface.
    T03: controlled adaptive lift (dotopia.facefit) -> min clearance >= facefit.TARGET_M in every combined
    state (morph paths x gaze range x eye roll), checked against the field each part is fitted to."""
    new_scene()
    fb = faces_def["bodies"][body_key]
    st = faces_def["expr_relaxed_closed"]
    eo = style_params(faces_def, fb, style)          # Phase 4 · T01: any eye style (metadata), oval unchanged
    yaw = fb["face_yaw_deg"]
    ex, ez = eo["centre_R"]
    # T01: the relaxed stroke keeps the BODY's size (scale from the body's oval eye spacing: same relaxed expression
    # for every style) and is centred on this style's eye; eyes_oval: ex_body == ex (unchanged)
    ex_body = fb["eye_centre_R"][0]
    info = {}
    half_lam = choose_half_lambda(f, f_rt, eo, ex, ez, yaw) if eo.get("half_shape") else (0.0, {})
    if eo.get("half_shape"):
        print("HALF_SHAPE", style, body_key, eo.get("half_shape"), half_lam[0], json.dumps(half_lam[1]), flush=True)
    for side, sg in (("left", 1), ("right", -1)):
        # surface-slide gaze (T03): one rigid transform per gaze state for this eye bone, computed on the analytic
        # surface; source AND runtime parts follow it (same bone), each verified against its own field
        corr = fb.get("gaze_correctives")          # T02: generic corrective gaze morphs, enabled per body
        gy, gp = grid_of(fb)
        table = facefit.gaze_table(f, (sg * ex * R, ez * R), limits[0], limits[1], gy, gp, yaw, limits[2])
        T = facefit.table_transforms(table)
        W = None
        if corr:   # shared weights from the source AND runtime eye of this side (same patches as built below)
            c_ = (sg * ex * R, ez * R)
            pair = [(fld, eye_patch_m(fld, c_, eo, lf, sg_, rg_, yaw, sg)["verts"])
                    for fld, lf, sg_, rg_ in ((f, eo["lift_m"], 64, 6), (f_rt, eo["lift_runtime_m"], *eo.get("rt_mesh", (32, 2))))]
            if corr.get("joint_strokes", True):   # iteration 3b: the relaxed arcs share the weights -> fit them too
                ref_c_ = np.asarray(st.get("template_eye_centre_R", fb["eye_centre_R"]), float)
                s_f = (min(1.0, ex_body / ref_c_[0]) if st.get("scale_with_eye_spacing") else 1.0) * fb.get("stroke_scale", 1.0)
                cl_ = (np.array([ex, ez]) + (np.asarray(st["centreline_R"]) - ref_c_) * s_f
                       + np.asarray(fb["stroke_offset_R"])) * np.array([sg, 1.0]) * R
                pair += [(fld, conform.ribbon(fld, cl_, np.asarray(st["width_R"]) * R * np.sqrt(s_f), lf, smp, 3, yaw)["verts"])
                         for fld, lf, smp in ((f, st["lift_m"], 72), (f_rt, st["lift_runtime_m"], 28))]
            W = facefit.corrective_weights_joint(pair, table, corr["basis"])
            T = facefit.contract_states(table, W, sub=max(int(corr.get("verify_sub", 4)), facefit.CONTRACT_SUB))
        else:   # Phase 4 · T01: every body is verified on the contract state set (was: sub > 2 only)
            # T03: dense verification of the adaptive lift without correctives (the T02 dense validation found
            # off-node minima: sphere 0.507 mm at yaw 11 / pitch -5, half blink) -> lift only where a state needs it
            T = facefit.contract_states(table, None, sub=max(int(fb.get("verify_sub", 4)), facefit.CONTRACT_SUB))
        for suffix, segs, rings, samples, field in (("", 64, 6, 72, f), ("_rt", *eo.get("rt_mesh", (32, 2)), 28, f_rt)):
            # runtime lifts are larger: linear morph paths cut the coarse runtime facets (measured, T02)
            le = eo["lift_m"] if not suffix else eo["lift_runtime_m"]
            ls = st["lift_m"] if not suffix else st["lift_runtime_m"]
            e = eye_patch_m(field, (sg * ex * R, ez * R), eo, le, segs, rings, yaw, sg)
            zero = _squash(e, field, le, 0.0) if style == "eyes_oval" else e["zero"]
            ekeys = {"blink": e["blink"], "hide": zero + e["verts"] - e["blink"]}
            # Phase 4 · T01: half-blink chord sag of THIS eye (large styles collapse far: the linear path cuts the
            # curvature); the blink_bulge capability is enabled when the measured sag exceeds BULGE_SAG_M
            sag = float((le - field(0.5 * (e["verts"] + e["blink"]))).max())
            half_lid = bool(eo.get("half_shape"))          # T02: natural two-tone half blink (see half_target)
            bulge = bool(fb.get("blink_bulge")) or (style != "eyes_oval" and sag > BULGE_SAG_M) or half_lid
            lid_lambda = None
            if bulge:
                mid_lin = 0.5 * (e["verts"] + e["blink"])
                lam = half_lam[0] if half_lid else 0.0
                mid_t = mid_lin + lam * (half_target(e, eo) - mid_lin) if lam > 0 else mid_lin
                ekeys["blink_bulge"] = e["verts"] + (conform.project_offset(field, mid_t, le) - mid_lin)
                if half_lid:
                    lid_lambda = {"shape": eo.get("half_shape"), "lambda": lam, "choice": half_lam[1]}
            half_twin = bool(corr) and bulge and style != "eyes_oval"
            float_rigid = facefit.max_float(field, e["verts"], T, le)
            if corr:
                Bk = facefit.fit_corrective_targets(field, e["verts"], table, W)
                Bc = facefit.fit_corrective_targets(field, e["blink"], table, W)        # closed twin (blink line)
                ekeys.update({nm: e["verts"] + Bk[i] for i, nm in enumerate(facefit.corr_names(corr["basis"]))})
                ekeys.update({nm: e["verts"] + Bc[i] for i, nm in enumerate(facefit.corr_names(corr["basis"], True))})
                if half_twin:   # T01: half-blink twin (see facefit.HALF_SUFFIX)
                    hg = 0.5 * (e["verts"] + e["blink"]) + (ekeys["blink_bulge"] - e["verts"])
                    Bh = facefit.fit_corrective_targets(field, hg, table, W)
                    ekeys.update({nm: e["verts"] + Bh[i] - 0.5 * (Bk[i] + Bc[i])
                                  for i, nm in enumerate(facefit.corr_names(corr["basis"], half=True))})
            float_before = facefit.max_float(field, e["verts"], T, le, ekeys if corr else None)
            ev, ek, rep_e = facefit.adaptive_lift(field, e["verts"], ekeys, e["faces"], facefit.eye_state_weights(bulge=bulge), T,
                                                  centroids=bool(fb.get("lift_centroids")) or style != "eyes_oval")
            # T01: every eye style samples triangle centroids too (validation found runtime sclera faces dipping up to
            # 1.5 mm below the faceted runtime body while all vertices cleared it); eyes_oval keeps the T03 option
            tw = e.get("twins")
            if tw is not None and len(tw):
                # split rim (T02): the light copy of a dark rim vertex IS that vertex in every state but the closed
                # one (same lift, same correctives / bulge) -> no crack while open or blinking
                c_, o_ = tw[:, 0], tw[:, 1]
                ev[c_] = ev[o_]
                for k_ in ek:
                    if k_ not in ("blink", "hide"):
                        ek[k_][c_] = ek[k_][o_]
                zero_t = ek["blink"] + ek["hide"] - ev
                ek["blink"][c_] = ek["blink"][o_]
                zero_t[c_] = zero_t[o_]                  # zero state: on the dark zero line (hidden below)
                ek["hide"] = zero_t + ev - ek["blink"]
            beh = e.get("behind")
            closed_gap = None
            if beh is not None and np.asarray(beh).any():
                ek["blink"], ek["hide"], closed_gap = hide_closed_sclera(field, ev, ek["blink"], ek["hide"],
                                                                         np.asarray(beh), e["faces"], eo)
            e = {**e, "verts": ev, "blink": ek["blink"]}
            # T03: float of the FINAL eye (after the adaptive lift) — the 'above_lift' value below is measured
            # before the lift (T02 label kept for compatibility); the honest figure is this one
            float_after = facefit.max_float(field, ev, T, le, {k: v for k, v in ek.items() if k.startswith(facefit.CORR_PREFIX)} if corr else None)
            ob = _obj_lists(f"{style}_{side}{suffix}", e["verts"], e["faces"], True)
            if len(eo["layers"]) > 1:   # T01: two tones in ONE mesh -> per-face material slot (layer order)
                ob.data.polygons.foreach_set("material_index", np.asarray(e["layer"], np.int32))
                ob["face_layers"] = json.dumps(eo["layers"])
            ob["eye_style"] = style
            set_key(ob, "blink", ek["blink"])
            set_key(ob, "hide", ek["hide"])                              # base + blink + hide = zero height
            if bulge:
                set_key(ob, "blink_bulge", ek["blink_bulge"])
                ob["blink_bulge"] = "4*blink*(1-blink)"
            if corr:
                for nm in (facefit.corr_names(corr["basis"]) + facefit.corr_names(corr["basis"], True)
                           + (facefit.corr_names(corr["basis"], half=True) if half_twin else [])):
                    set_key(ob, nm, ek[nm]).slider_min = -1.0
                ob["gaze_corrective"] = json.dumps(facefit.corrective_json(table, W, half_twin))
                CORR_TABLES.setdefault(body_key, {})[f"eye_{side}"] = facefit.corrective_json(table, W, half_twin)
            zero = ek["blink"] + ek["hide"] - e["verts"]
            ob["eye_centre_surface"] = e["centre_surface"].tolist()
            ob["blink_frame_tv"] = e["frame"][1].tolist()
            ob["blink_frame_n"] = e["frame"][2].tolist()
            ob["fitted_to"] = "analytic SDF" if not suffix else "runtime mesh"
            ob["gaze_table"] = json.dumps(facefit.table_json(table, to_gltf=False))
            ob["gaze_table_gltf"] = json.dumps(facefit.table_json(table, to_gltf=True))
            # T02 generic rule: stroke template relative to ITS eye centre, scaled by this body's eye spacing
            ref_c = np.asarray(st.get("template_eye_centre_R", fb["eye_centre_R"]), float)
            s_face = (min(1.0, ex_body / ref_c[0]) if st.get("scale_with_eye_spacing") else 1.0) * fb.get("stroke_scale", 1.0)  # T03: per-body scale
            cl = (np.array([ex, ez]) + (np.asarray(st["centreline_R"]) - ref_c) * s_face
                  + np.asarray(fb["stroke_offset_R"])) * np.array([sg, 1.0]) * R
            rb = conform.ribbon(field, cl, np.asarray(st["width_R"]) * R * np.sqrt(s_face), ls, samples, 3, yaw)
            # closed-eye line in the SAME topology: segment through the eye centre, eye width, closed thickness
            k = expressions.LINE_COVER
            s = np.linspace(0.0, 1.0, 41)
            line_cl = np.stack([sg * (ex * R + (s - 0.5) * eo["closed_w_R"] * R * k), np.full_like(s, ez * R)], 1)
            # T02: blunter tip + minimum width (the 0.5 / 0.2 mm tip of T01 was 1-2 px tall over ~7 px at 512 px, 3/4
            # view: noise split it); only the transitional closed-line state changes (arc and neutral identical)
            line_w = (eo["closed_h_R"] * R * k
                      * np.clip(1 - (2 * s - 1) ** 2, 0, 1) ** st.get("line_tip_exponent", 0.5) + st.get("line_min_width_m", 2e-4))
            rl = conform.ribbon(field, line_cl, line_w, ls, samples, 3, yaw)
            rm = conform.ribbon(field, 0.5 * (rb["spine_xz"] + rl["spine_xz"]), 0.5 * (rb["width"] + rl["width"]),
                                ls, samples, 3, yaw)
            rz = conform.ribbon(field, line_cl, np.zeros_like(line_w), ls, samples, 3, yaw)
            assert len(rl["verts"]) == len(rb["verts"]) == len(rm["verts"]) == len(rz["verts"])
            skeys = {"relax_mid": rm["verts"], "relax_line": rl["verts"], "relax_vanish": rz["verts"] + rb["verts"] - rl["verts"]}
            if corr:
                Bs = facefit.fit_corrective_targets(field, rb["verts"], table, W)
                Bl = facefit.fit_corrective_targets(field, rl["verts"], table, W)        # closed twin (closed-eye line)
                skeys.update({nm: rb["verts"] + Bs[i] for i, nm in enumerate(facefit.corr_names(corr["basis"]))})
                skeys.update({nm: rb["verts"] + Bl[i] for i, nm in enumerate(facefit.corr_names(corr["basis"], True))})
            sv, sk, rep_s = facefit.adaptive_lift(field, rb["verts"], skeys, rb["faces"], facefit.stroke_state_weights(), T)
            rb, rm, rl = {**rb, "verts": sv}, {**rm, "verts": sk["relax_mid"]}, {**rl, "verts": sk["relax_line"]}
            so = _obj_lists(f"expr_relaxed_closed_{side}{suffix}", rb["verts"], rb["faces"], True)
            set_key(so, "relax_mid", sk["relax_mid"])
            set_key(so, "relax_line", sk["relax_line"])
            set_key(so, "relax_vanish", sk["relax_vanish"])              # base + line + vanish = zero width
            if corr:
                for nm in facefit.corr_names(corr["basis"]) + facefit.corr_names(corr["basis"], True):
                    set_key(so, nm, sk[nm]).slider_min = -1.0
                so["gaze_corrective"] = ob["gaze_corrective"]
            so["fitted_to"] = ob["fitted_to"]
            # straight-line paths between neighbouring targets: worst dip below the lifted surface
            dips = {}
            for nm, a, b in (("rest_blink", e["verts"], e["blink"]), ("blink_zero", e["blink"], zero)):
                dips[nm] = float(min((field(a + (b - a) * w) - le).min() for w in (0.25, 0.5, 0.75)))
            for nm, a, b in (("arc_mid", rb["verts"], rm["verts"]), ("mid_line", rm["verts"], rl["verts"])):
                dips[nm] = float(min((field(a + (b - a) * w) - ls).min() for w in (0.25, 0.5, 0.75)))
            info[ob.name] = {"verts": len(ob.data.vertices), "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
                             "fitted_to": ob["fitted_to"], "lift_m": le,
                             "lift_err_m": float(np.abs(field(e["verts"]) - le).max()),
                             "blink_lift_err_m": float(np.abs(field(e["blink"]) - le).max()),
                             "gaze_mode": "surface_slide",
                             "gaze_max_float_above_lift_m": float_before, "gaze_max_float_rigid_only_m": float_rigid,
                             "gaze_max_float_after_adaptive_lift_m": float_after,
                             "gaze_correctives": (corr or None), "adaptive_lift": rep_e, "gaze_limits_deg": list(limits),
                             "half_blink_chord_sag_m": sag, "blink_bulge": bulge, "eye_style": style,
                             "half_twin_correctives": half_twin, "half_lid": lid_lambda, "closed_hidden_sclera": closed_gap}
            info[so.name] = {"verts": len(so.data.vertices), "tris": sum(len(p.vertices) - 2 for p in so.data.polygons),
                             "lift_err_m": float(np.abs(field(rb["verts"]) - ls).max()),
                             "path_min_offset_from_lift_m": dips, "adaptive_lift": rep_s}
    if style == "eyes_oval":
        INFO[f"face__{body_key}"] = info
        save(ROOT / f"source/faces/face__{body_key}.blend")
    else:   # Phase 4 · T01: one file per (style, body): eyes + the relaxed stroke matched to this style's closed line
        INFO[f"{style}__{body_key}{FACE_VARIANT_SFX}"] = info
        save(ROOT / f"source/faces/styles/{style}__{body_key}{FACE_VARIANT_SFX}.blend")


def _grid(limits):
    return (-limits[0], 0, limits[0]), (-limits[1], 0, limits[1])


def _gaze_min(field, verts, pivot, yaws=(-12, 0, 12), pitches=(-8, 0, 8)):
    worst = 1e9
    for yv in yaws:
        for pv in pitches:
            Rm = conform.rotation(yv, pv)
            worst = min(worst, float(field((verts - pivot) @ Rm.T + pivot).min()))
    return worst


def auto_restrictions(face_info, limits, hp_fit):
    """Shape-specific constraints derived from the measured fits (T03) — written into the contract, no renderer logic."""
    out = []
    if (limits[0], limits[1]) != (12.0, 8.0) or limits[2] != 2.8:
        out.append({"id": "gaze_limits_reduced", "slot": "eyes",
                    "rule": f"gaze yaw ±{limits[0]:g}°, pitch ±{limits[1]:g}°, eye roll {limits[2]:g}°/° (sphere: ±12°/±8°, 2.8)",
                    "reason": "largest candidate whose surface-slide residual float stays smallest (see max_float_by_limits_m)"})
    fl = max(((v.get("gaze_max_float_after_adaptive_lift_m", v.get("gaze_max_float_above_lift_m")) or 0.0)
              for k, v in face_info.items() if isinstance(v, dict) and not k.endswith("_rt")), default=0.0)
    if fl > MAX_FLOAT_M:
        out.append({"id": "gaze_residual_float", "slot": "eyes", "value_m": round(fl, 6), "target_m": MAX_FLOAT_M,
                    "rule": "at the gaze limits part of the eye rises above its rest lift by value_m (rigid eye on a "
                            "surface whose curvature changes under the eye); open risk, see report"})
    tilt = (hp_fit or {}).get("cup_tilt_deg", 0.0)
    if abs(tilt) > 1.0:
        out.append({"id": "headphones_cup_tilt", "slot": "headphones", "value_deg": tilt,
                    "rule": "earcups swivel about the yoke joint to rest on the slanted side (generated per body)"})
    return out


def write_contract(body_key, family, f, faces_def, pivot, fit_rms, keepouts, secondary, hp_fit, limits=(12, 8, 2.8),
                   head_anchor=None, restrictions=None):
    fb = faces_def["bodies"][body_key]
    ex, ez = fb["eye_centre_R"]
    eyes = {s: conform.front_surface(f, [(sg * ex * R, ez * R)], 0.0, fb["face_yaw_deg"])[0] for s, sg in (("left", 1), ("right", -1))}
    eo, st = faces_def["eyes_oval"], faces_def["expr_relaxed_closed"]
    face = {"yaw_deg": fb["face_yaw_deg"], "eye_centre_R": fb["eye_centre_R"], "stroke_offset_R": fb["stroke_offset_R"],
            "stroke_scale": fb.get("stroke_scale", 1.0),
            "lift_eye_m": {"source": eo["lift_m"], "runtime": eo["lift_runtime_m"]},
            "lift_stroke_m": {"source": st["lift_m"], "runtime": st["lift_runtime_m"]}}
    face_info = INFO.get(f"face__{body_key}", {})
    mins = {n: v["adaptive_lift"]["min_after_m"] for n, v in face_info.items() if "adaptive_lift" in v}
    tables = {f"eye_{s}": facefit.table_json(facefit.gaze_table(f, (sg * ex * R, ez * R), limits[0], limits[1], *grid_of(fb),
                                                                  fb["face_yaw_deg"], limits[2]))
              for s, sg in (("left", 1), ("right", -1))}
    extra = {"eyes": {"gaze_mode": "surface_slide+corrective_morphs" if body_key in CORR_TABLES else "surface_slide",
                      "gaze_table": tables, "surface_adherence": {
                 "method": "surface slide (dotopia.facefit.surface_gaze): front-plane displacement of the normalised sphere "
                           "(R 0.5) -> re-projection on the body -> rigid eye frame (minimal rotation n0->n1 + roll "
                           f"-{limits[2]:g} deg/deg yaw). Applied to bones eye_left / eye_right (eyes_gaze kept at rest: legacy pivot "
                           "below). Every combined state (morph paths x gaze grid and midpoints) verified against the fitted "
                           "surface (source: analytic, runtime: runtime mesh); deficits closed by a controlled adaptive lift",
                 "gaze_limits_deg": {"yaw": limits[0], "pitch": limits[1]}, "eye_roll_per_yaw_deg": limits[2],
                 "max_float_target_m": MAX_FLOAT_M,
                 "max_float_above_lift_m": max(((v.get("gaze_max_float_above_lift_m") or 0.0) for v in face_info.values()), default=None),
                 "max_float_after_adaptive_lift_m": {k: round(v["gaze_max_float_after_adaptive_lift_m"], 6) for k, v in face_info.items()
                                                     if isinstance(v, dict) and "gaze_max_float_after_adaptive_lift_m" in v}}},
             **({"gaze_correctives": {**CORR_TABLES[body_key], "per_mesh": "eyes_oval_<side>(_rt) e expr_relaxed_closed_<side>(_rt) "
                                       "têm os mesmos morphs gaze_corr_*; o mod aplica os pesos do lado correspondente",
                                       "max_float_rigid_only_m": max(((v.get("gaze_max_float_rigid_only_m") or 0.0)
                                                                      for v in face_info.values()), default=None)}}
                if body_key in CORR_TABLES else {}),
             "face_clearance": {"min_gap_m": facefit.TARGET_M, "measured_min_m": min(mins.values()) if mins else None,
                                "scope": "eyes + expression strokes, all combined animation states"},
             "restrictions": (restrictions or []) + auto_restrictions(face_info, limits, hp_fit)}
    if "gaze_correctives" in extra:
        extra["eyes"]["gaze_correctives"] = extra.pop("gaze_correctives")
    if fb.get("blink_bulge"):   # T03 optional capability
        extra["eyes"]["blink_bulge"] = {
            "morph": "blink_bulge", "meshes": "eyes_oval_<side> e eyes_oval_<side>_rt",
            "weight": "4*blink*(1-blink)", "range": [0.0, 1.0],
            "_doc": "piscada linear = corda; em relevo muito curvo a meia piscada afunda no corpo. O renderer calcula o "
                    "peso a cada quadro a partir do peso de blink (clipes do GLB já trazem os valores amostrados)"}
    c = contract.build(f"body_{body_key}", family, f, R, gs.H, face, eyes, pivot, fit_rms, keepouts, secondary, hp_fit,
                       expressions.contract(), gaze_limits=limits[:2], head_anchor=head_anchor, extra=extra)
    CONTRACT_DIR.mkdir(parents=True, exist_ok=True)
    (CONTRACT_DIR / f"body_{body_key}.contract.json").write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")
    return c


# ---------------------------------------------------------------------------------- headphones

def build_headphones(variants):
    new_scene()
    for key, (prof, f) in variants.items():
        t0 = time.time()
        parts = accessories.build(prof, f)
        for part, (v, q) in parts.items():
            name = f"acc_headphones_{part}__{key}"
            ob = sdf.to_object(name, v, q)
            # runtime: decimated copy
            rt = ob.copy()
            rt.data = ob.data.copy()
            rt.name = rt.data.name = name + "_rt"
            bpy.context.scene.collection.objects.link(rt)
            mod = rt.modifiers.new("dec", "DECIMATE")
            mod.ratio = min(1.0, (900 if part == "frame" else 260) / max(1, len(rt.data.polygons) * 2))
            bpy.context.view_layer.objects.active = rt
            bpy.ops.object.select_all(action="DESELECT")
            rt.select_set(True)
            bpy.ops.object.modifier_apply(modifier=mod.name)
            rt.data.shade_smooth()
            # clearance against the body SDF (negative = intersection)
            d_src, d_rt = f(verts_of(ob)), f(verts_of(rt))
            INFO.setdefault("acc_headphones", {})[name] = {
                "topology": topo(ob), "topology_rt": topo(rt),
                "min_body_distance_m": float(d_src.min()), "min_body_distance_rt_m": float(d_rt.min())}
        INFO["acc_headphones"][f"build_s__{key}"] = round(time.time() - t0, 1)
    save(ROOT / "source/accessories/acc_headphones.blend")


NEW_FACES = {  # T03 — docs/specifications/body-<key>-spec.md (measured where observable, else interpretation)
    "capsule": {"face_yaw_deg": 0.0, "eye_centre_R": [0.206, 0.10], "stroke_offset_R": [0.0, 0.0],
                "_doc": "sem referência com olhos: espaçamento = esfera (mesmo componente eyes_oval); altura ≈ esfera (interpretação)"},
    "rounded_triangle": {"face_yaw_deg": 0.0, "eye_centre_R": [0.206, 0.385], "stroke_offset_R": [0.0, 0.0],
                         "_doc": "altura medida na ref_01 (centro das lentes do preset triangular, +0,37 meia-largura acima do centróide); espaçamento = esfera (lentes deslocadas na referência: não mensurável)"},
    "flower": {"face_yaw_deg": 0.0, "eye_centre_R": [0.201, 0.187], "stroke_offset_R": [0.0, 0.0],
               "_doc": "medido na ref_01 (preset branco em forma de nuvem): olhos ±0,201R, +0,187R; tamanho medido 0,171×0,284R ≈ eyes_oval 0,183×0,271R"},
}
NEW_FACES.update({  # Phase 3 · T03 — docs/specifications/bodies/body_<key>-spec.md
    "frog": {"face_yaw_deg": 0.0, "eye_centre_R": [0.424, 0.607], "stroke_offset_R": [0.0, 0.0],
             "_doc": "medido na ref_01 (preset verde): olhos sobre as protuberâncias, centro do olho = centro da protuberância "
                     "−(0,03; 0,02) meia-largura (render: olho (±0,448; 0,457), lóbulo (±0,481; 0,476)); aplicado à protuberância "
                     "ajustada no ícone (±0,438; 0,604 meia-largura) -> ±0,424R, +0,607R"},
    "heart": {"face_yaw_deg": 0.0, "eye_centre_R": [0.206, -0.07], "stroke_offset_R": [0.0, 0.0],
              "_doc": "altura = linha dos óculos do preset magenta na ref_01 (−0,08 meia-largura do centróide; olhos ocultos pelas "
                      "lentes: proxy); espaçamento = esfera (interpretação, mesmo componente eyes_oval)"},
    "butterfly": {"face_yaw_deg": 0.0, "eye_centre_R": [0.206, 0.10], "stroke_offset_R": [0.0, 0.0],
                  "_doc": "sem referência com olhos (só o ícone): espaçamento e altura da esfera/cápsula, logo acima da cintura "
                          "(entalhes laterais a +0,04 meia-largura) — interpretação"},
})
NEW_FACES.update({  # Phase 3 · T04 — docs/specifications/bodies/body_<key>-spec.md
    "rosette": {"face_yaw_deg": 0.0, "eye_centre_R": [0.228, 0.289], "stroke_offset_R": [0.0, 0.0],
                "_doc": "medido na ref_01 (preset vermelho com monóculo): olhos (−0,262; 0,289) e (0,195; 0,289) meia-largura "
                        "do centróide -> espaçamento simetrizado ±0,228R, altura +0,289R (meia-largura ≈ R)",
                "gaze_correctives": {"basis": 4, "grid": [9, 7], "verify_sub": 4, "joint_strokes": True,
                    "_doc": "T04: arquitetura aprovada (PCA + gêmeos fechados); limites pela regra do build com o lift"},
                "blink_bulge": True, "_doc_blink_bulge": "T04: habilitado de saída (T03: a meia piscada linear afundava em corpos não esféricos)"},
    "rounded_polygon": {"face_yaw_deg": 0.0, "eye_centre_R": [0.253, 0.33], "stroke_offset_R": [0.0, 0.0],
                        "_doc": "ref_01 (preset azul com boina): espaçamento medido ±0,257 meia-largura (simetrizado; ±0,253R); "
                                "altura medida +0,415 meia-largura sobre o centróide VISÍVEL (topo oculto pela boina -> "
                                "centróide baixo); corrigida em ≈ −0,08 -> +0,33R (estimativa)",
                "gaze_correctives": {"basis": 4, "grid": [9, 7], "verify_sub": 4, "joint_strokes": True,
                    "_doc": "T04: arquitetura aprovada (PCA + gêmeos fechados); limites pela regra do build com o lift"},
                "blink_bulge": True, "_doc_blink_bulge": "T04: habilitado de saída (T03: a meia piscada linear afundava em corpos não esféricos)"},
    "rounded_diamond": {"face_yaw_deg": 0.0, "eye_centre_R": [0.206, 0.17], "stroke_offset_R": [0.0, 0.0],
                        "_doc": "olhos ocultos pelos óculos escuros do preset amarelo (ref_01; topo oculto pelo chapéu): "
                                "altura = linha dos óculos ≈ +0,18 meia-largura do centro estimado (proxy) -> +0,17R; "
                                "espaçamento = esfera (interpretação, mesmo componente eyes_oval)",
                "gaze_correctives": {"basis": 4, "grid": [9, 7], "verify_sub": 4, "joint_strokes": True,
                    "_doc": "T04: arquitetura aprovada (PCA + gêmeos fechados); limites pela regra do build com o lift"},
                "blink_bulge": True, "_doc_blink_bulge": "T04: habilitado de saída (T03: a meia piscada linear afundava em corpos não esféricos)"},
})
GAZE_CANDIDATES = [(12.0, 8.0, 2.8), (10.0, 7.0, 2.8), (8.0, 6.0, 2.8), (6.0, 4.0, 2.8), (6.0, 4.0, 1.4), (6.0, 4.0, 0.0),
                   (4.0, 3.0, 0.0)]   # (yaw, pitch, eye roll per yaw deg); roll 2.8 = coupling measured on the sphere
MAX_FLOAT_M = 0.0010   # an open eye may not float more than 1.0 mm above its nominal lift anywhere in the gaze range
RT_CEILING_M = 0.0015  # T03: provisional runtime ceiling (approved in the T02 review); strict 1 mm reported separately


CORR_CANDIDATES = [(12.0, 8.0, 0.0), (10.0, 7.0, 0.0), (8.0, 6.0, 0.0), (6.0, 4.0, 0.0), (4.0, 3.0, 0.0), (3.0, 2.0, 0.0)]  # T03: + 3/2


def choose_gaze_limits_corrective(f, faces_def, key, k):
    """T02: same rule as choose_gaze_limits, with the corrective basis (source eye, grid + half steps)."""
    fb, eo = faces_def["bodies"][key], faces_def["eyes_oval"]
    ex, ez = fb["eye_centre_R"]
    rec = {}
    for lim in CORR_CANDIDATES:
        worst = 0.0
        for sg in (1, -1):
            c = (sg * ex * R, ez * R)
            e = conform.oval_patch(f, c, eo["width_R"] * R, eo["height_R"] * R, eo["lift_m"], 64, 6, None, fb["face_yaw_deg"])
            tab = facefit.gaze_table(f, c, lim[0], lim[1], *grid_of(fb), fb["face_yaw_deg"], lim[2])
            Bk, W = facefit.corrective_basis(f, e["verts"], tab, k)
            keys = {nm: e["verts"] + Bk[i] for i, nm in enumerate(facefit.corr_names(k))}
            worst = max(worst, facefit.max_float(f, e["verts"], facefit.contract_states(tab, W), eo["lift_m"], keys))
        rec[f"{lim[0]:g}/{lim[1]:g}/roll{lim[2]:g}+corr{k}"] = round(worst, 6)
        if worst <= MAX_FLOAT_M:
            return lim, rec
    return CORR_CANDIDATES[-1], rec


def choose_gaze_limits(f, faces_def, key, pivot):
    """Shape-specific movement constraint: largest candidate whose surface-slide gaze keeps the source eye within
    MAX_FLOAT_M of the surface (the adaptive lift handles the other side: never closer than TARGET_M)."""
    fb, eo = faces_def["bodies"][key], faces_def["eyes_oval"]
    ex, ez = fb["eye_centre_R"]
    rec = {}
    for lim in GAZE_CANDIDATES:
        worst = 0.0
        for sg in (1, -1):
            e = conform.oval_patch(f, (sg * ex * R, ez * R), eo["width_R"] * R, eo["height_R"] * R, eo["lift_m"], 48, 4,
                                   None, fb["face_yaw_deg"])
            T = facefit.table_transforms(facefit.gaze_table(f, (sg * ex * R, ez * R), lim[0], lim[1], 7, 5, fb["face_yaw_deg"], lim[2]))
            worst = max(worst, facefit.max_float(f, e["verts"], T, eo["lift_m"]))
        rec[f"{lim[0]:g}/{lim[1]:g}/roll{lim[2]:g}"] = round(worst, 6)
        if worst <= MAX_FLOAT_M:
            return lim, rec
    return GAZE_CANDIDATES[-1], rec


ALL_BODIES = ["sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly", "rosette",
              "rounded_polygon", "rounded_diamond"]
STYLE_INFO = outputs.PREVIEWS / "eye_styles.json"


def choose_style_limits(f, faces_def, key, style, k, cap):
    """choose_gaze_limits_corrective for an eye style: largest CORR_CANDIDATES entry <= the body limits whose source
    eye (this style, corrective basis k fitted to it) floats <= MAX_FLOAT_M over the contract states."""
    fb = faces_def["bodies"][key]
    eo = style_params(faces_def, fb, style)
    ex, ez = eo["centre_R"]
    rec = {}
    cands = [c for c in CORR_CANDIDATES if c[0] <= cap[0] + 1e-9 and c[1] <= cap[1] + 1e-9]
    for lim in cands:
        worst = 0.0
        for sg in (1, -1):
            c = (sg * ex * R, ez * R)
            e = eye_patch_m(f, c, eo, eo["lift_m"], 48, 4, fb["face_yaw_deg"], sg)
            tab = facefit.gaze_table(f, c, lim[0], lim[1], *grid_of(fb), fb["face_yaw_deg"], 0.0)
            Bk, W = facefit.corrective_basis(f, e["verts"], tab, k)
            keys = {nm: e["verts"] + Bk[i] for i, nm in enumerate(facefit.corr_names(k))}
            T = facefit.contract_states(tab, W)
            worst = max(worst, facefit.max_float(f, e["verts"], T, eo["lift_m"], keys),
                        float(facefit.TARGET_M - facefit.min_clearance(f, e["verts"], keys, [{}], T).min()))
        rec[f"{lim[0]:g}/{lim[1]:g}+corr{k}"] = round(worst, 6)
        print("STYLE_LIMIT_PROBE", style, key, lim, round(worst * 1000, 3), "mm", flush=True)
        if worst <= MAX_FLOAT_M:
            return lim, rec
    return cands[-1], rec


REUSE_LIMITS = "--reuse-limits" in sys.argv
RT_STEP_PROBE = "--rt-step-probe" in sys.argv
STATIC_RT_GAIN_M = 0.00005


def build_eye_styles(styles, keys, faces_def):
    """Phase 4 · T01: build eyes_<style> + matched relaxed stroke for every (style, body) on the approved bodies.
    Gaze limits start from the body's approved limits (contract); the T03 step-down rule applies per style (source
    <= MAX_FLOAT_M, runtime <= RT_CEILING_M after the adaptive lift). Writes source/faces/styles/<style>__<body>.blend."""
    rec = json.loads(STYLE_INFO.read_text(encoding="utf-8")) if STYLE_INFO.exists() else {}
    for key in keys:
        t1 = time.time()
        fb = faces_def["bodies"][key]
        f = sphere_f if key == "sphere" else bunny.bunny_sdf(bunny.load_params()) if key == "bunny" else bodies.field(key)
        with bpy.data.libraries.load(str(ROOT / f"source/bodies/body_{key}.blend"), link=False) as (_s, d):
            d.meshes = [f"body_{key}_rt"]
        me = d.meshes[0]
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        f_rt = MeshSDF(co.reshape(-1, 3), [list(pp.vertices) for pp in me.polygons])
        bpy.data.meshes.remove(me)
        g = json.loads((CONTRACT_DIR / f"body_{key}.contract.json").read_text(encoding="utf-8"))["slots"]["eyes"]["gaze"]
        roll = 0.0 if fb.get("gaze_correctives") else 2.8
        for style in styles:
            style = style if style.startswith("eyes_") else f"eyes_{style}"
            if SKIP_DONE and f"{style}__{key}{FACE_VARIANT_SFX}" in rec and _built_this_task(style, key):
                print("STYLE_SKIPPED_DONE", style, key, flush=True)
                continue
            # T02 recovery: one failing (style, body) is logged, queued for retry with its traceback, and does NOT
            # abort the other combinations of the batch (the last good face file, if any, is left untouched)
            try:
                _build_one_style(style, key, f, f_rt, faces_def, fb, g, roll, rec, t1)
                _retry_queue(style, key, None)
            except Exception as err:   # noqa: BLE001 — batch isolation; full traceback preserved in the queue + log
                tb = traceback.format_exc()
                print("STYLE_FAILED", style, key, type(err).__name__, str(err)[:300], flush=True)
                print(tb, flush=True)
                _retry_queue(style, key, {"error": f"{type(err).__name__}: {err}", "traceback": tb,
                                          "time": time.strftime("%Y-%m-%d %H:%M:%S")})
            _progress_hook()


SKIP_DONE = "--skip-done" in sys.argv   # T02 recovery: skip (style, body) already built in this task (face file mtime)
RETRY_QUEUE = outputs.PREVIEWS / "logs" / "retry_queue.json"
TASK_START = time.mktime(time.strptime("2026-12-11 17:51:57", "%Y-%m-%d %H:%M:%S"))   # P4 T02 preflight start


def _built_this_task(style, key):
    p = ROOT / f"source/faces/styles/{style}__{key}{FACE_VARIANT_SFX}.blend"
    return p.exists() and p.stat().st_mtime >= TASK_START


def _retry_queue(style, key, failure):
    """retry_queue.json: {'<style>__<body>': {error, traceback, time, attempts}}; success removes the entry."""
    RETRY_QUEUE.parent.mkdir(parents=True, exist_ok=True)
    q = json.loads(RETRY_QUEUE.read_text(encoding="utf-8")) if RETRY_QUEUE.exists() else {}
    k_ = f"{style}__{key}{FACE_VARIANT_SFX}"
    if failure is None:
        if k_ not in q:
            return
        q[k_]["resolved"] = time.strftime("%Y-%m-%d %H:%M:%S")
    else:
        failure["attempts"] = q.get(k_, {}).get("attempts", 0) + 1
        q[k_] = failure
    RETRY_QUEUE.write_text(json.dumps(q, indent=1, ensure_ascii=False), encoding="utf-8")


def _progress_hook():
    """generic checkpoint hook: env DOTOPIA_PROGRESS_CMD (e.g. the task's progress generator) after every build."""
    cmd = os.environ.get("DOTOPIA_PROGRESS_CMD")
    if cmd:
        try:
            subprocess.run(cmd, shell=True, cwd=str(ROOT), timeout=120)
        except Exception as err:   # noqa: BLE001 — a checkpoint failure never stops production
            print("PROGRESS_HOOK_FAILED", err, flush=True)


def _build_one_style(style, key, f, f_rt, faces_def, fb, g, roll, rec, t1):
    lim = (float(g["yaw_limit_deg"]), float(g["pitch_limit_deg"]), roll)
    pre = {}
    corr = fb.get("gaze_correctives")
    prev = rec.get(f"{style}__{key}")
    if REUSE_LIMITS and prev:   # rebuild at the limits already chosen (source eye unchanged); step-down still applies
        lim = tuple(prev["limits_deg"])
        pre = {**prev.get("limit_choice", {}), "reused_from_previous_build": prev["limits_deg"],
               "previous_steps": prev.get("steps")}
    elif corr and not corr.get("limits"):
        # same rule as the oval (choose_gaze_limits_corrective) on THIS style's eye, capped by the body limits
        lim_c, pre = choose_style_limits(f, faces_def, key, style, corr["basis"], lim)
        lim = (lim_c[0], lim_c[1], roll)
    steps = []
    while True:
        build_face(key, f, f_rt, faces_def, None, lim, style)
        fa = {n: v["gaze_max_float_after_adaptive_lift_m"] for n, v in INFO[f"{style}__{key}{FACE_VARIANT_SFX}"].items()
              if n.startswith("eyes")}
        src = max(v for n, v in fa.items() if not n.endswith("_rt"))
        rtm = max(v for n, v in fa.items() if n.endswith("_rt"))
        steps.append({"limits_deg": list(lim), "src_float_m": round(src, 6), "rt_float_m": round(rtm, 6)})
        nxt = [x for x in CORR_CANDIDATES if x[0] < lim[0]]
        if (src <= MAX_FLOAT_M + 1e-6 and rtm <= RT_CEILING_M + 1e-6) or not nxt:
            break
        # T01: static runtime residual (does not come from the gaze range: facets / centroid lift) -> stepping
        # further down cannot fix it; stop when the source passes and the last step gained < 0.05 mm runtime
        if (len(steps) > 1 and src <= MAX_FLOAT_M + 1e-6
                and steps[-2]["rt_float_m"] - rtm < STATIC_RT_GAIN_M):
            break
        # T02 (Stage C): no runtime-only step-down probe. T01 evidence: 0 of 7 runtime-only step-downs gained
        # >= STATIC_RT_GAIN_M (sphere, bunny, heart, triangle: facets / centroid lift), and each probe cost 1-2
        # full builds (~4 min). The source rule is unchanged; '--rt-step-probe' restores the probe.
        if src <= MAX_FLOAT_M + 1e-6 and not RT_STEP_PROBE:
            break
        lim = (nxt[0][0], nxt[0][1], roll)
        print("STYLE_GAZE_STEP_DOWN", style, key, lim, round(src * 1000, 3), round(rtm * 1000, 3), "mm", flush=True)
    exc = None
    if steps[-1]["rt_float_m"] > RT_CEILING_M + 1e-6:
        # T03 rule (frog): the runtime residual does not come from the gaze range -> keep the largest candidate
        # whose SOURCE eye passes and record the runtime exception
        ok = [st_ for st_ in steps if st_["src_float_m"] <= MAX_FLOAT_M + 1e-6]
        if ok and tuple(ok[0]["limits_deg"]) != tuple(lim):
            lim = tuple(ok[0]["limits_deg"])
            build_face(key, f, f_rt, faces_def, None, lim, style)
        exc = {"runtime_max_m": steps[-1]["rt_float_m"], "ceiling_m": RT_CEILING_M, "kept_limits_deg": list(lim)}
        print("STYLE_RUNTIME_EXCEPTION", style, key, json.dumps(exc), flush=True)
    rec[f"{style}__{key}{FACE_VARIANT_SFX}"] = {"limits_deg": list(lim), "runtime_float_exception": exc, "limit_choice": pre, "body_limits_deg": [g["yaw_limit_deg"], g["pitch_limit_deg"], roll],
                              "steps": steps, "parts": INFO[f"{style}__{key}{FACE_VARIANT_SFX}"],
                              "gaze_corrective": CORR_TABLES.get(key, {}).get("eye_left") is not None,
                              "params": style_params(faces_def, fb, style)}
    print("STYLE_BUILT", style, key, json.dumps(steps[-1]), round(time.time() - t1, 1), "s", flush=True)
    STYLE_INFO.parent.mkdir(parents=True, exist_ok=True)
    STYLE_INFO.write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


def main():
    t0 = time.time()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(argv[argv.index("--bodies") + 1].split(",")) if "--bodies" in argv else None
    if "--body-only" in argv:   # T03: shape iterations (body source + runtime meshes only; no face/contract/headphones)
        for k in sorted(only or ()):
            build_body_generic(k)
            print("BODY_BUILT", k, json.dumps(INFO[f"body_{k}"]["topology"]), json.dumps(INFO[f"body_{k}"]["sdf_error"]))
        if "--record" in argv and OUT_INFO.exists():   # T03: merge the rebuilt body records into components.json
            rec = json.loads(OUT_INFO.read_text(encoding="utf-8"))
            rec.update({f"body_{k}": INFO[f"body_{k}"] for k in (only or ())})
            OUT_INFO.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
        return
    faces_def = load_json(FACE_JSON, DEFAULT_FACES)
    changed = False
    for k, v in NEW_FACES.items():
        if k not in faces_def["bodies"]:
            faces_def["bodies"][k] = v
            changed = True
    if changed:
        FACE_JSON.write_text(json.dumps(faces_def, indent=2, ensure_ascii=False), encoding="utf-8")
    if "--eye-styles" in argv:   # Phase 4 · T01: style faces only (bodies, oval faces, contracts, headphones untouched)
        # T02: bodies in the GIVEN order (representative bodies first: fail fast)
        order = argv[argv.index("--bodies") + 1].split(",") if "--bodies" in argv else ALL_BODIES
        build_eye_styles(argv[argv.index("--eye-styles") + 1].split(","), order, faces_def)
        return
    # T03 fix: a partial build (--bodies and/or --faces-only) merges into the existing record; before the fix a
    # --faces-only run without --bodies started from an empty record (components.json lost the other bodies)
    partial = only is not None or "--faces-only" in argv
    old = json.loads(OUT_INFO.read_text(encoding="utf-8")) if OUT_INFO.exists() and partial else {}
    INFO.update(old)

    faces_only = set(argv[argv.index("--faces-only") + 1].split(",")) if "--faces-only" in argv else set()
    if faces_only:   # T03: rebuild faces (+ contract) of approved bodies WITHOUT touching their body meshes
        only = (only or set()) | faces_only

    def want(k):
        return only is None or k in only

    def load_rt(key):
        with bpy.data.libraries.load(str(ROOT / f"source/bodies/body_{key}.blend"), link=False) as (_s, d):
            d.meshes = [f"body_{key}_rt"]
        me = d.meshes[0]
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        fld = MeshSDF(co.reshape(-1, 3), [list(pp.vertices) for pp in me.polygons])
        bpy.data.meshes.remove(me)
        return fld
    INFO["materials"] = materials.build_runtime_resources(gs.lighting_params())
    P = bunny.load_params()
    f_b = bunny.bunny_sdf(P)
    if "bunny" in faces_only:
        RT_FIELD["bunny"] = load_rt("bunny")
    elif want("bunny"):
        P, f_b = build_body_bunny()
    else:
        RT_FIELD["bunny"] = None
    if "sphere" in faces_only:
        RT_FIELD["sphere"] = load_rt("sphere")
    elif want("sphere"):
        build_body_sphere()
    prof, pivot = write_bunny_profile(P, f_b, faces_def)
    INFO["gaze_pivot_bunny_m"] = np.round(pivot, 5).tolist()
    INFO["gaze_fit"] = {k: prof["gaze"][k] for k in ("face_fit_radius_m", "face_fit_rms_m")}
    legacy_lim = {}
    for key, fk, pv in (("bunny", f_b, pivot), ("sphere", sphere_f, np.zeros(3))):
        if want(key):
            lim, rec = choose_gaze_limits(fk, faces_def, key, pv)
            legacy_lim[key] = lim
            INFO[f"gaze_{key}"] = {"pivot_m": np.round(pv, 5).tolist(), "limits_deg": list(lim), "max_float_by_limits_m": rec}
            build_face(key, fk, RT_FIELD[key], faces_def, pv, lim)
    hp_variants = {"bunny": (prof["acc_headphones"], f_b), "sphere": (SPHERE_HP, sphere_f)}
    contracts_info = INFO.setdefault("contracts", {})
    for key in bodies.NEW_BODIES:
        f = bodies.field(key)
        hp_variants[key] = (headphone_fit_generic(f), f)
        if not want(key):
            continue
        if key in faces_only:
            Pk, f = bodies.load_params(key), bodies.field(key)
            RT_FIELD[key] = load_rt(key)
        else:
            Pk, f = build_body_generic(key)
        c, rr, rms = fitted_pivot(f, faces_def, key)
        corr = faces_def["bodies"][key].get("gaze_correctives")
        lim, rec = (choose_gaze_limits_corrective(f, faces_def, key, corr["basis"]) if corr
                    else choose_gaze_limits(f, faces_def, key, c))
        if corr and corr.get("limits"):          # T02: explicit limits chosen from the dense validation (report)
            rec["override"] = corr["limits"]
            lim = tuple(float(x) for x in corr["limits"])
        INFO[f"gaze_{key}"] = {"pivot_m": np.round(c, 5).tolist(), "face_fit_radius_m": round(rr, 5), "face_fit_rms_m": rms,
                               "limits_deg": list(lim), "max_float_by_limits_m": rec}
        build_face(key, f, RT_FIELD[key], faces_def, c, lim)
        # T03 rule: the limit choice above ignores the adaptive lift (penetrations it closes raise the eye). Step down
        # until the FINAL source eye floats <= MAX_FLOAT_M (unless the limits were fixed by hand in faces.params)
        while corr and not corr.get("limits"):
            fa = {n: v["gaze_max_float_after_adaptive_lift_m"] for n, v in INFO[f"face__{key}"].items() if n.startswith("eyes")}
            src = max(v for n, v in fa.items() if not n.endswith("_rt"))
            rtm = max(v for n, v in fa.items() if n.endswith("_rt"))
            rec[f"{lim[0]:g}/{lim[1]:g}/after_lift_src_rt"] = [round(src, 6), round(rtm, 6)]
            nxt = [x for x in CORR_CANDIDATES if x[0] < lim[0]]
            if (src <= MAX_FLOAT_M + 1e-6 and rtm <= RT_CEILING_M + 1e-6):
                break
            if not nxt:
                # floor reached and the RUNTIME eye still above the ceiling: the residual does not come from the gaze
                # range (static facet residual of the runtime body) -> keep the largest candidate whose SOURCE eye
                # passes and record the runtime exception (T03: frog)
                ok = [tuple(float(x) for x in kk.split("/")[:2]) for kk, (s_, r_) in
                      ((kk, vv) for kk, vv in rec.items() if kk.endswith("after_lift_src_rt")) if s_ <= MAX_FLOAT_M + 1e-6]
                best = max(ok, default=None)
                if best and best[0] != lim[0]:
                    lim = next(x for x in CORR_CANDIDATES if x[0] == best[0] and x[1] == best[1])
                    INFO[f"gaze_{key}"]["limits_deg"] = list(lim)
                    INFO[f"gaze_{key}"]["runtime_float_exception"] = {
                        "runtime_max_m": round(rtm, 6), "ceiling_m": RT_CEILING_M,
                        "reason": "runtime float stays above the ceiling at every candidate (static facet residual, "
                                  "not the gaze range): largest candidate whose source eye passes is kept"}
                    print("GAZE_RESTORE", key, lim)
                    build_face(key, f, RT_FIELD[key], faces_def, c, lim)
                break
            lim = nxt[0]
            INFO[f"gaze_{key}"]["limits_deg"] = list(lim)
            print("GAZE_STEP_DOWN", key, lim, round(src * 1000, 3), round(rtm * 1000, 3), "mm")
            build_face(key, f, RT_FIELD[key], faces_def, c, lim)
        top = contract.surface_along(f, [0, 0, 1])
        contracts_info[key] = write_contract(key, Pk["family"], f, faces_def, c, rms, {}, {"morphs": [], "weight_range": [0.0, 0.0]},
                                             hp_variants[key][0], lim, head_anchor=top)["contract_version"]
    build_headphones(hp_variants)
    ears = {n: contract.keepout_ellipsoid(np.asarray(e["centre"]) * R, np.asarray(e["radii"]) * R, bunny.ear_frame(e))
            for n, e in P["ears"].items()}
    sec_b = {"morphs": ["ear_left_sway", "ear_right_sway"], "weight_range": [0.0, 0.44],
             "vertex_groups": ["ear_left", "ear_right"], "deg_at_weight_1": P.get("ear_sway_deg", 8.0)}
    if want("bunny"):
        contracts_info["bunny"] = write_contract("bunny", "sdf_body", f_b, faces_def, pivot, prof["gaze"]["face_fit_rms_m"], ears,
                                                 sec_b, prof["acc_headphones"], legacy_lim["bunny"])["contract_version"]
    if want("sphere"):
        contracts_info["sphere"] = write_contract("sphere", "radial_body", sphere_f, faces_def, np.zeros(3), 0.0, {},
                                                  {"morphs": [], "weight_range": [0.0, 0.0]}, SPHERE_HP, legacy_lim["sphere"])["contract_version"]
    FUZZY_JSON.write_text(json.dumps(fuzzy.PARAMS, indent=2, ensure_ascii=False), encoding="utf-8")
    INFO["total_s"] = round(time.time() - t0, 1)
    OUT_INFO.parent.mkdir(parents=True, exist_ok=True)
    OUT_INFO.write_text(json.dumps(INFO, indent=2, ensure_ascii=False), encoding="utf-8")
    print("COMPONENTS_BUILT", json.dumps({k: v for k, v in INFO.items() if not k.startswith("face__")})[:3000])


main()
