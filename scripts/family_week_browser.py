"""Real loopback HTTP, UI controls and a private empty database. No route mocks."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import os
from unittest.mock import patch
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter, sleep

from playwright.sync_api import expect, sync_playwright

expect.set_options(timeout=12000)
import uvicorn

from app.family_web import build


class WeekClock(datetime):
    offset = 0

    @classmethod
    def now(cls, tz=None):
        value = datetime(2026, 12, 23, 12).astimezone(timezone.utc) + timedelta(days=cls.offset)
        return value.astimezone(tz)


def generate_with_metrics(page, scenario_name, expected_modes=None):
    """Observe the real Generate click and response, then wait for the rendered week."""
    fields = []
    rows = page.locator("#people .person")
    for i in range(rows.count()):
        row = rows.nth(i)
        manual = [row.get_by_label(label, exact=True) for label in ("Ккал", "Белки, г", "Жиры, г", "Углеводы, г")]
        visible = [field for field in manual if field.is_visible()]
        fields.append(dict(member=i + 1, manual_visible=len(visible),
                           manual_required=sum(field.get_attribute("required") is not None for field in visible),
                           manual_filled=sum(bool(field.input_value()) for field in visible),
                           portion_multiplier=row.get_by_label("Порция", exact=True).input_value()))
    started = perf_counter()
    with page.expect_response("**/family-api/preview") as result:
        page.locator("#generate").click()
    assert result.value.ok, result.value.text()
    data = result.value.json()
    plan, calculated = data["plan"], data["result"]
    expect(page.locator("#workspace")).to_be_visible()
    expect(page.locator("#period")).to_have_text("Неделя с " + ".".join(reversed(plan["start"].split("-"))))
    expect(page.locator("#tabs button")).to_have_count(8)
    expect(page.locator("#menu article")).to_have_count(3)
    expect(page.locator("#menu .macro b")).to_have_count(len(plan["people"]))
    elapsed_ms = round((perf_counter() - started) * 1000, 1)
    assert len(plan["meals"]) == 21 and len(calculated["days"]) == 7
    assert len(fields) == len(plan["people"])
    modes = []
    coverage = []
    for i, person in enumerate(plan["people"]):
        if plan.get("schema_version") == 2:
            target = plan["targets"][i]
            mode, status, objectives = target["mode"], target["status"], target["objectives"]
            if mode == "reference":
                assert status == "REFERENCE_ESTIMATE" and all(x is not None for x in objectives)
                assert person["goals"] == [None] * 4
                assert fields[i]["manual_visible"] == fields[i]["manual_required"] == fields[i]["manual_filled"] == 0
        else:
            mode, status = "manual", "LEGACY_MANUAL"
            objectives = [dict(lower=x, upper=x) if x is not None and Decimal(str(x)) > 0 else None
                          for x in person["goals"]]
        modes.append(mode)
        assert len(objectives) == 4
        known_days, evaluated_days, within_days = [0] * 4, [0] * 4, [0] * 4
        for day, deltas in zip(calculated["days"], calculated["day_delta"], strict=True):
            for k, (value, delta, target) in enumerate(zip(day[i], deltas[i], objectives, strict=True)):
                known_days[k] += int(value is not None)
                assert (delta is not None) == (value is not None and target is not None)
                if delta is not None:
                    evaluated_days[k] += 1
                    within_days[k] += int(Decimal(str(delta)) == 0)
        count = sum(x is not None for x in objectives)
        if count:
            assert sum(evaluated_days) > 0
        weekly = calculated["week_delta"][i]
        assert all((delta is not None) == (value is not None and target is not None)
                   for delta, value, target in zip(weekly, calculated["week"][i], objectives, strict=True))
        coverage.append(dict(member=i + 1, mode=mode, status=status, objectives=count,
                             objective_fields=4, known_days_by_nutrient=known_days,
                             evaluated_days_by_nutrient=evaluated_days,
                             within_target_days_by_nutrient=within_days,
                             evaluated_day_targets=sum(evaluated_days), possible_day_targets=7 * count,
                             weekly_delta=weekly))
    if expected_modes is not None:
        assert modes == list(expected_modes)
    # Counts and coverage are measurements, not clinical or performance thresholds.
    print("PC1 acceptance metrics: " + json.dumps(dict(scenario=scenario_name, viewport=page.viewport_size,
          click_to_visible_week_ms=elapsed_ms, meal_slots=len(plan["meals"]), nutrient_order=["kcal", "protein", "fat", "carb"],
          fields=fields, coverage=coverage), ensure_ascii=False))
    return data


def scenario(page, url):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url)
    expect(page.locator("#catalogueTitle")).to_contain_text("вариантов")
    page.set_default_timeout(12000)
    expect(page.locator("#start")).to_have_value("2026-12-23")
    if page.locator("#tech").is_visible():
        page.locator("#tech summary").click()
        with page.expect_response("**/family-api/technology") as result:
            page.locator("#raw").fill("100.125")
        assert result.value.ok
        expect(page.locator("#yield")).to_contain_text("г ·")
    page.get_by_label("Имя", exact=True).first.fill("А")
    page.locator("#person").click()
    page.get_by_label("Имя", exact=True).last.fill("Б")
    page.get_by_label("Порция", exact=True).last.fill("0.5")
    page.get_by_label("Ккал", exact=True).first.fill("2100")
    page.get_by_label("Ккал", exact=True).last.fill("1100")
    page.get_by_label("Аллергия").last.fill("орех")
    page.locator("#generate").click()
    expect(page.locator("#status")).to_contain_text("аллергии")
    page.get_by_label("Аллергия").last.fill("")
    page.get_by_label("Исключить").last.fill("рыба, свинина, помидоры")
    generate_with_metrics(page, "legacy-mobile-manual", ("manual", "manual"))
    expect(page.locator("#tabs button")).to_have_count(8)
    for i in range(7):
        page.locator("#tabs button").nth(i).click()
        expect(page.locator("#menu article")).to_have_count(3)
    expect(page.get_by_text("Отклонение за день", exact=False)).to_have_count(2)
    expect(page.get_by_text("Отклонение за неделю", exact=False)).to_have_count(2)
    dish = page.locator("#menu .link").first
    dish.click()
    expect(page.locator("#detail")).to_contain_text("Приготовление")
    expect(page.locator("#detail")).to_contain_text("Источники КБЖУ и вклад сырья")
    page.locator("#recipe button").click()
    page.get_by_text("Заменить", exact=True).first.click()
    choices = page.get_by_label("Блюдо", exact=True)
    expect(choices).to_be_visible()
    # Pick a different real recipe with a complete shopping quantity.
    selected = choices.locator("option").evaluate_all(
        "(options) => options.find(x => x.text.includes('МР-2019') && !x.text.startsWith('Напиток')).value")
    choices.select_option(selected)
    with page.expect_response("**/family-api/preview") as res:
        page.get_by_text("Применить", exact=True).click()
    assert res.value.ok
    expect(choices).not_to_be_attached()
    replacement = dish.inner_text()
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    first = page.locator("#period").inner_text()
    page.reload()
    page.locator("#tabs button").nth(6).click()
    expect(page.locator("#menu .link").first).to_have_text(replacement)
    page.get_by_text("Покупки", exact=True).click()
    page.get_by_text("Куплено", exact=True).first.click()
    expect(page.locator("#status")).to_contain_text("Покупки добавлены")
    page.locator("#buy").click()
    expect(page.locator("#buy")).to_be_disabled()
    expect(page.locator("#close")).to_be_disabled()
    expect(page.locator("#closeReason")).to_contain_text("29.12.2026")
    WeekClock.offset = 7
    page.reload()
    page.get_by_text("Покупки", exact=True).click()
    expect(page.locator("#buy")).to_be_disabled()
    expect(page.locator("#close")).to_be_enabled()
    page.locator("#close").click()
    expect(page.locator("#status")).to_contain_text("Расход учтён")
    page.locator("#people button").last.click()
    page.locator("#batch").fill("150")
    page.locator("#share").fill("0.1")
    page.locator("#generate").click()
    expect(page.locator("#menu .macro b")).to_have_count(1)
    expect(page.locator("#period")).not_to_have_text(first)
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    second = page.locator("#period").inner_text()
    page.reload()
    expect(page.locator("#period")).to_have_text(second)
    expect(page.locator("#menu .macro b")).to_have_count(1)
    for i in range(7):
        page.locator("#tabs button").nth(i).click()
        expect(page.locator("#menu article")).to_have_count(3)
    page.get_by_text("Покупки", exact=True).click()
    expect(page.locator("#list .row").first).to_be_visible()
    expect(page.locator("#period")).to_have_text("Неделя с 30.12.2026")
    page.locator("#buy").click()
    expect(page.locator("#buy")).to_be_disabled()
    WeekClock.offset = 13
    page.reload()
    page.get_by_text("Покупки", exact=True).click()
    expect(page.locator("#buy")).to_be_disabled()
    page.locator("#close").click()
    expect(page.locator("#status")).to_contain_text("Расход учтён")
    expect(page.locator("#start")).to_have_value("2027-01-06")
    assert not errors, errors
    print(first, "→", second, "→ 06.01.2027", replacement)


def pc1_scenario(page, url, app):
    """Use the real existing UI after the two legacy weeks are closed."""
    from decimal import Decimal
    from uuid import UUID
    from app.persistence.sqlalchemy_core.family_week import Session
    from app.persistence.sqlalchemy_core.household_uow import SqlAlchemyHouseholdUnitOfWork, SqlAlchemyHouseholdReadScope
    from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope
    from app.services.households import HouseholdService

    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url)
    expect(page.locator("#start")).to_have_value("2027-01-06")
    page.locator("#reference-mode").click()
    page.locator("#person").click()
    for i, (sex, height, weight) in enumerate((("male", "180", "80"), ("female", "165", "60"))):
        row = page.locator("#people .person").nth(i)
        row.get_by_label("Имя", exact=True).fill("Synthetic")
        row.get_by_label("Дата рождения").fill("1987-01-04")
        row.get_by_label("Пол для расчёта").select_option(sex)
        row.get_by_label("Рост, см").fill(height)
        row.get_by_label("Вес, кг").fill(weight)
        row.get_by_label("Активность", exact=True).select_option("inactive")
        row.get_by_label("Цель", exact=True).select_option("maintain")
        row.get_by_role("checkbox").check()
        expect(row.get_by_label("Ккал", exact=True)).to_be_hidden()
    generate_with_metrics(page, "pc1-mobile-reference", ("reference", "reference"))
    expect(page.locator("#tabs button")).to_have_count(8)
    expect(page.get_by_text("Расчётный ориентир на день", exact=False)).to_have_count(2)
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    page.reload()
    expect(page.get_by_text("Расчётный ориентир на день", exact=False)).to_have_count(2)
    page.locator("#settings summary").click()
    page.get_by_label("Вес, кг", exact=True).first.fill("90")
    page.locator("#generate").click()
    expect(page.locator("#menu .macro")).to_contain_text("2 758,87")
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    # Record actual purchases, then simulate an external canonical member change.
    page.get_by_text("Покупки", exact=True).click()
    page.locator("#buy").click()
    expect(page.locator("#buy")).to_be_disabled()
    WeekClock.offset = 17
    engine = app.state.store.engine
    with SqlAlchemyReadOnlyScope(engine) as scope:
        hid = Session(scope.adapter_connection, load_week=False).h
    service = HouseholdService(lambda: SqlAlchemyHouseholdUnitOfWork(engine),
                               lambda: SqlAlchemyHouseholdReadScope(engine),
                               clock=lambda: WeekClock.now(timezone.utc))
    state = app.state.store.read()
    service.update_household_member(hid, UUID(state["family"]["people"][0]["member_id"]), {"active": False})
    page.reload()
    expect(page.locator("#held-week")).to_be_visible()
    expect(page.locator("#workspace")).to_be_hidden()
    # The test confirms a synthetic actual use for one lot, unchanged for others.
    held = app.state.store.read()["held_week"]
    entries = page.locator("#held-week article")
    expect(entries).to_have_count(len(held["lots"]))
    for i, lot in enumerate(held["lots"]):
        row = entries.nth(i)
        if i == 0 and lot["quantity"] > 0:
            row.get_by_label("Сверка").select_option("consumption")
            row.locator("input[type=number]").fill(str(min(Decimal(1), lot["quantity"])))
        else:
            row.get_by_label("Сверка").select_option("unchanged")
    page.get_by_text("Завершить прерванную неделю и сверить остатки", exact=True).click()
    expect(page.locator("#start")).to_have_value("2027-01-13")
    expect(page.locator("#held-week")).to_contain_text("Остатки сверены")
    expect(page.locator("#workspace")).to_be_hidden()
    # The inactive participant is explicitly removed from the future roster only.
    page.locator("#people .person").first.get_by_text("Убрать", exact=True).click()
    page.locator("#generate").click()
    expect(page.locator("#menu .macro b")).to_have_count(1)
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    page.reload()
    expect(page.locator("#period")).to_have_text("Неделя с 13.01.2027")
    # Reference mode must not silently fall back after withdrawal of applicability.
    page.locator("#settings summary").click()
    row = page.locator("#people .person").first
    row.get_by_role("checkbox").uncheck()
    with page.expect_response("**/family-api/preview") as denied:
        page.locator("#generate").click()
    assert denied.value.status == 409, denied.value.text()
    expect(page.locator("#status")).to_contain_text("Подтвердите применимость ориентиров")
    expect(page.locator("#workspace")).to_be_hidden()
    expect(row.get_by_label("Ориентиры питания", exact=True)).to_have_value("reference")
    expect(row.get_by_label("Ккал", exact=True)).to_be_hidden()
    # Even an explicitly confirmed but unsupported synthetic goal cannot authorize an estimate.
    row.get_by_label("Цель", exact=True).select_option("lose_weight")
    row.get_by_role("checkbox").check()
    with page.expect_response("**/family-api/preview") as denied:
        page.locator("#generate").click()
    assert denied.value.status == 409, denied.value.text()
    expect(page.locator("#status")).to_contain_text("Автоматический ориентир для этой цели пока недоступен")
    expect(page.locator("#workspace")).to_be_hidden()
    # Only the user's explicit selection activates the manual point objective.
    row.get_by_label("Ориентиры питания", exact=True).select_option("manual")
    kcal = row.get_by_label("Ккал", exact=True)
    expect(kcal).to_be_visible()
    kcal.fill("1900")
    manual = generate_with_metrics(page, "pc1-mobile-manual-fallback", ("manual",))
    target = manual["plan"]["targets"][0]
    assert target["status"] == "MANUAL"
    assert target["reference"] is None and target["confirmation"] is None
    assert Decimal(target["objectives"][0]["lower"]) == Decimal(1900)
    assert target["objectives"][1:] == [None] * 3
    expect(page.get_by_text("Расчётный ориентир на день", exact=False)).to_have_count(0)
    expect(page.locator("#menu .macro")).to_contain_text("1 900 ккал")
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    page.reload()
    expect(page.locator("#period")).to_have_text("Неделя с 13.01.2027")
    expect(page.locator("#menu .macro")).to_contain_text("1 900 ккал")
    page.locator("#settings summary").click()
    expect(row.get_by_label("Ориентиры питания", exact=True)).to_have_value("manual")
    assert Decimal(row.get_by_label("Ккал", exact=True).input_value()) == Decimal(1900)
    print("PC1 mobile: unconfirmed context and unsupported goal rejected; explicit manual saved/reloaded")
    assert not errors, errors
    print("PC1 browser: automatic targets, edit, settlement, next week")


def pc1_desktop_scenario(page, url):
    """Real family PC1 desktop UI, not the separate Consumer PWA smoke."""
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    assert page.viewport_size == {"width": 1440, "height": 900}
    page.goto(url)
    expect(page.locator("#period")).to_have_text("Неделя с 13.01.2027")
    expect(page.locator("#workspace")).to_be_visible()
    expect(page.locator("#menu .macro")).to_contain_text("1 900 ккал")
    page.locator("#settings summary").click()
    row = page.locator("#people .person").first
    expect(row.get_by_label("Ориентиры питания", exact=True)).to_have_value("manual")
    row.get_by_label("Цель", exact=True).select_option("maintain")
    row.get_by_label("Ориентиры питания", exact=True).select_option("reference")
    expect(row.get_by_role("checkbox")).not_to_be_checked()
    row.get_by_role("checkbox").check()
    expect(row.get_by_label("Ккал", exact=True)).to_be_hidden()
    generate_with_metrics(page, "pc1-desktop-reference", ("reference",))
    expect(page.get_by_text("Расчётный ориентир на день", exact=False)).to_have_count(1)
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    page.reload()
    expect(page.locator("#period")).to_have_text("Неделя с 13.01.2027")
    expect(page.get_by_text("Расчётный ориентир на день", exact=False)).to_have_count(1)
    page.get_by_text("Покупки", exact=True).click()
    expect(page.locator("#list .row").first).to_be_visible()
    assert not errors, errors
    print("PC1 desktop: 1440x900, saved manual mode, explicit reference re-entry, generate/save/reload/shopping PASS")


def pc2_automatic_components(page, generated, *, remove):
    """Start with B's side, then add and switch only A's drink."""
    breakfast = page.locator("#menu article").first
    options = generated["joint_alternatives"][0]
    drinks = page.evaluate("""() => Object.values(cards).filter(
        c => ["SR28-01102-250","SR28-01077-244"].includes(c.ref))""")
    assert len(drinks) == 2
    side_ids = page.evaluate("() => Object.values(cards).filter(c => c.role==='side').map(c => c.id)")
    first, second = drinks
    # Match the entire prefix, not merely a recipe or a side ID.
    base_index, added, switched = next(
        (i, a, b) for i, m in enumerate(options)
        if len(m) == 2 and m[1]["id"] in side_ids and m[1]["sizes"] == ["0", "1"]
        for a, one in enumerate(options) if one[:-1] == m and one[-1]["id"] == first["id"]
        and one[-1]["sizes"] == ["1", "0"]
        for b, two in enumerate(options) if two[:-1] == m and two[-1]["id"] == second["id"]
        and two[-1]["sizes"] == ["1", "0"]
    )
    whole = breakfast.get_by_text("Изменить весь приём", exact=True)
    choice = breakfast.get_by_label("Подтверждённое сочетание")
    if not choice.is_visible():
        whole.click()
    choice.select_option(str(base_index))
    base = preview_after(page, breakfast.get_by_text("Применить сочетание", exact=True).click)
    assert base["plan"]["meals"][0] == options[base_index]
    expect(choice).to_have_count(0)

    def needs(data):
        return {r["stock"]: (Decimal(r["need"]), Decimal(r["buy"])) for r in data["result"]["shopping"]}

    def check(data, index, drink):
        assert data["plan"]["meals"] == [options[index], *base["plan"]["meals"][1:]]
        for period in ("week", "days"):
            before, after = base["result"][period], data["result"][period]
            if period == "days":
                assert before[1:] == after[1:]
                before, after = before[0], after[0]
            assert before[1] == after[1]
            assert [Decimal(y) - Decimal(x) for x, y in zip(before[0], after[0], strict=True)] == [
                Decimal(v) for v in drink["macros"]
            ]
        expected = needs(base)
        line, = drink["lines"]
        extra = Decimal(line["buy"])
        need, buy = expected.get(line["stock"], (0, 0))
        expected[line["stock"]] = (need + extra, buy + extra)
        assert not data["result"]["unknown"] and needs(data) == expected

    add = breakfast.get_by_text("+ Дополнение", exact=True)
    add.click()
    breakfast.get_by_text("Отмена", exact=True).click()
    expect(add).to_be_visible()
    add.click()
    field = breakfast.get_by_label("Дополнительное блюдо")
    field.select_option(str(added))
    label = field.locator("option:checked").inner_text().split(" · Итого")[0]
    a, b = base["plan"]["people"]
    assert first["title"] in label and a["name"] + " × 1" in label and b["name"] + " ×" not in label
    expect(breakfast.locator("p[aria-live]")).to_contain_text(label)
    assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
    check(preview_after(page, breakfast.get_by_text("Добавить", exact=True).click), added, first)
    row = breakfast.locator(".row").nth(2)
    row.get_by_text("Заменить", exact=True).click()
    field = row.get_by_label("Блюдо на замену")
    indices = field.locator("option").evaluate_all("opts => opts.map(opt => Number(opt.value))")
    assert switched in indices
    for i in indices:
        assert options[i][:-1] == options[base_index] and options[i][-1]["sizes"] == ["1", "0"]
        assert options[i][-1]["id"] != first["id"]
    field.select_option(str(switched))
    expect(row.locator("p[aria-live]")).to_contain_text(second["title"])
    assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
    check(preview_after(page, row.get_by_text("Применить", exact=True).click), switched, second)
    if remove:
        restored = preview_after(page, row.get_by_text("Убрать", exact=True).click)
        assert restored["plan"]["meals"] == base["plan"]["meals"]
        assert restored["result"] == base["result"]
    print("PC2 automatic components: B side retained, A drink added/replaced, macros and Shopping PASS")
    if not remove:
        return lambda data: check(data, switched, second)


def pc2_scenario(page, url, app):
    """Dated manual fallback and actual participant scopes after PC1 close."""
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url)
    page.get_by_text("Покупки", exact=True).click()
    if page.locator("#buy").is_enabled():
        page.locator("#buy").click()
        expect(page.locator("#buy")).to_be_disabled()
    WeekClock.offset = 27  # 19 January, last day of the saved PC1 week.
    page.reload()
    page.get_by_text("Покупки", exact=True).click()
    expect(page.locator("#close")).to_be_enabled()
    page.locator("#close").click()
    expect(page.locator("#start")).to_have_value("2027-01-20")
    page.locator("#dated-mode").click()
    rows = page.locator("#people .person")
    first = rows.first.locator(".schedule-editor")
    first.locator("summary").first.click()
    first.get_by_label("Расписание", exact=True).select_option(label="Три основных приёма пищи")
    page.locator("#person").click()
    second = rows.last
    second.get_by_label("Имя", exact=True).fill("Synthetic PC2")
    second.get_by_label("Дата рождения").fill("1987-01-04")
    second.get_by_label("Пол для расчёта").select_option("male")
    second.get_by_label("Рост, см").fill("180")
    second.get_by_label("Вес, кг").fill("80")
    second.get_by_label("Активность", exact=True).select_option("inactive")
    second.get_by_label("Цель", exact=True).select_option("maintain")
    second.get_by_role("checkbox").check()
    custom = second.locator(".schedule-editor")
    custom.locator("summary").first.click()
    custom.get_by_label("Расписание", exact=True).select_option("custom")
    monday = custom.locator("details").first
    monday.locator("summary").click()
    monday.get_by_label("Доля энергии (0–1)").first.fill("0.4")
    monday.get_by_text("+ Приём пищи", exact=True).click()
    monday.get_by_label("Доля энергии (0–1)").last.fill("0.5")
    custom.get_by_text("Повторить понедельник во все дни", exact=True).click()
    page.locator("#serving-mode").select_option("automatic")
    rows.first.get_by_label("Исключить").fill("яйцо")
    with page.expect_response("**/family-api/preview") as denied:
        page.locator("#generate").click()
    assert denied.value.status == 409, denied.value.text()
    expect(page.locator("#status")).to_contain_text("подтверждённых вариантов количеств")
    rows.first.get_by_label("Исключить").fill("")
    started = perf_counter()
    with page.expect_response("**/family-api/preview") as actual:
        page.locator("#generate").click()
    assert actual.value.ok, actual.value.text()
    automatic = actual.value.json()["plan"]
    assert automatic["serving_mode"] == "automatic" and len(automatic["trace"]["selected_offers"]) == 21
    expect(page.locator("#menu article")).to_have_count(3)
    expect(page.locator("#menu")).to_contain_text("Порции по исходным картам")
    print("PC2 automatic 3/2 generation ms", round((perf_counter()-started)*1000,1))
    assert all(Decimal(c["sizes"][1]) == 0 for e, meal in
               zip(automatic["schedule"]["events"], automatic["meals"], strict=True)
               if e["role"] == "LUNCH" for c in meal)
    breakfast = page.locator("#menu article").first
    mass_summary = breakfast.locator("p").filter(has_text="Всего с напитками")
    expect(mass_summary).to_be_visible()
    expect(page.locator("#menu option")).to_have_count(0)
    whole = breakfast.get_by_text("Изменить весь приём", exact=True)
    whole.click()
    choice = breakfast.get_by_label("Подтверждённое сочетание")
    replacement = "1" if choice.input_value() == "0" else "0"
    label = choice.locator("option").nth(int(replacement)).inner_text()
    assert " г · " in label
    choice.select_option(replacement)
    with page.expect_response("**/family-api/preview") as edited:
        breakfast.get_by_text("Применить сочетание", exact=True).click()
    assert edited.value.ok, edited.value.text()
    assert edited.value.json()["plan"]["meals"][0] != automatic["meals"][0]
    page.wait_for_function("() => !busy")
    whole.click()
    expect(choice).to_have_value(replacement)
    selected = edited.value.json()["joint_grams"][0][int(replacement)]
    for grams in selected:
        expect(mass_summary).to_contain_text(f"{grams} г")
    pc2_automatic_components(page, edited.value.json(), remove=True)
    page.locator("#settings summary").first.click()
    page.locator("#serving-mode").select_option("manual")
    started = perf_counter()
    with page.expect_response("**/family-api/preview") as result:
        page.locator("#generate").click()
    assert result.value.ok, result.value.text()
    plan = result.value.json()["plan"]
    assert plan["schema_version"] == 3 and plan["serving_mode"] == "manual"
    assert all(t["mode"] == "reference" for t in plan["targets"])
    assert all(Decimal(c["sizes"][1]) == 0 for e, meal in zip(plan["schedule"]["events"], plan["meals"], strict=True) if e["role"] == "LUNCH" for c in meal)
    expect(page.locator("#menu article")).to_have_count(3)
    print("PC2 manual dated generation ms", round((perf_counter()-started)*1000,1))
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    page.reload()
    expect(page.locator("#period")).to_have_text("Неделя с 20.01.2027")
    expect(page.locator("#menu article")).to_have_count(3)
    page.get_by_text("Покупки", exact=True).click()
    expect(page.locator("#list .row").first).to_be_visible()
    assert not errors, errors
    print("PC2 browser: canonical programme, custom 3/2, explicit manual fallback, save/reload/shopping PASS")


def pc2_independent_drafts(page):
    """Real v3 commits with concurrent profile and deferred schedule drafts."""
    first = page.locator("#people .person").first
    preference = first.get_by_label("Предпочитаю", exact=True)
    editor = first.locator(".schedule-editor")
    kind = editor.get_by_label("Расписание", exact=True)
    monday = editor.locator("details").first
    share = monday.get_by_label("Доля энергии (0–1)").first

    def change_share(value):
        if page.locator("#settings").get_attribute("open") is None:
            page.locator("#settings summary").first.click()
        editor.locator("summary").first.click()
        kind.select_option("custom")
        monday.locator("summary").click()
        share.fill(value)

    def save_week():
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Неделя сохранена")

    # Schedule first. No staged preference may leak into the schedule request.
    change_share("0.31")
    previous = preference.input_value()
    preference.fill("рис")
    with page.expect_response("**/family-api/state") as scheduled:
        page.locator("#save-schedule").click()
    expect(page.locator("#status")).to_contain_text("Изменения профиля ещё не сохранены")
    accepted = scheduled.value.json()["family"]["people"][0]
    assert accepted["like"] == previous
    assert Decimal(accepted["schedule"]["weekdays"][0][0]["share"]) == Decimal(".31")
    expect(preference).to_have_value("рис")
    expect(page.locator("#workspace")).to_be_hidden()
    with page.expect_response("**/family-api/preview") as generated:
        page.locator("#generate").click()
    assert generated.value.ok, generated.value.text()
    assert generated.value.json()["family"]["people"][0]["like"] == "рис"
    expect(page.locator("#menu article")).to_have_count(3)
    save_week()

    # Profile first. Even an invalid share is independent of profile validation.
    change_share("1.2")
    preference.fill("курица")
    with page.expect_response("**/family-api/preview") as profile:
        page.locator("#generate").click()
    assert profile.value.ok, profile.value.text()
    expect(page.locator("#status")).to_contain_text("Расписание следующей недели ещё не сохранено")
    expect(kind).to_have_value("custom")
    expect(share).to_have_value("1.2")
    candidate = profile.value.json()
    person = candidate["family"]["people"][0]
    assert person["like"] == "курица" and person["member_id"] == accepted["member_id"]
    assert person["schedule"]["token"] == accepted["schedule"]["token"]
    page.locator("#save-schedule").click()
    expect(page.locator("#status")).to_contain_text("положительные доли")
    share.fill("0.32")
    with page.expect_response("**/family-api/preview") as refreshed:
        page.locator("#save-schedule").click()
    assert refreshed.value.ok, refreshed.value.text()
    assert refreshed.value.json()["plan"]["meals"] == candidate["plan"]["meals"]
    expect(page.locator("#status")).to_have_text("Расписание сохранено для следующей недели.")
    expect(page.locator("#save")).to_be_enabled()
    save_week()

    # Buying the open week must not clear, or silently accept, another draft.
    change_share("0.33")
    page.get_by_text("Покупки", exact=True).click()
    expect(page.locator("#buy")).to_be_enabled()
    with page.expect_response("**/family-api/state") as purchased:
        page.locator("#buy").click()
    expect(page.locator("#status")).to_have_text("Покупки добавлены в остатки")
    expect(share).to_have_value("0.33")
    unchanged = purchased.value.json()["family"]["people"][0]["schedule"]
    assert Decimal(unchanged["weekdays"][0][0]["share"]) == Decimal(".32")
    with page.expect_response("**/family-api/state") as saved:
        page.locator("#save-schedule").click()
    expect(page.locator("#status")).to_have_text("Расписание сохранено для следующей недели.")
    updated = saved.value.json()["family"]["people"][0]
    assert updated["like"] == "курица" and updated["member_id"] == person["member_id"]
    assert Decimal(updated["schedule"]["weekdays"][0][0]["share"]) == Decimal(".33")
    expect(page.locator("#buy")).to_be_disabled()
    print("PC2 independent drafts: schedule first, profile first, purchase, preserved preview PASS")


def pc2_desktop_scenario(page, url):
    """The actual v3 family workspace, with deferred schedule and next week."""
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("dialog", lambda dialog: dialog.accept())
    assert page.viewport_size == {"width": 1440, "height": 900}
    page.goto(url)
    expect(page.locator("#period")).to_have_text("Неделя с 20.01.2027")
    expect(page.locator("#menu article")).to_have_count(3)
    if page.locator("#settings").get_attribute("open") is None:
        page.locator("#settings summary").first.click()
    editor = page.locator("#people .person .schedule-editor").first
    editor.locator("summary").first.click()
    editor.get_by_label("Расписание", exact=True).select_option("custom")
    monday = editor.locator("details").first
    monday.locator("summary").click()
    monday.get_by_text("Убрать приём", exact=True).nth(1).click()
    editor.get_by_text("Повторить понедельник во все дни", exact=True).click()
    page.locator("#save-schedule").click()
    expect(page.locator("#status")).to_have_text("Расписание сохранено для следующей недели.")
    expect(page.locator("#schedule-notice")).to_be_visible()
    expect(page.locator("#menu article")).to_have_count(3)
    page.get_by_text("Завершить текущую неделю досрочно", exact=True).click()
    expect(page.get_by_text("Завершить прерванную неделю и сверить остатки", exact=True)).to_be_visible()
    page.get_by_text("Отменить досрочное завершение", exact=True).click()
    expect(page.locator("#period")).to_have_text("Неделя с 20.01.2027")
    pc2_independent_drafts(page)
    WeekClock.offset = 34  # 26 January, last day of the saved PC2 week.
    page.reload()
    page.get_by_text("Покупки", exact=True).click()
    expect(page.locator("#close")).to_be_enabled()
    page.locator("#close").click()
    expect(page.locator("#start")).to_have_value("2027-01-27")
    started = perf_counter()
    with page.expect_response("**/family-api/preview") as result:
        page.locator("#generate").click()
    assert result.value.ok, result.value.text()
    plan = result.value.json()["plan"]
    assert plan["schema_version"] == 3 and plan["serving_mode"] == "manual"
    assert all(e["role"] != "LUNCH" for e in plan["schedule"]["events"])
    expect(page.locator("#menu article")).to_have_count(2)
    print("PC2 desktop manual dated generation ms", round((perf_counter()-started)*1000,1))
    page.locator("#settings summary").first.click()
    page.locator("#serving-mode").select_option("automatic")
    with page.expect_response("**/family-api/preview") as generated:
        page.locator("#generate").click()
    assert generated.value.ok, generated.value.text()
    assert len(generated.value.json()["plan"]["trace"]["selected_offers"]) == 14
    page.wait_for_function("() => !busy")
    check_saved = pc2_automatic_components(page, generated.value.json(), remove=False)
    expect(page.locator("#menu")).to_contain_text("Порции по исходным картам")
    page.locator("#save").click()
    expect(page.locator("#status")).to_have_text("Неделя сохранена")
    with page.expect_response("**/family-api/state") as reopened:
        page.reload()
    check_saved(reopened.value.json())
    expect(page.locator("#menu")).to_contain_text("Порции по исходным картам сохранены")
    expect(page.locator("#period")).to_have_text("Неделя с 27.01.2027")
    expect(page.locator("#menu article")).to_have_count(2)
    assert not errors, errors
    expect(page.locator("#menu")).to_contain_text("Порции по исходным картам")
    pc2_decimal_reopen(page, url, reopened.value.json())
    print("PC2 desktop: automatic save/reload, deferred schedule, cancel settlement, purchases/normal close/next week PASS")


def pc2_decimal_reopen(page, url, data):
    """The API can persist 1.000 while the corresponding offer uses 1."""
    from uuid import uuid4

    plan = {key: data["plan"][key] for key in ("schema_version", "token", "meals")}
    assert Decimal(plan["meals"][0][0]["sizes"][0]) == 1
    plan["meals"][0][0]["sizes"][0] = "1.000"
    response = page.request.post(
        url.removesuffix("family/") + "family-api/commit", headers={"X-Family-Week": "1"},
        data={"action": "save", "schema_version": 3, "key": str(uuid4()), "revision": data["revision"], "plan": plan},
    )
    assert response.ok, response.text()
    with page.expect_response("**/family-api/state") as restored:
        page.reload()
    assert restored.value.json()["plan"]["meals"][0] == plan["meals"][0]
    breakfast = page.locator("#menu article").first
    expect(breakfast.get_by_text("Всего с напитками", exact=False)).to_be_visible()
    expect(breakfast.locator(".row").nth(2).get_by_text("Убрать", exact=True)).to_be_visible()


def preview_after(page, action):
    with page.expect_response("**/family-api/preview") as pending:
        action()
    response = pending.value
    assert response.ok, response.text()
    # Wait for the application to render and unlock the next edit, too.
    page.wait_for_function("() => !busy")
    return response.json()


def pc2_optional_scenario(page, url):
    """Two home diners. Only A gets the optional side, even across a change of units."""
    from uuid import uuid4

    page.on("dialog", lambda d: d.accept("0.25") if d.type == "prompt" else d.accept())
    headers = {"X-Family-Week": "1"}
    api = url.removesuffix("family/") + "family-api/"
    day = [{"role": "BREAKFAST", "share": ".3"}, {"role": "LUNCH", "share": ".35"},
           {"role": "DINNER", "share": ".25"}]
    people = [
        {"name": name, "servings": "1", "mode": "reference", "confirm": True, "birth_date": "1987-01-04",
         "sex": sex, "height_cm": height, "weight_kg": weight, "activity_level": "inactive", "goal": "maintain",
         "schedule": {"kind": "custom", "weekdays": [day] * 7}}
        for name, sex, height, weight in [("A", "male", "180", "80"), ("B", "female", "165", "60")]
    ]
    state = page.request.get(api + "state", headers=headers).json()
    response = page.request.post(api + "commit", headers=headers, data={
        "action": "profile", "schema_version": 3, "key": str(uuid4()), "revision": state["revision"],
        "family": {"schema_version": 3, "people": people, "start": state["today"], "serving_mode": "manual"},
    })
    assert response.ok, response.text()
    cards = state["cards"]
    main, = [c for c in cards.values() if c["ref"] == "vegetable-wrap"]
    portion, = [c for c in cards.values() if c["ref"] == "SR28-11674-173"]
    batch, = [c for c in cards.values() if c["ref"] == "USSR82-324" and c["variant"] == "I · Картофель"
              and c["lines"][0]["buy"] == "160"]
    page.goto(url)
    expect(page.locator("#people .person")).to_have_count(2)
    generated = preview_after(page, page.locator("#generate").click)
    lunch = page.locator("#menu article").nth(1)
    expect(lunch.locator("h2")).to_have_text("Обед")

    def replace(position, card):
        row = lunch.locator(".row").nth(position)
        row.get_by_text("Заменить", exact=True).click()
        row.get_by_label("Блюдо", exact=True).select_option(card["id"])
        return preview_after(page, row.get_by_text("Применить", exact=True).click)

    def save_reload():
        page.locator("#save").click()
        expect(page.locator("#status")).to_have_text("Неделя сохранена")
        with page.expect_response("**/family-api/state") as loaded:
            page.reload()
        expect(lunch.locator("h2")).to_have_text("Обед")
        return loaded.value.json()

    for _ in generated["plan"]["meals"][1][1:]:
        preview_after(page, lunch.get_by_text("Убрать", exact=True).last.click)
    base = replace(0, main)["result"]

    def shopping(result):
        return {r["stock"]: (Decimal(r["need"]), Decimal(r["buy"])) for r in result["shopping"]}

    def amounts(values):
        return [Decimal(x) if x is not None else None for x in values]

    def check(data, side, sizes):
        meal = data["plan"]["meals"][1]
        assert [x["id"] for x in meal] == [main["id"], side["id"]]
        assert amounts(meal[1]["sizes"]) == sizes, meal[1]
        result = data["result"]
        expected = shopping(base)
        line, = side["lines"]
        assert line["stock"] not in expected
        need = Decimal(line["buy"]) * sum(sizes)
        expected[line["stock"]] = (need, need)
        assert not result["unknown"] and shopping(result) == expected
        for i, size in enumerate(sizes):
            extra = [v * size if v is not None else None for v in amounts(side["macros"])] if size else [0] * 4
            for original, actual in (
                (main["macros"], result["events"][1]["members"][i]["nutrients"]),
                (base["days"][0][i], result["days"][0][i]),
                (base["week"][i], result["week"][i]),
            ):
                assert amounts(actual) == [v + x if x is not None else None
                                          for v, x in zip(amounts(original), extra, strict=True)]

    lunch.get_by_text("+ Дополнение", exact=True).click()
    lunch.get_by_label("Дополнительное блюдо").select_option(portion["id"])
    check(preview_after(page, lunch.get_by_text("Добавить", exact=True).click), portion, [1, 1])
    second = lunch.locator(".portions").nth(1).locator("input").last
    second.fill("0")
    check(preview_after(page, second.blur), portion, [1, 0])
    # Both diners attend. The batch card has known demand but no published macros.
    assert batch["macros"] == [None] * 4
    quarter = [Decimal(".25"), 0]
    check(replace(1, batch), batch, quarter)
    check(save_reload(), batch, quarter)
    page.set_viewport_size({"width": 1440, "height": 900})
    check(replace(1, portion), portion, [1, 0])
    check(save_reload(), portion, [1, 0])
    expect(second).to_have_value("0")
    second.fill("1")
    check(preview_after(page, second.blur), portion, [1, 1])
    removed = preview_after(page, lunch.get_by_text("Убрать", exact=True).click)
    for data in (removed, save_reload()):
        assert len(data["plan"]["meals"][1]) == 1
        assert data["result"]["week"] == base["week"] and shopping(data["result"]) == shopping(base)
    print("PC2 side: add, A only, portion to batch and back, save/reload, explicit B, remove, macros and Shopping PASS")


def pc2_early_scenario(page, app):
    """Settle an actual purchase mid-week. Two changes, all other lots untouched."""
    from app.persistence.sqlalchemy_core.family_pc1 import session_for
    from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope

    def balances():
        with SqlAlchemyReadOnlyScope(app.state.store.engine) as scope:
            lots = session_for(scope.adapter_connection).settlement_lots()
            return {str(key): lot.quantity for key, (_, lot) in lots.items()}

    page.get_by_text("Покупки", exact=True).click()
    page.locator("#buy").click()
    expect(page.locator("#status")).to_have_text("Покупки добавлены в остатки")
    expected = balances()
    WeekClock.offset = 16  # 8 January, only two days elapsed.
    page.reload()
    expect(page.locator("#period")).to_have_text("Неделя с 06.01.2027")
    page.locator("#settings summary").first.click()
    editors = page.locator(".schedule-editor")
    expect(editors).to_have_count(2)
    for editor in editors.all():
        editor.locator("summary").first.click()
        editor.get_by_label("Расписание", exact=True).select_option("custom")
        monday = editor.locator("details").first
        monday.locator("summary").click()
        monday.get_by_text("Убрать приём", exact=True).nth(1).click()
        editor.get_by_text("Повторить понедельник во все дни", exact=True).click()
    page.locator("#save-schedule").click()
    expect(page.locator("#status")).to_have_text("Расписание сохранено для следующей недели.")
    pending = app.state.store.read()["schedule_settlement"]
    page.get_by_text("Завершить текущую неделю досрочно", exact=True).click()
    entries = page.locator("#held-week article")
    lots = pending["lots"]
    expect(entries).to_have_count(len(lots))
    assert {lot["lot_id"]: Decimal(lot["quantity"]) for lot in lots} == expected
    changes = [lot["lot_id"] for lot in lots if Decimal(lot["quantity"]) > 3][:2]
    assert len(changes) == 2 and len(lots) > 2
    for i, lot in enumerate(lots):
        row = entries.nth(i)
        kind = row.get_by_label("Сверка")
        key = lot["lot_id"]
        if key == changes[0]:
            kind.select_option("consumption")
            row.locator("input").fill("1")
            expected[key] -= 1
        elif key == changes[1]:
            kind.select_option("count")
            expected[key] -= 2
            row.locator("input").fill(str(expected[key]))
        else:
            kind.select_option("unchanged")
    with page.expect_response("**/family-api/commit") as submitted:
        page.get_by_text("Завершить прерванную неделю и сверить остатки", exact=True).click()
    assert submitted.value.ok, submitted.value.text()
    receipt = submitted.value.json()["settled_held"]
    assert receipt["reason"] == "SCHEDULE_CHANGE_REQUESTED"
    assert receipt["plan_digest"] == pending["plan_digest"] and len(receipt["movement_ids"]) == 2
    expect(page.locator("#start")).to_have_value("2027-01-13")
    page.reload()
    expect(page.locator("#held-week")).to_contain_text("Остатки сверены")
    expect(page.locator("#workspace")).to_be_hidden()
    assert balances() == expected
    plan = preview_after(page, page.locator("#generate").click)["plan"]
    assert plan["start"] == "2027-01-13"
    assert [e["role"] for e in plan["schedule"]["events"]] == ["BREAKFAST", "DINNER"] * 7
    expect(page.locator("#menu article")).to_have_count(2)
    assert balances() == expected
    print("PC2 early settlement: consumption, count, unchanged lots, reload, next schedule PASS", len(lots))


@contextmanager
def running_week():
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        src = os.getenv("FAMILY_TEST_SOURCES")
        app = build(Path(tmp) / "week.db", Path(src) if src else None)
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}/family/"
        server = uvicorn.Server(uvicorn.Config(app, access_log=False, proxy_headers=False))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                sleep(.05)
            yield app, url
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        with patch("app.persistence.sqlalchemy_core.family_week.datetime", WeekClock):
            with running_week() as (app, url):
                scenario(browser.new_page(viewport={"width": 390, "height": 844}), url)
                pc1_scenario(browser.new_page(viewport={"width": 390, "height": 844}), url, app)
                pc1_desktop_scenario(browser.new_page(viewport={"width": 1440, "height": 900}), url)
                pc2_scenario(browser.new_page(viewport={"width": 390, "height": 844}), url, app)
                pc2_desktop_scenario(browser.new_page(viewport={"width": 1440, "height": 900}), url)
            # Keep normal close and early reconciliation on separate, fresh databases.
            WeekClock.offset = 14
            with running_week() as (app, url):
                page = browser.new_page(viewport={"width": 390, "height": 844})
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                pc2_optional_scenario(page, url)
                pc2_early_scenario(page, app)
                assert not errors, errors
        browser.close()
