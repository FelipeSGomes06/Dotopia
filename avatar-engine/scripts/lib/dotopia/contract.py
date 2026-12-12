"""Generic body attachment contract (Phase 2 · T02) — one schema for every body of the catalog.

A body contract gives every accessory category what it needs to attach (transform) or to be fitted
(shape-specific generation) without knowing the body's shape:
  anchors (bones), face region (eyes / expressions / gaze), slots (eyes, expression, eyewear, headwear,
  headphones, neck_front, side_left / side_right, top), keepout volumes, secondary-motion morphs and
  clearance rules. Schema: schemas/body-attachment-contract.schema.json.

Positions are written in glTF axes (Y up, +Z front, metres, relative to the 'body' bone = body centre)
like the Phase 1 attachment profile; keepouts additionally carry Blender-axes data for the pipeline.
The surface is sampled from the body's SDF (sdf_body) or analytic sphere (radial_body).
"""
from __future__ import annotations

import math

import numpy as np

from . import conform

CONTRACT_VERSION = "1.0.0-experimental"


def g(v):
    """Blender body axes -> glTF axes."""
    return [round(float(v[0]), 6), round(float(v[2]), 6), round(float(-v[1]), 6)]


def surface_along(f, direction, r_max=1.2, steps=600):
    """First surface point when marching from outside toward the body centre along -direction."""
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    t = np.linspace(r_max, 0.0, steps)
    P = d[None, :] * t[:, None]
    v = f(P)
    i = int(np.argmax(v < 0))
    a, b = P[i - 1], P[i]
    for _ in range(40):
        m = 0.5 * (a + b)
        if f(m[None])[0] > 0:
            a = m
        else:
            b = m
    return 0.5 * (a + b)


def frame_at(f, p):
    n = conform.normals(f, np.asarray(p)[None])[0]
    up = np.array([0.0, 0.0, 1.0])
    t = np.cross(up, n)
    if np.linalg.norm(t) < 1e-6:
        t = np.array([1.0, 0.0, 0.0])
    t /= np.linalg.norm(t)
    return n, t


def slot_point(f, direction, bone, fit_mode, **extra):
    p = surface_along(f, direction)
    n, t = frame_at(f, p)
    return {"bone": bone, "position": g(p), "normal": g(n), "tangent": g(t), "fit_mode": fit_mode, **extra}


def silhouette(f, plane, R, n=33, extent=1.6):
    """Upper silhouette of the body (front view: plane='xz', side view: plane='yz') in R units."""
    out = []
    for a in np.linspace(-extent, extent, n):
        ys = np.linspace(-1.5, 1.5, 241) * R
        zs = np.linspace(2.0, -0.2, 441) * R
        best = None
        for z in zs:
            if plane == "xz":
                P = np.stack([np.full_like(ys, a * R), ys, np.full_like(ys, z)], 1)
            else:
                P = np.stack([ys, np.full_like(ys, a * R), np.full_like(ys, z)], 1)
            if (f(P) < 0).any():
                best = z
                break
        if best is not None:
            out.append([round(float(a), 3), round(float(best / R), 4)])
    return out


def build(body_id, family, f, R, H, face: dict, eyes_surface: dict, pivot, fit_rms, keepouts: dict,
          secondary: dict, headphones_fit: dict, expression_contract: dict, gaze_limits=(12, 8), head_anchor=None,
          extra: dict | None = None):
    """face: {'yaw_deg', 'eye_centre_R', 'stroke_offset_R', 'lift_eye_m', 'lift_stroke_m'};
    eyes_surface: {'left': p, 'right': p} (Blender axes); keepouts: name -> dict (see keepout_ellipsoid)."""
    ez = face["eye_centre_R"][1] * R
    bridge_gap = None
    try:
        front = conform.front_surface(f, [(0.0, ez)], 0.0, face["yaw_deg"])[0]
    except ValueError:   # T03 (body_frog): no surface between the eyes at eye height (notch between the protrusions)
        el_, er_ = np.asarray(eyes_surface["left"], float), np.asarray(eyes_surface["right"], float)
        front = np.array([0.0, min(el_[1], er_[1]), ez])
        bridge_gap = {"id": "eyewear_bridge_spans_gap", "slot": "eyewear",
                      "rule": "no body surface between the eyes at eye height: the bridge spans the gap at the front-most "
                              "eye depth (glasses_anchor = that point); the eyewear generator must not project the bridge"}
    top = surface_along(f, [0, 0, 1])
    anchors_bl = {"eye_left": eyes_surface["left"], "eye_right": eyes_surface["right"], "glasses_anchor": front,
                  "head_anchor": np.array([0.0, 0.0, R]) if head_anchor is None else np.asarray(head_anchor, float),
                  "left_anchor": surface_along(f, [1, 0, 0]),
                  "right_anchor": surface_along(f, [-1, 0, 0]), "bottom_anchor": surface_along(f, [0, 0, -1])}
    anchors = {}
    for k, v in anchors_bl.items():
        n, t = frame_at(f, v)
        anchors[k] = {"position": g(v), "surface_normal": g(n), "tangent": g(t)}
    el = math.radians(-30.0)
    az_t = math.radians(78.0)
    slots = {
        "eyes": {"bones": ["eye_left", "eye_right"], "fit_mode": "shape_fit",
                 "generator": "dotopia.conform.oval_patch (source: body SDF · runtime: runtime mesh)",
                 "face_yaw_deg": face["yaw_deg"], "eye_centre_R": face["eye_centre_R"], "lift_m": face["lift_eye_m"],
                 "gaze": {"pivot_bone": "eyes_gaze", "pivot_position": g(pivot), "face_fit_rms_m": fit_rms,
                          "yaw_limit_deg": gaze_limits[0], "pitch_limit_deg": gaze_limits[1]}},
        "expression": {"bones": ["eye_left", "eye_right"], "fit_mode": "shape_fit",
                       "generator": "dotopia.conform.ribbon", "stroke_offset_R": face["stroke_offset_R"],
                       **({"stroke_scale": face["stroke_scale"]} if face.get("stroke_scale", 1.0) != 1.0 else {}),
                       "lift_m": face["lift_stroke_m"], **expression_contract},
        "eyewear": {**slot_point(f, [0, -1, ez / R], "glasses_anchor", "transform_plus_temple_fit"),
                    "bridge": g(front),
                    "temple_left": g(surface_along(f, [math.sin(az_t), -math.cos(az_t), ez / R])),
                    "temple_right": g(surface_along(f, [-math.sin(az_t), -math.cos(az_t), ez / R])),
                    "min_gap_to_face_features_m": 0.003},
        "headwear": {**slot_point(f, [0, 0, 1], "head_anchor", "shape_fit"), "crown": g(top),
                     "silhouette_front_R": silhouette(f, "xz", R), "silhouette_side_R": silhouette(f, "yz", R),
                     "keepouts": [k for k in keepouts if k.startswith("ear")]},
        "headphones": {"bone": "head_anchor", "fit_mode": "shape_fit", "generator": "dotopia.accessories.build",
                       "fit_R_blender_axes": headphones_fit, "min_gap_m": 0.002},
        "neck_front": slot_point(f, [0, -math.cos(el), math.sin(el)], "body", "transform",
                                 _doc="laço / gravata-borboleta: frente, 30° abaixo do equador"),
        "side_left": slot_point(f, [1, 0, 0.25], "left_anchor", "transform"),
        "side_right": slot_point(f, [-1, 0, 0.25], "right_anchor", "transform"),
        "top": slot_point(f, [0, 0, 1], "head_anchor", "transform", _doc="antena / coroa"),
    }
    extra = extra or {}
    for k, v in extra.get("eyes", {}).items():          # T03 optional, additive (backward compatible)
        slots["eyes"][k] = v
    for k, v in extra.get("headphones", {}).items():
        slots["headphones"][k] = v
    out = {
        "contract_version": CONTRACT_VERSION, "body": body_id, "family": family,
        "space": "positions relative to bone 'body' (body centre); glTF axes Y up, +Z front; metres; 1 m = 1 block",
        "body_center_height": H, "body_radius_R_m": R,
        "anchors": anchors, "slots": slots, "keepouts": keepouts,
        "secondary_motion": secondary,
        "clearance_rules": {"default_min_gap_m": 0.002, "intersections_forbidden": True,
                            "check_states": "rest + every combination of secondary-motion extremes",
                            "runtime_meshes_checked_against": "runtime body mesh (not the analytic surface)"},
    }
    if extra.get("face_clearance"):
        out["clearance_rules"]["face_features"] = extra["face_clearance"]
    if extra.get("restrictions") is not None:
        out["restrictions"] = extra["restrictions"]
    if bridge_gap:
        out.setdefault("restrictions", []).append(bridge_gap)
    return out


def keepout_ellipsoid(centre_bl, radii, rot):
    rot = np.asarray(rot, float)
    return {"type": "ellipsoid", "centre": g(centre_bl), "centre_m_blender": [round(float(x), 6) for x in centre_bl],
            "radii_m": [round(float(x), 6) for x in radii], "rotation_matrix": np.round(rot, 6).tolist()}
