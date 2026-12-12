"""Phase 3 · T02 — smooth CONVEX rounded-triangle silhouette for body_rounded_triangle (surface-quality fix).

The T01 silhouette = Fourier series of the measured icon (12 harmonics): 60 curvature extrema and concave wiggles
(kappa_min -1.75 /m-normalised) -> ripples visible under raking light / zebra (T02 inspection), contradicting the
spec ("convexa em todo o contorno, lados levemente convexos"). Curvature regularisation of the coefficients does not
remove the side concavity (low-order Fourier oscillation). Replacement (generic construction, convex by design):
    f(p) = t * log(sum_i exp((|p - c_i| - Rb) / t)),  c_i = -n_i (Rb - h) + o,  n_i = side normals (-90, 30, 150 deg)
(log-sum-exp of convex functions is convex -> the sublevel set is convex; t = corner softness; Rb = side-arc radius).
Fitted by least squares to the T01 radial profile (which reproduces the icon), then re-expanded as a Fourier series
with 60 harmonics (G-infinity curve -> negligible truncation ripple) so dotopia.bodies / the pipeline are unchanged.
  system python: python scripts/generate/fit_smooth_triangle.py   (stdlib only)
"""
import json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PP = ROOT / "source/bodies/body_rounded_triangle.params.json"
P = json.loads(PP.read_text(encoding="utf-8"))
RAW = P.get("harmonics_raw_t01") or P["harmonics_k_cos_sin_about_up"]
N = 720
TH = [2 * math.pi * i / N for i in range(N)]


def r_fourier(H, th):
    phi = th - math.pi / 2
    return P["r0"] + sum(a * math.cos(k * phi) + b * math.sin(k * phi) for k, a, b in H)


R_RAW = [r_fourier(RAW, t) for t in TH]
NORMALS = [math.radians(a) for a in (-90.0, 30.0, 150.0)]


def inner_f(x, z, hb, hs, Rb, oz):
    """sharp curved-side triangle = intersection of 3 discs (side arcs of radius Rb)."""
    m = -1e9
    for a in NORMALS:
        h = hb if a < 0 else hs           # base side vs the two slanted sides (icon not equilateral)
        nx, nz = math.cos(a), math.sin(a)
        cx, cz = -nx * (Rb - h), -nz * (Rb - h) + oz
        m = max(m, math.hypot(x - cx, z - cz) - Rb)
    return m


def boundary(prm, n=1440):
    """Minkowski sum (inner triangle (+) disc r): exact circular corners of radius r, convex by construction."""
    hb, hs, Rb, r, oz = prm
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        lo, hi = 0.0, 3.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if inner_f(mid * math.cos(th), mid * math.sin(th), hb, hs, Rb, oz) < 0:
                lo = mid
            else:
                hi = mid
        pts.append((lo * math.cos(th), lo * math.sin(th)))
    out = []
    for i in range(n):
        p0, p1 = pts[i], pts[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz) or 1e-12
        nrm = (dz / L, -dx / L)                     # outward for counter-clockwise order
        prev = pts[i - 1]
        pdx, pdz = p0[0] - prev[0], p0[1] - prev[1]
        pL = math.hypot(pdx, pdz) or 1e-12
        pn = (pdz / pL, -pdx / pL)
        a0, a1 = math.atan2(pn[1], pn[0]), math.atan2(nrm[1], nrm[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        steps = max(1, int(abs(da) / math.radians(1.0)))
        for k in range(steps + 1):                  # arc around the vertex (corner fill)
            a = a0 + da * k / steps
            out.append((p0[0] + r * math.cos(a), p0[1] + r * math.sin(a)))
    return out


def radii(prm, ths):
    pol = sorted((math.atan2(z, x) % (2 * math.pi), math.hypot(x, z)) for x, z in boundary(prm))
    pol = [(a - 2 * math.pi, rr) for a, rr in pol[-3:]] + pol + [(a + 2 * math.pi, rr) for a, rr in pol[:3]]
    out, j = [], 0
    for th in ths:
        while pol[j + 1][0] < th:
            j += 1
        (a0, r0), (a1, r1) = pol[j], pol[j + 1]
        out.append(r0 + (r1 - r0) * (th - a0) / max(a1 - a0, 1e-12))
    return out


def loss(prm):
    hb, hs, Rb, r, oz = prm
    if not (0.05 < hb < 1.2 and 0.05 < hs < 1.2 and 1.0 < Rb < 40 and 0.02 < r < 0.8 and abs(oz) < 0.4):
        return 1e9
    th = TH[::6]
    return sum((a - b) ** 2 for a, b in zip(radii(prm, th), R_RAW[::6]))


def nelder_mead(f, x0, step, iters=400):
    pts = [list(x0)] + [[x0[j] + (step[j] if j == i else 0) for j in range(len(x0))] for i in range(len(x0))]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        o = sorted(range(len(pts)), key=lambda i: vals[i])
        pts, vals = [pts[i] for i in o], [vals[i] for i in o]
        c = [sum(p[j] for p in pts[:-1]) / (len(pts) - 1) for j in range(len(x0))]
        xr = [c[j] + (c[j] - pts[-1][j]) for j in range(len(x0))]
        fr = f(xr)
        if fr < vals[0]:
            xe = [c[j] + 2 * (c[j] - pts[-1][j]) for j in range(len(x0))]
            fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = [c[j] + 0.5 * (pts[-1][j] - c[j]) for j in range(len(x0))]
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                pts = [pts[0]] + [[pts[0][j] + 0.5 * (p[j] - pts[0][j]) for j in range(len(x0))] for p in pts[1:]]
                vals = [vals[0]] + [f(p) for p in pts[1:]]
    i = min(range(len(pts)), key=lambda i: vals[i])
    return pts[i], vals[i]


def curvature_stats(H):
    ks = []
    for th in TH:
        phi = th - math.pi / 2
        r = P["r0"]; r1 = r2 = 0
        for k, a, b in H:
            c, s = math.cos(k * phi), math.sin(k * phi)
            r += a * c + b * s; r1 += k * (-a * s + b * c); r2 += k * k * (-a * c - b * s)
        ks.append((r * r + 2 * r1 * r1 - r * r2) / (r * r + r1 * r1) ** 1.5)
    ext = sum(1 for i in range(N) if (ks[i] - ks[i - 1]) * (ks[(i + 1) % N] - ks[i]) < 0)
    return ext, min(ks), max(ks)


best, val = None, 1e18
for x0 in ([0.35, 0.35, 4.0, 0.35, 0.0], [0.3, 0.4, 8.0, 0.3, 0.03]):
    b_, v_ = nelder_mead(loss, x0, [0.04, 0.04, 1.0, 0.04, 0.02], 250)
    b_, v_ = nelder_mead(loss, b_, [0.01, 0.01, 0.3, 0.01, 0.005], 200)
    if v_ < val:
        best, val = b_, v_
R_FIT = radii(best, TH)
# periodic Gaussian smoothing of the radius (sigma in degrees): blends the G1 curvature jump corner <-> side into a
# continuous curvature (no ringing), then stored as a radial TABLE (dotopia.bodies: periodic Catmull-Rom)
SIG = 2.5
NT = 1440
TT = [2 * math.pi * i / NT for i in range(NT)]
RT = radii(best, TT)
ker = [math.exp(-0.5 * (j * 360.0 / NT / SIG) ** 2) for j in range(-int(4 * SIG * NT / 360), int(4 * SIG * NT / 360) + 1)]
ks_ = sum(ker)
half = len(ker) // 2
RS = [sum(ker[j] * RT[(i + j - half) % NT] for j in range(len(ker))) / ks_ for i in range(NT)]


def curv_table(R):
    n = len(R)
    d = 2 * math.pi / n
    ks = []
    for i in range(n):
        r, r1 = R[i], (R[(i + 1) % n] - R[i - 1]) / (2 * d)
        r2 = (R[(i + 1) % n] - 2 * R[i] + R[i - 1]) / (d * d)
        ks.append((r * r + 2 * r1 * r1 - r * r2) / (r * r + r1 * r1) ** 1.5)
    # extrema with a tolerance (ignore numerical jitter below 1 % of the curvature range)
    tol = 0.01 * (max(ks) - min(ks))
    ext, last, trend = 0, ks[0], 0
    for k in ks[1:] + ks[:1]:
        if abs(k - last) < tol:
            continue
        tr = 1 if k > last else -1
        if trend and tr != trend:
            ext += 1
        trend, last = tr, k
    return ext, min(ks), max(ks)


ext0 = curv_table([r_fourier(RAW, t) for t in TT])
ext1 = curv_table(RS)
dev = max(abs(a - b) for a, b in zip(RS, [r_fourier(RAW, t) for t in TT])) * P["scale_m"]
rms = math.sqrt(sum((a - b) ** 2 for a, b in zip(RS, [r_fourier(RAW, t) for t in TT])) / NT) * P["scale_m"]
P["harmonics_raw_t01"] = RAW
P["r0_raw_t01"] = P.get("r0_raw_t01", P["r0"])
P["r0"] = round(sum(RS) / NT, 7)          # mean radius (interior fade reference of dotopia.bodies.star_field)
P["kind"] = "radial_table"
P["radius_table_theta"] = [round(x, 7) for x in RS]
P["smooth_construction"] = {"method": "Minkowski sum: intersection of 3 discs (+) disc r (convex by construction), "
                                      "periodic Gaussian smoothing sigma %.1f deg, radial table %d samples (Catmull-Rom)" % (SIG, NT),
                            "h_base": round(best[0], 6), "h_sides": round(best[1], 6), "Rb": round(best[2], 6),
                            "corner_r": round(best[3], 6), "oz": round(best[4], 6),
                            "fit_rms_m": round(rms, 6), "fit_max_dev_m": round(dev, 6)}
P["_doc_smooth"] = ("Fase 3 · T02: silhueta suave e convexa (série medida: %d extremos de curvatura, mínimo %.2f; agora %d extremos, "
                    "mínimo %.3f). Série original preservada em harmonics_raw_t01 (não usada)." % (ext0[0], ext0[1], ext1[0], ext1[1]))
PP.write_text(json.dumps(P, indent=2, ensure_ascii=False), encoding="utf-8")
print("SMOOTH_TRIANGLE", json.dumps(P["smooth_construction"]), "curvature raw", [round(x, 3) for x in ext0], "-> smooth", [round(x, 3) for x in ext1])
