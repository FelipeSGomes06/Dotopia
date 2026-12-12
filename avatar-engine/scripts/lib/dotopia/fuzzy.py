"""mat_fuzzy (Phase 2): source material, runtime fallback and experimental fur shells.

Colour independence: every variant takes the palette colour (`color_*` sRGB hex) as its only colour
input and applies the same fuzzy colour response  albedo = m * lin(tint) ** k  (fibres self-shadow:
darker, slightly more saturated; white stays neutral). Geometry independence: textures are mapped
with a per-face cube projection at a fixed world density (no per-body UV unwrap, no painted maps).

Variants
  source   (Cycles, offline): Principled with sheen, micro colour variation, fine bump, soft rim
           (+ optional promo fibres, render only).
  runtime  (conservative, DEFAULT): shared "matcap split" shader (shading.material_matcap_split):
           D_fuzzy(n) * albedo * detail + S_fuzzy(n) * spec_level  -> 2 matcaps + 1 tiling grey map.
  shells   (experimental, OPTIONAL, frozen since Phase 2 T01): legacy matcap_fuzzy.png + N alpha-tested
           shells along the normal; needs alpha test, extra draw calls and N x the body triangles.
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
import numpy as np

from . import color, imageops, shading

ROOT = Path(__file__).resolve().parents[3]
TEX_DIR = ROOT / "source/materials/textures"
PARAMS = {
    "k": 1.0, "m": 0.84, "fibre_gain": 1.2,               # colour response (T02 iter-02: m 0.72 -> 0.84)
    "tile_m": 0.5,                    # texture period in metres (512 px -> ~1 mm / px)
    "detail_amp": 0.15,               # source (T01 0.2): +- value variation from the detail map (x2.9 in the node)
    "detail_amp_runtime": 0.12,       # runtime: +- multiplier on the diffuse term (T02: was +-0.58)
    "detail_fine_grain": 0.0,         # weight of the 60-200 cycles/tile grain (T01: 0.3) -> no aliasing grain
    "detail_fibre_weight": 0.35,      # weight of the fibre strokes (T01: 0.6)
    "bump_strength": 0.45, "bump_distance": 0.004,
    "roughness": 1.0, "specular": 0.15,
    "sheen_weight": 0.6, "sheen_roughness": 0.4, "sheen_tint_mix": 0.55,
    "rim_lift": 0.08, "rim_power": 2.5,
    # fibre self-shadowing (directional occlusion): multiplier mix(occ_min, 1, smoothstep(lo, hi, n.L_key))
    "occ_min": 0.82, "occ_lo": -0.35, "occ_hi": 0.85,     # T02 iter-02: softer source occlusion (T01: 0.55)
    "matcap_wrap": 0.35, "matcap_highlight": 0.22, "matcap_rim": 0.04,   # legacy matcap_fuzzy.png (shells)
    # runtime matcap split (T02): diffuse with less wrap (rounder volume), softer occlusion, neutral sheen
    "rt_wrap": 0.06, "rt_occ_min": 0.62, "rt_rim": 0.05, "rt_spec_level": 0.12,   # iter-02
    "rt_spec": {"p": 5.0, "lobe": 0.30, "blob": 0.55, "blob_soft": 1.9, "rim": 0.35, "rim_power": 2.6},
    "shell_count": 6, "shell_length_m": 0.012,
    # T02 iter-01: shorter, thinner, sparser promo fibres (T01: 30000 x 7, 11 mm, r 0.6 mm, gain 1.5)
    "fibres": {"parents": 24000, "children": 5, "length_m": 0.007, "radius_m": 0.0004, "roughness": 0.35},
}


def key_dir_view(lighting):
    L = np.asarray(lighting["L"], float)
    return L / np.linalg.norm(L)


def occlusion(ndotl, p=PARAMS):
    t = np.clip((ndotl - p["occ_lo"]) / (p["occ_hi"] - p["occ_lo"]), 0, 1)
    t = t * t * (3 - 2 * t)
    return p["occ_min"] + (1 - p["occ_min"]) * t


def albedo(tint_hex, p=PARAMS):
    return p["m"] * np.asarray(shading.lin(tint_hex)) ** p["k"]


# ------------------------------------------------------------------------------------- textures

def _band_noise(n, lo, hi, rng):
    """Tileable band-pass noise (FFT), zero mean unit std."""
    w = rng.standard_normal((n, n))
    F = np.fft.fft2(w)
    fy = np.fft.fftfreq(n)[:, None] * n
    fx = np.fft.fftfreq(n)[None, :] * n
    r = np.hypot(fx, fy)
    F *= np.exp(-((np.log(np.maximum(r, 1e-6)) - math.log(math.sqrt(lo * hi))) ** 2) / (2 * (math.log(hi / lo) / 2) ** 2))
    F[0, 0] = 0
    out = np.real(np.fft.ifft2(F))
    return out / out.std()


def _fibres(n, count, length_px, rng, width=1.0):
    """Short random strokes with wrap-around (tileable), signed intensities."""
    img = np.zeros((n, n))
    ys, xs = rng.uniform(0, n, count), rng.uniform(0, n, count)
    ang = rng.uniform(0, math.pi, count)
    ln = rng.uniform(*length_px, count)
    val = rng.choice([-1.0, 1.0], count) * rng.uniform(0.4, 1.0, count)
    steps = int(math.ceil(max(length_px))) * 2
    for t in np.linspace(-0.5, 0.5, steps):
        px = (xs + np.cos(ang) * ln * t) % n
        py = (ys + np.sin(ang) * ln * t) % n
        np.add.at(img, (py.astype(int), px.astype(int)), val * (1 - abs(t) * 1.2))
    # soften by one pixel (wrap)
    k = img + 0.5 * (np.roll(img, 1, 0) + np.roll(img, -1, 0) + np.roll(img, 1, 1) + np.roll(img, -1, 1))
    return k / max(k.std(), 1e-9)


def make_textures(size=512, seed=7):
    """tex_fuzzy_detail.png (grayscale, mean 0.5) and tex_fur_shell.png (strand height, 0 = no strand)."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    # tufts (1.5-4 cm), fibre strokes (5-14 mm) and fine grain, over a 0.5 m tile
    d = (0.55 * _band_noise(size, 12, 34, rng) + PARAMS["detail_fine_grain"] * _band_noise(size, 60, 200, rng)
         + PARAMS["detail_fibre_weight"] * _fibres(size, 9000, (5, 14), rng))
    d = d / d.std()
    detail = np.clip(0.5 + 0.17 * d, 0, 1)
    imageops.save_png(np.repeat(detail[..., None], 3, 2), TEX_DIR / "tex_fuzzy_detail.png", name="tex_tmp")
    # fur shell strands: jittered grid of 1-2 px dots, each with a random height (taper)
    shell = np.zeros((size, size))
    cell = 3
    gy, gx = np.mgrid[0:size:cell, 0:size:cell]
    py = (gy + rng.uniform(0, cell, gy.shape)).astype(int) % size
    px = (gx + rng.uniform(0, cell, gx.shape)).astype(int) % size
    h = np.clip(rng.normal(0.72, 0.2, gy.shape), 0.25, 1.0)
    for dy, dx, wgt in ((0, 0, 1.0), (1, 0, 0.8), (0, 1, 0.8), (1, 1, 0.6)):
        np.maximum.at(shell, ((py + dy) % size, (px + dx) % size), h * wgt)
    imageops.save_png(np.repeat(shell[..., None], 3, 2), TEX_DIR / "tex_fur_shell.png", name="tex_tmp2")
    return {"detail": TEX_DIR / "tex_fuzzy_detail.png", "shell": TEX_DIR / "tex_fur_shell.png",
            "detail_stats": {"mean": float(detail.mean()), "std": float(detail.std())},
            "shell_coverage": float((shell > 0).mean())}


def make_matcap_split(lighting: dict, d_path: Path, s_path: Path, p=PARAMS, size=512):
    """Runtime fuzzy matcaps (T02): D = measured light, low wrap, soft directional occlusion; S = neutral sheen."""
    L = np.asarray(lighting["L"], float)
    L /= np.linalg.norm(L)
    A, B, D = (np.asarray(lighting[k], float) for k in ("A", "B", "D"))
    w = p["rt_wrap"]
    q = {**p, "occ_min": p["rt_occ_min"]}

    def diffuse(n):
        lam = np.clip((n @ L + w) / (1 + w), 0, None)[..., None]
        rim = (1.0 - n[..., 2])[..., None]
        return (A + B * lam + D * rim + p["rt_rim"] * rim ** p["rim_power"]) * occlusion(n @ L, q)[..., None]
    return shading.matcap_split_images(lighting, d_path, s_path, p["rt_spec"], size, diffuse_fn=diffuse)


def make_matcap(lighting: dict, path: Path, p=PARAMS, size=512):
    """Legacy fuzzy matcap (T01; still used by the experimental shells)."""
    g = (np.arange(size) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(g, -g)
    r = np.sqrt(x * x + y * y)
    s = np.where(r > 0.999, 0.999 / np.maximum(r, 1e-9), 1.0)
    x, y = x * s, y * s
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    n = np.stack([x, y, z], -1)
    L = np.asarray(lighting["L"], float)
    L /= np.linalg.norm(L)
    A, B, D = (np.asarray(lighting[k], float) for k in ("A", "B", "D"))
    w = p["matcap_wrap"]
    lam = np.clip((n @ L + w) / (1 + w), 0, None)[..., None]
    rim = (1.0 - z)[..., None]
    out = (A + B * lam + D * rim + p["matcap_rim"] * rim ** p["rim_power"]) * occlusion(n @ L, p)[..., None]
    blob = lighting.get("highlight_blob")
    if blob:
        c, s_ = math.cos(math.radians(blob["angle_deg"])), math.sin(math.radians(blob["angle_deg"]))
        dx, dy = x - blob["x0"], y - blob["y0"]
        u, v = dx * c + dy * s_, -dx * s_ + dy * c
        gb = np.exp(-0.5 * ((u / (blob["sigma_long"] * 1.6)) ** 2 + (v / (blob["sigma_short"] * 1.6)) ** 2))
        out = out + gb[..., None] * np.asarray(blob["color"]) * p["matcap_highlight"]
    imageops.save_png(color.linear_to_srgb(np.clip(out, 0, 1)), path, name="matcap_fz_tmp")
    return path


# ------------------------------------------------------------------------------------------ UVs

def box_uv(obj, tile_m=PARAMS["tile_m"], name="UVMap"):
    """Per-face cube projection at a fixed world density (u, v in tiles). Deterministic, no operators."""
    me = obj.data
    uv = me.uv_layers.get(name) or me.uv_layers.new(name=name)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    nrm = np.empty(len(me.polygons) * 3)
    me.polygons.foreach_get("normal", nrm)
    nrm = nrm.reshape(-1, 3)
    li = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", li)
    lp = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("loop_start", lp)
    lt = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("loop_total", lt)
    face_of_loop = np.repeat(np.arange(len(me.polygons)), lt)
    axis = np.abs(nrm).argmax(1)[face_of_loop]
    p = co[li] / tile_m
    u = np.where(axis == 0, p[:, 1], p[:, 0])
    v = np.where(axis == 2, p[:, 1], p[:, 2])
    uv.data.foreach_set("uv", np.stack([u, v], 1).ravel())
    return uv


# ------------------------------------------------------------------------------------ materials

def _img(path, colorspace="Non-Color"):
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _detail_nodes(nt, tex_path, p):
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "UVMap"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _img(tex_path)
    tex.interpolation = "Cubic"
    nt.links.new(uvn.outputs[0], tex.inputs[0])
    # value multiplier 1 + amp * (2 d - 1)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1 - p["detail_amp"] * 2.9, 1 + p["detail_amp"] * 2.9
    nt.links.new(tex.outputs["Color"], mr.inputs["Value"])
    return tex, mr


def material_source(name, tint_hex, p=PARAMS, key_dir_world=None):
    alb = albedo(tint_hex, p)
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    bsdf = shading._principled(mat, {"Roughness": p["roughness"], "Specular IOR Level": p["specular"],
                                     "Sheen Weight": p["sheen_weight"], "Sheen Roughness": p["sheen_roughness"],
                                     "Coat Weight": 0.0, "Metallic": 0.0})
    nt = mat.node_tree
    tex, mr = _detail_nodes(nt, TEX_DIR / "tex_fuzzy_detail.png", p)
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    mul.inputs[6].default_value = (*alb.tolist(), 1.0)
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(mr.outputs[0], comb.inputs[i])
    nt.links.new(comb.outputs[0], mul.inputs[7])
    if key_dir_world is not None:  # fibre self-shadowing toward the key light's far side
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = tuple(key_dir_world)
        nt.links.new(geo.outputs["Normal"], dot.inputs[0])
        sm = nt.nodes.new("ShaderNodeMapRange")
        sm.interpolation_type = "SMOOTHSTEP"
        sm.inputs["From Min"].default_value, sm.inputs["From Max"].default_value = p["occ_lo"], p["occ_hi"]
        sm.inputs["To Min"].default_value, sm.inputs["To Max"].default_value = p["occ_min"], 1.0
        nt.links.new(dot.outputs["Value"], sm.inputs["Value"])
        occ = nt.nodes.new("ShaderNodeMix")
        occ.data_type, occ.blend_type = "RGBA", "MULTIPLY"
        occ.inputs["Factor"].default_value = 1.0
        oc = nt.nodes.new("ShaderNodeCombineColor")
        for i in range(3):
            nt.links.new(sm.outputs[0], oc.inputs[i])
        nt.links.new(mul.outputs[2], occ.inputs[6])
        nt.links.new(oc.outputs[0], occ.inputs[7])
        mul = occ
    # soft rim: fibre tips at grazing angles read slightly lighter
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = p["rim_power"]
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    sc = nt.nodes.new("ShaderNodeMath")
    sc.operation = "MULTIPLY"
    sc.inputs[1].default_value = p["rim_lift"] * 4
    nt.links.new(pw.outputs[0], sc.inputs[0])
    rim = nt.nodes.new("ShaderNodeMix")
    rim.data_type, rim.blend_type = "RGBA", "SCREEN"
    nt.links.new(sc.outputs[0], rim.inputs["Factor"])
    nt.links.new(mul.outputs[2], rim.inputs[6])
    rim.inputs[7].default_value = (*(np.clip(alb * 1.6 + 0.04, 0, 1)).tolist(), 1.0)
    nt.links.new(rim.outputs[2], bsdf.inputs["Base Color"])
    st = np.asarray(alb) / max(alb.max(), 1e-6)
    sheen = (1 - p["sheen_tint_mix"]) + p["sheen_tint_mix"] * st
    bsdf.inputs["Sheen Tint"].default_value = (*sheen.tolist(), 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = p["bump_strength"]
    bump.inputs["Distance"].default_value = p["bump_distance"]
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


MATCAP_D = ROOT / "source/materials/matcap_fuzzy_diffuse.png"
MATCAP_S = ROOT / "source/materials/matcap_fuzzy_highlight.png"


def material_runtime(name, tint_hex, p=PARAMS):
    """Default runtime mat_fuzzy (T02): shared matcap split shader; colour enters only through the albedo."""
    assert abs(p["k"] - 1.0) < 1e-9, "matcap split takes albedo = m * lin(swatch) (k = 1)"
    return shading.material_matcap_split(name, tint_hex, MATCAP_D, MATCAP_S, p["rt_spec_level"], albedo_scale=p["m"],
                                         detail=(TEX_DIR / "tex_fuzzy_detail.png", p["detail_amp_runtime"]))


def material_shell(name, tint_hex, matcap_path, p=PARAMS, shell_layer=None):
    """Legacy matcap fuzzy (T01) — kept only for the OPTIONAL experimental fur shells."""
    alb = albedo(tint_hex, p)
    mat = shading.material_matcap(name, "#FFFFFF", matcap_path)
    nt = mat.node_tree
    tint = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeMix")
    emis = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeEmission")
    out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    tex, mr = _detail_nodes(nt, TEX_DIR / "tex_fuzzy_detail.png", p)
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(mr.outputs[0], m2.inputs[0])
    m2.inputs[1].default_value = 1.0
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        nt.links.new(m2.outputs[0], comb.inputs[i])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(tint.outputs[2], mul.inputs[6])
    nt.links.new(comb.outputs[0], mul.inputs[7])
    tint.inputs[7].default_value = (*alb.tolist(), 1.0)
    nt.links.new(mul.outputs[2], emis.inputs["Color"])
    if shell_layer is not None:
        t, shell_path = shell_layer
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = "UVMap"
        st = nt.nodes.new("ShaderNodeTexImage")
        st.image = _img(shell_path)
        st.interpolation = "Closest"
        nt.links.new(uvn.outputs[0], st.inputs[0])
        # strand height x feature mask (fur_mask colour attribute: 0 at eyes/strokes/cushions -> no fur there)
        att = nt.nodes.new("ShaderNodeAttribute")
        att.attribute_name = "fur_mask"
        att.attribute_type = "GEOMETRY"
        mm = nt.nodes.new("ShaderNodeMath")
        mm.operation = "MULTIPLY"
        nt.links.new(st.outputs["Color"], mm.inputs[0])
        nt.links.new(att.outputs["Fac"], mm.inputs[1])
        cmp_ = nt.nodes.new("ShaderNodeMath")
        cmp_.operation = "GREATER_THAN"
        cmp_.inputs[1].default_value = t
        nt.links.new(mm.outputs[0], cmp_.inputs[0])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(cmp_.outputs[0], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(emis.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        # shells darken toward the root (cheap occlusion): emission scaled by 0.75 + 0.25 t
        m2.inputs[1].default_value = 0.78 + 0.3 * t
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"  # alpha test semantics for real-time engines
    return mat


def write_fur_mask(body_obj, feature_points, d0=0.007, ramp=0.016):
    """Point colour attribute 'fur_mask' (grey): smoothstep of the distance to facial features / cushions."""
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    me = body_obj.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    w = np.ones(len(co))
    if len(feature_points):
        kd = KDTree(len(feature_points))
        for i, q in enumerate(feature_points):
            kd.insert(Vector(q), i)
        kd.balance()
        d = np.array([kd.find(Vector(c))[2] for c in co])
        t = np.clip((d - d0) / ramp, 0, 1)
        w = t * t * (3 - 2 * t)
    attr = me.color_attributes.get("fur_mask") or me.color_attributes.new("fur_mask", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.repeat(w[:, None], 4, 1).astype(np.float32).ravel())
    return w


def make_shells(body_obj, mats_by_layer, p=PARAMS, name_prefix=None):
    """N copies of the body mesh pushed along the vertex normals (fur shells)."""
    out = []
    n = p["shell_count"]
    me0 = body_obj.data
    co = np.empty(len(me0.vertices) * 3)
    me0.vertices.foreach_get("co", co)
    nr = np.empty(len(me0.vertices) * 3)
    me0.vertices.foreach_get("normal", nr)
    co, nr = co.reshape(-1, 3), nr.reshape(-1, 3)
    for i in range(1, n + 1):
        t = i / n
        me = me0.copy()
        me.name = f"{name_prefix or body_obj.name}_shell{i:02d}"
        off = nr * p["shell_length_m"] * t
        me.vertices.foreach_set("co", (co + off).ravel())
        if me.shape_keys:  # morph targets (ear sway) follow: every key block gets the same offset
            for kb in me.shape_keys.key_blocks:
                kc = np.empty(len(me.vertices) * 3)
                kb.data.foreach_get("co", kc)
                kb.data.foreach_set("co", (kc.reshape(-1, 3) + off).ravel())
        me.materials.clear()
        me.materials.append(mats_by_layer[i - 1])
        ob = bpy.data.objects.new(me.name, me)
        for c in body_obj.users_collection:
            c.objects.link(ob)
        ob.matrix_world = body_obj.matrix_world.copy()
        out.append(ob)
    return out
