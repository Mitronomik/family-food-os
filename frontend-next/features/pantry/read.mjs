import { describeFood } from "../exclusions/model.mjs";

const API = "http://127.0.0.1:8000/api";
const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const UUID_IN_NAME = /[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}/i;
const QUANTITY = /^(0|[1-9][0-9]{0,11})\.[0-9]{3}$/;
const UNITS = new Set(["g", "ml", "pcs"]);
const LOCATIONS = new Set(["PANTRY", "FRIDGE", "FREEZER"]);

function isUuidV4(value) {
  return typeof value === "string" && value.length === 36 && UUID_V4.test(value);
}

export { isUuidV4 as isHouseholdId };

function isCalendarDate(value) {
  if (value === null) return true;
  if (typeof value !== "string" || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value) || value.startsWith("0000")) return false;
  const date = new Date(value + "T00:00:00Z");
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

function validLot(row, householdId) {
  return isUuidV4(row?.id) &&
    isUuidV4(row.household_id) && row.household_id.toLowerCase() === householdId &&
    isUuidV4(row.food_ingredient_id) &&
    typeof row.quantity === "string" && QUANTITY.test(row.quantity) && row.quantity !== "0.000" &&
    UNITS.has(row.unit) && LOCATIONS.has(row.location) && typeof row.estimated === "boolean" &&
    [row.purchased_on, row.opened_on, row.expires_on].every(isCalendarDate);
}

async function getJson(fetchImpl, path, signal) {
  const response = await fetchImpl(API + path, {
    method: "GET", cache: "no-store", credentials: "omit", redirect: "error", signal,
  });
  if (response.status !== 200 || response.redirected) throw new Error("Read unavailable");
  return response.json();
}

function hasUntranslatedAlternative(label) {
  // A slash between two grade or vitamin designations belongs to one label.
  const text = label
    .replace(/\b[IVXLCDM]+(?:\s*\/\s*[IVXLCDM]+)+\b/gu, " ")
    .replace(/\b[A-Z][0-9]+(?:\s*\/\s*[A-Z][0-9]+)+\b/gu, " ");
  return text.split(/[|/]/u).some(part =>
    /\p{L}/u.test(part) && describeFood({ canonical_name: part }).kind !== "identified"
  );
}

async function readName(fetchImpl, foodId, signal) {
  try {
    const food = await getJson(fetchImpl, "/food-ingredients/" + foodId, signal);
    if (!isUuidV4(food?.id) || food.id.toLowerCase() !== foodId ||
        typeof food.is_active !== "boolean" || typeof food.canonical_name !== "string") return null;
    const display = describeFood(food);
    if (display.kind !== "identified" || display.label.includes("_") || UUID_IN_NAME.test(display.label)) return null;
    if (hasUntranslatedAlternative(display.label)) return null;
    return display.label;
  } catch {
    return null;
  }
}

export async function readPantry(householdId, fetchImpl = fetch) {
  if (!isUuidV4(householdId)) return { kind: "error" };
  const household = householdId.toLowerCase();
  const signal = AbortSignal.timeout(15000);
  try {
    const payload = await getJson(fetchImpl, "/households/" + household + "/pantry/items", signal);
    if (!Array.isArray(payload?.items)) return { kind: "error" };
    const lotIds = new Set();
    const foodIds = new Set();
    for (const row of payload.items) {
      if (!validLot(row, household)) return { kind: "error" };
      const id = row.id.toLowerCase();
      if (lotIds.has(id)) return { kind: "error" };
      lotIds.add(id);
      foodIds.add(row.food_ingredient_id.toLowerCase());
    }

    // Only distinct foods in this verified response share a name lookup.
    const names = new Map(await Promise.all(Array.from(foodIds, async id => [
      id, await readName(fetchImpl, id, signal),
    ])));
    const items = payload.items.map(row => ({
      id: row.id.toLowerCase(), name: names.get(row.food_ingredient_id.toLowerCase()),
      quantity: row.quantity, unit: row.unit, location: row.location, estimated: row.estimated,
      purchased_on: row.purchased_on, opened_on: row.opened_on, expires_on: row.expires_on,
    }));
    return { kind: "ready", items };
  } catch {
    return { kind: "error" };
  }
}
