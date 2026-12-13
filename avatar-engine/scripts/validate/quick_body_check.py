"""Phase 3 · T04 — quick per-body check for shape / runtime-mesh iterations (same metrics as validate_avatar's
body_quality_checks, without the composition suite).

  blender -b --factory-startup --python scripts/validate/quick_body_check.py -- KEY [BODY_BLEND]

Prints QUICK_BODY {...}: tris, manifold/boundary edges, Euler, min face area, surface-continuity excess (mesh dihedral
minus the analytic normal turn between face centres; limits 3 deg source / 8 deg runtime) with raw dihedral stats,
max |SDF| at vertices and face centres.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import bodies, conform  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
KEY = argv[0]
BLEND = Path(argv[1]) if len(argv) > 1 else ROOT / f"source/bodies/body_{KEY}.blend"
f = bodies.field(KEY)
names = [f"body_{KEY}", f"body_{KEY}_rt"]
with bpy.data.libraries.load(str(BLEND), link=False) as (_s, d):
    d.meshes = [n for n in names if n in _s.meshes]
out = {"key": KEY, "blend": str(BLEND)}
for me in d.meshes:
    fn = np.array([p.normal for p in me.polygons])
    adj = {}
    for p in me.polygons:
        for e in p.edge_keys:
            adj.setdefault(e, []).append(p.index)
    pairs = np.array([v for v in adj.values() if len(v) == 2])
    ang = np.degrees(np.arccos(np.clip((fn[pairs[:, 0]] * fn[pairs[:, 1]]).sum(1), -1, 1)))
    fc = np.array([p.center for p in me.polygons])
    an = conform.normals(f, fc)
    aang = np.degrees(np.arccos(np.clip((an[pairs[:, 0]] * an[pairs[:, 1]]).sum(1), -1, 1)))
    ex = ang - aang
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    nv, ne, nf = len(me.vertices), len(adj), len(me.polygons)
    lim = 8.0 if me.name.endswith("_rt") else 3.0
    out[me.name] = {"tris": int(sum(len(p.vertices) - 2 for p in me.polygons)),
                    "non_manifold_edges": int(sum(1 for v in adj.values() if len(v) > 2)),
                    "boundary_edges": int(sum(1 for v in adj.values() if len(v) == 1)), "euler": nv - ne + nf,
                    "min_face_area_m2": float(min(p.area for p in me.polygons)),
                    "continuity_excess_max_deg": round(float(ex.max()), 3), "continuity_limit_deg": lim,
                    "continuity_excess_p99_deg": round(float(np.percentile(ex, 99)), 3),
                    "dihedral_max_deg": round(float(ang.max()), 3), "dihedral_p99_deg": round(float(np.percentile(ang, 99)), 3),
                    "sdf_vert_abs_max_m": float(np.abs(f(co.reshape(-1, 3))).max()),
                    "sdf_face_centre_abs_max_m": float(np.abs(f(fc)).max()),
                    "pass_continuity": bool(ex.max() < lim)}
print("QUICK_BODY", json.dumps(out))
