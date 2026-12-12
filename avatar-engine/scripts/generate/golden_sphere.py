"""Golden Model Sphere generator (Phase 1).

Builds, deterministically:
  - source collection : body_sphere (quad-sphere, 24 cuts, SubD 2 at render) + eyes_oval_{left,right}
                        (64 segments x 6 rings, low relief, single-sided, 'blink' morph target)
  - runtime collection: body_sphere_rt (quad-sphere 14 cuts = 2700 tris, no modifiers)
                        + eyes_oval_{left,right}_rt (32 x 2 = 96 tris each, 'blink' morph target)
  - universal semantic rig with separate gaze (eyes_gaze) and blink (eye_left/right) pivots
  - materials for BOTH shading variants (A studio Principled, B matcap emission) + matcap texture
  - cameras (orthographic comparison views + perspective presentation), studio sun, worlds
  - actions: idle (loop 4 s), blink (9 frames), gaze (demo), showcase (12 s, used for video)
  - attachment profile JSON

Output: source/bodies/body_sphere_golden.blend, source/bodies/body_sphere.attachment.json,
        source/materials/matcap_smooth_golden.png

Run: blender -b --factory-startup --python scripts/generate/golden_sphere.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import geometry, rig, shading  # noqa: E402

FIT = json.loads((ROOT / "docs/specifications/data/reference_sphere_analysis.json").read_text(encoding="utf-8"))
PARAMS = json.loads((ROOT / "source/materials/golden_sphere_shading.json").read_text(encoding="utf-8"))
BLEND = ROOT / "source/bodies/body_sphere_golden.blend"
PROFILE = ROOT / "source/bodies/body_sphere.attachment.json"
MATCAP = ROOT / "source/materials/matcap_smooth_golden.png"

# ---- measured specification (reference-analysis + reference_sphere_analysis.json) -------------
R = 0.5            # body radius (diameter 1.0)
H = 0.75           # body centre height above the entity origin (root)
S = FIT["summary"]
EYE_W = S["eye_w_R_mean"] * R            # projected full width
EYE_H = S["eye_h_R_mean"] * R            # projected full height
EYE_X = S["eye_separation_R_mean"] / 2 * R  # projected |x| of each eye centre
EYE_Z = S["eye_y_R_mean_up"] * R          # projected height above body centre
EYE_LIFT = 0.0012                         # low relief: 0.24 % of R
GAZE_ROLL_PER_YAW = 2.8                   # measured coupling (iter-02: 2.4 -> 2.8): eye tilt (deg) per gaze yaw (deg)
FPS = 30


def lighting_params():
    p = dict(FIT["lighting_fit"])
    p.update(PARAMS["variant_b"].get("overrides", {}))
    return p


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def move_to(obj, col):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    col.objects.link(obj)


def build_meshes():
    src, rt = collection("source"), collection("runtime")
    body = geometry.mesh_object_from_bmesh("body_sphere", geometry.quad_sphere_bmesh(R, cuts=24))
    sub = body.modifiers.new("subdiv_render", "SUBSURF")
    sub.levels, sub.render_levels = 1, 2
    body_rt = geometry.mesh_object_from_bmesh("body_sphere_rt", geometry.quad_sphere_bmesh(R, cuts=14))
    eyes, eyes_rt, centres = {}, {}, {}
    for side, sign in (("left", 1.0), ("right", -1.0)):  # character's left = +X
        e, c = geometry.conformed_oval_patch(f"eyes_oval_{side}", R, (sign * EYE_X, EYE_Z), EYE_W, EYE_H,
                                             EYE_LIFT, segments=64, rings=6)
        e_rt, _ = geometry.conformed_oval_patch(f"eyes_oval_{side}_rt", R, (sign * EYE_X, EYE_Z), EYE_W, EYE_H,
                                                EYE_LIFT, segments=32, rings=2)
        eyes[side], eyes_rt[side], centres[side] = e, e_rt, c
    for o in [body, *eyes.values()]:
        move_to(o, src)
    for o in [body_rt, *eyes_rt.values()]:
        move_to(o, rt)
    for o in [body, body_rt, *eyes.values(), *eyes_rt.values()]:
        o.location.z = H
    rt.hide_render = True
    return body, body_rt, eyes, eyes_rt, centres


def build_rig(centres):
    anchors, frames = {}, {}
    for side in ("left", "right"):
        c = centres[side]
        t_u, t_v, n = geometry.surface_frame(c)
        anchors[f"eye_{side}"] = c
        frames[f"eye_{side}"] = (t_v, n)
    front_eye_level = Vector((0.0, -math.sqrt(R * R - EYE_Z * EYE_Z), EYE_Z))
    anchors.update({
        "glasses_anchor": front_eye_level,
        "head_anchor": Vector((0, 0, R)),
        "left_anchor": Vector((R, 0, 0)),
        "right_anchor": Vector((-R, 0, 0)),
        "bottom_anchor": Vector((0, 0, -R)),
    })
    t_u, t_v, n = geometry.surface_frame(front_eye_level)
    frames["glasses_anchor"] = (t_v, n)
    arm = rig.build_semantic_rig("rig_dotopia", H, anchors, frames)
    return arm, anchors


def attach(arm, body, body_rt, eyes, eyes_rt):
    for o in (body, body_rt):
        rig.parent_to_bone(o, arm, "body")
    for side in ("left", "right"):
        rig.parent_to_bone(eyes[side], arm, f"eye_{side}")
        rig.parent_to_bone(eyes_rt[side], arm, f"eye_{side}")


def build_materials(body, body_rt, eyes, eyes_rt):
    pa = PARAMS["variant_a"]
    lp = lighting_params()
    shading.make_matcap_image(lp, MATCAP)
    mats = {
        "A_body": shading.material_studio("mat_smooth__studio", PARAMS["body_albedo_hex"], pa["roughness"], pa["specular"]),
        "A_eye": shading.material_studio("mat_eye_dark__studio", PARAMS["eye_albedo_hex"], pa["eye_roughness"], pa["eye_specular"]),
        "B_body": shading.material_matcap("mat_smooth__matcap", PARAMS["body_albedo_hex"], MATCAP),
        "B_eye": shading.material_matcap("mat_eye_dark__matcap", PARAMS["eye_albedo_hex"], MATCAP),
    }
    for m in mats.values():
        m.use_fake_user = True
    for o in (body, body_rt):
        o.data.materials.append(mats["A_body"])
    for o in [*eyes.values(), *eyes_rt.values()]:
        o.data.materials.append(mats["A_eye"])
    return mats


def build_cameras():
    scene = bpy.context.scene
    centre = Vector((0, 0, H))
    views = {  # name: (azimuth deg [+ = character's left], elevation deg)
        "front": (0, 0), "left": (90, 0), "right": (-90, 0), "back": (180, 0), "three_quarter": (35, 12),
    }
    for name, (az, el) in views.items():
        cd = bpy.data.cameras.new(f"cam_{name}")
        cd.type = "ORTHO"
        cd.ortho_scale = 1.4
        cam = bpy.data.objects.new(f"cam_{name}", cd)
        scene.collection.objects.link(cam)
        cam.location = centre + geometry.surface_direction(az, el) * 6.0
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("cam_presentation")
    cd.lens = 85
    cam = bpy.data.objects.new("cam_presentation", cd)
    scene.collection.objects.link(cam)
    cam.location = centre + geometry.surface_direction(28, 10) * 4.4
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    # turntable rig: camera parented to an empty that spins around the body
    pivot = bpy.data.objects.new("turntable_pivot", None)
    scene.collection.objects.link(pivot)
    pivot.location = centre
    cd = bpy.data.cameras.new("cam_turntable")
    cd.type = "ORTHO"
    cd.ortho_scale = 1.4
    cam = bpy.data.objects.new("cam_turntable", cd)
    scene.collection.objects.link(cam)
    cam.parent = pivot
    cam.location = geometry.surface_direction(0, 8) * 6.0
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = bpy.data.objects["cam_front"]


# ------------------------------------------------------------------------------------- animation

def idle_pose(t):
    """Delicate float: 4 s period, hover 1.2 % of the diameter, roll 1.2 deg, pitch 0.6 deg."""
    w = 2 * math.pi * t / 4.0
    return {
        "hover_z": 0.012 * math.sin(w),
        "roll_deg": 1.2 * math.sin(w + math.pi / 3),
        "pitch_deg": 0.6 * math.sin(w + math.pi * 0.9),
    }


def apply_idle(pb, t):
    p = idle_pose(t)
    pb["hover"].location = (0.0, p["hover_z"], 0.0)  # hover bone local Y = world up
    # body_motion local axes: X = world X, Y = world up, Z = world -Y (front axis)
    pb["body_motion"].rotation_mode = "XYZ"
    pb["body_motion"].rotation_euler = (math.radians(p["pitch_deg"]), 0.0, math.radians(p["roll_deg"]))


def apply_gaze(pb, yaw_deg, pitch_deg):
    """Gaze pivot at the body centre: yaw about world up, pitch about world X. Eyes slide on the sphere.
    Eye tilt couples to yaw (measured on the reference): roll about each eye's normal."""
    g = pb["eyes_gaze"]
    g.rotation_mode = "XYZ"
    # eyes_gaze local: X = world X, Y = world up, Z = world -Y; yaw = rotation about local Y
    g.rotation_euler = (math.radians(-pitch_deg), math.radians(yaw_deg), 0.0)
    roll = -GAZE_ROLL_PER_YAW * yaw_deg  # yaw>0 (toward viewer's right) -> top leans right (clockwise)
    for side in ("left", "right"):
        e = pb[f"eye_{side}"]
        e.rotation_mode = "QUATERNION"
        # blink pivot frame: local Y = up-tangent, local Z = surface normal -> roll about local Z
        e.rotation_quaternion = Quaternion((0.0, 0.0, 1.0), math.radians(roll))


def key_pose(arm, frame, bones, data_paths=("location", "rotation_euler", "rotation_quaternion")):
    for b in bones:
        pb = arm.pose.bones[b]
        for dp in data_paths:
            if dp == "rotation_euler" and pb.rotation_mode != "XYZ":
                continue
            if dp == "rotation_quaternion" and pb.rotation_mode != "QUATERNION":
                continue
            pb.keyframe_insert(dp, frame=frame)


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    for side in ("left", "right"):
        arm.pose.bones[f"eye_{side}"].rotation_mode = "QUATERNION"


def action_fcurves(act):
    """F-curves of a (Blender 5 layered/slotted) action."""
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def new_arm_action(arm, name):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data_create()
    arm.animation_data.action = act
    return act


GAZE_KEYS = [  # (frame, yaw deg, pitch deg) - demo; amplitude kept within the reference range
    (1, 0, 0), (20, 0, 0), (32, 7, 2), (60, 7, 2), (74, -7, 1), (102, -7, 1), (114, 0, 5), (134, 0, 5), (148, 0, 0), (160, 0, 0),
]
BLINK_SHAPE = [(0, 0.0), (3, 1.0), (4, 1.0), (9, 0.0)]  # close fast (100 ms), open slower (170 ms)
SHOWCASE_LEN = 360  # 12 s = 3 idle cycles
SHOWCASE_BLINKS = [40, 140, 152, 250, 330]
SHOWCASE_GAZE = [(1, 0, 0), (70, 0, 0), (84, 7, 2), (125, 7, 2), (139, -7, 1), (190, -7, 1), (204, 0, 5),
                 (232, 0, 5), (246, 0, 0), (360, 0, 0)]


def build_animations(arm, eyes, eyes_rt):
    scene = bpy.context.scene
    scene.render.fps = FPS
    pb = arm.pose.bones
    # idle (loop, frames 1..121 where 121 == 1)
    reset_pose(arm)
    new_arm_action(arm, "idle")
    for f in range(1, 122, 2):
        apply_idle(pb, (f - 1) / FPS)
        key_pose(arm, f, ["hover", "body_motion"])
    # gaze demo
    reset_pose(arm)
    new_arm_action(arm, "gaze")
    for f, yaw, pitch in GAZE_KEYS:
        apply_gaze(pb, yaw, pitch)
        key_pose(arm, f, ["eyes_gaze", "eye_left", "eye_right"])
    # showcase: idle + gaze combined, per-frame idle samples
    reset_pose(arm)
    new_arm_action(arm, "showcase")
    for f in range(1, SHOWCASE_LEN + 1, 2):
        apply_idle(pb, (f - 1) / FPS)
        key_pose(arm, f, ["hover", "body_motion"])
    for f, yaw, pitch in SHOWCASE_GAZE:
        apply_gaze(pb, yaw, pitch)
        key_pose(arm, f, ["eyes_gaze", "eye_left", "eye_right"])
    # shape-key actions per eye mesh: 'blink' clip and 'showcase_blink'
    for obj in [*eyes.values(), *eyes_rt.values()]:
        key = obj.data.shape_keys
        kb = key.key_blocks["blink"]
        key.animation_data_create()
        act = bpy.data.actions.new(f"blink__{obj.name}")
        act.use_fake_user = True
        key.animation_data.action = act
        for f, v in BLINK_SHAPE:
            kb.value = v
            kb.keyframe_insert("value", frame=1 + f)
        act2 = bpy.data.actions.new(f"showcase_blink__{obj.name}")
        act2.use_fake_user = True
        key.animation_data.action = act2
        kb.value = 0.0
        kb.keyframe_insert("value", frame=1)
        for start in SHOWCASE_BLINKS:
            for f, v in BLINK_SHAPE:
                kb.value = v
                kb.keyframe_insert("value", frame=start + f)
        kb.keyframe_insert("value", frame=SHOWCASE_LEN)
    for act in bpy.data.actions:
        for fc in action_fcurves(act):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
            if act.name == "idle":  # cyclic: auto handles see across the loop seam (no ease at frame 1/121)
                fc.modifiers.new("CYCLES")
            fc.update()
    # default assignment: showcase timeline
    arm.animation_data.action = bpy.data.actions["showcase"]
    for obj in [*eyes.values(), *eyes_rt.values()]:
        obj.data.shape_keys.animation_data.action = bpy.data.actions[f"showcase_blink__{obj.name}"]
    scene.frame_start, scene.frame_end = 1, SHOWCASE_LEN


def to_gltf(v: Vector):
    """Blender (Z up, front -Y) -> glTF (Y up, front +Z)."""
    return [round(v.x, 6), round(v.z, 6), round(-v.y, 6)]


def write_attachment_profile(arm, anchors):
    bones = arm.data.bones
    centre = Vector((0, 0, H))
    out = {
        "body": "body_sphere",
        "profile_version": "0.1.0-experimental",
        "space": "relative to bone 'body' (body centre); glTF axes: Y up, +Z front; 1 unit = 1 block",
        "body_center_height": H,
        "anchors": {},
        "gaze": {"pivot": "eyes_gaze", "yaw_limit_deg": 12, "pitch_limit_deg": 8,
                 "eye_roll_per_yaw_deg": GAZE_ROLL_PER_YAW, "note": "roll about each eye normal, sign: yaw>0 -> clockwise as seen from the front"},
        "blink": {"pivot": ["eye_left", "eye_right"], "morph_target": "blink", "closed_scale": 0.07,
                  "fallback_rigid": "scale local Y of the blink pivot (eyes partially sink, see ADR-0003)"},
        "eyes": {"style": "eyes_oval", "projected_size_R": [S["eye_w_R_mean"], S["eye_h_R_mean"]],
                 "separation_R": S["eye_separation_R_mean"], "height_R": S["eye_y_R_mean_up"], "lift": EYE_LIFT},
        "overrides": {}, "forbidden": [],
    }
    for name in ("eye_left", "eye_right", "glasses_anchor", "head_anchor", "left_anchor", "right_anchor", "bottom_anchor"):
        b = bones[name]
        head = b.head_local - centre
        # bone frame in armature space (Bone.y_axis/z_axis are parent-relative: do not use them here)
        y_axis = b.matrix_local.col[1].to_3d().normalized()
        z_axis = b.matrix_local.col[2].to_3d().normalized()
        out["anchors"][name] = {"position": to_gltf(head), "up": to_gltf(y_axis),
                                "surface_normal": to_gltf(head.normalized()),  # radial = exact normal of the sphere
                                "bone_z": to_gltf(z_axis), "rotation_deg": [0, 0, 0], "scale": [1, 1, 1]}
    PROFILE.write_text(json.dumps(out, indent=2), encoding="utf-8")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    body, body_rt, eyes, eyes_rt, centres = build_meshes()
    arm, anchors = build_rig(centres)
    attach(arm, body, body_rt, eyes, eyes_rt)
    build_materials(body, body_rt, eyes, eyes_rt)
    build_cameras()
    lp = lighting_params()
    shading.setup_world_flat(scene)
    shading.setup_world_studio(scene, {**lp, **PARAMS["variant_a"]})
    shading.setup_sun(scene, {**lp, **PARAMS["variant_a"]}, enabled=True)
    shading.setup_softbox(scene, {**lp, **PARAMS["variant_a"]}, True, Vector((0.0, 0.0, H)))
    build_animations(arm, eyes, eyes_rt)
    write_attachment_profile(arm, anchors)
    scene.frame_set(1)
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups: the script is the source of truth
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    deps = bpy.context.evaluated_depsgraph_get()
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.evaluated_get(deps).data.polygons)
            for o in scene.objects if o.type == "MESH"}
    print("GOLDEN_BUILT", json.dumps({"blend": str(BLEND), "tris": tris, "actions": sorted(a.name for a in bpy.data.actions)}))


if __name__ == "__main__":
    main()
