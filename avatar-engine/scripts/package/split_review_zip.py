"""Mobile transfer split of a verified Review ZIP (CLAUDE.md, Remote Development Protocol) — stdlib only.

  C:/Python314/python.exe scripts/package/split_review_zip.py PHASE TASK [--max-mib 25]
  ex.: split_review_zip.py 03 03  ->  review-package/zips/mobile/DOTOPIA-Phase03-Task03-Review-PartNNofMM-<group>.zip

Source = the verified ZIP review-package/zips/DOTOPIA-PhaseXX-TaskYY-Review.zip. Member bytes are copied as they are
(read from that ZIP, never from the working tree, never regenerated), so the parts hold exactly what the full ZIP holds.
Files are grouped by top-level folder (GROUPS, in this order) and packed in path order into parts no larger than
--max-mib (default 25 MiB, real file size of each ZIP). Each part is an independent conventional ZIP (deflate) with:
  MANIFEST.sha256.json  — the files of this part (path, bytes, sha256)
  SPLIT_INDEX.json      — every part and its file list + the source ZIP's name and sha256
Verification (exit code 0 only if all pass), written to <out>/DOTOPIA-PhaseXX-TaskYY-Review-split.verify.json:
  per part: size <= limit, testzip() CRC, every member re-hashed against the part manifest AND the source manifest;
  together: every file of the source manifest present exactly once, nothing extra.
Phase 3 · T04 (task >= 04, "v2"): names DOTOPIA-PhaseXX-TaskYY-PartNNofMM.zip (no group suffix); a first "review-core"
group puts the reports, every review sheet and the top-level validation summaries in Part01; a master inventory
<out>/DOTOPIA-PhaseXX-TaskYY-MASTER_INVENTORY.json lists every part (zip sha256, size, files with sha256).
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
META = ("MANIFEST.sha256.json", "SPLIT_INDEX.json")
# (group label, top-level entries). Unlisted entries go to the last group.
GROUPS = [
    ("reports-renders", ["task-03-report.md", "task-02-report.md", "PROJECT_STATUS.md", "reference-crops", "reference",
                         "sheets", "renders", "iterations"]),
    ("models-contracts-resources", ["glb-experimental", "specs", "contracts", "materials", "adr", "generation-scripts",
                                    "runtime-integration-handoff.md"]),
    ("videos-evidence", ["videos", "validation"]),
]
V2 = False
HEADER_OVERHEAD = 30 + 46 + 64          # local + central header + data descriptor/extra slack, per member (bytes)


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def deflated_size(b: bytes) -> int:
    co = zlib.compressobj(6, zlib.DEFLATED, -15)
    return min(len(co.compress(b)) + len(co.flush()), len(b) + 64)


CORE = ("review-core", ["sheets", "phase-03-consolidation.md", "PROJECT_STATUS.md", "runtime-integration-handoff.md"])


def is_core(path: str) -> bool:
    """v2 Part01: reports (top-level .md), every sheet, top-level validation summaries (validation/*.json)."""
    parts = path.split("/")
    return (len(parts) == 1 and path.endswith(".md")) or parts[0] == "sheets" or \
        (parts[0] == "validation" and len(parts) == 2 and path.endswith(".json"))


def group_of(path: str, v2: bool = False) -> int:
    if v2:
        if is_core(path):
            return 0
        return 1 + group_of(path)
    top = path.split("/", 1)[0]
    for i, (_, tops) in enumerate(GROUPS):
        if top in tops:
            return i
    return len(GROUPS) - 1


def main():
    argv = sys.argv[1:]
    limit_mib = 25.0
    name = None   # --name NAME: split review-package/zips/NAME.zip (V1 release candidate, 2026-12-12)
    if "--name" in argv:
        i = argv.index("--name")
        name, argv = argv[i + 1], argv[:i] + argv[i + 2:]
    if "--max-mib" in argv:
        i = argv.index("--max-mib")
        limit_mib = float(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    phase, task = argv[0].zfill(2), argv[1].zfill(2)
    limit = int(limit_mib * 1024 * 1024)
    base = f"DOTOPIA-Phase{phase}-Task{task}-Review"
    short = f"DOTOPIA-Phase{phase}-Task{task}"
    if name:
        base, short = name, name
    global V2
    V2 = (int(phase), int(task)) >= (3, 4)   # v2 layout since Phase 3 · T04 (fix 2026-12-11: compared task only)
    src = ROOT / "review-package/zips" / f"{base}.zip"
    out_dir = ROOT / "review-package/zips/mobile"
    out_dir.mkdir(parents=True, exist_ok=True)
    src_sha = sha_file(src)

    with zipfile.ZipFile(src) as zs:
        if zs.testzip() is not None:
            raise SystemExit("source ZIP fails CRC")
        src_man = json.loads(zs.read("MANIFEST.sha256.json"))
        files = src_man["files"]
        # estimate compressed size of each member (same deflate level as the writer)
        est = {}
        for f in files:
            est[f["path"]] = deflated_size(zs.read(f["path"])) + HEADER_OVERHEAD + 2 * len(f["path"].encode())
        big = [p for p, s in est.items() if s > limit - 2 * 1024 * 1024]
        if big:
            raise SystemExit(f"single file too large for one part: {big}")

        # pack: group order, path order inside the group; budget leaves room for the two metadata files
        budget = limit - 1024 * 1024
        parts = []                       # [(group_label, [paths])]
        groups = ([CORE] + GROUPS) if V2 else GROUPS
        for gi, (label, _) in enumerate(groups):
            paths = sorted(f["path"] for f in files if group_of(f["path"], V2) == gi)
            cur, size = [], 0
            for p in paths:
                if cur and size + est[p] > budget:
                    parts.append((label, cur))
                    cur, size = [], 0
                cur.append(p)
                size += est[p]
            if cur:
                parts.append((label, cur))
        n = len(parts)
        by_path = {f["path"]: f for f in files}
        names = [f"{short}-Part{i + 1:02d}of{n:02d}.zip" if V2 else f"{base}-Part{i + 1:02d}of{n:02d}-{label}.zip"
                 for i, (label, _) in enumerate(parts)]
        index = {"source_zip": src.name, "source_zip_sha256": src_sha, "source_files": len(files),
                 "max_part_bytes": limit, "parts": [{"zip": nm, "group": lb, "count": len(ps), "files": ps}
                                                    for nm, (lb, ps) in zip(names, parts)],
                 "_doc": "Each part is an independent ZIP. Extracting all parts into one folder rebuilds the full "
                         "review package (same paths, same bytes; check with each part's MANIFEST.sha256.json)."}
        for old in list(out_dir.glob(f"{base}-Part*.zip")) + list(out_dir.glob(f"{short}-Part*.zip")):
            old.chmod(0o644)
            old.unlink()
        for nm, (label, ps) in zip(names, parts):
            man = {"zip": nm, "source_zip": src.name, "algorithm": "sha256",
                   "files": [by_path[p] for p in ps]}
            man["count"] = len(ps)
            man["total_bytes"] = sum(by_path[p]["bytes"] for p in ps)
            with zipfile.ZipFile(out_dir / nm, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zp:
                for p in ps:
                    zp.writestr(zs.getinfo(p), zs.read(p), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                zp.writestr("MANIFEST.sha256.json", json.dumps(man, indent=1, ensure_ascii=False))
                zp.writestr("SPLIT_INDEX.json", json.dumps(index, indent=1, ensure_ascii=False))

    # verification
    res = {"source_zip": src.relative_to(ROOT).as_posix(), "source_zip_sha256": src_sha, "limit_bytes": limit,
           "parts": []}
    seen = {}
    ok = True
    for nm in names:
        p = out_dir / nm
        with zipfile.ZipFile(p) as z:
            crc = z.testzip()
            man = json.loads(z.read("MANIFEST.sha256.json"))
            members = [m for m in z.namelist() if m not in META]
            mism = [f["path"] for f in man["files"]
                    if sha_bytes(z.read(f["path"])) != f["sha256"] or z.getinfo(f["path"]).file_size != f["bytes"]
                    or by_path.get(f["path"], {}).get("sha256") != f["sha256"]]
            methods = {i.compress_type for i in z.infolist()}
        for m in members:
            seen[m] = seen.get(m, 0) + 1
        r = {"zip": nm, "bytes": p.stat().st_size, "mib": round(p.stat().st_size / 2 ** 20, 2),
             "files": len(members), "members_total": len(members) + len(META),
             "crc_test": "OK" if crc is None else f"BAD {crc}", "sha256_mismatches": mism,
             "deflate_only": methods == {zipfile.ZIP_DEFLATED}, "within_limit": p.stat().st_size <= limit,
             "manifest_matches_members": sorted(members) == sorted(f["path"] for f in man["files"]),
             "zip_sha256": sha_file(p)}
        r["pass"] = (crc is None and not mism and r["deflate_only"] and r["within_limit"]
                     and r["manifest_matches_members"])
        ok &= r["pass"]
        res["parts"].append(r)
    missing = sorted(set(by_path) - set(seen))
    extra = sorted(set(seen) - set(by_path))
    dupes = sorted(k for k, v in seen.items() if v > 1)
    res["union"] = {"source_files": len(by_path), "files_in_parts": sum(seen.values()), "missing": missing,
                    "extra": extra, "duplicated": dupes,
                    "source_bytes": sum(f["bytes"] for f in files)}
    res["union"]["pass"] = not missing and not extra and not dupes and sum(seen.values()) == len(by_path)
    res["pass"] = ok and res["union"]["pass"]
    (out_dir / f"{base}-split.verify.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    if V2:   # master inventory (every part: zip sha256 / size, its files with sha256)
        inv = {"source_zip": src.name, "source_zip_sha256": src_sha, "source_files": len(by_path),
               "source_bytes": res["union"]["source_bytes"], "verification_pass": res["pass"],
               "parts": [{"zip": r["zip"], "zip_bytes": r["bytes"], "zip_sha256": r["zip_sha256"],
                          "group": lb, "files": [by_path[x] for x in ps]}
                         for r, (lb, ps) in zip(res["parts"], parts)],
               "_doc": "Part01 = relatórios, folhas de revisão e resumos de validação; extrair todas as partes na "
                       "mesma pasta reconstrói o pacote completo (mesmos caminhos e bytes)."}
        (out_dir / f"{short}-MASTER_INVENTORY.json").write_text(json.dumps(inv, indent=1, ensure_ascii=False),
                                                                 encoding="utf-8")
    print("SPLIT_VERIFY", json.dumps({k: v for k, v in res.items() if k != "parts"}))
    for r in res["parts"]:
        print("PART", r["zip"], r["mib"], "MiB", r["files"], "files", "PASS" if r["pass"] else "FAIL",
              r["crc_test"], len(r["sha256_mismatches"]))
    sys.exit(0 if res["pass"] else 1)


main()
