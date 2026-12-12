"""Tamper checks for #380 source accounting; never mutate source or DB."""
import json
import unittest
from scripts import validate_full_retained_catalogue as ledger


class LedgerTests(unittest.TestCase):
    def reader(self, changes):
        return lambda path: changes[path] if path in changes else (ledger.ROOT / path).read_bytes()

    def alter_row(self, filename, select, change):
        path = ledger.PACKAGE + filename
        rows = [json.loads(line) for line in (ledger.ROOT / path).read_text().splitlines()]
        row = next(r for r in rows if select(r))
        change(row)
        return path, ("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n").encode()

    def reject(self, changes, message):
        with self.assertRaisesRegex(ValueError, message):
            ledger.validate(self.reader(changes))

    def test_exact_frozen_membership(self):
        result = ledger.validate()
        self.assertEqual(result["memberships"], 1039)
        self.assertEqual(result["v03_routes"], 1473)
        self.assertEqual(result["input_blobs"], 17)
        self.assertEqual(result["new_production_records"], 0)

    def test_reject_duplicate_even_when_count_unchanged(self):
        path = ledger.PACKAGE + "other-recipe-inventory.jsonl"
        lines = (ledger.ROOT / path).read_bytes().splitlines()
        lines[1] = lines[0]
        self.reject({path: b"\n".join(lines) + b"\n"}, "Duplicate membership")

    def test_reject_wrong_locator(self):
        path, raw = self.alter_row("other-recipe-inventory.jsonl",
                                  lambda r: r["cohort"] == "PR4_DATA2",
                                  lambda r: r.update(source_ref_key="wrong"))
        self.reject({path: raw}, "Source locator mismatch")

    def test_reject_moved_route_count(self):
        path, raw = self.alter_row("v03-and-dc4-inventory.jsonl",
                                  lambda r: r["cohort"].startswith("v03_"),
                                  lambda r: r.update(route_count=r["route_count"] + 1))
        self.reject({path: raw}, "Route counts")

    def test_reject_wrong_historical_blocker(self):
        path, raw = self.alter_row("v03-and-dc4-inventory.jsonl",
                                  lambda r: r["cohort"].startswith("v03_"),
                                  lambda r: r.update(historical_r1_blockers=[]))
        self.reject({path: raw}, "Historical blockers")

    def test_reject_promotion(self):
        path, raw = self.alter_row("other-recipe-inventory.jsonl", lambda r: True,
                                  lambda r: r.update(publication_ready=True))
        self.reject({path: raw}, "Promotion")

    def test_reject_changed_input_and_self_reseal(self):
        path = ledger.CROSS
        altered = (ledger.ROOT / path).read_bytes() + b"\n"
        summary_path = ledger.PACKAGE + "v03-and-dc4-summary.json"
        summary = json.loads((ledger.ROOT / summary_path).read_text())
        next(r for r in summary["input_blobs"] if r["path"] == path)["git_blob"] = ledger.blob(altered)
        self.reject({path: altered, summary_path: json.dumps(summary).encode()},
                    "Frozen input blob mismatch")

    def test_reject_wrong_fns_overlap(self):
        path = ledger.PACKAGE + "fns430-source-native.json"
        data = json.loads((ledger.ROOT / path).read_text())
        next(r for r in data["rows"] if r["source_id"] == "FNS430:p52")[
            "existing_pr4_data2_source_id"] = "HARV6-GARDEN-PASTA-SALAD"
        self.reject({path: json.dumps(data).encode()}, "FNS overlaps")

    def test_reject_same_count_numeric_tamper(self):
        path = ledger.PACKAGE + "fns430-source-native.json"
        data = json.loads((ledger.ROOT / path).read_text())
        data["rows"][0]["source_native_panel_lexemes"]["energy_kcal"] = "215"
        self.reject({path: json.dumps(data).encode()}, "Frozen extraction mismatch")

    def test_reject_same_count_ingredient_tamper(self):
        path = ledger.PACKAGE + "fns430-ingredient-facts.txt"
        raw = (ledger.ROOT / path).read_bytes().replace(b"86|1/4 tsp|black pepper", b"86|1/2 tsp|black pepper", 1)
        self.reject({path: raw}, "Frozen extraction mismatch")

    def test_reject_unreviewed_ledger_status_change(self):
        path, raw = self.alter_row("other-recipe-inventory.jsonl", lambda r: True,
                                  lambda r: r.update(status="READY"))
        self.reject({path: raw}, "Frozen extraction mismatch")


if __name__ == "__main__":
    unittest.main()
