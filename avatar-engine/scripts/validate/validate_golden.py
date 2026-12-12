"""Technical validation of the Golden Sphere (Phase 1).

Blender side (source .blend, never saved):
  geometry   : triangle budget, degenerate faces, manifold/topology (Euler), outward normals,
               radius error, runtime facet sagitta, eye clearance over the body
  conformity : eyes over the body for a gaze x blink grid AND along the whole showcase timeline
               (idle + gaze + blinks), blink pivot drift, closed-eye height ratio
  rig        : semantic hierarchy, pivots (eyes_gaze at body centre, eye bones on the eye centre,
               local Z = surface normal, local Y = up tangent), mesh parenting
  animation  : idle loop continuity (value + velocity), blink timing/overshoot, gaze range
GLB side (exports/experimental/*.glb parsed with numpy, independent of the importer):
  node hierarchy, attachment profile vs node positions, rest vertex positions vs Blender (axis
  conversion x,z,-y), normals (unit, outward), materials, morph target, animations (names,
  durations, loop) and vertex positions of ALL meshes at sampled times of every animation vs the
  Blender evaluation of the same frame; plus a Blender-importer round trip.

Output: previews/phase-01-golden-sphere/validation/validation_golden.json
Run: blender -b --factory-startup --python scripts/validate/validate_golden.py
"""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "generate"))
from dotopia import color  # noqa: E402

BLEND = ROOT / "source/bodies/body_sphere_golden.blend"
GLB = ROOT / "exports/experimental/body_sphere_golden.experimental.glb"
PROFILE = ROOT / "source/bodies/body_sphere.attachment.json"
PARAMS = json.loads((ROOT / "source/materials/golden_sphere_shading.json").read_text(encoding="utf-8"))
OUT = ROOT / "previews/phase-01-golden-sphere/validation/validation_golden.json"
R, H, LIFT, FPS = 0.5, 0.75, 0.0012, 30
SRC = ("body_sphere", "eyes_oval_left", "eyes_oval_right")
RT = ("body_sphere_rt", "eyes_oval_left_rt", "eyes_oval_right_rt")
EYES = (*SRC[1:], *RT[1:])
EXPECTED_PARENT = {
    "root": None, "hover": "root", "body_motion": "hover", "body": "body_motion", "face": "body",
    "eyes_gaze": "face", "eye_left": "eyes_gaze", "eye_right": "eyes_gaze", "glasses_anchor": "face",
    "head_anchor": "body", "left_anchor": "body", "right_anchor": "body", "bottom_anchor": "body",
    "secondary_motion": "body",
}
MESH_PARENT = {"body_sphere": "body", "body_sphere_rt": "body", "eyes_oval_left": "eye_left",
               "eyes_oval_left_rt": "eye_left", "eyes_oval_right": "eye_right", "eyes_oval_right_rt": "eye_right"}
BUDGET_RT = {"body_sphere_rt": 3000, "eyes_oval_left_rt": 128, "eyes_oval_right_rt": 128}

RESULTS = {"checks": {}, "info": {}}


def check(name, ok, **info):
    RESULTS["checks"][name] = {"pass": bool(ok), **{k: _clean(v) for k, v in info.items()}}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(RESULTS["checks"][name])[:300])


def _clean(v):
    if isinstance(v, (np.floating, float)):
        return round(float(v), 7)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (list, tuple, np.ndarray)):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    return v


# ------------------------------------------------------------------------------------ blender side

def gs():
    import golden_sphere
    return golden_sphere


def world_verts(name, deps=None):
    deps = deps or bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.objects[name].evaluated_get(deps)
    me = ev.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    M = np.array(ev.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


def world_tri_points(name, deps=None):
    """Vertices + triangle centroids + edge midpoints (catches chord sag between vertices)."""
    deps = deps or bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.objects[name].evaluated_get(deps)
    me = ev.data
    me.calc_loop_triangles()
    v = world_verts(name, deps)
    tris = np.array([t.vertices[:] for t in me.loop_triangles])
    cen = v[tris].mean(axis=1)
    mids = np.concatenate([(v[tris[:, a]] + v[tris[:, b]]) / 2 for a, b in ((0, 1), (1, 2), (2, 0))])
    return np.concatenate([v, cen, mids])


def body_centre():
    arm = bpy.data.objects["rig_dotopia"]
    return np.array(arm.matrix_world @ arm.pose.bones["body"].head)


def clear_anim():
    arm = bpy.data.objects["rig_dotopia"]
    arm.animation_data.action = None
    gs().reset_pose(arm)
    for n in EYES:
        k = bpy.data.objects[n].data.shape_keys
        k.animation_data.action = None
        k.key_blocks["blink"].value = 0.0
    bpy.context.view_layer.update()


def set_actions(arm_action=None, key_prefix=None):
    clear_anim()
    arm = bpy.data.objects["rig_dotopia"]
    if arm_action:
        arm.animation_data.action = bpy.data.actions[arm_action]
    if key_prefix:
        for n in EYES:
            bpy.data.objects[n].data.shape_keys.animation_data.action = bpy.data.actions[f"{key_prefix}{n}"]


def geometry_checks():
    clear_anim()
    deps = bpy.context.evaluated_depsgraph_get()
    c = body_centre()
    budget = {}
    body_max_r = {}
    for name in (*SRC, *RT):
        ev = bpy.data.objects[name].evaluated_get(deps)
        bm = bmesh.new()
        bm.from_mesh(ev.data)
        bm.transform(ev.matrix_world)
        bm.normal_update()
        tris = sum(len(f.verts) - 2 for f in bm.faces)
        budget[name] = tris
        degenerate = sum(1 for f in bm.faces if f.calc_area() < 1e-12)
        nonman = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
        boundary = sum(1 for e in bm.edges if e.is_boundary)
        euler = len(bm.verts) - len(bm.edges) + len(bm.faces)
        radial_dots = [f.normal.normalized().dot((f.calc_center_median() - Vector(c)).normalized()) for f in bm.faces]
        r = np.array([(v.co - Vector(c)).length for v in bm.verts])
        cen_r = np.array([(f.calc_center_median() - Vector(c)).length for f in bm.faces])
        bm.free()
        if name.startswith("body"):
            body_max_r[name] = float(r.max())
            check(f"geometry.{name}.topology_closed_sphere", degenerate == 0 and nonman == 0 and boundary == 0 and euler == 2,
                  tris=tris, degenerate=degenerate, non_manifold=nonman, boundary_edges=boundary, euler=euler)
            check(f"geometry.{name}.normals_outward", min(radial_dots) > 0.95, min_dot_face_normal_radial=min(radial_dots))
            check(f"geometry.{name}.radius", abs(r.max() - R) < 2e-3 and abs(r.min() - R) < 3e-3,
                  vertex_radius_min=r.min(), vertex_radius_max=r.max(), facet_sagitta_max=R - cen_r.min(),
                  facet_sagitta_over_lift=(R - cen_r.min()) / LIFT)
        else:
            check(f"geometry.{name}.topology_disk", degenerate == 0 and nonman == 0 and euler == 1,
                  tris=tris, degenerate=degenerate, non_manifold=nonman, boundary_edges=boundary, euler=euler)
            check(f"geometry.{name}.normals_outward", min(radial_dots) > 0.99, min_dot_face_normal_radial=min(radial_dots))
    for name in EYES:
        body = "body_sphere_rt" if name.endswith("_rt") else "body_sphere"
        pts = world_tri_points(name, deps)
        d = np.linalg.norm(pts - c, axis=1)
        check(f"geometry.{name}.clearance_over_body", d.min() - body_max_r[body] > 0,
              clearance_min=d.min() - body_max_r[body], height_max=d.max() - R, lift=LIFT)
    for name, lim in BUDGET_RT.items():
        check(f"budget.{name}", budget[name] <= lim, tris=budget[name], budget=lim)
    RESULTS["info"]["triangles"] = budget


def conformity_checks():
    g = gs()
    arm = bpy.data.objects["rig_dotopia"]
    worst = {n: [1e9, -1e9] for n in EYES}
    # (a) gaze x blink grid, no idle
    for yaw in (-12, -6, 0, 6, 12):
        for pitch in (-8, 0, 8):
            for blink in (0.0, 0.5, 1.0):
                clear_anim()
                g.apply_gaze(arm.pose.bones, yaw, pitch)
                for n in EYES:
                    bpy.data.objects[n].data.shape_keys.key_blocks["blink"].value = blink
                bpy.context.view_layer.update()
                deps = bpy.context.evaluated_depsgraph_get()
                c = body_centre()
                for n in EYES:
                    d = np.linalg.norm(world_tri_points(n, deps) - c, axis=1) - R
                    worst[n][0] = min(worst[n][0], d.min())
                    worst[n][1] = max(worst[n][1], d.max())
    for n in EYES:
        check(f"conformity.grid.{n}", worst[n][0] > 0 and worst[n][1] < LIFT + 2e-4,
              height_min=worst[n][0], height_max=worst[n][1], grid="yaw +-12, pitch +-8, blink 0/0.5/1")
    # (b) full showcase timeline: idle + gaze + blinks
    set_actions("showcase", "showcase_blink__")
    sc = bpy.context.scene
    lo = {n: 1e9 for n in EYES}
    hi = {n: -1e9 for n in EYES}
    for f in range(1, 361, 3):
        sc.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        c = body_centre()
        for n in EYES:
            d = np.linalg.norm(world_tri_points(n, deps) - c, axis=1) - R
            lo[n], hi[n] = min(lo[n], d.min()), max(hi[n], d.max())
    for n in EYES:
        check(f"conformity.showcase.{n}", lo[n] > 0 and hi[n] < LIFT + 2e-4, height_min=lo[n], height_max=hi[n],
              frames="1..360 step 3")
    # (c) blink pivot: the eye-centre vertex (blink pivot) does not move; closed height ratio.
    # The vertex centroid is reported for information only: ring spacing is non-uniform and the patch
    # is defined in front projection, so the centroid is not the pivot.
    from dotopia import geometry
    arm_bones = bpy.data.objects["rig_dotopia"].data.bones
    for n in EYES:
        clear_anim()
        v0 = world_verts(n)
        bpy.data.objects[n].data.shape_keys.key_blocks["blink"].value = 1.0
        bpy.context.view_layer.update()
        v1 = world_verts(n)
        c = body_centre()
        side = "left" if "_left" in n else "right"
        pivot = np.array(bpy.data.objects["rig_dotopia"].matrix_world @ arm_bones[f"eye_{side}"].head_local)
        k = int(np.argmin(np.linalg.norm(v0 - pivot, axis=1)))
        t_u, t_v, nrm = (np.array(x) for x in geometry.surface_frame(Vector(pivot - c).normalized()))
        h0, h1 = np.ptp((v0 - c) @ t_v), np.ptp((v1 - c) @ t_v)
        w0, w1 = np.ptp((v0 - c) @ t_u), np.ptp((v1 - c) @ t_u)
        dc = v1.mean(axis=0) - v0.mean(axis=0)
        check(f"blink.{n}.pivot_fixed", np.linalg.norm(v1[k] - v0[k]) < 1e-5 and abs(h1 / h0 - 0.07) < 0.01
              and abs(w1 / w0 - 1) < 0.01,
              pivot_vertex_drift=np.linalg.norm(v1[k] - v0[k]), pivot_vertex_to_bone_head=np.linalg.norm(v0[k] - pivot),
              closed_height_ratio=h1 / h0, width_ratio=w1 / w0,
              info_vertex_centroid_tangential_shift=np.linalg.norm(dc - nrm * dc.dot(nrm)))
    clear_anim()


def rig_checks():
    arm = bpy.data.objects["rig_dotopia"]
    bones = arm.data.bones
    actual = {b.name: (b.parent.name if b.parent else None) for b in bones}
    check("rig.hierarchy", actual == EXPECTED_PARENT, bones=len(bones),
          mismatches={k: [actual.get(k), v] for k, v in EXPECTED_PARENT.items() if actual.get(k) != v})
    Mw = arm.matrix_world
    centre = Vector((0, 0, H))
    for b in ("hover", "body_motion", "body", "face", "eyes_gaze", "secondary_motion"):
        check(f"rig.pivot.{b}_at_body_centre", ((Mw @ bones[b].head_local) - centre).length < 1e-5,
              head=list(Mw @ bones[b].head_local))
    check("rig.pivot.root_at_origin", (Mw @ bones["root"].head_local).length < 1e-6)
    for side in ("left", "right"):
        b = bones[f"eye_{side}"]
        head = Mw @ b.head_local
        radial = (head - centre).normalized()
        z = (Mw.to_3x3() @ b.matrix_local.col[2].to_3d()).normalized()  # armature-space bone frame
        y = (Mw.to_3x3() @ b.matrix_local.col[1].to_3d()).normalized()
        eye_cen = Vector(world_verts(f"eyes_oval_{side}").mean(axis=0))
        check(f"rig.pivot.eye_{side}", math.degrees(z.angle(radial)) < 0.1 and abs(y.dot(z)) < 1e-4 and y.z > 0.9
              and ((head - centre).length - R) < LIFT + 1e-4 and (eye_cen - head).length < 0.002,
              z_vs_normal_deg=math.degrees(z.angle(radial)), y_dot_z=y.dot(z), y_up_component=y.z,
              head_height_over_R=(head - centre).length - R, eye_centroid_to_pivot=(eye_cen - head).length)
    exp_anchor = {"head_anchor": (0, 0, R), "left_anchor": (R, 0, 0), "right_anchor": (-R, 0, 0), "bottom_anchor": (0, 0, -R)}
    for a, p in exp_anchor.items():
        err = ((Mw @ bones[a].head_local) - centre - Vector(p)).length
        check(f"rig.anchor.{a}", err < 1e-5, error=err)
    par = {n: (bpy.data.objects[n].parent_type, bpy.data.objects[n].parent_bone) for n in MESH_PARENT}
    check("rig.mesh_parenting", all(par[n] == ("BONE", b) for n, b in MESH_PARENT.items()), parenting=par)


def animation_checks():
    g = gs()
    arm = bpy.data.objects["rig_dotopia"]
    sc = bpy.context.scene

    def pose_vec(f):
        sc.frame_set(f)
        pb = arm.pose.bones
        return np.array([*pb["hover"].location, *pb["body_motion"].rotation_euler])

    set_actions("idle")
    p1, p2, p120, p121 = (pose_vec(f) for f in (1, 2, 120, 121))
    v_analytic = 0.012 * 2 * math.pi / (4 * FPS)  # hover velocity at t=0 (per frame)
    hover_amp = max(abs(pose_vec(f)[1]) for f in range(1, 122))
    check("anim.idle.loop_value", np.abs(p121 - p1).max() < 1e-6, max_diff=np.abs(p121 - p1).max())
    v_start, v_end = (p2 - p1)[1], (p121 - p120)[1]
    check("anim.idle.loop_velocity", abs(v_start - v_end) < 0.15 * v_analytic and abs(v_start - v_analytic) < 0.15 * v_analytic,
          hover_velocity_start=v_start, hover_velocity_end=v_end, analytic=v_analytic)
    check("anim.idle.amplitude", abs(hover_amp - 0.012) < 1e-3, hover_amplitude=hover_amp, of_diameter=hover_amp / (2 * R))
    set_actions(None, "blink__")
    kb = bpy.data.objects["eyes_oval_left_rt"].data.shape_keys.key_blocks["blink"]
    vals = []
    for f in range(1, 12):
        sc.frame_set(f)
        vals.append(kb.value)
    check("anim.blink.timing", vals[0] == 0 and abs(vals[3] - 1) < 1e-6 and abs(vals[4] - 1) < 1e-6 and abs(vals[9]) < 1e-6
          and max(vals) <= 1 + 1e-6 and min(vals) >= -1e-6, values_frames_1_11=vals,
          close_ms=3 / FPS * 1000, open_ms=5 / FPS * 1000)
    set_actions("gaze")
    yaws = []
    for f in range(1, 161):
        sc.frame_set(f)
        yaws.append(math.degrees(arm.pose.bones["eyes_gaze"].rotation_euler[1]))
    prof = json.loads(PROFILE.read_text(encoding="utf-8"))
    check("anim.gaze.range", max(abs(y) for y in yaws) <= prof["gaze"]["yaw_limit_deg"],
          yaw_max_abs=max(abs(y) for y in yaws), limit=prof["gaze"]["yaw_limit_deg"])
    clear_anim()


# --------------------------------------------------------------------------------------- glb side

COMP = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16, 5120: np.int8}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path: Path):
        data = path.read_bytes()
        magic, ver, length = struct.unpack_from("<III", data, 0)
        assert magic == 0x46546C67 and ver == 2
        off, chunks = 12, {}
        while off < length:
            clen, ctype = struct.unpack_from("<II", data, off)
            chunks[ctype] = data[off + 8: off + 8 + clen]
            off += 8 + clen
        self.j = json.loads(chunks[0x4E4F534A])
        self.bin = chunks.get(0x004E4942, b"")
        self.parent = {}
        for i, n in enumerate(self.j["nodes"]):
            for ch in n.get("children", []):
                self.parent[ch] = i
        self.index = {n.get("name"): i for i, n in enumerate(self.j["nodes"])}

    def acc(self, idx):
        a = self.j["accessors"][idx]
        dt = np.dtype(COMP[a["componentType"]])
        k = NCOMP[a["type"]]
        if "bufferView" in a:
            bv = self.j["bufferViews"][a["bufferView"]]
            start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
            stride = bv.get("byteStride", 0)
            if stride and stride != dt.itemsize * k:
                arr = np.ndarray((a["count"], k), dtype=dt, buffer=self.bin, offset=start, strides=(stride, dt.itemsize))
            else:
                arr = np.frombuffer(self.bin, dtype=dt, count=a["count"] * k, offset=start).reshape(a["count"], k)
            arr = arr.astype(np.float64)
        else:
            arr = np.zeros((a["count"], k))
        if "sparse" in a:
            sp = a["sparse"]
            ibv = self.j["bufferViews"][sp["indices"]["bufferView"]]
            idt = np.dtype(COMP[sp["indices"]["componentType"]])
            ind = np.frombuffer(self.bin, dtype=idt, count=sp["count"],
                                offset=ibv.get("byteOffset", 0) + sp["indices"].get("byteOffset", 0))
            vbv = self.j["bufferViews"][sp["values"]["bufferView"]]
            val = np.frombuffer(self.bin, dtype=dt, count=sp["count"] * k,
                                offset=vbv.get("byteOffset", 0) + sp["values"].get("byteOffset", 0)).reshape(-1, k)
            arr = arr.copy()
            arr[ind] = val
        return arr

    @staticmethod
    def quat_mat(q):
        x, y, z, w = q
        return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

    def local(self, i, over=None):
        n = self.j["nodes"][i]
        if "matrix" in n and not over:
            return np.array(n["matrix"]).reshape(4, 4).T
        over = over or {}
        t = over.get("translation", n.get("translation", [0, 0, 0]))
        r = over.get("rotation", n.get("rotation", [0, 0, 0, 1]))
        s = over.get("scale", n.get("scale", [1, 1, 1]))
        M = np.eye(4)
        M[:3, :3] = self.quat_mat(r) @ np.diag(s)
        M[:3, 3] = t
        return M

    def sample(self, s, t):
        inp = self.acc(s["input"])[:, 0]
        out = self.acc(s["output"])
        interp = s.get("interpolation", "LINEAR")
        nk = len(inp)
        out = out.reshape(nk, -1) if interp != "CUBICSPLINE" else out.reshape(nk, 3, -1)[:, 1]
        if t <= inp[0]:
            return out[0]
        if t >= inp[-1]:
            return out[-1]
        i1 = int(np.searchsorted(inp, t, side="right"))
        i0 = i1 - 1
        u = (t - inp[i0]) / (inp[i1] - inp[i0])
        if interp == "STEP":
            return out[i0]
        a, b = out[i0], out[i1]
        if out.shape[1] == 4 and "rot" in s.get("_path", ""):
            if a.dot(b) < 0:
                b = -b
            q = a * (1 - u) + b * u
            return q / np.linalg.norm(q)
        return a * (1 - u) + b * u

    def anim_state(self, name, t):
        over, weights = {}, {}
        if name is None:
            return over, weights
        anim = next(a for a in self.j["animations"] if a["name"] == name)
        for ch in anim["channels"]:
            s = dict(anim["samplers"][ch["sampler"]])
            s["_path"] = "rot" if ch["target"]["path"] == "rotation" else ch["target"]["path"]
            v = self.sample(s, t)
            node, path = ch["target"]["node"], ch["target"]["path"]
            if path == "weights":
                weights[node] = v
            else:
                over.setdefault(node, {})[path] = v.tolist()
        return over, weights

    def world(self, i, over):
        M = self.local(i, over.get(i))
        p = self.parent.get(i)
        return M if p is None else self.world(p, over) @ M

    def duration(self, name):
        anim = next(a for a in self.j["animations"] if a["name"] == name)
        return max(self.j["accessors"][s["input"]]["max"][0] for s in anim["samplers"])

    def mesh_world(self, node_name, anim=None, t=0.0, with_normals=False):
        i = self.index[node_name]
        over, weights = self.anim_state(anim, t)
        M = self.world(i, over)
        mesh = self.j["meshes"][self.j["nodes"][i]["mesh"]]
        pts, nrm = [], []
        w = weights.get(i, self.j["nodes"][i].get("weights", mesh.get("weights")))
        for prim in mesh["primitives"]:
            p = self.acc(prim["attributes"]["POSITION"])
            n = self.acc(prim["attributes"]["NORMAL"])
            for k, tg in enumerate(prim.get("targets", [])):
                wk = float(w[k]) if w is not None and len(w) > k else 0.0
                if wk:
                    p = p + wk * self.acc(tg["POSITION"])
                    if "NORMAL" in tg:
                        n = n + wk * self.acc(tg["NORMAL"])
            pts.append(p @ M[:3, :3].T + M[:3, 3])
            nw = n @ np.linalg.inv(M[:3, :3])  # normal matrix (inverse transpose)
            nrm.append(nw)
        P = np.concatenate(pts)
        if with_normals:
            return P, np.concatenate(nrm)
        return P


def to_gltf(a):
    a = np.asarray(a)
    return np.stack([a[:, 0], a[:, 2], -a[:, 1]], axis=1)


def hausdorff(A, B):
    def one(X, Y):
        best = np.empty(len(X))
        for s in range(0, len(X), 512):
            d = ((X[s:s + 512, None, :] - Y[None, :, :]) ** 2).sum(-1)
            best[s:s + 512] = np.sqrt(d.min(axis=1))
        return best.max()
    return max(one(A, B), one(B, A))


def glb_checks():
    g = Glb(GLB)
    j = g.j
    RESULTS["info"]["glb"] = {"path": str(GLB.relative_to(ROOT)), "bytes": GLB.stat().st_size,
                              "generator": j["asset"].get("generator"), "animations": [a["name"] for a in j["animations"]],
                              "nodes": len(j["nodes"]), "meshes": [m["name"] for m in j["meshes"]],
                              "vertices": {m["name"]: sum(j["accessors"][p["attributes"]["POSITION"]]["count"] for p in m["primitives"]) for m in j["meshes"]},
                              "extras_rig": j["nodes"][g.index["rig_dotopia"]].get("extras")}
    # hierarchy
    nm = lambda i: j["nodes"][i].get("name") if i is not None else None  # noqa: E731
    actual = {b: nm(g.parent.get(g.index[b])) for b in EXPECTED_PARENT}
    exp = dict(EXPECTED_PARENT, root="rig_dotopia")
    meshes = {m: nm(g.parent.get(g.index[m])) for m in RT}
    check("glb.hierarchy", actual == exp and all(meshes[m] == MESH_PARENT[m] for m in RT),
          mismatches={k: [actual[k], v] for k, v in exp.items() if actual[k] != v}, mesh_parents=meshes)
    check("glb.experimental_label", "EXPERIMENTAL" in str(j["nodes"][g.index["rig_dotopia"]].get("extras", {})))
    # attachment profile vs node world positions (relative to the body node)
    over = {}
    body_w = g.world(g.index["body"], over)[:3, 3]
    check("glb.body_centre_height", abs(body_w[1] - H) < 1e-5 and abs(body_w[0]) < 1e-6 and abs(body_w[2]) < 1e-6,
          body_world=body_w.tolist())
    prof = json.loads(PROFILE.read_text(encoding="utf-8"))
    errs = {}
    for a, d in prof["anchors"].items():
        p = g.world(g.index[a], over)[:3, 3] - body_w
        errs[a] = float(np.linalg.norm(p - np.array(d["position"])))
    check("glb.attachment_profile_matches_nodes", max(errs.values()) < 1e-5, errors=errs)
    nerr = {}
    for a, d in prof["anchors"].items():
        pos = np.array(d["position"])
        nerr[a] = float(np.degrees(np.arccos(np.clip(np.dot(np.array(d["surface_normal"]), pos / np.linalg.norm(pos)), -1, 1))))
        if a.startswith("eye_") or a == "glasses_anchor":  # framed anchors: bone Z must be the normal, Y tangent
            nerr[a + ".bone_z"] = float(np.degrees(np.arccos(np.clip(np.dot(d["bone_z"], d["surface_normal"]), -1, 1))))
            nerr[a + ".up_dot_normal"] = float(abs(np.dot(d["up"], d["surface_normal"])))
    check("profile.normals_and_frames", all(v < 0.1 for v in nerr.values()), deg_or_dot=nerr)
    # rest positions vs Blender (axis conversion)
    clear_anim()
    rest_err, normals = {}, {}
    for m in RT:
        Pg, Ng = g.mesh_world(m, with_normals=True)
        Pb = to_gltf(world_verts(m))
        rest_err[m] = hausdorff(Pg, Pb)
        Nn = Ng / np.linalg.norm(Ng, axis=1, keepdims=True)
        raw_len = np.linalg.norm(g.acc(j["meshes"][j["nodes"][g.index[m]]["mesh"]]["primitives"][0]["attributes"]["NORMAL"]), axis=1)
        radial = Pg - body_w
        radial /= np.linalg.norm(radial, axis=1, keepdims=True)
        normals[m] = {"unit_error_max": np.abs(raw_len - 1).max(), "min_dot_radial": (Nn * radial).sum(1).min()}
    check("glb.rest_positions_vs_blender", max(rest_err.values()) < 1e-5, hausdorff=rest_err,
          note="Blender world -> glTF (x, z, -y)")
    check("glb.normals", all(v["unit_error_max"] < 1e-3 and v["min_dot_radial"] > 0.99 for v in normals.values()), normals=normals)
    # morph target
    ok_t = all(j["meshes"][j["nodes"][g.index[m]]["mesh"]].get("extras", {}).get("targetNames") == ["blink"] for m in RT[1:])
    blink_err = {}
    for m in RT[1:]:
        bpy.data.objects[m].data.shape_keys.key_blocks["blink"].value = 1.0
        bpy.context.view_layer.update()
        Pb = to_gltf(world_verts(m))
        bpy.data.objects[m].data.shape_keys.key_blocks["blink"].value = 0.0
        i = g.index[m]
        j["nodes"][i]["weights"] = [1.0]
        blink_err[m] = hausdorff(g.mesh_world(m), Pb)
        j["nodes"][i].pop("weights")
    bpy.context.view_layer.update()
    check("glb.morph_target_blink", ok_t and max(blink_err.values()) < 1e-5, target_names_ok=ok_t, hausdorff_weight1=blink_err)
    # materials
    mats = {m["name"]: m for m in j["materials"]}
    eye_lin = color.srgb_to_linear(np.array(color.hex_to_srgb(PARAMS["eye_albedo_hex"])))
    eye_bc = mats["mat_eye_dark__studio"]["pbrMetallicRoughness"].get("baseColorFactor", [1, 1, 1, 1])
    body_pbr = mats["mat_smooth__studio"]["pbrMetallicRoughness"]
    check("glb.materials", np.abs(np.array(eye_bc[:3]) - eye_lin).max() < 1e-4
          and body_pbr.get("baseColorFactor", [1, 1, 1, 1])[:3] == [1, 1, 1]
          and abs(body_pbr.get("roughnessFactor", 1) - PARAMS["variant_a"]["roughness"]) < 1e-4
          and not any(m.get("doubleSided") for m in j["materials"]),
          eye_base_color_linear=eye_bc[:3], expected_eye_linear=eye_lin.tolist(), body=body_pbr,
          double_sided=[m.get("doubleSided", False) for m in j["materials"]],
          note="only Variant A PBR is exportable; the matcap (B) needs a custom renderer shader")
    # animations: names, durations, idle loop
    names = {a["name"] for a in j["animations"]}
    dur = {n: g.duration(n) for n in names}
    exp_dur = {"idle": 120 / FPS, "gaze": 159 / FPS, "blink": 9 / FPS, "showcase": 359 / FPS}
    check("glb.animations_present", names == set(exp_dur) and all(abs(dur[n] - exp_dur[n]) < 1e-3 for n in exp_dur),
          durations=dur, expected=exp_dur)
    o0, _ = g.anim_state("idle", 0.0)
    o1, _ = g.anim_state("idle", dur["idle"])
    diff = max(np.abs(np.array(o0[k][p]) - np.array(o1[k][p])).max() for k in o0 for p in o0[k])
    check("glb.idle_loop_closed", diff < 1e-5, max_first_last_diff=diff)
    # animated vertex positions: glTF sampled at t vs Blender evaluated at the same frame
    plans = {"idle": ("idle", None, (1, 16, 31, 61, 91, 121)),
             "gaze": ("gaze", None, (1, 26, 32, 46, 74, 90, 114, 140, 160)),
             "blink": (None, "blink__", (1, 2, 3, 4, 5, 7, 10)),
             "showcase": ("showcase", "showcase_blink__", (1, 43, 84, 100, 141, 153, 204, 300, 360))}
    sc = bpy.context.scene
    anim_err = {}
    for anim, (arm_act, key_pre, frames) in plans.items():
        set_actions(arm_act, key_pre)
        worst = 0.0
        for f in frames:
            sc.frame_set(f)
            deps = bpy.context.evaluated_depsgraph_get()
            t = (f - 1) / FPS
            for m in RT:
                worst = max(worst, hausdorff(g.mesh_world(m, anim, t), to_gltf(world_verts(m, deps))))
        anim_err[anim] = worst
    check("glb.animated_vertices_vs_blender", max(anim_err.values()) < 1e-4, hausdorff_max_per_animation=anim_err,
          note="all runtime meshes, world space, sampled frames per animation; t = (frame-1)/30")
    clear_anim()
    return g


def reimport_check():
    clear_anim()
    ref = {m: world_verts(m) for m in RT}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(GLB))
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    for a in arms:
        if a.animation_data:
            a.animation_data.action = None
        for pb in a.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
            pb.scale = (1, 1, 1)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.shape_keys:
            if o.data.shape_keys.animation_data:
                o.data.shape_keys.animation_data.action = None
            for kb in o.data.shape_keys.key_blocks:
                kb.value = 0.0
    bpy.context.view_layer.update()
    errs = {m: hausdorff(world_verts(m), ref[m]) for m in RT if m in bpy.data.objects}
    check("glb.blender_reimport_round_trip", len(errs) == 3 and len(arms) == 1 and len(arms[0].data.bones) == 14
          and max(errs.values()) < 1e-5,
          meshes=sorted(o.name for o in bpy.data.objects if o.type == "MESH"),
          bones=len(arms[0].data.bones) if arms else 0, hausdorff=errs,
          actions=sorted(a.name for a in bpy.data.actions))


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    geometry_checks()
    rig_checks()
    conformity_checks()
    animation_checks()
    glb_checks()
    reimport_check()
    total = len(RESULTS["checks"])
    passed = sum(c["pass"] for c in RESULTS["checks"].values())
    RESULTS["summary"] = {"passed": passed, "total": total, "blender": bpy.app.version_string}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(RESULTS, indent=2, ensure_ascii=False), encoding="utf-8")
    print("VALIDATION", json.dumps(RESULTS["summary"]))


main()
