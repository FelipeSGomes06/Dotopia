"""Universal semantic rig (contract: docs/architecture/renderer-integration-contract.md §2).

Phase 1 revision (ADR-0003 review): gaze and blink pivots are separate.
  face > eyes_gaze (pivot at body centre: rotating it slides both eyes over the surface)
       > eye_left / eye_right (blink pivots at each eye centre; local Y = surface up-tangent,
         local Z = surface normal, so blink/roll happen in the eye's own frame)
"""
from __future__ import annotations

import bpy
from mathutils import Vector

# bone -> parent (None = armature root). Order matters: parents first.
SEMANTIC_BONES: list[tuple[str, str | None]] = [
    ("root", None),
    ("hover", "root"),
    ("body_motion", "hover"),
    ("body", "body_motion"),
    ("face", "body"),
    ("eyes_gaze", "face"),
    ("eye_left", "eyes_gaze"),
    ("eye_right", "eyes_gaze"),
    ("glasses_anchor", "face"),
    ("head_anchor", "body"),
    ("left_anchor", "body"),
    ("right_anchor", "body"),
    ("bottom_anchor", "body"),
    ("secondary_motion", "body"),
]
CENTRE_BONES = {"hover", "body_motion", "body", "face", "eyes_gaze", "secondary_motion"}


def build_semantic_rig(name: str, body_center_height: float, anchors: dict[str, Vector],
                       frames: dict[str, tuple[Vector, Vector]] | None = None,
                       bone_len: float = 0.1, heads: dict[str, Vector] | None = None) -> bpy.types.Object:
    """Create the armature.

    anchors: bone -> head position relative to the body centre.
    frames:  optional bone -> (y_axis, z_axis) to orient a bone (e.g. eye: up-tangent, normal).
             Bones without a frame point +Z (bone Y = world up).
    root sits at the entity origin (floor); centre bones sit at the body centre.
    """
    frames = frames or {}
    arm = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    centre = Vector((0.0, 0.0, body_center_height))
    edit = {}
    for bone, parent in SEMANTIC_BONES:
        eb = arm.edit_bones.new(bone)
        if heads and bone in heads:  # Phase 2: shape-specific pivots (e.g. eyes_gaze at the face-fit centre)
            head = centre + heads[bone]
        elif bone == "root":
            head = Vector((0.0, 0.0, 0.0))
        elif bone in CENTRE_BONES:
            head = centre.copy()
        else:
            head = centre + anchors.get(bone, Vector())
        eb.head = head
        if bone in frames:
            y_axis, z_axis = frames[bone]
            eb.tail = head + y_axis.normalized() * bone_len * 0.5
            eb.align_roll(z_axis)
        else:
            eb.tail = head + Vector((0.0, 0.0, bone_len))
        if parent:
            eb.parent = edit[parent]
            eb.use_connect = False
        edit[bone] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def parent_to_bone(child: bpy.types.Object, armature: bpy.types.Object, bone: str) -> None:
    """Rigid attachment (ADR-0002): keep world transform, follow bone."""
    world = child.matrix_world.copy()
    child.parent = armature
    child.parent_type = "BONE"
    child.parent_bone = bone
    bpy.context.view_layer.update()
    child.matrix_world = world
