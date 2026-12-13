"""Phase 3 · T03 — should a body use the corrective gaze morphs (T02 PCA capability)? Pure geometry, no scene.

For each body and candidate gaze limits (yaw, pitch; roll 0 as in T02): worst open-eye float above the nominal lift
of the SOURCE eye over the gaze grid + midpoints (same states as the build), for
  rigid : surface-slide table only (bodies without correctives, 7 x 5 grid — current behaviour)
  corr4 : + the T02 PCA basis of 4 corrective morphs (+ closed twins at build time), 9 x 7 grid
The build rule (avatar_components.choose_gaze_limits*) keeps the largest limits whose float <= 1 mm. A body gets the
correctives only when they raise that amplitude meaningfully (decision recorded in faces.params + report).

  blender -b --factory-startup --python scripts/validate/evaluate_gaze_correctives.py -- OUT_JSON body [body ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  job lock
from dotopia import bodies, conform, facefit, outputs  # noqa: E402

R = 0.5
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = outputs.guard(Path(argv[0]))
KEYS = argv[1:]
FACES = json.loads((ROOT / "source/faces/faces.params.json").read_text(encoding="utf-8"))
EO = FACES["eyes_oval"]
CANDS = [(12.0, 8.0), (10.0, 7.0), (8.0, 6.0), (6.0, 4.0), (4.0, 3.0), (3.0, 2.0)]
MAX_FLOAT = 0.0010


def worst(f, fb, lim, corr):
    ex, ez = fb["eye_centre_R"]
    w = 0.0
    for sg in (1, -1):
        c = (sg * ex * R, ez * R)
        if corr:
            e = conform.oval_patch(f, c, EO["width_R"] * R, EO["height_R"] * R, EO["lift_m"], 64, 6, None, fb["face_yaw_deg"])
            tab = facefit.gaze_table(f, c, lim[0], lim[1], 9, 7, fb["face_yaw_deg"], 0.0)
            Bk, W = facefit.corrective_basis(f, e["verts"], tab, 4)
            keys = {nm: e["verts"] + Bk[i] for i, nm in enumerate(facefit.corr_names(4))}
            w = max(w, facefit.max_float(f, e["verts"], facefit.table_states(tab, W), EO["lift_m"], keys))
        else:
            e = conform.oval_patch(f, c, EO["width_R"] * R, EO["height_R"] * R, EO["lift_m"], 48, 4, None, fb["face_yaw_deg"])
            T = facefit.table_transforms(facefit.gaze_table(f, c, lim[0], lim[1], 7, 5, fb["face_yaw_deg"], 0.0))
            w = max(w, facefit.max_float(f, e["verts"], T, EO["lift_m"]))
    return w


out = {"_doc": __doc__.split("\n\n")[0], "max_float_m": MAX_FLOAT, "bodies": {}}
for key in KEYS:
    f = bodies.field(key)
    fb = FACES["bodies"][key]
    rec = {"rigid": {}, "corr4": {}}
    for mode in ("rigid", "corr4"):
        for lim in CANDS:
            v = worst(f, fb, lim, mode == "corr4")
            rec[mode][f"{lim[0]:g}/{lim[1]:g}"] = round(v, 6)
            print("EVAL", key, mode, lim, round(v * 1000, 3), "mm", flush=True)
    best = {m: next((k for k, v in rec[m].items() if v <= MAX_FLOAT), None) for m in rec}
    rec["largest_limits_within_1mm"] = best
    out["bodies"][key] = rec
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print("EVAL_DONE", json.dumps({k: v["largest_limits_within_1mm"] for k, v in out["bodies"].items()}))
