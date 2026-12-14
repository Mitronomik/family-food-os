"""Contract checks for the repository-only archive. No database or private inputs."""

import hashlib
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from scripts import build_retained_source_catalogue as build
from scripts import validate_full_retained_catalogue as ledger


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class CatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = build.snapshot(ledger.ROOT)
        cls.files = build.catalogue(cls.inputs)
        cls.rows = [
            json.loads(line) for line in cls.files["records.jsonl"].splitlines()
        ]
        cls.receipt = json.loads(cls.files["reconciliation.json"])
        cls.manifest = json.loads(cls.files["manifest.json"])

    def test_exact_membership_and_provenance(self):
        expected = {}
        for name in ("other-recipe-inventory.jsonl", "v03-and-dc4-inventory.jsonl"):
            for line, raw in enumerate(
                self.inputs[ledger.PACKAGE + name].splitlines(), 1
            ):
                row = json.loads(raw)
                expected[row["cohort"], row["source_id"]] = (
                    row["source_ref"],
                    row["source_ref_key"],
                    line,
                    digest(raw),
                )
        self.assertEqual(len(expected), 998)
        self.assertEqual(len(self.rows), 1039)
        self.assertEqual(len(self.receipt["outcomes"]), 1039)
        self.assertEqual(len({r["membership_key"] for r in self.rows}), 1039)
        totals = self.receipt["totals"]
        self.assertEqual(totals, self.manifest["totals"])
        self.assertTrue(totals["complete"])
        self.assertEqual(totals["import_errors"], 0)
        self.assertEqual(totals["cohort"], {**ledger.EXPECTED, "FNS430": 41})
        for field in ("cohort", "availability", "disposition"):
            self.assertEqual(Counter(r[field] for r in self.rows), totals[field])
        for number, row in enumerate(self.rows, 1):
            ident = row["cohort"], row["source_id"]
            self.assertEqual(row["membership_key"], "/".join(ident))
            if row["cohort"] != "FNS430":
                self.assertEqual(
                    expected.pop(ident),
                    (
                        row["source_ref"],
                        row["source_ref_key"],
                        row["inventory"]["line"],
                        row["inventory"]["line_sha256"],
                    ),
                )
            self.assertEqual(
                row["source_ref_blob"], ledger.blob(self.inputs[row["source_ref"]])
            )
            self.assertRegex(row["record_sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(row["digest_scope"])
            self.assertIs(row["planner_eligible"], False)
            self.assertIsNone(row["recipe_version_id"])
            self.assertEqual(
                self.receipt["outcomes"][row["membership_key"]],
                {
                    "line": number,
                    "availability": row["availability"],
                    "disposition": row["disposition"],
                },
            )
            for code in row["exception_codes"]:
                self.assertIn(
                    row["membership_key"], self.receipt["exceptions_by_cause"][code]
                )
            for link in row["cross_links"]:
                self.assertIn(
                    link["cohort"] + "/" + link["source_id"], self.receipt["outcomes"]
                )
        self.assertFalse(expected)

    def test_scoped_mr_raw_hashes_repeated_numbers_and_titles(self):
        cards = json.loads(self.inputs[build.MR])["cards"]
        self.assertEqual(len(cards), 214)
        self.assertEqual(len({c["source_card_code"] for c in cards}), 96)
        self.assertLess(len({c["name_ru"] for c in cards}), len(cards))
        rows = {r["source_id"]: r for r in self.rows if r["cohort"] == "v03_RU-MR-2019"}
        for card in cards:
            section, code = card["source_section_code"], card["source_card_code"]
            row = rows.pop(f"mr2019:{section}:{code}")
            self.assertEqual(row["raw_card"]["source_section_code"], section)
            self.assertEqual(row["raw_card"]["source_card_code"], code)
            self.assertEqual(
                row["raw_card_sha256"], digest(card["raw_card_text"].encode())
            )
            self.assertEqual(row["availability"], "RAW_SOURCE_CAPTURED")
            self.assertNotEqual(row["disposition"], "DUPLICATE_OR_EDITION_LINK")
        self.assertFalse(rows)

    def test_all_selection_and_variant_identities(self):
        routes = {
            r["id"]: r for r in map(json.loads, self.inputs[ledger.ROUTES].splitlines())
        }
        self.assertEqual(len(routes), 1473)
        for row in self.rows:
            if row["cohort"].startswith("v03_"):
                for route in row["routes"]:
                    original = routes.pop(route["id"])
                    self.assertEqual(original["card_id"], row["source_id"])
                    self.assertEqual(
                        original["source_variant_id"], route["source_variant_id"]
                    )
                    self.assertEqual(original["selection_id"], route["selection_id"])
        self.assertFalse(routes)

    def test_fns_recovery_and_facts_are_not_cards(self):
        cards = {r["source_id"]: r for r in json.loads(self.inputs[build.FNS])["rows"]}
        raw = self.inputs[ledger.PACKAGE + "fns430-ingredient-facts.txt"].splitlines()
        facts = {
            i: line
            for i, line in enumerate(raw, 1)
            if line and not line.startswith(b"#")
        }
        self.assertEqual((len(cards), len(facts)), (41, 370))
        for row in self.rows:
            if row["cohort"] != "FNS430":
                continue
            card = cards.pop(row["source_id"])
            self.assertEqual(row["printed_card_pages"], card["printed_card_pages"])
            self.assertIs(row["original_pdf_in_inputs"], False)
            self.assertEqual(row["source_sha256"], ledger.FNS_PDF)
            self.assertTrue(row["recovery_ref"])
            self.assertEqual(
                len(row["ingredient_rows"]), card["listed_ingredient_rows"]
            )
            for part in row["ingredient_rows"]:
                line = facts.pop(part["line"])
                self.assertEqual(digest(line), part["sha256"])
                self.assertEqual(int(line.split(b"|")[0]), row["printed_card_pages"][0])
            linked = [
                link["source_id"]
                for link in row["cross_links"]
                if link["cohort"] == "PR4_DATA2"
            ]
            known = card["existing_pr4_data2_source_id"]
            self.assertEqual(linked, [known] if known else [])
        self.assertFalse(cards or facts)

    def test_public_metadata_has_no_payload(self):
        forbidden = {
            "raw_card_text",
            "technology_text_ru",
            "source_native_panel_lexemes",
            "title_source",
            "source_ingredient_rows",
            "facts_ru",
            "ingredient_name",
            "source_words",
            "recipe_name",
            "name_ru",
            "source_title",
        }

        def inspect(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden.intersection(value))
                for child in value.values():
                    inspect(child)
            elif isinstance(value, list):
                for child in value:
                    inspect(child)

        inspect(self.rows)
        for row in self.rows:
            self.assertTrue(row["rights"]["state"])
        for data in self.files.values():
            self.assertNotIn(b"/Users/", data)
            self.assertNotIn(b"drive.google.com", data)

    def test_pins_and_clean_rebuild(self):
        self.assertEqual(
            self.manifest["input_git_blobs"],
            {p: ledger.blob(b) for p, b in self.inputs.items()},
        )
        for name in ("records.jsonl", "reconciliation.json"):
            self.assertEqual(
                self.manifest["output_sha256"][name], digest(self.files[name])
            )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for path, raw in self.inputs.items():
                dest = root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
            self.assertEqual(build.catalogue(build.snapshot(root)), self.files)
            for path, raw in self.inputs.items():
                with self.subTest(path=path):
                    (root / path).write_bytes(raw + b" ")
                    with self.assertRaisesRegex(ValueError, "pin mismatch"):
                        build.snapshot(root)
                    (root / path).write_bytes(raw)
            (root / build.MR).unlink()
            with self.assertRaises(FileNotFoundError):
                build.snapshot(root)

    def test_malformed_missing_duplicate_ledger_rejected(self):
        path = ledger.PACKAGE + "other-recipe-inventory.jsonl"
        lines = self.inputs[path].splitlines()
        for bad in ([b"{"] + lines[1:], lines[:-1], [lines[1]] + lines[1:]):
            with self.assertRaises(ValueError):
                build.catalogue({**self.inputs, path: b"\n".join(bad)})

    def test_replay_check_conflict_and_no_partial_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out"
            with self.assertRaises(ValueError):
                build.publish(self.files, target, check=True)
            with (
                patch.object(
                    Path, "write_bytes", side_effect=[1, OSError("interrupted")]
                ),
                self.assertRaises(OSError),
            ):
                build.publish(self.files, target, check=False)
            self.assertFalse(target.exists())
            self.assertEqual(build.publish(self.files, target, check=False), "FRESH")
            with patch.object(Path, "write_bytes", side_effect=AssertionError):
                self.assertEqual(
                    build.publish(self.files, target, check=False), "EXACT_REPLAY"
                )
                self.assertEqual(
                    build.publish(self.files, target, check=True), "CHECK_PASS"
                )
            for name, data in self.files.items():
                path = target / name
                path.write_bytes(data + b"x")
                for check in (True, False):
                    with self.assertRaisesRegex(ValueError, "conflict"):
                        build.publish(self.files, target, check=check)
                self.assertEqual(path.read_bytes(), data + b"x")
                path.write_bytes(data)
            (target / "records.jsonl").unlink()
            with self.assertRaisesRegex(ValueError, "file set"):
                build.publish(self.files, target, check=False)

    def test_ambiguous_mr_card_is_local_and_batch_is_incomplete(self):
        bundle = json.loads(self.inputs[build.MR])
        card = bundle["cards"][0]
        bundle["cards"].append(card)
        sid = "mr2019:" + card["source_section_code"] + ":" + card["source_card_code"]
        # Exercise the resolver after the outer pin gate, without trusting a new pin.
        damaged = build.catalogue({**self.inputs, build.MR: build.encode(bundle)})
        receipt = json.loads(damaged["reconciliation.json"])
        self.assertFalse(receipt["totals"]["complete"])
        self.assertEqual(receipt["totals"]["import_errors"], 1)
        self.assertEqual(receipt["mr_section_scoped_cards"], 213)
        self.assertEqual(
            receipt["exceptions_by_cause"]["UNRESOLVED_LOCATOR"],
            ["v03_RU-MR-2019/" + sid],
        )
        rows = [json.loads(line) for line in damaged["records.jsonl"].splitlines()]
        self.assertEqual(len(rows), 1039)
        for old, row in zip(self.rows, rows, strict=True):
            if row["source_id"] == sid:
                self.assertEqual(row["availability"], "IMPORT_ERROR")
                self.assertTrue(row["reason"])
            else:
                self.assertEqual(old, row)
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(build, "OUTPUT", Path(tmp) / "out"),
            patch.object(build, "catalogue", return_value=damaged),
            patch("sys.argv", ["build"]),
            patch("builtins.print"),
        ):
            self.assertEqual(build.main(), 2)
            self.assertEqual(
                (build.OUTPUT / "records.jsonl").read_bytes(), damaged["records.jsonl"]
            )

    def test_missing_mr_card_and_bad_raw_hash_do_not_pass(self):
        bundle = json.loads(self.inputs[build.MR])
        bundle["cards"].pop()
        bundle["cards"][0]["raw_card_text"] += "!"
        result = build.catalogue({**self.inputs, build.MR: build.encode(bundle)})
        self.assertEqual(
            json.loads(result["manifest.json"])["totals"]["import_errors"], 2
        )

    def test_explicit_links_and_historical_editions(self):
        def group(name):
            return [r for r in self.rows if r["cohort"] == name]

        history = group("USSR82_PR70_historical")
        index = group("USSR82_v22_13_index")
        self.assertEqual((len(history), len(index)), (68, 350))
        self.assertEqual(sum(r["relationship_rows"] for r in history), 991)
        for row in history:
            self.assertEqual(row["source_version"], "v22.5")
            self.assertEqual(
                row["cross_links"],
                [
                    {
                        "cohort": "USSR82_v22_13_index",
                        "source_id": row["source_id"],
                        "relation": "SHARED_ID_ONLY",
                    }
                ],
            )
            self.assertTrue(row["variant"])
        for row in index:
            self.assertEqual(row["edition"], "v22.13")
            self.assertEqual(
                row["availability"],
                "STRUCTURED_DERIVATIVE_AVAILABLE"
                if row.get("quantity_ref")
                else "INDEX_OR_CROSSWALK_ONLY",
            )
        links = Counter(
            l["relation"] for r in group("PR4_DATA2") for l in r["cross_links"]
        )
        self.assertEqual((links["KEPT_SOURCE"], links["REPLACES_SLOT"]), (3, 27))
        for row in group("PR4_historical"):
            self.assertIsNone(row["source_sha256"])
            self.assertTrue(row["ingredient_count"])
        (r4,) = group("RECIPE_ASSEMBLY_R4_review")
        r3 = next(
            r for r in group("RECIPE_ASSEMBLY_R3_review") if r["source_id"] == "R3-02"
        )
        self.assertNotEqual(r3["membership_key"], r4["membership_key"])
        self.assertEqual(r3["excerpt"], r4["excerpt"])
        self.assertEqual(r4["excerpt"]["page"], 2)
        self.assertEqual(
            r4["excerpt"]["pdf_sha256"], digest(self.inputs[r4["excerpt"]["path"]])
        )
        self.assertNotEqual(r4["source_sha256"], r4["excerpt"]["pdf_sha256"])
        self.assertEqual(
            r4["cross_links"],
            [
                {
                    "cohort": r3["cohort"],
                    "source_id": "R3-02",
                    "relation": "SAME_AFRS_CARD",
                }
            ],
        )
        self.assertEqual(
            [r for r in self.rows if r["disposition"] == "DUPLICATE_OR_EDITION_LINK"],
            [r4],
        )

    def test_missing_rights_do_not_erase_record_or_confer_access(self):
        unknown = {
            r["membership_key"] for r in self.rows if r["rights"]["state"] == "UNKNOWN"
        }
        self.assertTrue(unknown)
        self.assertEqual(
            set(self.receipt["exceptions_by_cause"]["RIGHTS_UNKNOWN"]), unknown
        )
        for row in self.rows:
            if row["availability"] == "SOURCE_BYTES_UNAVAILABLE":
                self.assertIsNone(row["source_sha256"])
                self.assertTrue(row["exception_codes"])
            if row["cohort"] == "v03_ru-school2022":
                self.assertFalse(row["original_pdf_in_inputs"])
                self.assertTrue(row["school_disposition"]["sha256"])

    def test_malformed_source_field_is_local_after_global_validation(self):
        bundle = json.loads(self.inputs[build.MR])
        bundle["cards"][1]["raw_card_text"] = None
        del bundle["cards"][0]["raw_card_sha256"]
        del bundle["cards"][2]["source_section_code"]
        del bundle["cards"][3]["source_card_code"]
        result = build.catalogue({**self.inputs, build.MR: build.encode(bundle)})
        receipt = json.loads(result["reconciliation.json"])
        self.assertEqual(receipt["totals"]["import_errors"], 4)
        self.assertEqual(len(receipt["exceptions_by_cause"]["MISSING_LOCATOR"]), 2)
        self.assertFalse(receipt["totals"]["complete"])
        self.assertEqual(len(receipt["exceptions_by_cause"]["MALFORMED_RECORD"]), 2)
        self.assertEqual(len(receipt["outcomes"]), 1039)

    def test_retained_school_revisions_include_unqualified_rice(self):
        revisions = {}
        for path, raw in self.inputs.items():
            if path.startswith("data/curation/school2022-corpus-prepared-v2/"):
                for entry in json.loads(raw)["records"]:
                    revisions[path, entry["source_recipe_id"]] = digest(
                        build.encode(entry)
                    )
        self.assertEqual(len(revisions), 12)
        for row in self.rows:
            for ref in row.get("source_revisions", []):
                self.assertEqual(ref["key"], row["source_id"])
                self.assertEqual(
                    ref["sha256"], revisions.pop((ref["path"], ref["key"]))
                )
        self.assertFalse(revisions)
        rice = next(
            r for r in self.rows if r["source_id"] == "ru-school2022:recipe:54-6г"
        )
        self.assertEqual(rice["availability"], "STRUCTURED_DERIVATIVE_AVAILABLE")
        self.assertIsNone(rice["recipe_version_id"])
        self.assertIs(rice["planner_eligible"], False)
        self.assertEqual(rice["disposition"], "RETAINED_UNQUALIFIED")

    def test_existing_derivatives_do_not_add_memberships(self):
        mr = [
            r
            for r in self.rows
            if r["cohort"] == "v03_RU-MR-2019" and r.get("prepared_source_ref")
        ]
        self.assertEqual(len(mr), 11)
        for row in self.rows:
            if row["cohort"] == "DC4_other":
                ref = row["retained_text"]
                self.assertEqual(ref["sha256"], digest(self.inputs[ref["path"]]))
            if row["cohort"] == "RECIPE_ASSEMBLY_R1_review" and row["source_id"] in {
                "R1-13",
                "R1-23",
            }:
                self.assertTrue(row["r2_corroboration"]["facts_ref"]["sha256"])
            if row["cohort"] == "USSR82_v22_13_index" and row["source_id"] in {
                "USSR82-267",
                "USSR82-459",
                "USSR82-323",
            }:
                self.assertTrue(row["quantity_ref"]["sha256"])
                self.assertTrue(row["variant"])
            if row["source_id"] == "ru-school2022:recipe:53-19з":
                self.assertTrue(row["step9_source_ref"]["sha256"])

    def test_scoped_rights_are_never_transferred_between_cards(self):
        for row in self.rows:
            if row["cohort"] == "v03_RU-MR-2019":
                if "prepared_source_ref" in row:
                    self.assertEqual(row["rights"]["state"], "REVIEWED")
                    self.assertTrue(row["rights"]["evidence"])
                else:
                    self.assertNotEqual(row["rights"]["state"], "REVIEWED")
            if row["cohort"] == "USSR82_v22_13_index" and "quantity_ref" in row:
                self.assertEqual(
                    row["rights"]["state"], "NEEDS_SEPARATE_PUBLICATION_REVIEW"
                )
        self.assertEqual(sum("fat_thiamin_ref" in r for r in self.rows), 6)
        donor = next(
            r
            for r in self.rows
            if r["cohort"] == "RECIPE_ASSEMBLY_R1_review" and r["source_id"] == "R1-13"
        )
        extra = donor["r2_corroboration"]
        self.assertEqual(len(set(extra["variant_ids"])), 7)
        self.assertTrue(extra["rights"]["evidence"]["sha256"])
        self.assertIsNone(donor["source_sha256"])
