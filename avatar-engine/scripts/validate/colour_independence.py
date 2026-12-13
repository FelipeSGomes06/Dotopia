"""mat_fuzzy colour independence (Phase 2): same composition, same material definition, only the catalog
colour changes (pink / white / blue). For each variant (A source+fibres, N source no fibres, B runtime,
S runtime+shells) the shading structure must be identical: Pearson correlation of the mean-normalised
linear luminance over a common body mask, pairwise between colours.  Also reports the hue of each render
vs the hue of the catalog swatch (Lab hue angle) — a fuzzy colour response may shift lightness/chroma.

  blender -b --factory-startup --python scripts/validate/colour_independence.py
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import color, imageops  # noqa: E402

D = ROOT / "previews/phase-02-pixie/final/colour_test"
CAT = {c["id"]: c["srgb"] for c in json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))["colors"]}
COLS = ["pink", "white", "blue"]
out = {"variants": {}}
corr_all = []
for v in ("A", "N", "B", "S"):
    imgs = {c: imageops.load_png(D / f"{v}_{c}_front.png") for c in COLS if (D / f"{v}_{c}_front.png").exists()}
    if len(imgs) < 3:
        out["variants"][v] = {"missing": [c for c in COLS if c not in imgs]}
        continue
    bg = np.asarray(imageops.BG_SRGB)
    mask = np.ones(next(iter(imgs.values())).shape[:2], bool)
    for im in imgs.values():
        mask &= np.abs(im - bg).max(-1) > 0.06
    lum_w = imageops.luminance(color.srgb_to_linear(imgs["white"]))
    mask &= lum_w > 0.12  # drop eyes, strokes, headphones (dark in every colour)
    L = {c: imageops.luminance(color.srgb_to_linear(im))[mask] for c, im in imgs.items()}
    pairs = {}
    for a, b in itertools.combinations(COLS, 2):
        x, y = L[a] / L[a].mean(), L[b] / L[b].mean()
        pairs[f"{a}-{b}"] = float(np.corrcoef(x, y)[0, 1])
    hue = {}
    for c, im in imgs.items():
        if c == "white":
            continue
        lab = color.srgb_to_lab(im[mask].mean(0))
        ref = color.srgb_to_lab(color.hex_to_srgb(CAT[f"color_{c}"]))
        h = math.degrees(math.atan2(lab[2], lab[1]))
        hr = math.degrees(math.atan2(ref[2], ref[1]))
        hue[c] = {"render_mean": color.srgb_to_hex(im[mask].mean(0)), "swatch": CAT[f"color_{c}"],
                  "hue_shift_deg": round((h - hr + 180) % 360 - 180, 2)}
    white_mean = imgs["white"][mask].mean(0)
    out["variants"][v] = {"pixels": int(mask.sum()), "luminance_correlation": pairs, "hue": hue,
                          "white_render_mean": color.srgb_to_hex(white_mean),
                          "white_chroma": float(np.ptp(white_mean))}
    corr_all += list(pairs.values())
out["min_shading_correlation"] = float(min(corr_all)) if corr_all else 0.0
out["method"] = "Pearson correlation of mean-normalised linear luminance, common body mask, pairwise colours"
(D / "colour_independence.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print("COLOUR_INDEPENDENCE", json.dumps(out)[:1500])
