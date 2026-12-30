"""Assemble only the runtime and checked-in inputs. Never scan local user directories."""
from pathlib import Path
import shutil
import sys


def package(target):
    root = Path(__file__).resolve().parents[1]
    paths = [
        "FamilyFoodOS.command", "backend/VERSION", "backend/pyproject.toml",
        "backend/app", "frontend-next/public/family", "scripts/family_week_browser.py",
        "data/seed/food_ingredients/aliases.csv",
        "data/seed/food_ingredients/ingredients.csv", "data/seed/food_ingredients/nutrition.csv",
        "data/seed/ru_normative_recipe_corpus/mr_2_4_0162_19.bundle.json",
        "data/seed/recipes/recipes.json", "docs/family-food/family-week.md",
        "data/seed/meal_patterns/programs.json",
        "data/curation/pr7-support-meal-pattern-catalogue/evidence.json",
        "data/curation/planner-energy-allocation-v04/programs.json",
    ]
    paths.extend("data/curation/" + name for name in (
        "pr6-nutrient-vector-a","nutrient-registry-v2","pc2-native-v1/cards.json",
        "recipe-assembly-a-r1/quantity-authority.json","recipe-assembly-a-r1/candidate-funnel.json",
        "recipe-assembly-a-r4-n50200/quantity-authority.json",
        "r1g-catalogue-capacity-expansion/prepared-publication-specs.json",
        "r1f-cooked-nutrition-authority-gate/evidence.json",
        "r2e-cottage-casserole/publication-specs.json",
        "ru-school2022-step9-recipe-runtime/publication.json",
        "r3c-post-r3b-catalogue-gate/frozen-batch.json",
        "r3d-final-dc3-batch-gate/frozen-batch.json",
        "declared-macros-v1/portions.json", "retained-source-catalogue-v1/records.jsonl",
        "pr4/recipe-corpus.json", "pr4/ingredient-coverage.csv",
        "full-retained-recipe-catalogue-v1/fns430-source-native.json",
        "full-retained-recipe-catalogue-v1/fns430-ingredient-facts.txt",
        "v22-13-candidate-a/quantity-process-review.json",
    ))
    for pattern in ("data-corpus-v1-dc1/source-relationships-part*.csv", "r2*/publication-specs.json", "r3*/publication-specs.json",
                    "school2022-corpus-prepared-v2/revision-*.json",
                    "v22-13-map-a/recipe-candidates-part*.csv", "v22-13-map-a/ingredient-mapping-part*.csv"):
        paths.extend(str(p.relative_to(root)) for p in (root/"data/curation").glob(pattern))
    target.mkdir()
    for path in sorted(set(paths)):
        dest = target / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if (root/path).is_dir():
            shutil.copytree(root/path, dest, ignore=shutil.ignore_patterns(
                "__pycache__", "tests", "*.pyc", "*.sqlite*", "*.db", ".env*"))
        else:
            shutil.copy2(root/path, dest)


if __name__ == "__main__":
    package(Path(sys.argv[1]))
