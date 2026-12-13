"""Phase 3 · T02 — surface-quality inspection renders (no geometry change).

  blender -b --factory-startup --python scripts/render/render_surface_inspection.py -- OUT_DIR body [body ...]

Per body, source AND runtime mesh (source/bodies/body_<k>.blend), two looks:
  zebra : mirror material (roughness 0) reflecting an environment of horizontal black/white bands -> creases and
          curvature discontinuities show up as kinks / sudden width changes of the reflected stripes (classic
          class-A surface check)
  rake  : white diffuse + soft glossy, one raking light at 80 deg from the view direction -> shading steps / valleys
Views: front, three_quarter, side, top, grazing (camera 78 deg off the front axis, at face height).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  job lock
from dotopia import outputs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = outputs.out_dir(Path(argv[0]).resolve())
KEYS = argv[1:]
VIEWS = {"front": (0.0, 0.0), "three_quarter": (35.0, 8.0), "side": (90.0, 0.0), "top": (0.0, 89.0), "grazing": (78.0, 2.0)}


def world_zebra():
    w = bpy.data.worlds.new("zebra")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 7.0
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "FRACT"
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.5
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mul.inputs[0])
    nt.links.new(mul.outputs[0], fr.inputs[0])
    nt.links.new(fr.outputs[0], gt.inputs[0])
    nt.links.new(gt.outputs[0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


def world_dark():
    w = bpy.data.worlds.new("dark")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.025, 1)
    return w


def mat(name, rough, metallic, base=(0.8, 0.8, 0.8, 1)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = base
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    return m


def main():
    SC = bpy.context.scene
    for key in KEYS:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / f"source/bodies/body_{key}.blend"))
        SC = bpy.context.scene
        SC.render.engine = "CYCLES"
        SC.cycles.device = "CPU"
        SC.cycles.samples = 24
        SC.cycles.use_denoising = False
        SC.render.resolution_x = SC.render.resolution_y = 384
        SC.view_settings.view_transform = "Standard"
        SC.render.image_settings.file_format = "PNG"
        meshes = {o.name: o for o in SC.objects if o.type == "MESH" and o.name.startswith("body_")}
        zebra, rake = mat("zebra", 0.0, 1.0, (1, 1, 1, 1)), mat("rake", 0.35, 0.0)
        wz, wd = world_zebra(), world_dark()
        cd = bpy.data.cameras.new("insp")
        cd.lens = 85
        cam = bpy.data.objects.new("insp", cd)
        SC.collection.objects.link(cam)
        SC.camera = cam
        ld = bpy.data.lights.new("rake", "SUN")
        ld.energy = 4.0
        ld.angle = math.radians(3)
        light = bpy.data.objects.new("rake", ld)
        SC.collection.objects.link(light)
        for mname, o in meshes.items():
            if mname.endswith("_golden"):
                continue
            for other in meshes.values():
                other.hide_render = other is not o
            c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
            for look in ("zebra", "rake"):
                o.data.materials.clear()
                o.data.materials.append(zebra if look == "zebra" else rake)
                SC.world = wz if look == "zebra" else wd
                light.hide_render = look == "zebra"
                for vname, (az, el) in VIEWS.items():
                    a, e = math.radians(az), math.radians(el)
                    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
                    cam.location = c + d * 3.2
                    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
                    la = a + math.radians(80)
                    light.rotation_euler = (Vector((0, 0, 0)) - Vector((math.sin(la), -math.cos(la), 0.25))).to_track_quat("-Z", "Y").to_euler()
                    rt = "runtime" if mname.endswith("_rt") else "source"
                    SC.render.filepath = str(OUT / f"{key}_{rt}_{look}_{vname}.png")
                    bpy.ops.render.render(write_still=True)
        print("SURFACE_INSPECTION", key, len(meshes), flush=True)


main()
