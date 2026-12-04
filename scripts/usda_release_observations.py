"""Read versioned USDA observations for raw forms already identified by the seed."""

import csv
import hashlib
import io
import json
import re
import stat
import zlib
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile

from backend.app.domain.nutrition_methodology import ObservationMethod
from scripts.usda_release_discovery import FILES, MAX_ARCHIVE_BYTES

_ROOT = Path(__file__).resolve().parents[1]
_REVIEW = _ROOT / "data/curation/pr6-nutrient-vector-a"
_DATASETS = {
    "foundation": ("foundation_food", "Foundation"),
    "sr_legacy": ("sr_legacy_food", "SR Legacy"),
}
_QUALIFIERS = ("data_points", "min", "max", "median", "footnote", "min_year_acquired")
_HEADERS = {
    "food.csv": (
        "fdc_id",
        "data_type",
        "description",
        "food_category_id",
        "publication_date",
    ),
    "foundation_food.csv": ("fdc_id", "NDB_number", "footnote"),
    "sr_legacy_food.csv": ("fdc_id", "NDB_number"),
    "nutrient.csv": ("id", "name", "unit_name", "nutrient_nbr", "rank"),
    "food_nutrient.csv": (
        "id",
        "fdc_id",
        "nutrient_id",
        "amount",
        "data_points",
        "derivation_id",
        "min",
        "max",
        "median",
        "footnote",
        "min_year_acquired",
    ),
    "food_nutrient_derivation.csv": ("id", "code", "description", "source_id"),
    "food_nutrient_source.csv": ("id", "code", "description"),
}
# Only the declared official tables and documentation can occur in these flat exports.
_AUXILIARY = {
    "acquisition_samples",
    "agricultural_samples",
    "all_downloaded_table_record_counts",
    "food_attribute",
    "food_attribute_type",
    "food_calorie_conversion_factor",
    "food_category",
    "food_component",
    "food_nutrient_conversion_factor",
    "food_portion",
    "food_protein_conversion_factor",
    "food_update_log_entry",
    "input_food",
    "lab_method",
    "lab_method_code",
    "lab_method_nutrient",
    "market_acquisition",
    "measure_unit",
    "retention_factor",
    "sample_food",
    "sub_sample_food",
    "sub_sample_result",
}
_DOCS = {
    "Download API Field Descriptions.xlsx",
    "Download & API Field Descriptions-2019-10-11-16-22.xlsx",
}
_COMPONENTS = {
    1003: "PROTEIN",
    1004: "FAT_TOTAL",
    1005: "CARBOHYDRATE_BY_DIFFERENCE",
    1079: "FIBER_TOTAL_DIETARY",
    1092: "POTASSIUM",
}
_ENERGY_IDS = (1008, 2047, 2048)
# Scope of the accepted primary statements: directly reported positive amounts and
# the published calculations already distinguished by the versioned component map.
_DERIVATIONS = {
    "1": ("A", "Analytical", "1", "1", "Analytical or derived from analytical"),
    "49": ("NC", "Calculated", "2", "4", "Calculated or imputed"),
}
_ID = re.compile(r"[1-9][0-9]{0,15}\Z")
_NUM = re.compile(r"[0-9]{1,16}(?:\.[0-9]{1,30})?\Z")
# Historical Foundation notes scoped to unrelated nutrients or sampling multiplicity.
# An unfamiliar release note may change the denominator or qualifiers; park the card.
_NEUTRAL_NOTES = {
    "",
    "Source number reflects the actual number of samples analyzed for a nutrient. Repeat nutrient analyses may have been done on the same sample with the values shown.",
    "Vitamin K (phylloquinone) median value corrected on 4/18/2024",
    "Selenium median value corrected on 4/18/2024",
    "Fatty acids, total saturated and total monounsaturated and total polyunsaturated median values corrected on 4/18/2024.",
    "Vitamin K (phylloquinone) and Fatty acids, total monounsaturated median values corrected on 4/18/2024.",
}


def _index(rows, column):
    """An ambiguous source key must never select the first or last copy."""
    result = {}
    for row in rows:
        key = row[column]
        result[key] = None if key in result else row
    return result


def _policy(kind):
    def read(name):
        return json.loads((_REVIEW / name).read_bytes())

    extract = next(
        e
        for e in read("source-manifest.json")["fdc_selected_extracts"]
        if e["source_data_type"] == kind
    )
    reviewed_foods = _index(extract["food_rows"], "fdc_id")
    historical_rows = list(extract["food_nutrient_rows"])
    if kind == "Foundation":
        receipt = (
            _ROOT / "data/curation/foodos-v7/cucumber-usda-foundation-2026-10-29.json"
        )
        historical_rows.extend(json.loads(receipt.read_bytes())["food_nutrient"])
    identities = {}
    for row in historical_rows:
        identity = row["fdc_id"], row["nutrient_id"]
        if identities.setdefault(row["id"], identity) != identity:
            raise ValueError(
                "Исходные привязки исторического наблюдения USDA конфликтуют."
            )
    with (_ROOT / "data/seed/food_ingredients/nutrition.csv").open(
        encoding="utf-8", newline=""
    ) as source:
        known = _index(
            (
                r
                for r in csv.DictReader(source)
                if r["source_name"] == "USDA_FDC"
                and r["source_data_type"] == kind
                and r["basis_grams"] == "100"
                and "raw" in r["source_description"].lower().split(", ")
            ),
            "source_id",
        )
    definitions = _index(read("nutrient-registry.json")["entries"], "canonical_code")
    methods = defaultdict(set)
    for row in read("legacy-v1-crosswalk.json")["rows"]:
        if (
            row["profile_source_name"] == "USDA_FDC"
            and row["profile_source_data_type"] == kind
            and row["legacy_mapping_status"] == "SOURCE_COMPONENT_CONFIRMED"
            and row["source_value_state"] == "NONZERO_REPORTED"
            and row["numeric_comparison"]["equal"]
            and row["source_derivation_id"] in _DERIVATIONS
        ):
            methods[row["source_nutrient_id"]].add(row["source_derivation_id"])
    # Publication #354 established the positive 1092 mapping on the analytical
    # source statement. SR also checks its own release's derivation dictionary.
    methods["1092"] = {"1"}
    selected = {**_COMPONENTS, **dict.fromkeys(_ENERGY_IDS, "ENERGY_KCAL")}
    mappings = _index(
        (
            r
            for r in read("source-mappings.json")["mappings"]
            if r["source_name"] == "USDA_FDC"
            and r["source_data_type"] == kind
            and r["mapping_status"] in {"EXACT", "METHOD_SPECIFIC"}
            and r["unit_conversion_required"] is False
            and selected.get(int(r["source_nutrient_id"])) == r["canonical_code"]
            and definitions[r["canonical_code"]]["canonical_unit"]
            == r["canonical_unit"]
        ),
        "source_nutrient_id",
    )
    return known, reviewed_foods, mappings, methods, identities


def _required_members(dataset):
    required = {
        "food.csv",
        "nutrient.csv",
        "food_nutrient.csv",
        _DATASETS[dataset][0] + ".csv",
    }
    if dataset == "sr_legacy":
        required.update(("food_nutrient_derivation.csv", "food_nutrient_source.csv"))
    return required


def _check_zip(z, prefix, required):
    infos = z.infolist()
    if len(infos) > 80 or sum(i.file_size for i in infos) > 192 * 1024 * 1024:
        raise ValueError("Превышен допустимый размер или число файлов выпуска USDA.")
    seen = set()
    allowed = required | _DOCS | {s + ".csv" for s in _AUXILIARY}
    for info in infos:
        name = info.filename.removeprefix(prefix)
        mode = stat.S_IFMT(info.external_attr >> 16)
        if (
            not info.orig_filename.startswith(prefix)
            or info.orig_filename != info.filename
            or name in seen
            or name not in allowed | {""}
            or (name and info.is_dir())
            or mode not in (0, stat.S_IFREG, stat.S_IFDIR)
            or (mode == stat.S_IFDIR and name)
            or info.flag_bits & 1
            or info.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
            or info.file_size > 64 * 1024 * 1024
        ):
            raise ValueError(
                "Неожиданный, повторный или недопустимый файл в выпуске USDA."
            )
        seen.add(name)
    if not required <= seen:
        raise ValueError("В архиве USDA отсутствует обязательная таблица.")
    if z.testzip() is not None:
        raise ValueError("Проверка CRC одного из файлов выпуска USDA не прошла.")


def _rows(z, prefix, name):
    with (
        z.open(prefix + name) as member,
        io.TextIOWrapper(member, encoding="utf-8-sig", newline="") as stream,
    ):
        rows = csv.reader(stream, strict=True)
        columns = _HEADERS[name]
        if tuple(next(rows, ())) != columns:
            raise ValueError(f"Неизвестный заголовок USDA {name}.")
        for row in rows:
            if len(row) != len(columns):
                raise ValueError(f"Некорректное число колонок USDA {name}.")
            yield dict(zip(columns, row, strict=True))


def _valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _key(value):
    if _ID.fullmatch(value):
        return value
    return "invalid-" + hashlib.sha256(value.encode()).hexdigest()


def _food_facts(z, prefix, dataset, known, reviewed_foods, exceptions):
    data_type = _DATASETS[dataset][0]
    subtype = _index(_rows(z, prefix, data_type + ".csv"), "fdc_id")
    foods = _index(
        (
            r
            for r in _rows(z, prefix, "food.csv")
            if r["data_type"] == data_type
            or r["fdc_id"] in subtype
            or r["fdc_id"] in known
        ),
        "fdc_id",
    )
    result = {}
    for fdc in sorted(foods.keys() | subtype.keys()):
        food = foods.get(fdc)
        info = subtype.get(fdc)
        seed = known.get(fdc)
        if (
            not _ID.fullmatch(fdc)
            or not food
            or not info
            or food["data_type"] != data_type
        ):
            reason = "INVALID_OR_AMBIGUOUS_FOOD"
        elif not seed or food["description"] != seed["source_description"]:
            reason = "FOOD_FORM_UNREVIEWED"
        elif reviewed_foods.get(fdc) != food:
            reason = "FOOD_IDENTITY_CHANGED"
        elif (
            not _valid_date(food["publication_date"])
            or info.get("footnote", "") not in _NEUTRAL_NOTES
        ):
            reason = "FOOD_SCOPE_UNREVIEWED"
        else:
            result[fdc] = {
                **food,
                **info,
                "fdc_id": int(fdc),
                "food_code": seed["canonical_code"],
                "basis_grams": "100",
                "composition_basis": "reported_edible_food",
                "energy_nutrient_id": int(seed["energy_nutrient_id"]),
            }
            continue
        exceptions["food:" + _key(fdc)] = {
            "reason": reason,
            "fdc_id": fdc,
            "description": food["description"] if food else None,
        }
    return result


def _qualifier_error(row):
    if row["footnote"]:
        return "QUALIFIER_UNREVIEWED"
    for field in ("data_points", "min_year_acquired"):
        if row[field] and not re.fullmatch(r"[0-9]{1,8}", row[field]):
            return "INVALID_QUALIFIER"
    bounds = []
    for field in ("min", "median", "max"):
        if row[field]:
            if not _NUM.fullmatch(row[field]):
                return "INVALID_QUALIFIER"
            bounds.append(Decimal(row[field]))
    if (
        bounds != sorted(bounds)
        or (row["min"] and Decimal(row["amount"]) < Decimal(row["min"]))
        or (row["max"] and Decimal(row["amount"]) > Decimal(row["max"]))
    ):
        return "CONFLICTING_QUALIFIERS"
    return None


def _sr_methods(z, prefix):
    methods = _index(_rows(z, prefix, "food_nutrient_derivation.csv"), "id")
    sources = _index(_rows(z, prefix, "food_nutrient_source.csv"), "id")
    result = set()
    for key, (
        code,
        description,
        source_id,
        source_code,
        source_desc,
    ) in _DERIVATIONS.items():
        m = methods.get(key)
        s = sources.get(source_id)
        if (
            m
            and s
            and (
                m["code"],
                m["description"],
                m["source_id"],
                s["code"],
                s["description"],
            )
            == (code, description, source_id, source_code, source_desc)
        ):
            result.add(key)
    return result


def _project(row, food, mapping, definition, methods):
    nid = row["nutrient_id"]
    canonical = _COMPONENTS.get(int(nid)) if _ID.fullmatch(nid) else None
    if nid == str(food["energy_nutrient_id"]):
        canonical = "ENERGY_KCAL"
    if not canonical:
        return "COMPONENT_OUTSIDE_POLICY"
    if (
        not definition
        or not mapping
        or mapping["canonical_code"] != canonical
        or (definition["name"], definition["nutrient_nbr"], definition["unit_name"])
        != (
            mapping["source_nutrient_name"],
            mapping["source_nutrient_nbr"],
            mapping["source_unit"],
        )
    ):
        return "NUTRIENT_DEFINITION_MISMATCH"
    if not row["amount"]:
        return "MISSING_AMOUNT"
    if not _NUM.fullmatch(row["amount"]):
        return "INVALID_OR_CENSORED_AMOUNT"
    if not Decimal(row["amount"]):
        return "REPORTED_ZERO_UNRESOLVED"
    if row["derivation_id"] not in methods:
        return "DERIVATION_UNREVIEWED"
    if reason := _qualifier_error(row):
        return reason
    return {
        "fdc_id": food["fdc_id"],
        "food_code": food["food_code"],
        "source_nutrient_id": int(nid),
        "source_row_id": row["id"],
        "nutrient_code": canonical,
        "source_nutrient_number": definition["nutrient_nbr"],
        "source_nutrient_name": definition["name"],
        "source_unit": definition["unit_name"],
        "unit": mapping["canonical_unit"],
        "amount": row["amount"],
        "primary_lexeme": row["amount"],
        "derivation_id": row["derivation_id"],
        "qualifiers": {k: row[k] for k in _QUALIFIERS},
        "basis_grams": "100",
        "composition_basis": food["composition_basis"],
        "value_state": "REPORTED_POSITIVE",
        "method_code": ObservationMethod.TOTAL_BY_DIFFERENCE.value
        if canonical == "CARBOHYDRATE_BY_DIFFERENCE"
        else ObservationMethod.PUBLISHED.value,
        "mapping_status": mapping["mapping_status"],
        "mapping_release": mapping["source_release"],
    }


def _facts(z, prefix, dataset):
    known, reviewed_foods, mappings, reviewed_methods, identities = _policy(
        _DATASETS[dataset][1]
    )
    exceptions = {}
    foods = _food_facts(z, prefix, dataset, known, reviewed_foods, exceptions)
    vocabulary = list(_rows(z, prefix, "nutrient.csv"))
    numbers = Counter(row["nutrient_nbr"] for row in vocabulary)
    definitions = _index(vocabulary, "id")
    methods = _sr_methods(z, prefix) if dataset == "sr_legacy" else set(_DERIVATIONS)
    groups = defaultdict(list)
    counts = Counter()
    for row in _rows(z, prefix, "food_nutrient.csv"):
        counts[row["id"]] += 1
        if row["fdc_id"] in foods:
            groups[row["fdc_id"], row["nutrient_id"]].append(row)
    observations = {}
    for (fdc, nid), rows in sorted(groups.items()):
        for row in rows:
            key = f"{fdc}:{_key(nid)}:{_key(row['id'])}"
            if len(rows) != 1 or counts[row["id"]] != 1:
                outcome = "AMBIGUOUS_OBSERVATION"
            elif not _ID.fullmatch(nid) or not _ID.fullmatch(row["id"]):
                outcome = "INVALID_OBSERVATION_ID"
            elif identities.get(row["id"], (fdc, nid)) != (fdc, nid):
                outcome = "SOURCE_ROW_ID_REASSIGNED"
            else:
                definition = definitions.get(nid)
                if definition and numbers[definition["nutrient_nbr"]] != 1:
                    definition = None
                outcome = _project(
                    row,
                    foods[fdc],
                    mappings.get(nid),
                    definition,
                    reviewed_methods[nid] & methods,
                )
            if isinstance(outcome, dict):
                observations[key] = outcome
            else:
                exception = {
                    "reason": outcome,
                    "fdc_id": int(fdc),
                    "source_nutrient_id": int(nid) if _ID.fullmatch(nid) else nid,
                    "source_row_id": row["id"],
                }
                if outcome != "AMBIGUOUS_OBSERVATION":
                    exception.update(
                        primary_lexeme=row["amount"],
                        derivation_id=row["derivation_id"],
                        qualifiers={k: row[k] for k in _QUALIFIERS},
                    )
                exceptions["observation:" + key] = exception
    for fdc, food in foods.items():
        for nutrient in (*_COMPONENTS, food["energy_nutrient_id"]):
            if (fdc, str(nutrient)) not in groups:
                exceptions[f"missing:{fdc}:{nutrient}"] = {
                    "reason": "MISSING_COMPONENT",
                    "fdc_id": int(fdc),
                    "source_nutrient_id": nutrient,
                    "source_row_id": None,
                }
    return {
        "foods": dict(sorted(foods.items())),
        "observations": dict(sorted(observations.items())),
        "exceptions": dict(sorted(exceptions.items())),
    }


def release_facts(archive: Path, *, dataset: str, edition: str, sha256: str) -> dict:
    """Return scoped scientific facts; the caller owns the immutable release envelope."""
    if (
        dataset not in _DATASETS
        or not re.fullmatch(r"[0-9]{4}-[0-9]{2}(?:-[0-9]{2})?", edition)
        or not _valid_date(edition + "-01" if len(edition) == 7 else edition)
    ):
        raise ValueError("Неизвестный тип или версия выпуска USDA.")
    prefix = FILES[dataset] + edition + "/"
    with archive.open("rb") as stream:
        if stream.seek(0, 2) > MAX_ARCHIVE_BYTES:
            raise ValueError("Превышен допустимый размер USDA ZIP.")
        stream.seek(0)
        if hashlib.file_digest(stream, "sha256").hexdigest() != sha256:
            raise ValueError("Контрольная сумма USDA ZIP не совпадает.")
        stream.seek(0)
        try:
            with ZipFile(stream) as z:
                _check_zip(z, prefix, _required_members(dataset))
                return _facts(z, prefix, dataset)
        except (BadZipFile, csv.Error, UnicodeError, zlib.error) as exc:
            raise ValueError("Некорректный архив или CSV USDA.") from exc
