"""Reusable accessory clearance checks (Phase 2 · T02) — used by the production iteration loop
(scripts/validate/check_clearance.py, run after every composition build) and by validate_avatar.py.

Every accessory part is tested against the body surface (analytic SDF for source meshes, MeshSDF for
runtime meshes) and against the body's keepout volumes from its attachment contract, at the rest pose
AND at the extremes of every secondary-motion morph declared by the contract.
"""
from __future__ import annotations

import itertools

import numpy as np

from . import sdf


def keepout_fields(contract: dict, R: float):
    """contract keepouts -> {name: f(P)} in body space (Blender axes, metres)."""
    out = {}
    for name, k in contract.get("keepouts", {}).items():
        if k["type"] == "ellipsoid":
            c = np.asarray(k["centre_m_blender"], float)
            r = np.asarray(k["radii_m"], float)
            rot = np.asarray(k["rotation_matrix"], float)
            out[name] = (lambda c, r, rot: (lambda P: sdf.sd_ellipsoid(P, c, r, rot)))(c, r, rot)
    return out


def min_distance(points, field):
    d = field(np.asarray(points, float))
    return float(d.min()), int(np.argmin(d))


def check_part(name, points, body_field, min_gap, keepouts=None, contact=False, tol=0.0005):
    """contact=True: the part is meant to sit at exactly min_gap (cushions) -> min must be min_gap - tol;
    otherwise min must be >= min_gap - tol."""
    m, _ = min_distance(points, body_field)
    res = {"min_m": round(m, 6), "required_m": min_gap, "ok": m >= min_gap - tol}
    for kn, kf in (keepouts or {}).items():
        km, _ = min_distance(points, kf)
        res[f"keepout_{kn}_m"] = round(km, 6)
        res["ok"] = res["ok"] and km >= 0.0
    res["part"] = name
    return res


def sway_states(morphs, values=(0.0, 0.44)):
    """All combinations of secondary-motion morph extremes."""
    return [dict(zip(morphs, combo)) for combo in itertools.product(values, repeat=len(morphs))]


def body_source_field(key: str, R: float = 0.5):
    """Analytic surface of a body family (source meshes are fitted to it)."""
    if key == "sphere":
        return lambda P: np.linalg.norm(np.asarray(P, float), axis=1) - R
    if key == "bunny":
        from . import bunny
        return bunny.bunny_sdf(bunny.load_params())
    from . import bodies
    if key in bodies.NEW_BODIES:
        return bodies.field(key)
    raise KeyError(f"no analytic field for body '{key}'")


def check_composition(key: str, contract: dict, R: float = 0.5, cushion_gap: float = 0.0015,
                      default_gap: float | None = None) -> dict:
    """Clearance of every accessory part of the OPEN composition (bpy scene) against its body.

    Source parts -> analytic body field; runtime parts (`*_rt`) -> the runtime body MESH; both re-checked
    at every combination of the contract's secondary-motion extremes (evaluated, deformed body mesh).
    Non-contact parts must also stay outside the contract keepouts. Mesh coordinates of bodies and
    accessories share the body-local frame (ADR-0002), so no transforms are involved."""
    import bpy
    from .meshsdf import MeshSDF
    gap = default_gap if default_gap is not None else contract.get("clearance_rules", {}).get("default_min_gap_m", 0.002)
    kos = keepout_fields(contract, R)
    f_src = body_source_field(key, R)
    parts = {o.name: o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("acc_")}
    morphs = contract.get("secondary_motion", {}).get("morphs") or []
    hi = (contract.get("secondary_motion", {}).get("weight_range") or [0.0, 0.44])[1]
    states = sway_states(morphs, (0.0, hi)) if morphs else [{}]
    res = {}
    for st in states:
        for rt in (False, True):
            bo = bpy.data.objects[f"body_{key}_rt" if rt else f"body_{key}"]
            keys = bo.data.shape_keys
            if st and keys:
                for k, v in st.items():
                    if k in keys.key_blocks:
                        keys.key_blocks[k].value = v
            if rt or any(st.values()):
                deps = bpy.context.evaluated_depsgraph_get()
                ev = bo.evaluated_get(deps)
                me = ev.to_mesh()
                field = MeshSDF([v.co[:] for v in me.vertices], [list(p.vertices) for p in me.polygons])
                ev.to_mesh_clear()
            else:
                field = f_src
            for n, o in parts.items():
                if n.endswith("_rt") != rt:
                    continue
                co = np.empty(len(o.data.vertices) * 3)
                o.data.vertices.foreach_get("co", co)
                cushion = "cushion" in n
                r = check_part(n, co.reshape(-1, 3), field, cushion_gap if cushion else gap,
                               keepouts=None if cushion else kos)
                res[f"{n}@{','.join(f'{v:g}' for v in st.values()) or 'rest'}"] = r
            if st and keys:
                for k in st:
                    if k in keys.key_blocks:
                        keys.key_blocks[k].value = 0.0
    ok = all(r["ok"] for r in res.values())
    return {"ok": ok, "parts": len(parts), "states": len(states),
            "min_gap_m": min((r["min_m"] for r in res.values()), default=None), "details": res}
