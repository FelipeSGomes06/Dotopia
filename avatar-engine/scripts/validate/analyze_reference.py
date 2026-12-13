"""Reference analysis for the Golden Sphere (run inside Blender, headless).

1. Segments the sphere in the 5 editor captures (same method as render metrics, see imageops.segment_body).
2. Measures eyes per capture: centroid, size, separation, tilt (second moments).
3. Fits a parametric lighting model to every usable body pixel of the reference sphere
   ("inverse rendering"): for an orthographic sphere the normal of each pixel is known, so
   linear colour C(n) = A + B*max(0, n.L) + D*(1 - n_z) + S*max(0, n.H)^p   (per channel A,B,D,S)
   with L (light direction) and p (specular exponent) found by grid search and A,B,D,S by least squares.
   This yields *our own* lighting parameters measured from the reference; no reference pixels are reused.

Output: docs/specifications/data/reference_sphere_analysis.json

Run: blender -b --factory-startup --python scripts/validate/analyze_reference.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import color, imageops  # noqa: E402

REF = ROOT / "references" / "original"
OUT = ROOT / "docs" / "specifications" / "data"
OUT.mkdir(parents=True, exist_ok=True)

# sphere crops (rows r0:r1, cols c0:c1) in each capture — generous boxes around the preview sphere
CAPTURES = {
    "ref_02_editor_shape_tab_sphere_white.png": (10, 160, 165, 320),
    "ref_03_editor_eyes_tab.png": (14, 164, 188, 340),
    "ref_04_editor_eyewear_tab.png": (0, 134, 183, 336),
    "ref_05_editor_accessories_tab.png": (12, 162, 229, 382),
    "ref_06_editor_textures_tab.png": (16, 166, 251, 404),
}
FIT_SOURCE = "ref_02_editor_shape_tab_sphere_white.png"


def analyse_capture(name, box):
    img = imageops.load_png(REF / name)
    crop = img[box[0]:box[1], box[2]:box[3]]
    cov, centre, radius = imageops.segment_body(crop)
    blobs = imageops.eye_blobs(crop, cov > 0.5, centre, radius)
    res = {"radius_px": radius, "centre_px_in_crop": centre, "eyes": blobs}
    if len(blobs) == 2:
        l, r = blobs
        res["separation_R"] = r["cx_R"] - l["cx_R"]
        res["midpoint_x_R"] = (r["cx_R"] + l["cx_R"]) / 2
        res["mean_y_R"] = (r["cy_R"] + l["cy_R"]) / 2
    return res, crop, cov, centre, radius


def light_dir(theta_deg, phi_deg):
    """theta: angle in the image plane from +x (right) counter-clockwise (90 = up);
    phi: angle away from the view axis (0 = from the camera). Returns (x right, y up, z to camera)."""
    t, p = math.radians(theta_deg), math.radians(phi_deg)
    return np.array([math.sin(p) * math.cos(t), math.sin(p) * math.sin(t), math.cos(p)])


def model_features(n, L, p):
    V = np.array([0.0, 0.0, 1.0])
    H = (L + V) / np.linalg.norm(L + V)
    lam = np.clip(n @ L, 0, None)
    rim = 1.0 - n[:, 2]
    spec = np.clip(n @ H, 0, None) ** p
    return np.stack([np.ones(len(n)), lam, rim, spec], axis=1)


def highlight_blob(n, blob):
    """Elliptical gaussian in view-normal space (x right, y up): the soft-box reflection."""
    c, s = math.cos(math.radians(blob["angle_deg"])), math.sin(math.radians(blob["angle_deg"]))
    dx, dy = n[:, 0] - blob["x0"], n[:, 1] - blob["y0"]
    u, v = dx * c + dy * s, -dx * s + dy * c
    return np.exp(-0.5 * ((u / blob["sigma_long"]) ** 2 + (v / blob["sigma_short"]) ** 2))


def fit_highlight_blob(n, lin, saturated, base_pred):
    """Fit the elongated specular streak on the residual (reference - base model).
    Saturated pixels are lower bounds (true value >= 1). Grid search on shape, LS on amplitude."""
    resid = (lin - base_pred).mean(axis=1)
    hot = saturated | (resid > 0.04)
    wgt = np.where(saturated, 3.0, np.clip(resid, 0, None)) * hot
    x_peak, y_peak = (wgt * n[:, 0]).sum() / wgt.sum(), (wgt * n[:, 1]).sum() / wgt.sum()
    lo_bound = (1.0 - base_pred.mean(axis=1))  # saturated pixels must reach at least this
    best = None
    for x0 in np.linspace(x_peak - 0.08, x_peak + 0.08, 5):
        for y0 in np.linspace(y_peak - 0.08, y_peak + 0.08, 5):
            for ang in range(0, 180, 15):
                for sl in (0.08, 0.12, 0.16, 0.22, 0.30):
                    for ss in (0.04, 0.06, 0.08, 0.11):
                        if ss > sl:
                            continue
                        blob = {"x0": float(x0), "y0": float(y0), "angle_deg": float(ang), "sigma_long": sl, "sigma_short": ss}
                        g = highlight_blob(n, blob)
                        m = ~saturated
                        amp = max(float((g[m] * resid[m]).sum() / max((g[m] ** 2).sum(), 1e-9)), 0.0)
                        for _ in range(3):  # raise amplitude until saturated pixels mostly satisfied
                            short = np.clip(lo_bound[saturated] - amp * g[saturated], 0, None)
                            if short.mean() < 0.01:
                                break
                            amp *= 1.25
                        err = ((amp * g[m] - resid[m]) ** 2).sum() + (np.clip(lo_bound[saturated] - amp * g[saturated], 0, None) ** 2).sum()
                        if best is None or err < best[0]:
                            best = (err, blob, amp)
    _, blob, amp = best
    # colour of the streak: residual-weighted mean over hot, non-saturated pixels (normalised to peak 1)
    g = highlight_blob(n, blob)
    sel = hot & ~saturated
    col = ((lin - base_pred)[sel] * g[sel, None]).sum(axis=0) / max((g[sel] ** 2).sum(), 1e-9)
    col = np.clip(col / max(col.max(), 1e-6), 0.5, 1.0) * amp
    blob["color"] = col.tolist()
    blob["amplitude"] = float(amp)
    return blob


def fit_lighting(crop, cov, centre, radius, eyes):
    h, w = cov.shape
    yy, xx = np.mgrid[0:h, 0:w]
    x = (xx - centre[0]) / radius
    y = -(yy - centre[1]) / radius
    r2 = x ** 2 + y ** 2
    usable = (r2 < 0.90 ** 2) & (cov > 0.999)
    for e in eyes:  # exclude eyes with margin
        ex, ey = e["cx_R"], -e["cy_R"]
        usable &= ((x - ex) / (e["w_R"] * 0.5 + 0.08)) ** 2 + ((y - ey) / (e["h_R"] * 0.5 + 0.08)) ** 2 > 1
    n = np.stack([x[usable], y[usable], np.sqrt(np.clip(1 - r2[usable], 0, 1))], axis=1)
    srgb = crop[usable]
    lin = color.srgb_to_linear(srgb)
    saturated = (srgb > 0.985).all(axis=1)
    best = None
    for theta in range(90, 181, 5):
        for phi in range(5, 86, 5):
            L = light_dir(theta, phi)
            for p in (4, 8, 16, 32, 64):
                F = model_features(n, L, p)
                coef, *_ = np.linalg.lstsq(F[~saturated], lin[~saturated], rcond=None)
                pred = F @ coef
                sse = ((pred[~saturated] - lin[~saturated]) ** 2).sum()
                sse += (np.clip(1.0 - pred[saturated], 0, None) ** 2).sum()  # saturated: must reach >= 1
                if best is None or sse < best[0]:
                    best = (sse, theta, phi, p, coef)
    sse, theta, phi, p, coef = best
    L = light_dir(theta, phi)
    F = model_features(n, L, p)
    # Pass 2: the round Blinn lobe cannot represent the elongated streak. Drop it (S = 0), refit the
    # diffuse/ambient/rim terms away from the hot zone, and model the streak as an elliptical blob.
    resid0 = (lin - F[:, :3] @ coef[:3]).mean(axis=1)
    hot = saturated | (resid0 > 0.03)
    coef3, *_ = np.linalg.lstsq(F[~hot, :3], lin[~hot], rcond=None)
    coef = np.vstack([coef3, np.zeros((1, 3))])
    pred = F @ coef
    blob = fit_highlight_blob(n, lin, saturated, pred)
    pred = pred + highlight_blob(n, blob)[:, None] * np.asarray(blob["color"])[None, :]
    pred_srgb = color.linear_to_srgb(np.clip(pred, 0, 1))
    de = color.delta_e_2000(color.srgb_to_lab(srgb), color.srgb_to_lab(pred_srgb))
    return {
        "highlight_blob": blob,
        "model": "C(n) = A + B*max(0,n.L) + D*(1-n_z) + S*max(0,n.H)^p  (linear RGB, view-space n: x right, y up, z to camera)",
        "L_theta_deg": theta, "L_phi_deg": phi, "L": L.tolist(), "p": p,
        "A": coef[0].tolist(), "B": coef[1].tolist(), "D": coef[2].tolist(), "S": coef[3].tolist(),
        "pixels_used": int(usable.sum()), "pixels_saturated": int(saturated.sum()),
        "fit_rms_8bit": float(np.sqrt(((pred_srgb - srgb) ** 2).mean()) * 255),
        "fit_deltaE2000_mean": float(de.mean()), "fit_deltaE2000_p95": float(np.percentile(de, 95)),
    }


def main():
    result = {"captures": {}}
    fit_inputs = None
    for name, box in CAPTURES.items():
        res, crop, cov, centre, radius = analyse_capture(name, box)
        result["captures"][name] = res
        if name == FIT_SOURCE:
            fit_inputs = (crop, cov, centre, radius, res["eyes"])
            pts = imageops.sample_points(crop, centre, radius)
            result["sample_points_ref02_srgb"] = {k: color.srgb_to_hex(v) for k, v in pts.items()}
    caps = [c for c in result["captures"].values() if "separation_R" in c]
    eyes = [e for c in caps for e in c["eyes"]]
    result["summary"] = {
        "radius_px_mean": float(np.mean([c["radius_px"] for c in result["captures"].values()])),
        "eye_w_R_mean": float(np.mean([e["w_R"] for e in eyes])),
        "eye_h_R_mean": float(np.mean([e["h_R"] for e in eyes])),
        "eye_separation_R_mean": float(np.mean([c["separation_R"] for c in caps])),
        "eye_separation_R_std": float(np.std([c["separation_R"] for c in caps])),
        "eye_y_R_mean_up": float(-np.mean([c["mean_y_R"] for c in caps])),
        "midpoint_x_R_values": [c["midpoint_x_R"] for c in caps],
        "tilt_deg_left_eye": [c["eyes"][0]["tilt_deg"] for c in caps],
        "tilt_deg_right_eye": [c["eyes"][1]["tilt_deg"] for c in caps],
    }
    result["lighting_fit"] = fit_lighting(*fit_inputs)
    imageops.write_json(OUT / "reference_sphere_analysis.json", result)
    s, f = result["summary"], result["lighting_fit"]
    print("REF_SUMMARY", {k: (round(v, 4) if isinstance(v, float) else [round(x, 3) for x in v]) for k, v in s.items()})
    print("REF_FIT", {k: f[k] for k in ("L_theta_deg", "L_phi_deg", "p", "fit_rms_8bit", "fit_deltaE2000_mean", "fit_deltaE2000_p95", "pixels_used")})
    print("REF_FIT_COEF", {k: [round(x, 4) for x in f[k]] for k in ("A", "B", "D", "S")})
    print("REF_FIT_BLOB", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in f["highlight_blob"].items()})


main()
