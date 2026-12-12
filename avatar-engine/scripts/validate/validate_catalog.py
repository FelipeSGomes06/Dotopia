"""Validate catalog/catalog.json against the DOTOPIA catalog contract.

Stdlib only (no jsonschema dependency). Checks objective rules:
expected counts, id prefixes/format, uniqueness, ui_order sequences,
colour hex format, swatch drift, preset/rule references and the
theoretical combination count.

Usage:  python scripts/validate/validate_catalog.py [path/to/catalog.json]
Exit code 0 = valid, 1 = errors found.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CATALOG = ROOT / "catalog" / "catalog.json"

# category -> (id prefix, expected count from the approved spec)
CATEGORIES = {
    "bodies": ("body_", 11),
    "eyes": ("eyes_", 8),
    "eyewear": ("eyewear_", 6),
    "accessories": ("acc_", 9),
    "colors": ("color_", 10),
    "materials": ("mat_", 2),
}
EXPECTED_COMBINATIONS = 95_040
ID_RE = re.compile(r"^[a-z]+(_[a-z0-9]+)+$")
HEX_RE = re.compile(r"^#[0-9A-F]{6}$")
MAX_SWATCH_DRIFT = 3  # per channel, 0-255
ANCHORS = {"head_anchor", "left_anchor", "right_anchor", "bottom_anchor", "glasses_anchor", None}
PRESET_FIELDS = {
    "body": "bodies", "eyes": "eyes", "eyewear": "eyewear",
    "accessory": "accessories", "color": "colors", "material": "materials",
}


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def validate(catalog: dict) -> list[str]:
    errors: list[str] = []
    all_ids: set[str] = set()
    ids_by_cat: dict[str, set[str]] = {}

    for cat, (prefix, expected) in CATEGORIES.items():
        items = catalog.get(cat)
        if not isinstance(items, list):
            errors.append(f"{cat}: missing or not a list")
            continue
        if len(items) != expected:
            errors.append(f"{cat}: expected {expected} items, found {len(items)}")
        orders = sorted(i.get("ui_order", 0) for i in items)
        if orders != list(range(1, len(items) + 1)):
            errors.append(f"{cat}: ui_order must be 1..{len(items)} without gaps, got {orders}")
        ids_by_cat[cat] = set()
        for item in items:
            iid = item.get("id", "")
            if not ID_RE.match(iid) or not iid.startswith(prefix):
                errors.append(f"{cat}: invalid id '{iid}' (must match {ID_RE.pattern} and start with '{prefix}')")
            if iid in all_ids:
                errors.append(f"duplicate id '{iid}'")
            all_ids.add(iid)
            ids_by_cat[cat].add(iid)

    for body in catalog.get("bodies", []):
        if body.get("family") not in {"radial_body", "sdf_body"}:
            errors.append(f"{body.get('id')}: family must be radial_body or sdf_body")

    for acc in catalog.get("accessories", []):
        if acc.get("anchor", None) not in ANCHORS:
            errors.append(f"{acc.get('id')}: unknown anchor '{acc.get('anchor')}'")

    for col in catalog.get("colors", []):
        srgb, measured = col.get("srgb", ""), col.get("measured_swatch")
        if not HEX_RE.match(srgb):
            errors.append(f"{col.get('id')}: srgb '{srgb}' is not #RRGGBB uppercase")
            continue
        if measured:
            drift = max(abs(a - b) for a, b in zip(hex_to_rgb(srgb), hex_to_rgb(measured)))
            if drift > MAX_SWATCH_DRIFT:
                errors.append(f"{col.get('id')}: srgb {srgb} drifts {drift} from measured swatch {measured}")

    expr_ids = {e.get("id") for e in catalog.get("expressions", [])}
    for preset in catalog.get("presets", []):
        for field, cat in PRESET_FIELDS.items():
            value = preset.get(field)
            if value is not None and value not in ids_by_cat.get(cat, set()):
                errors.append(f"{preset.get('id')}: {field} '{value}' not in {cat}")
        if preset.get("expression") not in expr_ids:
            errors.append(f"{preset.get('id')}: unknown expression '{preset.get('expression')}'")

    for rule in catalog.get("compatibility_rules", []):
        for key in ("a", "b"):
            if rule.get(key) not in all_ids:
                errors.append(f"compatibility rule references unknown id '{rule.get(key)}'")

    combos = math.prod(len(catalog.get(c, [])) for c in CATEGORIES)
    if combos != EXPECTED_COMBINATIONS:
        errors.append(f"theoretical combinations = {combos}, expected {EXPECTED_COMBINATIONS}")
    return errors


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else DEFAULT_CATALOG
    catalog = json.loads(path.read_text(encoding="utf-8"))
    errors = validate(catalog)
    counts = {c: len(catalog.get(c, [])) for c in CATEGORIES}
    combos = math.prod(counts.values())
    print(f"catalog: {path}")
    print(f"counts: {counts}")
    print(f"theoretical combinations: {combos:,}")
    if errors:
        print(f"FAIL — {len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("OK — catalog valid")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
