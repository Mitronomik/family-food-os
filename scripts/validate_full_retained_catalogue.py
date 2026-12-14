"""Validate #380 frozen accounting against exact accepted Git inputs.

Static evidence only; no publication, private source bytes or application DB.
"""
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = "data/curation/"
PACKAGE = C + "full-retained-recipe-catalogue-v1/"
CROSS = C + "corpus-v03-reconciliation/generated/recipe-crosswalk.jsonl"
ROUTES = C + "corpus-v03-reconciliation/generated/route-index.jsonl"
BLOCKERS = C + "r1e-corpus-blockers/blocker-map.jsonl"
BASE = "0c604ef8d86d3d5921ed8869797926467d0f8ca3"
# All 17 paths independently checked on BASE, not trusted from the ledger.
PINS = {
    "data/curation/corpus-v03-reconciliation/generated/recipe-crosswalk.jsonl": "df8404a77158f421b31cfecb0ce82bf13401e8d1",
    "data/curation/school2022-prepared-nutrition-v1/source-and-parent-pins.json": "09dc170cd036e32be99534de2dd4f0dc6e339d49",
    "data/curation/mr-prepared-minerals-v1/decisions.json": "ce6650cae625564d2ae59a7f67e151024e21725e",
    "data/curation/dc4-corpus-readiness/rerun-summary.json": "fb9c7be7914765a14622c012666077e5f3dc0d79",
    "data/curation/r1e-corpus-blockers/blocker-map.jsonl": "7b9b181ca30e8d7c4b9d0c42deec6389741d4033",
    "data/curation/corpus-v03-reconciliation/generated/route-index.jsonl": "2c2060f3e6df5e19b14eda1b4be5a28911237eff",
    "data/curation/v22-13-map-a/recipe-candidates-part1.csv": "f4f8554997a681deed9e02b229622954e4fa3da3",
    "data/curation/v22-13-map-a/recipe-candidates-part2.csv": "6028359f027260a58e908f2bd0c44fc3c5151f9a",
    "data/curation/v22-13-map-a/recipe-candidates-part3.csv": "6255255abed00478443a02acb86fa02802052a17",
    "data/curation/v22-13-map-a/recipe-candidates-part4.csv": "640717fe1e511fd5647afacf0972cb4b7abb12da",
    "data/curation/pr4/recipe-corpus.json": "a4fd3f1adf1c6e8a4a405a802febab4dc018b2df",
    "data/curation/pr4-data2/recipe-corpus.json": "08964904b67a6f49cc45f9e3ebc6f2e0b508e4f4",
    "data/curation/pr6-close/recipe-readiness.json": "dbfe9aee82e02092bd9bb36e422bcba2506d8ac2",
    "data/curation/recipe-assembly-a-r1/candidate-funnel.json": "c7b6f1592c88e7c1d3b7eba5160749ee2ff348ee",
    "data/curation/recipe-assembly-a-r3/candidate-funnel.json": "d31daea99da910fa372d09f088c50bd0d701b844",
    "data/curation/recipe-assembly-a-recovery-b/recovery-matrix.json": "1bb787d3260616b830881d4b5a75a60406ab0a74",
    "data/curation/recipe-assembly-a-r4-n50200/source-manifest.json": "74ff664ff7c713838edd85e3491fadc0ecf6dd14"
}
EXPECTED = {
    "DC4_other": 2,
    "USSR82_PR70_historical": 68,
    "v03_RU-MR-2019": 214,
    "v03_ru-school2022": 265,
    "PR4_DATA2": 30,
    "PR4_historical": 30,
    "RECIPE_ASSEMBLY_R1_review": 23,
    "RECIPE_ASSEMBLY_R3_review": 12,
    "RECIPE_ASSEMBLY_R4_review": 1,
    "RECIPE_ASSEMBLY_RECOVERY_review": 3,
    "USSR82_v22_13_index": 350
}
# Frozen extraction bytes from the independently static-reviewed b4eb1a55.
# These pins protect accounting evidence, not scientific publication authority.
EXTRACT_PINS = {
    "v03-and-dc4-inventory.jsonl": "e4794858da1adee5de5a53ffb20622cebd7e2596",
    "other-recipe-inventory.jsonl": "e77a04f5a2220f56cd205431c990208d74279e1a",
    "school2022-source-disposition.jsonl": "55901186f431e5fd4c4c6ff2b7dcf11f636ae167",
    "fns430-source-native.json": "6d3af68806d85bfa8c6315b7a07c85cb3613eb80",
    "fns430-ingredient-facts.txt": "1d36a816085b8c11b9c4f7d036a55bd6ab8f6150"
}
FNS_PDF = "36582eae02afef1fbb3e9b5ae3e1a2409c73bb84a60e8c40d53e486fad56169e"
FNS_FIELDS = set("""energy_kcal protein_g fat_g carbohydrate_g fiber_g
saturated_fat_g cholesterol_mg sodium_mg sugars_g vitamin_a_pct_dv
vitamin_c_pct_dv calcium_pct_dv iron_pct_dv""".split())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def index(rows, key, label):
    result = {}
    for row in rows:
        k = key(row)
        require(k not in result, f"Duplicate {label}: {k}")
        result[k] = row
    return result


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def validate(read_bytes=None):
    read = read_bytes or (lambda path: (ROOT / path).read_bytes())

    def load(path):
        return json.loads(read(path))

    def jsonl(path):
        return [json.loads(line) for line in read(path).decode().splitlines()]

    def pkg(name):
        return load(PACKAGE + name)

    for path, digest in PINS.items():
        require(blob(read(path)) == digest, f"Frozen input blob mismatch: {path}")
    declared = {}
    for name in ("v03-and-dc4-summary.json", "other-recipe-summary.json"):
        summary = pkg(name)
        require(summary["baseline"] == BASE, "Wrong baseline")
        for item in summary["input_blobs"]:
            path, digest = item["path"], item["git_blob"]
            require(PINS.get(path) == digest, f"Unapproved summary pin: {path}")
            declared[path] = digest
    require(declared == PINS, "Missing input pin")

    a = jsonl(PACKAGE + "v03-and-dc4-inventory.jsonl")
    b = jsonl(PACKAGE + "other-recipe-inventory.jsonl")
    require((len(a), len(b)) == (549, 449), "Ledger partition")
    ledger = index(a + b, lambda r: (r["cohort"], r["source_id"]), "membership")
    require(Counter(r["cohort"] for r in ledger.values()) == EXPECTED, "Cohort counts")
    require(all(r["publication_ready"] is False for r in ledger.values()), "Promotion")
    groups = defaultdict(dict)
    for (cohort, sid), row in ledger.items():
        groups[cohort][sid] = row

    def membership(cohort, expected_ids, path, key=lambda x: x):
        rows = groups[cohort]
        require(set(rows) == set(expected_ids), f"Source membership: {cohort}")
        for sid, row in rows.items():
            require(row["source_ref"] == path and row["source_ref_key"] == key(sid),
                    f"Source locator mismatch: {cohort}/{sid}")
        return rows

    cross = index(jsonl(CROSS), lambda r: r["id"], "crosswalk")
    routes = index(jsonl(ROUTES), lambda r: r["id"], "route")
    blockers = index(jsonl(BLOCKERS),
                     lambda r: (r["source_family"], r["source_recipe_id"]), "blocker")
    require(len(routes) == 1473 and len(cross) == len(blockers) == 547, "Index counts")
    school = load(C + "school2022-prepared-nutrition-v1/source-and-parent-pins.json")["cards"]
    mr = load(C + "mr-prepared-minerals-v1/decisions.json")
    codes = {"ru-school2022:recipe:" + k: v["recipe_code"] for k, v in school.items()}
    codes.update({"mr2019:" + mr["section"] + ":" + k: v["recipe_code"]
                  for k, v in mr["cards"].items()})
    by_card = defaultdict(list)
    for route in routes.values():
        by_card[route["card_id"]].append(route)
    cross_ids, blocker_ids, route_ids = set(), set(), set()
    for family in ("ru-school2022", "RU-MR-2019"):
        source = index(
            [r for r in cross.values() if r["id"].startswith("v03:")
             and r["edition_namespace"] == family],
            lambda r: r["source_record_id"], "v03 card")
        rows = membership("v03_" + family, source, CROSS, lambda x: "v03:" + x)
        for sid, row in rows.items():
            ref = source[sid]
            actual = by_card[sid]
            ids = {x["id"] for x in actual}
            require(len(ref["route_ids"]) == len(ids) and set(ref["route_ids"]) == ids,
                    f"Crosswalk route membership: {sid}")
            require(not (ids & route_ids), f"Route reused: {sid}")
            require(all(x["source_id"] == family for x in actual), f"Route source: {sid}")
            route_ids.update(ids)
            cross_ids.add(ref["id"])
            block = blockers[(family, sid)]
            blocker_ids.add((family, sid))
            counts = (
                len(actual), sum(x["clinical_scope"] for x in actual),
                sum(not x["clinical_scope"] and x["material_ready"] for x in actual),
                sum(not x["clinical_scope"] and x["procurement_ready"] for x in actual),
            )
            require(counts == tuple(row[k] for k in (
                "route_count", "clinical_scope_routes", "nonclinical_material_routes",
                "nonclinical_procurement_routes")), f"Route counts: {sid}")
            classes = {x.split(":", 1)[0] for route in actual
                       for x in route["material_blockers"] + route["nutrition_blockers"]}
            require(set(row["historical_route_blocker_classes"]) == classes
                    and len(row["historical_route_blocker_classes"]) == len(classes),
                    f"Route blockers: {sid}")
            require(row["historical_r1_blockers"] == block["known_blockers"],
                    f"Historical blockers: {sid}")
            require(row["existing_recipe_code"] == codes.get(sid), f"DC4 link: {sid}")
    require(route_ids == set(routes), "Unaccounted route")
    require(set(by_card) == set(groups["v03_ru-school2022"]) | set(groups["v03_RU-MR-2019"]),
            "Unaccounted route card")
    pr70 = {r["source_record_id"] for r in cross.values() if r["id"].startswith("pr70:")}
    membership("USSR82_PR70_historical", pr70, CROSS, lambda x: "pr70:" + x)
    cross_ids.update("pr70:" + sid for sid in pr70)
    require(cross_ids == set(cross), "Unaccounted crosswalk")
    require({k[1] for k in set(blockers) - blocker_ids} == pr70, "Historical blocker membership")
    path = C + "dc4-corpus-readiness/rerun-summary.json"
    dc4 = {r["canonical_code"] for r in load(path)["audit"]["catalogue"]["recipes"]}
    require(len(dc4) == 51 and len(codes) == len(set(codes.values())) == 49, "DC4 scope")
    membership("DC4_other", dc4 - set(codes.values()), path)
    require(all(r["existing_recipe_code"] == sid
                for sid, r in groups["DC4_other"].items()), "Other DC4 code")
    require(set(codes.values()) | set(groups["DC4_other"]) == dc4, "DC4 coverage")

    csv_ids = set()
    for part in range(1, 5):
        path = C + f"v22-13-map-a/recipe-candidates-part{part}.csv"
        for row in csv.DictReader(io.StringIO(read(path).decode())):
            sid = row["source_recipe_id"]
            require(sid not in csv_ids, f"Duplicate USSR82 source: {sid}")
            csv_ids.add(sid)
            entry = groups["USSR82_v22_13_index"][sid]
            require(entry["source_ref"] == path and entry["source_ref_key"] == sid,
                    f"USSR82 locator: {sid}")
            for old, new in (("external_raw_status", "historical_raw_status"),
                             ("mapping_class", "historical_mapping_class"),
                             ("strict_raw_triage", "historical_strict_raw_triage")):
                require(row[old] == entry[new], f"USSR82 status: {sid}/{old}")
            counts = {k: int(row[k]) for k in ("mapped_existing_rows", "new_food_rows",
                      "form_split_rows", "composite_process_rows", "unresolved_rows",
                      "optional_rows", "choice_groups")}
            require(entry["dependency_row_counts"] == counts, f"USSR82 dependencies: {sid}")
    require(csv_ids == set(groups["USSR82_v22_13_index"]), "USSR82 membership")
    require(len(pr70 & csv_ids) == 68 and pr70 <= csv_ids, "PR70 overlap")

    readiness = index(load(C + "pr6-close/recipe-readiness.json")["recipes"],
                      lambda r: r["recipe_code"], "PR6 recipe")
    pr4 = {}
    for cohort, folder in (("PR4_historical", "pr4"), ("PR4_DATA2", "pr4-data2")):
        path = C + folder + "/recipe-corpus.json"
        source = index(load(path)["recipes"], lambda r: r["recipe_source_id"], cohort)
        pr4[cohort] = source
        for sid, row in membership(cohort, source, path).items():
            require(row["source_sha256"] == source[sid].get("source_sha256"),
                    f"PR4 source SHA: {sid}")
            if cohort == "PR4_DATA2":
                code = sid.replace("-", "_")
                prior = readiness[code]
                require(row["existing_recipe_code"] == code, f"PR4 code: {sid}")
                require(row["historical_required_rows"] == prior["required_row_count"]
                        and row["historical_required_assessment_counts"] == prior["required_assessment_counts"]
                        and row["historical_nutrition_status"] == prior["nutrition_status"],
                        f"PR6 assessment: {sid}")
            else:
                require(all(row[k] is None for k in ("existing_recipe_code",
                            "historical_required_rows", "historical_required_assessment_counts",
                            "historical_nutrition_status")), f"Historical PR4 promoted: {sid}")
    require(set(readiness) == {sid.replace("-", "_") for sid in pr4["PR4_DATA2"]}, "PR6 scope")
    require(len(set(pr4["PR4_historical"]) & set(pr4["PR4_DATA2"])) == 3, "PR4 overlap")

    for cohort, folder, filename, key, status in (
        ("RECIPE_ASSEMBLY_R1_review", "recipe-assembly-a-r1", "candidate-funnel.json", "source_id", "disposition"),
        ("RECIPE_ASSEMBLY_R3_review", "recipe-assembly-a-r3", "candidate-funnel.json", "id", "stage"),
        ("RECIPE_ASSEMBLY_RECOVERY_review", "recipe-assembly-a-recovery-b", "recovery-matrix.json", "candidate", "disposition"),
    ):
        path = C + folder + "/" + filename
        source = index(load(path)["candidates"], lambda r: r[key], cohort)
        for sid, row in membership(cohort, source, path).items():
            require(row["historical_disposition"] == source[sid][status],
                    f"Donor disposition: {sid}")
    path = C + "recipe-assembly-a-r4-n50200/source-manifest.json"
    membership("RECIPE_ASSEMBLY_R4_review", {load(path)["afrs"]["id"]}, path)

    school_rows = index(jsonl(PACKAGE + "school2022-source-disposition.jsonl"),
                        lambda r: r["source_id"], "School disposition")
    require(set(school_rows) == set(groups["v03_ru-school2022"]), "School scope")
    require(Counter(r["source_pair_disposition"] for r in school_rows.values()) == {
        "ACCEPTED_379_PARENT_NAMED_PAIR": 37,
        "OUTSIDE_379_NAMED_PAIR_PROCUREMENT": 169,
        "OUTSIDE_379_NAMED_PAIR_NO_PROCUREMENT": 38,
        "NO_UNIQUE_NAMED_PAIR": 21,
    }, "School group counts")
    for sid, row in school_rows.items():
        prior = groups["v03_ru-school2022"][sid]
        require(all(row[k] == prior[k] for k in ("existing_recipe_code", "route_count",
                    "nonclinical_procurement_routes", "nonclinical_material_routes",
                    "publication_ready")), f"School disposition mismatch: {sid}")

    fns = pkg("fns430-source-native.json")
    require(fns["verified_pdf_sha256"] == FNS_PDF, "FNS PDF pin")
    panels = index(fns["rows"], lambda r: r["source_id"], "FNS card")
    require(set(panels) == {f"FNS430:p{n}" for n in range(12, 93, 2)}, "FNS membership")
    facts = [line.split("|") for line in read(PACKAGE + "fns430-ingredient-facts.txt")
             .decode().splitlines() if line and not line.startswith("#")]
    require(len(facts) == 370 and all(len(row) == 5 for row in facts), "FNS ingredient rows")
    require(["86", "1/4 tsp", "salt", "", ""] in facts, "FNS salt correction missing")
    counts = Counter(int(row[0]) for row in facts)
    require(set(counts) == set(range(12, 93, 2)), "FNS ingredient pages")
    values, overlaps = [], {}
    for sid, row in panels.items():
        page = int(sid.split(":p")[1])
        require(row["printed_card_pages"] == [page, page + 1], f"FNS pages: {sid}")
        require(counts[page] == row["listed_ingredient_rows"], f"FNS ingredients: {sid}")
        require(row["publication_ready"] is False, f"FNS promoted: {sid}")
        require(row["declared_servings"] > 0 and row["declared_portion_g"] > 0
                and row["declared_servings"] * row["declared_portion_g"] == row["declared_portion_sum_g"],
                f"FNS mass arithmetic: {sid}")
        panel = row["source_native_panel_lexemes"]
        require(set(panel) == FNS_FIELDS, f"FNS field set: {sid}")
        for lexeme in panel.values():
            number = Decimal(lexeme.removeprefix("<"))
            require(number.is_finite() and number >= 0, f"FNS lexeme: {sid}")
            values.append(lexeme)
        overlap = row["existing_pr4_data2_source_id"]
        if overlap is not None:
            overlaps[sid] = overlap
            require(pr4["PR4_DATA2"][overlap]["source_sha256"] == FNS_PDF, "FNS overlap edition")
    require(overlaps == {"FNS430:p52": "HARV6-FRESH-TOMATO-SALSA",
                         "FNS430:p54": "HARV6-GARDEN-PASTA-SALAD"}, "FNS overlaps")
    require(len(values) == 533 and values.count("0") == 25
            and sum(v.startswith("<") for v in values) == 3, "FNS panel counts")
    require(len(ledger) + len(panels) == 1039, "Total memberships")
    # After semantic joins, reject unreviewed same-count value or text changes.
    for name, digest in EXTRACT_PINS.items():
        require(blob(read(PACKAGE + name)) == digest, f"Frozen extraction mismatch: {name}")
    return {"memberships": 1039, "v03_routes": len(routes), "crosswalks": len(cross),
            "input_blobs": len(PINS), "dc4_codes": len(dc4),
            "fns_ingredient_rows": len(facts), "fns_fields": len(values),
            "new_production_records": 0}


if __name__ == "__main__":
    print(json.dumps(validate(), sort_keys=True))
