"""Assemble review-package/phase-03/task-04 from generated evidence (copies only; stdlib).

  C:/Python314/python.exe scripts/package/assemble_phase3_task04.py [--manifest-only]
Writes package_manifest.sha256.json (path, bytes, sha256) inside the package. Refuses to run on a sealed package.
Contents (T04 brief §18-20): report, every sheet, original reference crops, body specs + params + fit data, iteration logs,
validation / regression JSONs, updated handoff, ADRs, experimental GLBs, reproducible parameters + generation scripts,
material resources, animation / turntable videos, high-resolution renders of the new bodies.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib/dotopia"))
import outputs  # noqa: E402

PKG = ROOT / "review-package/phase-03/task-04"
outputs.guard(PKG / "package_manifest.sha256.json")
V = ROOT / "previews/phase-03-task-04"
F = V / "final"
X = ROOT / "exports/experimental/phase-03-task-04"
NEWB = ("rosette", "rounded_polygon", "rounded_diamond")
ALLB = ("sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly") + NEWB
M = {ROOT / "reports/phase-03/task-04-report.md": "task-04-report.md",
     ROOT / "reports/phase-03/phase-03-consolidation.md": "phase-03-consolidation.md"}
for p in sorted((V / "sheets").glob("[0-9]*.*")):
    M[p] = f"sheets/{p.name}"
for p in sorted((V / "reference").glob("*.png")):
    M[p] = f"reference-crops/{p.name}"
for p in sorted((V / "silhouette").glob("*.png")):
    M[p] = f"renders/silhouette/{p.name}"
# validation / regression
for p in sorted((V / "validation").glob("*.json")):
    M[p] = f"validation/{p.name}"
for p in sorted((V / "gaze").glob("*.json")):
    M[p] = f"validation/gaze/{p.name}"
M[V / "small_size/small_size_all.json"] = "validation/small_size/small_size_all.json"
for p in sorted((V / "small_size").glob("*/small_size.json")):
    M[p] = f"validation/small_size/{p.parent.name}.json"
for p in sorted((V / "face_regression").glob("*/face_regression.json")):
    M[p] = f"validation/face_regression/{p.parent.name}.json"
for p in sorted((V / "face_regression").glob("avatar_frog_*_B/*_02[67]?.png")):   # frog frame 269 (T03 open failure)
    if p.stem.split("_")[-1] in ("0268", "0269", "0270"):
        M[p] = f"validation/face_regression/frames/{p.parent.name}__{p.name}"
# frog runtime diagnosis (iterations) + per-body runtime diagnosis (all 11 bodies)
for p in sorted((V / "frog").glob("*.json")):
    M[p] = f"validation/frog_runtime/{p.name}"
for p in sorted((V / "diag").glob("*.json")):
    M[p] = f"validation/runtime_diagnosis/{p.name}"
M[V / "components.json"] = "validation/components.json"
M[V / "compositions.json"] = "validation/compositions.json"
M[ROOT / "docs/specifications/data/body_batch3_analysis.json"] = "specs/data/body_batch3_analysis.json"
for p in sorted((V / "analysis").glob("*.png")):
    M[p] = f"specs/analysis/{p.name}"
# high-resolution renders of the new bodies + facial changes on existing bodies
for sub in ("contact", "topology", "attach", "gaze", "modular"):
    for p in sorted((F / sub).glob("*/*.png")):
        M[p] = f"renders/{sub}/{p.parent.name}/{p.name}"
for p in sorted((F / "materials").glob("*/*.png")):
    M[p] = f"renders/materials/{p.parent.name}/{p.name}"
for p in sorted((V / "surface_inspection").glob("*.png")):
    M[p] = f"renders/surface_inspection/{p.name}"
for p in sorted((V / "small_size").glob("*/strip_*.png")):
    M[p] = f"renders/small_size/{p.parent.name}__{p.name}"
for p in sorted((F / "turntable").glob("*/*.mp4")) + sorted((F / "anim").glob("*/*.mp4")):
    M[p] = f"videos/{p.name}"
# models + contracts + reproducible parameters / scripts
for p in sorted(X.glob("*.glb")) + [X / "exports.json"]:
    M[p] = f"glb-experimental/{p.name}"
for k in ALLB:
    M[ROOT / f"source/bodies/contracts/body_{k}.contract.json"] = f"specs/contracts/body_{k}.contract.json"
for k in NEWB:
    M[ROOT / f"docs/specifications/bodies/body_{k}-spec.md"] = f"specs/body_{k}-spec.md"
    M[ROOT / f"source/bodies/body_{k}.params.json"] = f"specs/params/body_{k}.params.json"
M[ROOT / "source/faces/faces.params.json"] = "specs/params/faces.params.json"
for p in sorted((ROOT / "source/materials").glob("*.json")):
    M[p] = f"materials/{p.name}"
for p in sorted((ROOT / "source/materials").rglob("*.png")):
    M[p] = f"materials/{p.relative_to(ROOT / 'source/materials').as_posix()}"
M[ROOT / "source/bodies/body_frog.params.json"] = "specs/params/body_frog.params.json"
for s in ("scripts/generate/fit_batch3_bodies.py", "scripts/lib/dotopia/bodies.py", "scripts/generate/avatar_components.py",
          "scripts/validate/analyze_body_shapes.py", "scripts/validate/diagnose_runtime_face.py",
          "scripts/validate/quick_body_check.py", "scripts/validate/collection_inventory.py",
          "scripts/validate/probe_table_states.py", "scripts/lib/dotopia/accessories.py",
          "scripts/validate/validate_avatar.py", "scripts/run_phase3_t04.sh", "scripts/render/render_t04.sh"):
    M[ROOT / s] = f"generation-scripts/{Path(s).name}"
M[ROOT / "docs/architecture/runtime-integration-handoff.md"] = "runtime-integration-handoff.md"
M[V / "validation/collection_inventory.md"] = "validation/collection_inventory.md"
M[ROOT / "catalog/catalog.json"] = "catalog.json"
for n in ("ADR-0001-blender-cli-source-of-truth.md", "ADR-0002-rigid-hierarchy-no-skinning.md", "ADR-0003-eyes-as-separate-meshes.md", "ADR-0004-runtime-format-and-shading.md"):
    if (ROOT / "docs/adr" / n).exists():
        M[ROOT / "docs/adr" / n] = f"adr/{n}"
M[ROOT / "reports/PROJECT_STATUS.md"] = "PROJECT_STATUS.md"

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
man = {"package": "review-package/phase-03/task-04", "algorithm": "sha256",
       "files": [{"path": p.relative_to(PKG).as_posix(), "bytes": p.stat().st_size,
                  "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
man["count"], man["total_bytes"] = len(files), sum(f["bytes"] for f in man["files"])
(PKG / "package_manifest.sha256.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
print("PACKAGE", man["count"], "files", round(man["total_bytes"] / 2**20, 1), "MiB")
