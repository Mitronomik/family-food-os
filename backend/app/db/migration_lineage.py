"""Read-only inspection of a candidate database's migration lineage.

Durable contract:
``docs/decisions/0016-launcher-assisted-restore.md`` § 3 (`CR-010`) and
``docs/backup-and-restore.md`` § 3.

`C4-I` has to answer two questions about a **staged Restore candidate**: is its
recorded migration history an exact ordered prefix of the chain this application
knows, and does it carry the stable FamilyFoodOS workspace identity? Everything
here exists to answer those questions **without writing to the candidate**.

That rules out the obvious reuse. `app.db.migrations.applied_migration_ids`
calls `_ensure_migration_table`, which issues `CREATE TABLE IF NOT EXISTS` —
correct for a database the application owns and about to migrate, and exactly
wrong for a candidate that must stay byte-identical to what the user chose. A
read-only connection would make that call fail rather than mutate, but a failure
is not the same answer as "this file has no migration history", and the
distinction decides whether the candidate is rejected or silently repaired.

So this module reads, classifies and reports. It never creates the migration
table, never inserts a row, never runs a migration, and never repairs anything.
It is not a second migration registry: the expected chain still comes from
``app.db.migrations.MIGRATION_MODULES`` through `expected_migration_ids()`, so a
new migration added there is picked up here with no second list to update.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Literal

from app.db.connection import read_snapshot
from app.db.migrations import (
    MIGRATION_TABLE,
    admission_receipts_migration,
    expected_migration_ids,
)
from app.identity import WORKSPACE_SOURCE, WORKSPACE_SOURCE_SETTING_KEY

FAMILY_FOOD_IDENTITY_MIGRATION_ID = "0021_family_food_identity"

# The two columns `_ensure_migration_table` creates. A candidate whose migration
# table has some other shape is not one this application wrote, and reading
# `migration_id` out of it would be a guess rather than a fact.
EXPECTED_MIGRATION_TABLE_COLUMNS: tuple[str, ...] = ("migration_id", "applied_at")

# The tables each migration adds, keyed by migration ID. This is the minimum
# required-table mapping for a supported known migration prefix: a candidate that
# records `0007_recipes` must actually contain the recipe tables, or its history
# is describing a schema the file does not have.
#
# `0017_import_apply_status` and `0019_production_batch_tax_rate_snapshots` are
# deliberately mapped to no *new* table. `0017` rebuilds `import_sources` and
# `import_drafts` through `*_new` scratch tables that are renamed over the
# originals, and `0019` only adds columns. Neither leaves a table behind that
# `0016` had not already required.
REQUIRED_TABLES_BY_MIGRATION: dict[str, frozenset[str]] = {
    "0001_infrastructure": frozenset({"app_settings", "audit_logs"}),
    "0002_ingredients": frozenset({"ingredients"}),
    "0003_ingredient_lots": frozenset({"ingredient_lots"}),
    "0004_stock_movements": frozenset({"stock_movements"}),
    "0005_packaging_items": frozenset({"packaging_items"}),
    "0006_packaging_stock_movements": frozenset({"packaging_stock_movements"}),
    "0007_recipes": frozenset(
        {"recipe_templates", "recipe_versions", "recipe_ingredients"}
    ),
    "0008_clients": frozenset({"clients"}),
    "0009_client_recipes": frozenset({"client_recipes", "client_recipe_ingredients"}),
    "0010_catalog": frozenset(
        {
            "catalog_categories",
            "catalog_tags",
            "ingredient_catalog_tags",
            "packaging_item_catalog_tags",
            "recipe_template_catalog_tags",
        }
    ),
    "0011_client_wishes_feedback": frozenset({"client_wishes", "client_feedback"}),
    "0012_orders": frozenset({"orders"}),
    "0013_production_batches": frozenset(
        {
            "production_batches",
            "production_batch_ingredients",
            "production_batch_packaging",
        }
    ),
    "0014_alerts": frozenset({"alerts"}),
    "0015_purchase_suggestions": frozenset({"purchase_suggestions"}),
    "0016_import_drafts": frozenset(
        {"import_sources", "import_drafts", "import_draft_rows"}
    ),
    "0017_import_apply_status": frozenset(),
    "0018_demo_data_tracking": frozenset({"demo_data_sessions", "demo_data_records"}),
    "0019_production_batch_tax_rate_snapshots": frozenset(),
    "0020_artifact_audit_operations": frozenset({"artifact_audit_operations"}),
    "0021_family_food_identity": frozenset(),
    "0022_household_foundation": frozenset({"households", "household_members"}),
    "0023_food_ingredient_catalogue": frozenset(
        {
            "food_ingredients",
            "food_ingredient_aliases",
            "food_nutrition_profiles",
            "food_ingredient_allergens",
        }
    ),
    "0024_food_recipe_catalogue": frozenset(
        {
            "food_recipes",
            "food_recipe_versions",
            "food_recipe_ingredients",
            "food_recipe_steps",
            "food_recipe_equipment",
        }
    ),
    "0025_pantry": frozenset({"pantry_items", "pantry_movements"}),
    "0026_nutrition_measure_evidence": frozenset(
        {
            "nutrition_measure_evidence",
            "recipe_ingredient_nutrition_assessments",
            "recipe_ingredient_nutrition_assessment_issues",
        }
    ),
    # 0027 rebuilds the existing RecipeVersion table; no new table survives.
    "0027_recipe_same_source_revisions": frozenset(),
    "0028_normalized_nutrient_vector": frozenset(
        {
            "nutrient_registry_snapshots",
            "nutrient_definitions",
            "nutrition_vector_seals",
            "nutrient_values",
        }
    ),
    "0029_food_composition_core": frozenset(
        {
            "food_yield_models",
            "food_retention_profiles",
            "food_retention_values",
            "food_transformations",
            "food_composition_versions",
            "food_composition_nodes",
            "food_composition_steps",
        }
    ),
    "0030_recipe_source_corpus": frozenset(
        {
            "recipe_source_documents",
            "recipe_source_cards",
            "recipe_source_card_variants",
            "recipe_source_card_ingredients",
            "recipe_source_declared_nutrients",
        }
    ),
    "0031_meal_pattern_catalogue": frozenset(
        {
            "meal_pattern_programs",
            "meal_pattern_program_versions",
            "meal_pattern_opportunities",
            "meal_pattern_tags",
            "meal_pattern_evidence",
        }
    ),
    "0032_meal_plan_serving": frozenset(
        {
            "member_meal_pattern_selections",
            "member_meal_pattern_opportunities",
            "meal_plans",
            "meal_plan_member_selections",
            "meal_plan_events",
            "servings",
        }
    ),
    "0034_partial_nutrition_profiles": frozenset(
        {"food_nutrition_profile_observations"}
    ),
    "0035_versioned_nutrient_registry": frozenset(),
    "0036_member_reference_methodology_selection": frozenset(
        {"member_reference_methodology_selections"}
    ),
    "0037_meal_plan_reference_methodology_pins": frozenset(
        {"meal_plan_member_reference_methodology_pins"}
    ),
    "0038_transformation_applicability": frozenset(
        {"food_transformation_applicability"}
    ),
    "0039_recipe_ingredient_composition_binding": frozenset(
        {"recipe_ingredient_composition_bindings"}
    ),
    # 0040 adds nullable columns to the existing RecipeVersion table.
    "0040_recipe_version_source_output": frozenset(),
    # 0041 adds nullable allocation columns to existing Meal Pattern tables.
    "0041_meal_pattern_energy_allocation": frozenset(),
    "0042_recipe_prepared_output_nutrition": frozenset(
        {"recipe_prepared_nutrition_authorities", "recipe_prepared_nutrient_values"}
    ),
    "0043_shopping_engine": frozenset(
        {"shopping_lists", "shopping_list_items", "shopping_unresolved_obligations"}
    ),
    "0044_meal_plan_components": frozenset(
        {
            "meal_plan_event_compositions",
            "meal_plan_event_components",
            "meal_plan_component_servings",
        }
    ),
    "0045_household_member_food_exclusions": frozenset(
        {"household_member_excluded_food_ingredients"}
    ),
    "0046_evidence_registry_v1": frozenset(
        {
            "evidence_registrations",
            "evidence_subjects",
            "evidence_records",
            "evidence_artifacts",
            "evidence_links",
        }
    ),
    "0047_meal_plan_initial_admission_receipts": frozenset(
        {"meal_plan_initial_admission_receipts"}
    ),
}

# The foundational tables promised by migration `0001`. Stable FamilyFoodOS
# identity is checked separately because table presence alone cannot distinguish
# an unmarked CosmeticWorkshopOS-era database from this product.
WORKSPACE_IDENTITY_TABLES: frozenset[str] = frozenset(
    {MIGRATION_TABLE, "app_settings", "audit_logs"}
)

LineageStatus = Literal["known_prefix", "rejected"]

LineageRejection = Literal[
    "migration-table-missing",
    "migration-table-shape-unexpected",
    "migration-schema-mismatch",
    "migration-history-empty",
    "migration-history-unreadable",
    "duplicate-migration-id",
    "unknown-migration-id",
    "reordered-migration-id",
    "skipped-migration-id",
    "schema-newer-than-application",
]


@dataclass(frozen=True)
class MigrationLineage:
    """The verdict on one candidate's recorded migration history.

    `applied_ids` is populated only for an accepted `known_prefix`. A rejected
    lineage deliberately does not hand its caller a list to reason further about:
    the reason code is the complete answer, and the launcher's job is to reject,
    not to work around what it found.
    """

    status: LineageStatus
    rejection: LineageRejection | None = None
    applied_ids: tuple[str, ...] = ()

    @property
    def is_known_prefix(self) -> bool:
        return self.status == "known_prefix"

    @property
    def is_current_head(self) -> bool:
        """Whether the candidate already sits at the application's head schema.

        `False` for an accepted older prefix, which is exactly the case that will
        take the ordinary `before_migration` backup during restored startup.
        """
        return (
            self.is_known_prefix and list(self.applied_ids) == expected_migration_ids()
        )


def _rejected(reason: LineageRejection) -> MigrationLineage:
    return MigrationLineage(status="rejected", rejection=reason)


def migration_table_exists(connection: sqlite3.Connection) -> bool:
    """Whether the migration-history table is present, without creating it."""
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (MIGRATION_TABLE,),
    ).fetchone()
    return row is not None


def table_exists(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def has_family_food_workspace_identity(
    connection: sqlite3.Connection, applied_ids: tuple[str, ...] | list[str]
) -> bool:
    """Whether a known lineage carries the complete FamilyFoodOS identity.

    Restore accepts the candidate only when the identity migration is present
    in its already-validated lineage *and* ``app_settings`` contains exactly one
    stable machine marker with the canonical value. Missing tables, missing or
    duplicate rows, malformed settings storage and any other value all fail
    closed. ``product.name`` is deliberately not read: it is human-facing and
    mutable.

    The caller supplies the IDs returned by :func:`inspect_migration_lineage`.
    This function neither repairs the settings table nor runs the identity
    migration; it only reads through the caller's read-only connection.
    """
    if FAMILY_FOOD_IDENTITY_MIGRATION_ID not in applied_ids:
        return False
    try:
        if not table_exists(connection, "app_settings"):
            return False
        rows = connection.execute(
            "SELECT value FROM app_settings WHERE key = ?",
            (WORKSPACE_SOURCE_SETTING_KEY,),
        ).fetchall()
    except sqlite3.Error:
        return False
    return rows == [(WORKSPACE_SOURCE,)]


def _migration_table_shape_matches(connection: sqlite3.Connection) -> bool:
    columns = tuple(
        row[1]
        for row in connection.execute(
            f"PRAGMA table_info({MIGRATION_TABLE})"
        ).fetchall()
    )
    return columns == EXPECTED_MIGRATION_TABLE_COLUMNS


def read_recorded_migration_ids(connection: sqlite3.Connection) -> list[str]:
    """Every recorded migration ID, in the order the table stores them.

    `rowid` order, not `migration_id` order. The point of this read is to notice
    a *reordered* history, and sorting the rows here would erase the very
    evidence the caller is looking for.
    """
    rows = connection.execute(
        f"SELECT migration_id FROM {MIGRATION_TABLE} ORDER BY rowid"
    ).fetchall()
    return [row[0] for row in rows]


def classify_recorded_migration_ids(recorded: list[str]) -> MigrationLineage:
    """Classify a recorded history against the application's migration chain.

    Accepted only when `recorded` is an exact ordered prefix of the expected
    chain — same IDs, same order, starting at the first, with nothing missing in
    between. Every other shape gets its own reason code, because the launcher's
    user-safe categories differ: a newer schema is a *supported file this
    application is too old for*, while an unknown ID is a file it does not
    recognize at all.
    """
    if not recorded:
        return _rejected("migration-history-empty")
    if len(set(recorded)) != len(recorded):
        return _rejected("duplicate-migration-id")

    expected = expected_migration_ids()
    expected_positions = {
        migration_id: index for index, migration_id in enumerate(expected)
    }

    unknown = [
        migration_id
        for migration_id in recorded
        if migration_id not in expected_positions
    ]
    if unknown:
        # A history that contains the complete known chain *plus* extra IDs is a
        # database written by a later version of this application. Anything else
        # is simply not a history this application produced. The distinction
        # matters to the user-facing category and to nothing else — both are
        # rejected before the working database is touched.
        if set(expected).issubset(set(recorded)):
            return _rejected("schema-newer-than-application")
        return _rejected("unknown-migration-id")

    positions = [expected_positions[migration_id] for migration_id in recorded]
    if positions != sorted(positions):
        return _rejected("reordered-migration-id")
    if positions != list(range(len(positions))):
        return _rejected("skipped-migration-id")

    return MigrationLineage(status="known_prefix", applied_ids=tuple(recorded))


def inspect_migration_lineage(connection: sqlite3.Connection) -> MigrationLineage:
    """Read and classify one candidate's lineage through a read-only connection.

    The connection is the caller's, and it is expected to be opened
    `mode=ro`. Nothing here writes, so passing a writable connection would not
    change the outcome — but the read-only open is what makes that a property of
    the file rather than a promise of this function.
    """
    try:
        with read_snapshot(connection):
            if not migration_table_exists(connection):
                return _rejected("migration-table-missing")
            if not _migration_table_shape_matches(connection):
                return _rejected("migration-table-shape-unexpected")
            recorded = read_recorded_migration_ids(connection)
            lineage = classify_recorded_migration_ids(recorded)
            if (
                lineage.is_known_prefix
                and not admission_receipts_migration.schema_matches(
                    connection,
                    applied=admission_receipts_migration.MIGRATION_ID in recorded,
                )
            ):
                return _rejected("migration-schema-mismatch")
    except sqlite3.Error:
        return _rejected("migration-history-unreadable")
    return lineage


def required_tables_for_prefix(
    applied_ids: tuple[str, ...] | list[str],
) -> frozenset[str]:
    """The tables a database recording exactly `applied_ids` must contain.

    Union of the foundational tables and everything each recorded migration creates.
    Unknown IDs contribute nothing, because `classify_recorded_migration_ids`
    has already rejected any history that contains one.
    """
    required = set(WORKSPACE_IDENTITY_TABLES)
    for migration_id in applied_ids:
        required |= REQUIRED_TABLES_BY_MIGRATION.get(migration_id, frozenset())
    return frozenset(required)


def missing_required_tables(
    connection: sqlite3.Connection, applied_ids: tuple[str, ...] | list[str]
) -> frozenset[str]:
    """Which required tables the candidate does not actually have.

    A recorded history is a claim; this is the check that the file backs the
    claim up. An empty result means every table the recorded prefix promises is
    present.
    """
    present = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    return frozenset(required_tables_for_prefix(applied_ids) - present)
