"""EXPERIMENTAL modular GLB exports (Phase 2 · T02; generic successor of export_pixie_glb.py).
Renderer contract NOT approved (ADR-0004); Blender export/reimport does NOT establish Minecraft compatibility.

Every export carries the semantic rig (14 bones as nodes) so components keep their parent bone:
  body_<shape>.experimental.glb                 runtime body (+ secondary-motion morphs)   clips idle, showcase
  face_oval_relaxed__<shape>.experimental.glb   eyes_oval_*_rt (blink, hide) + expr_relaxed_closed_*_rt
                                                (relax_mid, relax_line, relax_vanish)
                                                clips gaze, blink, relax_in, relax_out, showcase
  acc_headphones__<shape>.experimental.glb      frame + cushions, fitted to that body
  <composition>.experimental.glb                full validation compositions (no fur shells)
  preset_pixie_shells.experimental.glb          + 6 OPTIONAL experimental fur shells (not the default)
Materials: PBR stand-ins (baseColor, roughness, sheen). The runtime look is a shader contract (matcap
split: diffuse matcap x albedo x detail + neutral highlight matcap x spec_level), carried as material
extras (dotopia_runtime_*) and documented in docs/architecture/runtime-integration-handoff.md.
The composite .blend files are opened, never saved.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import fuzzy, matvariant, shading  # noqa: E402
from dotopia import outputs  # noqa: E402  T02 output isolation

OUT = outputs.EXPORTS   # T03; the T02 set in exports/experimental/phase-02 is kept as delivered
CLIPS = ("idle", "gaze", "blink", "relax_in", "relax_out", "showcase")
FACE = ["eyes_oval_left_rt", "eyes_oval_right_rt", "expr_relaxed_closed_left_rt", "expr_relaxed_closed_right_rt"]
HP = ["acc_headphones_frame__{k}_rt", "acc_headphones_cushion_left__{k}_rt", "acc_headphones_cushion_right__{k}_rt"]
FULL = lambda k: [f"body_{k}_rt", *FACE, *[h.format(k=k) for h in HP]]  # noqa: E731
EXPORTS = {
    "body_bunny": ("preset_pixie", ["body_bunny_rt"]),
    "body_sphere": ("avatar_sphere_white_smooth", ["body_sphere_rt"]),
    "face_oval_relaxed__bunny": ("preset_pixie", FACE),
    "face_oval_relaxed__sphere": ("avatar_sphere_white_smooth", FACE),
    "acc_headphones__bunny": ("preset_pixie", [h.format(k="bunny") for h in HP]),
    "acc_headphones__sphere": ("test_sphere_pink_fuzzy_hp", [h.format(k="sphere") for h in HP]),
    "preset_pixie": ("preset_pixie", FULL("bunny")),
    "avatar_bunny_purple_smooth_hp": ("avatar_bunny_purple_smooth_hp", FULL("bunny")),
    "avatar_sphere_coral_smooth": ("avatar_sphere_coral_smooth", ["body_sphere_rt", *FACE]),
    "preset_pixie_shells": ("preset_pixie", [*FULL("bunny"), *[f"body_bunny_rt_shell{i:02d}" for i in range(1, 7)]]),
}
# Phase 3 · T01 — Batch I bodies (same export rules; no body-specific logic)
for _k, _hp, _rx in (("capsule", "avatar_capsule_teal_smooth_hp", "avatar_capsule_magenta_fuzzy_relaxed"),
                     ("rounded_triangle", "avatar_triangle_coral_smooth_hp", "avatar_triangle_blue_fuzzy_relaxed"),
                     ("flower", "avatar_flower_purple_smooth_hp", "avatar_flower_pink_fuzzy_relaxed"),
                     # Phase 3 · T03 — Batch II
                     ("frog", "avatar_frog_lime_smooth_hp", "avatar_frog_yellow_fuzzy_relaxed"),
                     ("heart", "avatar_heart_pink_smooth_hp", "avatar_heart_coral_fuzzy_relaxed"),
                     ("butterfly", "avatar_butterfly_blue_smooth_hp", "avatar_butterfly_cyan_fuzzy_relaxed"),
                     # Phase 3 · T04 — Batch III
                     ("rosette", "avatar_rosette_teal_smooth_hp", "avatar_rosette_purple_fuzzy_relaxed"),
                     ("rounded_polygon", "avatar_polygon_yellow_smooth_hp", "avatar_polygon_lime_fuzzy_relaxed"),
                     ("rounded_diamond", "avatar_diamond_magenta_smooth_hp", "avatar_diamond_cyan_fuzzy_relaxed")):
    EXPORTS[f"body_{_k}"] = (_hp, [f"body_{_k}_rt"])
    EXPORTS[f"face_oval_relaxed__{_k}"] = (_hp, FACE)
    EXPORTS[f"acc_headphones__{_k}"] = (_hp, [h.format(k=_k) for h in HP])
    EXPORTS[_hp] = (_hp, FULL(_k))
    EXPORTS[_rx] = (_rx, [f"body_{_k}_rt", *FACE])

# Phase 4 · T01 — modular eye styles: per (style, body) the face export (eyes + matched relaxed stroke) and the full
# validation composition (body + face). Same export rules for every style (no style-specific logic).
STYLE_EXPORTS = {}
for _st in ("eyes_round", "eyes_dot", "eyes_vertical_pupil", "eyes_winged", "eyes_starry", "eyes_ringed", "eyes_half_lidded"):   # T02: 7 styles
    _face = [f"{_st}_left_rt", f"{_st}_right_rt", "expr_relaxed_closed_left_rt", "expr_relaxed_closed_right_rt"]
    for _short, _k in (("sphere", "sphere"), ("bunny", "bunny"), ("capsule", "capsule"), ("triangle", "rounded_triangle"),
                       ("flower", "flower"), ("frog", "frog"), ("heart", "heart"), ("butterfly", "butterfly"),
                       ("rosette", "rosette"), ("polygon", "rounded_polygon"), ("diamond", "rounded_diamond")):
        STYLE_EXPORTS[_st, _k] = (_short, _face)


def style_exports():
    """resolved after the compositions exist: composition name per (style, body) from compositions.json."""
    comps = json.loads((outputs.PREVIEWS / "compositions.json").read_text(encoding="utf-8"))["_combos"]
    out = {}
    for (st, k), (short, face) in STYLE_EXPORTS.items():
        name = next(n for n, c in comps.items() if c.get("eyes") == st and c["body"] == f"body_{k}" and n.startswith(st))
        out[f"face_{st[5:]}_relaxed__{k}"] = (name, face)
        out[name] = (name, [f"body_{k}_rt", *face])
    return out


def v1_exports():
    """V1 release sprint (2026-12-12): per-body Crown / Bow Tie GLBs (same canonical design, fitted transform baked) +
    the representative modular test compositions (v1_mix__*). Bodies, Oval / Dot faces and headphones are NOT
    re-exported: the release reuses the sealed Phase 3 · T04 / Phase 4 · T01 GLBs byte for byte."""
    comps = json.loads((outputs.PREVIEWS / "compositions.json").read_text(encoding="utf-8"))["_combos"]
    short = {"rounded_triangle": "triangle", "rounded_polygon": "polygon", "rounded_diamond": "diamond"}
    out = {}
    for k in ("sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly", "rosette",
              "rounded_polygon", "rounded_diamond"):
        sk = short.get(k, k)
        out[f"acc_crown__{k}"] = (f"v1_crown__{sk}", [f"acc_crown__{k}_rt"])
        out[f"acc_bow_tie__{k}"] = (f"v1_bow_tie__{sk}", [f"acc_bow_tie__{k}_rt"])
    for name, c in comps.items():
        if not name.startswith("v1_mix__"):
            continue
        k = c["body"][5:]
        st = c.get("eyes", "eyes_oval")
        face = [f"{st}_left_rt", f"{st}_right_rt", "expr_relaxed_closed_left_rt", "expr_relaxed_closed_right_rt"]
        acc = c.get("accessory")
        accs = ([h.format(k=k) for h in HP] if acc == "acc_headphones" else [f"{acc}__{k}_rt"] if acc else [])
        out[name] = (name, [f"body_{k}_rt", *face, *accs])
    return out


def export_material(obj, comp, slot=None):
    src = obj["mat_A"] if slot is None else matvariant.names(obj, "A")[slot]
    if src.startswith("mat_fuzzy"):
        alb = fuzzy.albedo(_hex(comp["color"]))
        name = f"mat_fuzzy__{comp['color']}__export"
        m = bpy.data.materials.get(name) or shading.material_studio(name, "#FFFFFF", 1.0, fuzzy.PARAMS["specular"],
                                                                     {"Sheen Weight": fuzzy.PARAMS["sheen_weight"],
                                                                      "Sheen Roughness": fuzzy.PARAMS["sheen_roughness"]})
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*alb.tolist(), 1.0)
    else:
        m = bpy.data.materials[src]
    m.use_backface_culling = True
    rt = bpy.data.materials.get(obj.get("mat_B", "") if slot is None else matvariant.names(obj, "B")[slot])
    if rt is not None:  # runtime shader contract travels as glTF material extras
        m["dotopia_runtime_material"] = rt.name
        m["dotopia_runtime_shader"] = rt.get("shader_model", "matcap")
        if "spec_level" in rt:
            m["dotopia_runtime_spec_level"] = float(rt["spec_level"])
        imgs = sorted({nd.image.filepath for nd in rt.node_tree.nodes if nd.bl_idname == "ShaderNodeTexImage" and nd.image})
        m["dotopia_runtime_textures"] = [Path(bpy.path.abspath(i)).name for i in imgs]
    return m


def _hex(color_id):
    cat = json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))
    return next(c["srgb"] for c in cat["colors"] if c["id"] == color_id)


def prepare(blend, objects, export_name):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "source/composites" / f"{blend}.blend"))
    comp = json.loads(bpy.context.scene["composition"])
    arm = bpy.data.objects["rig_dotopia"]
    for pb in arm.pose.bones:
        pb.location, pb.rotation_quaternion, pb.rotation_euler, pb.scale = (0, 0, 0), (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    ad = arm.animation_data
    has_face = any(o.startswith(("eyes_", "expr_")) for o in objects)
    has_body = any(o.startswith("body_") for o in objects)
    arm_clips = [c for c in ("idle", "gaze", "showcase") if (c != "gaze" or has_face) and (has_face or has_body)]
    for name in arm_clips:
        tr = ad.nla_tracks.new()
        tr.name = name
        a = bpy.data.actions[name]
        tr.strips.new(name, int(a.frame_range[0]), a)
    ad.action = None
    state = comp["expr_state"][comp["default_expression"]]
    for oname in objects:
        obj = bpy.data.objects[oname]
        obj.hide_set(False)
        obj.hide_viewport = False
        for c in obj.users_collection:
            c.hide_viewport = False
        if "mat_layers_A" in obj:   # T01 two-tone eyes: one glTF material per slot (sclera, pupil) = 2 primitives
            mats = [export_material(obj, comp, i) for i in range(len(matvariant.names(obj, "A")))]
        else:
            mats = [export_material(obj, comp) if "mat_A" in obj else obj.data.materials[0]]
        matvariant.set_slots(obj, mats)
        key = obj.data.shape_keys
        if key is None:
            continue
        kad = key.animation_data
        if kad:
            for clip in CLIPS:
                a = bpy.data.actions.get(f"{clip}__{oname}")
                if a:
                    tr = kad.nla_tracks.new()
                    tr.name = clip
                    tr.strips.new(clip, int(a.frame_range[0]), a)
            kad.action = None
        for kb in key.key_blocks[1:]:
            kb.value = state.get(kb.name, 0.0)
    arm["dotopia_status"] = "EXPERIMENTAL - renderer contract not approved (ADR-0004); not a validated Minecraft asset"
    arm["dotopia_export"] = export_name
    arm["dotopia_composition"] = json.dumps({k: comp.get(k, "eyes_oval" if k == "eyes" else None)
                                             for k in ("name", "body", "color", "material", "accessory", "expression", "eyes")})
    arm["dotopia_axes"] = "Y up, front +Z, 1 unit = 1 block, origin = entity origin (ground)"
    bpy.context.scene.frame_set(1)
    bpy.ops.object.select_all(action="DESELECT")
    for n in ("rig_dotopia", *objects):
        bpy.data.objects[n].select_set(True)
    bpy.context.view_layer.objects.active = arm


def export(out):
    out.parent.mkdir(parents=True, exist_ok=True)
    return bpy.ops.export_scene.gltf(
        filepath=str(out), export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_cameras=False, export_lights=False, export_extras=True, export_animations=True,
        export_animation_mode="NLA_TRACKS", export_merge_animation="NLA_TRACK", export_anim_slide_to_zero=True,
        export_force_sampling=True, export_frame_step=1, export_morph=True, export_morph_normal=True,
        export_morph_animation=True, export_skins=True, export_rest_position_armature=True,
        export_optimize_animation_size=True, export_def_bones=False)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--eye-styles" in argv:   # Phase 4 · T01: style exports only (the oval set of the earlier tasks is not re-exported)
        EXPORTS.clear()
        EXPORTS.update(style_exports())
    if "--v1" in argv:
        EXPORTS.clear()
        EXPORTS.update(v1_exports())
    which = argv[argv.index("--only") + 1].split(",") if "--only" in argv else list(EXPORTS)
    old_rec = OUT / "exports.json"
    out = json.loads(old_rec.read_text(encoding="utf-8")) if old_rec.exists() and "--merge" in argv else {}
    for name in which:
        blend, objs = EXPORTS[name]
        prepare(blend, objs, name)
        path = OUT / f"{name}.experimental.glb"
        res = export(path)
        out[name] = {"path": str(path.relative_to(ROOT)), "result": list(res), "bytes": path.stat().st_size,
                     "source": f"source/composites/{blend}.blend", "objects": objs}
        print("GLB_EXPORTED", name, out[name]["bytes"])
    (OUT / "exports.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


main()
