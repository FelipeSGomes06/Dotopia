"""Shading variants for the Golden Sphere investigation.

Both variants derive from the SAME lighting model measured on the reference
(docs/specifications/data/reference_sphere_analysis.json, `lighting_fit`):

    C(n) = A + B*max(0, n.L) + D*(1 - n_z) + S*max(0, n.H)^p      (linear RGB, view space)

Colour independence: in both variants the lighting is multiplied by the albedo (palette colour,
sRGB -> linear). The lavender tint lives in the LIGHT (A, D terms), never in the white albedo.

Variant A — High-Key Studio (physically based, Cycles):
    world radiance  W(d) = (A + D) + (-1.5 D) * (d . V_front)   -> irradiance-convolved: A + D(1 - n.V)
    sun             strength pi*max(B), colour B/max(B), direction L (world)
    Principled BSDF for the specular lobe (roughness / specular level tuned per iteration)
    Lighting is FIXED in the world (studio): side/back views see the darker back of the studio.
Variant B — Matcap (camera-locked, emission):
    matcap texture = C(n) evaluated on a disc; shader samples it with the camera-space normal and
    multiplies by albedo. Lighting follows the camera, exactly like a runtime matcap shader would.
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from . import color, imageops

BG_HEX = "#1E1E2E"


def lin(hex_str):
    return tuple(color.srgb_to_linear(color.hex_to_srgb(hex_str)).tolist())


def view_to_world_front(v):
    """View space of the FRONT camera (x right, y up, z toward camera) -> Blender world (Z up, front = -Y)."""
    return Vector((v[0], -v[2], v[1]))


def matcap_model(params: dict, n: np.ndarray) -> np.ndarray:
    L = np.asarray(params["L"], float)
    L /= np.linalg.norm(L)
    V = np.array([0.0, 0.0, 1.0])
    H = (L + V) / np.linalg.norm(L + V)
    A, B, D, S = (np.asarray(params[k], float) for k in ("A", "B", "D", "S"))
    lam = np.clip(n @ L, 0, None)[..., None]
    rim = (1.0 - n[..., 2])[..., None]
    spec = (np.clip(n @ H, 0, None) ** params["p"])[..., None]
    out = A + B * lam + D * rim + S * spec
    blob = params.get("highlight_blob")
    if blob and params.get("use_highlight_blob", True):
        c, s = math.cos(math.radians(blob["angle_deg"])), math.sin(math.radians(blob["angle_deg"]))
        dx, dy = n[..., 0] - blob["x0"], n[..., 1] - blob["y0"]
        u, v = dx * c + dy * s, -dx * s + dy * c
        g = np.exp(-0.5 * ((u / blob["sigma_long"]) ** 2 + (v / blob["sigma_short"]) ** 2))
        out = out + g[..., None] * np.asarray(blob["color"]) * params.get("highlight_scale", 1.0)
    return out


def make_matcap_image(params: dict, path: Path, size: int = 512) -> Path:
    """Evaluate the lighting model on a disc and save an 8-bit sRGB matcap PNG (edge-extended)."""
    g = (np.arange(size) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(g, -g)  # row 0 = top -> y up
    r = np.sqrt(x * x + y * y)
    scale = np.where(r > 0.999, 0.999 / np.maximum(r, 1e-9), 1.0)  # extend rim colour outside the disc
    x, y = x * scale, y * scale
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    lin_rgb = matcap_model(params, np.stack([x, y, z], axis=-1))
    imageops.save_png(color.linear_to_srgb(np.clip(lin_rgb, 0, 1)), path, name="matcap_tmp")
    return path


# ----------------------------------------------------------------------------------------- world


def setup_world_studio(scene, params: dict, bg_hex: str = BG_HEX):
    """Variant A world: front-weighted lavender environment, background colour for camera rays."""
    world = bpy.data.worlds.get("world_studio") or bpy.data.worlds.new("world_studio")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (0.0, -1.0, 0.0)  # V_front: from object toward the front camera
    A, D = np.asarray(params["A"]), np.asarray(params["D"])
    a = (A + D) * params.get("env_scale", 1.0)
    b = -1.5 * D * params.get("env_gradient_scale", 1.0) * params.get("env_scale", 1.0)
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    mul.inputs[6].default_value = (*b.tolist(), 1.0)
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 1.0
    add.inputs[6].default_value = (*a.tolist(), 1.0)
    comb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(tex.outputs["Generated"], dot.inputs[0])
    for i in range(3):
        nt.links.new(dot.outputs["Value"], comb.inputs[i])
    nt.links.new(comb.outputs[0], mul.inputs[7])
    nt.links.new(mul.outputs[2], add.inputs[7])
    env = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(add.outputs[2], env.inputs["Color"])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*lin(bg_hex), 1.0)
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    if params.get("env_glossy_sees_backdrop", False):
        # reflections see the dark studio backdrop (like a real dark cyclorama): edges stay darker,
        # the environment only contributes diffuse fill
        either = nt.nodes.new("ShaderNodeMath")
        either.operation = "MAXIMUM"
        nt.links.new(path.outputs["Is Camera Ray"], either.inputs[0])
        nt.links.new(path.outputs["Is Glossy Ray"], either.inputs[1])
        nt.links.new(either.outputs[0], mix.inputs["Fac"])
    else:
        nt.links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(env.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    scene.world = world
    return world


def setup_world_flat(scene, bg_hex: str = BG_HEX):
    """Variant B world: only the background colour (emission materials ignore lighting)."""
    world = bpy.data.worlds.get("world_flat") or bpy.data.worlds.new("world_flat")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*lin(bg_hex), 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world
    return world


def setup_sun(scene, params: dict, enabled: bool):
    sun = bpy.data.objects.get("light_key_sun")
    if sun is None:
        data = bpy.data.lights.new("light_key_sun", "SUN")
        sun = bpy.data.objects.new("light_key_sun", data)
        scene.collection.objects.link(sun)
    B = np.asarray(params["B"], float) * params.get("key_scale", 1.0)
    peak = float(B.max())
    sun.data.energy = math.pi * peak
    sun.data.color = tuple((B / peak).tolist())
    sun.data.angle = math.radians(params.get("sun_angle_deg", 8.0))
    L = view_to_world_front(params["L"]).normalized()
    sun.rotation_euler = (-L).to_track_quat("-Z", "Y").to_euler()
    sun.hide_render = not enabled
    sun.visible_glossy = params.get("sun_glossy", False)  # sun = diffuse key; speculars come from the softbox
    return sun


def setup_softbox(scene, params: dict, enabled: bool, centre: Vector):
    """Glossy-only rectangular area light reproducing the elongated highlight streak.

    Placement from the fitted blob: highlight normal n_h (view space) -> mirror direction
    L_s = 2(n_h.V)n_h - V. Long side along the blob's long axis (tangential), facing the body.
    visible_diffuse = False keeps the measured diffuse/ambient balance untouched.
    """
    obj = bpy.data.objects.get("light_softbox_glossy")
    if obj is None:
        data = bpy.data.lights.new("light_softbox_glossy", "AREA")
        obj = bpy.data.objects.new("light_softbox_glossy", data)
        scene.collection.objects.link(obj)
    obj.hide_render = not enabled
    blob = params.get("highlight_blob")
    if not enabled or not blob:
        obj.hide_render = True
        return obj
    k = params.get("softbox_target_scale", 1.0)  # <1 moves the reflection inward (away from the limb)
    x0, y0 = blob["x0"] * k, blob["y0"] * k
    nh = np.array([x0, y0, math.sqrt(max(1 - x0 * x0 - y0 * y0, 0.0))])
    V = np.array([0.0, 0.0, 1.0])
    Ls = 2 * nh.dot(V) * nh - V
    ang = math.radians(blob["angle_deg"])
    t = np.array([math.cos(ang), math.sin(ang), 0.0])
    t = t - Ls * t.dot(Ls)
    t /= np.linalg.norm(t)
    d = params.get("softbox_distance", 4.0)
    z_w = view_to_world_front(Ls).normalized()          # light +Z points away from the body (emits along -Z)
    x_w = view_to_world_front(t).normalized()
    y_w = z_w.cross(x_w).normalized()
    from mathutils import Matrix
    rot = Matrix((x_w, y_w, z_w)).transposed()
    obj.matrix_world = Matrix.Translation(centre + z_w * d) @ rot.to_4x4()
    data = obj.data
    data.shape = "RECTANGLE"
    data.size, data.size_y = params.get("softbox_size", [2.4, 0.8])
    data.energy = params.get("softbox_power", 30.0)
    col = np.asarray(blob["color"], float)
    data.color = tuple((col / col.max()).tolist())
    obj.visible_diffuse = False
    obj.visible_glossy = True
    obj.visible_camera = False
    return obj


# ------------------------------------------------------------------------------------- materials


def _principled(mat, values: dict):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    for k, v in values.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return bsdf


def material_studio(name: str, albedo_hex: str, roughness: float, specular: float, extra: dict | None = None):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    values = {"Base Color": (*lin(albedo_hex), 1.0), "Roughness": roughness, "Specular IOR Level": specular,
              "Coat Weight": 0.0, "Sheen Weight": 0.0, "Metallic": 0.0}
    values.update(extra or {})
    _principled(mat, values)
    return mat


def material_matcap(name: str, albedo_hex: str, matcap_path: Path, albedo_scale: float = 1.0):
    """Emission = matcap(camera-space normal) * albedo. Same node logic a runtime matcap shader uses."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    vt = nt.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type = "NORMAL"
    vt.convert_from = "WORLD"
    vt.convert_to = "CAMERA"
    norm = nt.nodes.new("ShaderNodeVectorMath")
    norm.operation = "NORMALIZE"
    mad = nt.nodes.new("ShaderNodeVectorMath")
    mad.operation = "MULTIPLY_ADD"
    mad.inputs[1].default_value = (0.5, 0.5, 0.0)
    mad.inputs[2].default_value = (0.5, 0.5, 0.0)
    img_node = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(matcap_path), check_existing=True)
    img.reload()
    img.colorspace_settings.name = "sRGB"
    img_node.image = img
    img_node.extension = "EXTEND"
    img_node.interpolation = "Cubic"
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MULTIPLY"
    tint.inputs["Factor"].default_value = 1.0
    alb = np.asarray(lin(albedo_hex)) * albedo_scale
    tint.inputs[7].default_value = (*alb.tolist(), 1.0)
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 1.0
    nt.links.new(geo.outputs["Normal"], vt.inputs[0])
    nt.links.new(vt.outputs[0], norm.inputs[0])
    nt.links.new(norm.outputs[0], mad.inputs[0])
    nt.links.new(mad.outputs[0], img_node.inputs[0])
    nt.links.new(img_node.outputs["Color"], tint.inputs[6])
    nt.links.new(tint.outputs[2], emis.inputs["Color"])
    nt.links.new(emis.outputs[0], out.inputs["Surface"])
    return mat


# --------------------------------------------------------------------------- matcap split (Phase 2 · T02)
# Generic runtime shader shared by every non-legacy material (fuzzy bodies, accessories):
#     colour = D(n) * albedo * detail  +  S(n) * spec_level
# D = diffuse matcap (ambient + wrapped key + rim, light colour only), S = neutral highlight matcap
# (specular lobe + measured highlight streak + optional rim). Highlights are NOT multiplied by the
# albedo, so dark materials keep their volume cues without being globally brightened, and the colour
# response stays one multiplication (colour independence of the diffuse term).

def _disc(size):
    g = (np.arange(size) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(g, -g)
    r = np.sqrt(x * x + y * y)
    s = np.where(r > 0.999, 0.999 / np.maximum(r, 1e-9), 1.0)
    x, y = x * s, y * s
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    return np.stack([x, y, z], -1)


def matcap_split_images(params: dict, d_path: Path, s_path: Path, spec: dict, size: int = 512,
                        diffuse_fn=None):
    """Write D (diffuse) and S (neutral highlight) matcaps from the measured light model.

    spec: {"p": lobe exponent, "lobe": weight, "blob": weight of the measured streak, "blob_soft": sigma scale,
           "rim": neutral rim weight, "rim_power": exponent, "chroma": saturation of the light colour in S (default 1)}
    diffuse_fn(n) -> linear RGB overrides the default diffuse (A + B*max(0,n.L) + D*(1-n_z))."""
    n = _disc(size)
    L = np.asarray(params["L"], float)
    L /= np.linalg.norm(L)
    A, B, D = (np.asarray(params[k], float) for k in ("A", "B", "D"))
    if diffuse_fn is None:
        diff = A + B * np.clip(n @ L, 0, None)[..., None] + D * (1 - n[..., 2])[..., None]
    else:
        diff = diffuse_fn(n)
    V = np.array([0.0, 0.0, 1.0])
    Hh = (L + V) / np.linalg.norm(L + V)
    lobe = (np.clip(n @ Hh, 0, None) ** spec.get("p", 24))[..., None] * spec.get("lobe", 0.0)
    out_s = lobe * (np.asarray(params["S"], float) / max(float(np.max(params["S"])), 1e-6))
    blob = params.get("highlight_blob")
    if blob and spec.get("blob", 0):
        c, s_ = math.cos(math.radians(blob["angle_deg"])), math.sin(math.radians(blob["angle_deg"]))
        dx, dy = n[..., 0] - blob["x0"], n[..., 1] - blob["y0"]
        u, v = dx * c + dy * s_, -dx * s_ + dy * c
        k = spec.get("blob_soft", 1.0)
        gb = np.exp(-0.5 * ((u / (blob["sigma_long"] * k)) ** 2 + (v / (blob["sigma_short"] * k)) ** 2))
        col = np.asarray(blob["color"], float)
        out_s = out_s + gb[..., None] * col / max(col.max(), 1e-6) * spec["blob"]
    if spec.get("rim", 0):
        out_s = out_s + ((1 - n[..., 2]) ** spec.get("rim_power", 3.0))[..., None] * spec["rim"]
    ch = spec.get("chroma", 1.0)   # 1 = light colour kept; 0 = fully grey highlight (dark accessories)
    if ch != 1.0:
        y = (out_s @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
        out_s = y + ch * (out_s - y)
    imageops.save_png(color.linear_to_srgb(np.clip(diff, 0, 1)), d_path, name="mc_d_tmp")
    imageops.save_png(color.linear_to_srgb(np.clip(out_s, 0, 1)), s_path, name="mc_s_tmp")
    return d_path, s_path


def _matcap_lookup(nt, path, label):
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    vt = nt.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
    norm = nt.nodes.new("ShaderNodeVectorMath")
    norm.operation = "NORMALIZE"
    mad = nt.nodes.new("ShaderNodeVectorMath")
    mad.operation = "MULTIPLY_ADD"
    mad.inputs[1].default_value = (0.5, 0.5, 0.0)
    mad.inputs[2].default_value = (0.5, 0.5, 0.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.label = label
    img = bpy.data.images.load(str(path), check_existing=True)
    img.reload()
    img.colorspace_settings.name = "sRGB"
    tex.image, tex.extension, tex.interpolation = img, "EXTEND", "Cubic"
    nt.links.new(geo.outputs["Normal"], vt.inputs[0])
    nt.links.new(vt.outputs[0], norm.inputs[0])
    nt.links.new(norm.outputs[0], mad.inputs[0])
    nt.links.new(mad.outputs[0], tex.inputs[0])
    return tex


def material_matcap_split(name: str, albedo_hex: str, d_path: Path, s_path: Path, spec_level: float,
                          albedo_scale: float = 1.0, detail=None):
    """detail: None or (image_path, amplitude) -> multiplier 1 + amp*(2*t - 1) on the diffuse term (UVMap)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    d_tex = _matcap_lookup(nt, d_path, "matcap_diffuse")
    s_tex = _matcap_lookup(nt, s_path, "matcap_highlight")
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.label = "albedo"
    tint.inputs["Factor"].default_value = 1.0
    alb = np.asarray(lin(albedo_hex)) * albedo_scale
    tint.inputs[7].default_value = (*alb.tolist(), 1.0)
    nt.links.new(d_tex.outputs["Color"], tint.inputs[6])
    diff = tint
    if detail is not None:
        dpath, amp = detail
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = "UVMap"
        dt = nt.nodes.new("ShaderNodeTexImage")
        dt.label = "detail"
        im = bpy.data.images.load(str(dpath), check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        dt.image, dt.interpolation = im, "Cubic"
        nt.links.new(uvn.outputs[0], dt.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1 - amp, 1 + amp
        nt.links.new(dt.outputs["Color"], mr.inputs["Value"])
        comb = nt.nodes.new("ShaderNodeCombineColor")
        for i in range(3):
            nt.links.new(mr.outputs[0], comb.inputs[i])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(tint.outputs[2], mul.inputs[6])
        nt.links.new(comb.outputs[0], mul.inputs[7])
        diff = mul
    sl = nt.nodes.new("ShaderNodeMix")
    sl.data_type, sl.blend_type = "RGBA", "MULTIPLY"
    sl.label = "spec_level"
    sl.inputs["Factor"].default_value = 1.0
    sl.inputs[7].default_value = (spec_level, spec_level, spec_level, 1.0)
    nt.links.new(s_tex.outputs["Color"], sl.inputs[6])
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type, add.blend_type = "RGBA", "ADD"
    add.inputs["Factor"].default_value = 1.0
    nt.links.new(diff.outputs[2], add.inputs[6])
    nt.links.new(sl.outputs[2], add.inputs[7])
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 1.0
    nt.links.new(add.outputs[2], emis.inputs["Color"])
    nt.links.new(emis.outputs[0], out.inputs["Surface"])
    mat["shader_model"] = "matcap_split"
    mat["spec_level"] = spec_level
    return mat
