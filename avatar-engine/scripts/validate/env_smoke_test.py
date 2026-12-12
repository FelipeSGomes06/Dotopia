"""Phase 0 feasibility smoke test — NOT the Golden Model.

Proves the pipeline end to end inside Blender (headless):
  1. pole-free quad-sphere body + conforming oval eye shells (real thickness)
  2. smooth / eye materials (Principled BSDF)
  3. universal semantic rig, rigid bone parenting (ADR-0002)
  4. neutral studio lighting, orthographic front/side/back/three_quarter renders
     (Cycles GPU, Standard view transform) + one EEVEE render + perspective AgX render
  5. SDF smooth-union probe via Geometry Nodes (needed for bunny/frog bodies)
  6. GLB export -> re-import in an empty scene -> geometry/transform/bone comparison

Run (from dotopia-assets/):
  blender -b --factory-startup --python scripts/validate/env_smoke_test.py
Outputs: previews/phase-00-smoke/  (renders, smoke_results.json, smoke_scene.blend)
         exports/_scratch/smoke_test.glb
"""
from __future__ import annotations

import json
import math
import sys
import time
import traceback
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

from dotopia import geometry, rig  # noqa: E402

OUT = ROOT / "previews" / "phase-00-smoke"
GLB = ROOT / "exports" / "_scratch" / "smoke_test.glb"
OUT.mkdir(parents=True, exist_ok=True)
GLB.parent.mkdir(parents=True, exist_ok=True)

R = 0.5                 # body radius (diameter 1.0)
H = 0.75                # body centre height above entity origin
EYE = dict(azimuth=11.8, elevation=5.7, width=0.19 * R, height=0.27 * R)  # reference-analysis §3
RESULTS: dict = {"blender": bpy.app.version_string, "steps": {}}


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_linear(h: str) -> tuple[float, float, float, float]:
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (1, 3, 5)) + (1.0,)


def step(name):
    def deco(fn):
        def run(*a, **kw):
            t0 = time.perf_counter()
            try:
                value = fn(*a, **kw)
                RESULTS["steps"][name] = {"ok": True, "seconds": round(time.perf_counter() - t0, 2), **(value or {})}
            except Exception as exc:  # report, keep going
                RESULTS["steps"][name] = {"ok": False, "seconds": round(time.perf_counter() - t0, 2),
                                          "error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1500:]}
                value = None
            # persist after every step: a native crash (GPU driver) must not lose earlier results
            (OUT / "smoke_results.json").write_text(json.dumps(RESULTS, indent=2, default=str), encoding="utf-8")
            return value
        return run
    return deco


def set_inputs(node, values: dict) -> list[str]:
    missing = []
    for key, val in values.items():
        if key in node.inputs:
            node.inputs[key].default_value = val
        else:
            missing.append(key)
    return missing


def principled(name: str, values: dict) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    missing = set_inputs(bsdf, values)
    if missing:
        RESULTS.setdefault("material_inputs_missing", {})[name] = missing
    return mat


@step("build_scene")
def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"

    body = geometry.mesh_object_from_bmesh("body_sphere", geometry.quad_sphere_bmesh(R, cuts=23))
    body.location.z = H
    sub = body.modifiers.new("subdiv", "SUBSURF")
    sub.levels, sub.render_levels = 1, 2

    eyes = {}
    for side, sign in (("eye_left", 1.0), ("eye_right", -1.0)):
        eye = geometry.oval_shell_on_sphere(
            f"eyes_oval_{side.split('_')[1]}", R, sign * EYE["azimuth"], EYE["elevation"],
            EYE["width"], EYE["height"], lift=0.0015, thickness=0.004)
        eye.location.z = H
        eyes[side] = eye

    m_body = principled("mat_smooth", {
        "Base Color": hex_linear("#FFFFFF"), "Roughness": 0.4, "Specular IOR Level": 0.4,
        "Sheen Weight": 0.1, "Subsurface Weight": 0.05, "Subsurface Scale": 0.02})
    m_eye = principled("mat_eye_dark", {"Base Color": hex_linear("#232323"), "Roughness": 0.6, "Specular IOR Level": 0.2})
    body.data.materials.append(m_body)
    for e in eyes.values():
        e.data.materials.append(m_eye)

    anchors = {
        "eye_left": geometry.surface_direction(EYE["azimuth"], EYE["elevation"]) * R,
        "eye_right": geometry.surface_direction(-EYE["azimuth"], EYE["elevation"]) * R,
        "glasses_anchor": geometry.surface_direction(0, EYE["elevation"]) * R,
        "head_anchor": Vector((0, 0, R)),
        "left_anchor": Vector((R, 0, 0)),
        "right_anchor": Vector((-R, 0, 0)),
        "bottom_anchor": Vector((0, 0, -R)),
    }
    arm = rig.build_semantic_rig("rig_dotopia", H, anchors)
    rig.parent_to_bone(body, arm, "body")
    for bone, eye in eyes.items():
        rig.parent_to_bone(eye, arm, bone)

    deps = bpy.context.evaluated_depsgraph_get()
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.evaluated_get(deps).data.polygons)
            for o in scene.objects if o.type == "MESH"}
    base_quads = len(body.data.polygons)
    return {"tris_evaluated": tris, "body_base_quads": base_quads, "bones": [b.name for b in arm.data.bones]}


def look_at(obj, target: Vector):
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


@step("studio_setup")
def studio_setup():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("studio_world")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = hex_linear("#1E1E2E")
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world
    centre = Vector((0, 0, H))

    def area(name, direction, energy, size, color):
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.size, data.color = energy, size, color
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = centre + Vector(direction).normalized() * 4.0
        look_at(obj, centre)

    # Provisional: key upper-left-front (viewer's left = -X), cool fill lower-right-front. Calibrated in Phase 1.
    area("key_light", (-0.6, -0.55, 0.6), 220.0, 2.5, (1.0, 0.98, 0.96))
    area("fill_light", (0.7, -0.5, -0.3), 70.0, 4.0, (0.72, 0.78, 1.0))
    area("rim_light", (0.3, 0.8, 0.5), 60.0, 2.0, (0.85, 0.88, 1.0))

    views = {"front": (0, 0), "side": (90, 0), "back": (180, 0), "three_quarter": (35, 15)}
    for name, (az, el) in views.items():
        cam_data = bpy.data.cameras.new(f"cam_{name}")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 1.4
        cam = bpy.data.objects.new(f"cam_{name}", cam_data)
        scene.collection.objects.link(cam)
        cam.location = centre + geometry.surface_direction(az, el) * 6.0
        look_at(cam, centre)
    persp = bpy.data.cameras.new("cam_presentation")
    persp.lens = 85
    cam = bpy.data.objects.new("cam_presentation", persp)
    scene.collection.objects.link(cam)
    cam.location = centre + geometry.surface_direction(28, 12) * 4.2
    look_at(cam, centre)
    return {"views": list(views) + ["presentation"]}


def configure_cycles(samples: int):
    """Device from env DOTOPIA_CYCLES_DEVICE (CUDA | OPTIX | CPU). Default CUDA:
    on this machine (driver 610.88) the OptiX kernel fails to compile (OPTIX_ERROR_INTERNAL_COMPILER_ERROR)."""
    import os
    device = os.environ.get("DOTOPIA_CYCLES_DEVICE", "CUDA").upper()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    if device == "CPU":
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        return ["CPU"]
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = device
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == device
    scene.cycles.device = "GPU"
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    return [d.name for d in prefs.devices if d.use]


@step("render_cycles_ortho")
def render_cycles():
    scene = bpy.context.scene
    devices = configure_cycles(128)
    scene.render.resolution_x = scene.render.resolution_y = 768
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.image_settings.file_format = "PNG"
    files, timings = [], {}
    for name in ("front", "side", "back", "three_quarter"):
        scene.camera = bpy.data.objects[f"cam_{name}"]
        scene.render.filepath = str(OUT / f"cycles_{name}.png")
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        timings[name] = round(time.perf_counter() - t0, 2)
        files.append(scene.render.filepath)
    return {"devices": devices, "files": files, "seconds_per_view": timings, "samples": 128}


@step("render_cycles_presentation_agx")
def render_presentation():
    scene = bpy.context.scene
    scene.view_settings.view_transform = "AgX"
    scene.camera = bpy.data.objects["cam_presentation"]
    scene.render.filepath = str(OUT / "cycles_presentation_agx.png")
    bpy.ops.render.render(write_still=True)
    scene.view_settings.view_transform = "Standard"
    return {"file": scene.render.filepath}


@step("render_eevee_front")
def render_eevee():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.camera = bpy.data.objects["cam_front"]
    scene.render.filepath = str(OUT / "eevee_front.png")
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    secs = round(time.perf_counter() - t0, 2)
    scene.render.engine = "CYCLES"
    return {"file": scene.render.filepath, "render_seconds": secs}


@step("sdf_smooth_union_probe")
def sdf_probe():
    """Two spheres -> Mesh to SDF Grid -> SDF Grid Boolean (union) -> SDF Grid Fillet -> Grid to Mesh."""
    scene = bpy.context.scene
    a = geometry.mesh_object_from_bmesh("sdf_a", geometry.quad_sphere_bmesh(0.35, 8))
    b = geometry.mesh_object_from_bmesh("sdf_b", geometry.quad_sphere_bmesh(0.12, 6))
    a.location = (3.0, 0.0, 0.0)      # out of the render frame; renders are already done anyway
    b.location = (3.15, 0.0, 0.38)    # overlapping "ear" blob
    tree = bpy.data.node_groups.new("sdf_union_probe", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = tree.nodes
    gin, gout = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    info = n.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = b
    info.transform_space = "RELATIVE"
    sdf_a, sdf_b = n.new("GeometryNodeMeshToSDFGrid"), n.new("GeometryNodeMeshToSDFGrid")
    for s in (sdf_a, sdf_b):
        if "Voxel Size" in s.inputs:
            s.inputs["Voxel Size"].default_value = 0.01
    boolean = n.new("GeometryNodeSDFGridBoolean")
    fillet = n.new("GeometryNodeSDFGridFillet")
    to_mesh = n.new("GeometryNodeGridToMesh")
    to_mesh.inputs["Threshold"].default_value = 0.0  # SDF iso-surface; default threshold yields an empty mesh
    links = tree.links
    links.new(gin.outputs[0], sdf_a.inputs[0])
    links.new(info.outputs["Geometry"], sdf_b.inputs[0])
    if hasattr(boolean, "operation"):
        boolean.operation = "UNION"
    # Boolean takes a multi-input grid socket; link both SDFs into the first grid input that accepts them
    grid_in = next(s for s in boolean.inputs if s.type != "GEOMETRY" and s.enabled and s.is_multi_input) \
        if any(s.is_multi_input for s in boolean.inputs) else boolean.inputs[0]
    links.new(sdf_a.outputs[0], grid_in)
    links.new(sdf_b.outputs[0], grid_in)
    links.new(boolean.outputs[0], fillet.inputs[0])
    links.new(fillet.outputs[0], to_mesh.inputs[0])
    links.new(to_mesh.outputs[0], gout.inputs[0])
    mod = a.modifiers.new("sdf_union", "NODES")
    mod.node_group = tree
    bpy.context.view_layer.update()
    ev = a.evaluated_get(bpy.context.evaluated_depsgraph_get())
    verts = len(ev.data.vertices)
    sockets = {node.bl_idname: {"in": [s.name for s in node.inputs], "out": [s.name for s in node.outputs]}
               for node in (sdf_a, boolean, fillet, to_mesh)}
    bpy.data.objects.remove(b)
    bpy.data.objects.remove(a)
    if verts == 0:
        raise RuntimeError(f"SDF chain produced an empty mesh; sockets={sockets}")
    return {"result_vertices": verts, "sockets": sockets}


def world_bboxes() -> dict:
    deps = bpy.context.evaluated_depsgraph_get()
    out = {}
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(deps)
        pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
        tris = sum(len(p.vertices) - 2 for p in ev.data.polygons)
        out[o.name] = {"min": lo, "max": hi, "tris": tris}
    return out


@step("save_blend")
def save_blend():
    path = OUT / "smoke_scene.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return {"file": str(path)}


@step("gltf_roundtrip")
def gltf_roundtrip():
    before = world_bboxes()
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_yup=True, export_apply=True,
                              use_selection=False, export_cameras=False, export_lights=False)
    size_kb = round(GLB.stat().st_size / 1024, 1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(GLB))
    bpy.context.view_layer.update()
    after = world_bboxes()
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    bones = sorted(b.name for b in arms[0].data.bones) if arms else []
    report, max_err = {}, 0.0
    for name, b in before.items():
        a = after.get(name)
        if not a:
            report[name] = "MISSING after import"
            max_err = math.inf
            continue
        err = max(abs(x - y) for x, y in zip(b["min"] + b["max"], a["min"] + a["max"]))
        max_err = max(max_err, err)
        report[name] = {"bbox_max_abs_error": round(err, 6), "tris_before": b["tris"], "tris_after": a["tris"]}
    expected_bones = sorted(n for n, _ in rig.SEMANTIC_BONES)
    ok = max_err < 1e-4 and all(isinstance(v, dict) and v["tris_before"] == v["tris_after"] for v in report.values()) \
        and bones == expected_bones
    if not ok:
        raise AssertionError(f"roundtrip mismatch: max_err={max_err}, bones={bones}, report={report}")
    return {"glb": str(GLB), "glb_kb": size_kb, "objects": report, "bones_after_import": bones,
            "max_bbox_error": max_err, "extra_objects_after_import": sorted(set(after) - set(before))}


def main():
    t0 = time.perf_counter()
    build_scene()
    studio_setup()
    render_cycles()
    render_presentation()
    sdf_probe()
    save_blend()
    # EEVEE goes through the OpenGL driver, which has crashed the process on this machine
    # (NVIDIA 610.88: "Cg compiler ... out of memory"). Run it after everything persistent is saved.
    import os
    if os.environ.get("DOTOPIA_SKIP_EEVEE") != "1":
        render_eevee()
        bpy.ops.wm.open_mainfile(filepath=str(OUT / "smoke_scene.blend"))
    gltf_roundtrip()
    RESULTS["total_seconds"] = round(time.perf_counter() - t0, 2)
    RESULTS["all_ok"] = all(s["ok"] for s in RESULTS["steps"].values())
    (OUT / "smoke_results.json").write_text(json.dumps(RESULTS, indent=2, default=str), encoding="utf-8")
    print("SMOKE_RESULT", "OK" if RESULTS["all_ok"] else "FAIL", json.dumps(
        {k: v["ok"] for k, v in RESULTS["steps"].items()}))


main()
