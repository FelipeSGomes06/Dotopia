"""Reference-comparison metrics for Golden Sphere renders (run inside Blender for PNG IO + numpy).

Usage: blender -b --factory-startup --python scripts/validate/metrics_golden.py -- \
           --neutral RENDER_front.png [--gaze RENDER_front_gaze_ref02.png] --out metrics.json

Methods (identical for reference and render, see imageops):
  * Segmentation: distance to background #1E1E2E, holes filled, anti-aliasing-aware coverage,
    area-equivalent radius R and coverage centroid.
  * Silhouette IoU: both coverages resampled to a 256x256 canonical grid spanning Â±1.25 R
    (translation/scale normalised, because absolute scale is arbitrary), thresholded at 0.5.
  * Eyes: dark blobs inside 0.85 R; sub-pixel centroid and second-moment axes/tilt, in R units.
      neutral render -> compared with the gaze-independent reference statistics (mean separation,
                        mean height, mean size over the 5 captures; neutral midpoint = 0).
      gaze render    -> compared directly, eye by eye, with ref_02 (whose eyes look ~6Â° to the right).
  * Colour: CIEDE2000 between 3x3-pixel means at the 8 normalised sample points (Phase 0 Â§3);
    plus a dense Î”E over all body pixels within 0.9 R (eyes excluded) on the canonical grid.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import color, imageops  # noqa: E402

REF02 = ROOT / "references/original/ref_02_editor_shape_tab_sphere_white.png"
REF02_BOX = (10, 160, 165, 320)
ANALYSIS = json.loads((ROOT / "docs/specifications/data/reference_sphere_analysis.json").read_text(encoding="utf-8"))


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--neutral", required=True)
    p.add_argument("--gaze", default="")
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def measure(img):
    cov, centre, radius = imageops.segment_body(img)
    eyes = imageops.eye_blobs(img, cov > 0.5, centre, radius)
    return cov, centre, radius, eyes


def eye_mask_canonical(eyes, size=256, extent=1.25, margin=0.06):
    g = np.linspace(-extent, extent, size)
    gx, gy = np.meshgrid(g, g)
    m = np.zeros_like(gx, dtype=bool)
    for e in eyes:
        m |= ((gx - e["cx_R"]) / (e["w_R"] / 2 + margin)) ** 2 + ((gy - e["cy_R"]) / (e["h_R"] / 2 + margin)) ** 2 < 1
    return m


def canonical_rgb(img, centre, radius, size=256, extent=1.25):
    g = np.linspace(-extent, extent, size)
    gx, gy = np.meshgrid(g, g)
    return imageops.bilinear(img, centre[0] + gx * radius, centre[1] + gy * radius), gx, gy


def colour_metrics(ref, ref_c, ref_r, ref_eyes, ren, ren_c, ren_r, ren_eyes):
    pr = imageops.sample_points(ref, ref_c, ref_r)
    pn = imageops.sample_points(ren, ren_c, ren_r)
    points = {}
    for k in pr:
        de = float(color.delta_e_2000(color.srgb_to_lab(pr[k]), color.srgb_to_lab(pn[k])))
        points[k] = {"ref": color.srgb_to_hex(pr[k]), "render": color.srgb_to_hex(pn[k]), "dE2000": round(de, 2)}
    ref_rgb, gx, gy = canonical_rgb(ref, ref_c, ref_r)
    ren_rgb, _, _ = canonical_rgb(ren, ren_c, ren_r)
    body = (gx ** 2 + gy ** 2 < 0.9 ** 2) & ~eye_mask_canonical(ref_eyes) & ~eye_mask_canonical(ren_eyes)
    dense = color.delta_e_2000(color.srgb_to_lab(ref_rgb[body]), color.srgb_to_lab(ren_rgb[body]))
    return {
        "points": points,
        "points_dE2000_mean": round(float(np.mean([p["dE2000"] for p in points.values()])), 3),
        "points_dE2000_max": round(float(np.max([p["dE2000"] for p in points.values()])), 3),
        "dense_dE2000_mean": round(float(dense.mean()), 3),
        "dense_dE2000_p95": round(float(np.percentile(dense, 95)), 3),
    }


def eye_colour(img, centre, radius, eyes):
    out = []
    for e in eyes:
        x = int(round(centre[0] + e["cx_R"] * radius))
        y = int(round(centre[1] + e["cy_R"] * radius))
        out.append(color.srgb_to_hex(img[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(axis=0)))
    return out


def main():
    a = parse()
    ref_full = imageops.load_png(REF02)
    ref = ref_full[REF02_BOX[0]:REF02_BOX[1], REF02_BOX[2]:REF02_BOX[3]]
    ref_cov, ref_c, ref_r, ref_eyes = measure(ref)
    ren = imageops.load_png(Path(a.neutral).resolve())
    ren_cov, ren_c, ren_r, ren_eyes = measure(ren)
    s = ANALYSIS["summary"]
    res = {"render_neutral": a.neutral, "reference": REF02.name,
           "reference_radius_px": round(ref_r, 2), "render_radius_px": round(ren_r, 2)}

    # silhouette
    res["silhouette_iou"] = round(imageops.iou(imageops.canonical_mask(ref_cov, ref_c, ref_r),
                                               imageops.canonical_mask(ren_cov, ren_c, ren_r)), 4)
    # eyes, neutral vs gaze-independent statistics
    if len(ren_eyes) == 2:
        l, r = ren_eyes
        ideal = [(-s["eye_separation_R_mean"] / 2, -s["eye_y_R_mean_up"]), (s["eye_separation_R_mean"] / 2, -s["eye_y_R_mean_up"])]
        pos_err = [float(np.hypot(e["cx_R"] - ix, e["cy_R"] - iy)) for e, (ix, iy) in zip(ren_eyes, ideal)]
        res["eyes_neutral"] = {
            "measured": ren_eyes,
            "separation_R": round(r["cx_R"] - l["cx_R"], 4), "ref_separation_R": round(s["eye_separation_R_mean"], 4),
            "height_R": round(-(l["cy_R"] + r["cy_R"]) / 2, 4), "ref_height_R": round(s["eye_y_R_mean_up"], 4),
            "midpoint_R": round((l["cx_R"] + r["cx_R"]) / 2, 4),
            "position_error_R_max": round(max(pos_err), 4),
            "width_error_pct": round(100 * (np.mean([l["w_R"], r["w_R"]]) / s["eye_w_R_mean"] - 1), 2),
            "height_error_pct": round(100 * (np.mean([l["h_R"], r["h_R"]]) / s["eye_h_R_mean"] - 1), 2),
            "tilt_deg": [round(l["tilt_deg"], 2), round(r["tilt_deg"], 2)],
            "eye_colour": eye_colour(ren, ren_c, ren_r, ren_eyes),
            "ref_eye_colour": eye_colour(ref, ref_c, ref_r, ref_eyes),
        }
    else:
        res["eyes_neutral"] = {"error": f"expected 2 eye blobs, found {len(ren_eyes)}"}
    res["colour_neutral"] = colour_metrics(ref, ref_c, ref_r, ref_eyes, ren, ren_c, ren_r, ren_eyes)

    if a.gaze:
        g = imageops.load_png(Path(a.gaze).resolve())
        g_cov, g_c, g_r, g_eyes = measure(g)
        if len(g_eyes) == 2 and len(ref_eyes) == 2:
            errs = [float(np.hypot(e["cx_R"] - f["cx_R"], e["cy_R"] - f["cy_R"])) for e, f in zip(g_eyes, ref_eyes)]
            res["eyes_gaze_vs_ref02"] = {
                "render": g_eyes, "ref02": ref_eyes,
                "position_error_R": [round(x, 4) for x in errs], "position_error_R_max": round(max(errs), 4),
                "tilt_render_deg": [round(e["tilt_deg"], 2) for e in g_eyes],
                "tilt_ref02_deg": [round(e["tilt_deg"], 2) for e in ref_eyes],
            }
        res["colour_gaze"] = colour_metrics(ref, ref_c, ref_r, ref_eyes, g, g_c, g_r, g_eyes)

    crit = {"silhouette_iou>=0.98": res["silhouette_iou"] >= 0.98}
    if "position_error_R_max" in res.get("eyes_neutral", {}):
        crit["eye_error_neutral<=0.03R"] = res["eyes_neutral"]["position_error_R_max"] <= 0.03
    if "eyes_gaze_vs_ref02" in res:
        crit["eye_error_gaze_vs_ref02<=0.03R"] = res["eyes_gaze_vs_ref02"]["position_error_R_max"] <= 0.03
    crit["mean_dE2000_8pts<=4"] = res["colour_neutral"]["points_dE2000_mean"] <= 4
    res["criteria"] = crit
    Path(a.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    summary = {"iou": res["silhouette_iou"], "dE8": res["colour_neutral"]["points_dE2000_mean"],
               "dE_dense": res["colour_neutral"]["dense_dE2000_mean"],
               "eye_err_neutral": res.get("eyes_neutral", {}).get("position_error_R_max"),
               "eye_err_gaze": res.get("eyes_gaze_vs_ref02", {}).get("position_error_R_max"), "criteria": crit}
    print("METRICS", json.dumps(summary))


main()
