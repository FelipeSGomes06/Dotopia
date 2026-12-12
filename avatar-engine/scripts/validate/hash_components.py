"""Vertex/face hashes of component meshes (Phase 3 · T01) — proves approved bodies are untouched by a rebuild.

  blender -b --factory-startup --python scripts/validate/hash_components.py -- OUT.json [blend ...]
Hash = sha256 of float32 vertex coordinates (rounded to 1e-7 m) + polygon vertex indices, per mesh object."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  (job lock)

argv = sys.argv[sys.argv.index("--") + 1:]
out, blends = Path(argv[0]), argv[1:] or ["source/bodies/body_sphere.blend", "source/bodies/body_bunny.blend"]
res = {}
for b in blends:
    with bpy.data.libraries.load(str(ROOT / b), link=False) as (src, dst):
        dst.meshes = list(src.meshes)
    for me in dst.meshes:
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        h = hashlib.sha256(np.round(co, 7).astype(np.float32).tobytes())
        for p in me.polygons:
            h.update(np.asarray(p.vertices, np.int32).tobytes())
        res[f"{b}:{me.name}"] = {"sha256": h.hexdigest().upper(), "verts": len(me.vertices), "polys": len(me.polygons)}
        if me.shape_keys:   # T02: shape keys (morphs) hashed separately; "sha256" stays base-mesh-only (comparable)
            hk = hashlib.sha256()
            for kb in me.shape_keys.key_blocks:
                kc = np.empty(len(kb.data) * 3)
                kb.data.foreach_get("co", kc)
                hk.update(kb.name.encode())
                hk.update(np.round(kc, 7).astype(np.float32).tobytes())
            res[f"{b}:{me.name}"]["keys_sha256"] = hk.hexdigest().upper()
            res[f"{b}:{me.name}"]["keys"] = len(me.shape_keys.key_blocks)
        bpy.data.meshes.remove(me)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(res, indent=2), encoding="utf-8")
print("HASHED", len(res))
