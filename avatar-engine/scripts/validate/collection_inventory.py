"""Phase 3 · T04 — collection inventory of all 11 bodies, generated ONLY from artifacts (stdlib).

Sources (active task unless noted):
  exports/<task>/*.experimental.glb       runtime triangle counts, morph targets per mesh, file sizes (GLB JSON chunk)
  previews/<task>/components.json         source-mesh triangle counts, gaze limits / mode, adaptive lift
  previews/<task>/gaze/dense_t04.json     strict dense float (source / runtime) and minimum clearance per body
  previews/<task>/diag/<key>.json         runtime rest clearance at vertices AND triangle interiors (diagnose_runtime_face)
  previews/<task>/validation/silhouette_metrics.json, validation_avatar.json, compositions.json
  source/bodies/contracts/*.contract.json, catalog/catalog.json
Reconciliation: runtime body tris from the GLB vs components.json topology (must match) and vs validate_avatar polycount.

  C:/Python314/python.exe scripts/validate/collection_inventory.py
Output: previews/<task>/validation/collection_inventory.json (+ .md table)
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib/dotopia"))
import outputs  # noqa: E402

P, E = outputs.PREVIEWS, outputs.EXPORTS
KEYS = ["sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly",
        "rosette", "rounded_polygon", "rounded_diamond"]
FULL = {"sphere": None, "bunny": "preset_pixie", "capsule": "avatar_capsule_teal_smooth_hp",
        "rounded_triangle": "avatar_triangle_coral_smooth_hp", "flower": "avatar_flower_purple_smooth_hp",
        "frog": "avatar_frog_lime_smooth_hp", "heart": "avatar_heart_pink_smooth_hp",
        "butterfly": "avatar_butterfly_blue_smooth_hp", "rosette": "avatar_rosette_teal_smooth_hp",
        "rounded_polygon": "avatar_polygon_yellow_smooth_hp", "rounded_diamond": "avatar_diamond_magenta_smooth_hp"}
WHITE = {"bunny": "avatar_bunny_lime_smooth", "rounded_triangle": "avatar_triangle_white_smooth",
         "rounded_polygon": "avatar_polygon_white_smooth", "rounded_diamond": "avatar_diamond_white_smooth"}
STRICT, PROV, CLEAR = 0.0010, 0.0015, 0.0006


def jl(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def glb(path):
    if not path.exists():
        return None
    b = path.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    meshes = {}
    for node in j["nodes"]:
        if "mesh" not in node:
            continue
        m = j["meshes"][node["mesh"]]
        t = 0
        tg = 0
        for pr in m["primitives"]:
            acc = j["accessors"][pr["indices"]] if "indices" in pr else j["accessors"][pr["attributes"]["POSITION"]]
            t += acc["count"] // 3
            tg = max(tg, len(pr.get("targets", [])))
        meshes[node["name"]] = {"tris": t, "morph_targets": tg,
                                "target_names": m.get("extras", {}).get("targetNames", [])}
    return {"bytes": len(b), "meshes": meshes}


AVATAR_BUDGET = 6000
AVATAR_EXCEPTIONS = {"frog": "T04: corpo runtime com refino local sob os olhos (4.432 tris, exceção BUDGET_EXCEPTIONS); "
                             "avatar com fones 6.282 tris (+282 sobre ~6.000); sem fones 4.864"}
# sphere / bunny silhouette IoU were measured in earlier phases (not re-measured by body_silhouette_metrics.py)
HIST_IOU = {"sphere": {"value": 0.994, "source": "Fase 1 (Golden Sphere), relatório phase-01"},
            "bunny": {"value": 0.985, "source": "Fase 2, fit_bunny_silhouette.py (orelhas × ref_01)"}}


def main():
    comp = jl(P / "components.json") or {}
    dense = jl(P / "gaze/dense_t04.json") or {}
    sil = jl(P / "validation/silhouette_metrics.json") or {}
    va = jl(P / "validation/validation_avatar.json") or {}
    cat = {b["id"]: b for b in jl(ROOT / "catalog/catalog.json")["bodies"]}
    poly = va.get("info", {}).get("polycount", {})
    checks = va.get("checks", {})
    inv, recon = {}, []
    for k in KEYS:
        bg = glb(E / f"body_{k}.experimental.glb")
        fg = glb(E / f"face_oval_relaxed__{k}.experimental.glb")
        hg = glb(E / f"acc_headphones__{k}.experimental.glb")
        rt_glb = bg["meshes"].get(f"body_{k}_rt", {}).get("tris") if bg else None
        topo = comp.get(f"body_{k}", {}).get("topology", {})
        src_t = topo.get("body_" + k, {}).get("tris") if isinstance(topo.get("body_" + k), dict) else None
        rt_comp = topo.get(f"body_{k}_rt", {}).get("tris") if isinstance(topo.get(f"body_{k}_rt"), dict) else None
        # fallback (bodies not rebuilt in this task are absent from components.json): the topology recorded by
        # validate_avatar (geo.closed.<composition>.body_<k>[_rt]) on the composed .blend
        if src_t is None:
            src_t = next((c["tris"] for n, c in checks.items() if n.startswith("geo.closed.") and n.endswith(f".body_{k}")
                          and "tris" in c), None)
        if rt_comp is None:
            rt_comp = next((c["tris"] for n, c in checks.items() if n.startswith("geo.closed.")
                            and n.endswith(f".body_{k}_rt") and "tris" in c), None)
        face_t = sum(m["tris"] for m in fg["meshes"].values()) if fg else None
        hp_t = sum(m["tris"] for m in hg["meshes"].values()) if hg else None
        dk = next((x for x in dense if x.startswith(k + "@")), None)
        dd = dense.get(dk, {}) if dk else {}
        src_f = max((v.get("open_float_above_lift_m", 0) for n, v in dd.items()
                     if isinstance(v, dict) and n.startswith("eyes_oval") and not n.endswith("_rt")), default=None)
        rt_f = max((v.get("open_float_above_lift_m", 0) for n, v in dd.items()
                    if isinstance(v, dict) and n.startswith("eyes_oval") and n.endswith("_rt")), default=None)
        mincl = min((v.get("min_clearance_m", 1) for n, v in dd.items() if isinstance(v, dict) and "min_clearance_m" in v),
                    default=None)
        diag = jl(P / f"diag/{k}.json") or {}
        interior = min((v.get("rest_interior_clearance_rt_m", 1) for n, v in diag.items()
                        if isinstance(v, dict) and "rest_interior_clearance_rt_m" in v), default=None)
        vclear = min((v.get("rest_vertex_clearance_rt_m", 1) for n, v in diag.items()
                      if isinstance(v, dict) and "rest_vertex_clearance_rt_m" in v), default=None)
        g = comp.get(f"gaze_{k}", {})
        if not g.get("limits_deg"):
            _c = jl(ROOT / f"source/bodies/contracts/body_{k}.contract.json") or {}
            _g = _c.get("slots", {}).get("eyes", {}).get("gaze", {}) or {}
            if "yaw_limit_deg" in _g:
                g = {"limits_deg": [_g["yaw_limit_deg"], _g.get("pitch_limit_deg"), _g.get("roll_per_yaw_deg", 0.0)],
                     "_from": "contract"}
        fb = (jl(ROOT / "source/faces/faces.params.json") or {}).get("bodies", {}).get(k, {})
        mode = "surface_slide+corrective_morphs" if fb.get("gaze_correctives") else \
            ("rigid_bone" if k in ("sphere", "bunny") else "surface_slide")
        morphs = {n: m["morph_targets"] for n, m in (fg["meshes"].items() if fg else [])}
        morphs.update({n: m["morph_targets"] for n, m in (bg["meshes"].items() if bg else [])})
        ctr = jl(ROOT / f"source/bodies/contracts/body_{k}.contract.json") or {}
        s = sil.get(k, {})
        body_checks = {n: c["pass"] for n, c in checks.items() if f".{k}." in n or n.endswith(f".{k}")
                       or any(f".{c_}" in n for c_ in [FULL.get(k) or "§", WHITE.get(k, f"avatar_{k}_white_smooth")])}
        if rt_glb is not None and rt_comp is not None and rt_glb != rt_comp:
            recon.append({"body": k, "glb_runtime_tris": rt_glb, "components_runtime_tris": rt_comp})
        inv[k] = {
            "id": f"body_{k}", "family": cat.get(f"body_{k}", {}).get("family"),
            "catalog_status": cat.get(f"body_{k}", {}).get("status"),
            "source_tris": src_t, "runtime_tris_glb": rt_glb, "runtime_tris_components": rt_comp,
            "face_runtime_tris": face_t, "headphones_runtime_tris": hp_t,
            "avatar_tris_body_face": (rt_glb or 0) + (face_t or 0),
            "avatar_tris_with_headphones": (rt_glb or 0) + (face_t or 0) + (hp_t or 0),
            "gaze_limits_deg": g.get("limits_deg"), "gaze_mode": mode, "morphs_per_mesh": morphs,
            "dense_float_source_m": src_f, "dense_float_runtime_m": rt_f, "dense_min_clearance_m": mincl,
            "runtime_rest_vertex_clearance_m": vclear, "runtime_rest_interior_clearance_m": interior,
            "strict_1mm": {"source": src_f is not None and src_f <= STRICT, "runtime": rt_f is not None and rt_f <= STRICT},
            "provisional_runtime_1_5mm": rt_f is not None and rt_f <= PROV,
            "clearance_0_6mm": mincl is not None and mincl >= CLEAR - 1e-9,
            "interior_positive": interior is not None and interior > 0,
            "front_iou_source_reference": s.get("front_iou_source_reference"),
            "front_iou_source_runtime": s.get("front_iou_source_runtime"),
            "attachment_slots": sorted(ctr.get("slots", {})), "anchors": sorted(ctr.get("anchors", {})),
            "restrictions": ctr.get("restrictions"),
            "glb_bytes": {"body": bg and bg["bytes"], "face": fg and fg["bytes"], "headphones": hg and hg["bytes"]},
            "validate_avatar_checks": {"pass": sum(body_checks.values()), "total": len(body_checks),
                                       "failed": sorted(n for n, v in body_checks.items() if not v)},
            "polycount_validate_avatar": poly.get(FULL.get(k) or "", {}).get(f"body_{k}_rt"),
        }
        tot = inv[k]["avatar_tris_with_headphones"]
        inv[k]["avatar_budget_6000"] = {"pass": tot <= AVATAR_BUDGET, "tris": tot,
                                        "exception": AVATAR_EXCEPTIONS.get(k) if tot > AVATAR_BUDGET else None}
        if inv[k]["front_iou_source_reference"] is None and k in HIST_IOU:
            inv[k]["front_iou_source_reference_historical"] = HIST_IOU[k]
    out = {"_doc": "gerado de artefatos (GLB, components.json, validação densa, diagnóstico runtime, contratos); "
                   "estrito = 1 mm (fonte e runtime); produção provisória = runtime ≤ 1,5 mm com folga ≥ 0,6 mm",
           "task": outputs.TASK, "bodies": inv, "reconciliation_mismatches": recon,
           "totals": {"bodies": len(inv),
                      "strict_source_pass": sum(v["strict_1mm"]["source"] for v in inv.values()),
                      "strict_runtime_pass": sum(v["strict_1mm"]["runtime"] for v in inv.values()),
                      "provisional_runtime_pass": sum(v["provisional_runtime_1_5mm"] for v in inv.values()),
                      "clearance_pass": sum(v["clearance_0_6mm"] for v in inv.values()),
                      "interior_positive": sum(v["interior_positive"] for v in inv.values()),
                      "avatar_budget_6000_pass": sum(v["avatar_budget_6000"]["pass"] for v in inv.values())}}
    (P / "validation").mkdir(parents=True, exist_ok=True)
    (P / "validation/collection_inventory.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    def mm(v):
        return "—" if v is None else f"{v * 1000:.2f}".replace(".", ",")
    def iou(v):
        x = v["front_iou_source_reference"]
        if x is None and v.get("front_iou_source_reference_historical"):
            return f"{v['front_iou_source_reference_historical']['value']:.3f}*".replace(".", ",")
        return "—" if x is None else f"{x:.4f}".replace(".", ",")
    rows = ["| corpo | família | tris fonte | tris runtime (GLB) | avatar c/ fones | olhar | flut. fonte | flut. runtime | folga mín. | folga interior | IoU ref | GLB corpo |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in inv.items():
        lim = v["gaze_limits_deg"]
        rows.append(f"| {k} | {v['family'] or '—'} | {v['source_tris'] or '—'} | {v['runtime_tris_glb']} | "
                    f"{v['avatar_tris_with_headphones']}{' (exceção)' if not v['avatar_budget_6000']['pass'] else ''} | {'±%g°/±%g°' % tuple(lim[:2]) if lim else '—'} | "
                    f"{mm(v['dense_float_source_m'])} | {mm(v['dense_float_runtime_m'])} | {mm(v['dense_min_clearance_m'])} | "
                    f"{mm(v['runtime_rest_interior_clearance_m'])} | {iou(v)} | "
                    f"{(v['glb_bytes']['body'] or 0) // 1024} KiB |")
    rows.append("")
    rows.append("Valores em mm. * = IoU medido em fase anterior (esfera: Fase 1; bunny: Fase 2). Fonte da esfera = malha "
                "golden da Fase 1 (não listada). Avatar = corpo + 2 olhos + 2 traços + fones (runtime, GLB).")
    (P / "validation/collection_inventory.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("INVENTORY", json.dumps(out["totals"]), "mismatches", json.dumps(recon))


main()
