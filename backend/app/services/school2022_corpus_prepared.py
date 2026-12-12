"""School2022 V2 reviewed manifest boundary. No manifest is trusted by itself."""

import hashlib
import json
import re
from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from app.domain.recipe_nutrition_v2 import (
    NUTRIENT_CODES,
    NUTRIENT_SET_VERSION,
    PREPARED_RECIPE_CALCULATION_VERSION,
    REGISTRY_VERSION,
)
from app.services import school2022_prepared_source as v1
from app.services.food_recipes import (
    TrustedRecipeIngredientSeed,
    TrustedRecipeSeed,
    TrustedRecipeVersionSeed,
    _fixture_persisted_seed,
    trusted_recipe_seed_matches,
)
from app.services.mr_prepared_mineral_decisions import (
    seed_digest,
    source_metadata_digest,
)
from app.services.recipe_nutrition_v2_contracts import sealed_prepared_amounts
from app.services.school2022_prepared_decisions import (
    is_school_decision,
    matches_school_successor,
)

RULE = "SCHOOL2022_CORPUS_PREPARED_FIELDS_V2"
PACKAGE = "data/curation/school2022-corpus-prepared-v2/"
EDITION = v1.EDITION_SHA256
OWNER_DECISION = (
    "https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7614918521"
)
SOURCE_URL = (
    "https://www.niig.su/images/documents/science/"
    "Sbornik_receptur_blud_i_tipovyh_menyu_dlya_organizacii_pitaniya_obuchayushchihsya.pdf"
)
ROOT = Path(__file__).resolve().parents[3]
FIELDS = {
    "ENERGY_KCAL": ("Энергетическая ценность", "kcal"),
    "FAT_TOTAL": ("Жиры", "g"),
    "THIAMIN": ("B1", "mg"),
    "RIBOFLAVIN": ("B2", "mg"),
    "SODIUM": ("Na", "mg"),
    "POTASSIUM": ("K", "mg"),
    "CALCIUM": ("Ca", "mg"),
    "MAGNESIUM": ("Mg", "mg"),
    "PHOSPHORUS": ("P", "mg"),
    "IRON": ("Fe", "mg"),
    "IODINE": ("I", "µg"),
    "SELENIUM": ("Se", "µg"),
}


@dataclass(frozen=True)
class ManifestPin:
    path: str
    revision: str
    sha256: str
    independent_review_reference: str
    targets: tuple[tuple[str, int, str], ...]

    @property
    def key(self):
        return (
            RULE,
            EDITION,
            self.revision,
            self.sha256,
            self.independent_review_reference,
            self.targets,
        )


# Accepted #382 authorizes the mechanism, not the contents of a candidate file.
# Add exact reviewed manifest pins only after independent Data acceptance.
# No environment variable, payload or file-supplied digest can enable these.
POTATO_REVIEWED_PIN = ManifestPin(
    path=PACKAGE + "revision-2026-12-11-potato-reviewed-r1.json",
    revision="2026-12-11-potato-reviewed-r1",
    sha256="0a4db93e1346b782cbb60801bd1a8295fad628be8923f361aa8db3005cf058b7",
    independent_review_reference=(
        "docs/family-food/"
        "school2022-v2-potato-publication-authority-2026-12-11.md#final-acceptance"
    ),
    targets=(("SCHOOL2022_54_11G_MASHED_POTATO", 1, "ru-school2022:recipe:54-11г"),),
)
BEET_REVIEWED_PIN = ManifestPin(
    path=PACKAGE + "revision-2026-12-12-beet-authority-proposal-r1.json",
    revision="2026-12-12-beet-authority-proposal-r1",
    sha256="48afb9ef8babe723501f1521adc86ff0c6b5052bdf688b4f4ef53458a548f1db",
    independent_review_reference=(
        "docs/family-food/school2022-next-authority-batch-2026-12-12.md#beet-acceptance"
    ),
    targets=(
        (
            "SCHOOL2022_54_13Z_BOILED_BEET_SALAD",
            1,
            "ru-school2022:recipe:54-13з",
        ),
    ),
)
BULGUR_REVIEWED_PIN = ManifestPin(
    path=PACKAGE + "revision-2026-12-12-bulgur-authority-proposal-r2.json",
    revision="2026-12-12-bulgur-authority-proposal-r2",
    sha256="6506b5a3a4e8a2c66cad2e84dc36698caae66a3f7b472e9ec7c2d322d2fce8fa",
    independent_review_reference=(
        "docs/family-food/school2022-bulgur-cabbage-form-resource-r2-2026-12-12.md#bulgur-acceptance"
    ),
    targets=(
        (
            "SCHOOL2022_54_22G_BOILED_BULGUR",
            1,
            "ru-school2022:recipe:54-22г",
        ),
    ),
)
CABBAGE_REVIEWED_PIN = ManifestPin(
    path=PACKAGE + "revision-2026-12-12-cabbage-authority-proposal-r2.json",
    revision="2026-12-12-cabbage-authority-proposal-r2",
    sha256="f9ac3525df3400b21e72ef17ca5d9aa5c3f7a34f12b87138ff3b1a7cced8379c",
    independent_review_reference=(
        "docs/family-food/school2022-bulgur-cabbage-form-resource-r2-2026-12-12.md#cabbage-acceptance"
    ),
    targets=(
        (
            "SCHOOL2022_54_8G_STEWED_CABBAGE",
            1,
            "ru-school2022:recipe:54-8г",
        ),
    ),
)
APPROVED_MANIFESTS: tuple[ManifestPin, ...] = (
    POTATO_REVIEWED_PIN,
    BEET_REVIEWED_PIN,
    BULGUR_REVIEWED_PIN,
    CABBAGE_REVIEWED_PIN,
)
ACTIVE_PINS: frozenset[tuple] = frozenset(
    {
        POTATO_REVIEWED_PIN.key,
        BEET_REVIEWED_PIN.key,
        BULGUR_REVIEWED_PIN.key,
        CABBAGE_REVIEWED_PIN.key,
    }
)
HISTORICAL_PINS: frozenset[tuple] = frozenset(
    {
        POTATO_REVIEWED_PIN.key,
        BEET_REVIEWED_PIN.key,
        BULGUR_REVIEWED_PIN.key,
        CABBAGE_REVIEWED_PIN.key,
    }
)


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _sha(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "Повторяющийся ключ School2022 V2.")
        result[key] = value
    return result


def _reject_float(value):
    raise ValueError("School2022 V2 требует точные десятичные строки.")


def _positive(value):
    _require(isinstance(value, str), "Ожидается десятичная строка.")
    number = Decimal(value)
    _require(number.is_finite() and number > 0, "Ожидается положительное число.")
    _require(format(number, "f") == value, "Неканоническая десятичная строка.")
    return number


def food_identity_snapshot(food):
    """Portable identity fields; UUID is resolved separately in the target."""
    return {
        "canonical_code": food.canonical_code,
        "canonical_name": food.canonical_name,
        "category_code": food.category_code,
        "default_unit": food.default_unit.value,
    }


def food_identity_sha256(identity):
    raw = json.dumps(
        identity, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _validate_ingredient_binding(ingredient):
    binding = ingredient.get("identity_binding")
    _require(
        ingredient.get("form_review") == "REVIEWED_EXACT_FORM"
        and isinstance(binding, dict),
        "School2022 V2: отсутствует проверенная привязка формы ингредиента.",
    )
    expected = binding.get("expected")
    _require(
        isinstance(expected, dict)
        and set(expected)
        == {"canonical_code", "canonical_name", "category_code", "default_unit"}
        and all(isinstance(v, str) and v.strip() for v in expected.values())
        and expected["canonical_code"] == ingredient["food_code"]
        and expected["default_unit"] == "g"
        and _sha(binding.get("identity_sha256"))
        and food_identity_sha256(expected) == binding["identity_sha256"],
        "School2022 V2: неверный отпечаток идентичности ингредиента.",
    )
    reference = binding.get("creation_reference")
    form = binding.get("source_form_evidence")
    _require(
        isinstance(reference, str)
        and reference.startswith("data/")
        and "#" in reference
        and isinstance(binding.get("creation_git_blob"), str)
        and re.fullmatch(r"[a-f0-9]{40}", binding["creation_git_blob"]) is not None
        and isinstance(form, str)
        and bool(form.strip()),
        "School2022 V2: отсутствует основание идентичности и формы.",
    )


def _ingredient_identities_match(scope, detail, record, *, require_active=False):
    """Check persisted UUIDs against the exact reviewed code owner and identity."""
    expected_rows = record["ingredients"]
    if len(detail.ingredients) != len(expected_rows):
        return False
    for actual, expected_row in zip(detail.ingredients, expected_rows, strict=True):
        expected = expected_row["identity_binding"]["expected"]
        owner = scope.food_ingredients.get_by_code(expected_row["food_code"])
        resolved = scope.food_ingredients.get(actual.food_ingredient_id)
        if (
            owner is None
            or resolved is None
            or owner.id != actual.food_ingredient_id
            or resolved.id != owner.id
            or food_identity_snapshot(owner) != expected
            or food_identity_snapshot(resolved) != expected
            or (require_active and not owner.is_active)
        ):
            return False
    return True


def _validate_record(record, pin):
    code = record["canonical_code"]
    number = record["version_number"]
    sid = record["source_recipe_id"]
    variant = record["source_variant_id"]
    output = _positive(record["source_output_g"])
    _require(
        isinstance(code, str)
        and code.startswith("SCHOOL2022_")
        and type(number) is int
        and number >= 1
        and sid.startswith("ru-school2022:recipe:")
        and variant.startswith(sid + ":source-variant:")
        and record["source_route_id"].startswith(variant + ":selection:")
        and record["source_name"] == "ru-school2022"
        and record["source_version"] == "sha256:" + EDITION
        and record["source_locator"] == SOURCE_URL
        and record["source_data_type"] == "NORMATIVE_RECIPE_CARD_PDF"
        and record["rights_review_status"] == "REVIEWED"
        and bool(record["rights_basis"])
        and record["review_reference"] == f"{pin.path}#{code}.v{number}"
        and _sha(record["card_record_sha256"])
        and _sha(record["process_sha256"]),
        "Не совпадают источник, редакция или идентичность School2022 V2.",
    )
    _require(
        _positive(record["base_servings"]) == 1
        and _positive(record["source_original_servings"]) == 1,
        "V2 требует точный однопорционный исходный выход.",
    )
    _require(
        record["canonical_name"]
        and record["source_output_text"]
        and record["steps"]
        and all(isinstance(s, str) and s.strip() for s in record["steps"])
        and record["process_resource_review"],
        "Нет полного reviewed seed School2022 V2.",
    )
    pages = record["source_pdf_pages"]
    _require(
        isinstance(pages, list)
        and len(pages) == 2
        and all(type(x) is int and x > 0 for x in pages)
        and pages[0] <= pages[1],
        "Некорректные страницы School2022 V2.",
    )
    fields, unknown = record["fields"], record["unknown"]
    _require(
        isinstance(fields, dict)
        and isinstance(unknown, dict)
        and "ENERGY_KCAL" in fields
        and len(fields) >= 2
        and set(fields) <= set(FIELDS)
        and not (set(fields) & set(unknown))
        and set(fields) | set(unknown) == set(NUTRIENT_CODES)
        and all(isinstance(v, str) and v for v in unknown.values()),
        "Некорректная partition нутриентов School2022 V2.",
    )
    for nutrient, evidence in fields.items():
        column, unit = FIELDS[nutrient]
        _require(
            evidence["column"] == column
            and evidence["unit"] == unit
            and evidence["method"] == "PUBLISHER_DECLARED_METHOD_NOT_STATED"
            and _positive(evidence["output_g"]) == output
            and _positive(evidence["amount"])
            == _positive(evidence["lexeme"].replace(",", "."))
            and type(evidence["page"]) is int
            and pages[0] <= evidence["page"] <= pages[1]
            and type(evidence["row"]) is int
            and evidence["row"] > 0
            and _sha(evidence["row_sha256"]),
            f"Неверное основание поля School2022 V2: {nutrient}.",
        )
    _require(record["ingredients"], "Нет ингредиентов School2022 V2.")
    for ingredient in record["ingredients"]:
        _require(
            ingredient["food_code"]
            and ingredient["source_label"]
            and ingredient["form_review"]
            and ingredient["mapping_reference"]
            and _positive(ingredient["gross_g"]) >= _positive(ingredient["net_g"]),
            "Неполная форма/масса School2022 V2.",
        )
        _validate_ingredient_binding(ingredient)
    _require(
        record.get("source_review") == "REVIEWED_EXACT_SOURCE_AND_SEED",
        "School2022 V2: источник и seed не приняты.",
    )
    old = v1.school_card_for_recipe(code)
    _require(
        old is None
        or number > old.parent_version_number + int(old.hold_reason is None),
        "School2022 V2 не заменяет закреплённые версии V1.",
    )
    parents = record["predecessors"]
    _require(isinstance(parents, list), "Некорректная цепочка School2022 V2.")
    if record["kind"] == "NEW_INACTIVE_ROOT":
        _require(number == 1 and not parents, "Корень V2 не имеет предшественника.")
    else:
        _require(
            record["kind"] == "ACTIVE_SUCCESSOR"
            and number > 1
            and [p["version"] for p in parents] == list(range(1, number)),
            "Неполная цепочка предшественников School2022 V2.",
        )
        for parent in parents:
            _require(
                all(
                    _sha(parent[k])
                    for k in (
                        "seed_sha256",
                        "authority_metadata_sha256",
                        "authority_value_sha256",
                    )
                ),
                "Нет закреплённой цепочки предшественников School2022 V2.",
            )
    _require(
        record["activation_status"]
        in (
            "HOLD_ROLE_PORTION_SHOPPING_AP_EP_AND_EXCLUSION_REVIEW",
            "REVIEWED_PASS",
        ),
        "Неизвестный статус активации.",
    )
    if record["activation_status"] == "REVIEWED_PASS":
        _require(
            bool(record.get("activation_review_reference")),
            "Активация требует отдельного review.",
        )


def _load(raw: bytes, pin: ManifestPin):
    _require(
        _sha(pin.sha256) and hashlib.sha256(raw).hexdigest() == pin.sha256,
        "Нарушена независимая контрольная сумма School2022 V2.",
    )
    _require(
        pin.path == f"{PACKAGE}revision-{pin.revision}.json"
        and re.fullmatch(r"[A-Za-z0-9_-]+", pin.revision) is not None
        and bool(pin.independent_review_reference),
        "Не утверждён locator manifest School2022 V2.",
    )
    obj = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_pairs,
        parse_float=_reject_float,
        parse_constant=_reject_float,
    )
    _require(
        obj["schema"] == RULE
        and obj["edition_sha256"] == EDITION
        and obj["revision"] == pin.revision
        and obj["owner_decision"] == OWNER_DECISION,
        "Manifest School2022 V2 не соответствует принятому решению.",
    )
    _require(
        obj.get("review_state") == "REVIEWED_EXACT_MANIFEST",
        "School2022 V2: кандидат не является проверенным manifest.",
    )
    records = obj["records"]
    _require(isinstance(records, list) and records, "Пустой manifest School2022 V2.")
    identities, sources = set(), set()
    for record in records:
        _validate_record(record, pin)
        key = (record["canonical_code"], record["version_number"])
        source_key = (record["source_recipe_id"], record["version_number"])
        _require(
            key not in identities and source_key not in sources,
            "Повторяющаяся версия или источник School2022 V2.",
        )
        identities.add(key)
        sources.add(source_key)
    targets = tuple(
        (r["canonical_code"], r["version_number"], r["source_recipe_id"])
        for r in records
    )
    _require(
        targets == pin.targets,
        "Не совпадает независимый индекс идентичностей School2022 V2.",
    )
    return tuple(records)


def approved_entries():
    seen, seen_source = set(), set()
    result = []
    for pin in APPROVED_MANIFESTS:
        # Re-read and parse exact verified bytes; no mutable cached manifest object.
        for record in _load((ROOT / pin.path).read_bytes(), pin):
            key = (record["canonical_code"], record["version_number"])
            source_key = (record["source_recipe_id"], record["version_number"])
            _require(
                key not in seen and source_key not in seen_source,
                "Конфликт утверждённых manifest School2022 V2.",
            )
            seen.add(key)
            seen_source.add(source_key)
            result.append((pin, record))
    return tuple(result)


def seed_for(record):
    reference = record["review_reference"]
    return TrustedRecipeSeed(
        canonical_code=record["canonical_code"],
        canonical_name=record["canonical_name"],
        initial_is_active=False,
        version=TrustedRecipeVersionSeed(
            base_servings=_positive(record["base_servings"]),
            meal_type_code=record["meal_type_code"],
            prep_time_minutes=None,
            cook_time_minutes=None,
            total_time_minutes=None,
            difficulty_code=None,
            batch_friendly=None,
            freezable=None,
            storage_days_fridge=None,
            storage_days_freezer=None,
            verification_status="SOURCE_VERIFIED",
            verified_at=datetime.fromisoformat(record["verified_at"]),
            source_name=record["source_name"],
            source_recipe_id=record["source_recipe_id"],
            source_url=record["source_locator"],
            source_version=record["source_version"],
            source_retrieved_at=None,
            source_document_sha256=EDITION,
            source_original_servings=_positive(record["source_original_servings"]),
            rights_review_status=record["rights_review_status"],
            rights_basis=record["rights_basis"],
            change_note=f"{RULE} {reference}",
            ingredients=tuple(
                TrustedRecipeIngredientSeed(
                    food_ingredient_code=row["food_code"],
                    quantity=_positive(row["net_g"]),
                    unit="g",
                    source_amount_text=(
                        f"{row['source_label']}: брутто {row['gross_g']} г; "
                        f"нетто {row['net_g']} г"
                    ),
                    normalization_note="School2022: точные массы исходной карты; форма закреплена manifest.",
                )
                for row in record["ingredients"]
            ),
            steps=tuple(record["steps"]),
            equipment_codes=(),
            source_output_g=_positive(record["source_output_g"]),
            source_output_text=record["source_output_text"],
        ),
    )


def spec_for(record):
    from app.services.recipe_nutrition_v2 import ReviewedPreparedRecipeNutritionSpec

    return ReviewedPreparedRecipeNutritionSpec(
        trusted_recipe_seed=seed_for(record),
        recipe_code=record["canonical_code"],
        source_name=record["source_name"],
        source_recipe_id=record["source_recipe_id"],
        source_version=record["source_version"],
        source_document_sha256=EDITION,
        output_mass_g=_positive(record["source_output_g"]),
        source_locator=record["source_locator"],
        source_data_type=record["source_data_type"],
        rights_review_status=record["rights_review_status"],
        rights_basis=record["rights_basis"],
        review_reference=record["review_reference"],
        expected_available_amounts=tuple(
            (code, _positive(evidence["amount"]))
            for code, evidence in record["fields"].items()
        ),
        expected_unknown_codes=tuple(record["unknown"]),
        require_recipe_inactive=record["kind"] == "NEW_INACTIVE_ROOT",
        recipe_version_number=record["version_number"],
    )


def _marked(detail, source):
    return detail.version.change_note.startswith(
        RULE
    ) or source.review_reference.startswith(PACKAGE)


def _matching_entry(detail, entries):
    matches = [
        (pin, row)
        for pin, row in entries
        if row["canonical_code"] == detail.recipe.canonical_code
        and row["version_number"] == detail.version.version_number
    ]
    return matches[0] if len(matches) == 1 else None


def is_corpus_decision(detail, source, amounts):
    if _marked(detail, source):
        return True
    is_school = (
        detail.version.source_name == "ru-school2022"
        or source.source_name == "ru-school2022"
        or detail.version.source_document_sha256 == EDITION
        or source.source_document_sha256 == EDITION
        or detail.version.source_recipe_id.startswith("ru-school2022:")
        or detail.recipe.canonical_code.startswith("SCHOOL2022_")
    )
    if not is_school:
        return False
    # Dispatch from the separately reviewed identity index, never by opening
    # a later source package during a legacy energy-only receipt.
    # Known targets still fail closed if their manifest is missing/corrupt.
    return any(
        number == detail.version.version_number
        and (
            code == detail.recipe.canonical_code
            or source_id == detail.version.source_recipe_id
        )
        for pin in APPROVED_MANIFESTS
        for code, number, source_id in pin.targets
    )


def _sealed(scope, detail, authority):
    amounts = sealed_prepared_amounts(scope, detail, authority)
    if amounts is None:
        return None
    if (
        authority.registry_version != REGISTRY_VERSION
        or authority.nutrient_set_version != NUTRIENT_SET_VERSION
        or authority.recipe_calculation_version != PREPARED_RECIPE_CALCULATION_VERSION
        or any(
            v.registry_version != REGISTRY_VERSION
            for v in scope.prepared.list_values(detail.version.id)
        )
    ):
        return None
    return amounts


def matches_corpus_decision(scope, detail, source, amounts, *, historical):
    try:
        found = _matching_entry(detail, approved_entries())
        if found is None:
            return False
        pin, row = found
        if pin.key not in (HISTORICAL_PINS if historical else ACTIVE_PINS):
            return False
        spec = spec_for(row)
        if (
            not trusted_recipe_seed_matches(scope, detail, spec.trusted_recipe_seed)
            or not _ingredient_identities_match(scope, detail, row)
            or source_metadata_digest(source) != source_metadata_digest(spec)
            or amounts != dict(spec.expected_available_amounts)
            or any(
                i.optional or scope.bindings.get(i.id) is not None
                for i in detail.ingredients
            )
            or not detail.ingredients
        ):
            return False
        persisted = scope.prepared.get_authority(detail.version.id)
        if persisted is not None and _sealed(scope, detail, persisted) != amounts:
            return False
        if row["kind"] == "NEW_INACTIVE_ROOT":
            return (
                detail.version.version_number == 1
                and detail.version.created_from_version_id is None
            )

        # Exact immutable ancestor chain; never infer a parent from a current name.
        current = detail
        latest_parent_amounts = None
        for parent_pin in reversed(row["predecessors"]):
            if current.version.created_from_version_id is None:
                return False
            parent = scope.versions.get_detail(current.version.created_from_version_id)
            if (
                parent is None
                or parent.recipe.id != detail.recipe.id
                or parent.version.version_number != parent_pin["version"]
                or parent.version.source_document_sha256 != EDITION
                or parent.version.source_recipe_id != row["source_recipe_id"]
                or parent.version.source_output_g != spec.output_mass_g
            ):
                return False
            authority = scope.prepared.get_authority(parent.version.id)
            old_amounts = _sealed(scope, parent, authority)
            if (
                old_amounts is None
                or authority.value_sha256 != parent_pin["authority_value_sha256"]
                or source_metadata_digest(authority)
                != parent_pin["authority_metadata_sha256"]
                or seed_digest(_fixture_persisted_seed(scope, parent))
                != parent_pin["seed_sha256"]
            ):
                return False
            if is_corpus_decision(parent, authority, old_amounts):
                if not matches_corpus_decision(
                    scope, parent, authority, old_amounts, historical=historical
                ):
                    return False
            elif is_school_decision(parent, authority, old_amounts):
                if not matches_school_successor(
                    scope, parent, authority, old_amounts, historical=historical
                ):
                    return False
            elif set(old_amounts) != {"ENERGY_KCAL"}:
                return False
            if latest_parent_amounts is None:
                # A nutrition-only successor cannot change the approved recipe.
                if tuple(i.food_ingredient_id for i in parent.ingredients) != tuple(
                    i.food_ingredient_id for i in detail.ingredients
                ):
                    return False
                parent_seed = _fixture_persisted_seed(scope, parent)
                expected_seed = replace(
                    parent_seed, change_note=detail.version.change_note
                )
                if seed_digest(expected_seed) != seed_digest(
                    spec.trusted_recipe_seed.version
                ):
                    return False
                if source_metadata_digest(
                    replace(authority, review_reference=spec.review_reference)
                ) != source_metadata_digest(spec):
                    return False
                latest_parent_amounts = old_amounts
            current = parent
        return (
            current.version.created_from_version_id is None
            and latest_parent_amounts is not None
            and set(latest_parent_amounts) < set(amounts)
            and all(amounts[k] == v for k, v in latest_parent_amounts.items())
        )
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError):
        return False


def guard_corpus_fresh(uow, detail, source):
    found = _matching_entry(detail, approved_entries())
    if found is None:
        return False
    pin, record = found
    if pin.key not in ACTIVE_PINS or not _ingredient_identities_match(
        uow, detail, record, require_active=True
    ):
        return False
    recipe = detail.recipe
    if record["kind"] == "ACTIVE_SUCCESSOR":
        return (
            recipe.is_active
            and not source.require_recipe_inactive
            and uow.is_fresh_recipe_head(recipe.id, detail.version.id)
        )
    if recipe.is_active or not source.require_recipe_inactive:
        return False
    # Card/edition is conservatively unique across all historical recipe identities.
    # Variant identity is pinned in the manifest; distinct same-card roots need a
    # separate accepted representation, not a name-based duplicate.
    for other in uow.recipes.list_all():
        if other.id == recipe.id:
            continue
        if any(
            v.source_recipe_id == record["source_recipe_id"]
            and v.source_document_sha256 == EDITION
            for v in uow.versions.list_for_recipe(other.id)
        ):
            return False
    return uow.protect_new_inactive_root(recipe.id, detail.version.id)
