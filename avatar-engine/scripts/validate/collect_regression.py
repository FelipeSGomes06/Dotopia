"""Aggregate every regression result into one file (stdlib only). Phase 2 · T02, extended in Phase 3 · T01.

  C:/Python314/python.exe scripts/validate/collect_regression.py [previews/<folder>]
Default folder: previews/phase-03-bodies (T02 used previews/phase-02-avatar-system).
Output: <folder>/validation/regression_results.json
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(ROOT / "scripts/lib/dotopia"))
import outputs  # noqa: E402  stdlib-only module
V = ROOT / sys.argv[1] if len(sys.argv) > 1 else outputs.PREVIEWS


def load(p):
    p = V / p
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


out = {}
base = json.loads((ROOT / "previews/phase-02-pixie/phase1_baseline_hashes.json").read_text(encoding="utf-8"))
files = {}
for e in base:
    p = ROOT / e["path"]
    cur = hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else None
    files[e["path"]] = {"unchanged": bool(cur) and cur.startswith(str(e["sha256"]).upper()[:12]), "sha256": cur}
out["phase1_files_unchanged"] = {"pass": all(f["unchanged"] for f in files.values()), "files": files}
g = load("validation/regression_validate_golden.json")
if g:
    c = g["checks"]
    out["phase1_validate_golden_fresh_run"] = {"pass": all(x.get("pass") for x in c.values()),
                                               "passed": sum(1 for x in c.values() if x.get("pass")), "total": len(c)}
fr = {}
for d in sorted((V / "face_regression").glob("*/face_regression.json")):
    r = json.loads(d.read_text(encoding="utf-8"))
    fr[d.parent.name] = {"pass": r["pass"], "frames": r["frames"], "views": r["views"], "failures": len(r["failures"]),
                         "failure_examples": r["failures"][:8]}
out["face_render_regression"] = fr
if "task01_pixie_golden_B" in fr:
    out["face_render_regression_detects_task01_artifact"] = {"pass": not fr["task01_pixie_golden_B"]["pass"]}
c = load("validation/contracts_validation.json")
if c:
    out["attachment_contracts_schema"] = {"pass": c["pass"], "files": c["files"]}
va = load("validation/validation_avatar.json")
if va:
    keep = ("face.", "acc.clearance", "anim.", "regression.")
    out["validate_avatar_subset"] = {k: v["pass"] for k, v in va["checks"].items() if k.startswith(keep)}
    out["validate_avatar_summary"] = va["summary"]
comp = load("compositions.json")
if comp:
    out["compose_clearance_gate"] = {n: r["clearance"]["ok"] for n, r in comp.items()
                                     if not n.startswith("_") and "clearance" in r}
hb2, ha2 = V / "validation/hashes_before_t02.json", V / "validation/hashes_after_t02.json"
if hb2.exists() and ha2.exists():   # Phase 3 · T02: approved assets (sphere, bunny, Golden Sphere) must be identical
    b0, a0 = json.loads(hb2.read_text(encoding="utf-8")), json.loads(ha2.read_text(encoding="utf-8"))
    approved = ("body_sphere.blend", "body_bunny.blend", "body_sphere_golden.blend", "face__sphere.blend", "face__bunny.blend")
    same = {k: b0[k]["sha256"] == a0.get(k, {}).get("sha256") for k in b0}
    appr = {k: v for k, v in same.items() if k.split(":")[0].split("/")[-1] in approved
            or (":acc_headphones" in k and ("__sphere" in k or "__bunny" in k))}
    out["approved_assets_unchanged_t02"] = {"pass": all(appr.values()), "meshes": appr,
                                            "note": "hash da malha base (vértices + polígonos); morphs em keys_sha256 (só depois)"}
    out["changed_by_design_t02"] = {"note": "triângulo: corpo suave + rosto com morphs corretivos + fit do fone; "
                                            "cápsula: lift adaptativo do traço rt (ponta da linha fechada)",
                                    "changed": sorted(k for k, v in same.items() if not v)}
for name in ("gaze_corrective/dense_t02.json", "gaze/dense_t03.json", "gaze/dense_t04.json", "small_size/small_size_all.json"):
    r = load(name)
    if r:
        out[name.split("/")[0]] = {"pass": r.get("pass"), "summary": r.get("summary")}
hb, ha = V / "validation/hashes_before_t03.json", V / "validation/hashes_after_t03.json"
if hb.exists() and ha.exists():   # T03: approved bodies / Golden Sphere meshes before vs after the rebuild
    b0, a0 = json.loads(hb.read_text(encoding="utf-8")), json.loads(ha.read_text(encoding="utf-8"))
    bodies = {k: b0[k]["sha256"] == a0.get(k, {}).get("sha256") for k in b0 if ":body_" in k or "golden" in k}
    faces = {k: b0[k]["sha256"] == a0.get(k, {}).get("sha256") for k in b0 if k not in bodies}
    out["approved_bodies_and_golden_meshes_unchanged"] = {"pass": all(bodies.values()), "meshes": bodies}
    out["shared_face_components_after_adaptive_lift"] = {
        "note": "olhos mudam por design (lift adaptativo, correção 4.2); traços inalterados", "unchanged": faces}
hb3, ha3 = V / "validation/hashes_before_p3t03.json", V / "validation/hashes_after_p3t03.json"
if hb3.exists() and ha3.exists():   # Phase 3 · T03: every approved / Batch I body mesh identical; faces changed by design
    b0, a0 = json.loads(hb3.read_text(encoding="utf-8")), json.loads(ha3.read_text(encoding="utf-8"))
    same = {k: b0[k]["sha256"] == a0.get(k, {}).get("sha256") for k in b0}
    by_design = ("face__sphere.blend", "face__bunny.blend", "face__capsule.blend", "face__flower.blend")
    keep = {k: v for k, v in same.items() if k.split(":")[0].split("/")[-1] not in by_design}
    out["approved_assets_unchanged_p3t03"] = {
        "pass": all(keep.values()), "meshes": keep,
        "note": "corpos (esfera, bunny, Golden Sphere, cápsula, triângulo, flor), rosto do triângulo e fones existentes: "
                "hash da malha base idêntico ao de antes da T03"}
    out["changed_by_design_p3t03"] = {
        "note": "rostos: esfera/bunny (folga densa ≥ 0,6 mm via verify_sub 4 + ponta 0,8 mm), cápsula/flor (morphs corretivos)",
        "changed": sorted(k for k, v in same.items() if not v),
        "unexpected": sorted(k for k, v in keep.items() if not v)}
hb4 = ROOT / "previews/phase-03-task-03/validation/hashes_after_p3t03.json"     # sealed T03 state
ha4 = V / "validation/hashes_after_p3t04.json"
if hb4.exists() and ha4.exists():   # Phase 3 · T04: everything except the frog (runtime body + face) identical to T03
    b0, a0 = json.loads(hb4.read_text(encoding="utf-8")), json.loads(ha4.read_text(encoding="utf-8"))
    common = {k: b0[k]["sha256"] == a0[k]["sha256"] for k in b0 if k in a0}
    frog = {k: v for k, v in common.items() if "frog" in k}
    keep = {k: v for k, v in common.items() if "frog" not in k}
    out["approved_assets_unchanged_p3t04"] = {
        "pass": all(keep.values()), "meshes": keep, "missing_in_t04": sorted(k for k in b0 if k not in a0),
        "note": "todas as malhas registradas na T03 (corpos, rostos, fones) exceto o sapo: hash idêntico ao estado selado da T03"}
    out["changed_by_design_p3t04"] = {
        "note": "sapo: malha runtime do corpo (refino local sob os olhos) e rosto reconstruído; a malha FONTE do corpo deve ficar igual",
        "frog": frog, "new_in_t04": sorted(k for k in a0 if k not in b0)}
    src = [k for k in frog if k.endswith(":body_frog")]
    out["frog_source_mesh_unchanged"] = {"pass": bool(src) and all(frog[k] for k in src), "meshes": src}
out["all_pass"] = all(v.get("pass", True) for k, v in out.items() if isinstance(v, dict) and "pass" in v) and \
    all(r["pass"] for n, r in fr.items() if not n.startswith("task01")) and \
    all(out.get("compose_clearance_gate", {}).values())
out["failed_sections"] = sorted([k for k, v in out.items() if isinstance(v, dict) and v.get("pass") is False]
                               + [f"face_render_regression:{n}" for n, r in fr.items()
                                  if not n.startswith("task01") and not r["pass"]]
                               + [f"compose_clearance_gate:{n}" for n, ok in out.get("compose_clearance_gate", {}).items()
                                  if not ok])
(V / "validation/regression_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print("REGRESSION_ALL_PASS", out["all_pass"])
