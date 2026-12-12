"""Remote Review ZIP (CLAUDE.md, obrigatório desde 2026-12-10) — stdlib only.

  C:/Python314/python.exe scripts/package/make_review_zip.py PHASE TASK [SRC_DIR] [--extra path ...]
  ex.: make_review_zip.py 03 02            -> review-package/zips/DOTOPIA-Phase03-Task02-Review.zip

SRC_DIR defaults to review-package/phase-PHASE/task-TASK (the task's review package). --extra adds further files
or folders (videos, GLBs) under extra/<name>. Writes a conventional ZIP (deflate) containing every file plus
MANIFEST.sha256.json (relative path, bytes, sha256). Excluded on principle: *.blend, *.blend1, caches, logs, temp
files, SEALED.json is kept (it documents immutability). Then VERIFIES: reopens the ZIP, runs testzip() (CRC of every
member) and re-hashes every member against the manifest. Exit code 0 only if everything matches.
Prints one JSON line ZIP_VERIFY {...} for the report. Never modifies the source files.
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXCLUDE_SUFFIX = (".blend", ".blend1", ".log", ".tmp", ".pyc", ".lock")
EXCLUDE_PARTS = ("__pycache__", ".cache", "logs", "tmp", ".locks")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(src: Path, prefix: str):
    files = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file())
    for p in files:
        rel = p.name if src.is_file() else p.relative_to(src).as_posix()
        if p.suffix.lower() in EXCLUDE_SUFFIX or any(part in EXCLUDE_PARTS for part in Path(rel).parts):
            continue
        yield p, (prefix + rel)


def main():
    argv = sys.argv[1:]
    extras = []
    name = None   # --name NAME: custom ZIP name (V1 release candidate, 2026-12-12)
    if "--name" in argv:
        i = argv.index("--name")
        name, argv = argv[i + 1], argv[:i] + argv[i + 2:]
    if "--extra" in argv:
        i = argv.index("--extra")
        extras, argv = argv[i + 1:], argv[:i]
    phase, task = argv[0].zfill(2), argv[1].zfill(2)
    src = Path(argv[2]) if len(argv) > 2 else ROOT / f"review-package/phase-{phase}/task-{task}"
    src = src if src.is_absolute() else ROOT / src
    out = ROOT / "review-package/zips" / (f"{name}.zip" if name else f"DOTOPIA-Phase{phase}-Task{task}-Review.zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.chmod(0o644)
        out.unlink()
    items = list(collect(src, ""))
    for e in extras:
        ep = Path(e) if Path(e).is_absolute() else ROOT / e
        items += list(collect(ep, f"extra/{ep.name}/" if ep.is_dir() else "extra/"))
    names = [a for _, a in items]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        raise SystemExit(f"duplicate archive names: {sorted(dup)[:5]}")
    manifest = {"zip": out.name, "source": src.relative_to(ROOT).as_posix(), "algorithm": "sha256",
                "files": [{"path": a, "bytes": p.stat().st_size, "sha256": sha(p)} for p, a in items]}
    manifest["count"] = len(manifest["files"])
    manifest["total_bytes"] = sum(f["bytes"] for f in manifest["files"])
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p, a in items:
            z.write(p, a)
        z.writestr("MANIFEST.sha256.json", json.dumps(manifest, indent=1, ensure_ascii=False))
    # verification: reopen, CRC test, re-hash each member against the manifest
    with zipfile.ZipFile(out) as z:
        bad_crc = z.testzip()
        man = json.loads(z.read("MANIFEST.sha256.json"))
        mism = [f["path"] for f in man["files"]
                if hashlib.sha256(z.read(f["path"])).hexdigest() != f["sha256"] or z.getinfo(f["path"]).file_size != f["bytes"]]
        members = len(z.namelist())
        methods = {i.compress_type for i in z.infolist()}
    res = {"zip": out.relative_to(ROOT).as_posix(), "zip_bytes": out.stat().st_size, "members": members,
           "files_in_manifest": man["count"], "payload_bytes": man["total_bytes"], "crc_test": "OK" if bad_crc is None else f"BAD {bad_crc}",
           "sha256_mismatches": mism, "deflate_only": methods == {zipfile.ZIP_DEFLATED}, "zip_sha256": sha(out)}
    res["pass"] = bad_crc is None and not mism and members == man["count"] + 1 and res["deflate_only"]
    out.with_suffix(".verify.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("ZIP_VERIFY", json.dumps(res))
    sys.exit(0 if res["pass"] else 1)


main()
