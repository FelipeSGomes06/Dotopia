"""Phase 3 · T02 — dense validation of the face parts of a body under gaze (surface-slide table + corrective morphs).

  blender -b --factory-startup --python scripts/validate/validate_gaze_correctives.py -- OUT_JSON body [body ...]

Reads the BUILT parts (source/faces/face__<body>.blend; runtime body mesh from source/bodies/body_<body>.blend) and
samples what an interpolating renderer does: a DENSE yaw x pitch grid (25 x 17 inside the contract limits, i.e. off
the table nodes: cardinal, diagonal and intermediate directions), bilinear transforms + bilinear corrective weights,
coupling with blink / relax (facefit.coupling), and the expression morph paths at intermediate weights:
  eyes   : blink 0 .. 1 (9 steps), hide 0 .. 1 at blink 1 (5 steps)
  strokes: relax_mid 0 .. 1, mid -> line, line -> vanish (5 steps each)
Metrics per mesh (each against the field it is fitted to; source = analytic SDF, runtime = runtime mesh):
  min clearance over everything (target >= facefit.TARGET_M), open-eye float above the nominal lift (target <= 1 mm),
  same float with the correctives switched OFF (rigid table only = T01 behaviour), edge-length distortion.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
import dotopia  # noqa: E402,F401  job lock
from dotopia import bodies, bunny, facefit, gazepose, outputs  # noqa: E402
from dotopia.meshsdf import MeshSDF  # noqa: E402

R = 0.5
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = outputs.guard(Path(argv[0]))
KEYS = argv[1:]
FACES = json.loads((ROOT / "source/faces/faces.params.json").read_text(encoding="utf-8"))
EO, ST = FACES["eyes_oval"], FACES["expr_relaxed_closed"]
MAX_FLOAT = 0.0010


def sphere_f(p):
    return np.linalg.norm(p, axis=1) - R


def co(obj, key=None):
    me = obj.data
    a = np.empty(len(me.vertices) * 3)
    (me.shape_keys.key_blocks[key].data if key else me.vertices).foreach_get("co", a)
    return a.reshape(-1, 3)


def edges(obj):
    return np.array([e.vertices[:] for e in obj.data.edges])


def eye_paths():
    # T03: blink_bulge (optional morph, only where the mesh has it) rides with blink: facefit.bulge_weight
    out = [({"blink": b, "blink_bulge": facefit.bulge_weight(b)}, "open" if b == 0 else "blink") for b in np.linspace(0, 1, 9)]
    out += [({"blink": 1.0, "hide": h}, "hide") for h in np.linspace(0.25, 1, 4)]
    return out


def stroke_paths():
    s = np.linspace(0, 1, 5)
    out = [({"relax_mid": m}, "arc_mid") for m in s]
    out += [({"relax_mid": 1 - m, "relax_line": m}, "mid_line") for m in s[1:]]
    out += [({"relax_line": 1.0, "relax_vanish": v}, "line_vanish") for v in s[1:]]
    return out


def run(key):
    """key = body, or body@composite_name: read face parts + runtime body from that composition (baseline runs)."""
    key, _, comp = key.partition("@")
    f_src = bodies.field(key) if key not in ("sphere", "bunny") else None
    if key == "sphere":
        f_src = sphere_f
    if key == "bunny":
        f_src = bunny.bunny_sdf(bunny.load_params())
    if comp:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / f"source/composites/{comp}.blend"))
        f_rt = MeshSDF.from_object(bpy.data.objects[f"body_{key}_rt"])
    else:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / f"source/bodies/body_{key}.blend"))
        f_rt = MeshSDF.from_object(bpy.data.objects[f"body_{key}_rt"])
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / f"source/faces/face__{key}.blend"))
    res = {}
    for side in ("left", "right"):
        eye = bpy.data.objects[f"eyes_oval_{side}"]
        tab = gazepose.table_from_obj(eye)
        cj = json.loads(eye["gaze_corrective"]) if "gaze_corrective" in eye else None
        W = np.asarray(cj["weights"]) if cj else None
        names = cj["morphs"] if cj else []
        ylim, plim = max(abs(x) for x in tab["yaw_deg"]), max(abs(x) for x in tab["pitch_deg"])
        dense = [(y, p) for y in np.linspace(-ylim, ylim, 25) for p in np.linspace(-plim, plim, 17)]
        poses = [(y, p, *facefit.lookup(tab, y, p), facefit.lookup_weights(tab, W, y, p) if cj else None) for y, p in dense]
        for oname in (f"eyes_oval_{side}", f"eyes_oval_{side}_rt", f"expr_relaxed_closed_{side}", f"expr_relaxed_closed_{side}_rt"):
            o = bpy.data.objects[oname]
            rt = oname.endswith("_rt")
            fld = f_rt if rt else f_src
            is_eye = oname.startswith("eyes")
            lift = (EO if is_eye else ST)["lift_runtime_m" if rt else "lift_m"]
            base = co(o)
            kb = [k.name for k in o.data.shape_keys.key_blocks[1:]]
            K = {k: co(o, k) - base for k in kb}
            C = [K[n] for n in names if n in K]
            Cc = [K[n + facefit.CLOSED_SUFFIX] for n in names if n + facefit.CLOSED_SUFFIX in K]
            E = edges(o)
            L0 = np.linalg.norm(base[E[:, 0]] - base[E[:, 1]], axis=1)
            mn, mn_at, fl, fl_rigid, dist = 1.0, None, -1.0, -1.0, 0.0
            by_dir = {}
            fmap = np.full(len(poses), -1.0)
            fmap_rigid = np.full(len(poses), -1.0)
            for wm, path in (eye_paths() if is_eye else stroke_paths()):
                P0 = base + sum((v * K[k] for k, v in wm.items() if v and k in K), np.zeros_like(base))
                c_cl = facefit.closed_fraction(wm)
                for ip, (y, p, M, t, wv) in enumerate(poses):
                    P = P0 + (sum(((1 - c_cl) * w * d + c_cl * w * dc for w, d, dc in zip(wv, C, Cc)), np.zeros_like(base))
                              if C else 0.0)
                    q = P @ M.T + t
                    c = fld(q)
                    if c.min() < mn:
                        mn, mn_at = float(c.min()), {"yaw": round(float(y), 3), "pitch": round(float(p), 3), "state": path, "weights": {k: round(float(v), 3) for k, v in wm.items()}}
                    if path in ("open", "arc_mid") and not any(wm.values()):
                        f_here = float((c - lift).max())
                        fl = max(fl, f_here)
                        f_rig = float((fld(P0 @ M.T + t) - lift).max())
                        fl_rigid = max(fl_rigid, f_rig)
                        fmap[ip], fmap_rigid[ip] = f_here, f_rig
                        L = np.linalg.norm(q[E[:, 0]] - q[E[:, 1]], axis=1)
                        dist = max(dist, float(np.abs(L / L0 - 1).max()))
                        d = ("rest" if (y, p) == (0, 0) else "cardinal_yaw" if p == 0 else "cardinal_pitch" if y == 0
                             else "diagonal" if abs(abs(y) / ylim - abs(p) / plim) < 1e-6 else "other")
                        by_dir[d] = max(by_dir.get(d, -1.0), f_here)
            res[oname] = {"fitted_to": "runtime mesh" if rt else "analytic SDF", "nominal_lift_m": lift,
                          "min_clearance_m": round(mn, 6), "min_at": mn_at,
                          "open_float_above_lift_m": round(fl, 6), "open_float_rigid_only_m": round(fl_rigid, 6),
                          "float_by_direction_m": {k: round(v, 6) for k, v in by_dir.items()},
                          "max_edge_distortion": round(dist, 5), "correctives": names,
                          "float_map_m": {"yaw_deg": np.linspace(-ylim, ylim, 25).round(3).tolist(),
                                          "pitch_deg": np.linspace(-plim, plim, 17).round(3).tolist(),
                                          "with_correctives": fmap.reshape(25, 17).round(6).tolist(),
                                          "rigid_only": fmap_rigid.reshape(25, 17).round(6).tolist()},
                          "pass_clearance": mn >= facefit.TARGET_M - 2e-5,
                          "pass_float": (fl <= MAX_FLOAT + 1e-6) if is_eye else None}
        res[f"limits_{side}"] = {"yaw_deg": ylim, "pitch_deg": plim, "dense_samples": len(dense)}
    eyes = [v for k, v in res.items() if k.startswith("eyes")]
    allm = [v for k, v in res.items() if not k.startswith("limits")]
    res["summary"] = {"min_clearance_m": min(v["min_clearance_m"] for v in allm),
                      "eye_float_max_m": max(v["open_float_above_lift_m"] for v in eyes),
                      "eye_float_rigid_only_max_m": max(v["open_float_rigid_only_m"] for v in eyes),
                      "pass_clearance": all(v["pass_clearance"] for v in allm),
                      "pass_float": all(v["pass_float"] for v in eyes)}
    return res


out = {k: run(k) for k in KEYS}   # keys may be body@composite
out = {"pass": all(v["summary"]["pass_clearance"] and v["summary"]["pass_float"] for v in out.values()),
       "summary": {k: v["summary"] for k, v in out.items()}, **out}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
for k, v in out.items():
    if k in ("pass", "summary"):
        continue
    print("GAZEVAL", k, json.dumps(v["summary"]), {n: (r["open_float_above_lift_m"], r["min_clearance_m"])
                                                   for n, r in v.items() if n.startswith(("eyes", "expr"))}, flush=True)
