"""Phase/task output isolation + immutable (sealed) evidence — Phase 3 · T02. Stdlib only (also runs on the system
Python, without numpy): import as `dotopia.outputs` inside Blender, or by file path / CLI elsewhere.

  ACTIVE task  : env DOTOPIA_TASK (e.g. "phase-03/task-02"), default DEFAULT_TASK below.
  PREVIEWS     : working evidence of the active task      (previews/<phase>-<task>/ from T02 on)
  EXPORTS      : experimental GLBs of the active task     (exports/experimental/<phase>-<task>/)
  REVIEW       : review package                           (review-package/<phase>/<task>/)

Sealing a completed directory writes SEALED.json (sha256 + size of every file) and marks every file read-only, so an
accidental overwrite fails at the OS level; guard(path) refuses any write inside a sealed directory with a clear
message; verify(dir) re-hashes against the manifest. Unseal = deliberate, documented human decision (not scripted).

CLI:  python outputs.py previews|exports|review            -> prints the absolute path (POSIX slashes)
      python outputs.py seal DIR TASK [NOTE]  |  verify DIR  |  verify-all
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TASK = "phase-04/task-02"
TASK = os.environ.get("DOTOPIA_TASK", DEFAULT_TASK)
# historical locations (before isolation existed) — kept as delivered, sealed
LEGACY = {"phase-03/task-01": {"previews": "previews/phase-03-bodies", "exports": "exports/experimental/phase-03"},
          "phase-02/task-02": {"previews": "previews/phase-02-avatar-system", "exports": "exports/experimental/phase-02"}}
SEAL = "SEALED.json"


def dirs(task: str = TASK) -> dict:
    phase, t = task.split("/")
    d = LEGACY.get(task, {"previews": f"previews/{phase}-{t}", "exports": f"exports/experimental/{phase}-{t}"})
    return {k: ROOT / v for k, v in {**d, "review": f"review-package/{phase}/{t}"}.items()}


PREVIEWS, EXPORTS, REVIEW = (dirs()[k] for k in ("previews", "exports", "review"))


class SealedError(PermissionError):
    pass


def sealed_root(path) -> Path | None:
    p = Path(path).resolve()
    for d in (p, *p.parents):
        if (d / SEAL).is_file():
            return d
        if d == ROOT:
            break
    return None


def guard(path) -> Path:
    """Call before writing `path` (file or dir). Raises SealedError inside sealed evidence."""
    s = sealed_root(path)
    if s is not None:
        raise SealedError(f"DOTOPIA: '{path}' is inside sealed evidence '{s.relative_to(ROOT)}' "
                          f"({json.loads((s / SEAL).read_text(encoding='utf-8')).get('task')}); write to the active task "
                          f"'{TASK}' instead (outputs.PREVIEWS / EXPORTS / REVIEW)")
    return Path(path)


def out_dir(path) -> Path:
    """guard + mkdir -p."""
    p = guard(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest(d: Path) -> dict:
    d = Path(d)
    files = sorted(p for p in d.rglob("*") if p.is_file() and p.name != SEAL)
    return {p.relative_to(d).as_posix(): {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in files}


def seal(d, task: str, note: str = "") -> dict:
    d = Path(d).resolve()
    if (d / SEAL).exists():
        return json.loads((d / SEAL).read_text(encoding="utf-8"))
    m = manifest(d)
    rec = {"task": task, "sealed_at": _dt.datetime.now().isoformat(timespec="seconds"), "note": note,
           "files": len(m), "bytes": sum(v["bytes"] for v in m.values()), "manifest": m}
    (d / SEAL).write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
    for p in [*d.rglob("*")]:
        if p.is_file():
            os.chmod(p, stat.S_IREAD)
    return rec


def verify(d) -> dict:
    d = Path(d).resolve()
    rec = json.loads((d / SEAL).read_text(encoding="utf-8"))
    now = manifest(d)
    old = rec["manifest"]
    changed = sorted(k for k in old if k in now and now[k]["sha256"] != old[k]["sha256"])
    missing = sorted(k for k in old if k not in now)
    added = sorted(k for k in now if k not in old)
    writable = sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file() and os.access(p, os.W_OK))
    return {"dir": d.relative_to(ROOT).as_posix(), "task": rec["task"], "files": len(old), "changed": changed,
            "missing": missing, "added": added, "writable": writable,
            "pass": not (changed or missing or added or writable)}


def sealed_dirs() -> list[Path]:
    out = []
    for base in ("review-package", "previews", "exports"):
        out += [p.parent for p in (ROOT / base).rglob(SEAL)]
    return sorted(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("previews", "exports", "review"):
        print(dirs()[a[0] if a else "previews"].as_posix())
    elif a[0] == "seal":
        r = seal(ROOT / a[1], a[2], " ".join(a[3:]))
        print("SEALED", a[1], r["files"], r["bytes"])
    elif a[0] == "verify":
        print(json.dumps(verify(ROOT / a[1])))
    elif a[0] == "verify-all":
        res = [verify(d) for d in sealed_dirs()]
        for r in res:
            print("SEAL_VERIFY", r["dir"], r["pass"], r["files"], r["changed"][:3], r["missing"][:3], r["added"][:3], r["writable"][:3])
        print("SEAL_VERIFY_ALL", all(r["pass"] for r in res), len(res))
