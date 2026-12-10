"""Reproduce the four raw-input commitments from the original archives, without a target DB."""

import argparse
import hashlib
import json
from pathlib import Path

from app.domain.nutrient_vector_backfill_v1 import canonical_json
from app.services.recipe_raw_input_science import (
    PINS,
    SciencePin,
    projection_digest,
    publication_digest,
)

from scripts.foodos_batch_bundle import build_batch_bundle
from scripts.foodos_batch_identity import CatalogueIdentities
from scripts.foodos_batch_science import scan_science
from scripts.import_foodos_v7 import FOODOS_V7, _snapshot

_FDCS = {2258586, 2258590, 2346407, 2346408}


def reproduce(foodos_zip: Path, foundation: Path, sr_legacy: Path):
    result = {}
    primary_foods = []
    with _snapshot(foodos_zip, FOODOS_V7) as connection:
        identities = CatalogueIdentities(connection, foodos_zip)
        scan = scan_science(
            connection,
            foundation,
            sr_legacy,
            direct_names=identities.direct_names,
            grain_heads=identities.heads,
        )
        for record in scan:
            fdc = record["card"]["fdc_id"]
            if fdc not in _FDCS:
                continue
            ingredient, semantic_key, reason = identities.resolve(record)
            if (
                reason
                or not ingredient
                or fdc in result
                or record["mass_state"] != "RAW"
            ):
                raise ValueError(f"Исходная форма FDC {fdc} не подтверждена.")
            bundle = build_batch_bundle(record, ingredient, semantic_key)
            primary_foods.append(record["food"])
            observations = json.loads(bundle.vector.observations_json)
            fields = {r["nutrient_code"]: r for r in observations}
            result[fdc] = SciencePin(
                ingredient.canonical_code,
                projection_digest(fdc, fields),
                bundle.vector.value_sha256,
                publication_digest(observations),
            )
    if result.keys() != _FDCS:
        raise ValueError("Исходный выпуск не содержит все четыре проверяемых FDC.")
    ordered = sorted(primary_foods, key=lambda row: int(row["fdc_id"]))
    return hashlib.sha256(canonical_json(ordered).encode()).hexdigest(), result


def main():
    from app.services.recipe_raw_input_source_rows import FOOD_ROWS_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--foodos-zip", type=Path, required=True)
    parser.add_argument("--foundation", type=Path, required=True)
    parser.add_argument("--sr-legacy", type=Path, required=True)
    args = parser.parse_args()
    food_hash, actual = reproduce(args.foodos_zip, args.foundation, args.sr_legacy)
    if actual != PINS or food_hash != FOOD_ROWS_SHA256:
        raise ValueError("Научные проекции отличаются от принятых пинов.")
    print(
        json.dumps({fdc: pin.science for fdc, pin in sorted(actual.items())}, indent=2)
    )


if __name__ == "__main__":
    main()
