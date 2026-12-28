"""Real loopback HTTP, UI controls and a private empty database. No route mocks."""
from datetime import datetime, timedelta, timezone
import os
from unittest.mock import patch
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep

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
    page.locator("#generate").click()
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
    page.locator("#generate").click()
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
    assert not errors, errors
    print("PC1 browser: automatic targets, edit, settlement, next week")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, socket.socket() as sock, sync_playwright() as pw:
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
            browser = pw.chromium.launch()
            with patch("app.persistence.sqlalchemy_core.family_week.datetime", WeekClock):
                scenario(browser.new_page(viewport={"width": 390, "height": 844}), url)
                pc1_scenario(browser.new_page(viewport={"width": 390, "height": 844}), url, app)
            browser.close()
        finally:
            server.should_exit = True
            thread.join(10)
