"""Required purchase forms for M1, never claims about the contents of a SKU."""

import hashlib
import json
from dataclasses import dataclass
from uuid import UUID

from app.services.declared_macros import DeclaredPortion
from app.services.meal_plan_contracts import DiagnosticIngredientFacts

# docs/family-food/m1-canonical-food.md. A revised set of card/seed pins needs
# independent form review, even if the declared nutrient values did not change.
_REVIEWED_CARDS = "b36655788c9447e172cb9c8f4a0a6cc63f3efead80e5b692afa5d410dc001a2b"
_SCHOOL = "c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d"
_MR = "973acb53eee7a04c76853dff80988a0f9b70e704495b715639cd8a34a747293e"

# Closed requirements within these exact recipes. No inference from free text,
# retail names, approximate matches or the absence of a composition binding.
_FORMS = frozenset(
    {
        ("ATLANTIC_SALMON_FILLET_RAW", "Сёмга, филе сырое", "fish_seafood"),
        ("BARLEY_PEARLED", "Крупа перловая", "grains"),
        ("BUCKWHEAT", "Гречневая крупа", "grains"),
        (
            "BUTTER_PEASANT_72_5_UNSALTED",
            "Масло сливочное крестьянское 72,5% несолёное",
            "fats_oils",
        ),
        ("CABBAGE_GREEN", "Капуста белокочанная", "vegetables"),
        ("CARROT", "Морковь", "vegetables"),
        ("CARROT_RED_RAW", "Морковь свежая красная", "vegetables"),
        ("CHICKEN_BREAST", "Грудка куриная без кожи", "poultry"),
        ("CHICKEN_CATEGORY_1_WHOLE_RAW", "Курица 1 категории, тушка сырая", "poultry"),
        ("COD_FILLET_RAW", "Треска, филе сырое", "fish"),
        ("CORN_GROATS", "Крупа кукурузная", "grains"),
        ("EGG", "Яйцо куриное целое", "eggs"),
        ("FLOUR_WHEAT_FIRST_GRADE", "Мука пшеничная 1 сорта", "grains"),
        ("MILK_2_5", "Молоко 2,5%", "dairy"),
        ("MILK_3_2", "Молоко 3,2%", "dairy"),
        ("MILLET_GROATS", "Крупа пшенная", "grains"),
        ("OATS_ROLLED", "Овсяные хлопья", "grains"),
        ("OAT_GROATS", "Крупа овсяная", "grains"),
        ("ONION_BULB_FRESH", "Лук репчатый свежий", "vegetables"),
        ("PARSLEY", "Петрушка свежая", "herbs_spices"),
        ("PARSLEY_ROOT_RAW", "Петрушка, корень свежий", "vegetables"),
        ("PINK_SALMON_FILLET_RAW", "Горбуша, филе сырое", "fish_seafood"),
        ("POLLOCK_FILLET_RAW", "Минтай, филе сырое", "fish_seafood"),
        ("POTATO", "Картофель", "vegetables"),
        ("RICE_GROATS", "Крупа рисовая", "grains"),
        ("SALT_IODIZED", "Соль поваренная йодированная", "staples"),
        ("SEMOLINA_GROATS", "Крупа манная", "grains"),
        ("SPLIT_PEAS_DRY", "Горох лущёный сухой", "legumes"),
        ("SUGAR", "Сахар-песок", "staples"),
        ("SUNFLOWER_OIL", "Масло подсолнечное", "fats_oils"),
        ("TOMATO", "Томат", "vegetables"),
        ("WATER", "Вода питьевая", "staples"),
        ("WHEAT_GROATS", "Крупа пшеничная", "grains"),
    }
)
_SALT_CATALOGUE = "70b9b3c0165f4f6e959ab39b9c4e47ca3643cbfd0728435d165b52fc16fbbb2e"


@dataclass(frozen=True)
class CanonicalInput:
    recipe_version_id: UUID
    recipe_ingredient_id: UUID
    food_ingredient_id: UUID
    canonical_code: str
    required_form: str
    nested_food_ingredient_ids: frozenset[UUID]
    rule: str = "M1_CANONICAL_FOOD_V1"


def reviewed_salt(foods) -> UUID | None:
    # Only for iodized salt. The fortifiers have no selectable identity in
    # this edition. Any change to that vocabulary requires review. One extra
    # row detects additions even if they sort after all 227 current entries.
    active = foods.list_active(limit=228)
    signature = sorted(
        (f.canonical_code, f.canonical_name, f.category_code) for f in active
    )
    if (
        hashlib.sha256(json.dumps(signature, ensure_ascii=False).encode()).hexdigest()
        != _SALT_CATALOGUE
    ):
        return None
    salt = foods.get_by_code("SALT")
    if (
        salt is None
        or not salt.is_active
        or salt.default_unit.value != "g"
        or salt not in active
        or salt.canonical_code != "SALT"
    ):
        return None
    return salt.id


def requirements(
    scope,
    detail,
    portion: DeclaredPortion | None,
    facts: tuple[DiagnosticIngredientFacts, ...],
    salt_id,
) -> tuple[CanonicalInput, ...]:
    """Use only the current projection returned by PreparedRecipeReader in this snapshot."""
    version = detail.version
    if (
        portion is None
        or portion.package_sha != _REVIEWED_CARDS
        or portion.recipe_version_id != version.id
        or portion.recipe_code != detail.recipe.canonical_code
        or portion.version_number != version.version_number
        or portion.source != version.source_recipe_id
        or portion.edition != version.source_document_sha256
        or portion.edition not in (_MR, _SCHOOL)
        or len(facts) != len(detail.ingredients)
    ):
        return ()
    result = []
    for pos, (row, fact) in enumerate(zip(detail.ingredients, facts, strict=True), 1):
        if (
            row.recipe_version_id != version.id
            or row.id != fact.recipe_ingredient_id
            or row.position != pos
            or row.food_ingredient_id != fact.food_ingredient_id
            or row.quantity != fact.quantity
            or fact.quantity <= 0
            or row.optional
            or fact.optional
            or not fact.is_active
            or not (row.unit.value == fact.unit == fact.default_unit == "g")
        ):
            return ()
        if (
            fact.membership_complete
            or fact.nested_food_ingredient_ids
            or scope.bindings.get(row.id) is not None
        ):
            continue
        food = scope.food_ingredients.get(row.food_ingredient_id)
        code = fact.canonical_code
        if (
            food is None
            or not food.is_active
            or food.id != row.food_ingredient_id
            or food.default_unit != row.unit
            or code != food.canonical_code
            or (code, food.canonical_name, food.category_code) not in _FORMS
        ):
            continue
        nested = frozenset()
        form = "PLAIN_SINGLE_FOOD"
        if code == "SALT_IODIZED":
            plain = salt_id()
            if plain is None or plain == food.id:
                continue
            nested = frozenset({plain})
            form = (
                "SALT_AND_POTASSIUM_IODIDE_ONLY"
                if portion.edition == _SCHOOL
                else "SALT_AND_POTASSIUM_IODATE_ONLY"
            )
        elif code == "BUTTER_PEASANT_72_5_UNSALTED":
            form = "UNSALTED_SWEET_CREAM_ONLY"
        elif code in ("MILK_2_5", "MILK_3_2"):
            form = "PLAIN_COW_MILK_ONLY"
        result.append(CanonicalInput(version.id, row.id, food.id, code, form, nested))
    return tuple(result)
