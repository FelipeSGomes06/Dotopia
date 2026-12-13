"""Verify a review package: every required file exists, PNGs decode (and are not blank), MP4s decode
(Blender/FFmpeg: frame count + size + a decoded frame), JSON parses, markdown has no placeholders.

  blender -b --factory-startup --python scripts/validate/verify_review_package.py [-- PKG_REL REQ1,REQ2,...]
Default (no args): review-package/phase-02/task-01 with its original required list.
"""
from __future__ import annotations
import sys as _s; from pathlib import Path as _P
_s.path.insert(0, str(_P(__file__).resolve().parents[2] / "scripts" / "lib")); import dotopia  # noqa: E401,F401  job lock (T03)

import json
import re
from pathlib import Path

import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "review-package/phase-02/task-01"
REQUIRED = ["task-01-report.md", "contact_sheet.png", "side_by_side_reference.png", "fuzzy_material_comparison.png",
            "headphones_detail.png", "modular_composition.png", "expressions.png", "turntable_strip.png",
            "validation_results.json", "presentation.png", "animation_showcase.mp4", "turntable.mp4"]
_ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if _ARGV:
    PKG = ROOT / _ARGV[0]
    REQUIRED = _ARGV[1].split(",") if len(_ARGV) > 1 else []


def decode_mp4(path):
    """Really decode the video: FFmpeg via the sequencer renders the first, middle and last frames to PNG."""
    clip = bpy.data.movieclips.load(str(path))
    frames, (w, h), fps = clip.frame_duration, clip.size, clip.fps
    sc = bpy.data.scenes.new("mp4_check")
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.image_settings.file_format = "PNG"
    se = sc.sequence_editor_create()
    coll = se.strips if hasattr(se, "strips") else se.sequences  # empty collection is falsy
    strip = coll.new_movie("m", str(path), 1, 1)
    sc.frame_start, sc.frame_end = 1, strip.frame_final_duration
    stds = {}
    for f in sorted({1, max(1, frames // 2), frames}):
        sc.frame_set(f)
        out = Path(bpy.app.tempdir) / f"mp4_{path.stem}_{f}.png"
        sc.render.filepath = str(out)
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(out))
        px = np.empty(img.size[0] * img.size[1] * img.channels, np.float32)
        img.pixels.foreach_get(px)
        stds[f] = round(float(px.std()), 4)
    ok = frames > 1 and w > 0 and all(s > 0.01 for s in stds.values())
    return dict(ok=ok, frames=frames, size=[w, h], fps=fps, decoded_frame_pixel_std=stds,
                strip_frames=strip.frame_final_duration)


res = {"package": str(PKG), "files": {}, "missing": []}
for name in sorted({*REQUIRED, *[p.relative_to(PKG).as_posix() for p in PKG.rglob("*")   # T03: sub-folders too
                                 if p.is_file() and p.name != "package_check.json"]}):
    p = PKG / name
    if not p.exists():
        res["missing"].append(name)
        continue
    e = {"bytes": p.stat().st_size}
    try:
        if p.suffix == ".png":
            img = bpy.data.images.load(str(p))
            w, h = img.size
            px = np.empty(w * h * img.channels, np.float32)
            img.pixels.foreach_get(px)
            e.update(ok=w > 0 and h > 0 and float(px.std()) > 0.01, size=[w, h], pixel_std=round(float(px.std()), 4))
        elif p.suffix == ".mp4":
            e.update(decode_mp4(p))
        elif p.suffix == ".json":
            d = json.loads(p.read_text(encoding="utf-8"))
            e.update(ok=bool(d), keys=list(d)[:8])
        elif p.suffix == ".md":
            t = p.read_text(encoding="utf-8")
            ph = re.findall(r"\b(TODO|TBD|XXX|PLACEHOLDER)\b|\?\?\?|\{\{", t)
            empty_cells = len(re.findall(r"\|[ \t]+\|", t))
            e.update(ok=not ph and empty_cells == 0, placeholders=len(ph), empty_table_cells=empty_cells,
                     sections=len(re.findall(r"(?m)^## ", t)))
        else:
            e.update(ok=True)
    except Exception as exc:  # noqa: BLE001
        e.update(ok=False, error=f"{type(exc).__name__}: {exc}")
    res["files"][name] = e
res["all_ok"] = not res["missing"] and all(v.get("ok") for v in res["files"].values())
(PKG / "package_check.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
print("PACKAGE_CHECK", json.dumps({"all_ok": res["all_ok"], "missing": res["missing"],
                                    "bad": [k for k, v in res["files"].items() if not v.get("ok")]}))
