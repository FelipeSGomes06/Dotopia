"""Phase 3 · T02 — aggregate the small-size facial validation (stdlib only).

  C:/Python314/python.exe scripts/validate/summarise_small_size.py
Reads <previews>/small_size/<composition>/small_size.json, writes <previews>/small_size/small_size_all.json.
Verdict per composition, split by raster mode: "aa" (anti-aliased / supersampled) is the acceptance criterion; "hard"
(1 sample, point sampled) is reported as a renderer characterisation (sub-pixel features alias without AA; see report).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib/dotopia"))
import outputs  # noqa: E402

D = outputs.PREVIEWS / "small_size"
summary, ok = {}, True
for f in sorted(D.glob("*/small_size.json")):
    r = json.loads(f.read_text(encoding="utf-8"))
    res = r["results"]
    aa = {k: v["pass"] for k, v in res.items() if k.endswith(":aa")}
    hard = {k: v["pass"] for k, v in res.items() if k.endswith(":hard")}
    mins = {k: min(v["coverage_min_px"].values()) for k, v in res.items()}
    summary[r["composition"]] = {
        "pass_aa": all(aa.values()), "aa": aa, "hard": hard,
        "hard_failures": {k: res[k]["failures"][:8] for k, v in hard.items() if not v},
        "coverage_min_px": mins,
        "ref_closed_px": {k: {s: v["ref_closed"][s]["coverage_px"] for s in ("left", "right")} for k, v in res.items()}}
    ok &= all(aa.values())
out = {"pass": ok and bool(summary), "criterion": "aa (anti-aliased) must pass at every size and view; hard = characterisation",
       "summary": {k: {"pass_aa": v["pass_aa"], "hard_fail": sorted(k2 for k2, p in v["hard"].items() if not p)}
                   for k, v in summary.items()},
       "detail": summary}
(D / "small_size_all.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print("SMALL_SIZE_ALL", "PASS" if out["pass"] else "FAIL", json.dumps(out["summary"]))
