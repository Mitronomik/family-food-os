import json
import unittest
from decimal import localcontext
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import foodos_source_agreement as rule


def check(values):
    return rule._compare("MASS_G", values, "a", "NET")


class AgreementTests(unittest.TestCase):
    def test_inclusive_thresholds_no_pre_rounding(self):
        for x, status in [
            (100, "ACCEPTED_3"),
            (103, "ACCEPTED_3"),
            (F("103.0000001"), "ACCEPTED_5"),
            (105, "ACCEPTED_5"),
            (F("105.0000001"), "CONFLICT"),
        ]:
            with self.subTest(x=x):
                self.assertEqual(check({"a": 100, "b": x})["status"], status)

    def test_full_range_preserves_anchor_and_ignores_order(self):
        self.assertEqual(
            check({"a": 102, "b": 100, "c": 105})["accepted_reference"], "102"
        )
        for data in ({"a": 103, "b": 100, "c": 106}, {"c": 106, "a": 103, "b": 100}):
            self.assertIsNone(check(data)["accepted_reference"])

    def test_invalid_or_unknown_not_zero(self):
        for v in (None, -1, True, 1.0, "0"):
            with self.assertRaises(ValueError):
                check({"a": v, "b": 1})
        for v in ({"a": 1}, {"b": 1, "c": 1}, dict(a=1, b=1, c=1, d=1)):
            with self.assertRaises(ValueError):
                check(v)
        with self.assertRaises(ValueError):
            rule._compare("EDIBLE_PCT", {"a": 100, "b": 101}, "a", "RAW")
        self.assertEqual(check({"a": 0, "b": 0})["status"], "ZERO_REVIEW")
        self.assertEqual(check({"a": 0, "b": 1})["status"], "CONFLICT")

    def test_projection_and_replay(self):
        result = rule.report()
        self.assertEqual(result["rows_checked"], 312)
        self.assertEqual(
            len({(r["recipe"], r["projection_v1_index"]) for r in result["rows"]}), 312
        )
        self.assertEqual(result["rows_with_comparisons"], 89)
        self.assertEqual(result["rows_with_accepted_reference"], 76)
        self.assertEqual(result["recipes_with_accepted_reference"], 48)
        self.assertEqual(
            result["accepted_rows_by_product"],
            dict(
                CARROT=11, EGG=10, SALT_IODIZED=47, CHICKEN_BREAST=1, ONION_BULB_FRESH=7
            ),
        )
        self.assertFalse(result["may_publish"] or result["may_assign"])
        with localcontext() as ctx:
            ctx.prec = 2
            self.assertEqual(json.dumps(result), json.dumps(rule.report()))

    def test_each_input_pinned(self):
        for name in rule.PINS:
            with TemporaryDirectory() as td, patch.object(rule, "ROOT", Path(td)):
                path = Path(td) / name
                path.parent.mkdir(parents=True)
                path.write_bytes(b"{}")
                with self.assertRaisesRegex(ValueError, "Изменён вход"):
                    rule._read(name)

    def test_salt_fields_are_independent(self):
        for r in rule.report()["rows"]:
            if r["product"] == rule.SALT:
                sodium, iodine = r["comparisons"]
                self.assertEqual(F(sodium["raw_contribution"]), 384 * F(r["net_g"]))
                self.assertEqual(sodium["status"], "ACCEPTED_3")
                self.assertEqual(iodine["status"], "CONFLICT")
                self.assertNotIn("raw_contribution", iodine)

    def test_yield_is_not_loss_or_consumption(self):
        result = rule.report()
        banana = result["separate_purchase_reference"]["comparison"]
        self.assertEqual(banana["relative_spread_pct"], "25/8")
        self.assertEqual(banana["accepted_reference"], "64")
        self.assertIsNone(check({"a": 36, "b": 34})["accepted_reference"])
        (chicken,) = [r for r in result["rows"] if r["product"] == "CHICKEN_BREAST"]
        self.assertEqual(chicken["recipe"], rule.CHICKEN)
        (decision,) = chicken["comparisons"]
        self.assertEqual(F(decision["accepted_reference"]), F(625, 9))
        self.assertEqual(decision["status"], "ACCEPTED_5")
        self.assertNotIn("raw_contribution", decision)

    def test_vegetables_and_unmatched_rows(self):
        for r in rule.report()["rows"]:
            if r["product"] == "CARROT" and r["recipe"].startswith("MR2019_"):
                early, late = r["comparisons"]
                self.assertEqual(
                    F(early["reference_gross_g"]), F("1.25") * F(r["net_g"])
                )
                self.assertIsNone(late["accepted_reference"])
                self.assertNotIn("reference_gross_g", late)
            if r["product"] == "CARROT_RED_RAW":
                self.assertEqual(r["no_comparison_reason"], "VARIETY_UNVERIFIED")
            if r["product"] == "EGG" and not r["recipe"].startswith("SCHOOL"):
                self.assertFalse(r["has_accepted_reference"])
            if r["product"] == "CABBAGE_GREEN":
                self.assertEqual(r["comparisons"][0]["status"], "CONFLICT")
