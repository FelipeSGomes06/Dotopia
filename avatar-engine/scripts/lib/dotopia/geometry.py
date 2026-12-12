"""Procedural geometry primitives for DOTOPIA bodies and eyes.

Conventions (see CLAUDE.md): Blender Z-up, character faces -Y,
character's left = +X. Lengths in Blender units (1 = 1 block).
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector


def quad_sphere_bmesh(radius: float, cuts: int) -> bmesh.types.BMesh:
    """Pole-free quad sphere: subdivided cube, equal-angle (tan) warped, projected.

    The tan warp spreads quads far more evenly than a plain normalised cube,
    and there are no poles to pinch shading on the face.
    """
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    quarter = math.pi / 4.0
    for v in bm.verts:
        p = Vector((math.tan(c * quarter) for c in v.co))
        v.co = p.normalized() * radius
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def mesh_object_from_bmesh(name: str, bm: bmesh.types.BMesh, smooth: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def surface_direction(azimuth_deg: float, elevation_deg: float) -> Vector:
    """Unit direction from body centre. azimuth 0 = front (-Y), + = character's left (+X)."""
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    return Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))


def surface_frame(center_dir: Vector) -> tuple[Vector, Vector, Vector]:
    """Orthonormal frame at a surface direction: (t_u horizontal toward +X, t_v up-tangent, n outward)."""
    n = center_dir.normalized()
    t_u = Vector((0.0, 0.0, 1.0)).cross(n).normalized()
    if t_u.x < 0:
        t_u = -t_u
    t_v = n.cross(t_u).normalized()
    if t_v.z < 0:
        t_v = -t_v
    return t_u, t_v, n


def conformed_oval_patch(
    name: str,
    radius: float,
    center_xz: tuple[float, float],
    width: float,
    height: float,
    lift: float,
    segments: int,
    rings: int,
    blink_scale: float | None = 0.07,
) -> tuple[bpy.types.Object, Vector]:
    """Single-sided low-relief oval conformed to a sphere centred at the origin (no thickness).

    The oval is defined in the FRONT orthographic projection (x right, z up), which is how the
    reference was measured: projected centre `center_xz`, projected full axes width x height.
    Every vertex is then placed on the sphere of radius (radius + lift) on the camera side (-Y),
    so the front view matches the measured ellipse exactly and the patch hugs the surface.

    If `blink_scale` is given a shape key 'blink' is added: in the eye's local frame (t_u, t_v, n at
    the eye centre) the t_v coordinate is scaled by blink_scale and every vertex re-projected onto the
    sphere -> the eye closes along its LOCAL vertical axis, centre fixed, never leaving the surface.
    Returns (object, eye_centre_on_surface).
    """
    rl = radius + lift
    cx, cz = center_xz

    def on_sphere(x, z):
        return Vector((x, -math.sqrt(max(rl * rl - x * x - z * z, 0.0)), z))

    bm = bmesh.new()
    centre = bm.verts.new(on_sphere(cx, cz))
    rows = []
    for r in range(1, rings + 1):
        f = (r / rings) ** 0.85  # slightly denser rings toward the rim -> smooth outline
        row = []
        for s in range(segments):
            a = 2.0 * math.pi * s / segments
            row.append(bm.verts.new(on_sphere(cx + math.cos(a) * width * 0.5 * f, cz + math.sin(a) * height * 0.5 * f)))
        rows.append(row)
    for s in range(segments):
        bm.faces.new((centre, rows[0][s], rows[0][(s + 1) % segments]))
    for r in range(rings - 1):
        a_row, b_row = rows[r], rows[r + 1]
        for s in range(segments):
            n_ = (s + 1) % segments
            bm.faces.new((a_row[s], b_row[s], b_row[n_], a_row[n_]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    eye_centre = Vector(centre.co)
    bm.normal_update()
    if bm.faces[0].normal.dot(eye_centre) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    obj = mesh_object_from_bmesh(name, bm, smooth=True)

    surface_centre = eye_centre.normalized() * radius
    if blink_scale is not None:
        t_u, t_v, n = surface_frame(eye_centre)
        obj.shape_key_add(name="Basis", from_mix=False)
        key = obj.shape_key_add(name="blink", from_mix=False)
        base = eye_centre.normalized() * rl
        for i, v in enumerate(obj.data.vertices):
            d = v.co - base
            u, vv, w = d.dot(t_u), d.dot(t_v), d.dot(n)
            p = base + t_u * u + t_v * (vv * blink_scale) + n * w
            key.data[i].co = p.normalized() * rl
    return obj, surface_centre


def oval_shell_on_sphere(
    name: str,
    body_radius: float,
    azimuth_deg: float,
    elevation_deg: float,
    width: float,
    height: float,
    lift: float,
    thickness: float,
    segments: int = 48,
    rings: int = 6,
) -> bpy.types.Object:
    """Thin oval shell conforming to a sphere of `body_radius`.

    width/height are the projected sizes (front orthographic view).
    The disc is built in the tangent plane at the eye centre and every
    vertex is re-projected onto the sphere (radius + lift), so the eye
    follows the curvature exactly. A Solidify modifier adds real thickness
    (pushed inward so the eye reads as painted on, not stuck on).
    """
    centre = surface_direction(azimuth_deg, elevation_deg)
    up = Vector((0.0, 0.0, 1.0))
    t_u = up.cross(centre).normalized()  # horizontal tangent
    if t_u.dot(Vector((1.0, 0.0, 0.0))) < 0:  # keep +u toward +X (viewer's right in front view)
        t_u = -t_u
    t_v = centre.cross(t_u).normalized()
    if t_v.z < 0:
        t_v = -t_v

    bm = bmesh.new()
    centre_vert = bm.verts.new(centre * (body_radius + lift))
    ring_verts = []
    for r in range(1, rings + 1):
        f = r / rings
        row = []
        for s in range(segments):
            a = 2.0 * math.pi * s / segments
            u = math.cos(a) * width * 0.5 * f
            v = math.sin(a) * height * 0.5 * f
            p = (centre * body_radius + t_u * u + t_v * v).normalized() * (body_radius + lift)
            row.append(bm.verts.new(p))
        ring_verts.append(row)
    for s in range(segments):  # centre fan
        bm.faces.new((centre_vert, ring_verts[0][s], ring_verts[0][(s + 1) % segments]))
    for r in range(rings - 1):  # quad rings
        a_row, b_row = ring_verts[r], ring_verts[r + 1]
        for s in range(segments):
            n = (s + 1) % segments
            bm.faces.new((a_row[s], b_row[s], b_row[n], a_row[n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # make normals point outward from body centre
    if bm.faces[0].normal.dot(centre) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    obj = mesh_object_from_bmesh(name, bm, smooth=True)
    solid = obj.modifiers.new("shell_thickness", "SOLIDIFY")
    solid.thickness = thickness
    solid.offset = -1.0
    solid.use_even_offset = True
    return obj
