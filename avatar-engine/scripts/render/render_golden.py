"""Render the Golden Sphere (Phase 1) with either shading variant.

Shading is (re)applied at render time from source/materials/golden_sphere_shading.json + the
reference lighting fit, so refinement iterations only edit the params file.

Usage (after `--`):
  --variant A|B          A = High-Key Studio (Cycles PBR), B = Matcap (emission)
  --out DIR              output folder (created)
  --views front,left,right,back,three_quarter,presentation
  --pose neutral|gaze_ref02   neutral rest pose, or gaze pose matching ref_02 (yaw 6.19 deg)
  --res 768 --samples N
  --turntable N          render N turntable frames (cam_turntable) into DIR/turntable/
  --anim START:END:STEP  render the showcase timeline (front camera) into DIR/anim/
  --palette              render the 10 catalogue colours (front, small) into DIR/palette/
  --video                also encode turntable/anim frames to MP4 (H.264) when possible
  --save-blend           re-save the source .blend with this variant's shading applied

Run: blender -b --factory-startup --python scripts/render/render_golden.py -- --variant A --out previews/...
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "generate"))
from dotopia import shading  # noqa: E402

BLEND = ROOT / "source/bodies/body_sphere_golden.blend"
FIT = json.loads((ROOT / "docs/specifications/data/reference_sphere_analysis.json").read_text(encoding="utf-8"))
CATALOG = json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))
SRC_MESHES = ("body_sphere", "eyes_oval_left", "eyes_oval_right")
RT_MESHES = ("body_sphere_rt", "eyes_oval_left_rt", "eyes_oval_right_rt")


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--variant", choices=["A", "B"], required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--views", default="")
    p.add_argument("--pose", default="neutral", choices=["neutral", "gaze_ref02"])
    p.add_argument("--res", type=int, default=768)
    p.add_argument("--samples", type=int, default=0)
    p.add_argument("--turntable", type=int, default=0)
    p.add_argument("--anim", default="")
    p.add_argument("--palette", action="store_true")
    p.add_argument("--video", action="store_true")
    p.add_argument("--save-blend", action="store_true")
    p.add_argument("--encode-only", action="store_true")
    p.add_argument("--studio", choices=["world", "camera"], default="world",
                   help="world: lights fixed in the world, camera orbits (default). camera: the OBJECT is turned "
                        "in front of the fixed studio + front camera (light rig relative to the view, like a UI preview)")
    return p.parse_args(argv)


def load_params():
    params = json.loads((ROOT / "source/materials/golden_sphere_shading.json").read_text(encoding="utf-8"))
    lp = dict(FIT["lighting_fit"])
    lp.update(params["variant_b"].get("overrides", {}))
    return params, lp


def apply_variant(variant: str, body_hex: str | None = None):
    scene = bpy.context.scene
    params, lp = load_params()
    body_hex = body_hex or params["body_albedo_hex"]
    pa = params["variant_a"]
    if variant == "A":
        body_mat = shading.material_studio("mat_smooth__studio", body_hex, pa["roughness"], pa["specular"],
                                           pa.get("extra", {}))
        eye_mat = shading.material_studio("mat_eye_dark__studio", params["eye_albedo_hex"], pa["eye_roughness"],
                                          pa["eye_specular"])
        shading.setup_world_studio(scene, {**lp, **pa})
        shading.setup_sun(scene, {**lp, **pa}, enabled=True)
        shading.setup_softbox(scene, {**lp, **pa}, True, Vector((0.0, 0.0, 0.75)))
    else:
        matcap = ROOT / "source/materials/matcap_smooth_golden.png"
        shading.make_matcap_image(lp, matcap)
        body_mat = shading.material_matcap("mat_smooth__matcap", body_hex, matcap)
        eye_mat = shading.material_matcap("mat_eye_dark__matcap", params["eye_albedo_hex"], matcap)
        shading.setup_world_flat(scene)
        shading.setup_sun(scene, {**lp, **pa}, enabled=False)
        shading.setup_softbox(scene, {**lp, **pa}, False, Vector((0.0, 0.0, 0.75)))
    for name in (*SRC_MESHES, *RT_MESHES):
        obj = bpy.data.objects[name]
        obj.data.materials.clear()
        obj.data.materials.append(body_mat if name.startswith("body") else eye_mat)
    return params


def configure_render(variant, res, samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"  # GPU unusable on this machine (see CLAUDE.md / Phase 0 task-02)
    if variant == "A":
        scene.cycles.samples = samples or 128
        scene.cycles.use_denoising = True
    else:
        scene.cycles.samples = samples or 16
        scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"


def set_pose(pose: str):
    import golden_sphere as gs  # reuse the exact animation functions of the generator
    arm = bpy.data.objects["rig_dotopia"]
    arm.animation_data.action = None
    gs.reset_pose(arm)
    for name in (*SRC_MESHES[1:], *RT_MESHES[1:]):
        key = bpy.data.objects[name].data.shape_keys
        key.animation_data.action = None
        key.key_blocks["blink"].value = 0.0
    if pose == "gaze_ref02":
        gs.apply_gaze(arm.pose.bones, 6.19, 0.0)
    bpy.context.view_layer.update()


def restore_showcase():
    arm = bpy.data.objects["rig_dotopia"]
    arm.animation_data.action = bpy.data.actions["showcase"]
    for name in (*SRC_MESHES[1:], *RT_MESHES[1:]):
        bpy.data.objects[name].data.shape_keys.animation_data.action = bpy.data.actions[f"showcase_blink__{name}"]


def turn_object_for_view(cam_name):
    """Studio relative to the camera: instead of moving the camera, turn the rig about the body centre so
    that cam_front sees the object exactly as cam_name would (M = R_front @ R_cam^T, pivot = body centre)."""
    from mathutils import Matrix
    arm = bpy.data.objects["rig_dotopia"]
    c = Vector((0.0, 0.0, 0.75))
    r_front = bpy.data.objects["cam_front"].matrix_world.to_3x3()
    r_cam = bpy.data.objects[cam_name].matrix_world.to_3x3()
    rot = (r_front @ r_cam.transposed()).to_4x4()
    arm.matrix_world = Matrix.Translation(c) @ rot @ Matrix.Translation(-c)
    bpy.context.view_layer.update()


def reset_object():
    from mathutils import Matrix
    bpy.data.objects["rig_dotopia"].matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()


def render_still(cam_name, path):
    scene = bpy.context.scene
    scene.camera = bpy.data.objects[cam_name]
    scene.render.filepath = str(path)
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t0, 2)


def encode_video(frames_dir: Path, out_path: Path, fps: int):
    """Encode a PNG sequence to MP4 via Blender's sequencer + FFmpeg. Returns error string or None."""
    try:
        frames = sorted(frames_dir.glob("*.png"))
        if not frames:
            return "no frames"
        scene = bpy.data.scenes.new("encode")
        se = scene.sequence_editor_create()
        coll = se.strips if hasattr(se, "strips") else se.sequences  # 'strips' since 4.4 (empty = falsy!)
        strip = coll.new_image(name="seq", filepath=str(frames[0]), channel=1, frame_start=1)
        for f in frames[1:]:
            strip.elements.append(f.name)
        scene.frame_start, scene.frame_end = 1, len(frames)
        scene.render.fps = fps
        w, h = bpy.data.images.load(str(frames[0])).size
        scene.render.resolution_x, scene.render.resolution_y = w, h
        scene.render.resolution_percentage = 100
        im = scene.render.image_settings
        if hasattr(im, "media_type"):
            im.media_type = "VIDEO"
        im.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(animation=True, scene=scene.name)
        bpy.data.scenes.remove(scene)
        return None
    except Exception as exc:  # documented, not fatal
        return f"{type(exc).__name__}: {exc}"


def main():
    a = args()
    out = (ROOT / a.out) if not os.path.isabs(a.out) else Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.encode_only:  # encode already-rendered frames in DIR/turntable and DIR/anim, no rendering
        step = int(a.anim.split(":")[2]) if a.anim else 2
        tg = "" if a.studio == "world" else "_camstudio"
        log = {"turntable": encode_video(out / f"turntable{tg}", out / f"{a.variant}_turntable{tg}.mp4", 12)}
        if a.studio == "world":
            log["anim"] = encode_video(out / "anim", out / f"{a.variant}_showcase.mp4", max(1, round(30 / step)))
        print("ENCODE_DONE", json.dumps(log))
        return
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    scene = bpy.context.scene
    params = apply_variant(a.variant)
    configure_render(a.variant, a.res, a.samples)
    log = {"variant": a.variant, "pose": a.pose, "res": a.res, "samples": scene.cycles.samples,
           "params_iteration": params.get("iteration"), "timings": {}}
    set_pose(a.pose)
    log["studio"] = a.studio
    tag = "" if a.studio == "world" else "_camstudio"
    for v in [x for x in a.views.split(",") if x]:
        cam = "cam_presentation" if v == "presentation" else f"cam_{v}"
        name = out / f"{a.variant}_{v}{'' if a.pose == 'neutral' else '_' + a.pose}{tag}.png"
        if a.studio == "camera" and v != "presentation":
            turn_object_for_view(cam)
            log["timings"][v] = render_still("cam_front", name)
            reset_object()
        else:
            log["timings"][v] = render_still(cam, name)
    if a.palette:
        pal = out / "palette"
        pal.mkdir(exist_ok=True)
        scene.render.resolution_x = scene.render.resolution_y = 256
        for c in CATALOG["colors"]:
            apply_variant(a.variant, body_hex=c["srgb"])
            log["timings"][c["id"]] = render_still("cam_front", pal / f"{a.variant}_{c['id']}.png")
        apply_variant(a.variant)
        scene.render.resolution_x = scene.render.resolution_y = a.res
    if a.turntable:
        tt = out / ("turntable" + tag)
        tt.mkdir(exist_ok=True)
        pivot = bpy.data.objects["turntable_pivot"]
        arm = bpy.data.objects["rig_dotopia"]
        t0 = time.perf_counter()
        for i in range(a.turntable):
            ang = 2 * math.pi * i / a.turntable
            if a.studio == "camera":  # object spins about the vertical axis through its centre (x = y = 0)
                arm.rotation_euler = (0, 0, -ang)
            else:
                pivot.rotation_euler = (0, 0, ang)
            render_still("cam_turntable", tt / f"{a.variant}_tt_{i:03d}.png")
        pivot.rotation_euler = (0, 0, 0)
        arm.rotation_euler = (0, 0, 0)
        log["timings"]["turntable_total"] = round(time.perf_counter() - t0, 1)
        if a.video:
            log["turntable_video_error"] = encode_video(tt, out / f"{a.variant}_turntable{tag}.mp4", 12)
    if a.anim:
        start, end, step = (int(x) for x in a.anim.split(":"))
        an = out / "anim"
        an.mkdir(exist_ok=True)
        restore_showcase()
        t0 = time.perf_counter()
        for f in range(start, end + 1, step):
            scene.frame_set(f)
            render_still("cam_front", an / f"{a.variant}_showcase_{f:04d}.png")
        log["timings"]["anim_total"] = round(time.perf_counter() - t0, 1)
        if a.video:
            log["anim_video_error"] = encode_video(an, out / f"{a.variant}_showcase.mp4", max(1, round(30 / step)))
        set_pose("neutral")
    if a.save_blend:
        restore_showcase()
        scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    (out / f"render_log_{a.variant}_{a.pose}.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print("RENDER_DONE", json.dumps(log))


main()
