"""Build every shared runtime material resource (textures + matcaps) from the parameters in code
(dotopia.fuzzy.PARAMS, dotopia.materials.ACCESSORY); writes mat_fuzzy.params.json as a record.

  blender -b --factory-startup --python scripts/generate/build_materials.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "generate"))
from dotopia import fuzzy, materials  # noqa: E402
import golden_sphere as gs  # noqa: E402

fz = ROOT / "source/materials/mat_fuzzy.params.json"   # generated record of the code parameters (code = truth)
info = materials.build_runtime_resources(gs.lighting_params())
fz.write_text(json.dumps(fuzzy.PARAMS, indent=2, ensure_ascii=False), encoding="utf-8")
print("MATERIALS_BUILT", json.dumps(info)[:800])
