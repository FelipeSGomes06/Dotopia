"""Stage timing log (Phase 4 · T02): wall-clock time per execution stage, appended to <PREVIEWS>/logs/stage_times.csv.

  python scripts/lib/dotopia/stagetime.py start STAGE CATEGORY NOTE   -> prints an id
  python scripts/lib/dotopia/stagetime.py end ID [RESULT]
  python scripts/lib/dotopia/stagetime.py summary
CATEGORY: preflight | prototype | generation | rebuild | validation | rendering | packaging | docs
"""
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outputs  # noqa: E402

LOG = outputs.PREVIEWS / "logs/stage_times.csv"
FIELDS = ["id", "stage", "category", "start", "end", "seconds", "note", "result"]


def _rows():
    if not LOG.exists():
        return []
    with LOG.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _write(rows):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(rows)


def main():
    a = sys.argv[1:]
    rows = _rows()
    if a[0] == "start":
        i = str(len(rows) + 1)
        rows.append({"id": i, "stage": a[1], "category": a[2], "start": time.strftime("%Y-%m-%d %H:%M:%S"),
                     "end": "", "seconds": "", "note": " ".join(a[3:]), "result": ""})
        _write(rows)
        print(i)
    elif a[0] == "end":
        for r in rows:
            if r["id"] == a[1]:
                r["end"] = time.strftime("%Y-%m-%d %H:%M:%S")
                t0 = time.mktime(time.strptime(r["start"], "%Y-%m-%d %H:%M:%S"))
                r["seconds"] = str(int(time.time() - t0))
                r["result"] = " ".join(a[2:])
        _write(rows)
    elif a[0] == "summary":
        tot = {}
        for r in rows:
            if r["seconds"]:
                tot[r["category"]] = tot.get(r["category"], 0) + int(r["seconds"])
        for k, v in sorted(tot.items(), key=lambda x: -x[1]):
            print(f"{k:12s} {v / 3600:6.2f} h")


if __name__ == "__main__":
    main()
