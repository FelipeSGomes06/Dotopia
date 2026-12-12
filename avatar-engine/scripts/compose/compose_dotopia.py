"""Modular composition (Phase 2): body + eyes/expression + accessory + material + colour -> composite .blend.

Components are APPENDED from their own .blend files (scripts/generate/avatar_components.py); the rig
is built from the body's generic attachment contract (source/bodies/contracts/); materials come from
the shared material library and the catalog colour; animation clips and expression transitions come
from the shared expression contract (dotopia.expressions) — identical for every composition.
Compositions are technical test configurations (or catalog presets), never named characters.

  blender -b --factory-startup --python scripts/compose/compose_dotopia.py -- [--combo NAME|all]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "generate"))
from dotopia import clearance, expressions, fuzzy, gazepose, geometry, materials, rig, shading  # noqa: E402
from dotopia import outputs  # noqa: E402  T02 output isolation
from dotopia import matvariant  # noqa: E402  T01 multi-slot materials
from dotopia import facefit  # noqa: E402  T02 corrective gaze coupling
import golden_sphere as gs  # noqa: E402

R, H, FPS = gs.R, gs.H, gs.FPS
CATALOG = json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))
COLORS = {c["id"]: c["srgb"] for c in CATALOG["colors"]}
# T01: sclera colour of the two-tone eye styles (one shared value; faces.params eye_styles.*.colors.sclera)
SCLERA_HEX = json.loads((ROOT / "source/faces/faces.params.json").read_text(encoding="utf-8"))["eye_styles"]["eyes_round"]["colors"]["sclera"]
EYE_STYLES = json.loads((ROOT / "source/faces/faces.params.json").read_text(encoding="utf-8"))["eye_styles"]


def _rel_lum(hexv):
    c = [int(hexv.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def eye_layer_hex(style, layer, spec_):
    """Phase 4 · T02: colour of a LIGHT eye layer (sclera, sclera_rim) from the style metadata; a composition may
    override it (spec 'eye_colors'); a rule {default, light_body, light_body_min_luminance} picks by the body colour's
    relative luminance (generic: no body / colour names in code)."""
    if layer in spec_.get("eye_colors", {}):
        return spec_["eye_colors"][layer]
    v = EYE_STYLES.get(style, {}).get("colors", {}).get(layer) or EYE_STYLES["eyes_round"]["colors"].get(layer, SCLERA_HEX)
    if isinstance(v, dict):
        light = _rel_lum(COLORS[spec_["color"]]) >= v.get("light_body_min_luminance", 2.0)
        return v["light_body"] if light else v["default"]
    return v


OUT_DIR = ROOT / "source/composites"
def spec(body, color, material, accessory=None, expression="expr_neutral", showcase=True, eyes="eyes_oval"):
    return {"body": body, "color": color, "material": material, "accessory": accessory, "eyewear": None,
            "expression": expression, "showcase": showcase, "eyes": eyes}


COMBOS = {  # generic avatar validation set (T02); preset_pixie = catalog reference preset, not a special entity
    "avatar_sphere_white_smooth": spec("body_sphere", "color_white", "mat_smooth"),
    "preset_pixie": spec("body_bunny", "color_pink", "mat_fuzzy", "acc_headphones", "expr_relaxed_closed"),
    "avatar_sphere_coral_smooth": spec("body_sphere", "color_coral", "mat_smooth"),
    "avatar_sphere_blue_fuzzy": spec("body_sphere", "color_blue", "mat_fuzzy"),
    "avatar_bunny_purple_smooth_hp": spec("body_bunny", "color_purple", "mat_smooth", "acc_headphones"),
    "avatar_bunny_lime_smooth": spec("body_bunny", "color_lime", "mat_smooth"),
    "test_sphere_pink_fuzzy_hp": spec("body_sphere", "color_pink", "mat_fuzzy", "acc_headphones", showcase=False),
    # Phase 3 · Batch I — 4 generic validation compositions per new body (different colours across the collection)
    "avatar_capsule_white_smooth": spec("body_capsule", "color_white", "mat_smooth"),
    "avatar_capsule_teal_smooth_hp": spec("body_capsule", "color_teal", "mat_smooth", "acc_headphones"),
    "avatar_capsule_cyan_fuzzy": spec("body_capsule", "color_cyan", "mat_fuzzy"),
    "avatar_capsule_magenta_fuzzy_relaxed": spec("body_capsule", "color_magenta", "mat_fuzzy", expression="expr_relaxed_closed"),
    "avatar_triangle_white_smooth": spec("body_rounded_triangle", "color_white", "mat_smooth"),
    "avatar_triangle_coral_smooth_hp": spec("body_rounded_triangle", "color_coral", "mat_smooth", "acc_headphones"),
    "avatar_triangle_yellow_fuzzy": spec("body_rounded_triangle", "color_yellow", "mat_fuzzy"),
    "avatar_triangle_blue_fuzzy_relaxed": spec("body_rounded_triangle", "color_blue", "mat_fuzzy", expression="expr_relaxed_closed"),
    "avatar_flower_white_smooth": spec("body_flower", "color_white", "mat_smooth"),
    "avatar_flower_purple_smooth_hp": spec("body_flower", "color_purple", "mat_smooth", "acc_headphones"),
    "avatar_flower_lime_fuzzy": spec("body_flower", "color_lime", "mat_fuzzy"),
    "avatar_flower_pink_fuzzy_relaxed": spec("body_flower", "color_pink", "mat_fuzzy", expression="expr_relaxed_closed"),
    # Phase 3 · T03 (Batch II) — same 4-composition validation set, colours spread over the catalog
    "avatar_frog_white_smooth": spec("body_frog", "color_white", "mat_smooth"),
    "avatar_frog_lime_smooth_hp": spec("body_frog", "color_lime", "mat_smooth", "acc_headphones"),
    "avatar_frog_teal_fuzzy": spec("body_frog", "color_teal", "mat_fuzzy"),
    "avatar_frog_yellow_fuzzy_relaxed": spec("body_frog", "color_yellow", "mat_fuzzy", expression="expr_relaxed_closed"),
    "avatar_heart_white_smooth": spec("body_heart", "color_white", "mat_smooth"),
    "avatar_heart_pink_smooth_hp": spec("body_heart", "color_pink", "mat_smooth", "acc_headphones"),
    "avatar_heart_magenta_fuzzy": spec("body_heart", "color_magenta", "mat_fuzzy"),
    "avatar_heart_coral_fuzzy_relaxed": spec("body_heart", "color_coral", "mat_fuzzy", expression="expr_relaxed_closed"),
    "avatar_butterfly_white_smooth": spec("body_butterfly", "color_white", "mat_smooth"),
    "avatar_butterfly_blue_smooth_hp": spec("body_butterfly", "color_blue", "mat_smooth", "acc_headphones"),
    "avatar_butterfly_purple_fuzzy": spec("body_butterfly", "color_purple", "mat_fuzzy"),
    "avatar_butterfly_cyan_fuzzy_relaxed": spec("body_butterfly", "color_cyan", "mat_fuzzy", expression="expr_relaxed_closed"),
    # Phase 3 · T04 (Batch III) — same 4-composition validation set
    "avatar_rosette_white_smooth": spec("body_rosette", "color_white", "mat_smooth"),
    "avatar_rosette_teal_smooth_hp": spec("body_rosette", "color_teal", "mat_smooth", "acc_headphones"),
    "avatar_rosette_coral_fuzzy": spec("body_rosette", "color_coral", "mat_fuzzy"),
    "avatar_rosette_purple_fuzzy_relaxed": spec("body_rosette", "color_purple", "mat_fuzzy", expression="expr_relaxed_closed"),
    "avatar_polygon_white_smooth": spec("body_rounded_polygon", "color_white", "mat_smooth"),
    "avatar_polygon_yellow_smooth_hp": spec("body_rounded_polygon", "color_yellow", "mat_smooth", "acc_headphones"),
    "avatar_polygon_blue_fuzzy": spec("body_rounded_polygon", "color_blue", "mat_fuzzy"),
    "avatar_polygon_lime_fuzzy_relaxed": spec("body_rounded_polygon", "color_lime", "mat_fuzzy", expression="expr_relaxed_closed"),
    "avatar_diamond_white_smooth": spec("body_rounded_diamond", "color_white", "mat_smooth"),
    "avatar_diamond_magenta_smooth_hp": spec("body_rounded_diamond", "color_magenta", "mat_smooth", "acc_headphones"),
    "avatar_diamond_yellow_fuzzy": spec("body_rounded_diamond", "color_yellow", "mat_fuzzy"),
    "avatar_diamond_cyan_fuzzy_relaxed": spec("body_rounded_diamond", "color_cyan", "mat_fuzzy", expression="expr_relaxed_closed"),
}
# Phase 4 · T01 — modular eye styles: one generic validation composition per (style, body) = 33, smooth material,
# body colours rotated over the catalog (white sclera is NOT tested only on white bodies), plus a diversity set
STYLE_BODIES = [("sphere", "body_sphere"), ("bunny", "body_bunny"), ("capsule", "body_capsule"),
                ("triangle", "body_rounded_triangle"), ("flower", "body_flower"), ("frog", "body_frog"),
                ("heart", "body_heart"), ("butterfly", "body_butterfly"), ("rosette", "body_rosette"),
                ("polygon", "body_rounded_polygon"), ("diamond", "body_rounded_diamond")]
STYLE_COLOURS = ["color_white", "color_pink", "color_blue", "color_yellow", "color_lime", "color_teal", "color_coral",
                 "color_purple", "color_cyan", "color_magenta", "color_white"]
for si, st_ in enumerate(("eyes_round", "eyes_dot", "eyes_vertical_pupil")):
    for bi, (short, body_) in enumerate(STYLE_BODIES):
        COMBOS[f"{st_}__{short}_{STYLE_COLOURS[(bi + 3 * si) % len(STYLE_COLOURS)][6:]}_smooth"] = spec(
            body_, STYLE_COLOURS[(bi + 3 * si) % len(STYLE_COLOURS)], "mat_smooth", eyes=st_)
COMBOS.update({   # diversity set (fuzzy, headphones, relaxed) — modular combinations, no character identity
    "div_round__bunny_purple_fuzzy_hp": spec("body_bunny", "color_purple", "mat_fuzzy", "acc_headphones", eyes="eyes_round"),
    "div_dot__heart_pink_fuzzy": spec("body_heart", "color_pink", "mat_fuzzy", eyes="eyes_dot"),
    "div_vertical_pupil__capsule_teal_fuzzy_hp": spec("body_capsule", "color_teal", "mat_fuzzy", "acc_headphones", eyes="eyes_vertical_pupil"),
    "div_round__frog_lime_fuzzy_relaxed": spec("body_frog", "color_lime", "mat_fuzzy", expression="expr_relaxed_closed", eyes="eyes_round"),
    "div_dot__rosette_yellow_smooth_hp": spec("body_rosette", "color_yellow", "mat_smooth", "acc_headphones", eyes="eyes_dot"),
    "div_vertical_pupil__diamond_magenta_fuzzy": spec("body_rounded_diamond", "color_magenta", "mat_fuzzy", eyes="eyes_vertical_pupil"),
})
# Phase 4 · T02 — the 4 new styles on the 11 bodies (same colour rotation, continued: 44 compositions)
for si, st_ in enumerate(("eyes_winged", "eyes_starry", "eyes_ringed", "eyes_half_lidded"), 3):
    for bi, (short, body_) in enumerate(STYLE_BODIES):
        COMBOS[f"{st_}__{short}_{STYLE_COLOURS[(bi + 3 * si) % len(STYLE_COLOURS)][6:]}_smooth"] = spec(
            body_, STYLE_COLOURS[(bi + 3 * si) % len(STYLE_COLOURS)], "mat_smooth", eyes=st_)

COMBOS.update({   # T02 diversity set (new styles; fuzzy, headphones, relaxed, light body) — no character identity
    "div_winged__frog_pink_fuzzy_hp": spec("body_frog", "color_pink", "mat_fuzzy", "acc_headphones", eyes="eyes_winged"),
    "div_starry__heart_white_smooth": spec("body_heart", "color_white", "mat_smooth", eyes="eyes_starry"),
    "div_ringed__butterfly_teal_fuzzy": spec("body_butterfly", "color_teal", "mat_fuzzy", eyes="eyes_ringed"),
    "div_half_lidded__bunny_lime_fuzzy_hp": spec("body_bunny", "color_lime", "mat_fuzzy", "acc_headphones", eyes="eyes_half_lidded"),
    "div_starry__rosette_purple_fuzzy_relaxed": spec("body_rosette", "color_purple", "mat_fuzzy", expression="expr_relaxed_closed", eyes="eyes_starry"),
    "div_ringed__triangle_yellow_smooth_hp": spec("body_rounded_triangle", "color_yellow", "mat_smooth", "acc_headphones", eyes="eyes_ringed"),
})


def proto(body, color, eyes, eye_colors=None, expression="expr_neutral"):
    s_ = spec(body, color, "mat_smooth", expression=expression, eyes=eyes)
    if eye_colors:
        s_["eye_colors"] = eye_colors
    return s_


# T02 Stage B prototypes (light-body contrast): same face, eye layer colours overridden per composition
PROTO = {
    "proto_round__sphere_white_plain": proto("body_sphere", "color_white", "eyes_round", {"sclera_rim": "#F4F4F2"}),
    "proto_round__sphere_white_rim": proto("body_sphere", "color_white", "eyes_round"),
    "proto_round__sphere_white_rimdark": proto("body_sphere", "color_white", "eyes_round", {"sclera_rim": "#B4B4B0"}),
    "proto_round__sphere_white_tint": proto("body_sphere", "color_white", "eyes_round", {"sclera": "#E0E0DC", "sclera_rim": "#E0E0DC"}),
    "proto_round__sphere_yellow_rim": proto("body_sphere", "color_yellow", "eyes_round"),
    "proto_round__sphere_blue_rim": proto("body_sphere", "color_blue", "eyes_round"),
    "proto_round__sphere_blue_rimall": proto("body_sphere", "color_blue", "eyes_round", {"sclera_rim": "#C8C8C4"}),
    "proto_round__sphere_lime_rim": proto("body_sphere", "color_lime", "eyes_round"),
    # T02 negative control: the SAME face built with the T01 closed mapping (avatar_components --face-variant t01closed)
    "control_t01closed__round__sphere_white": {**proto("body_sphere", "color_white", "eyes_round", {"sclera_rim": "#F4F4F2"}),
                                                "face_variant": "t01closed"},
    "control_t01closed__vertical_pupil__capsule_cyan": {**proto("body_capsule", "color_cyan", "eyes_vertical_pupil"),
                                                         "face_variant": "t01closed"},
    "proto_round__sphere_white_diag": proto("body_sphere", "color_white", "eyes_round", {"sclera": "#FF0000", "sclera_rim": "#00FF00"}),
}
COMBOS.update(PROTO)
BODY_KEY = {"body_bunny": "bunny", "body_sphere": "sphere", "body_capsule": "capsule",
            "body_rounded_triangle": "rounded_triangle", "body_flower": "flower",
            "body_frog": "frog", "body_heart": "heart", "body_butterfly": "butterfly",
            "body_rosette": "rosette", "body_rounded_polygon": "rounded_polygon", "body_rounded_diamond": "rounded_diamond"}
# V1 release sprint (2026-12-12): Crown / Bow Tie on all 11 bodies + representative modular combinations.
# Selector: --combo prefix:v1_
_V1B = [("sphere", "sphere"), ("bunny", "bunny"), ("capsule", "capsule"), ("triangle", "rounded_triangle"),
        ("flower", "flower"), ("frog", "frog"), ("heart", "heart"), ("butterfly", "butterfly"), ("rosette", "rosette"),
        ("polygon", "rounded_polygon"), ("diamond", "rounded_diamond")]
_V1C = ["color_pink", "color_blue", "color_teal", "color_coral", "color_purple", "color_lime", "color_magenta",
        "color_cyan", "color_yellow", "color_white", "color_pink"]
for _i, (_s, _k) in enumerate(_V1B):
    COMBOS[f"v1_crown__{_s}"] = spec(f"body_{_k}", _V1C[_i], "mat_smooth", "acc_crown")
    COMBOS[f"v1_bow_tie__{_s}"] = spec(f"body_{_k}", _V1C[(_i + 4) % 11], "mat_smooth", "acc_bow_tie", eyes="eyes_dot")
COMBOS.update({   # modular mix: both eye styles x both materials x all 4 accessory options (no character identity)
    "v1_mix__sphere_white_smooth_oval_none": spec("body_sphere", "color_white", "mat_smooth"),
    "v1_mix__bunny_purple_fuzzy_dot_hp": spec("body_bunny", "color_purple", "mat_fuzzy", "acc_headphones", eyes="eyes_dot"),
    "v1_mix__heart_coral_fuzzy_oval_crown": spec("body_heart", "color_coral", "mat_fuzzy", "acc_crown"),
    "v1_mix__frog_lime_smooth_dot_bow": spec("body_frog", "color_lime", "mat_smooth", "acc_bow_tie", eyes="eyes_dot"),
    "v1_mix__rosette_teal_fuzzy_dot_none": spec("body_rosette", "color_teal", "mat_fuzzy", eyes="eyes_dot"),
    "v1_mix__capsule_yellow_smooth_oval_hp": spec("body_capsule", "color_yellow", "mat_smooth", "acc_headphones"),
    "v1_mix__diamond_cyan_fuzzy_dot_crown": spec("body_rounded_diamond", "color_cyan", "mat_fuzzy", "acc_crown", eyes="eyes_dot"),
    "v1_mix__butterfly_magenta_fuzzy_oval_bow": spec("body_butterfly", "color_magenta", "mat_fuzzy", "acc_bow_tie",
                                                     expression="expr_relaxed_closed"),
})


FRAMING = {"bunny": {"centre_z": 0.15, "ortho": 1.85}, "sphere": {"centre_z": 0.03, "ortho": 1.7},
           "sphere_bare": {"centre_z": 0.0, "ortho": 1.4},
           "capsule": {"centre_z": 0.03, "ortho": 1.7}, "capsule_bare": {"centre_z": 0.0, "ortho": 1.4},
           "rounded_triangle": {"centre_z": 0.08, "ortho": 1.7}, "rounded_triangle_bare": {"centre_z": 0.09, "ortho": 1.4},
           "flower": {"centre_z": 0.03, "ortho": 1.7}, "flower_bare": {"centre_z": 0.0, "ortho": 1.4},
           "frog": {"centre_z": 0.06, "ortho": 1.7}, "frog_bare": {"centre_z": 0.02, "ortho": 1.4},
           "heart": {"centre_z": 0.03, "ortho": 1.6}, "heart_bare": {"centre_z": 0.0, "ortho": 1.3},
           "butterfly": {"centre_z": 0.03, "ortho": 1.6}, "butterfly_bare": {"centre_z": 0.0, "ortho": 1.3},
           "rosette": {"centre_z": 0.03, "ortho": 1.7}, "rosette_bare": {"centre_z": 0.0, "ortho": 1.4},
           "rounded_polygon": {"centre_z": 0.03, "ortho": 1.7}, "rounded_polygon_bare": {"centre_z": 0.0, "ortho": 1.4},
           "rounded_diamond": {"centre_z": 0.03, "ortho": 1.7}, "rounded_diamond_bare": {"centre_z": 0.0, "ortho": 1.4}}
EXPR_STATE = expressions.EXPR_STATE
FACE_MORPHS = expressions.EYE_MORPHS + expressions.STROKE_MORPHS
RELAX_IN, RELAX_OUT = expressions.RELAX_IN, expressions.RELAX_OUT
SHOWCASE_LEN = 360
SHOW_BLINKS = [40, 300]
SHOW_RELAX_IN, SHOW_RELAX_OUT = 105, 268
SHOW_GAZE = [(1, 0, 0), (14, 0, 0), (26, 7, 2), (52, 7, 2), (64, -7, 1), (86, -7, 1), (98, 0, 0), (290, 0, 0),
             (312, 6, 3), (336, 6, 3), (350, 0, 0), (361, 0, 0)]


def ear_sway(t):
    """Restrained secondary motion, 4 s loop like idle; ears out of phase. Weight 1 = 8 deg."""
    w = 2 * math.pi * t / 4.0
    return {"ear_left_sway": 0.22 + 0.22 * math.sin(w + 2.2), "ear_right_sway": 0.22 + 0.22 * math.sin(w + 1.3)}


# ------------------------------------------------------------------------------------ assembling

def append(blend: Path, names):
    with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    objs = []
    for o in dst.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    missing = set(names) - {o.name for o in objs}
    if missing:
        raise RuntimeError(f"missing in {blend.name}: {missing}")
    return {o.name: o for o in objs}


def coll(name, hide_render=False):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    c.hide_render = hide_render
    return c


def move_to(obj, c):
    for x in list(obj.users_collection):
        x.objects.unlink(obj)
    c.objects.link(obj)


def build_body(key):
    o = append(ROOT / f"source/bodies/body_{key}.blend", [f"body_{key}", f"body_{key}_rt"])
    return o[f"body_{key}"], o[f"body_{key}_rt"]


def load_contract(key):
    return json.loads((ROOT / f"source/bodies/contracts/body_{key}.contract.json").read_text(encoding="utf-8"))


def profile_for(key):
    """Anchors / normals / gaze pivot from the generic contract (glTF axes -> Blender body axes)."""
    c = load_contract(key)

    def b(v):
        return Vector((v[0], -v[2], v[1]))
    anchors = {k: b(v["position"]) for k, v in c["anchors"].items() if not k.startswith("eye_")}
    normals = {k: b(v["surface_normal"]) for k, v in c["anchors"].items()}
    return anchors, normals, b(c["slots"]["eyes"]["gaze"]["pivot_position"])


def build_rig(key, eyes):
    anchors, normals, pivot = profile_for(key)
    frames = {}
    for side in ("left", "right"):
        e = eyes[next(n for n in eyes if n.startswith("eyes_") and n.endswith(f"_{side}"))]   # T01: any eye style
        anchors[f"eye_{side}"] = Vector(e["eye_centre_surface"])
        frames[f"eye_{side}"] = (Vector(e["blink_frame_tv"]), Vector(e["blink_frame_n"]))
    g = anchors["glasses_anchor"]
    n = normals.get("glasses_anchor", g.normalized())
    t_u = Vector((0, 0, 1)).cross(n).normalized()
    frames["glasses_anchor"] = (n.cross(t_u).normalized(), n)
    arm = rig.build_semantic_rig("rig_dotopia", H, anchors, frames, heads={"eyes_gaze": pivot})
    return arm


# ------------------------------------------------------------------------------------- materials

def body_materials(material, color_id):
    hexv = COLORS[color_id]
    pa = gs.PARAMS["variant_a"]
    if material == "mat_fuzzy":
        a = fuzzy.material_source(f"mat_fuzzy__{color_id}__studio", hexv,
                                  key_dir_world=shading.view_to_world_front(fuzzy.key_dir_view(gs.lighting_params())))
        b = fuzzy.material_runtime(f"mat_fuzzy__{color_id}__matcap", hexv)
    else:
        a = shading.material_studio(f"mat_smooth__{color_id}__studio", hexv, pa["roughness"], pa["specular"])
        b = shading.material_matcap(f"mat_smooth__{color_id}__matcap", hexv, ROOT / "source/materials/matcap_smooth_golden.png")
    return a, b


def assign(obj, a, b):
    obj.data.materials.clear()
    obj.data.materials.append(a)
    obj["mat_A"], obj["mat_B"] = a.name, b.name
    a.use_fake_user = b.use_fake_user = True  # keep the unassigned variant in the .blend


# ----------------------------------------------------------------------------------- animation

def key_clip(objs, clip, curves):
    """curves: shape name -> [(frame, value)]; one action per shape-key datablock that has the shapes."""
    for o in objs:
        key = o.data.shape_keys
        if key is None:
            continue
        names = [n for n in curves if n in key.key_blocks]
        if not names:
            continue
        key.animation_data_create()
        act = bpy.data.actions.new(f"{clip}__{o.name}")
        act.use_fake_user = True
        key.animation_data.action = act
        for n in names:
            kb = key.key_blocks[n]
            for f, v in curves[n]:
                kb.value = v
                kb.keyframe_insert("value", frame=f)


def shift(curve, start):
    return [(start + f, v) for f, v in curve]


def build_animations(arm, eye_objs, stroke_objs, body_objs, expression):
    scene = bpy.context.scene
    scene.render.fps = FPS
    pb = arm.pose.bones
    gs.reset_pose(arm)
    gs.new_arm_action(arm, "idle")
    for f in range(1, 122, 2):
        gs.apply_idle(pb, (f - 1) / FPS)
        gs.key_pose(arm, f, ["hover", "body_motion"])
    tabs = gazepose.tables(bpy.data.objects)       # T03: surface-slide gaze on the eye bones (every body)
    lim = (max(abs(y) for y in tabs["left"]["yaw_deg"]), max(abs(p) for p in tabs["left"]["pitch_deg"]))

    def gz(keys):  # demo keys are authored for the 12/8 range: scale to this body's contract limits
        return [(f, y * min(1.0, lim[0] / 12.0), p * min(1.0, lim[1] / 8.0)) for f, y, p in keys]
    corr = gazepose.correctives(bpy.data.objects)  # T02: corrective gaze morphs (bodies that have them)
    corr_gaze = {s: {} for s in corr}
    corr_show = {s: {} for s in corr}

    def key_corr(store, f, yaw, pitch):
        for side, w in gazepose.corrective_weights(corr, yaw, pitch).items():
            for nm, v in w.items():
                store[side].setdefault(nm, []).append((f, v))
    gs.reset_pose(arm)
    gs.new_arm_action(arm, "gaze")
    for f, yaw, pitch in gazepose.bake_keys(gz(gs.GAZE_KEYS)):
        gazepose.apply(arm, tabs, yaw, pitch, H)
        gs.key_pose(arm, f, ["eye_left", "eye_right"])
        key_corr(corr_gaze, f, yaw, pitch)
    gs.reset_pose(arm)
    gs.new_arm_action(arm, "showcase")
    for f in range(1, SHOWCASE_LEN + 2, 2):  # ... 359, 361 (= frame 1: seamless 12 s loop)
        gs.apply_idle(pb, (f - 1) / FPS)
        gs.key_pose(arm, f, ["hover", "body_motion"])
    for f, yaw, pitch in gazepose.bake_keys(gz(SHOW_GAZE)):
        gazepose.apply(arm, tabs, yaw, pitch, H)
        gs.key_pose(arm, f, ["eye_left", "eye_right"])
        key_corr(corr_show, f, yaw, pitch)
    base = EXPR_STATE["expr_neutral"]
    # shape-key clips
    key_clip(eye_objs, "blink", {"blink": [(1 + f, v) for f, v in gs.BLINK_SHAPE]})
    key_clip(eye_objs + stroke_objs, "relax_in", {k: shift(v, 1) for k, v in RELAX_IN.items()})
    key_clip(eye_objs + stroke_objs, "relax_out", {k: shift(v, 1) for k, v in RELAX_OUT.items()})
    sway_idle = {n: [] for n in ("ear_left_sway", "ear_right_sway")}
    sway_show = {n: [] for n in sway_idle}
    for f in range(1, 122, 4):
        for n, v in ear_sway((f - 1) / FPS).items():
            sway_idle[n].append((f, v))
    for f in range(1, SHOWCASE_LEN + 2, 4):
        for n, v in ear_sway((f - 1) / FPS).items():
            sway_show[n].append((f, v))
    key_clip(body_objs, "idle", sway_idle)
    # showcase: blinks + relax in/out (eyes, stroke), ear sway (body); starts and ends neutral (loop)
    show = {k: [(1, base[k])] for k in FACE_MORPHS}
    for s in SHOW_BLINKS:
        show["blink"] += [(s + f, v) for f, v in gs.BLINK_SHAPE]
    for k, v in RELAX_IN.items():
        show[k] += shift(v, SHOW_RELAX_IN)
    for k, v in RELAX_OUT.items():
        show[k] += shift(v, SHOW_RELAX_OUT)
    for k in show:
        show[k].append((SHOWCASE_LEN + 1, show[k][0][1]))
        show[k] = sorted(dict(show[k]).items())
    if corr:   # per side: the corrective curves differ between left and right
        for side, (_, _, _, objs) in corr.items():
            key_clip(objs, "showcase", show)          # correctives keyed after, coupled with blink / relax (below)
            key_clip(objs, "gaze", corr_gaze[side])
        rest = [o for o in eye_objs + stroke_objs if not any(o in c[3] for c in corr.values())]
        key_clip(rest, "showcase", show)
    else:
        key_clip(eye_objs + stroke_objs, "showcase", show)
    key_clip(body_objs, "showcase", sway_show)
    for act in bpy.data.actions:
        for fc in gs.action_fcurves(act):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
            if act.name == "idle" or act.name.startswith("idle__"):
                fc.modifiers.new("CYCLES")
            fc.update()
    # T02: corrective weights in the showcase, every frame, w_eff = w(gaze) * coupling(blink / relax) (facefit)
    frames = np.arange(1, SHOWCASE_LEN + 2)
    for side, (_, _, names, objs) in corr.items():
        for o in objs:
            act = bpy.data.actions[f"showcase__{o.name}"]
            key = o.data.shape_keys
            key.animation_data.action = act
            fcs = {fc.data_path: fc for fc in gs.action_fcurves(act)}

            def ev(k):
                fc = fcs.get(f'key_blocks["{k}"].value')
                return np.array([fc.evaluate(float(f)) for f in frames]) if fc else np.zeros(len(frames))
            closed = np.clip(ev("blink") + ev("relax_line") + ev("relax_vanish") + 0.5 * ev("relax_mid"), 0.0, 1.0)
            for nm in names:            # facefit.coupled: open twin w*(1-c), closed twin w*c
                fr, val = zip(*sorted(corr_show[side][nm]))
                w = np.interp(frames, fr, val)
                for kn, ww in ((nm, w * (1.0 - closed)), (nm + facefit.CLOSED_SUFFIX, w * closed),
                               (nm + facefit.HALF_SUFFIX, w * 4.0 * closed * (1.0 - closed))):   # T01: half twin
                    if kn not in key.key_blocks:
                        continue
                    kb = key.key_blocks[kn]
                    for f, v in zip(frames, ww):
                        kb.value = float(v)
                        kb.keyframe_insert("value", frame=int(f))
            for fc in gs.action_fcurves(act):
                if fc.data_path.startswith(f'key_blocks["{facefit.CORR_PREFIX}'):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
                    fc.update()
    # T03: optional blink_bulge morph, every frame of every clip that moves blink: w = facefit.bulge_weight(blink)
    for o in eye_objs:
        key = o.data.shape_keys
        if key is None or "blink_bulge" not in key.key_blocks:
            continue
        for clip in ("blink", "relax_in", "relax_out", "showcase"):
            act = bpy.data.actions.get(f"{clip}__{o.name}")
            if act is None:
                continue
            key.animation_data.action = act
            fcb = {fc.data_path: fc for fc in gs.action_fcurves(act)}.get('key_blocks["blink"].value')
            if fcb is None:
                continue
            f0, f1 = (int(round(x)) for x in act.frame_range)
            kb = key.key_blocks["blink_bulge"]
            for fr in range(f0, f1 + 1):
                kb.value = float(facefit.bulge_weight(min(1.0, max(0.0, fcb.evaluate(float(fr))))))
                kb.keyframe_insert("value", frame=fr)
            for fc in gs.action_fcurves(act):
                if fc.data_path == 'key_blocks["blink_bulge"].value':
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
                    fc.update()
    # default: showcase timeline
    arm.animation_data.action = bpy.data.actions["showcase"]
    for o in eye_objs + stroke_objs + body_objs:
        k = o.data.shape_keys
        if k and bpy.data.actions.get(f"showcase__{o.name}"):
            k.animation_data.action = bpy.data.actions[f"showcase__{o.name}"]
    scene.frame_start, scene.frame_end = 1, SHOWCASE_LEN
    return show


def set_expression(objs, expression):
    st = EXPR_STATE[expression]
    for o in objs:
        k = o.data.shape_keys
        if not k:
            continue
        for n, v in st.items():
            if n in k.key_blocks:
                k.key_blocks[n].value = v


# ------------------------------------------------------------------------------- cameras / light

def build_cameras(framing):
    scene = bpy.context.scene
    centre = Vector((0, 0, H + framing["centre_z"]))
    views = {"front": (0, 0), "left": (90, 0), "right": (-90, 0), "back": (180, 0), "three_quarter": (35, 12),
             "three_quarter_r": (-35, 12)}
    for name, (az, el) in views.items():
        cd = bpy.data.cameras.new(f"cam_{name}")
        cd.type, cd.ortho_scale = "ORTHO", framing["ortho"]
        cam = bpy.data.objects.new(f"cam_{name}", cd)
        scene.collection.objects.link(cam)
        cam.location = centre + geometry.surface_direction(az, el) * 6.0
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    for name, (az, el, dist, lens, tz) in {"presentation": (28, 10, 5.4, 85, 0.0),
                                          "closeup_fuzzy": (20, 8, 1.55, 85, 0.05),
                                          "closeup_headphones": (62, 6, 2.0, 85, 0.0)}.items():
        cd = bpy.data.cameras.new(f"cam_{name}")
        cd.lens = lens
        cam = bpy.data.objects.new(f"cam_{name}", cd)
        scene.collection.objects.link(cam)
        tgt = centre + Vector((0, 0, tz))
        if name == "closeup_headphones":
            tgt = Vector((0.5, -0.04, H + 0.05))
        if name == "closeup_fuzzy":
            tgt = Vector((0.0, -0.3, H + 0.1))
        cam.location = tgt + geometry.surface_direction(az, el) * dist
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = bpy.data.objects["cam_front"]
    scene["framing"] = json.dumps({"centre": list(centre), "ortho": framing["ortho"]})


def setup_lighting():
    scene = bpy.context.scene
    lp = gs.lighting_params()
    pa = gs.PARAMS["variant_a"]
    shading.setup_world_flat(scene)
    shading.setup_world_studio(scene, {**lp, **pa})
    shading.setup_sun(scene, {**lp, **pa}, enabled=True)
    shading.setup_softbox(scene, {**lp, **pa}, True, Vector((0.0, 0.0, H)))


# ----------------------------------------------------------------------------------------- main

def compose(name, spec):  # noqa: F811 (spec dict shadows helper)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    key = BODY_KEY[spec["body"]]
    src, rt = coll("source"), coll("runtime", hide_render=True)
    shells_c = coll("fur_shells", hide_render=True)
    body, body_rt = build_body(key)
    style = spec.get("eyes", "eyes_oval")
    face_names = [f"{p}_{s}{x}" for p in (style, "expr_relaxed_closed") for s in ("left", "right") for x in ("", "_rt")]
    face = append(ROOT / (f"source/faces/face__{key}.blend" if style == "eyes_oval"
                          else f"source/faces/styles/{style}__{key}{('__' + spec['face_variant']) if spec.get('face_variant') else ''}.blend"),
                  face_names)
    hp = {}
    if spec["accessory"] == "acc_headphones":
        hp_names = [f"acc_headphones_{p}__{key}{x}" for p in ("frame", "cushion_left", "cushion_right") for x in ("", "_rt")]
        hp = append(ROOT / "source/accessories/acc_headphones.blend", hp_names)
    elif spec["accessory"] in ("acc_crown", "acc_bow_tie"):   # V1 release sprint: canonical design fitted per body
        acc_ = spec["accessory"]
        hp = append(ROOT / f"source/accessories/{acc_}.blend", [f"{acc_}__{key}", f"{acc_}__{key}_rt"])
    objs = [body, body_rt, *face.values(), *hp.values()]
    for o in objs:
        o.location.z += H
        move_to(o, rt if o.name.endswith("_rt") else src)
    eyes_meta = {n: face[n] for n in face}
    arm = build_rig(key, eyes_meta)
    # parenting (rigid, ADR-0002)
    for o in (body, body_rt):
        rig.parent_to_bone(o, arm, "body")
    for n, o in face.items():
        rig.parent_to_bone(o, arm, "eye_left" if "_left" in n else "eye_right")
    for o in hp.values():
        rig.parent_to_bone(o, arm, o.get("bone", "head_anchor"))
    # materials
    a, b = body_materials(spec["material"], spec["color"])
    for o in (body, body_rt):
        assign(o, a, b)
    pe = gs.PARAMS
    eye_a = shading.material_studio("mat_eye_dark__studio", pe["eye_albedo_hex"], pe["variant_a"]["eye_roughness"], pe["variant_a"]["eye_specular"])
    eye_b = shading.material_matcap("mat_eye_dark__matcap", pe["eye_albedo_hex"], ROOT / "source/materials/matcap_smooth_golden.png")
    for n, o in face.items():
        if "face_layers" not in o:
            assign(o, eye_a, eye_b)
        else:   # T01 two-tone eye: slot order = layer order (sclera, pupil); dark layers share eye_a/b
            o["mat_A"], o["mat_B"] = eye_a.name, eye_b.name   # legacy single-material keys (dark layer)
            eye_a.use_fake_user = eye_b.use_fake_user = True
            slots = []
            lays = json.loads(o["face_layers"])
            if "sclera_rim" in lays and "sclera" in lays:
                # T02: the boundary band only exists as its own primitive where its colour differs from the sclera
                # (light bodies); elsewhere its faces join the sclera slot -> 2 primitives as in T01
                st_ = o.get("eye_style", spec["eyes"])
                if eye_layer_hex(st_, "sclera_rim", spec).upper() == eye_layer_hex(st_, "sclera", spec).upper():
                    ri, si = lays.index("sclera_rim"), lays.index("sclera")
                    idx = np.empty(len(o.data.polygons), np.int32)
                    o.data.polygons.foreach_get("material_index", idx)
                    idx[idx == ri] = si
                    o.data.polygons.foreach_set("material_index", idx)
                    lays = [l_ for l_ in lays if l_ != "sclera_rim"]
                    o["face_layers"] = json.dumps(lays)
                    o["sclera_rim_merged"] = True
            for layer in lays:
                if layer.startswith("sclera"):   # T02: light layers (sclera, sclera_rim): colour from metadata
                    hx = eye_layer_hex(o.get("eye_style", spec["eyes"]), layer, spec)
                    nm = f"mat_eye_{layer}" + ("" if hx.upper() == SCLERA_HEX.upper() and layer == "sclera" else f"_{hx.lstrip('#').upper()}")
                    mats = (bpy.data.materials.get(f"{nm}__studio") or
                            shading.material_studio(f"{nm}__studio", hx, pe["variant_a"]["eye_roughness"],
                                                    pe["variant_a"]["eye_specular"]),
                            bpy.data.materials.get(f"{nm}__matcap") or
                            shading.material_matcap(f"{nm}__matcap", hx, ROOT / "source/materials/matcap_smooth_golden.png"))
                else:
                    mats = (eye_a, eye_b)
                slots.append(mats[1] if n.endswith("_rt") else mats[0])
            matvariant.set_slots(o, slots)   # append only: the per-face material index must survive
            for m_ in bpy.data.materials:
                if m_.name.startswith("mat_eye_sclera"):   # (sclera_rim included)
                    m_.use_fake_user = True
            o["mat_layers_A"] = json.dumps([m.name.replace("__matcap", "__studio") for m in o.data.materials])
            o["mat_layers_B"] = json.dumps([m.name.replace("__studio", "__matcap") for m in o.data.materials])
    for n, o in hp.items():
        if n.startswith("acc_crown"):
            assign(o, *materials.material_accessory("mat_acc_crown_gold", "acc_crown.gold"))
            continue
        if n.startswith("acc_bow_tie"):
            assign(o, *materials.material_accessory("mat_acc_bow_tie", "acc_bow_tie.satin"))
            continue
        part = "frame" if "_frame" in n else "cushion"
        assign(o, *materials.material_accessory(f"mat_hp_{part}", f"acc_headphones.{part}"))
    # experimental fur shells (runtime) on the runtime body
    if spec["material"] == "mat_fuzzy":
        n = fuzzy.PARAMS["shell_count"]
        mats = [fuzzy.material_shell(f"mat_fuzzy_shell{i:02d}__{spec['color']}", COLORS[spec["color"]],
                                       ROOT / "source/materials/matcap_fuzzy.png",
                                       shell_layer=(i / n, fuzzy.TEX_DIR / "tex_fur_shell.png")) for i in range(1, n + 1)]
        feats = [np.array([v.co[:] for v in o.data.vertices]) for n, o in {**face, **hp}.items()
                 if n.endswith("_rt") and ("cushion" in n or "bow_tie" in n or not n.startswith("acc_"))]
        fuzzy.write_fur_mask(body_rt, np.concatenate(feats) if feats else np.zeros((0, 3)))
        for s in fuzzy.make_shells(body_rt, mats):
            move_to(s, shells_c)
            s.parent, s.parent_type, s.parent_bone = arm, "BONE", "body"
            s.matrix_parent_inverse = body_rt.matrix_parent_inverse.copy()
            s.matrix_basis = body_rt.matrix_basis.copy()
    eye_objs = [o for n, o in face.items() if n.startswith("eyes_")]
    stroke_objs = [o for n, o in face.items() if n.startswith("expr_")]
    body_objs = [body, body_rt] + list(shells_c.objects)
    build_animations(arm, eye_objs, stroke_objs, body_objs, spec["expression"])
    build_cameras(FRAMING[key if (key == "bunny" or hp) else f"{key}_bare"])
    setup_lighting()
    scene["composition"] = json.dumps({"name": name, **spec, "body_key": key,
                                       "expr_state": EXPR_STATE, "default_expression": spec["expression"],
                                       "contract": f"source/bodies/contracts/body_{key}.contract.json"})
    scene.frame_set(1)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    deps = bpy.context.evaluated_depsgraph_get()
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.evaluated_get(deps).data.polygons)
            for o in scene.objects if o.type == "MESH"}
    # iterative-workflow gate (T02): accessory clearance vs body + contract keepouts + secondary motion
    cl = (clearance.check_composition(key, load_contract(key), R) if spec["accessory"] == "acc_headphones"
          else {"ok": True, "parts": 0, "note": "crown / bow tie: fit + clearance checked by acc_v1.py (attachment json)"})
    print("CLEARANCE", "PASS" if cl["ok"] else "FAIL", name, json.dumps({k: v for k, v in cl.items() if k != "details"}))
    return {"blend": str(path.relative_to(ROOT)), "tris": tris, "clearance": cl,
            "actions": sorted(a.name for a in bpy.data.actions)}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    which = argv[argv.index("--combo") + 1] if "--combo" in argv else "all"
    out = {}
    for name, spec in COMBOS.items():
        # T02 selectors: 'styles:eyes_a,eyes_b' (style compositions of those styles), 'prefix:proto_', 'list:a,b'
        sel = (which == name or (which == "all" and not name.startswith(("proto_", "control_")))
               or (which == "styles" and spec.get("eyes", "eyes_oval") != "eyes_oval" and not name.startswith(("proto_", "control_")))
               or (which.startswith("styles:") and name.split("__")[0] in which[7:].split(",") and not name.startswith("div_"))
               or (which.startswith("prefix:") and name.startswith(which[7:]))
               or (which.startswith("list:") and name in which[5:].split(",")))
        if sel:
            out[name] = compose(name, spec)
            print("COMPOSED", name, json.dumps({k: v for k, v in out[name].items() if k != "actions"})[:600])
    info = outputs.PREVIEWS / "compositions.json"   # T03 (the T02 file was overwritten by early T03 runs: see report)
    old = json.loads(info.read_text(encoding="utf-8")) if info.exists() else {}
    old.update(out)
    old["_combos"] = COMBOS
    info.write_text(json.dumps(old, indent=2), encoding="utf-8")
    bad = [n for n, r in out.items() if not r["clearance"]["ok"]]
    if bad:
        print("CLEARANCE_GATE_FAILED", bad)
        sys.exit(1)


main()
