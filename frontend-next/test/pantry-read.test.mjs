import assert from "node:assert/strict";
import test from "node:test";
import { isHouseholdId, readPantry } from "../features/pantry/read.mjs";

const A = "abcdef01-0000-4000-8000-000000000001";
const B = "abcdef01-0000-4000-8000-000000000002";
const LOT = "abcdef02-0000-4000-8000-000000000001";
const LOT2 = "abcdef02-0000-4000-8000-000000000002";
const FOOD = "abcdef03-0000-4000-8000-000000000001";
const FOOD2 = "abcdef03-0000-4000-8000-000000000002";
const API = "http://127.0.0.1:8000/api";
const pantryUrl = id => API + "/households/" + id + "/pantry/items";
const foodUrl = id => API + "/food-ingredients/" + id;
const lot = {
  id: LOT, household_id: A, food_ingredient_id: FOOD, quantity: "0.125", unit: "pcs",
  location: "FREEZER", estimated: true, purchased_on: "2024-02-29", opened_on: null,
  expires_on: "2024-03-01",
};
const product = { id: FOOD, canonical_name: "Морковь", is_active: false };

function fixture(household, items, foods = new Map([[FOOD, product]])) {
  const calls = [];
  async function fetchImpl(url, options) {
    calls.push({url, options});
    if (url === pantryUrl(household)) return Response.json({ items });
    for (const [id, value] of foods) {
      if (url === foodUrl(id)) return Response.json(value);
    }
    return new Response(null, {status: 404});
  }
  return {calls, fetchImpl};
}

test("positive lots keep exact units, dates and inactive names and read only fixed GETs", async () => {
  const second = {
    ...lot, id: LOT2, quantity: "999999999999.999", unit: "g", location: "PANTRY",
    food_ingredient_id: FOOD.toUpperCase(), estimated: false, purchased_on: null, expires_on: null,
  };
  const {calls, fetchImpl} = fixture(A, [lot, second]);
  const result = await readPantry(A.toUpperCase(), fetchImpl);
  assert.deepEqual(result, {kind: "ready", items: [
    {id: LOT, name: "Морковь", quantity: "0.125", unit: "pcs", location: "FREEZER",
      estimated: true, purchased_on: "2024-02-29", opened_on: null, expires_on: "2024-03-01"},
    {id: LOT2, name: "Морковь", quantity: "999999999999.999", unit: "g", location: "PANTRY",
      estimated: false, purchased_on: null, opened_on: null, expires_on: null},
  ]});
  assert.deepEqual(calls.map(c => c.url), [pantryUrl(A), foodUrl(FOOD)]);
  for (const {options} of calls) {
    assert.equal(options.method, "GET");
    assert.equal(options.cache, "no-store");
    assert.equal(options.redirect, "error");
    assert.equal(options.credentials, "omit");
    assert.ok(options.signal instanceof AbortSignal);
  }
});

test("invalid or repeated household selection performs no reads", async () => {
  assert.equal(isHouseholdId(A.toUpperCase()), true);
  const {calls, fetchImpl} = fixture(A, []);
  for (const value of [undefined, null, "", [A], [A, B], A + "\n", A.replace("-4", "-5"), "https://example.test"]) {
    assert.equal(isHouseholdId(value), false);
    assert.deepEqual(await readPantry(value, fetchImpl), {kind: "error"});
  }
  assert.equal(calls.length, 0);
});

test("only a successful pantry read can establish an empty household", async () => {
  const {calls, fetchImpl} = fixture(A, []);
  assert.deepEqual(await readPantry(A, fetchImpl), {kind: "ready", items: []});
  assert.equal(calls.length, 1);
  for (const invalid of [
    () => new Response(null, {status: 404}),
    () => new Response(null, {status: 503}),
    () => Response.redirect("http://127.0.0.1:8000/other"),
    () => Response.json({items: null}),
    () => new Response("broken json"),
    () => { throw new Error("offline"); },
  ]) {
    assert.deepEqual(await readPantry(A, invalid), {kind: "error"});
  }
});

test("foreign, duplicate or invalid lots close the whole response before any name lookup", async () => {
  for (const invalid of [
    null, {...lot, id: LOT.toUpperCase()}, {...lot, id: LOT2, household_id: B},
    {...lot, id: LOT2, food_ingredient_id: "missing"},
    ...["0.000", "0.1", "1.000\n", "1.0000", "1000000000000.000", "1e2", "NaN", 1.125].map(
      quantity => ({...lot, id: LOT2, quantity})
    ),
    {...lot, id: LOT2, unit: "percent"}, {...lot, id: LOT2, estimated: "true"},
    {...lot, id: LOT2, location: "UNKNOWN"}, {...lot, id: LOT2, expires_on: undefined},
    ...["0000-12-30", "1900-02-29", "2024-02-30", "2026-03-01T22:00:00Z"].map(
      opened_on => ({...lot, id: LOT2, opened_on})
    ),
  ]) {
    const {calls, fetchImpl} = fixture(A, [lot, invalid]);
    assert.deepEqual(await readPantry(A, fetchImpl), {kind: "error"});
    assert.deepEqual(calls.map(c => c.url), [pantryUrl(A)]);
  }
});

test("unavailable or mismatched catalogue entries never replace or hide valid lots", async () => {
  const second = {...lot, id: LOT2, food_ingredient_id: FOOD2, unit: "ml",
    location: "FRIDGE", purchased_on: "0001-01-01", expires_on: "9999-12-31"};
  for (const unavailable of [
    undefined, {...product, id: FOOD}, {...product, id: FOOD2, canonical_name: "Carrot"},
    {...product, id: FOOD2, canonical_name: "Молоко / Milk"},
    {...product, id: FOOD2, canonical_name: "Молоко TEST_MILK"},
    {...product, id: FOOD2, canonical_name: null}, {...product, id: FOOD2, is_active: "no"},
  ]) {
    const foods = new Map([[FOOD, product]]);
    if (unavailable) foods.set(FOOD2, unavailable);
    const result = await readPantry(A, fixture(A, [lot, second], foods).fetchImpl);
    assert.equal(result.kind, "ready");
    assert.deepEqual(result.items.map(item => item.name), ["Морковь", null]);
    assert.equal(result.items[1].quantity, "0.125");
    assert.equal(result.items[1].purchased_on, "0001-01-01");
    assert.equal(result.items[1].expires_on, "9999-12-31");
  }
});

test("foreign alternatives and embedded identifiers hide only the name until a successful retry", async () => {
  const names = [
    "Укроп / DILL", "Смесь специй / MIX", "Молоко/Milk", "Молоко |Milk", "Milk| Молоко", "Молоко/ Whole milk",
    "Молоко 11111111-1111-4111-8111-111111111111", "Молоко (" + FOOD.toUpperCase() + ")",
  ];
  const foods = new Map([[FOOD, product]]);
  const {fetchImpl} = fixture(A, [lot], foods);
  const original = await readPantry(A, fetchImpl);
  const expected = {kind: "ready", items: [{...original.items[0], name: null}]};
  const observed = [];
  for (const canonical_name of names) {
    foods.set(FOOD, {...product, canonical_name});
    observed.push(await readPantry(A, fetchImpl));
  }
  assert.deepEqual(observed, names.map(() => expected));
  foods.set(FOOD, product);
  assert.deepEqual(await readPantry(A, fetchImpl), original);
});

test("Russian catalogue names retain Roman categories, vitamin designations and fractions", async () => {
  for (const name of [
    "Курица II категории, сырая", "Витамин B12", "Молоко 3/4", "Сыр 1 / 2",
    "Витамины B6/B12", "Курица категорий I/II", "Молоко 3,2 г/100 мл", "Лук/порей",
  ]) {
    const foods = new Map([[FOOD, {...product, canonical_name: name}]]);
    const result = await readPantry(A, fixture(A, [lot], foods).fetchImpl);
    assert.equal(result.items[0].name, name);
  }
});

test("late catalogue responses are scoped to one household and one read", async () => {
  const started = Promise.withResolvers();
  const late = Promise.withResolvers();
  const first = readPantry(A, async url => {
    if (url === pantryUrl(A)) return Response.json({items: [lot]});
    assert.equal(url, foodUrl(FOOD));
    started.resolve();
    return late.promise;
  });
  await started.promise;
  const otherLot = {...lot, id: LOT2, household_id: B, quantity: "3.005"};
  const second = await readPantry(B, fixture(B, [otherLot]).fetchImpl);
  assert.equal(second.items[0].name, "Морковь");
  assert.equal(second.items[0].quantity, "3.005");
  late.resolve(new Response(null, {status: 503}));
  assert.equal((await first).items[0].name, null);
  assert.equal(second.items[0].name, "Морковь");
  assert.equal((await readPantry(A, fixture(A, [lot]).fetchImpl)).items[0].name, "Морковь");
});
