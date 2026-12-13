"""Unit tests for scripts/validate/validate_catalog.py (stdlib unittest).

Run:  python -m unittest discover -s tests -v   (from dotopia-assets/)
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "validate"))

from validate_catalog import DEFAULT_CATALOG, validate  # noqa: E402


class CatalogValidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads(DEFAULT_CATALOG.read_text(encoding="utf-8"))

    def mutated(self):
        return copy.deepcopy(self.catalog)

    def test_real_catalog_is_valid(self):
        self.assertEqual(validate(self.catalog), [])

    def test_missing_body_is_detected(self):
        c = self.mutated()
        c["bodies"].pop()
        errors = validate(c)
        self.assertTrue(any("bodies: expected 11" in e for e in errors), errors)
        self.assertTrue(any("theoretical combinations" in e for e in errors), errors)

    def test_duplicate_id_is_detected(self):
        c = self.mutated()
        c["eyes"][1]["id"] = c["eyes"][0]["id"]
        self.assertTrue(any("duplicate id" in e for e in validate(c)))

    def test_bad_prefix_is_detected(self):
        c = self.mutated()
        c["accessories"][1]["id"] = "headphones"
        self.assertTrue(any("invalid id 'headphones'" in e for e in validate(c)))

    def test_colour_drift_is_detected(self):
        c = self.mutated()
        c["colors"][1]["srgb"] = "#FF0000"
        self.assertTrue(any("drifts" in e for e in validate(c)))

    def test_preset_reference_is_checked(self):
        c = self.mutated()
        c["presets"][0]["accessory"] = "acc_jetpack"
        self.assertTrue(any("acc_jetpack" in e for e in validate(c)))

    def test_rule_reference_is_checked(self):
        c = self.mutated()
        c["compatibility_rules"].append({"type": "forbid", "a": "body_sphere", "b": "acc_nope"})
        self.assertTrue(any("acc_nope" in e for e in validate(c)))


if __name__ == "__main__":
    unittest.main()
