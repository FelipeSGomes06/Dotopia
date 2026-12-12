"""Assemble review-package/phase-03/task-02 from generated evidence (copies only; stdlib).

  C:/Python314/python.exe scripts/package/assemble_phase3_task02.py
Writes package_manifest.sha256.json (path, bytes, sha256) inside the package. Refuses to run on a sealed package.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib/dotopia"))
import outputs  # noqa: E402

PKG = ROOT / "review-package/phase-03/task-02"
outputs.guard(PKG / "package_manifest.sha256.json")
V = ROOT / "previews/phase-03-task-02"
F = V / "final"
X = ROOT / "exports/experimental/phase-03-task-02"
M = {ROOT / "reports/phase-03/task-02-report.md": "task-02-report.md"}
for p in sorted((V / "sheets").glob("[0-9]*.*")):
    M[p] = f"sheets/{p.name}"
for n in ("validation_avatar.json", "regression_results.json", "contracts_validation.json", "silhouette_metrics.json",
          "hashes_before_t02.json", "hashes_after_t02.json", "regression_validate_golden.json"):
    M[V / "validation" / n] = f"validation/{n}"
for n in ("dense_t02.json", "dense_baseline_t01.json", "experiment_triangle.json"):
    M[V / "gaze_corrective" / n] = f"validation/gaze_corrective/{n}"
M[V / "small_size/small_size_all.json"] = "validation/small_size/small_size_all.json"
for p in sorted((V / "small_size").glob("*/small_size.json")):
    M[p] = f"validation/small_size/{p.parent.name}.json"
for p in sorted((V / "face_regression").glob("*/face_regression.json")):
    M[p] = f"validation/face_regression/{p.parent.name}.json"
for p in sorted((V / "flower_diag").glob("*/face_regression.json")):
    M[p] = f"validation/flower_diag/{p.parent.name}.json"
# high-resolution evidence (originals stay in previews/)
for p in sorted((F / "gaze/rounded_triangle").glob("*.png")):
    M[p] = f"renders/gaze_rounded_triangle/{p.name}"
for p in sorted((F / "contact/rounded_triangle").glob("*.png")):
    M[p] = f"renders/contact_rounded_triangle/{p.name}"
for p in sorted((F / "attach/rounded_triangle").glob("*.png")):
    M[p] = f"renders/attach_rounded_triangle/{p.name}"
for n in ("flower_f113_zoom_t01.png", "flower_f113_zoom_t02.png"):
    M[V / n] = f"renders/{n}"
for p in sorted((V / "surface_inspection_after").glob("montage_*.png")):
    M[p] = f"renders/surface_inspection/{p.name}"
for p in sorted((V / "small_size").glob("*/strip_*.png")):
    M[p] = f"renders/small_size/{p.parent.name}__{p.name}"
M[F / "turntable/rounded_triangle/turntable_rounded_triangle_A.mp4"] = "videos/turntable_rounded_triangle_A.mp4"
M[F / "anim/avatar_triangle_coral_smooth_hp/showcase_avatar_triangle_coral_smooth_hp_B.mp4"] = \
    "videos/showcase_avatar_triangle_coral_smooth_hp_B.mp4"
for p in sorted(X.glob("*.glb")) + [X / "exports.json"]:
    M[p] = f"glb-experimental/{p.name}"
for k in ("sphere", "bunny", "capsule", "rounded_triangle", "flower"):
    M[ROOT / f"source/bodies/contracts/body_{k}.contract.json"] = f"specs/contracts/body_{k}.contract.json"
M[ROOT / "docs/specifications/bodies/body_rounded_triangle-spec.md"] = "specs/body_rounded_triangle-spec.md"
M[ROOT / "source/bodies/body_rounded_triangle.params.json"] = "specs/body_rounded_triangle.params.json"
M[ROOT / "source/faces/faces.params.json"] = "specs/faces.params.json"
M[ROOT / "docs/architecture/runtime-integration-handoff.md"] = "runtime-integration-handoff.md"
for n in ("ADR-0002-rigid-hierarchy-no-skinning.md", "ADR-0003-eyes-as-separate-meshes.md"):
    M[ROOT / "docs/adr" / n] = f"adr/{n}"

MANIFEST_ONLY = "--manifest-only" in sys.argv   # re-hash after verify_review_package added package_check.json
missing = [] if MANIFEST_ONLY else [str(s) for s in M if not s.exists()]
if missing:
    raise SystemExit("MISSING " + "; ".join(missing))
if PKG.exists() and not MANIFEST_ONLY:
    shutil.rmtree(PKG)
for s, d in ({} if MANIFEST_ONLY else M).items():
    t = PKG / d
    t.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(s, t)
files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name != "package_manifest.sha256.json")
man = {"package": "review-package/phase-03/task-02", "algorithm": "sha256",
       "files": [{"path": p.relative_to(PKG).as_posix(), "bytes": p.stat().st_size,
                  "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
man["count"], man["total_bytes"] = len(files), sum(f["bytes"] for f in man["files"])
(PKG / "package_manifest.sha256.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
print("PACKAGE", man["count"], "files", round(man["total_bytes"] / 2**20, 1), "MiB")
