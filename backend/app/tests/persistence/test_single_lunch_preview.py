"""One real SQLite read path against synthetic authority and disposable writers."""

import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import UTC, datetime, time
from decimal import Decimal
from threading import Event, Lock, current_thread
from uuid import UUID, uuid4

import pytest
from app.domain.composite_lunch_selection import LunchPortionChoice
from app.domain.initial_admission_projection import member_snapshot_digest
from app.domain.initial_admission_receipt import HistoricalMaterial
from app.domain.meal_patterns import MealRole
from app.domain.nutrition_targets import calculate_member_reference_target
from app.persistence.sqlalchemy_core.composite_lunch_read import (
    create_single_lunch_preview_service,
)
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.initial_week import (
    create_initial_week_shopping_service,
)
from app.persistence.sqlalchemy_core.meal_plan_repositories import (
    SqlAlchemyMealPlanRepository,
)
from app.persistence.sqlalchemy_core.reference_methodology_composition import (
    create_reference_methodology_service,
)
from app.services import initial_week_recipe_facts
from app.services.culinary_lunch import PITTA_LUNCH, culinary_decision
from app.services.initial_week_pool import slot_pool_projection
from app.services.initial_week_qualification import CurrentDecision, InitialWeekSlot
from app.services.meal_plans import pin_member_reference
from app.services.reference_methodology import BASELINE_NUTRITION_CONFIG_VERSION
from app.services.single_lunch_preview import LunchPreviewUnavailable, PreviewFailure
from app.tests import initial_week_qualification as technical
from app.tests.persistence.test_initial_week_culinary import (
    CulinaryEpoch,
    CulinarySource,
    _publish,
)
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _fresh_db,
    _generate,
)
from app.tests.persistence.test_initial_week_generation import seed as seed  # noqa: PLC0414
from app.tests.test_initial_admission_receipt_migration import _data_rows
from sqlalchemy import event as sql_event

from scripts.audit_dc4_corpus_readiness_rerun import (
    _accept_custom_pattern,
    _add_member,
    _services,
)


class PreviewEpoch:
    """Synthetic authority, built only from the preissued test documents."""

    def __init__(self, base, exclusions, selected_courses=None):
        self.base = base
        source_policy = base.documents["policy"]
        policy_scope = source_policy["scope"]
        day = WEEK.isoformat()
        published_slot = policy_scope["slots"][day]
        pool = next(
            row
            for row in base.documents["candidates"]["initial_slot_pools_v1"]
            if row["day"] == day and row["position"] == 1
        )
        self.candidate_material = HistoricalMaterial(
            "test-preview-candidates",
            base.policy.revision,
            json.dumps({"slot_pool": pool, "eligible_pool": pool}).encode(),
        )
        self.candidates = self.candidate_material.pin()
        subjects = policy_scope["subjects"]
        scope = {
            "household": policy_scope["household"],
            "week": policy_scope["week"],
            "day": day,
            "position": published_slot["position"],
            "occurrence": 1,
            "role": published_slot["role"],
            "class": [PITTA_LUNCH.code, 1],
            "planner_version": source_policy["planner_version"],
            "members": {
                member: {
                    "selection": subjects[member]["selection"],
                    "method": subjects[member]["method"],
                    "profile": subjects[member]["profile_digest"],
                    "target_kcal": self._decimal(subjects[member]["meal_kcal"]),
                    "excluded": sorted(map(str, exclusions.get(member, ()))),
                }
                for member in published_slot["members"]
            },
        }
        self.policy_material = HistoricalMaterial(
            "test-preview-policy",
            base.policy.revision,
            json.dumps(scope).encode(),
        )
        self.policy = self.policy_material.pin()
        recipes = base.documents["candidates"]["recipes"]
        portions = []
        batch = []
        for position, code in enumerate(
            selected_courses or published_slot["courses"],
            1,
        ):
            recipe = recipes[code]
            version = recipe["version"]
            factor_sum = Decimal(0)
            for member, factors in sorted(published_slot["members"].items()):
                factor = factors[version]
                factor_sum += Decimal(factor)
                portions.append(
                    {
                        "member_id": member,
                        "component_position": position,
                        "course": recipe["course"],
                        "recipe_version_id": version,
                        "factor": self._decimal(factor),
                        "edible_mass_g": self._decimal(recipe["synthetic_mass_g"]),
                    }
                )
            batch.append([version, self._decimal(factor_sum)])
        self.preissued_grants = []
        manifest = {
            "context": {
                "scope": scope,
                "policy": asdict(self.policy),
                "candidates": asdict(self.candidates),
                "portions": portions,
                "batch": batch,
            },
            "bindings": [],
        }
        for i in range(len(portions)):
            for axis in sorted((*technical.AXES, "STRUCTURE")):
                if axis == "ROLE_COMPATIBILITY":
                    evidence = base.material("culinary")
                    decision = culinary_decision(evidence)
                else:
                    evidence = base.material("evidence")
                    decision = base.material(axis)
                grant = CurrentDecision(axis, decision.pin(), evidence.pin())
                self.preissued_grants.append((i, grant, decision, evidence))
                manifest["bindings"].append(
                    {
                        "index": i,
                        "axis": axis,
                        "decision": asdict(grant.decision),
                        "evidence": asdict(grant.evidence),
                    }
                )
        self.assignment_material = HistoricalMaterial(
            "test-preview-assignments",
            base.policy.revision,
            json.dumps(manifest).encode(),
        )
        self.assignments = self.assignment_material.pin()

    @staticmethod
    def _decimal(value):
        return format(Decimal(value).normalize(), "f")

    def preview_materials(self, slot):
        assert (slot.day, slot.position) == (WEEK, 1)
        return self.policy_material, self.candidate_material

    def options_for_slot(self, slot):
        return self.base.options_for_slot(slot)

    def current_culinary_evidence(self, slot, option):
        return self.base.current_culinary_evidence(slot, option)

    def current_culinary_attestation(self, slot, pin):
        return self.base.current_culinary_attestation(slot, pin)

    def preview_decisions(self, _context):
        return self.assignment_material, tuple(self.preissued_grants)


class Source(CulinarySource):
    def __init__(self, path):
        super().__init__(path)
        self.lock = Lock()
        self.before_try = None
        self.attempts = 0
        self.exclusions = {}
        self.fail_release = False
        self.selected_courses = None

    @contextmanager
    def hold_current(self, household, week):
        with self.lock, super().hold_current(household, week) as epoch:
            yield epoch

    @contextmanager
    def try_hold_current(self, household, week):
        if self.before_try is not None:
            self.before_try()
        self.attempts += 1
        if not self.lock.acquire(blocking=False):
            yield None
            return
        try:
            with super().hold_current(household, week) as epoch:
                assert isinstance(epoch, CulinaryEpoch)
                yield PreviewEpoch(epoch, self.exclusions, self.selected_courses)
                if self.fail_release:
                    raise OSError("failure releasing provider lease")
        finally:
            self.lock.release()


@pytest.fixture
def scenario(seed, tmp_path, monkeypatch):
    monkeypatch.setattr(technical, "_rule", lambda composed: PITTA_LUNCH)
    _publish(tmp_path, seed.archive, "1")
    path = tmp_path / "preview.sqlite"
    with _fresh_db(path, seed) as engine:
        homes = create_household_service(engine)
        homes.replace_member_excluded_food_ids(
            seed.household,
            seed.members[0],
            expected=frozenset({seed.beef}),
            selected=frozenset(),
        )
        yield engine, Source(tmp_path), path


def test_preview_is_repeatable_and_never_issues_write(seed, scenario):
    engine, source, path = scenario
    before = _data_rows(path)
    sql = []

    def statements(_conn, _cursor, statement, *_):
        sql.append(statement.lstrip())

    sql_event.listen(engine, "before_cursor_execute", statements)
    try:
        missing = create_single_lunch_preview_service(engine)
        with pytest.raises(LunchPreviewUnavailable) as unavailable:
            missing.preview_lunch(seed.household, WEEK, 1)
        assert unavailable.value.reason is PreviewFailure.NO_SOURCE
        preview = create_single_lunch_preview_service(engine, source)
        one = preview.preview_lunch(seed.household, WEEK, 1)
        engine.dispose()
        assert one == preview.preview_lunch(seed.household, WEEK, 1)
    finally:
        sql_event.remove(engine, "before_cursor_execute", statements)
    assert len(one.portions) == 4
    assert {p.course for p in one.portions} == {"MAIN", "SIDE"}
    assert len({n.target_kcal for n in one.nutrition}) == 2
    assert all(any(a.amount is None for a, _ in n.amounts) for n in one.nutrition)
    assert any(s.startswith("SELECT") for s in sql)
    assert all(
        s.startswith("SELECT") or s == 'PRAGMA main.table_xinfo("food_recipe_versions")'
        for s in sql
    ), [s for s in sql if not s.startswith("SELECT")]
    assert _data_rows(path) == before


@pytest.mark.parametrize("writer", ["week", "shopping"])
def test_preview_releases_snapshot_before_the_real_writer_commits(
    seed, scenario, writer
):
    engine, source, path = scenario
    with engine.connect() as conn:
        assert (
            conn.exec_driver_sql("PRAGMA journal_mode").scalar_one().lower() == "delete"
        )

    if writer == "shopping":
        saved = _generate(engine, source, seed)
        shopping = create_initial_week_shopping_service(
            engine,
            source,
            clock=lambda: datetime.combine(WEEK, time(9), tzinfo=UTC),
        )
        write = lambda: shopping.generate_diagnostic(seed.household, saved.plan.id)
    else:
        write = lambda: _generate(engine, source, seed)

    reading, committing, release_writer = Event(), Event(), Event()

    def before_try():
        reading.set()
        assert committing.wait(timeout=10)

    def before_commit(_connection):
        if current_thread().name.startswith("preview-writer"):
            committing.set()
            assert release_writer.wait(timeout=10)

    def before_statement(conn, _cursor, statement, *_):
        if statement == "COMMIT":
            before_commit(conn)

    source.before_try = before_try
    event_name, hook = (
        ("before_cursor_execute", before_statement)
        if writer == "shopping"
        else ("commit", before_commit)
    )
    sql_event.listen(engine, event_name, hook)
    try:
        with (
            ThreadPoolExecutor(1, thread_name_prefix="preview-reader") as reader,
            ThreadPoolExecutor(1, thread_name_prefix="preview-writer") as worker,
        ):
            preview = create_single_lunch_preview_service(engine, source)
            read = reader.submit(preview.preview_lunch, seed.household, WEEK, 1)
            assert reading.wait(timeout=10)
            written = worker.submit(write)
            try:
                try:
                    with pytest.raises(LunchPreviewUnavailable) as unavailable:
                        read.result(timeout=12)
                except (AssertionError, TimeoutError):
                    if written.done():
                        written.result()
                    raise
                assert unavailable.value.reason is PreviewFailure.BUSY
                assert (unavailable.value.day, unavailable.value.position) == (WEEK, 1)
                assert source.attempts == 1
            finally:
                release_writer.set()
            result = written.result(timeout=10)
            assert result is not None
    finally:
        sql_event.remove(engine, event_name, hook)
    assert engine.pool.checkedout() == 0
    before = _data_rows(path)
    assert write() == result
    assert _data_rows(path) == before
    source.before_try = None
    assert len(preview.preview_lunch(seed.household, WEEK, 1).portions) == 4
    assert _data_rows(path) == before


@pytest.mark.parametrize(
    ("defect", "stage", "reason"),
    [
        ("foreign-pool", "options", PreviewFailure.EDITION),
        ("missing-assignment", "assignments", PreviewFailure.EVIDENCE),
        ("wrong-assignment-scope", "assignments", PreviewFailure.EVIDENCE),
    ],
)
def test_incomplete_or_stale_source_never_returns_a_partial_lunch(
    seed, scenario, monkeypatch, defect, stage, reason
):
    engine, source, path = scenario
    before = _data_rows(path)
    if defect == "foreign-pool":
        monkeypatch.setattr(PreviewEpoch, "options_for_slot", lambda *_: ())
    elif defect == "missing-assignment":
        original = PreviewEpoch.preview_decisions

        def missing(self, ctx):
            material, rows = original(self, ctx)
            return material, rows[:-1]

        monkeypatch.setattr(PreviewEpoch, "preview_decisions", missing)
    else:
        original = PreviewEpoch.__init__

        def wrong_scope(self, base, exclusions, selected_courses):
            original(self, base, exclusions, selected_courses)
            body = json.loads(self.assignment_material.content)
            body["context"]["portions"][0]["edible_mass_g"] = "999"
            wrong = HistoricalMaterial(
                self.assignment_material.id,
                self.assignment_material.revision,
                json.dumps(body).encode(),
            )
            self.assignment_material = wrong
            self.assignments = wrong.pin()

        monkeypatch.setattr(PreviewEpoch, "__init__", wrong_scope)
    preview = create_single_lunch_preview_service(engine, source)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        preview.preview_lunch(seed.household, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (reason, stage)
    assert (failed.value.day, failed.value.position) == (WEEK, 1)
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


def test_local_exclusion_overrides_source_and_invalid_position_does_not_query(
    seed, scenario
):
    engine, source, path = scenario
    service = create_single_lunch_preview_service(engine, source)
    with pytest.raises(LunchPreviewUnavailable) as invalid:
        service.preview_lunch(seed.household, WEEK, True)
    assert invalid.value.reason is PreviewFailure.INVALID
    assert source.attempts == 0
    source.exclusions = {str(seed.members[0]): frozenset({seed.beef})}
    before = _data_rows(path)
    with pytest.raises(LunchPreviewUnavailable) as excluded:
        service.preview_lunch(
            seed.household, WEEK, 1, {seed.members[0]: frozenset({seed.beef})}
        )
    assert excluded.value.reason is PreviewFailure.INFEASIBLE
    assert _data_rows(path) == before


def test_later_lunch_uses_its_own_occurrence_and_attendees(seed, scenario, monkeypatch):
    engine, source, path = scenario
    _, plans, *_ = _services(engine)
    _accept_custom_pattern(
        plans,
        seed.household,
        seed.members[0],
        (MealRole.LUNCH, MealRole.SNACK, MealRole.LUNCH),
    )
    _accept_custom_pattern(plans, seed.household, seed.members[1], (MealRole.LUNCH,))
    requests = []

    def unavailable(self, slot):
        requests.append((slot.day, slot.position, slot.occurrence, slot.member_ids))
        raise OSError("private provider details")

    monkeypatch.setattr(PreviewEpoch, "preview_materials", unavailable)
    service = create_single_lunch_preview_service(engine, source)
    before = _data_rows(path)
    with pytest.raises(LunchPreviewUnavailable) as snack:
        service.preview_lunch(seed.household, WEEK, 2)
    assert snack.value.reason is PreviewFailure.UNSUPPORTED
    assert not requests
    with pytest.raises(LunchPreviewUnavailable) as wrong_attendee:
        service.preview_lunch(
            seed.household, WEEK, 3, {seed.members[1]: frozenset({seed.beef})}
        )
    assert wrong_attendee.value.reason is PreviewFailure.INVALID
    assert not requests
    with pytest.raises(LunchPreviewUnavailable) as provider_error:
        service.preview_lunch(seed.household, WEEK, 3)
    assert provider_error.value.stage == "options"
    assert (provider_error.value.day, provider_error.value.position) == (WEEK, 3)
    assert "private provider details" not in str(provider_error.value)
    assert requests == [(WEEK, 3, 2, (seed.members[0],))]
    assert _data_rows(path) == before


def test_scope_and_cleanup_are_independent_of_valid_source_digests(seed, scenario):
    engine, source, path = scenario
    before = _data_rows(path)
    preview = create_single_lunch_preview_service(engine, source)
    with pytest.raises(LunchPreviewUnavailable) as scope_mismatch:
        preview.preview_lunch(
            seed.household, WEEK, 1, {seed.members[0]: frozenset({seed.beef})}
        )
    assert scope_mismatch.value.reason is PreviewFailure.EDITION
    assert scope_mismatch.value.stage == "options"
    source.fail_release = True
    with pytest.raises(LunchPreviewUnavailable) as failed:
        preview.preview_lunch(seed.household, WEEK, 1)
    assert failed.value.reason is PreviewFailure.EVIDENCE
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


def _add_test_alternative(scenario, monkeypatch, *, alternate_kcal):
    """Preissue an explicitly synthetic third version for small-pool tests."""
    _, source, _ = scenario
    source_path = source.path / "edition-1.json"
    documents = json.loads(source_path.read_bytes())
    recipes = documents["candidates"]["recipes"]
    original = recipes[technical.GOULASH]
    original_id = UUID(original["version"])
    alternate_code = "TEST_ONLY_THIRD_RECIPE"
    alternate_id = uuid4()
    nutrition_values = [
        [code, str(alternate_kcal) if code == "ENERGY_KCAL" else value]
        for code, value in original["nutrients"]
    ]
    recipes[alternate_code] = {
        **original,
        "version": str(alternate_id),
        "source_pin": "e" * 64,
        "nutrition_pin": "f" * 64,
        "foods": recipes[technical.CHICKEN]["foods"],
        "kcal": str(alternate_kcal),
        "nutrients": nutrition_values,
    }
    slot = documents["policy"]["scope"]["slots"][WEEK.isoformat()]
    slot["courses"].append(alternate_code)
    for factors in slot["members"].values():
        factors[str(alternate_id)] = "1"

    fact_name = "test-fact-" + str(alternate_id)
    fact = {
        "recipe_source": "e" * 64,
        "course": "SIDE",
        "form": "FRESH_LETTUCE_TOMATO_CUCUMBER_RED_PEPPER_SALAD",
    }
    body = [PITTA_LUNCH.code, 1, str(alternate_id), fact.copy()]
    material = HistoricalMaterial(
        fact_name,
        "1",
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode(),
    )
    documents["facts"][fact_name] = body
    fact["basis"] = asdict(material.pin())
    documents["culinary"]["versions"][str(alternate_id)] = fact
    epoch = CulinaryEpoch(documents, "1")
    ref = culinary_decision(epoch.material("culinary")).pin().reference()
    documents["candidates"]["initial_slot_pools_v1"] = technical._publish_slot_pools(
        documents["policy"]["scope"], recipes, ref
    )
    source_path.write_text(json.dumps(documents))

    current_read = initial_week_recipe_facts._read_facts
    reads = []

    def fixture_projection(plans, catalogue, nutrition, version_id):
        reads.append(version_id)
        if version_id != alternate_id:
            return current_read(plans, catalogue, nutrition, version_id)
        facts = current_read(plans, catalogue, nutrition, original_id)
        return replace(
            facts,
            source_pin="e" * 64,
            nutrition_pin="f" * 64,
            known_foods=frozenset(UUID(f) for f in recipes[alternate_code]["foods"]),
            locally_complete=True,
            kcal=alternate_kcal,
            nutrients=tuple(
                replace(amount, amount=alternate_kcal)
                if amount.code == "ENERGY_KCAL"
                else amount
                for amount in facts.nutrients
            ),
        )

    monkeypatch.setattr(initial_week_recipe_facts, "_read_facts", fixture_projection)
    # The third version is explicitly synthetic at BOTH local catalogue seams.
    # All real version lookups still use SQLite, including the final guard.
    read_assignments = SqlAlchemyMealPlanRepository.get_diagnostic_recipe_facts
    chicken_id = UUID(recipes[technical.CHICKEN]["version"])

    def fixture_assignment_facts(repo, version_ids):
        real_ids = version_ids - {alternate_id}
        if alternate_id not in version_ids:
            return read_assignments(repo, real_ids)
        facts = read_assignments(repo, real_ids | {chicken_id})
        synthetic = replace(facts[chicken_id], source_document_sha256="e" * 64)
        return {
            **{v: facts[v] for v in real_ids},
            alternate_id: synthetic,
        }

    monkeypatch.setattr(
        SqlAlchemyMealPlanRepository,
        "get_diagnostic_recipe_facts",
        fixture_assignment_facts,
    )
    return alternate_code, alternate_id, original_id, reads


def test_one_saved_exclusion_selects_the_same_alternative_side_for_both(
    seed, scenario, monkeypatch
):
    engine, source, path = scenario
    alternate_code, alternate_id, original_id, reads = _add_test_alternative(
        scenario, monkeypatch, alternate_kcal=Decimal(50000)
    )
    service = create_single_lunch_preview_service(engine, source)
    source.selected_courses = [technical.CHICKEN, technical.GOULASH]
    before = _data_rows(path)
    picked = service.preview_lunch(seed.household, WEEK, 1)
    assert {
        row.recipe_version_id for row in picked.portions if row.course == "SIDE"
    } == {original_id}
    assert alternate_id in reads
    assert _data_rows(path) == before

    homes = create_household_service(engine)
    homes.replace_member_excluded_food_ids(
        seed.household,
        seed.members[0],
        expected=frozenset(),
        selected=frozenset({seed.beef}),
    )
    source.exclusions = {str(seed.members[0]): frozenset({seed.beef})}
    source.selected_courses = [technical.CHICKEN, alternate_code]
    before = _data_rows(path)
    result = service.preview_lunch(seed.household, WEEK, 1)
    sides = [p for p in result.portions if p.course == "SIDE"]
    assert {p.recipe_version_id for p in sides} == {alternate_id}
    assert {p.member_id for p in sides} == set(seed.members)
    assert _data_rows(path) == before


def test_changed_energy_input_rejects_stale_preview_policy(seed, scenario):
    engine, source, path = scenario
    service = create_single_lunch_preview_service(engine, source)
    first = service.preview_lunch(seed.household, WEEK, 1)
    homes = create_household_service(engine)
    homes.update_household_member(
        seed.household, seed.members[0], {"weight_kg": Decimal("80")}
    )
    before = _data_rows(path)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        service.preview_lunch(seed.household, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (
        PreviewFailure.EDITION,
        "options",
    )
    assert (failed.value.day, failed.value.position) == (WEEK, 1)
    assert len(first.portions) == 4
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


def test_revoked_culinary_fact_cannot_reuse_successful_preview(seed, scenario):
    engine, source, path = scenario
    service = create_single_lunch_preview_service(engine, source)
    first = service.preview_lunch(seed.household, WEEK, 1)
    before = _data_rows(path)
    source.revoked_fact = "test-fact-" + seed.versions[technical.GOULASH]
    with pytest.raises(LunchPreviewUnavailable) as failed:
        service.preview_lunch(seed.household, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (
        PreviewFailure.EDITION,
        "options",
    )
    assert (failed.value.day, failed.value.position) == (WEEK, 1)
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before
    source.revoked_fact = None
    assert service.preview_lunch(seed.household, WEEK, 1) == first
    assert _data_rows(path) == before


def test_incomplete_required_composition_is_not_infeasibility(seed, scenario):
    engine, source, path = scenario
    service = create_single_lunch_preview_service(engine, source)
    assert len(service.preview_lunch(seed.household, WEEK, 1).portions) == 4
    source_path = source.path / "edition-1.json"
    documents = json.loads(source_path.read_bytes())
    recipes = documents["candidates"]["recipes"]
    recipes[technical.GOULASH]["synthetic_composition_complete"] = False
    epoch = CulinaryEpoch(documents, "1")
    ref = culinary_decision(epoch.material("culinary")).pin().reference()
    documents["candidates"]["initial_slot_pools_v1"] = technical._publish_slot_pools(
        documents["policy"]["scope"], recipes, ref
    )
    source_path.write_text(json.dumps(documents))
    before = _data_rows(path)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        service.preview_lunch(seed.household, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (
        PreviewFailure.EVIDENCE,
        "selection",
    )
    assert (failed.value.day, failed.value.position) == (WEEK, 1)
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


def test_foreign_household_cannot_use_another_households_preview_source(seed, scenario):
    engine, source, path = scenario
    service = create_single_lunch_preview_service(engine, source)
    first = service.preview_lunch(seed.household, WEEK, 1)
    _, plans, homes, *_ = _services(engine)
    foreign = homes.create_household(
        name="Другая техническая семья",
        timezone_name="Europe/Moscow",
        city="Москва",
    )
    member = _add_member(homes, foreign.id, 1)
    _accept_custom_pattern(plans, foreign.id, member.id, (MealRole.LUNCH,))
    create_reference_methodology_service(engine).accept_member_selection(
        household_id=foreign.id,
        member_id=member.id,
        acceptance_request_id=uuid4(),
        expected_current_selection_id=None,
        nutrition_config_version=BASELINE_NUTRITION_CONFIG_VERSION,
        group_reference_methodology_version=None,
    )
    before = _data_rows(path)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        service.preview_lunch(foreign.id, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (
        PreviewFailure.EVIDENCE,
        "source",
    )
    assert (failed.value.day, failed.value.position) == (WEEK, 1)
    with pytest.raises(LunchPreviewUnavailable) as foreign_member:
        service.preview_lunch(
            seed.household, WEEK, 1, {member.id: frozenset({seed.beef})}
        )
    assert foreign_member.value.reason is PreviewFailure.INVALID
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert service.preview_lunch(seed.household, WEEK, 1) == first
    assert _data_rows(path) == before


def test_preview_preserves_local_nested_exclusion_guard(seed, scenario):
    engine, source, path = scenario
    potato = create_food_catalogue_service(engine).get_by_code("POTATO").id
    with source.hold_current(seed.household, WEEK) as epoch:
        candidate = epoch.recipes[technical.GOULASH]
        assert candidate["synthetic_composition_complete"]
        assert not candidate["catalogue_membership_complete"]
        assert str(potato) not in candidate["foods"]
    source.exclusions = {str(seed.members[1]): frozenset({potato})}
    before = _data_rows(path)
    preview = create_single_lunch_preview_service(engine, source)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        preview.preview_lunch(
            seed.household, WEEK, 1, {seed.members[1]: frozenset({potato})}
        )
    assert (failed.value.reason, failed.value.stage) == (
        PreviewFailure.EVIDENCE,
        "assignments",
    )
    assert (failed.value.day, failed.value.position) == (WEEK, 1)
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


@pytest.mark.parametrize(
    "defect", ["cmp-all-axes", "shared-decision", "other-evidence"]
)
def test_preview_rejects_rehashed_conflicting_decision_bindings(
    seed, scenario, monkeypatch, defect
):
    engine, source, path = scenario
    original = PreviewEpoch.__init__

    def adversarial(self, base, exclusions, selected_courses):
        original(self, base, exclusions, selected_courses)
        manifest = json.loads(self.assignment_material.content)
        grants = self.preissued_grants
        cmp_row = next(row for row in grants if row[1].axis == "ROLE_COMPATIBILITY")
        composition = next(row for row in grants if row[1].axis == "COMPOSITION")
        updated = []
        for index, grant, decision, evidence in grants:
            if defect == "cmp-all-axes":
                decision, evidence = cmp_row[2:]
            elif defect == "shared-decision" and grant.axis == "PORTION":
                decision, evidence = composition[2:]
            elif defect == "other-evidence" and (
                index == 1 and grant.axis == "COMPOSITION"
            ):
                evidence = HistoricalMaterial(
                    "test-other-evidence", evidence.revision, b"other evidence"
                )
            updated.append(
                (
                    index,
                    CurrentDecision(grant.axis, decision.pin(), evidence.pin()),
                    decision,
                    evidence,
                )
            )
        self.preissued_grants = updated
        manifest["bindings"] = [
            {
                "index": index,
                "axis": grant.axis,
                "decision": asdict(grant.decision),
                "evidence": asdict(grant.evidence),
            }
            for index, grant, _, _ in updated
        ]
        self.assignment_material = HistoricalMaterial(
            self.assignment_material.id,
            self.assignment_material.revision,
            json.dumps(manifest).encode(),
        )
        self.assignments = self.assignment_material.pin()

    monkeypatch.setattr(PreviewEpoch, "__init__", adversarial)
    before = _data_rows(path)
    preview = create_single_lunch_preview_service(engine, source)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        preview.preview_lunch(seed.household, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (
        PreviewFailure.EVIDENCE,
        "assignments",
    )
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


def test_preview_rejects_conflicting_masses_across_admitted_pins(
    seed, scenario, monkeypatch
):
    engine, source, path = scenario
    original = PreviewEpoch.__init__
    original_options = PreviewEpoch.options_for_slot
    original_evidence = PreviewEpoch.current_culinary_evidence
    member, version = seed.members[0], UUID(seed.versions[technical.CHICKEN])

    def adversarial(self, base, exclusions, selected_courses):
        original(self, base, exclusions, selected_courses)
        culinary = base.material("culinary")
        self.other_culinary = HistoricalMaterial(culinary.id, "2", culinary.content)
        self.other_pin = culinary_decision(self.other_culinary).pin().reference()
        document = json.loads(self.candidate_material.content)
        other = deepcopy(document["slot_pool"]["options"][0])
        other["qualification_pin"] = self.other_pin
        by_member = other["joint_portions"]["choices_by_member"]
        choices = by_member[str(member)][str(version)]
        choices[0]["edible_mass_g"] = "80"
        for key in ("slot_pool", "eligible_pool"):
            document[key]["options"].append(deepcopy(other))
        self.candidate_material = HistoricalMaterial(
            self.candidate_material.id,
            self.candidate_material.revision,
            json.dumps(document).encode(),
        )
        self.candidates = self.candidate_material.pin()

    def options(self, slot):
        (first,) = original_options(self, slot)
        joint = first.joint_portions
        offers = {m: dict(row) for m, row in joint.choices_by_member.items()}
        (choice,) = offers[member][version]
        offers[member][version] = (replace(choice, edible_mass_g=Decimal("80")),)
        second = replace(
            first,
            qualification_pin=self.other_pin,
            joint_portions=replace(joint, choices_by_member=offers),
        )
        return first, second

    def evidence(self, slot, option):
        if option.qualification_pin == self.other_pin:
            return self.other_culinary
        return original_evidence(self, slot, option)

    def unexpected_rank(*_args, **_kwargs):
        pytest.fail("Conflicting admitted masses reached ranking")

    monkeypatch.setattr(PreviewEpoch, "__init__", adversarial)
    monkeypatch.setattr(PreviewEpoch, "options_for_slot", options)
    monkeypatch.setattr(PreviewEpoch, "current_culinary_evidence", evidence)
    monkeypatch.setattr("app.services.single_lunch_preview._rank", unexpected_rank)
    before = _data_rows(path)
    preview = create_single_lunch_preview_service(engine, source)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        preview.preview_lunch(seed.household, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (
        PreviewFailure.EVIDENCE,
        "selection",
    )
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


def test_reissued_energy_targets_change_the_exhaustive_small_pool_winner(
    seed, scenario, monkeypatch
):
    engine, source, path = scenario
    homes = create_household_service(engine)
    people = homes.list_household_members(seed.household)
    reference = create_reference_methodology_service(engine)
    document_path = source.path / "edition-1.json"
    original = json.loads(document_path.read_bytes())
    records = original["candidates"]["recipes"]
    low = sum(
        Decimal(records[code]["kcal"])
        for code in (technical.CHICKEN, technical.GOULASH)
    )
    old_targets = {
        UUID(member): Decimal(subject["meal_kcal"])
        for member, subject in original["policy"]["scope"]["subjects"].items()
    }
    # The fixture issues both target sets and the two finite menus independently
    # of the preview. The only possible complete menus are common MAIN + SIDE.
    new_targets = {
        p.id: calculate_member_reference_target(
            replace(p, weight_kg=Decimal("110")), as_of_date=WEEK
        ).reference_energy_kcal
        * Decimal("0.35")
        for p in people
    }
    high = (sum(old_targets.values()) + sum(new_targets.values())) / 2 - low
    alternate_kcal = high - Decimal(records[technical.CHICKEN]["kcal"])

    def score(energy, targets):
        return sum(abs(energy - target) for target in targets.values())

    assert score(low, old_targets) < score(high, old_targets)
    assert score(high, new_targets) < score(low, new_targets)
    alternate_code, alternate_id, original_id, _ = _add_test_alternative(
        scenario, monkeypatch, alternate_kcal=alternate_kcal
    )
    service = create_single_lunch_preview_service(engine, source)
    source.selected_courses = [technical.CHICKEN, technical.GOULASH]
    before = _data_rows(path)
    first = service.preview_lunch(seed.household, WEEK, 1)
    assert {p.recipe_version_id for p in first.portions if p.course == "SIDE"} == {
        original_id
    }
    assert {n.member_id: n.target_kcal for n in first.nutrition} == old_targets
    assert {n.member_id: n.deviation_kcal for n in first.nutrition} == {
        m: low - target for m, target in old_targets.items()
    }
    assert _data_rows(path) == before

    # Reissue the source edition from the updated household and the predeclared
    # offers, not from a preview response or selected assignment.
    documents = json.loads(document_path.read_bytes())
    scope = documents["policy"]["scope"]
    for person in people:
        updated = homes.update_household_member(
            seed.household, person.id, {"weight_kg": Decimal("110")}
        )
        method = reference.get_current_selection(seed.household, person.id)
        profile = member_snapshot_digest(pin_member_reference(uuid4(), updated, method))
        subject = scope["subjects"][str(person.id)]
        subject["meal_kcal"] = str(new_targets[person.id])
        subject["profile_digest"] = profile
        row = documents["culinary"]["members"][str(person.id)]
        row["profile"] = profile
        basis = row["basis"]
        claim = [PITTA_LUNCH.code, 1, str(person.id), {"profile": profile}]
        documents["facts"][basis["id"]] = claim
        row["basis"] = asdict(
            HistoricalMaterial(
                basis["id"],
                "2",
                json.dumps(claim, sort_keys=True, separators=(",", ":")).encode(),
            ).pin()
        )
    documents["policy"]["edition"] = "2"
    documents["evidence"].update(
        scope=scope, catalogue=documents["candidates"]["recipes"]
    )
    epoch = CulinaryEpoch(documents, "2")
    for axis in (*technical.AXES, "STRUCTURE"):
        documents[axis]["evidence_sha256"] = epoch.material("evidence").pin().sha256
    ref = culinary_decision(epoch.material("culinary")).pin().reference()
    documents["candidates"]["initial_slot_pools_v1"] = technical._publish_slot_pools(
        scope, documents["candidates"]["recipes"], ref
    )
    (source.path / "edition-2.json").write_text(json.dumps(documents))
    source.edition = "2"
    source.selected_courses = [technical.CHICKEN, alternate_code]
    before = _data_rows(path)
    second = service.preview_lunch(seed.household, WEEK, 1)
    assert {p.recipe_version_id for p in second.portions if p.course == "SIDE"} == {
        alternate_id
    }
    assert {n.member_id: n.target_kcal for n in second.nutrition} == new_targets
    assert {n.member_id: n.deviation_kcal for n in second.nutrition} == {
        m: high - target for m, target in new_targets.items()
    }
    assert first.policy != second.policy
    assert second == service.preview_lunch(seed.household, WEEK, 1)
    assert _data_rows(path) == before


def test_concurrent_exclusion_change_never_mixes_household_snapshots(seed, scenario):
    engine, source, path = scenario
    homes = create_household_service(engine)
    service = create_single_lunch_preview_service(engine, source)
    first = service.preview_lunch(seed.household, WEEK, 1)
    reading, committing, release_writer = Event(), Event(), Event()

    def before_try():
        reading.set()
        assert committing.wait(timeout=10)

    def before_commit(_connection):
        if current_thread().name.startswith("exclusion-writer"):
            committing.set()
            assert release_writer.wait(timeout=10)

    def change():
        return homes.replace_member_excluded_food_ids(
            seed.household,
            seed.members[0],
            expected=frozenset(),
            selected=frozenset({seed.beef}),
        )

    source.before_try = before_try
    sql_event.listen(engine, "commit", before_commit)
    try:
        with (
            ThreadPoolExecutor(1, thread_name_prefix="exclusion-reader") as reader,
            ThreadPoolExecutor(1, thread_name_prefix="exclusion-writer") as writer,
        ):
            pending = reader.submit(service.preview_lunch, seed.household, WEEK, 1)
            assert reading.wait(timeout=10)
            changed = writer.submit(change)
            try:
                # The writer has changed rows but has not committed; the read
                # must still observe the original coherent SQLite snapshot.
                assert pending.result(timeout=12) == first
            finally:
                release_writer.set()
            assert changed.result(timeout=10) is not None
    finally:
        sql_event.remove(engine, "commit", before_commit)
        source.before_try = None
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    before = _data_rows(path)
    with pytest.raises(LunchPreviewUnavailable) as stale:
        service.preview_lunch(seed.household, WEEK, 1)
    assert stale.value.reason is PreviewFailure.EDITION
    source.exclusions = {str(seed.members[0]): frozenset({seed.beef})}
    with pytest.raises(LunchPreviewUnavailable) as excluded:
        service.preview_lunch(seed.household, WEEK, 1)
    assert excluded.value.reason is PreviewFailure.INFEASIBLE
    assert _data_rows(path) == before


@pytest.mark.parametrize(
    ("defect", "reason"),
    [
        ("missing-mass", PreviewFailure.EVIDENCE),
        ("continuous-only", PreviewFailure.EVIDENCE),
        ("unapproved-batch", PreviewFailure.INFEASIBLE),
        ("search-limit", PreviewFailure.SEARCH_LIMIT),
    ],
)
def test_preview_preserves_physical_and_search_failures(
    seed, scenario, monkeypatch, defect, reason
):
    engine, source, path = scenario
    original = PreviewEpoch.__init__
    original_options = PreviewEpoch.options_for_slot
    member, version = seed.members[0], UUID(seed.versions[technical.CHICKEN])

    def transform(options):
        (option,) = options
        joint = option.joint_portions
        offers = {m: dict(row) for m, row in joint.choices_by_member.items()}
        components = option.components
        if defect == "missing-mass":
            (choice,) = offers[member][version]
            offers[member][version] = (replace(choice, edible_mass_g=None),)
        elif defect == "continuous-only":
            offers[member][version] = None
        elif defect == "unapproved-batch":
            components = tuple(
                replace(c, batch_factors=frozenset({Decimal("3")}))
                if c.recipe_version_id == version
                else c
                for c in components
            )
        elif defect == "search-limit":
            # 9 choices including omission in each of four dimensions;
            # 9**4 > the ordinary selector's 4096-combination limit.
            for row in offers.values():
                for v in row:
                    row[v] = tuple(
                        LunchPortionChoice(Decimal(i), Decimal(75 * i))
                        for i in range(1, 9)
                    )
        return (
            replace(
                option,
                components=components,
                joint_portions=replace(joint, choices_by_member=offers),
            ),
        )

    def issue(self, base, exclusions, selected_courses):
        original(self, base, exclusions, selected_courses)
        # Issue a new finite or explicitly incomplete test offer from the
        # fixture's own calendar and members, independently of the request.
        slot = InitialWeekSlot(
            uuid4(),
            uuid4(),
            WEEK,
            1,
            1,
            MealRole.LUNCH,
            tuple(sorted(seed.members)),
            {},
            {},
            {},
        )
        pool = slot_pool_projection(slot, transform(base.options_for_slot(slot)))
        self.candidate_material = HistoricalMaterial(
            self.candidate_material.id,
            self.candidate_material.revision,
            json.dumps({"slot_pool": pool, "eligible_pool": pool}).encode(),
        )
        self.candidates = self.candidate_material.pin()

    def options(self, slot):
        return transform(original_options(self, slot))

    monkeypatch.setattr(PreviewEpoch, "__init__", issue)
    monkeypatch.setattr(PreviewEpoch, "options_for_slot", options)
    before = _data_rows(path)
    preview = create_single_lunch_preview_service(engine, source)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        preview.preview_lunch(seed.household, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (reason, "selection")
    assert (failed.value.day, failed.value.position) == (WEEK, 1)
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


def test_preview_rejects_source_edition_change_after_selection(
    seed, scenario, monkeypatch
):
    engine, source, path = scenario
    original = PreviewEpoch.preview_decisions

    def changed(self, context):
        material, grants = original(self, context)
        self.candidates = replace(self.candidates, revision="changed")
        return material, grants

    monkeypatch.setattr(PreviewEpoch, "preview_decisions", changed)
    before = _data_rows(path)
    preview = create_single_lunch_preview_service(engine, source)
    with pytest.raises(LunchPreviewUnavailable) as failed:
        preview.preview_lunch(seed.household, WEEK, 1)
    assert (failed.value.reason, failed.value.stage) == (
        PreviewFailure.EDITION,
        "assignments",
    )
    assert engine.pool.checkedout() == 0
    assert not source.lock.locked()
    assert _data_rows(path) == before


def test_preview_rejects_nonexistent_schedule_position_before_source(seed, scenario):
    engine, source, path = scenario
    before = _data_rows(path)
    preview = create_single_lunch_preview_service(engine, source)
    for position in (0, 999):
        with pytest.raises(LunchPreviewUnavailable) as failed:
            preview.preview_lunch(seed.household, WEEK, position)
        assert failed.value.reason is PreviewFailure.INVALID
        assert (failed.value.day, failed.value.position) == (None, None)
    assert source.attempts == 0
    assert engine.pool.checkedout() == 0
    assert _data_rows(path) == before
