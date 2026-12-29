"""One local database per family. No caller-supplied tenant or inventory identifiers."""
from datetime import datetime, timedelta, timezone
import json
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import text

from app.domain.food_ingredients import FoodIngredient, normalize_unicode_search_key
from app.domain.households import Household
from app.domain.pantry import PantryItem, PantryLocation, PantryMovement, PantryMovementType
from app.domain.units import UnitCode
from app.persistence.sqlalchemy_core.food_ingredient_repositories import SqlAlchemyFoodIngredientRepository
from app.persistence.sqlalchemy_core.household_repositories import SqlAlchemyHouseholdRepository
from app.persistence.sqlalchemy_core.pantry_repositories import (
    SqlAlchemyPantryItemRepository, SqlAlchemyPantryMovementRepository,
)
from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope, SqlAlchemyUnitOfWork
from app.services.family_catalogue import digest, dump, historical_card, legacy_targets, recipe_snapshot
from app.services.family_week import Family, Plan, Problem, calculate, eligible, solve


def query(db, sql, **params):
    return db.execute(text(sql), params)


def old_aliases(db, stocks):
    snapshots = (json.loads(body) for body in query(
        db, "SELECT body FROM family_recipe WHERE active=0 AND json_type(body,'$.panels') IS NULL"
    ).scalars())
    return legacy_targets(stocks, snapshots)


def install(engine, catalogue):
    now = datetime.now(timezone.utc)
    # All import paths use the same immutable plan references, including
    # direct imports which never go through the private source adapters.
    snapshots = (recipe_snapshot(card) for card in catalogue.cards.values())
    cards = {card["id"]: card for card in snapshots}
    signature = digest([cards, catalogue.stats, catalogue.technology])
    with SqlAlchemyUnitOfWork(engine) as u:
        db = u.adapter_connection
        query(db, "UPDATE family_space SET revision=revision")
        old = query(db, "SELECT signature FROM family_space").scalar()
        if old == signature:
            return
        if not old:
            household = Household(uuid4(), "Моя семья", "Europe/Moscow", None, None, None, now, now)
            SqlAlchemyHouseholdRepository(db).add_household(household)
            query(db, "INSERT INTO family_space VALUES(1,:h,0,'{}','',NULL)", h=household.id.hex)
        query(db, "UPDATE family_recipe SET active=0")
        foods = SqlAlchemyFoodIngredientRepository(db)
        known = set(query(db, "SELECT stock FROM family_stock").scalars())
        # Register purchase identities for an open pre-split week as well.
        # Neither the original snapshot nor a previous lot is rewritten.
        held = []
        last = query(db, "SELECT plan,closed FROM family_history ORDER BY revision DESC LIMIT 1").first()
        if last and not last.closed:
            from app.persistence.sqlalchemy_core.family_pc1 import stored_plan
            plan = stored_plan(last.plan)
            missing = {x.id for meal in plan.meals for x in meal} - cards.keys()
            if missing:
                aliases = old_aliases(db, {s: json.loads(b) for s, b in
                                          query(db, "SELECT stock,body FROM family_stock")})
                for body in query(db, "SELECT body FROM family_recipe").scalars():
                    card = json.loads(body)
                    if card["id"] in missing:
                        held.append(historical_card(card, aliases))
        for card in cards.values():
            query(db, """INSERT INTO family_recipe VALUES(:id,:body,1)
                  ON CONFLICT(id) DO UPDATE SET active=1""", id=digest(card), body=dump(card))
        for card in [*cards.values(), *held]:
            for line in card["lines"]:
                stock = line["stock"]
                if stock in known:
                    continue
                name = line["name"][:110] + " · " + stock[:12]
                food = FoodIngredient(
                    uuid4(), "FAMILY_" + stock.upper(), name, normalize_unicode_search_key(name),
                    "staples", UnitCode(line["unit"]), None, None, False, (), None, True, now, now)
                foods.add(food)
                query(db, "INSERT INTO family_stock VALUES(:stock,:food,:body)",
                      stock=stock, food=food.id.hex, body=dump(line))
                known.add(stock)
        query(db, """UPDATE family_space SET report=:r, signature=:s, revision=revision+1""",
              r=dump(catalogue.stats), s=signature)
        u.commit()


class Session:
    def __init__(self, db, *, load_week=True):
        self.db = db
        self.now = datetime.now(timezone.utc)
        self.today = self.now.astimezone().date()
        h, self.revision, report = query(db, "SELECT household,revision,report FROM family_space").one()
        self.h = UUID(h)
        self.report = json.loads(report)
        self.cards = {}
        for body in query(db, "SELECT body FROM family_recipe WHERE active=1 ORDER BY id").scalars():
            card = json.loads(body)
            self.cards[card["id"]] = card
        self.available = set(self.cards)
        self.stocks = {s: (UUID(f), json.loads(b)) for s, f, b in
                       query(db, "SELECT stock,food_id,body FROM family_stock")}
        targets = old_aliases(db, {s: line for s, (_, line) in self.stocks.items()})
        self.aliases = {s: target for s, target in targets.items() if target in self.stocks}
        self.items = SqlAlchemyPantryItemRepository(db)
        self.moves = SqlAlchemyPantryMovementRepository(db)
        if not load_week:
            return
        last = query(db, "SELECT plan,closed FROM family_history ORDER BY revision DESC LIMIT 1").first()
        self.plan = Plan.model_validate_json(last.plan) if last else None
        self.closed = bool(last and last.closed)
        profile = query(db, "SELECT profile FROM family_space").scalar()
        self.required_start = (self.plan.start + timedelta(days=7 if self.closed else 0)
                               if self.plan else None)
        self.profile = Family.model_validate_json(profile) if profile else None
        if self.profile:
            self.plan = None
        if self.plan and not self.closed:
            self.load_pinned_cards(self.plan)

    def load_pinned_cards(self, plan):
        missing = {x.id for meal in plan.meals for x in meal} - self.available
        if missing:
            for body in query(self.db, "SELECT body FROM family_recipe WHERE active=0").scalars():
                card = json.loads(body)
                if card["id"] in missing:
                    self.cards[card["id"]] = historical_card(card, self.aliases)

    def inventory(self):
        names = {food: self.aliases.get(s,s) for s, (food, _) in self.stocks.items()}
        return [(names[x.food_ingredient_id], x) for x in self.items.list_items(self.h)
                if x.food_ingredient_id in names]

    def view(self, plan=None):
        lots = self.inventory()
        state = dict(revision=self.revision, today=self.today, report=self.report, closed=self.closed,
                     inventory=[dict(stock=s, name=self.stocks[s][1]["name"], unit=x.unit,
                                     basis=self.stocks[s][1]["basis"],
                                     detail=self.stocks[s][1].get("detail", "Старая запись · основа не уточнена"),
                                     quantity=x.quantity, purchased_on=x.purchased_on, expires=x.expires_on) for s, x in lots])
        if self.profile:
            state["family"] = self.profile.model_dump(mode="json")
        if self.plan:
            state["family"] = dict(people=self.plan.people, batch_grams=self.plan.batch_grams, batch_share=self.plan.batch_share,
                                   start=self.plan.start + timedelta(
                days=7 if self.closed else 0))
        plan = plan or (None if self.closed else self.plan)
        if plan:
            state.update(plan=plan.model_dump(mode="json"), allowed=list(eligible(self.cards, plan)),
                         result=calculate(self.cards, plan, lots, self.today)[0])
        return state

    def add(self, stock, amount, expires, purchased_on=None):
        food, line = self.stocks[stock]
        purchased_on = purchased_on or self.today
        if purchased_on > self.today or (expires and expires < purchased_on):
            raise Problem("Проверьте дату покупки и срок годности.")
        item = PantryItem(uuid4(), self.h, food, amount, UnitCode(line["unit"]),
                          PantryLocation.PANTRY, False, purchased_on, None, expires, self.now, self.now)
        self.items.add(item)
        self.movement(item, PantryMovementType.ADD, amount)

    def movement(self, item, kind, amount):
        movement_id = uuid4()
        self.moves.add(PantryMovement(movement_id, self.h, item.id, kind, amount,
                                      item.unit, self.now, self.now))
        return movement_id

    def apply(self, cmd):
        if cmd.purchased_on is not None and cmd.action != "stock":
            raise Problem("Укажите фактическую дату покупки в разделе «Дома».")
        if cmd.action == "profile":
            if not cmd.family:
                raise Problem("Заполните профиль.")
            if self.required_start and cmd.family.start != self.required_start:
                raise Problem("Начало ближайшей недели " + str(self.required_start))
            query(self.db, "UPDATE family_space SET profile=:p", p=cmd.family.model_dump_json())
            return
        if cmd.action == "save":
            if not cmd.plan:
                raise Problem("Нет плана.")
            if self.profile and (cmd.plan.people != self.profile.people or cmd.plan.start != self.profile.start
                                 or cmd.plan.batch_grams != self.profile.batch_grams
                                 or cmd.plan.batch_share != self.profile.batch_share):
                raise Problem("Сначала обновите семейные настройки.")
            if self.plan and cmd.plan.people != self.plan.people:
                raise Problem("Сначала обновите семейные настройки.")
            if self.plan:
                start = self.plan.start + timedelta(days=7 if self.closed else 0)
                if cmd.plan.start != start:
                    raise Problem("Сначала завершите текущую неделю. Следующая начнётся " + str(start))
            calculate(self.cards, cmd.plan, self.inventory(), self.today)
            query(self.db, "UPDATE family_space SET profile=NULL")
            self.plan = cmd.plan
            self.closed = False
        elif cmd.action == "stock":
            if not cmd.amount or cmd.stock not in self.stocks:
                raise Problem("Выберите продукт и количество.")
            self.add(cmd.stock, cmd.amount, cmd.expires, cmd.purchased_on)
            return
        else:
            if not self.plan or self.closed:
                raise Problem("Сохраните открытую неделю.")
            inventory = self.inventory()
            result, consume = calculate(self.cards, self.plan, inventory, self.today)
            pending = [row for row in result["shopping"] if row["buy"] > 0]
            if cmd.action == "buy":
                rows = [row for row in pending if not cmd.stock or row["stock"] == cmd.stock]
                if not rows:
                    raise Problem("Покупка уже учтена или отсутствует.")
                if cmd.expires and any(cmd.expires < row["last_missing"] for row in rows):
                    raise Problem("Срок не покрывает все дни. Добавьте отдельную партию в разделе «Дома».")
                for row in rows:
                    self.add(row["stock"], row["buy"], cmd.expires)
                return
            if result["close_issue"]:
                raise Problem(result["close_issue"])
            for _, item in inventory:
                if item.id in consume:
                    qty = consume[item.id]
                    if not self.items.decrease_quantity_if_sufficient(
                            self.h, item.id, qty, expected_quantity=item.quantity, updated_at=self.now):
                        raise Problem("Остатки изменились.")
                    self.movement(item, PantryMovementType.CONSUMPTION, qty)
            self.closed = True
        self.record_history()

    def record_history(self):
        query(self.db, "INSERT INTO family_history VALUES(:r,:plan,:closed,:ts)",
              r=self.revision+1, plan=self.plan.model_dump_json(), closed=int(self.closed),
              ts=self.now.isoformat())


class Store:
    def __init__(self, engine):
        self.engine = engine

    def read(self, request=None):
        from app.persistence.sqlalchemy_core.family_pc1 import V2Session, member_view, session_for
        from app.persistence.sqlalchemy_core.household_repositories import SqlAlchemyHouseholdMemberRepository
        from app.services.family_profiles import PreviewV2
        from app.services.family_profiles_v3 import PreviewV3
        with SqlAlchemyReadOnlyScope(self.engine) as scope:
            s = session_for(scope.adapter_connection)
            if isinstance(s, V2Session):
                if request is not None:
                    return s.preview(request)
                result=s.state()
                if result["schema_version"]==2:
                    from app.persistence.sqlalchemy_core.family_pc2 import schedule_options
                    result.update(dated_upgrade_allowed=s.open_week is None,
                                  **schedule_options(s.db,s.h,s.repo.list_members(s.h)))
                return result
            if isinstance(request, (PreviewV2, PreviewV3)):
                raise Problem("Сначала сохраните семейные настройки нового формата.")
            if request is None:
                latest = query(s.db, "SELECT closed FROM family_history ORDER BY revision DESC LIMIT 1").first()
                members = SqlAlchemyHouseholdMemberRepository(s.db).list_members(s.h)
                upgrade = dict(upgrade_allowed=latest is None or bool(latest.closed),
                               canonical_members=[member_view(m) for m in members if m.active])
                try:
                    return dict(s.view(), cards=s.cards, **upgrade)
                except Problem as exc:
                    if not s.plan or s.closed:
                        raise
                    # An updated exclusion may conflict with an older saved recipe. Keep the
                    # original plan immutable. Only offer the profile for a new selection.
                    s.profile = Family.model_validate(s.plan.model_dump(exclude={"meals"}))
                    s.plan = None
                    return dict(s.view(),cards=s.cards,warning=str(exc)+" Составьте неделю заново.", **upgrade)
            plan = request.plan or solve(s.cards, request.family)
            return s.view(plan)

    def write(self, cmd):
        from app.persistence.sqlalchemy_core.family_pc1 import V2Session, session_for
        from app.services.family_profiles import CommandV2
        from app.services.family_profiles_v3 import CommandV3
        with SqlAlchemyUnitOfWork(self.engine) as u:
            db = u.adapter_connection
            query(db, "UPDATE family_space SET revision=revision")
            # Keep the byte representation used by receipts before dated stock entry.
            payload = cmd.model_dump(mode="json")
            if not isinstance(cmd, (CommandV2, CommandV3)) and cmd.purchased_on is None:
                payload.pop("purchased_on")
            if isinstance(cmd, CommandV3):
                # The new explicit confirmation is material only when true.
                # Preserve the historical digest of an ordinary v3 command.
                rows = (payload["family"]["people"] if cmd.action == "profile" else [])
                requests = [r["schedule"] for r in rows]
                if cmd.action == "schedule":
                    requests.extend(payload["schedule"]["people"].values())
                for schedule in requests:
                    if schedule.get("confirm_eat_out") is False:
                        schedule.pop("confirm_eat_out")
            fingerprint = digest(payload)
            receipt = query(db, "SELECT * FROM family_receipt WHERE request_key=:k",
                            k=cmd.key.hex).first()
            if receipt:
                if receipt.fingerprint != fingerprint:
                    raise Problem("Этот запрос уже использован для другой операции.")
                return json.loads(receipt.result)
            s = session_for(db, upgrade=isinstance(cmd, CommandV2) and cmd.action == "profile",
                            upgrade_v3=isinstance(cmd, CommandV3) and cmd.action == "profile")
            from app.persistence.sqlalchemy_core.family_pc2 import V3Session
            if isinstance(cmd, CommandV3) and not isinstance(s, V3Session):
                raise Problem("Сначала сохраните новое расписание семьи.")
            if isinstance(cmd, CommandV2) and not isinstance(s, V2Session):
                raise Problem("Сначала сохраните семейные настройки нового формата.")
            if cmd.revision != s.revision:
                raise Problem("Данные изменились. Обновите страницу.")
            extra = s.apply(cmd) or {}
            query(db, "UPDATE family_space SET revision=revision+1")
            result = dict(revision=s.revision+1, action=cmd.action, **extra)
            query(db, "INSERT INTO family_receipt VALUES(:k,:f,:r)", k=cmd.key.hex,
                  f=fingerprint, r=dump(result))
            u.commit()
            return result
