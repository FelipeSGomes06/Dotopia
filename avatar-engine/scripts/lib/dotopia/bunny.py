"""body_bunny shape definition (sdf_body family). Pure numpy: usable inside and outside Blender.

Coordinates: body-local, metres, origin = body centre; x = character's left, y = back, z = up
(Blender axes, character faces -Y). Parameters in units of R from source/bodies/body_bunny.params.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import sdf

R = 0.5
ROOT = Path(__file__).resolve().parents[3]
PARAMS_PATH = ROOT / "source/bodies/body_bunny.params.json"


def load_params(path: Path = PARAMS_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ear_frame(ear: dict):
    """Rotation local->world: lean about the front axis (y), then tilt back about x."""
    lean = sdf.rot_matrix([0, -1, 0], ear["lean_deg"])  # + lean: top toward +x (character's left)
    back = sdf.rot_matrix([1, 0, 0], -ear.get("back_tilt_deg", 0.0))  # + tilt: top toward +y (back)
    return back @ lean


def ear_sdf(ear: dict):
    c = np.asarray(ear["centre"]) * R
    radii = np.asarray(ear["radii"]) * R
    rot = ear_frame(ear)
    return lambda p: sdf.sd_ellipsoid(p, c, radii, rot)


def body_sdf(params: dict):
    rb = np.asarray(params["body"]["radii"]) * R
    return lambda p: sdf.sd_ellipsoid(p, np.zeros(3), rb)


def bunny_sdf(params: dict):
    body = body_sdf(params)
    ears = [ear_sdf(e) for e in params["ears"].values()]
    k = params["blend_k"] * R

    def f(p):
        d = body(p)
        for e in ears:
            d = sdf.smin(d, e(p), k)
        return d
    return f


def ear_weight(params: dict, p, falloff_R=0.18):
    """0 on the body, 1 on the ear, smooth in the blend zone: per ear, for secondary-motion morphs."""
    body = body_sdf(params)(p)
    out = {}
    for name, e in params["ears"].items():
        de = ear_sdf(e)(p)
        w = np.clip(body / (falloff_R * R), 0, 1)  # distance outside the body ellipsoid
        w = w * w * (3 - 2 * w)
        others = [ear_sdf(o)(p) for n2, o in params["ears"].items() if n2 != name]
        mine = de <= np.min(others, axis=0) if others else np.ones(len(p), bool)
        out[name] = np.where(mine, w, 0.0)
    return out


def ear_pivot(params: dict, name: str):
    """Ear base: point of the ear axis on the body surface (sway pivot)."""
    e = params["ears"][name]
    c = np.asarray(e["centre"]) * R
    axis = ear_frame(e) @ np.array([0, 0, 1.0])
    # march down the axis until inside the body
    body = body_sdf(params)
    t = np.linspace(0, 2 * e["radii"][2] * R, 400)
    pts = c[None, :] - axis[None, :] * t[:, None]
    d = body(pts)
    i = int(np.argmax(d < 0))
    return pts[i], axis
