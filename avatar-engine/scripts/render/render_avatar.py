"""Render a Phase 2 composite (source/composites/<name>.blend).

  blender -b --factory-startup <composite.blend> --python scripts/render/render_avatar.py -- --out DIR
      [--variant A|B] [--shells] [--wire] [--expr expr_neutral|expr_relaxed_closed|expr_blink]
      [--gaze YAW,PITCH] [--ears W] [--views front,left,...] [--studio camera|world]
      [--res N] [--samples N] [--turntable N] [--anim S:E:STEP] [--video NAME] [--prefix P] [--transparent]

A = source meshes + Cycles High-Key Studio materials (offline); B = runtime meshes + matcap (runtime
preview), --shells adds the experimental fur shells (B only). --studio camera (default) turns the rig
instead of the camera so every view is lit like the front view (Phase 1 'camstudio').
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "generate"))
from dotopia import matvariant, shading  # noqa: E402
import golden_sphere as gs  # noqa: E402

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None, flag=False):
    if flag:
        return name in ARGV
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


SC = bpy.context.scene
COMP = json.loads(SC["composition"])
FRAMING = json.loads(SC["framing"])
CENTRE = Vector(FRAMING["centre"])
ARM = bpy.data.objects["rig_dotopia"]
SHAPE_OBJS = [o for o in SC.objects if o.type == "MESH" and o.data.shape_keys]


def apply_variant(variant, shells, wire):
    src, rt, sh = (bpy.data.collections[n] for n in ("source", "runtime", "fur_shells"))
    src.hide_render = variant != "A"
    rt.hide_render = variant != "B"
    sh.hide_render = not (variant == "B" and shells)
    for o in SC.objects:
        if o.type == "MESH" and matvariant.has_variants(o):
            matvariant.set_variant(o, variant)   # T01: multi-slot (two-tone eyes) aware
    lp = gs.lighting_params()
    pa = gs.PARAMS["variant_a"]
    if variant == "A" and not wire:
        shading.setup_world_studio(SC, {**lp, **pa})
        shading.setup_sun(SC, {**lp, **pa}, enabled=True)
        shading.setup_softbox(SC, {**lp, **pa}, True, Vector((0.0, 0.0, gs.H)))
    else:
        shading.setup_world_flat(SC)
        shading.setup_sun(SC, {**lp, **pa}, enabled=False)
        shading.setup_softbox(SC, {**lp, **pa}, False, Vector((0.0, 0.0, gs.H)))
    if wire:
        m = wire_material()
        for o in SC.objects:
            if o.type == "MESH" and matvariant.has_variants(o):
                matvariant.set_slots(o, [m] * max(1, len(o.data.materials)))


def wire_material():
    m = shading.material_matcap("wire_preview", "#DADAE2", ROOT / "source/materials/matcap_smooth_golden.png")
    nt = m.node_tree
    emis = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeEmission")
    tint = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeMix")
    w = nt.nodes.new("ShaderNodeWireframe")
    w.use_pixel_size = True
    w.inputs["Size"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[7].default_value = (0.05, 0.06, 0.12, 1)
    nt.links.new(w.outputs[0], mix.inputs["Factor"])
    nt.links.new(tint.outputs[2], mix.inputs[6])
    nt.links.new(mix.outputs[2], emis.inputs["Color"])
    return m


def fuzzy_albedo(hexv, p):
    import numpy as np
    return p["m"] * np.asarray(shading.lin(hexv)) ** p["k"]


def add_fibres(params):
    """Promo-only short fibres (legacy particle hair) on the SOURCE body. Density/length masked to 0
    around the eyes, the closed-eye strokes and the headphone cushions so nothing is covered or pierced."""
    from mathutils.kdtree import KDTree
    import numpy as np
    body = next(o for o in bpy.data.collections["source"].objects if o.name.startswith("body_"))
    me = body.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    pts = []
    for o in bpy.data.collections["source"].objects:
        if o.name.startswith(("eyes_", "expr_", "acc_headphones_cushion")):
            v = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", v)
            pts.append(v.reshape(-1, 3))
    w = np.ones(len(co))
    if pts:
        P = np.concatenate(pts)
        kd = KDTree(len(P))
        for i, p in enumerate(P):
            kd.insert(p, i)
        kd.balance()
        d = np.array([kd.find(Vector(c))[2] for c in co])
        t = np.clip((d - 0.0015) / 0.004, 0, 1)
        w = t * t * (3 - 2 * t)                       # density: only a narrow parting at the features
        t2 = np.clip((d - 0.002) / 0.016, 0, 1)
        wl = 0.25 + 0.75 * t2 * t2 * (3 - 2 * t2)     # length: fibres shorten toward the features
    else:
        wl = w
    vg = body.vertex_groups.get("fibre_density") or body.vertex_groups.new(name="fibre_density")
    vl = body.vertex_groups.get("fibre_length") or body.vertex_groups.new(name="fibre_length")
    for i in range(len(co)):
        vg.add([i], float(w[i]), "REPLACE")
        vl.add([i], float(wl[i]), "REPLACE")
    fp = params["fibres"]
    mod = body.modifiers.new("fibres", "PARTICLE_SYSTEM")
    ps = mod.particle_system
    st = ps.settings
    st.type = "HAIR"
    st.count = fp["parents"]
    st.hair_length = fp["length_m"]
    st.emit_from = "FACE"
    st.use_even_distribution = True
    st.use_advanced_hair = True
    st.normal_factor = fp["length_m"]          # advanced hair: length = emission velocity (m)
    st.factor_random = 0.3 * fp["length_m"]
    st.child_type = "INTERPOLATED"
    st.rendered_child_count = fp["children"]
    for nm in ("child_percent", "display_child_count", "child_nbr"):  # display amount (renamed across versions)
        if hasattr(st, nm):
            setattr(st, nm, 1)
            break
    st.roughness_endpoint = fp["roughness"] * fp["length_m"]
    st.roughness_1 = 0.4 * fp["length_m"]
    st.roughness_1_size = 1.0
    st.child_length = 1.0
    st.child_length_threshold = 0.4
    st.root_radius, st.tip_radius, st.radius_scale = 1.0, 0.15, fp["radius_m"]
    st.use_close_tip = True
    st.display_step = st.render_step = 3
    # fibres: Principled Hair BSDF, direct colouring with the same fuzzy colour response (+ fibre gain)
    comp_hex = json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))
    hexv = next(c["srgb"] for c in comp_hex["colors"] if c["id"] == COMP["color"])
    alb = np.clip(fuzzy_albedo(hexv, params) * params.get("fibre_gain", 1.25), 0, 1)
    hm = bpy.data.materials.new(f"mat_fuzzy_fibres__{COMP['color']}")
    hm.use_nodes = True
    nt = hm.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hb.parametrization = "COLOR"
    hb.inputs["Color"].default_value = (*alb.tolist(), 1.0)
    for k, v in (("Roughness", 0.45), ("Radial Roughness", 0.75), ("Coat", 0.0)):
        if k in hb.inputs:
            hb.inputs[k].default_value = v
    nt.links.new(hb.outputs[0], o.inputs["Surface"])
    body.data.materials.append(hm)
    st.material = len(body.data.materials)
    ps.vertex_group_density = "fibre_density"
    ps.vertex_group_length = "fibre_length"
    if hasattr(SC, "cycles_curves"):
        SC.cycles_curves.shape = "THICK"
    return {"strands": fp["parents"] * fp["children"], "masked_vertices": int((w < 0.5).sum())}


def configure(variant, res, samples, transparent):
    SC.render.engine = "CYCLES"
    SC.cycles.device = "CPU"
    SC.cycles.samples = samples or (96 if variant == "A" else 16)
    SC.cycles.use_denoising = variant == "A"
    SC.cycles.max_bounces = int(arg("--bounces", 4))
    SC.cycles.glossy_bounces = SC.cycles.transmission_bounces = max(4, int(arg("--bounces", 4)))
    SC.cycles.transparent_max_bounces = 16
    SC.render.resolution_x = SC.render.resolution_y = res
    SC.render.resolution_percentage = 100
    SC.render.film_transparent = transparent
    SC.view_settings.view_transform = "Standard"
    SC.view_settings.look = "None"
    SC.render.image_settings.file_format = "PNG"
    SC.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    SC.render.image_settings.color_depth = "8"


LEGACY = "--legacy-before" in ARGV
BEFORE = ROOT / "previews/phase-02-avatar-system/before"


def apply_legacy(fuzzy):
    """'Before' evidence: Phase 2 T01 mat_fuzzy (archived params, detail texture and matcap)."""
    fuzzy.PARAMS.update(json.loads((BEFORE / "mat_fuzzy.params.task01.json").read_text(encoding="utf-8")))
    fuzzy.TEX_DIR = BEFORE / "textures"


def legacy_accessories():
    """T01 accessory runtime: golden smooth matcap x accessory colour (no neutral highlight)."""
    for o in SC.objects:
        if o.type == "MESH" and o.name.startswith("acc_") and "mat_B" in o:
            part = "frame" if "_frame" in o.name else "cushion"
            hexv = {"frame": "#141418", "cushion": "#1E1E23"}[part]
            m = shading.material_matcap(f"mat_hp_{part}__matcap_t01", hexv, ROOT / "source/materials/matcap_smooth_golden.png")
            o["mat_B"] = m.name


def recolor(color_id):
    """Colour-independence test: rebuild every body material from the SAME definition with another catalog
    colour (mat_smooth or mat_fuzzy; fibres and shells follow). Accessories keep their own colours."""
    from dotopia import fuzzy
    import numpy as np
    cat = json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))
    hexv = next(c["srgb"] for c in cat["colors"] if c["id"] == color_id)
    if COMP["material"] == "mat_fuzzy":
        kd = shading.view_to_world_front(fuzzy.key_dir_view(gs.lighting_params()))
        if LEGACY:
            apply_legacy(fuzzy)
        a = fuzzy.material_source(f"mat_fuzzy__{color_id}__studio", hexv, key_dir_world=kd)
        if LEGACY:  # Phase 2 T01 runtime: single matcap x albedo x detail
            b = fuzzy.material_shell(f"mat_fuzzy__{color_id}__matcap_t01", hexv, BEFORE / "matcap_fuzzy.task01.png")
        else:
            b = fuzzy.material_runtime(f"mat_fuzzy__{color_id}__matcap", hexv)
        n = fuzzy.PARAMS["shell_count"]
        for o in bpy.data.collections["fur_shells"].objects:
            i = int(o.name.split("shell")[-1])
            m = fuzzy.material_shell(f"mat_fuzzy_shell{i:02d}__{color_id}", hexv, ROOT / "source/materials/matcap_fuzzy.png",
                                     shell_layer=(i / n, fuzzy.TEX_DIR / "tex_fur_shell.png"))
            o.data.materials.clear()
            o.data.materials.append(m)
        for m in bpy.data.materials:  # promo fibres (if already added)
            if m.name.startswith("mat_fuzzy_fibres__"):
                hb = next(nd for nd in m.node_tree.nodes if nd.bl_idname == "ShaderNodeBsdfHairPrincipled")
                alb = np.clip(fuzzy_albedo(hexv, fuzzy.PARAMS) * fuzzy.PARAMS.get("fibre_gain", 1.25), 0, 1)
                hb.inputs["Color"].default_value = (*alb.tolist(), 1.0)
    else:
        pa = gs.PARAMS["variant_a"]
        a = shading.material_studio(f"mat_smooth__{color_id}__studio", hexv, pa["roughness"], pa["specular"])
        b = shading.material_matcap(f"mat_smooth__{color_id}__matcap", hexv, ROOT / "source/materials/matcap_smooth_golden.png")
    for o in SC.objects:
        if o.type == "MESH" and o.name.startswith("body_") and "mat_A" in o:
            o["mat_A"], o["mat_B"] = a.name, b.name
    COMP["color"] = color_id


def zoom(ortho, cz):
    cam = bpy.data.objects["cam_front"]
    cam.data.ortho_scale = ortho
    cam.location.z = gs.H + cz
    cam.location.x = 0.0


def set_shapes(spec):
    for item in spec.split(","):
        k, v = item.split("=")
        for o in SHAPE_OBJS:
            kb = o.data.shape_keys.key_blocks.get(k)
            if kb:
                kb.value = float(v)


def static_pose(expr, gaze, ears):
    ARM.animation_data.action = None
    gs.reset_pose(ARM)
    st = COMP["expr_state"][expr]
    for o in SHAPE_OBJS:
        k = o.data.shape_keys
        if k.animation_data:
            k.animation_data.action = None
        for kb in k.key_blocks[1:]:
            kb.value = st.get(kb.name, 0.0)
            if kb.name.endswith("_sway"):
                kb.value = ears
    if gaze:
        from dotopia import gazepose
        tabs = gazepose.tables(bpy.data.objects)
        if tabs:
            gazepose.apply(ARM, tabs, gaze[0], gaze[1], gs.H)
            if "--no-correctives" not in sys.argv:   # T02 comparison: same gaze, rigid slide only
                gazepose.apply_correctives(gazepose.correctives(bpy.data.objects), gaze[0], gaze[1])
        else:
            gs.apply_gaze(ARM.pose.bones, *gaze)
    bpy.context.view_layer.update()


def turn(cam_name=None, yaw_deg=None):
    if yaw_deg is not None:
        rot = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    else:
        rf = bpy.data.objects["cam_front"].matrix_world.to_3x3()
        rc = bpy.data.objects[cam_name].matrix_world.to_3x3()
        rot = (rf @ rc.transposed()).to_4x4()
    c = Vector((0, 0, gs.H))
    ARM.matrix_world = Matrix.Translation(c) @ rot @ Matrix.Translation(-c)
    bpy.context.view_layer.update()


def still(cam, path):
    SC.camera = bpy.data.objects[cam]
    SC.render.filepath = str(path)
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    if arg("--mask"):
        render_mask(arg("--mask"), Path(str(path)[:-4] + "_mask.png"))
    return round(time.perf_counter() - t0, 2)


def render_mask(prefix, path):
    """Coverage mask of the visible objects whose name starts with `prefix` (white emission), every other
    mesh as holdout (occlusion kept). Used for per-part image metrics (e.g. accessory shading)."""
    white = bpy.data.materials.get("_mask_white") or bpy.data.materials.new("_mask_white")
    hold = bpy.data.materials.get("_mask_holdout") or bpy.data.materials.new("_mask_holdout")
    for m, kind in ((white, "ShaderNodeEmission"), (hold, "ShaderNodeHoldout")):
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        n = nt.nodes.new(kind)
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(n.outputs[0], o.inputs["Surface"])
    saved = {}
    for o in SC.objects:
        if o.type == "MESH" and not o.hide_render:
            saved[o.name] = list(o.data.materials)
            matvariant.set_slots(o, [white if o.name.startswith(prefix) else hold] * max(1, len(o.data.materials)))
    st = (SC.render.film_transparent, SC.cycles.samples, SC.cycles.use_denoising, SC.render.filepath)
    SC.render.film_transparent, SC.cycles.samples, SC.cycles.use_denoising = False, 4, False
    w = SC.world
    SC.world = bpy.data.worlds.get("_mask_world") or bpy.data.worlds.new("_mask_world")
    SC.world.color = (0, 0, 0)
    if SC.world.node_tree:  # black background whatever the node default is
        for nd in SC.world.node_tree.nodes:
            if nd.bl_idname == "ShaderNodeBackground":
                nd.inputs["Strength"].default_value = 0.0
    SC.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    SC.world = w
    SC.render.film_transparent, SC.cycles.samples, SC.cycles.use_denoising, SC.render.filepath = st
    for n, mats in saved.items():
        matvariant.set_slots(bpy.data.objects[n], mats)


def encode_video(frames_dir: Path, out_path: Path, fps: int):
    try:
        frames = sorted(frames_dir.glob("*.png"))
        scene = bpy.data.scenes.new("encode")
        se = scene.sequence_editor_create()
        coll = se.strips if hasattr(se, "strips") else se.sequences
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
    except Exception as exc:  # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"


def main():
    out = Path(arg("--out")).resolve()
    from dotopia import outputs
    outputs.guard(out)                                   # T02: never write into sealed evidence
    out.mkdir(parents=True, exist_ok=True)
    variant = arg("--variant", "A")
    wire = arg("--wire", flag=True)
    configure(variant, int(arg("--res", 768)), int(arg("--samples", 0)), arg("--transparent", flag=True))
    if LEGACY:
        legacy_accessories()
        if not arg("--recolor") and not arg("--recolors"):
            recolor(COMP["color"])
    if arg("--recolor"):
        recolor(arg("--recolor"))
    if arg("--zoom"):
        zoom(*(float(x) for x in arg("--zoom").split(",")))
    apply_variant(variant, arg("--shells", flag=True), wire)
    prefix = arg("--prefix", "")
    timings = {}
    if arg("--fibres", flag=True) and variant == "A" and not wire and COMP["material"] == "mat_fuzzy":
        sys.path.insert(0, str(ROOT / "scripts" / "lib"))
        from dotopia import fuzzy
        if LEGACY:
            apply_legacy(fuzzy)
        timings["fibres"] = add_fibres(fuzzy.PARAMS)
    expr = arg("--expr", COMP["default_expression"])
    gaze = tuple(float(x) for x in arg("--gaze").split(",")) if arg("--gaze") else None
    ears = float(arg("--ears", 0.0))
    studio = arg("--studio", "camera")
    if arg("--anim"):
        s, e, step = (int(x) for x in arg("--anim").split(":"))
        fdir = out / f"{prefix}anim"
        fdir.mkdir(exist_ok=True)
        for f in range(s, e + 1, step):
            SC.frame_set(f)
            timings[f"f{f:04d}"] = still("cam_front" if not arg("--cam") else arg("--cam"), fdir / f"{f:04d}.png")
        if arg("--video"):
            timings["video_error"] = encode_video(fdir, out / arg("--video"), int(round(30 / step)))
    elif arg("--turntable"):
        static_pose(expr, gaze, ears)
        n = int(arg("--turntable"))
        fdir = out / f"{prefix}turntable"
        fdir.mkdir(exist_ok=True)
        for i in range(n):
            turn(yaw_deg=360.0 * i / n)
            timings[f"t{i:03d}"] = still("cam_front", fdir / f"{i:03d}.png")
        if arg("--video"):
            timings["video_error"] = encode_video(fdir, out / arg("--video"), int(arg("--fps", 24)))
    elif arg("--recolors"):
        static_pose(expr, gaze, ears)
        for c in arg("--recolors").split(","):
            recolor(c)
            apply_variant(variant, arg("--shells", flag=True), wire)
            for v in arg("--views", "front").split(","):
                timings[f"{c}_{v}"] = still(f"cam_{v}", out / f"{prefix}{c}_{v}.png")
    else:
        static_pose(expr, gaze, ears)
        if arg("--shapes"):
            set_shapes(arg("--shapes"))
        for v in arg("--views", "front").split(","):
            cam = f"cam_{v}"
            if studio == "camera" and v in ("left", "right", "back", "three_quarter", "three_quarter_r"):
                turn(cam_name=cam)
                cam = "cam_front" if not v.startswith("three") else cam
                if v.startswith("three"):
                    ARM.matrix_world = Matrix.Identity(4)
                    bpy.context.view_layer.update()
            else:
                ARM.matrix_world = Matrix.Identity(4)
            timings[v] = still(cam, out / f"{prefix}{v}.png")
            ARM.matrix_world = Matrix.Identity(4)
    (out / f"{prefix}render_info.json").write_text(json.dumps({"composition": COMP["name"], "variant": variant,
                                                               "expr": expr, "timings_s": timings}, indent=2), encoding="utf-8")
    print("RENDERED", COMP["name"], variant, json.dumps(timings)[:400])


main()
