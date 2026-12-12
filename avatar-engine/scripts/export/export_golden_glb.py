"""EXPERIMENTAL GLB export of the Golden Sphere runtime model (Phase 1).

EXPERIMENTAL: the renderer contract with the mod developer is not approved (ADR-0004,
docs/architecture/renderer-integration-contract.md). This file proves the pipeline only; it is
NOT a validated Minecraft asset.

Exports: rig_dotopia (14 bones as nodes) + body_sphere_rt + eyes_oval_{left,right}_rt
(with the 'blink' morph target), material of Variant A (studio PBR: baseColor/roughness),
animations named by NLA track and merged across objects:
  idle (4 s loop) | gaze (demo) | blink (9 frames, both eyes) | showcase (12 s: idle+gaze+blinks)
Times start at 0 (slide to zero). glTF axes: Y up, front +Z (exporter's +Y up conversion).

The source .blend is opened but never saved.
Run: blender -b --factory-startup --python scripts/export/export_golden_glb.py [-- --out path.glb]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
BLEND = ROOT / "source/bodies/body_sphere_golden.blend"
DEFAULT_OUT = ROOT / "exports/experimental/body_sphere_golden.experimental.glb"
RT_MESHES = ("body_sphere_rt", "eyes_oval_left_rt", "eyes_oval_right_rt")
ARM_TRACKS = ("idle", "gaze", "showcase")


def prepare():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    arm = bpy.data.objects["rig_dotopia"]
    for pb in arm.pose.bones:  # rest pose for the static node transforms
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    ad = arm.animation_data
    for name in ARM_TRACKS:
        tr = ad.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, int(bpy.data.actions[name].frame_range[0]), bpy.data.actions[name])
    ad.action = None
    for mname in RT_MESHES[1:]:
        obj = bpy.data.objects[mname]
        key = obj.data.shape_keys
        kad = key.animation_data
        for track, act in (("blink", f"blink__{mname}"), ("showcase", f"showcase_blink__{mname}")):
            tr = kad.nla_tracks.new()
            tr.name = track
            a = bpy.data.actions[act]
            tr.strips.new(track, int(a.frame_range[0]), a)
        kad.action = None
        key.key_blocks["blink"].value = 0.0
    # runtime materials = Variant A studio PBR; body single-sided
    for mname in RT_MESHES:
        obj = bpy.data.objects[mname]
        mat = bpy.data.materials["mat_smooth__studio" if mname.startswith("body") else "mat_eye_dark__studio"]
        mat.use_backface_culling = True
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    arm["dotopia_status"] = "EXPERIMENTAL - renderer contract not approved (ADR-0004); not a validated Minecraft asset"
    arm["dotopia_body"] = "body_sphere"
    arm["dotopia_axes"] = "Y up, front +Z, 1 unit = 1 block, origin = entity origin (ground)"
    bpy.context.scene.frame_set(1)
    bpy.ops.object.select_all(action="DESELECT")
    for n in ("rig_dotopia", *RT_MESHES):
        bpy.data.objects[n].select_set(True)
    bpy.context.view_layer.objects.active = arm


def export(out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    res = bpy.ops.export_scene.gltf(
        filepath=str(out), export_format="GLB", use_selection=True, export_yup=True,
        export_apply=False, export_cameras=False, export_lights=False, export_extras=True,
        export_animations=True, export_animation_mode="NLA_TRACKS", export_merge_animation="NLA_TRACK",
        export_anim_slide_to_zero=True, export_force_sampling=True, export_frame_step=1,
        export_morph=True, export_morph_normal=True, export_morph_animation=True,
        export_skins=True, export_rest_position_armature=True,
        export_optimize_animation_size=True, export_def_bones=False,
    )
    return res


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = Path(argv[argv.index("--out") + 1]).resolve() if "--out" in argv else DEFAULT_OUT
    prepare()
    res = export(out)
    print("GLB_EXPORTED", json.dumps({"path": str(out), "result": list(res), "bytes": out.stat().st_size}))


if __name__ == "__main__":
    main()
