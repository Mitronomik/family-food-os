"""Local staging projections of the five pinned FoodOS v7 catalogue relations."""

import sqlite3
from collections.abc import Iterator
from decimal import Decimal
from itertools import groupby
from operator import itemgetter

# Only these source columns may enter the private staging file. The caller
# verifies the SQLite payload and the object types before invoking this reader.
FOODS = "foodos_catalog_v7"
ROUTES = "v7_paths"
LINKS = "v7_card_routes"
FACETS = "v7_item_facet"
TERMS = "v7_search_term"
COLUMNS = {
    FOODS: (
        "item_id fdc_id family_key product_id name_ru category_ru description_en "
        "state_code label_status family_status family_evidence_en unresolved_terms_en "
        "family_method source_family_ru yield_family_ru ndb_code data_type "
        "publication_date release_id source_url composition_basis"
    ),
    ROUTES: (
        "route_id record_id route_type raw_fdc_id output_fdc_id retention_code "
        "mass_basis method yield_factor source_id source_url assumptions"
    ),
    LINKS: "item_id route_id record_id route_type role mass_basis",
    FACETS: "item_id axis code label_ru evidence_en",
    TERMS: "item_id term norm kind",
}
KEYS = {
    FOODS: ("item_id",),
    ROUTES: ("route_id",),
    LINKS: ("item_id", "route_id", "role"),
    FACETS: ("item_id", "axis", "code"),
    TERMS: ("item_id", "norm", "kind"),
}
FAMILY_EXCEPTIONS = {
    "ambiguous_existing": "AMBIGUOUS_FAMILY",
    "broad_source_group": "BROAD_FAMILY_GROUP",
}
ENDPOINT = {
    "input_composition": "raw_fdc_id",
    "output_composition": "output_fdc_id",
}


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _id(value: object) -> bool:
    return type(value) is int and value > 0


def _exception(table, row, reason):
    key = {}
    for field in KEYS[table]:
        value = row[field]
        key["term_kind" if field == "kind" else field] = value if _text(value) else None
    return {
        "kind": "exception",
        "scope": "SOURCE_RELATION",
        "source_object": table,
        "reason": reason,
        **key,
    }


def _rows(db, table):
    """Emit one candidate or rejection per key, independent of physical row order."""
    keys = KEYS[table]
    columns = ", ".join(COLUMNS[table].split())
    order = ", ".join(f"{key} COLLATE BINARY" for key in keys)
    rows = db.execute(f"SELECT {columns} FROM {table} ORDER BY {order}")
    for _, group in groupby(rows, key=itemgetter(*keys)):
        first, *duplicates = group
        row = dict(first)
        conflict = any(
            type(a) is not type(b) or a != b
            for other in duplicates
            for a, b in zip(first, other, strict=True)
        )
        if not all(_text(row[key]) for key in keys):
            yield None, _exception(table, row, "INVALID_SOURCE_KEY")
        elif conflict:
            yield None, _exception(table, row, "CONFLICTING_SOURCE_KEY")
        else:
            if duplicates:
                row["identical_repeats"] = len(duplicates)
            yield row, None


def _conflicting_food_ids(db):
    owners = {}
    conflicts = set()
    for item, fdc in db.execute("SELECT item_id, fdc_id FROM foodos_catalog_v7"):
        if _text(item) and _id(fdc) and owners.setdefault(fdc, item) != item:
            conflicts.add(fdc)
    return conflicts


def _valid_types(table, row):
    integers = {"fdc_id", "raw_fdc_id", "output_fdc_id"}
    for field in COLUMNS[table].split():
        value = row[field]
        if value is None:
            continue
        if field in integers:
            if not _id(value):
                return False
        elif field == "yield_factor":
            if type(value) not in (int, float):
                return False
        elif not isinstance(value, str):
            return False
    return True


def food_records(connection: sqlite3.Connection) -> Iterator[dict]:
    """Resolve source cards and their scoped exceptions for every staging reader."""
    conflicts = _conflicting_food_ids(connection)
    for food, error in _rows(connection, FOODS):
        if error:
            yield error
            continue
        if (
            not _valid_types(FOODS, food)
            or not _id(food["fdc_id"])
            or not all(
                _text(food[field])
                for field in ("release_id", "data_type", "description_en", "source_url")
            )
        ):
            yield _exception(FOODS, food, "INVALID_FOOD_SOURCE_IDENTITY")
            continue
        fdc = food["fdc_id"]
        if fdc in conflicts:
            yield {**_exception(FOODS, food, "CONFLICTING_FDC_ID"), "fdc_id": fdc}
            continue

        family_reason = FAMILY_EXCEPTIONS.get(food["family_status"])
        if family_reason:
            yield {
                **_exception(FOODS, food, family_reason),
                "scope": "EXACT_FAMILY_CLASSIFICATION",
                "family_key": food["family_key"],
                "family_status": food["family_status"],
                "fdc_id": fdc,
            }
        # The LEFT JOIN inside the supplier view resolves a nullable product_id
        # to yield_family_ru. A missing target disables only the purchasing link.
        product = food["product_id"]
        label = food["yield_family_ru"]
        if product is None and label is None:
            purchase_scope = "NO_LINK"
        elif _text(product) and _text(label):
            purchase_scope = "SUPPLIER_PRODUCT_LINK"
        else:
            purchase_scope = "UNRESOLVED_PRODUCT_LINK"
            yield _exception(FOODS, food, purchase_scope)
        yield {
            "kind": "food",
            "source_object": FOODS,
            "scope": "SUPPLIER_CARD",
            **food,
            "family_scope": "DISCOVERY_ONLY"
            if family_reason
            else "SUPPLIER_FAMILY_ASSERTION",
            "procurement_scope": purchase_scope,
            "procurement_source": "v7_classified_item.product_id -> catalog_products.product_id"
            if product is not None
            else None,
        }


def catalog_records(connection: sqlite3.Connection) -> Iterator[dict]:
    """Read separate supplier assertions. No output row grants production authority."""
    foods_by_item = {}
    items_by_fdc = {}
    for record in food_records(connection):
        if record["kind"] == "food":
            item, fdc = record["item_id"], record["fdc_id"]
            foods_by_item[item] = fdc
            items_by_fdc[fdc] = item
        yield record

    routes = {}
    expected = set()
    for route, error in _rows(connection, ROUTES):
        if error:
            yield error
            continue
        if not _valid_types(ROUTES, route) or not all(
            _text(route[field])
            for field in (
                "record_id",
                "route_type",
                "mass_basis",
                "method",
                "source_id",
                "source_url",
            )
        ):
            yield _exception(ROUTES, route, "INVALID_ROUTE")
            continue
        value = route["yield_factor"]
        factor = Decimal(str(value)) if value is not None else None
        if factor is None or not factor.is_finite() or factor <= 0:
            yield _exception(ROUTES, route, "INVALID_YIELD_FACTOR")
            continue
        if route["retention_code"] is not None and not _text(route["retention_code"]):
            yield _exception(ROUTES, route, "INVALID_RETENTION_REFERENCE")
            continue
        route["yield_factor"] = str(factor)
        routes[route["route_id"]] = route
        for role, field in ENDPOINT.items():
            fdc = route[field]
            if fdc is None:
                continue
            if fdc not in items_by_fdc:
                yield {
                    **_exception(ROUTES, route, "UNRESOLVED_ENDPOINT"),
                    "role": role,
                    "fdc_id": fdc,
                }
            else:
                expected.add((items_by_fdc[fdc], route["route_id"], role))
        yield {
            "kind": "route",
            "source_object": ROUTES,
            "scope": "SUPPLIER_REFERENCE_ESTIMATE",
            "retention_scope": "SUPPLIER_REFERENCE"
            if route["retention_code"]
            else "NO_REFERENCE",
            **route,
        }

    for link, error in _rows(connection, LINKS):
        identity = tuple((error or link)[field] for field in KEYS[LINKS])
        expected.discard(identity)
        if error:
            yield error
            continue
        item, route_id, role = identity
        route = routes.get(route_id)
        if item not in foods_by_item or route is None:
            reason = "UNRESOLVED_CARD_ROUTE"
        elif role not in ENDPOINT or route[ENDPOINT[role]] != foods_by_item[item]:
            reason = "CARD_ROUTE_DIRECTION_MISMATCH"
        elif any(
            link[k] != route[k] for k in ("record_id", "route_type", "mass_basis")
        ):
            reason = "CARD_ROUTE_SOURCE_MISMATCH"
        else:
            yield {
                "kind": "card_route",
                "source_object": LINKS,
                "scope": "SUPPLIER_ROUTE_LINK",
                **link,
            }
            continue
        yield _exception(LINKS, link, reason)
    for identity in sorted(expected):
        yield _exception(LINKS, dict(zip(KEYS[LINKS], identity)), "MISSING_CARD_ROUTE")

    for table, kind in ((FACETS, "facet"), (TERMS, "search_term")):
        for record, error in _rows(connection, table):
            if error:
                yield error
                continue
            if record["item_id"] not in foods_by_item:
                yield _exception(table, record, "UNRESOLVED_ITEM")
                continue
            if not all(_text(record[field]) for field in COLUMNS[table].split()):
                yield _exception(table, record, "INVALID_SEARCH_METADATA")
                continue
            if table == TERMS:
                record["term_kind"] = record.pop("kind")
            yield {
                "kind": kind,
                "source_object": table,
                "scope": "SUPPLIER_DISCOVERY",
                **record,
            }
