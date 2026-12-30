"""Versioned local dated week adapter. Same family lock, canonical repos and UoW."""

from dataclasses import asdict
from datetime import timedelta
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.persistence.sqlalchemy_core.family_pc1 import (
    REFERENCE_ERRORS, V2Session, member_view, stored_plan,
)
from app.persistence.sqlalchemy_core.family_week import Session, query
from app.persistence.sqlalchemy_core.household_repositories import (
    SqlAlchemyHouseholdMemberRepository, SqlAlchemyHouseholdRepository,
)
from app.persistence.sqlalchemy_core.meal_pattern_repositories import SqlAlchemyMealPatternVersionRepository
from app.persistence.sqlalchemy_core.meal_plan_repositories import SqlAlchemyMemberMealPatternSelectionRepository
from app.domain.meal_plans import MemberMealPatternSourceKind
from app.services.family_catalogue import digest
from app.services.family_events import EventError
from app.services.family_joint_selection import (
    SOLVER_VERSION, STRUCTURES, SelectionProblem, local_amount_audit, native_meal_grams, validate_dated_meals,
)
from app.services.family_amount_offers import audit_amount_candidates, resolve_local_offers
from app.services.family_profiles import CommandV2, HistoryV2, ProfileV2, project_family
from app.services.family_profiles_v3 import (
    CommandV3, HistoryV3, PendingSchedule, PreviewV3, ProfileV3,
    ScheduleRefs, WeekSnapshotV3, compile_profile_schedule, v3_token,
)
from app.services.family_week import Problem, calculate, eligible, solve
from app.services.household_contracts import HouseholdPersistenceError
from app.services.meal_plan_contracts import MealPlanPersistenceError
from app.services.meal_plans import make_member_pattern_detail, resolve_pattern_allocation
from app.services.pantry_contracts import PantryPersistenceError


def selection_token(detail):
    return digest(asdict(detail)) if detail is not None else None


def schedule_signature(detail, fixed):
    return tuple((o.weekday,o.position,o.role,o.energy_share) for o in detail.opportunities), tuple(sorted((x.weekday,x.position) for x in fixed))


def schedule_options(db, household_id, members):
    selections = SqlAlchemyMemberMealPatternSelectionRepository(db)
    programs = SqlAlchemyMealPatternVersionRepository(db)
    return {
        "schedule_programs": [dict(id=str(d.version.id), title=d.version.display_name_ru,
            opportunities=[dict(role=o.role, share=o.energy_share) for o in d.opportunities])
            for d in programs.list_current_published()
            if all(o.energy_share is not None and o.role in STRUCTURES for o in d.opportunities)],
        "canonical_schedules": {str(m.id): safe_schedule_view(selections, household_id, m.id, [])
                                for m in members if m.active},
    }


def safe_schedule_view(selections,household_id,mid,fixed):
    try:
        return schedule_view(selections.get_current(household_id,mid),fixed)
    except (ValueError,MealPlanPersistenceError):
        return None


def schedule_view(detail, fixed, fixed_selection_id=None):
    if detail is None:
        return None
    stale_fixed = bool(fixed and fixed_selection_id != detail.selection.id)
    return dict(selection_id=str(detail.selection.id),version=detail.selection.version_number,
                token=selection_token(detail),program_version_id=detail.selection.program_version_id,
                weekdays=[[dict(role=o.role,share=o.energy_share) for o in detail.opportunities_for_weekday(day)] for day in range(1,8)],
                eat_out=[] if stale_fixed else [x.model_dump(mode="json") for x in fixed],
                fixed_review_required=stale_fixed)


class V3Session(V2Session):
    def __init__(self,db,raw_profile,last,pv,hv):
        Session.__init__(self,db,load_week=False)
        self.repo=SqlAlchemyHouseholdMemberRepository(db)
        self.households=SqlAlchemyHouseholdRepository(db)
        self.selections=SqlAlchemyMemberMealPatternSelectionRepository(db)
        self.programs=SqlAlchemyMealPatternVersionRepository(db)
        self.plan=self.profile=None
        self.last=last
        self.closed=bool(last and last.closed)
        self.history=None
        self.open_week=None
        self.current=self.staged=None
        self.legacy_current=None
        try:
            if hv == 3:
                self.history=HistoryV3.model_validate_json(last.plan)
                if bool(self.history.settlement) and not self.closed:
                    raise Problem("Несовместимый статус сохранённой недели.")
                if any(m.member.household_id != self.h for m in self.history.snapshot.members):
                    raise Problem("Сохранённая неделя принадлежит другой семье.")
                self.open_week=None if self.closed else self.history.snapshot
                self.load_pinned_cards(self.history.snapshot.projection())
            if pv == 3:
                self.current=ProfileV3.model_validate_json(raw_profile)
            elif pv == 2:
                self.legacy_current=ProfileV2.model_validate_json(raw_profile)
            elif hv == 2:
                self.legacy_current=HistoryV2.model_validate_json(last.plan).snapshot.profile
        except (ValidationError,ValueError) as exc:
            raise Problem("Сохранённое расписание недоступно.") from exc
        old_plan=stored_plan(last.plan) if last else None
        self.required_start=(old_plan.start+timedelta(days=7 if self.closed else 0) if old_plan else None)
        if self.current is None and self.history is not None:
            self.current=self.history.snapshot.profile.model_copy(update={"start":self.required_start})
        if self.current and self.required_start and self.current.start != self.required_start:
            raise Problem("Дата сохранённого расписания не совпадает с текущей неделей.")
        if self.current and self.current.pending and (not self.open_week or self.current.pending.effective_start != self.open_week.profile.start+timedelta(days=7)):
            raise Problem("Отложенное расписание недоступно.")
        # Recover an already-staged permutation in memory without touching
        # the immutable snapshot or committing on a read.
        if self.current:
            self.current = self._in_week_order(self.current)
        self.staged=bool(self.open_week and self.current and self.current.effective()!=self.open_week.profile)
        self.catalogue_pin=digest(sorted(self.available))
        self._offer_sets = {}
        self._pinned_offers = None
        self.amount_audit=local_amount_audit(self.cards)
        self.amount_audit["classes"]=audit_amount_candidates(self.cards)

    def _in_week_order(self, profile):
        """Keep amounts, member objectives and receipt recipients on the same axis."""
        if not self.open_week:
            return profile
        ids = self.open_week.schedule.member_ids
        people = {p.member_id: p for p in profile.people}
        if len(profile.people) != len(ids) or set(people) != set(ids):
            raise Problem("Состав открытой недели закреплён.")
        return profile.model_copy(update={"people": [people[mid] for mid in ids]})

    def _offers(self, schedule, members, family):
        # Store creates one session per read/write, with a fixed card snapshot.
        # The saved week, current profile and held-week checks may refer to
        # different people, exclusions or reference evidence in that request.
        # Plan choices themselves are never an input to offer qualification.
        scope = (schedule.model_dump_json(), tuple(m.model_dump_json() for m in members),
                 family.model_dump_json(exclude={"schedule", "meals"}))
        if scope not in self._offer_sets:
            self._offer_sets[scope] = resolve_local_offers(self.cards, schedule, members, family)
        return self._offer_sets[scope]

    def _offer_pin(self, offers):
        if offers is None:
            return None
        if self._pinned_offers is not offers:
            self._pin = offers.pin()
            self._pinned_offers = offers
        return self._pin

    def hold_reason(self):
        reason = super().hold_reason()
        if reason or not self.open_week or self.open_week.profile.serving_mode != "automatic":
            return reason
        # All existing v3 automatic cooked plans require exact current offer
        # receipts. A change to an unrelated offer does not revoke a saved one.
        if not any(self.open_week.meals):
            return None
        try:
            members = {m.member.id: m for m in self.resolve()}
            current = tuple(members[mid] for mid in self.open_week.schedule.member_ids)
            offers = self._offers(self.open_week.schedule, current, self.open_week.projection())
            offers.verify_selected_receipts(self.open_week.projection(), self.open_week.trace.get("selected_offers"))
        except (Problem, ValueError, KeyError, MealPlanPersistenceError, HouseholdPersistenceError, OperationalError):
            return "AUTOMATIC_OFFER_UNAVAILABLE"
        return None

    @staticmethod
    def hold_message(reason):
        if reason == "AUTOMATIC_OFFER_UNAVAILABLE":
            return "Подтверждённые количества или сочетания изменились. Сверьте остатки и завершите прерванную неделю."
        return V2Session.hold_message(reason)

    def local_hold_reason(self,profile):
        if profile is None:
            return None
        if any(p.allergies for p in profile.people):
            return "LOCAL_ALLERGY_UNSUPPORTED"
        if not self.open_week:
            return None
        settings={p.member_id:p for p in profile.people}
        ids=self.open_week.schedule.member_ids
        for meal in self.open_week.meals:
            for choice in meal:
                recipients=[settings[mid] for mid,size in zip(ids,choice.sizes,strict=True) if size and mid in settings]
                if choice.id not in self.cards or (recipients and choice.id not in eligible({choice.id:self.cards[choice.id]},profile.model_copy(update={"people":recipients}))):
                    return "LOCAL_EXCLUSIONS_CONFLICT"
        return None

    def _accept_schedule(self,mid,request,prior_refs=None):
        member=self.repo.get_member(self.h,mid)
        if member is None or not member.active:
            raise Problem("Участник недоступен.")
        previous=self.selections.get_current(self.h,mid)
        if request.expected_token != selection_token(previous):
            raise Problem("Расписание изменилось. Обновите страницу.")
        if request.kind == "current":
            if previous is None:
                raise Problem("Сначала подтвердите расписание участника.")
            detail=previous
        else:
            source=MemberMealPatternSourceKind.PROGRAM if request.kind=="program" else MemberMealPatternSourceKind.CUSTOM
            schedule={i:tuple(x.role for x in day) for i,day in enumerate(request.weekdays,1)} if request.weekdays else None
            shares={i:tuple(x.share for x in day) for i,day in enumerate(request.weekdays,1)} if request.weekdays else None
            roles,allocation=resolve_pattern_allocation(household=self.households.get_household(self.h),member=member,
                accepted_at=self.now,source_kind=source,schedule=schedule,program_version_id=request.program_version_id,
                has_user_overrides=False,energy_shares=shares,program_reader=self.programs.get_detail)
            detail=make_member_pattern_detail(household_id=self.h,member_id=mid,selection_id=uuid4(),current=previous,
                source_kind=source,program_version_id=request.program_version_id,recommender_version=None,
                has_user_overrides=False,accepted_at=self.now,resolved_schedule=roles,supplied_allocation=allocation)
            if (previous is not None and previous.selection.source_kind==source
                    and previous.selection.program_version_id==request.program_version_id
                    and schedule_signature(previous,[])==schedule_signature(detail,[])):
                detail=previous
            else:
                self.selections.add_detail(detail)
        # A current selection token alone cannot authorize old positional flags.
        if (prior_refs and prior_refs.eat_out.get(mid)
                and prior_refs.selection_ids.get(mid) != detail.selection.id
                and not request.confirm_eat_out):
            raise Problem("Подтвердите питание вне дома для нового расписания участника.")
        positions={(o.weekday,o.position) for o in detail.opportunities}
        if any((o.weekday,o.position) not in positions for o in request.eat_out) or any(o.energy_share is None for o in detail.opportunities):
            raise Problem("Уточните доли энергии и питание вне дома.")
        return detail

    def _write_profile(self,profile):
        query(self.db,"UPDATE family_space SET profile=:p",p=profile.model_dump_json())

    def update_profile(self,payload):
        # Shared PC1 canonical validation; never persist an intermediate v2 profile.
        original=self.current
        if original is None:
            self.current=self.legacy_current
        payload = self._in_week_order(payload)
        if self.open_week and any(p.schedule.kind != "current" for p in payload.people):
            raise Problem("Измените расписание отдельно для следующей недели.")
        settings=self.prepare_member_settings(payload)
        refs, fixed={},{}
        prior_refs = (original.pending.refs if original.pending else original.refs) if original else None
        for p,row in zip(payload.people,settings,strict=True):
            detail=self._accept_schedule(row.member_id,p.schedule,prior_refs)
            refs[row.member_id]=detail.selection.id
            fixed[row.member_id]=p.schedule.eat_out
        if self.open_week:
            # Current schedule may have changed externally; keep the pinned active
            # reference and fixed-source assignments, and never hide other edits.
            if fixed != (original.pending.refs if original.pending else original.refs).eat_out:
                raise Problem("Измените питание вне дома в расписании следующей недели.")
            scope=original.refs
        else:
            scope=ScheduleRefs(selection_ids=refs,eat_out=fixed)
        profile=ProfileV3(schema_version=3,start=payload.start,serving_mode=payload.serving_mode,
            batch_grams=payload.batch_grams,batch_share=payload.batch_share,people=settings,refs=scope,
            pending=original.pending if original else None)
        if not self.open_week:
            compile_profile_schedule(profile,self.h,self._latest(profile),tuple((None,)*4 for _ in settings))
        self._write_profile(profile)
        return {"member_ids":[str(p.member_id) for p in settings]}

    def _latest(self,profile):
        details=[]
        for p in profile.people:
            detail=self.selections.get_current(self.h,p.member_id)
            if detail is None:
                raise Problem("Подтвердите расписание каждого участника.")
            details.append(detail)
        return tuple(details)

    def _latest_refs(self, refs, details, confirmed=frozenset()):
        ids={d.selection.member_id:d.selection.id for d in details}
        if any(refs.eat_out.get(mid) and old != ids[mid] and mid not in confirmed
               for mid,old in refs.selection_ids.items()):
            raise Problem("Подтвердите питание вне дома после изменения расписания.")
        return ScheduleRefs(selection_ids=ids,eat_out=refs.eat_out)

    def update_schedule(self,payload):
        if not self.current or not payload.people or not set(payload.people)<=set(p.member_id for p in self.current.people):
            raise Problem("Выберите участников семьи.")
        previous=self.current.pending.refs if self.current.pending else self.current.refs
        fixed=dict(previous.eat_out)
        for mid,request in payload.people.items():
            self._accept_schedule(mid,request,previous)
            fixed[mid]=request.eat_out
        details=self._latest(self.current)
        refs=self._latest_refs(previous.model_copy(update={"eat_out":fixed}),details,set(payload.people))
        future_start=self.open_week.profile.start+timedelta(days=7) if self.open_week else self.current.start
        compile_profile_schedule(self.current.effective().model_copy(update={"refs":refs,"start":future_start}),
                                 self.h,details,tuple((None,)*4 for _ in details))
        if self.open_week:
            profile=self.current.model_copy(update={"pending":PendingSchedule(effective_start=self.open_week.profile.start+timedelta(days=7),refs=refs)})
        else:
            profile=self.current.model_copy(update={"refs":refs,"pending":None})
        self._write_profile(profile)
        return {"schedule_pending":bool(self.open_week)}

    def _future(self):
        profile=self.current
        refs=profile.pending.refs if profile.pending else profile.refs
        details=self._latest(profile)
        refs=self._latest_refs(refs,details)
        compile_profile_schedule(profile.effective().model_copy(update={"refs":refs,"start":self.open_week.profile.start+timedelta(days=7)}),
                                 self.h,details,tuple((None,)*4 for _ in details))
        token=digest([[(str(d.selection.member_id),selection_token(d)) for d in details],refs.model_dump(mode="json")])
        pinned={d.selection.member_id:d for d in self.open_week.schedule.selections} if self.open_week else {}
        different=bool(self.open_week and any(schedule_signature(d,refs.eat_out.get(d.selection.member_id,[]))!=
            schedule_signature(pinned[d.selection.member_id],self.open_week.profile.refs.eat_out.get(d.selection.member_id,[])) for d in details))
        return refs,details,token,different

    def _snapshot_inputs(self):
        members=self.resolve()
        for m in members:
            status = m.selection.status
            if status in REFERENCE_ERRORS:
                if self.current.serving_mode == "automatic":
                    code = "MISSING_EVIDENCE" if status == "REFERENCE_UNAVAILABLE" else "UNSUPPORTED_CONTEXT"
                    raise SelectionProblem(code, REFERENCE_ERRORS[status])
                raise Problem(REFERENCE_ERRORS[status])
        if self.open_week:
            selections=self.open_week.schedule.selections
            refs=self.open_week.profile.refs
        else:
            selections=self._latest(self.current)
            refs=self._latest_refs(self.current.refs,selections)
        profile=self.current.effective().model_copy(update={"refs":refs})
        objectives=tuple(m.selection.objectives for m in members)
        try:
            schedule=compile_profile_schedule(profile,self.h,selections,objectives)
        except (EventError,ValueError) as exc:
            raise Problem("Проверьте принятые доли энергии и порядок приёмов пищи.") from exc
        return profile,members,schedule,objectives

    def candidate(self,requested):
        reason=self.hold_reason()
        if reason:
            raise Problem(self.hold_message(reason))
        profile,members,schedule,objectives=self._snapshot_inputs()
        family = project_family(profile,members)
        offers = (self._offers(schedule, members, family)
                  if profile.serving_mode == "automatic" else None)
        offer_pin = self._offer_pin(offers)
        token=v3_token(profile,members,schedule,self.catalogue_pin,offer_pin)
        if requested is not None and requested.token != token:
            raise Problem("Настройки, каталог или варианты количеств изменились. Сформируйте меню заново.")
        # Reconstruct the deterministic search trace from authoritative inputs.
        # A manual edit retains a distinct origin; never accept client traces.
        generated = None
        try:
            generated = solve(self.cards,family,schedule=schedule,objectives=objectives,offers=offers)
        except Problem:
            if requested is None or offers is not None:
                raise
        meals = requested.meals if requested is not None else generated.plan.meals
        if generated is not None and meals == generated.plan.meals:
            trace = {**generated.trace, "origin": "GENERATED"}
        else:
            trace = {"mode":profile.serving_mode,"origin":"USER_SELECTED"}
            if generated is not None:
                trace["baseline_search"] = generated.trace
        if self.open_week and token == self.open_week.token() and meals == self.open_week.meals:
            trace = dict(self.open_week.trace)
        snapshot=WeekSnapshotV3(schema_version=3,profile=profile,members=members,schedule=schedule,meals=meals,
                                catalogue_pin=self.catalogue_pin,offer_pin=offer_pin,solver_version=SOLVER_VERSION,trace=trace)
        if offers is not None:
            pinned = {}
            if (self.open_week and self.open_week.profile.serving_mode == "automatic"
                    and any(self.open_week.meals)):
                old = self.open_week
                pinned = {event.key: (meal, receipt) for event, meal, receipt in zip(
                    old.schedule.events, old.meals, old.trace["selected_offers"], strict=True)}
            trace = {**trace, "offer_set_pin":offer_pin, "offer_policy":offers.policy,
                     "selected_offers":offers.selected_receipts(snapshot.projection(), pinned=pinned),
                     "admitted_offers":sum(len(v) for v in offers.events.values())}
            snapshot = snapshot.model_copy(update={"trace":trace})
        self.validate_assignments(snapshot)
        validate_dated_meals(self.cards,snapshot.projection(),offers)
        calculate(self.cards,snapshot.projection(),self.inventory(),self.today,objectives=objectives)
        return snapshot

    def validate_assignments(self, snapshot):
        """A retired revision can only retain or reduce each saved recipient's share."""
        week = self.open_week
        pinned = {e.key: meal for e, meal in zip(week.schedule.events, week.meals, strict=True)} if week else {}
        for event, meal in zip(snapshot.schedule.events, snapshot.meals, strict=True):
            old = pinned.get(event.key, ())
            for i, choice in enumerate(meal):
                if choice.id in self.available:
                    continue
                if i >= len(old) or old[i].id != choice.id or choice.id not in self.cards:
                    raise Problem("Эта редакция блюда доступна только в сохранённой позиции открытой недели.")
                saved = old[i]
                if (len(saved.sizes) != len(week.schedule.member_ids)
                        or len(choice.sizes) != len(snapshot.schedule.member_ids)):
                    raise Problem("Уточните порции каждого участника.")
                limits = dict(zip(week.schedule.member_ids, saved.sizes, strict=True))
                if choice.supplied != saved.supplied or any(
                    size > limits.get(mid, 0)
                    for mid, size in zip(snapshot.schedule.member_ids, choice.sizes, strict=True)
                ):
                    raise Problem("Эта редакция блюда снята с публикации. Сохраните прежние порции "
                                  "или замените блюдо доступным.")

    def present(self,state,snapshot):
        self.validate_assignments(snapshot)
        plan=snapshot.projection()
        result,_=calculate(self.cards,plan,self.inventory(),self.today,objectives=snapshot.objectives())
        by_event=[]
        if snapshot.profile.serving_mode == "automatic":
            offers = self._offers(snapshot.schedule, snapshot.members, plan)
            alternatives, grams = [], []
            # The resolver reuses the same immutable component tuple across
            # dates. Share its JSON projection only within this response, never
            # the event's admission, position, receipt or evidence.
            projected = {}
            for event in snapshot.schedule.events:
                choices, weights = [], []
                for joint in offers.events.get(event.key, ()):
                    parts = joint.components
                    if not all(o.card_id in self.available for o in parts):
                        continue
                    key = id(parts)  # offers holds the tuples for this whole pass
                    if key not in projected:
                        amounts = native_meal_grams(self.cards, parts)
                        meal = [{"id": o.card_id, "sizes": list(map(str, o.sizes)), "supplied": {}} for o in parts]
                        projected[key] = meal, list(map(str, amounts)) if amounts else None
                    meal, grams_per_person = projected[key]
                    choices.append(meal)
                    weights.append(grams_per_person)
                alternatives.append(choices)
                grams.append(weights)
                by_event.append(sorted({c["id"] for meal in choices for c in meal}))
            state["joint_alternatives"] = alternatives
            state["joint_grams"] = grams
            state["automatic_quantity_status"] = "PROPOSED"
        else:
            cache={}
            for event in snapshot.schedule.events:
                indices=snapshot.schedule.cooking_indices(event)
                if indices not in cache:
                    subset=plan.model_copy(update={"people":[plan.people[i] for i in indices]})
                    cache[indices]=eligible(self.cards,subset) if indices else []
                by_event.append([cid for cid in cache[indices] if cid in self.available
                                 and self.cards[cid]["role"] in STRUCTURES.get(event.role,())])
        state.update(plan=snapshot.display(),result=result,allowed_by_event=by_event,
                     allowed=sorted(set(cid for row in by_event for cid in row)))
        return state

    def profile_view(self):
        view=super().profile_view()
        if view is None:
            return None
        refs=self.current.pending.refs if self.current.pending else self.current.refs
        for row,p in zip(view["people"],self.current.people,strict=True):
            try:
                detail=self.selections.get_current(self.h,p.member_id)
                row["schedule"]=schedule_view(detail,refs.eat_out.get(p.member_id,[]),
                                              refs.selection_ids.get(p.member_id))
            except (ValueError,MealPlanPersistenceError):
                row["schedule"]=None
        return view

    def state(self):
        state=Session.view(self)
        state.update(schema_version=3,cards=self.cards,family=self.profile_view(),
            canonical_members=[member_view(m) for m in self.repo.list_members(self.h) if m.active],
            automatic_quantity_status="MISSING_EVIDENCE",amount_audit=self.amount_audit,
            **schedule_options(self.db,self.h,self.repo.list_members(self.h)))
        if self.current and self.current.serving_mode == "automatic":
            try:
                profile,members,schedule,_ = self._snapshot_inputs()
                offers = self._offers(schedule, members, project_family(profile, members))
                needed = [event for event in schedule.events if event.cooking_members]
                state["offer_coverage"] = dict(required_events=len(needed),
                    covered_events=sum(bool(offers.events.get(e.key)) for e in needed),
                    combinations=sum(len(v) for v in offers.events.values()), policy=offers.policy,
                    missing_events=[dict(day=str(e.day), role=e.role.value, occurrence=e.occurrence,
                                         code=offers.rejections[e.key].code,
                                         message=offers.rejections[e.key].message,
                                         member_ids=[str(schedule.member_ids[i]) for i in schedule.cooking_indices(e)])
                                    for e in needed if not offers.events.get(e.key)])
                rejection = offers.first_rejection
                if rejection is not None:
                    state["automatic_quantity_status"] = rejection.code
                    state["automatic_quantity_message"] = rejection.message
                elif all(offers.events.get(e.key) for e in needed):
                    state["automatic_quantity_status"] = "OFFERS_AVAILABLE"
            except SelectionProblem as exc:
                state["automatic_quantity_status"] = exc.code
                state["automatic_quantity_message"] = str(exc)
            except (Problem, ValueError, MealPlanPersistenceError):
                pass
        if self.history:
            state["historical_plan"]=self.history.snapshot.display()
            if self.history.settlement:
                state["settled_held"]=self.history.settlement
        reason=self.hold_reason()
        if reason:
            state["warning"]=self.hold_message(reason)
            if self.open_week:
                state["held_week"]=self.settlement_view(reason)
            return state
        if self.open_week:
            try:
                _,_,future_token,different=self._future()
                state["schedule_pending"]=different
                if different:
                    state["schedule_settlement"]=dict(self.settlement_view("SCHEDULE_CHANGE_REQUESTED"),future_token=future_token)
            except (Problem,ValueError,MealPlanPersistenceError):
                state["schedule_pending"]=True
            if not self.staged:
                self.present(state,self.open_week)
                try:
                    profile,members,schedule,_=self._snapshot_inputs()
                    offers = (self._offers(schedule, members, project_family(profile, members))
                              if profile.serving_mode == "automatic" else None)
                    fresh=v3_token(profile,members,schedule,self.catalogue_pin,
                                   self._offer_pin(offers))
                    state["stale_reference"]=fresh!=self.open_week.token()
                    # Current catalogue refresh alone may retain pinned cards.
                    if members==self.open_week.members and schedule==self.open_week.schedule:
                        state["plan"]["token"]=fresh
                except Problem:
                    state["stale_reference"]=True
        return state

    def preview(self,request):
        if not isinstance(request,PreviewV3) or request.revision!=self.revision:
            raise Problem("Обновите страницу для нового формата семьи.")
        snapshot=self.candidate(request.plan)
        state=self.state()
        state.pop("cards",None)
        return self.present(state,snapshot)

    def save_candidate(self,plan):
        snapshot=self.candidate(plan)
        if self.current.pending:
            self._write_profile(snapshot.profile.model_copy(update={"pending":self.current.pending}))
        else:
            query(self.db,"UPDATE family_space SET profile=NULL")
        self.insert_history(HistoryV3(schema_version=3,snapshot=snapshot),False)

    def _next_profile(self):
        refs=self.current.pending.refs if self.current.pending else self.current.refs
        return self.current.model_copy(update={"start":self.open_week.profile.start+timedelta(days=7),"refs":refs,"pending":None})

    def record_history(self):
        self.insert_history(self.history,self.closed)
        if self.closed:
            self._write_profile(self._next_profile())

    def settle(self,request):
        reason=self.hold_reason()
        if not self.open_week:
            raise Problem("Нет открытой недели.")
        if request.intent=="schedule_change":
            if reason:
                raise Problem("Сначала завершите прерванную неделю из-за действующих ограничений.")
            _,_,token,different=self._future()
            if not different or token!=request.future_token:
                raise Problem("Расписание изменилось. Повторите сверку.")
            reason="SCHEDULE_CHANGE_REQUESTED"
        elif not reason:
            raise Problem("Нет открытой прерванной недели.")
        outcome=self.reconcile_lots(request,reason)
        self.insert_history(HistoryV3(schema_version=3,snapshot=self.open_week,settlement=outcome),True)
        self._write_profile(self._next_profile())
        return {"settled_held":outcome}

    def apply(self,cmd):
        try:
            if isinstance(cmd,CommandV3):
                if cmd.action=="profile":
                    return self.update_profile(cmd.family)
                if cmd.action=="schedule":
                    return self.update_schedule(cmd.schedule)
                if cmd.action=="save":
                    return self.save_candidate(cmd.plan)
                return self.settle(cmd.settlement)
            if isinstance(cmd,CommandV2) or cmd.action in ("profile","save") or cmd.family is not None or cmd.plan is not None:
                raise Problem("Обновите страницу для нового формата семьи.")
            if cmd.action=="stock":
                return Session.apply(self,cmd)
            reason=self.hold_reason()
            if reason:
                raise Problem(self.hold_message(reason))
            if not self.open_week or self.staged:
                raise Problem("Сохраните открытую неделю с текущими настройками.")
            self.plan=self.open_week.projection()
            return Session.apply(self,cmd)
        except Problem:
            raise
        except (ValueError,HouseholdPersistenceError,MealPlanPersistenceError,PantryPersistenceError,OperationalError) as exc:
            raise Problem("Проверьте расписание, семейные настройки и остатки. Изменения не сохранены.") from exc
