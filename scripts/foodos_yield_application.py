"""Release 2 application of separately pinned study and assignment extracts."""

import json
import unicodedata
from decimal import Decimal, InvalidOperation
from uuid import UUID

from app.domain import usda_cooking_yields_release2 as release
from app.domain.food_composition import decimal_value
from app.domain.usda_cooking_yields_release2 import METHODOLOGY, PDF_PAGE_COUNTS
from app.domain.usda_cooking_yields_release2 import (
    METHODOLOGY_SHA256 as METHODOLOGY_SHA256,
)

from scripts.import_foodos_v7 import FOODOS_V7


def _text(value):
    return (
        isinstance(value, str)
        and bool(value)
        and value == " ".join(value.split())
        and value == unicodedata.normalize("NFC", value)
        and not any(unicodedata.category(c).startswith("C") for c in value)
        and value.casefold() not in {"unknown", "n/a", "unspecified", "null"}
    )


def _season_ok(study, assignment):
    scope = study.get("season_scope")
    if scope != assignment.get("season_scope"):
        return False
    if scope == "EXACT_SOURCE_PERIOD":
        return (
            _text(study.get("season_reference"))
            and assignment.get("season_reference") == study["season_reference"]
        )
    if scope == "ALL_SEASONS":
        return (
            all(
                "season_reference" in fact
                and fact["season_reference"] is None
                and _text(fact.get("season_evidence_reference"))
                for fact in (study, assignment)
            )
            and study["season_evidence_reference"]
            != assignment["season_evidence_reference"]
        )
    return False


def _extract(directory, pin, field):
    if pin is None:
        return {}, None
    filename, size, digest = pin
    with (directory / filename).open("rb") as stream:
        raw = stream.read(size + 1)
    return release.extract_rows(raw, pin, field)


def load_applications(directory):
    edition = release.current_extracts()
    studies, study_sha = _extract(directory, edition.study, "csv_row")
    assignments, assignment_sha = _extract(directory, edition.assignment, "route_id")
    if study_sha and study_sha == assignment_sha:
        raise ValueError("Для назначения требуется независимое закреплённое основание.")
    # A versioned assignment names exactly one operation across routes. Keep
    # a conflicting version local while allowing other uses of the same cut.
    by_reference = {}
    references_by_route = {}
    for route_id, entries in assignments.items():
        references_by_route[route_id] = set()
        for entry in entries:
            value = entry.get("application_reference")
            ref = value if _text(value) else ""
            references_by_route[route_id].add(ref)
            unique = by_reference.setdefault(ref, {})
            unique[json.dumps(entry, sort_keys=True)] = entry
    groups = {
        rid: {ref: tuple(by_reference[ref].values()) for ref in sorted(refs)}
        for rid, refs in references_by_route.items()
    }
    return studies, groups, study_sha, assignment_sha


def qualify(route, row, raw, cooked, evidence, primary_pins, reference):
    studies, applications, study_sha, application_sha = evidence
    selected_studies = studies.get(row["csv_row"], ())
    assignments = applications.get(route["route_id"], {}).get(reference, ())
    reasons = []
    if len(selected_studies) != 1:
        reasons.append("STUDY_PROTOCOL_LINK_UNPROVEN")
    if len(assignments) != 1:
        reasons.append(
            "AMBIGUOUS_APPLICATION_VERSION"
            if len(assignments) > 1
            else "APPLICATION_PROTOCOL_UNPROVEN"
        )
    if reasons:
        return reasons, None
    study, assignment = selected_studies[0], assignments[0]
    primary = {
        k: row[k]
        for k in (
            "csv_row",
            "xlsx_row",
            "ndb",
            "description",
            "method",
            "samples",
            "percent",
            "year",
        )
    }
    context = study.get("conditions")
    last_page = PDF_PAGE_COUNTS.get(primary_pins.get(METHODOLOGY), 0)
    if (
        study.get("primary") != primary
        or study.get("source_sha256") != primary_pins
        or not _text(study.get("study_id"))
        or type(study.get("methodology_page")) is not int
        or not 1 <= study["methodology_page"] <= last_page
        or not isinstance(context, dict)
        or set(context) != release.PROCESS_CONDITIONS
        or any(not _text(v) for v in context.values())
        or context["Wcr_basis"] != "RAW_EDIBLE_AFTER_TRIM"
        or context["Wch_basis"] != "HOT_EDIBLE_SEPARATED"
    ):
        return ["STUDY_PROTOCOL_LINK_UNPROVEN"], None
    # Historical #366 extracts only asserted the FDC pair. Preserve their
    # source-level behavior; new FI assertions must match both actual FoodOS
    # card-route roles, already verified by the operator on this same route.
    if (
        "raw_fi" in assignment or "hot_fi" in assignment
    ) and not release.assignment_matches_route(
        assignment,
        route["route_id"],
        raw["card"]["item_id"],
        raw["card"]["fdc_id"],
        cooked["card"]["item_id"],
        cooked["card"]["fdc_id"],
    ):
        return ["APPLICATION_ENDPOINT_ROLE_CONFLICT"], None
    identity = {
        "study_id": study["study_id"],
        "csv_row": row["csv_row"],
        "raw_fdc_id": raw["card"]["fdc_id"],
        "hot_fdc_id": cooked["card"]["fdc_id"],
        "raw_edition": raw["edition"],
        "hot_edition": cooked["edition"],
        "raw_release_sha256": raw["release_sha256"],
        "hot_release_sha256": cooked["release_sha256"],
        "description": row["description"],
        "method": row["method"],
    }
    if (
        any(assignment.get(k) != v for k, v in identity.items())
        or assignment.get("conditions") != context
        or not _text(assignment.get("input_mass_reference"))
        or not _text(assignment.get("input_mass_g"))
        or not _text(assignment.get("application_reference"))
    ):
        return ["APPLICATION_PROTOCOL_UNPROVEN"], None
    if not _season_ok(study, assignment):
        return ["SEASON_APPLICABILITY_UNPROVEN"], None
    try:
        decimal_value(Decimal(assignment["input_mass_g"]))
    except (ValueError, InvalidOperation):
        return ["APPLICATION_MASS_UNPROVEN"], None
    try:
        for name in ("food_id", "atomic_id", "profile_id"):
            if (
                not _text(assignment.get(name))
                or str(UUID(assignment[name])) != assignment[name]
            ):
                return ["APPLICATION_SUBJECT_UNPROVEN"], None
    except (KeyError, AttributeError, ValueError, TypeError):
        return ["APPLICATION_SUBJECT_UNPROVEN"], None
    return [], {
        "raw_fi": raw["card"]["item_id"],
        "hot_fi": cooked["card"]["item_id"],
        "raw_ndb": raw["ndb"],
        "hot_ndb": cooked["ndb"],
        "foodos_zip_sha256": FOODOS_V7.zip_sha256,
        "foodos_sqlite_sha256": FOODOS_V7.sqlite_sha256,
        "study": study,
        "assignment": assignment,
        "study_sha256": study_sha,
        "assignment_sha256": application_sha,
    }
