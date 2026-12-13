"""Validate every body attachment contract against schemas/body-attachment-contract.schema.json.

Stdlib only (no jsonschema dependency): implements the JSON Schema subset the DOTOPIA schemas use
(type, required, properties, additionalProperties, items, minItems, maxItems, enum, const, pattern,
minimum, exclusiveMinimum, allOf, $ref to #/$defs). Also checks cross-field rules.

  C:\\Python314\\python.exe scripts/validate/validate_contracts.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib/dotopia"))
import outputs  # noqa: E402  stdlib-only (T02 output isolation)
SCHEMA = json.loads((ROOT / "schemas/body-attachment-contract.schema.json").read_text(encoding="utf-8"))
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def is_type(v, t):
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    return isinstance(v, TYPES[t])


def check(v, s, path, errs):
    if "$ref" in s:
        s = {**SCHEMA["$defs"][s["$ref"].split("/")[-1]], **{k: x for k, x in s.items() if k != "$ref"}}
    for sub in s.get("allOf", []):
        check(v, sub, path, errs)
    if "type" in s:
        ts = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(is_type(v, t) for t in ts):
            errs.append(f"{path}: type {type(v).__name__} not in {ts}")
            return
    if "const" in s and v != s["const"]:
        errs.append(f"{path}: != const {s['const']!r}")
    if "enum" in s and v not in s["enum"]:
        errs.append(f"{path}: {v!r} not in {s['enum']}")
    if "pattern" in s and isinstance(v, str) and not re.search(s["pattern"], v):
        errs.append(f"{path}: {v!r} !~ {s['pattern']}")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in s and v < s["minimum"]:
            errs.append(f"{path}: {v} < {s['minimum']}")
        if "exclusiveMinimum" in s and v <= s["exclusiveMinimum"]:
            errs.append(f"{path}: {v} <= {s['exclusiveMinimum']}")
    if isinstance(v, dict):
        for r in s.get("required", []):
            if r not in v:
                errs.append(f"{path}: missing '{r}'")
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                check(x, props[k], f"{path}.{k}", errs)
            elif isinstance(s.get("additionalProperties"), dict):
                check(x, s["additionalProperties"], f"{path}.{k}", errs)
    if isinstance(v, list):
        if "minItems" in s and len(v) < s["minItems"]:
            errs.append(f"{path}: {len(v)} < minItems {s['minItems']}")
        if "maxItems" in s and len(v) > s["maxItems"]:
            errs.append(f"{path}: {len(v)} > maxItems {s['maxItems']}")
        if "items" in s:
            for i, x in enumerate(v):
                check(x, s["items"], f"{path}[{i}]", errs)


def cross_rules(c, errs):
    for k in c["slots"]["headwear"]["keepouts"]:
        if k not in c["keepouts"]:
            errs.append(f"headwear keepout '{k}' not declared in keepouts")
    ex = c["slots"]["expression"]
    morphs = set(ex["morphs"]["eyes"]) | set(ex["morphs"]["stroke"])
    for st, vals in ex["states"].items():
        if set(vals) != morphs:
            errs.append(f"state {st} does not set exactly the declared morphs")
    for tr in ("relax_in", "relax_out"):
        if set(ex["transitions"][tr]) - morphs:
            errs.append(f"transition {tr} keys undeclared morphs")
    for side in ("left", "right"):
        if c["anchors"][f"eye_{side}"]["position"][0] * (1 if side == "left" else -1) <= 0:
            errs.append(f"eye_{side} on the wrong side (character left = +X)")
    lm = ex["lift_m"], c["slots"]["eyes"]["lift_m"]
    if not (lm[0]["source"] > lm[1]["source"] and lm[0]["runtime"] > lm[1]["runtime"]):
        errs.append("stroke lift must exceed eye lift (draw order without z-fighting)")


def main():
    files = sorted((ROOT / "source/bodies/contracts").glob("*.contract.json"))
    out, ok = {}, True
    for f in files:
        c = json.loads(f.read_text(encoding="utf-8"))
        errs = []
        check(c, SCHEMA, "$", errs)
        if not errs:
            cross_rules(c, errs)
        out[f.name] = errs
        ok = ok and not errs
        print(("PASS " if not errs else "FAIL ") + f.name, errs[:8])
    dst = outputs.PREVIEWS / "validation/contracts_validation.json"  # T03; T02 artifact kept
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps({"schema": "schemas/body-attachment-contract.schema.json", "files": out, "pass": ok and bool(files)},
                              indent=2), encoding="utf-8")
    return 0 if ok and files else 1


if __name__ == "__main__":
    sys.exit(main())
