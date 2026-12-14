"""Resolve pinned #380 records. Only structural metadata leaves these adapters."""

import csv
import hashlib
import io
import json
from collections import defaultdict

from scripts import validate_full_retained_catalogue as ledger

MR = "data/seed/ru_normative_recipe_corpus/mr_2_4_0162_19.bundle.json"
FNS = ledger.PACKAGE + "fns430-source-native.json"
FACTS = ledger.PACKAGE + "fns430-ingredient-facts.txt"
AUDIT = ledger.PACKAGE + "recovered-source-audit.json"
SCHOOL = ledger.C + "school2022-prepared-nutrition-v1/"
PORTIONS = SCHOOL + "portion-rows.txt"
SCHOOL_PINS = SCHOOL + "source-and-parent-pins.json"
SCHOOL_DISPOSITION = ledger.PACKAGE + "school2022-source-disposition.jsonl"
DC1 = ledger.C + "data-corpus-v1-dc1/"
PR4 = ledger.C + "pr4/"
DATA2 = ledger.C + "pr4-data2/"
EQUIPMENT = DATA2 + "source-equipment-audit.json"
ASSEMBLY = ledger.C + "recipe-assembly-a-"
R1 = ASSEMBLY + "r1/"
R3 = ASSEMBLY + "r3/"
R4 = ASSEMBLY + "r4-n50200/"
RECOVERY = ASSEMBLY + "recovery-b/"
AFRS = R3 + "sources/afrs-prefilter"
KITCHEN = ledger.C + "v22-13-267-kitchen-a/source-manifest.json"

STANDARDIZATION = ASSEMBLY + "r2/sources/afrs-full-excerpt.pdf"
R4_TEXT = R4 + "sources/n50200.txt"
R2 = ASSEMBLY + "r2/"
CANDIDATES = ledger.C + "v22-13-candidate-a/"
DECISIONS = CANDIDATES + "candidate-decisions.json"
QUANTITIES = CANDIDATES + "quantity-process-review.json"
MINERALS = ledger.C + "mr-prepared-minerals-v1/decisions.json"
CHICKEN = ledger.C + "r1f-cooked-nutrition-authority-gate/evidence.json"
SANDWICH = ledger.C + "r2f-sandwich-resilience/publication-specs.json"
SCHOOL_REVISIONS = ledger.C + "school2022-corpus-prepared-v2/"
SCHOOL_V2 = {
    "ru-school2022:recipe:54-6г": SCHOOL_REVISIONS + "revision-2026-12-11.json",
    "ru-school2022:recipe:54-11г": "data/curation/school2022-corpus-prepared-v2/revision-2026-12-11-potato-reviewed-r1.json",
    "ru-school2022:recipe:54-13з": "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-beet-authority-proposal-r1.json",
    "ru-school2022:recipe:54-22г": "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-bulgur-authority-proposal-r2.json",
    "ru-school2022:recipe:54-8г": "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-cabbage-authority-proposal-r2.json",
}

STEP9 = ledger.C + "ru-school2022-step9-recipe-runtime/publication.json"
MR_BATCH = ledger.C + "r3d-final-dc3-batch-gate/frozen-batch.json"
FAT_THIAMIN = ledger.C + "mr-prepared-fat-thiamin-v1/decisions.json"
V22_OBSERVATIONS = CANDIDATES + "source-observations.json"
RICE_VARIANTS = R2 + "rice-variant-matrix.json"
RICE_REVIEW = R2 + "rice-rights-review.json"

EXTRA_PINS = {
    MR_BATCH: "5668323fe8027dcd2cb94c75db8b551cfb525cde",
    FAT_THIAMIN: "45008ed50d763b53472320b298b6f8847f51b479",
    V22_OBSERVATIONS: "7e45726e80fc73040f1b65bfe34c1d1f640e4165",
    RICE_VARIANTS: "892e12bb679a26e87425b6b554da60f79d76c04c",
    RICE_REVIEW: "2219a64b2b3023ce17da602cecfeee55c6a39716",
    STEP9: "725f7618b7b649ecd1ae890d59c6cd653f1239f0",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-11-potato-only.json": "390faa26512f781c1edc02b807303d04da1574f8",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-11.json": "d3640ba184a21e4b82100d84f3c9c92da173df92",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-bulgur-authority-proposal-r1.json": "57b4283a479e87b435cf4ecae8460f09c02158ee",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-cabbage-authority-proposal-r1.json": "4551d0b545d2f3563fe1c71dd72fa756f7afd41d",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-cabbage-candidate-r1.json": "68153f5d187dc99c8bd449e0711d089c4e8ee180",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-simple-sides-candidate-r1.json": "b39ffd0e78b8d88dc123f6378c9d63bbcdb5f267",
    "data/curation/v22-13-candidate-a/quantity-process-review.json": "fae0604e2f6f7158496622af2c3287ad4140f411",
    "data/curation/v22-13-candidate-a/candidate-decisions.json": "c74691f7423e8fffdefb6f1a08be0872b3eb9fce",
    "data/curation/recipe-assembly-a-r2/source-facts.json": "2e9cc1c4f208b00906706da89dd874b8598f3ce0",
    "data/curation/recipe-assembly-a-r2/source-manifest.json": "bf4c3e72820995c9ebdefadf3ff823e7c61de903",
    "data/curation/recipe-assembly-a-r2/sources/afrs-full-excerpt.txt": "fc80f3f68ec5ed5ae2979a07ef920c1446b74b1e",
    "data/curation/r1f-cooked-nutrition-authority-gate/evidence.json": "75b03a1151ebff768e01e5944226c84223e314cd",
    "data/curation/r1f-cooked-nutrition-authority-gate/dietetic-recipes-1988-recipe-303-factual-excerpt.txt": "ebc8cffcc945a282702a2489b8926d9b85c07ca7",
    "data/curation/r2f-sandwich-resilience/publication-specs.json": "b6c6b7a0650527e25a7b1ad23a7ab1b67bbb6ac1",
    "data/curation/r2f-sandwich-resilience/raw-cheese-card.txt": "422103f5c4beacb99cf60fa750695f41ebbddbe8",
    "data/curation/recipe-assembly-a-r2/sources/afrs-full-excerpt.pdf": "30897150aba2ebf910fadc1595dfa48fa56151ee",
    "data/curation/recipe-assembly-a-r4-n50200/sources/n50200.txt": "6e4b8ecb2571d2a8018997cc6f15f0a31ad1c9b6",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-11-potato-reviewed-r1.json": "be80d31530aa0d01fcc1c9f8769c7fe503b9d3e3",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-beet-authority-proposal-r1.json": "a8624f334887ec96c93a27456f6d790928277115",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-bulgur-authority-proposal-r2.json": "2540a3523eb8db947824671db49d9e5eee751e37",
    "data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-cabbage-authority-proposal-r2.json": "fb15a9093485d4d472219d47107c108cb6191640",
    "data/curation/school2022-prepared-nutrition-v1/portion-rows.txt": "5d691dc131a7a4060dc7bcd3b74b41b1db0b0121",
    "data/curation/pr4-data2/source-equipment-audit.json": "61d89701cf305479d938896d0eeb48b5aa3630f1",
    "data/curation/pr4/ingredient-coverage.csv": "1e860a286f86f544d095a9b0c4381a94979e45b4",
    "data/curation/pr4-data2/ingredient-coverage.csv": "23aac9719a109afabe8321375df61d3e5eebf5e2",
    "data/curation/data-corpus-v1-dc1/candidate-recipes.csv": "27ed5f929aeb516b0949329db7fe73ef37453695",
    "data/curation/data-corpus-v1-dc1/source-artifacts.json": "a9930684c58fbb3362f766e09c15278b80bfa16e",
    "data/curation/data-corpus-v1-dc1/source-relationships-part1.csv": "f4542cd7fd68aa5b2bb37cf9ed58dd13e1a7e9fc",
    "data/curation/data-corpus-v1-dc1/source-relationships-part2.csv": "ec097695297f66fc225d4a96714662aff00f6f1b",
    "data/curation/data-corpus-v1-dc1/source-relationships-part3.csv": "8b6eef791ea8569045466902bbef6edd85b68872",
    "data/curation/data-corpus-v1-dc1/source-relationships-part4.csv": "f148887e1b84b06d5d5b58b82082d980c991b39c",
    "data/curation/recipe-assembly-a-r1/rights-review.json": "ba81f9b6bbbfa0a0bc89a136f6c208d05cc97e7d",
    "data/curation/recipe-assembly-a-r1/source-manifest.json": "bfb74dc2a994ae122f93c485064ccb40cd89a10b",
    "data/curation/recipe-assembly-a-r1/source-observations.json": "3010725fd8f517ed05699fa17c639c1c2e35f5be",
    "data/curation/recipe-assembly-a-r1/quantity-authority.json": "7a2709a776625e6ef04c75c7f286d7335bffbdd0",
    "data/curation/recipe-assembly-a-r3/rights-review.json": "e782f6dbbfe35a65199eef290565b7f5abf81d8f",
    "data/curation/recipe-assembly-a-r3/source-manifest.json": "f821b71ec92bc0bd37cb0cea9ac6a8080dc3fa91",
    "data/curation/recipe-assembly-a-r3/source-observations.json": "69b52a81d6c95161c4bd9ff9c7b7111f61671777",
    "data/curation/recipe-assembly-a-r3/quantity-authority.json": "d3f9fab8a87a107ea8d4da1f25fff8a6e7c7a714",
    "data/curation/recipe-assembly-a-r4-n50200/rights-provenance.json": "cb0fc0724c74ac735e710043b1b034d8859d8200",
    "data/curation/recipe-assembly-a-r4-n50200/quantity-authority.json": "b8fc3f056aa599cf0e75e11b091c404f76bb7537",
    "data/curation/recipe-assembly-a-recovery-b/source-manifest.json": "28c60ada542be02c560d5efda41015f6fb136eef",
    "data/curation/v22-13-267-kitchen-a/source-manifest.json": "bdc85f0646c0bfb1c04b82e53127078d737d21a5",
    "data/curation/recipe-assembly-a-r3/sources/afrs-prefilter.txt": "422a40c8e153ac6c665a1892f43dc42c4f75c7ea",
    "data/curation/recipe-assembly-a-r3/sources/afrs-prefilter.pdf": "0a9c8083ffaa819e9bf144287a39c9856434c93e",
}

RAW = "RAW_SOURCE_CAPTURED"
DERIVED = "STRUCTURED_DERIVATIVE_AVAILABLE"
INDEX = "INDEX_OR_CROSSWALK_ONLY"
REFERENCE = "SOURCE_REFERENCE_ONLY"
ABSENT = "SOURCE_BYTES_UNAVAILABLE"
PR70 = "USSR82_PR70_historical"
V22 = "USSR82_v22_13_index"
DONOR = "RECIPE_ASSEMBLY_R1_review"
RECOVERED = "RECIPE_ASSEMBLY_RECOVERY_review"


class LocatorError(ValueError):
    """A membership is retained even when its evidence cannot be resolved."""


def check(condition, reason):
    if not condition:
        raise LocatorError(reason)


def one(rows, field, key):
    matches = [r for r in rows if isinstance(r, dict) and r.get(field) == key]
    check(matches, "MISSING_LOCATOR")
    check(len(matches) == 1, "AMBIGUOUS_LOCATOR")
    return matches[0]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(record):
    return sha(
        json.dumps(
            record,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
    )


def ref(path, key, record):
    return {"path": path, "key": key, "sha256": digest(record)}


def link(cohort, sid, relation):
    return {"cohort": cohort, "source_id": sid, "relation": relation}


def rights(state, evidence):
    return {"state": state, "evidence": evidence}


def outcome(record, availability, *exceptions, **metadata):
    result = {
        "record_sha256": digest(record),
        "digest_scope": "CANONICAL_JSON_SHA256",
        "availability": availability,
        "disposition": "RETAINED_UNQUALIFIED"
        if availability in {RAW, DERIVED}
        else REFERENCE,
        "exception_codes": list(exceptions),
        "rights": rights("UNKNOWN", None),
        "cross_links": [],
        "edition": None,
        "variant": None,
        "source_url": None,
        "source_version": None,
        "source_date": None,
        "source_sha256": None,
        **metadata,
    }
    if result["rights"]["state"] == "UNKNOWN":
        result["exception_codes"].append("RIGHTS_UNKNOWN")
    return result


def line_refs(raw):
    """One-based physical lines. Exclude line terminators from each hash."""
    lines = defaultdict(list)
    for n, line in enumerate(raw.splitlines(), 1):
        if line and not line.startswith(b"#"):
            lines[line.split(b"|", 1)[0].decode()].append(
                {"line": n, "sha256": sha(line)}
            )
    return lines


class Adapters:
    def __init__(self, inputs: dict[str, bytes]):
        self.inputs = inputs
        self.docs = {p: json.loads(b) for p, b in inputs.items() if p.endswith(".json")}
        self.csv = {
            p: list(csv.DictReader(io.StringIO(b.decode(), newline="")))
            for p, b in inputs.items()
            if p.endswith(".csv")
        }
        self.audit = self.docs[AUDIT]
        self.fns = self.docs[FNS]
        self.facts = line_refs(inputs[FACTS])
        self.portions = line_refs(inputs[PORTIONS])
        self.cross = [json.loads(line) for line in inputs[ledger.CROSS].splitlines()]
        self.school = [
            json.loads(line) for line in inputs[SCHOOL_DISPOSITION].splitlines()
        ]
        self.routes = defaultdict(list)
        for line in inputs[ledger.ROUTES].splitlines():
            route = json.loads(line)
            self.routes[route["card_id"]].append(route)
        self.mr = self.docs[MR]
        self.pr4 = self.docs[DATA2 + "recipe-corpus.json"]["recipes"]

    def resolve(self, row: dict) -> dict:
        cohort, sid, path, key = (
            row[k] for k in ("cohort", "source_id", "source_ref", "source_ref_key")
        )
        if path == ledger.CROSS:
            record = one(self.cross, "id", key)
            check(record["source_record_id"] == sid, "CROSSWALK_MISMATCH")
            if cohort == PR70:
                return self.historical(record, sid)
            return self.v03(record, sid)
        check(key == sid, "LOCATOR_KEY_MISMATCH")
        if cohort == V22:
            record = one(self.csv[path], "source_recipe_id", sid)
            links = []
            if any(r["id"] == "pr70:" + sid for r in self.cross):
                links.append(link(PR70, sid, "SHARED_ID_ONLY"))
            if sid in {"USSR82-267", "USSR82-369"}:
                links.append(link(RECOVERED, sid, "SHARED_ID_ONLY"))
            derivative = {}
            if sid in self.docs[QUANTITIES]["recipes"]:
                decision = one(
                    self.docs[DECISIONS]["candidates"], "source_recipe_id", sid
                )
                check(
                    self.docs[DECISIONS]["source_checkpoint_sha256"]
                    == self.audit["ussr82"]["archive_sha256"],
                    "V22_ARCHIVE_MISMATCH",
                )
                review = self.docs[QUANTITIES]["recipes"][sid]
                observations = self.docs[V22_OBSERVATIONS]
                check(
                    observations["operation"]
                    == self.docs[QUANTITIES]["operation"]
                    == self.docs[DECISIONS]["operation"]
                    == "V22-13-CANDIDATE-A",
                    "V22_REVIEW_MISMATCH",
                )
                policy = observations["rights_decision"]
                derivative.update(
                    rights=rights(
                        policy["status"],
                        ref(V22_OBSERVATIONS, "/rights_decision", policy),
                    ),
                    quantity_ref=ref(QUANTITIES, sid, review),
                    candidate_ref=ref(DECISIONS, sid, decision),
                    variant=sorted(k for k in review if k.startswith("variant_")),
                )
            return outcome(
                record,
                DERIVED if derivative else INDEX,
                "ARCHIVE_OUTSIDE_INPUTS",
                **derivative,
                edition="v22.13",
                cross_links=links,
                digest_scope="CSV_ROW_CANONICAL_JSON_SHA256",
                recovery_ref=AUDIT + "#/ussr82",
                archive_sha256=self.audit["ussr82"]["archive_sha256"],
            )
        if cohort == "FNS430":
            return self.panel(sid)
        if cohort == "DC4_other":
            record = one(
                self.docs[path]["audit"]["catalogue"]["recipes"], "canonical_code", sid
            )
            return self.dc4(record, sid)
        if cohort.startswith("PR4_"):
            return self.pr4_card(path, sid)
        return self.assembly(path, sid)

    def dc4(self, record, sid):
        # The retained texts have their own hashes. Neither is the upstream PDF.
        if sid == "BOILED_CHICKEN_MAIN_PRODUCT":
            doc = self.docs[CHICKEN]
            card = one(
                (t["production_recipe"] for t in doc["targets"]), "canonical_code", sid
            )
            source = doc["source_receipts"]["boiled_chicken_75g"]
            check(
                card["source_recipe_id"]
                == source["source_recipe_id"] + "_VARIANT_" + source["source_variant"],
                "CHICKEN_VARIANT_MISMATCH",
            )
            text = source["durable_artifact_path"]
            expected = source["durable_artifact_sha256"]
            locator = ref(CHICKEN, "/source_receipts/boiled_chicken_75g", source)
            evidence = {
                "edition": card["source_name"],
                "variant": [source["source_variant"]],
                "source_url": source["source_locator"],
                "source_recipe_id": source["source_recipe_id"],
                "source_kind": source["artifact_kind"],
                "verified_at": source["last_verified_at"],
                "derivative_ref": ref(CHICKEN, "/targets/1/production_recipe", card),
            }
        else:
            doc = self.docs[SANDWICH]
            check(sid in doc["recipes"], "MISSING_SANDWICH")
            receipt = doc["recipes"][sid]["source_receipt"]
            source = doc["source"]
            text = source["retained_source_path"]
            expected = source["retained_source_sha256"]
            check(
                receipt["source_document_sha256"] == expected
                and receipt["source_recipe_id"]
                == source["publication_source_recipe_id"]
                and receipt["source_discovery_recipe_id"]
                == source["discovery_source_recipe_id"],
                "SANDWICH_RECEIPT_MISMATCH",
            )
            locator = ref(SANDWICH, "/source", source)
            evidence = {
                "edition": source["source_name"],
                "source_version": receipt["source_version"],
                "source_url": receipt["source_url"],
                "source_recipe_id": receipt["source_recipe_id"],
                "discovery_source_recipe_id": source["discovery_source_recipe_id"],
                "source_kind": source["source_data_type"],
                "source_card_sha256": receipt["exact_source_card_sha256"],
                "derivative_ref": ref(
                    SANDWICH, "/recipes/" + sid + "/source_receipt", receipt
                ),
            }
        check(
            text in self.inputs and sha(self.inputs[text]) == expected,
            "RETAINED_TEXT_MISMATCH",
        )
        return outcome(
            record,
            RAW,
            **evidence,
            source_sha256=expected,
            retained_text={"path": text, "sha256": expected},
            rights=rights(source["rights_review_status"], locator),
        )

    def mr_review(self, card, prepared):
        """Limit the cited factual-use reviews to their selected cards and variants."""
        code = card["source_card_code"]
        section = card["source_section_code"]
        doc = self.mr["document"]
        extra = {"rights_scope": "BOUNDED_FACTUAL_FIELDS_ONLY"}
        if prepared["recipe_code"] == "HARD_BOILED_EGG":
            source = self.docs[CHICKEN]["source_receipts"]["hard_boiled_egg"]
            check(
                source["source_section_code"] == section
                and source["source_card_code"] == code
                and source["raw_card_sha256"] == card["raw_card_sha256"]
                and source["source_locator"] == card["source_page_url"]
                and source["durable_artifact_path"] == MR,
                "EGG_REVIEW_MISMATCH",
            )
            locator = ref(CHICKEN, "/source_receipts/hard_boiled_egg", source)
        else:
            batch = self.docs[MR_BATCH]
            source = batch["source"]
            selected = one(batch["selected"], "canonical_code", prepared["recipe_code"])
            check(
                selected["source_section_code"] == section
                and selected["source_card_code"] == code
                and selected["source_card_raw_sha256"] == card["raw_card_sha256"]
                and selected["source_page_url"] == card["source_page_url"]
                and selected["source_variant"] == prepared["variant"]
                and source["bundle_path"] == MR,
                "MR_BATCH_REVIEW_MISMATCH",
            )
            locator = ref(MR_BATCH, "/source", source)
            extra["selected_ref"] = ref(MR_BATCH, selected["canonical_code"], selected)
        check(
            source["source_document_raw_bytes_sha256"] == doc["raw_bytes_sha256"]
            and source["source_document_raw_text_sha256"] == doc["raw_text_sha256"],
            "MR_REVIEW_DOCUMENT_MISMATCH",
        )
        extra["rights"] = rights(source["rights_review_status"], locator)
        supplement = self.docs[FAT_THIAMIN]
        if code in supplement["cards"]:
            fields = supplement["cards"][code]
            check(
                supplement["section"] == section
                and supplement["document_sha256"] == doc["raw_bytes_sha256"]
                and supplement["predecessor_manifest_sha256"]
                == sha(self.inputs[MINERALS])
                and all(
                    fields[key] == prepared[key]
                    for key in (
                        "source_card_sha256",
                        "recipe_code",
                        "variant",
                        "output_g",
                    )
                ),
                "MR_FAT_THIAMIN_MISMATCH",
            )
            extra["fat_thiamin_ref"] = ref(FAT_THIAMIN, code, fields)
        return extra

    def v03(self, record, sid):
        routes = self.routes[sid]
        check(
            len(routes) == len(record["route_ids"])
            and {r["id"] for r in routes} == set(record["route_ids"]),
            "ROUTE_MISMATCH",
        )
        evidence = {
            "edition": record["edition_namespace"],
            "variant": sorted({r["source_variant_id"] for r in routes}),
            "route_ref": ledger.ROUTES,
            "routes": [
                {
                    "id": r["id"],
                    "source_variant_id": r["source_variant_id"],
                    "selection_id": r["selection_id"],
                    "sha256": digest(r),
                }
                for r in routes
            ],
        }
        if record["edition_namespace"] == "RU-MR-2019":
            _, section, code = sid.split(":", 2)
            card = one(
                (
                    c
                    for c in self.mr["cards"]
                    if isinstance(c, dict) and c.get("source_section_code") == section
                ),
                "source_card_code",
                code,
            )
            check(
                sha(card["raw_card_text"].encode()) == card["raw_card_sha256"],
                "RAW_CARD_HASH_MISMATCH",
            )
            doc = self.mr["document"]
            minerals = self.docs[MINERALS]
            if minerals["section"] == section and code in minerals["cards"]:
                prepared = minerals["cards"][code]
                check(
                    minerals["document_sha256"] == doc["raw_bytes_sha256"]
                    and prepared["source_card_sha256"] == card["raw_card_sha256"],
                    "MR_DERIVATIVE_MISMATCH",
                )
                evidence.update(
                    **self.mr_review(card, prepared),
                    prepared_source_ref=ref(MINERALS, code, prepared),
                    prepared_variant=prepared["variant"],
                )
            return outcome(
                record,
                RAW,
                **evidence,
                source_url=card["source_page_url"],
                source_version=doc["source_version"],
                retrieved_at=doc["retrieved_at"],
                recovery_ref=AUDIT + "#/mr2019",
                document_bytes_sha256=doc["raw_bytes_sha256"],
                document_publication_policy=doc["publication_policy"],
                raw_card_sha256=card["raw_card_sha256"],
                raw_card={
                    "path": MR,
                    "source_section_code": section,
                    "source_card_code": code,
                    "sha256": digest(card),
                },
            )
        pins = self.docs[SCHOOL_PINS]
        code = sid.removeprefix("ru-school2022:recipe:")
        status = one(self.school, "source_id", sid)
        evidence.update(
            source_url=pins["document_url"],
            source_sha256=pins["document_sha256"],
            original_pdf_in_inputs=False,
            recovery_ref=AUDIT + "#/school2022",
            school_disposition=ref(SCHOOL_DISPOSITION, sid, status),
            source_pair_disposition=status["source_pair_disposition"],
        )
        if sid == "ru-school2022:recipe:53-19з":
            doc = self.docs[STEP9]
            source = doc["source"]
            version = doc["recipe"]["version"]
            check(
                version["source_recipe_id"] == sid
                and version["source_document_sha256"]
                == source["pdf_sha256"]
                == pins["document_sha256"]
                and version["source_url"]
                == source["official_url"]
                == pins["document_url"]
                and source["archive_sha256"] == self.audit["corpus_archive_sha256"],
                "STEP9_SOURCE_MISMATCH",
            )
            locator = ref(STEP9, "/recipe/version", version)
            return outcome(
                record,
                DERIVED,
                "PDF_OUTSIDE_INPUTS",
                **evidence,
                rights=rights(version["rights_review_status"], locator),
                step9_source_ref=locator,
                source_version=version["source_version"],
                retrieved_at=version["source_retrieved_at"],
                step9_document_ref=ref(STEP9, "/source", source),
                step9_lineage_ref=ref(STEP9, "/lineage", doc["lineage"]),
            )
        if sid in SCHOOL_V2:
            revisions = []
            for path in sorted(p for p in self.docs if p.startswith(SCHOOL_REVISIONS)):
                rows = self.docs[path]["records"]
                if not any(
                    isinstance(r, dict) and r.get("source_recipe_id") == sid
                    for r in rows
                ):
                    continue
                revision = one(rows, "source_recipe_id", sid)
                route = one(routes, "id", revision["source_route_id"])
                check(
                    route["source_variant_id"] == revision["source_variant_id"]
                    and self.docs[path]["edition_sha256"] == pins["document_sha256"]
                    and revision["source_locator"] == pins["document_url"],
                    "SCHOOL_DERIVATIVE_MISMATCH",
                )
                revisions.append(ref(path, sid, revision))
            locator = one(revisions, "path", SCHOOL_V2[sid])
            source = one(self.docs[locator["path"]]["records"], "source_recipe_id", sid)
            return outcome(
                record,
                DERIVED,
                "PDF_OUTSIDE_INPUTS",
                **evidence,
                rights=rights(source["rights_review_status"], locator),
                source_version=source["source_version"],
                source_pdf_pages=source["source_pdf_pages"],
                card_record_sha256=source["card_record_sha256"],
                prepared_source_ref=locator,
                source_revisions=revisions,
            )
        if code not in pins["cards"]:
            return outcome(record, INDEX, "PDF_OUTSIDE_INPUTS", **evidence)
        card = pins["cards"][code]
        lines = self.portions[code]
        check(len(lines) == 1, "NON_UNIQUE_PORTION")
        return outcome(
            record,
            DERIVED,
            "PDF_OUTSIDE_INPUTS",
            **evidence,
            rights=rights("FACTUAL_EXTRACT_ONLY", SCHOOL_PINS + "#/rights_use"),
            source_card_sha256=card["source_card_sha256"],
            card_ref=ref(SCHOOL_PINS, code, card),
            portion_row={"path": PORTIONS, **lines[0]},
        )

    def panel(self, sid):
        card = one(self.fns["rows"], "source_id", sid)
        first, last = card["printed_card_pages"]
        rows = self.facts[str(first)]
        check(
            sid == f"FNS430:p{first}"
            and last == first + 1
            and len(rows) == card["listed_ingredient_rows"],
            "FNS_PAGE_MISMATCH",
        )
        links = []
        overlap = card["existing_pr4_data2_source_id"]
        if overlap:
            check(
                one(self.pr4, "recipe_source_id", overlap)["source_sha256"]
                == ledger.FNS_PDF,
                "FNS_EDITION_MISMATCH",
            )
            links.append(link("PR4_DATA2", overlap, "EXPLICIT_FNS_CROSSWALK"))
        recovery = self.audit["fns430"]
        check(
            recovery["primary_pdf_verified"]
            and recovery["primary_pdf_sha256"]
            == self.fns["verified_pdf_sha256"]
            == ledger.FNS_PDF,
            "FNS_RECOVERY_MISMATCH",
        )
        return outcome(
            card,
            DERIVED,
            "PDF_OUTSIDE_INPUTS",
            edition="FNS430",
            source_url=self.fns["source_url"],
            source_sha256=ledger.FNS_PDF,
            cross_links=links,
            ingredient_ref=FACTS,
            ingredient_rows=rows,
            printed_card_pages=[first, last],
            original_pdf_in_inputs=False,
            recovery_ref=AUDIT + "#/fns430",
            historical_pdf_verified=True,
            operator_package_sha256=self.fns["operator_package_sha256"],
            corrected_operator_package_sha256=self.fns[
                "corrected_operator_package_sha256"
            ],
        )

    def historical(self, record, sid):
        # The PR70 relationships are from v22.5. They do not reconstruct v22.13.
        candidates = DC1 + "candidate-recipes.csv"
        candidate = one(self.csv[candidates], "source_recipe_id", sid)
        parts = []
        rows = []
        for n in range(1, 5):
            path = DC1 + f"source-relationships-part{n}.csv"
            group = [r for r in self.csv[path] if r["source_recipe_id"] == sid]
            if group:
                parts.append(ref(path, sid, group))
                rows.extend(group)
        variants = sorted({r["variant"] for r in rows})
        check(
            len(rows) == int(candidate["source_relationship_rows_v22_5"])
            and len(variants) == int(candidate["source_variant_count"]),
            "RELATIONSHIP_MISMATCH",
        )
        return outcome(
            record,
            DERIVED,
            "ARCHIVE_OUTSIDE_INPUTS",
            edition=record["edition_namespace"],
            source_version="v22.5",
            variant=variants,
            candidate_ref=ref(candidates, sid, candidate),
            relationship_refs=parts,
            relationship_rows=len(rows),
            source_artifacts_ref=DC1 + "source-artifacts.json",
            source_urls=sorted(
                {
                    r["relationship_source_url"]
                    for r in rows
                    if r["relationship_source_url"]
                }
            ),
            cross_links=[link(V22, sid, "SHARED_ID_ONLY")],
        )

    def pr4_card(self, path, sid):
        record = one(self.docs[path]["recipes"], "recipe_source_id", sid)
        folder = path.removesuffix("recipe-corpus.json")
        coverage = folder + "ingredient-coverage.csv"
        ingredients = [r for r in self.csv[coverage] if r["source_recipe_id"] == sid]
        check(ingredients, "MISSING_INGREDIENT_COVERAGE")
        links = []
        metadata = {}
        if folder == DATA2:
            review = record["rights_review"]
            metadata["rights"] = rights(review["review_class"], ref(path, sid, record))
            previous = record["selection"]["replaces_source_id"]
            links.append(
                link(
                    "PR4_historical",
                    previous or sid,
                    "REPLACES_SLOT" if previous else "KEPT_SOURCE",
                )
            )
            links.extend(
                link("FNS430", c["source_id"], "EXPLICIT_FNS_CROSSWALK")
                for c in self.fns["rows"]
                if c["existing_pr4_data2_source_id"] == sid
            )
        else:
            audit = one(self.docs[EQUIPMENT]["recipes"], "recipe_source_id", sid)
            check(record["source_url"] == audit["source_url"], "AUDIT_SOURCE_MISMATCH")
            metadata.update(
                audit_ref=ref(EQUIPMENT, sid, audit),
                audited_pdf_sha256=audit["source_sha256"],
            )
            for other in self.pr4:
                previous = other["selection"]["replaces_source_id"]
                if (previous or other["recipe_source_id"]) == sid:
                    links.append(
                        link(
                            "PR4_DATA2",
                            other["recipe_source_id"],
                            "SLOT_REPLACED_BY" if previous else "KEPT_SOURCE",
                        )
                    )
        # Matching a document hash identifies a source file, not recipe equivalence.
        source_digest = record.get("source_sha256") or metadata.get(
            "audited_pdf_sha256"
        )
        links.extend(
            link(DONOR, r["source_id"], "SAME_DOCUMENT_DIGEST")
            for r in self.docs[R1 + "source-manifest.json"]["sources"]
            if r["source_id"].startswith("R1-")
            and source_digest
            and r["byte_sha256"] == source_digest
        )
        return outcome(
            record,
            DERIVED,
            "ORIGINAL_OUTSIDE_INPUTS",
            source_url=record["source_url"],
            source_sha256=record.get("source_sha256"),
            ingredient_coverage=ref(coverage, sid, ingredients),
            ingredient_count=len(ingredients),
            cross_links=links,
            **metadata,
        )

    def assembly(self, path, sid):
        data = self.docs[path]
        if path == R4 + "source-manifest.json":
            card = data["afrs"]
            check(sid == card["id"], "MISSING_LOCATOR")
            policy = R4 + "rights-provenance.json"
            evidence = self.afrs(card["card"])
            check(
                evidence["excerpt"]["page"] == card["retained_pdf_page"]
                and evidence["original_page"] == card["page"]
                and evidence["source_sha256"] == card["original_sha256"],
                "AFRS_LOCATOR_MISMATCH",
            )
            return outcome(
                card,
                RAW,
                "FULL_DOCUMENT_OUTSIDE_INPUTS",
                **evidence,
                standardization_excerpt={
                    "path": STANDARDIZATION,
                    "pages": card["standardization_pages"],
                    "pdf_sha256": sha(self.inputs[STANDARDIZATION]),
                },
                retained_text={"path": R4_TEXT, "sha256": sha(self.inputs[R4_TEXT])},
                disposition="DUPLICATE_OR_EDITION_LINK",
                rights=rights(self.docs[policy]["policy"], policy),
                quantity_ref=ref(
                    R4 + "quantity-authority.json",
                    sid,
                    self.docs[R4 + "quantity-authority.json"],
                ),
                cross_links=[
                    link("RECIPE_ASSEMBLY_R3_review", "R3-02", "SAME_AFRS_CARD")
                ],
            )
        if path == RECOVERY + "recovery-matrix.json":
            record = one(data["candidates"], "candidate", sid)
            if sid == "R1-05":
                return self.r1(record, sid, recovery=True)
            if sid == "USSR82-267":
                source = one(self.docs[KITCHEN]["sources"], "id", "USSR82_ORDER_310")
                locator = ref(KITCHEN, source["id"], source)
                state = source["rights_scope"]
            else:
                check(sid == "USSR82-369", "MISSING_LOCATOR")
                manifest = RECOVERY + "source-manifest.json"
                source = one(
                    self.docs[manifest]["external_corrobation"], "id", "USSR82_369"
                )
                locator = ref(manifest, source["id"], source)
                state = source["authority"]
            return outcome(
                record,
                REFERENCE,
                "ORIGINAL_OUTSIDE_INPUTS",
                source_url=source["url"],
                rights=rights(state, locator),
                cross_links=[link(V22, sid, "SHARED_ID_ONLY")],
                related_candidate_ref=ref(
                    DECISIONS,
                    sid,
                    one(self.docs[DECISIONS]["candidates"], "source_recipe_id", sid),
                )
                if sid == "USSR82-267"
                else None,
            )
        if path == R1 + "candidate-funnel.json":
            return self.r1(one(data["candidates"], "source_id", sid), sid)
        check(path == R3 + "candidate-funnel.json", "UNKNOWN_SOURCE")
        return self.r3(one(data["candidates"], "id", sid), sid)

    def r1(self, record, sid, recovery=False):
        manifest = R1 + "source-manifest.json"
        policy = R1 + "rights-review.json"
        notes = R1 + "source-observations.json"
        quantities = R1 + "quantity-authority.json"
        source = one(self.docs[manifest]["sources"], "source_id", sid)
        review = one(self.docs[policy]["donors"], "source_id", sid)
        observation = one(self.docs[notes]["observations"], "source_id", sid)
        links = []
        if sid == "R1-05":
            links.append(
                link(DONOR, sid, "RECOVERY_OF")
                if recovery
                else link(RECOVERED, sid, "RECOVERY_REVIEW")
            )
        source_hash = source["byte_sha256"]
        if source_hash:
            for cohort, items in (
                ("PR4_historical", self.docs[EQUIPMENT]["recipes"]),
                ("PR4_DATA2", self.pr4),
            ):
                links.extend(
                    link(cohort, r["recipe_source_id"], "SAME_DOCUMENT_DIGEST")
                    for r in items
                    if r["source_sha256"] == source_hash
                )
        evidence = {}
        availability = REFERENCE if source_hash else ABSENT
        if observation.get("source_weight_table_retained_in"):
            batch = self.docs[quantities]["candidate_batches"].get(sid)
            check(batch, "MISSING_QUANTITY_TABLE")
            evidence["quantity_ref"] = ref(quantities, sid, batch)
            availability = DERIVED
        if sid in {"R1-13", "R1-23"}:
            evidence["r2_corroboration"] = self.r2(sid, source["url"])
        return outcome(
            record,
            availability,
            "ORIGINAL_OUTSIDE_INPUTS",
            **evidence,
            source_url=source["url"],
            source_version=source["version"],
            retrieved_at=source["retrieval_date"],
            source_sha256=source_hash,
            manifest_ref=ref(manifest, sid, source),
            observation_ref=ref(notes, sid, observation),
            cross_links=links,
            rights=rights(review["decision"], ref(policy, sid, review)),
            rights_scope=self.docs[policy]["policy_ref"],
        )

    def r2(self, sid, url):
        # R1 recorded no original bytes. R2's separate observations do not
        # establish byte equality with the Army or ICN files reviewed in R1.
        key = "rice" if sid == "R1-13" else "afrs"
        manifest = R2 + "source-manifest.json"
        facts = R2 + "source-facts.json"
        doc = self.docs[manifest]
        original = doc["originals"]["rice" if key == "rice" else "afrs-full"]
        row = self.docs[facts][key]
        result = {
            "manifest_ref": ref(manifest, key, doc[key]),
            "facts_ref": ref(facts, key, row),
            "source_sha256": original["sha256"],
            "source_url": original["url"],
        }
        if key == "rice":
            check(url == original["url"], "RICE_LOCATOR_MISMATCH")
            matrix = self.docs[RICE_VARIANTS]
            policy = self.docs[RICE_REVIEW]
            variants = [v["id"] for v in matrix["variants"]]
            check(
                matrix["candidate"] == policy["candidate"] == sid
                and policy["artifact_ref"] == "source-manifest.json:rice"
                and len(set(variants)) == len(variants),
                "RICE_REVIEW_MISMATCH",
            )
            result.update(
                variant_ids=variants,
                variant_matrix_ref=ref(RICE_VARIANTS, sid, matrix),
                rights=rights(policy["disposition"], ref(RICE_REVIEW, sid, policy)),
                rights_scope=policy["scope"],
                whole_artifact_license=policy["whole_artifact_license"],
            )
        else:
            check(
                url == row["lineage_comparison"]["army_url"]
                and row["card"] == "F00400",
                "AFRS_CORROBORATION_MISMATCH",
            )
            pages = doc[key]["original_pdf_pages"]
            check(pages.count(row["card_page"]) == 1, "NON_UNIQUE_AFRS_PAGE")
            n = pages.index(row["card_page"])
            path = R2 + "sources/afrs-full-excerpt.txt"
            raw = self.inputs[path].split(b"\f")[n]
            check(b"No.F 004 00" in raw.partition(b"\n")[0], "AFRS_HEADING_MISMATCH")
            result.update(
                card=row["card"],
                original_page=row["card_page"],
                excerpt={
                    "path": STANDARDIZATION,
                    "page": n + 1,
                    "pdf_sha256": sha(self.inputs[STANDARDIZATION]),
                    "text_path": path,
                    "page_text_sha256": sha(raw),
                },
            )
        return result

    def r3(self, record, sid):
        manifest = R3 + "source-manifest.json"
        policy = R3 + "rights-review.json"
        notes = R3 + "source-observations.json"
        quantities = R3 + "quantity-authority.json"
        key = record["source_id"]
        source = one(self.docs[manifest]["sources"], "id", key)
        review = one(self.docs[policy]["reviews"], "source_id", key)
        observation = one(self.docs[notes]["observations"], "candidate_id", sid)
        check(observation["source_id"] == key, "OBSERVATION_MISMATCH")
        evidence = {
            "source_url": source["url"],
            "source_sha256": source["original_sha256"],
            "source_version": source["version"],
            "retrieved_at": source["retrieved_on"],
            "variant": [record["source_variant"]],
        }
        availability = REFERENCE if source["original_sha256"] else ABSENT
        rows = [
            r for r in self.docs[quantities]["observations"] if r["candidate_id"] == sid
        ]
        if rows:
            evidence["quantity_ref"] = ref(quantities, sid, rows)
            availability = DERIVED
        links = []
        if key == "AFRS-2003":
            evidence.update(self.afrs(record["source_variant"]))
            availability = RAW
            if record["source_variant"] == "N50200":
                links.append(
                    link(
                        "RECIPE_ASSEMBLY_R4_review",
                        "AFRS-2003-N50200",
                        "SAME_AFRS_CARD",
                    )
                )
        return outcome(
            record,
            availability,
            "FULL_DOCUMENT_OUTSIDE_INPUTS",
            **evidence,
            manifest_ref=ref(manifest, key, source),
            observation_ref=ref(notes, sid, observation),
            rights=rights(review["disposition"], ref(policy, key, review)),
            rights_scope=self.docs[policy]["policy"],
            cross_links=links,
        )

    def afrs(self, variant):
        source = one(
            self.docs[R3 + "source-manifest.json"]["sources"], "id", "AFRS-2003"
        )
        # These headings occur on the first line of the retained excerpt pages.
        headings = {
            "M50400": "No.M 504 00",
            "N50200": "No.N 502 00",
            "Q-G Vegetables No. 5": "Q-G. VEGETABLES No. 5",
            "Q06901": "No.Q 069 01",
            "O00701": "No.O 007 01",
        }
        check(variant in headings, "UNKNOWN_AFRS_VARIANT")
        pages = self.inputs[AFRS + ".txt"].split(b"\f")
        indices = [
            i
            for i, p in enumerate(pages)
            if headings[variant].encode() in p.partition(b"\n")[0]
        ]
        check(len(indices) == 1, "NON_UNIQUE_AFRS_PAGE")
        i = indices[0]
        return {
            "source_url": source["url"],
            "source_sha256": source["original_sha256"],
            "source_version": source["version"],
            "edition": source["id"],
            "variant": [variant],
            "retrieved_at": source["retrieved_on"],
            "original_page": source["pages"][i],
            "excerpt": {
                "path": AFRS + ".pdf",
                "page": i + 1,
                "pdf_sha256": sha(self.inputs[AFRS + ".pdf"]),
                "text_path": AFRS + ".txt",
                "page_text_sha256": sha(pages[i]),
            },
        }
