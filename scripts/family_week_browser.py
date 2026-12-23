"""Real loopback HTTP, UI controls and a private empty database. No route mocks."""
import os
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep

from playwright.sync_api import expect, sync_playwright

expect.set_options(timeout=12000)
import uvicorn

from app.family_web import build


def scenario(page, url):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url)
    expect(page.locator("#catalogueTitle")).to_contain_text("вариантов")
    page.set_default_timeout(12000)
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
    page.get_by_label("Исключить").last.fill("рыба")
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
    assert not errors, errors
    print(first, "→", page.locator("#period").inner_text(), replacement)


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
            scenario(browser.new_page(viewport={"width": 390, "height": 844}), url)
            browser.close()
        finally:
            server.should_exit = True
            thread.join(10)
