"""Assemble review-package/phase-04/task-02 from generated evidence (copies only; stdlib).

  C:/Python314/python.exe scripts/package/assemble_phase4_task02.py [--manifest-only]
Writes package_manifest.sha256.json (path, bytes, sha256) inside the package. Refuses to run on a sealed package.
Contents (Phase 4 · T02 brief §15-16): report, every sheet (00-12), reference crops, beauty / runtime / expression /
gaze / diversity / contrast renders + prototype evidence, face-regression JSONs (incl. negative controls), small-size
mask JSONs and strips (representative set + controls), validation / regression / coverage / backlog JSONs, eye-style
build data, stage times, experimental GLBs, specs (eye styles, gaze contract, faces.params, body contracts), handoff,
ADRs, roadmap, catalog, project status, generation scripts, showcase videos + key frames.
Not included: .blend work files, raw logs, per-frame regression / mask PNGs (kept on disk), caches.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib/dotopia"))
import outputs  # noqa: E402

PKG = ROOT / "review-package/phase-04/task-02"
outputs.guard(PKG / "package_manifest.sha256.json")
V = ROOT / "previews/phase-04-task-02"
X = ROOT / "exports/experimental/phase-04-task-02"
ALLB = ("sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly",
        "rosette", "rounded_polygon", "rounded_diamond")
M = {ROOT / "reports/phase-04/task-02-report.md": "task-02-report.md"}
for p in sorted((V / "sheets").glob("[0-9]*.*")):
    M[p] = f"sheets/{p.name}"
for p in sorted((V / "reference").glob("*.png")):
    M[p] = f"reference-crops/{p.name}"
# renders
for sub in ("final", "runtime", "expr", "gaze", "diversity", "contrast"):
    for p in sorted((V / sub).glob("*.png")):
        M[p] = f"renders/{sub}/{p.name}"
for p in sorted((V / "face_regression/evidence").glob("*.png")):
    M[p] = f"renders/face_regression_evidence/{p.name}"
# validation / regression / build data
for p in sorted((V / "validation").glob("*.json")):
    M[p] = f"validation/{p.name}"
for p in sorted((V / "face_regression").glob("*/face_regression.json")):
    M[p] = f"validation/face_regression/{p.parent.name}.json"
for p in sorted((V / "small_size_mask").rglob("small_size_mask.json")):
    rel = p.parent.relative_to(V / "small_size_mask").as_posix().replace("/", "__")
    M[p] = f"validation/small_size_mask/{rel}.json"
    for s in sorted(p.parent.glob("strip_*_aa.png")):
        M[s] = f"renders/small_size_mask/{rel}__{s.name}"
for n in ("eye_styles.json", "compositions.json"):
    M[V / n] = f"validation/build/{n}"
M[V / "logs/stage_times.csv"] = "validation/build/stage_times.csv"
for p in sorted((V / "proto").glob("*.png")):
    M[p] = f"renders/prototypes/{p.name}"
for sub in ("sphere", "contrast"):
    for p in sorted((V / "proto" / sub).glob("*.png")):
        M[p] = f"renders/prototypes/{sub}/{p.name}"
# videos + key frames
for p in sorted((V / "videos").glob("*.mp4")):
    M[p] = f"videos/{p.name}"
for st in ("eyes_winged", "eyes_starry", "eyes_ringed", "eyes_half_lidded", "eyes_round"):
    for f in ("0001", "0061", "0119", "0181", "0239", "0301", "0359"):
        p = V / f"videos/{st}_anim/{f}.png"
        if p.exists():
            M[p] = f"videos/keyframes/{st}_{f}.png"
# models + specs + contracts
for p in sorted(X.glob("*.glb")) + [X / "exports.json"]:
    M[p] = f"glb-experimental/{p.name}"
for k in ALLB:
    M[ROOT / f"source/bodies/contracts/body_{k}.contract.json"] = f"specs/contracts/body_{k}.contract.json"
for p in sorted((ROOT / "docs/specifications/eyes").glob("*.md")):
    M[p] = f"specs/eyes/{p.name}"
M[ROOT / "docs/specifications/gaze-interpolation-contract.md"] = "specs/gaze-interpolation-contract.md"
M[ROOT / "docs/architecture/roadmap-v1.md"] = "roadmap-v1.md"
M[ROOT / "source/faces/faces.params.json"] = "specs/params/faces.params.json"
for s in ("scripts/generate/avatar_components.py", "scripts/lib/dotopia/facefit.py", "scripts/lib/dotopia/conform.py",
          "scripts/lib/dotopia/matvariant.py", "scripts/lib/dotopia/gazepose.py", "scripts/compose/compose_dotopia.py",
          "scripts/export/export_avatar_glb.py", "scripts/validate/validate_avatar.py",
          "scripts/validate/face_small_size_mask.py", "scripts/validate/interp_equivalence.py",
          "scripts/validate/face_regression.py", "scripts/validate/proto_t02_eyes.py", "scripts/validate/measure_eye_icons.py",
          "scripts/validate/p4t02_inventory.py", "scripts/lib/dotopia/stagetime.py",
          "scripts/run_phase4_t02.sh", "scripts/render/render_t02.sh", "scripts/render/make_p4t02_sheets.ps1"):
    M[ROOT / s] = f"generation-scripts/{Path(s).name}"
M[ROOT / "docs/architecture/runtime-integration-handoff.md"] = "runtime-integration-handoff.md"
M[ROOT / "catalog/catalog.json"] = "catalog.json"
for p in sorted((ROOT / "docs/adr").glob("ADR-*.md")):
    M[p] = f"adr/{p.name}"
M[ROOT / "reports/PROJECT_STATUS.md"] = "PROJECT_STATUS.md"

MANIFEST_ONLY = "--manifest-only" in sys.argv
missing = [] if MANIFEST_ONLY else [str(s) for s in M if not s.exists()]
if missing:
    raise SystemExit("MISSING " + "; ".join(missing))
dst = list(M.values())
assert len(dst) == len(set(dst)), "duplicate destination"
if PKG.exists() and not MANIFEST_ONLY:
    shutil.rmtree(PKG)
for s, d in ({} if MANIFEST_ONLY else M).items():
    t = PKG / d
    t.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(s, t)
files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name != "package_manifest.sha256.json")
man = {"package": "review-package/phase-04/task-02", "algorithm": "sha256",
       "files": [{"path": p.relative_to(PKG).as_posix(), "bytes": p.stat().st_size,
                  "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]}
man["count"], man["total_bytes"] = len(files), sum(f["bytes"] for f in man["files"])
(PKG / "package_manifest.sha256.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
print("PACKAGE", man["count"], "files", round(man["total_bytes"] / 2**20, 1), "MiB")
