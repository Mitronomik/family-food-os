import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

const backend = "http://127.0.0.1:8000";
const controls = backend + "/__e2e/pantry";
const first = "11111111-1111-4111-8111-111111111111";
const second = "22222222-2222-4222-8222-222222222222";
const empty = "33333333-3333-4333-8333-333333333333";
const pantryPage = (id: string) => "/?household=" + id + "&view=pantry";
const stockPath = (id: string) => "/api/households/" + id + "/pantry/items";
const foodPath = (id: string) => "/api/food-ingredients/" + id;
const lots = (page: Page) => page.getByRole("list", { name: "Партии продуктов" }).getByRole("listitem");

async function get<T>(request: APIRequestContext, url: string): Promise<T> {
  const response = await request.get(url);
  expect(response.status(), url).toBe(200);
  return response.json();
}

async function records(request: APIRequestContext) {
  return (await get<{requests: { method: string; path: string }[]}>(
    request, controls + "/requests",
  )).requests;
}

async function stock(request: APIRequestContext, id: string) {
  return (await get<{items: {food_ingredient_id: string; unit: string}[]}>(
    request, backend + stockPath(id),
  )).items;
}

async function fault(request: APIRequestContext, mode: "hold" | "fail" | "missing_name", path: string) {
  const response = await request.post(controls + "/controls", { data: { path, mode } });
  expect(response.status()).toBe(200);
  const { id } = await response.json();
  return async () => {
    expect((await request.delete(controls + "/controls/" + id)).status()).toBe(200);
  };
}

const unknown = "не указана";
const familyLots = [
  ["Морковь", "125,75 г", "Кладовая", unknown, unknown, "21.01.2027"],
  ["Морковь", "40,125 г", "Морозильник", unknown, unknown, unknown],
  ["Молоко", "примерно 250,5 мл", "Холодильник", "10.01.2027", "12.01.2027", "17.01.2027"],
  ["Яйцо", "1,375 шт", "Холодильник", unknown, unknown, unknown],
];
const otherLots = [["Морковь", "18,25 г", "Холодильник", unknown, unknown, unknown]];

async function expectLots(page: Page, expected: string[][]) {
  await expect(lots(page)).toHaveCount(expected.length);
  for (const [name, quantity, location, ...dates] of expected) {
    const row = lots(page).filter({ has: page.getByText(quantity, { exact: true }) });
    await expect(row.getByRole("heading", { name, exact: true, level: 2 })).toBeVisible();
    await expect(row.getByText(location, { exact: true })).toBeVisible();
    const pairs = row.locator("dl > div");
    await expect(pairs.locator("dt")).toHaveText(["Дата покупки", "Дата открытия", "Дата окончания срока"]);
    await expect(pairs.locator("dd")).toHaveText(dates);
  }
}

test("реальные партии A → B → A, пустая семья и возврат в редактор", async ({ page, request }) => {
  const before = await get(request, controls + "/snapshot");
  const items = new Map<string, string[]>();
  for (const [id, count] of [[first, 4], [second, 1], [empty, 0]] as const) {
    const rows = await stock(request, id);
    expect(rows).toHaveLength(count);
    items.set(id, [...new Set(rows.map(row => row.food_ingredient_id))]);
  }
  expect(items.get(first)).toContain(items.get(second)![0]);
  const carrot = await get<{canonical_name: string; is_active: boolean}>(
    request, backend + foodPath(items.get(second)![0]),
  );
  expect(carrot).toMatchObject({ canonical_name: "Морковь", is_active: false });

  for (const id of [first, second, first, empty]) {
    const start = (await records(request)).length;
    const navigation = await page.goto(pantryPage(id));
    expect(navigation?.headers()["cache-control"]).toContain("no-store");
    await expect(page.getByRole("heading", { name: "Дома", level: 1 })).toBeVisible();
    if (id === empty) {
      await expect(page.getByRole("status")).toHaveText("Учтённых запасов пока нет");
      await expect(lots(page)).toHaveCount(0);
    } else {
      await expectLots(page, id === first ? familyLots : otherLots);
    }
    const seen = (await records(request)).slice(start);
    expect(seen.map(entry => entry.method + " " + entry.path).sort()).toEqual(
      [stockPath(id), ...items.get(id)!.map(foodPath)].map(path => "GET " + path).sort(),
    );
  }
  await page.getByRole("link", { name: "Не используем" }).click();
  await expect(page.getByRole("heading", { name: "Семья", level: 1 })).toBeVisible();
  expect(new URL(page.url()).searchParams.get("household")).toBe(empty);
  await page.getByRole("link", { name: "Дома" }).click();
  await expect(page.getByRole("status")).toHaveText("Учтённых запасов пока нет");
  expect(await get(request, controls + "/snapshot")).toEqual(before);
});

test("ошибка списка и отсутствующее имя сохраняют возможность перечитать выбранную семью", async ({ page, request }) => {
  const milk = (await stock(request, first)).find(row => row.unit === "ml")!.food_ingredient_id;
  const releaseError = await fault(request, "fail", stockPath(first));
  try {
    await page.goto(pantryPage(first));
    await expect(page.getByRole("main").getByRole("alert")).toHaveText("Не удалось загрузить запасы семьи.");
    await expect(lots(page)).toHaveCount(0);
    await expect(page.getByText("Учтённых запасов пока нет")).toHaveCount(0);
  } finally {
    await releaseError();
  }
  const releaseName = await fault(request, "missing_name", foodPath(milk));
  try {
    await page.getByRole("link", { name: "Повторить" }).click();
    await expect(page.getByRole("status")).toContainText("Не все названия удалось загрузить");
    await expectLots(page, familyLots.map(row => row[0] === "Молоко"
      ? ["Название продукта недоступно", ...row.slice(1)] : row));
    await expect(page.getByRole("main")).not.toContainText(milk);
  } finally {
    await releaseName();
  }
  await page.getByRole("link", { name: "Повторить" }).click();
  await expectLots(page, familyLots);
  await expect(page.getByRole("link", { name: "Повторить" })).toHaveCount(0);
});

test("позднее чтение A не показывает чужие лоты во время загрузки B", async ({ page, request }) => {
  const milk = (await stock(request, first)).find(row => row.unit === "ml")!.food_ingredient_id;
  await page.addInitScript(() => {
    if (!location.search.includes("household=22222222")) return;
    const check = () => {
      if (/125,75 г|40,125 г|250,5 мл|1,375 шт/.test(document.body?.innerText ?? "")) {
        document.documentElement.dataset.foreignLotSeen = "true";
      }
    };
    new MutationObserver(check).observe(document, { subtree: true, childList: true, characterData: true });
  });
  const start = (await records(request)).length;
  const releaseFirst = await fault(request, "hold", stockPath(first));
  const releaseSecond = await fault(request, "hold", stockPath(second));
  try {
    await page.goto(pantryPage(first), { waitUntil: "commit" });
    await expect(page.getByRole("status")).toHaveText("Загружаем запасы…");
    await expect.poll(async () => (await records(request)).slice(start).map(record => record.path))
      .toContain(stockPath(first));
    await page.goto(pantryPage(second), { waitUntil: "commit" });
    await expect(page.getByRole("status")).toHaveText("Загружаем запасы…");
    await releaseFirst();
    await expect.poll(async () => (await records(request)).slice(start).map(record => record.path))
      .toContain(foodPath(milk));
    await expect(lots(page)).toHaveCount(0);
    await releaseSecond();
    await expectLots(page, otherLots);
    expect(await page.locator("html").getAttribute("data-foreign-lot-seen")).toBeNull();
  } finally {
    await releaseFirst();
    await releaseSecond();
  }
});

test("отмена выхода сохраняет скрытый черновик, подтверждение открывает Дома без записи", async ({ page }) => {
  const writes: string[] = [];
  page.on("request", req => {
    if (req.method() !== "GET" && new URL(req.url()).pathname.startsWith("/api/")) writes.push(req.url());
  });
  await page.goto("/?household=" + first);
  const boris = page.getByRole("button", { name: /^Борис/ });
  await boris.click();
  await page.getByRole("searchbox").fill("говядина");
  await page.getByRole("button", { name: "Добавить: Говядина" }).click();
  await page.getByRole("button", { name: /^Анна/ }).click();
  const home = page.getByRole("link", { name: "Дома" });
  await home.focus();
  async function leave(accept: boolean) {
    const handled = page.waitForEvent("dialog").then(async dialog => {
      expect(dialog.type()).toBe("beforeunload");
      if (accept) await dialog.accept();
      else await dialog.dismiss();
    });
    await Promise.all([handled, page.keyboard.press("Enter")]);
  }
  await leave(false);
  await expect(home).toBeFocused();
  await boris.click();
  await expect(page.getByRole("button", { name: "Удалить: Говядина" })).toBeVisible();
  await home.focus();
  await leave(true);
  await expectLots(page, familyLots);
  expect(writes).toEqual([]);
});

test("Дома недоступно во время незавершённой записи", async ({ page }) => {
  let release!: () => void;
  const pending = new Promise<void>(resolve => { release = resolve; });
  let saves = 0;
  await page.route("**/food-exclusions", async route => {
    if (route.request().method() !== "PUT") return route.continue();
    saves++;
    await pending;
    await route.fulfill({ status: 409, json: {} });
  });
  await page.goto("/?household=" + first);
  await page.getByRole("button", { name: /^Борис/ }).click();
  await page.getByRole("searchbox").fill("говядина");
  await page.getByRole("button", { name: "Добавить: Говядина" }).click();
  const home = page.getByRole("link", { name: "Дома" });
  try {
    await page.getByRole("button", { name: "Сохранить", exact: true }).click();
    await expect.poll(() => saves).toBe(1);
    await expect(home).toHaveAttribute("aria-disabled", "true");
    await expect(home).not.toHaveAttribute("href", /./);
    await home.click({ force: true });
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Семья");
  } finally {
    release();
  }
  await expect(page.getByRole("alert").filter({ hasText: "Список изменился" })).toBeVisible();
  await expect(home).toHaveAttribute("href", pantryPage(first));
  const dismissed = page.waitForEvent("dialog").then(dialog => dialog.dismiss());
  await Promise.all([dismissed, home.click({ noWaitAfter: true })]);
  await expect(page.getByRole("button", { name: "Обновить актуальный список" })).toBeVisible();
  expect(saves).toBe(1);
});

test("Дома доступно с клавиатуры на шести ширинах и не сохраняет данные в браузере", async ({ page }, info) => {
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
  for (const width of [375, 390, 430, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: width < 768 ? 844 : 900 });
    await page.goto(pantryPage(first));
    await expectLots(page, familyLots);
    await page.keyboard.press("Tab");
    const back = page.getByRole("navigation", { name: "Разделы семьи" }).getByRole("link", { name: "Не используем" });
    await expect(back).toBeFocused();
    expect(await back.evaluate(el => getComputedStyle(el).outlineStyle)).not.toBe("none");
    expect(await page.evaluate(async () => ({
      width: window.innerWidth, scroll: document.documentElement.scrollWidth,
      local: localStorage.length, session: sessionStorage.length,
      caches: await caches.keys(), databases: (await indexedDB.databases()).length,
    }))).toEqual({ width, scroll: width, local: 0, session: 0, caches: [], databases: 0 });
    if (width === 375 || width === 1440) {
      await page.screenshot({ path: info.outputPath("pantry-" + width + ".png"), fullPage: true });
    }
  }
  expect(errors).toEqual([]);
});
