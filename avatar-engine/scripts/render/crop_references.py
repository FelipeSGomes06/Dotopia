"""Reference crops for the Phase 3 · T01 comparison sheets (nearest-neighbour upscale, no retouching).

  blender -b --factory-startup --python scripts/render/crop_references.py
Boxes = the ones measured by scripts/validate/analyze_body_shapes.py (docs/specifications/data/body_batch1_analysis.json)."""
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  (job lock)

REF = ROOT / "references/original"
OUT = ROOT / "previews/phase-03-bodies/reference"
CROPS = {
    "icon_flower": ("ref_02_editor_shape_tab_sphere_white.png", (0, 230, 75, 312)),
    "icon_rounded_triangle": ("ref_02_editor_shape_tab_sphere_white.png", (195, 230, 285, 312)),
    "icon_capsule": ("ref_02_editor_shape_tab_sphere_white.png", (298, 230, 388, 312)),
    "gallery_flower": ("ref_01_gallery_pixie_presets_customs.png", (120, 232, 208, 318)),
    "gallery_rounded_triangle": ("ref_01_gallery_pixie_presets_customs.png", (222, 232, 310, 318)),
}
if "--batch2" in sys.argv:   # Phase 3 · T03 — boxes of scripts/validate/analyze_body_shapes.py --batch 2; task outputs
    from dotopia import outputs  # noqa: E402
    OUT = outputs.PREVIEWS / "reference"
    CROPS = {
        "icon_frog": ("ref_02_editor_shape_tab_sphere_white.png", (402, 232, 490, 310)),
        "icon_heart": ("ref_02_editor_shape_tab_sphere_white.png", (0, 330, 75, 415)),
        "icon_butterfly": ("ref_02_editor_shape_tab_sphere_white.png", (88, 330, 178, 415)),
        "gallery_frog": ("ref_01_gallery_pixie_presets_customs.png", (14, 335, 104, 420)),
        "gallery_heart": ("ref_01_gallery_pixie_presets_customs.png", (326, 232, 414, 318)),
    }
if "--batch3" in sys.argv:   # Phase 3 · T04 — boxes of scripts/validate/analyze_body_shapes.py --batch 3; task outputs
    from dotopia import outputs  # noqa: E402
    OUT = outputs.PREVIEWS / "reference"
    CROPS = {
        "icon_rosette": ("ref_02_editor_shape_tab_sphere_white.png", (298, 330, 385, 415)),
        "icon_rounded_polygon": ("ref_02_editor_shape_tab_sphere_white.png", (403, 330, 490, 415)),
        "icon_rounded_diamond": ("ref_02_editor_shape_tab_sphere_white.png", (0, 434, 75, 520)),
        "gallery_rosette": ("ref_01_gallery_pixie_presets_customs.png", (432, 232, 518, 318)),
        "gallery_rounded_polygon": ("ref_01_gallery_pixie_presets_customs.png", (224, 335, 312, 422)),
        "gallery_rounded_diamond": ("ref_01_gallery_pixie_presets_customs.png", (326, 335, 414, 422)),
    }
SCALE = 4
OUT.mkdir(parents=True, exist_ok=True)
for name, (fn, (x0, y0, x1, y1)) in CROPS.items():
    im = bpy.data.images.load(str(REF / fn))
    w, h = im.size
    px = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(px)
    A = px.reshape(h, w, im.channels)[::-1]          # top-down
    c = A[y0:y1, x0:x1]
    c = np.repeat(np.repeat(c, SCALE, 0), SCALE, 1)
    if c.shape[2] == 3:
        c = np.concatenate([c, np.ones(c.shape[:2] + (1,), np.float32)], 2)
    o = bpy.data.images.new(name, c.shape[1], c.shape[0], alpha=True)
    o.pixels.foreach_set(c[::-1].ravel())
    o.filepath_raw = str(OUT / f"{name}.png")
    o.file_format = "PNG"
    o.save()
    print("CROPPED", name, c.shape[1], c.shape[0])
