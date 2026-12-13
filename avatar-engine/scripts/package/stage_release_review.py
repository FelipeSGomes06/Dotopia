"""Stage the V1 release-candidate review package (stdlib only).

  C:/Python314/python.exe scripts/package/stage_release_review.py

review-package/release-v1-rc/ =
  release/      exports/release-v1-rc (canonical V1 assets + metadata + RELEASE_MANIFEST.json)
  sheets/       the 4 compact sheets (JPEG)
  renders/      crown / bow_tie / mix renders (PNG, 384 px)
  validation/   qa_release_v1.json, accessory attachment fits, catalog validation, stage times
  report/       reports/release-v1/v1-release-candidate-report.md
Then: make_review_zip.py 99 01 review-package/release-v1-rc --name DOTOPIA-V1-Asset-Release-Candidate
"""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "previews/release-v1-rc"
OUT = ROOT / "review-package/release-v1-rc"


def cp(src: Path, dst: Path):
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    elif src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    else:
        print("MISSING", src.relative_to(ROOT))


if OUT.exists():
    shutil.rmtree(OUT)
cp(ROOT / "exports/release-v1-rc", OUT / "release")
for f in sorted((P / "sheets").glob("*.jpg")):
    cp(f, OUT / "sheets" / f.name)
for sub in ("crown", "bow_tie", "mix"):
    for f in sorted((P / sub).glob("*.png")):
        cp(f, OUT / "renders" / sub / f.name)
for f in (P / "validation/qa_release_v1.json", P / "validation/catalog_validation.txt", P / "logs/stage_times.csv",
          ROOT / "source/accessories/acc_crown.attachment.json", ROOT / "source/accessories/acc_bow_tie.attachment.json"):
    cp(f, OUT / "validation" / f.name)
cp(ROOT / "reports/release-v1/v1-release-candidate-report.md", OUT / "report/v1-release-candidate-report.md")
cp(ROOT / "reports/release-v1/v1-release-candidate-report-r2.md", OUT / "report/v1-release-candidate-report-r2.md")
for f in sorted((P / "validation").glob("qa_release_v1__*.json")):
    cp(f, OUT / "validation" / f.name)
cp(ROOT / "reports/phase-04/task-02-progress.md", OUT / "report/phase-04-task-02-suspended-checkpoint.md")
n = sum(1 for p in OUT.rglob("*") if p.is_file())
mib = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / 2**20
print(f"STAGED {n} files, {mib:.2f} MiB -> {OUT.relative_to(ROOT)}")
