"""Reconcile the frozen source archive. Run as python -m scripts.build_retained_source_catalogue."""

import argparse
import hashlib
import json
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from scripts import validate_full_retained_catalogue as ledger
from scripts.retained_source_adapters import EXTRA_PINS, Adapters, LocatorError

OUTPUT = ledger.ROOT / "data/curation/retained-source-catalogue-v1"
SCHEMA = "retained-source-catalogue/v1"
GENERATOR = "1.0.0"
MR = "data/seed/ru_normative_recipe_corpus/mr_2_4_0162_19.bundle.json"
AUDIT = ledger.PACKAGE + "recovered-source-audit.json"
FNS = ledger.PACKAGE + "fns430-source-native.json"
PINS = {
    **ledger.PINS,
    **{ledger.PACKAGE + name: sha for name, sha in ledger.EXTRACT_PINS.items()},
    ledger.PACKAGE
    + "other-recipe-summary.json": "714389b6612f313a467c54a014e0d36c07dd543a",
    ledger.PACKAGE
    + "v03-and-dc4-summary.json": "42fcfacfccaefcb44b7b87b341617bb873b29219",
    MR: "9210458b9ad81aa3650eccad7935519f8d375432",
    AUDIT: "0999bd939c1c30b650d7d6dff1b272b277694402",
}
ledger.require(not PINS.keys() & EXTRA_PINS.keys(), "Duplicate input pin")
PINS.update(EXTRA_PINS)
AVAILABILITY = {
    "RAW_SOURCE_CAPTURED",
    "STRUCTURED_DERIVATIVE_AVAILABLE",
    "INDEX_OR_CROSSWALK_ONLY",
    "SOURCE_REFERENCE_ONLY",
    "SOURCE_BYTES_UNAVAILABLE",
    "IMPORT_ERROR",
}
DISPOSITIONS = {
    "RETAINED_UNQUALIFIED",
    "SOURCE_REFERENCE_ONLY",
    "DUPLICATE_OR_EDITION_LINK",
}


def encode(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False,
        separators=(",", ":"),
    ).encode("utf-8")


def document(value):
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2)
        + "\n"
    ).encode("utf-8")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(root):
    # Each file is read once. Consumers cannot reopen different bytes after validation.
    inputs = {}
    for path, digest in sorted(PINS.items()):
        source = root / path
        ledger.require(source.resolve() == source, f"Indirect input path: {path}")
        data = source.read_bytes()
        ledger.require(ledger.blob(data) == digest, f"Input pin mismatch: {path}")
        inputs[path] = data
    ledger.validate(inputs.__getitem__)
    recovery = json.loads(inputs[AUDIT])["fns430"]
    card_file = json.loads(inputs[FNS])
    ledger.require(
        recovery["recovered"] is True
        and recovery["primary_pdf_verified"] is True
        and recovery["primary_pdf_sha256"] == ledger.FNS_PDF
        and recovery["operator_package_sha256"] == card_file["operator_package_sha256"]
        and recovery["corrected_package_sha256"]
        == card_file["corrected_operator_package_sha256"]
        and recovery["corrected_ingredient_rows"] == 370
        and recovery["source_panel_matches"] == 533,
        "FNS historical recovery mismatch",
    )
    return inputs


def memberships(inputs):
    for name in ("v03-and-dc4-inventory.jsonl", "other-recipe-inventory.jsonl"):
        path = ledger.PACKAGE + name
        for line, raw in enumerate(inputs[path].splitlines(), 1):
            yield (
                json.loads(raw),
                {"path": path, "line": line, "line_sha256": sha256(raw)},
            )
    for index, card in enumerate(json.loads(inputs[FNS])["rows"]):
        sid = card["source_id"]
        yield (
            {
                "cohort": "FNS430",
                "source_id": sid,
                "source_ref": FNS,
                "source_ref_key": sid,
            },
            {
                "path": FNS,
                "pointer": f"/rows/{index}",
                "canonical_json_sha256": sha256(encode(card)),
            },
        )


def catalogue(inputs):
    entries = ledger.index(
        memberships(inputs), lambda x: (x[0]["cohort"], x[0]["source_id"]), "membership"
    )
    ledger.require(
        Counter(c for c, _ in entries) == {**ledger.EXPECTED, "FNS430": 41},
        "Unexpected membership population",
    )
    adapters = Adapters(inputs)
    records = []
    exceptions = defaultdict(list)
    accounting = {}
    for (cohort, sid), (row, locator) in sorted(entries.items()):
        key = f"{cohort}/{sid}"
        ledger.require(key not in accounting, "Membership key collision")
        try:
            extra = adapters.resolve(row)
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
            # At this boundary a bad record must not suppress unrelated outcomes.
            reason = (
                str(error) if isinstance(error, LocatorError) else "MALFORMED_RECORD"
            )
            extra = {
                "availability": "IMPORT_ERROR",
                "disposition": "SOURCE_REFERENCE_ONLY",
                "exception_codes": ["UNRESOLVED_LOCATOR", reason],
                "reason": reason,
                "record_sha256": None,
                "digest_scope": None,
                "edition": None,
                "variant": None,
                "rights": {"state": "UNKNOWN", "evidence": None},
                "cross_links": [],
            }
        record = {
            **extra,
            "schema_version": SCHEMA,
            "membership_key": key,
            "cohort": cohort,
            "source_id": sid,
            "source_ref": row["source_ref"],
            "source_ref_key": row["source_ref_key"],
            "source_ref_blob": PINS[row["source_ref"]],
            "inventory": locator,
            "scientific_qualification": "NOT_ASSESSED_BY_IMPORT",
            "planner_eligible": False,
            "recipe_version_id": None,
        }
        availability, disposition = record["availability"], record["disposition"]
        ledger.require(
            availability in AVAILABILITY and disposition in DISPOSITIONS,
            f"Invalid outcome: {key}",
        )
        ledger.require(
            disposition != "DUPLICATE_OR_EDITION_LINK" or record["cross_links"],
            f"Missing link: {key}",
        )
        for link in record["cross_links"]:
            ledger.require(
                (link["cohort"], link["source_id"]) in entries,
                f"Unresolved cross-link: {key}",
            )
        for cause in sorted(set(record["exception_codes"])):
            exceptions[cause].append(key)
        records.append(record)
        accounting[key] = {
            "line": len(records),
            "availability": availability,
            "disposition": disposition,
        }

    counts = {
        field: dict(Counter(r[field] for r in records))
        for field in ("cohort", "availability", "disposition")
    }
    errors = counts["availability"].get("IMPORT_ERROR", 0)
    totals = {
        "memberships": len(records),
        "import_errors": errors,
        "complete": errors == 0,
        "planner_eligible": sum(r["planner_eligible"] for r in records),
        "recipe_versions_created": 0,
        **counts,
    }
    fns = json.loads(inputs[FNS])["rows"]
    receipt = {
        "schema_version": SCHEMA,
        "totals": totals,
        "outcomes": accounting,
        "exceptions_by_cause": exceptions,
        "fns430": {
            "cards": len(fns),
            "ingredient_rows": sum(
                len(r.get("ingredient_rows", []))
                for r in records
                if r["cohort"] == "FNS430"
            ),
            "panel_fields": sum(len(c["source_native_panel_lexemes"]) for c in fns),
            "recovery_ref": AUDIT + "#/fns430",
            "original_pdf_in_inputs": False,
        },
        "mr_section_scoped_cards": sum(
            bool(r.get("raw_card_sha256"))
            for r in records
            if r["cohort"] == "v03_RU-MR-2019"
        ),
        "ledger_memberships": len(entries) - len(fns),
    }
    if not errors:
        ledger.require(
            receipt["mr_section_scoped_cards"] == 214
            and receipt["fns430"]["ingredient_rows"] == 370,
            "Incomplete source coverage",
        )
    files = {
        "records.jsonl": b"".join(encode(r) + b"\n" for r in records),
        "reconciliation.json": document(receipt),
    }
    manifest = {
        "schema_version": SCHEMA,
        "generator_version": GENERATOR,
        "generator": "scripts.build_retained_source_catalogue",
        "ledger_baseline": ledger.BASE,
        "input_git_blobs": PINS,
        "input_revision_sha256": sha256(encode(PINS)),
        "totals": totals,
        "output_sha256": {name: sha256(data) for name, data in files.items()},
        "inventory_digest_scope": "JSONL line without newline or sorted compact UTF-8 JSON at pointer",
        "rights": "Metadata and pointers only. No redistribution grant. No private inputs.",
    }
    files["manifest.json"] = document(manifest)
    return files


def publish(files, target, *, check):
    if target.is_symlink():
        raise ValueError("Indirect output directory")
    if target.exists():
        if not target.is_dir() or {p.name for p in target.iterdir()} != files.keys():
            raise ValueError("Output conflict: unexpected file set")
        for name, expected in files.items():
            path = target / name
            if path.is_symlink() or not path.is_file() or path.read_bytes() != expected:
                raise ValueError(f"Output conflict: {name}")
        return "CHECK_PASS" if check else "EXACT_REPLAY"
    if check:
        raise ValueError("Missing catalogue")
    # Publish a complete file set together. A failed stage leaves no partial target.
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "catalogue"
        stage.mkdir()
        for name, data in files.items():
            (stage / name).write_bytes(data)
        stage.rename(target)
    return "FRESH"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify committed bytes without writing"
    )
    args = parser.parse_args()
    try:
        files = catalogue(snapshot(ledger.ROOT))
        result = publish(files, OUTPUT, check=args.check)
        totals = json.loads(files["manifest.json"])["totals"]
    except (OSError, ValueError, KeyError) as error:
        print(f"Catalogue rejected: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"result": result, **totals}, sort_keys=True))
    return 0 if totals["complete"] else 2


if __name__ == "__main__":
    sys.exit(main())
