export type PantryItem = {
  id: string;
  name: string | null;
  quantity: string;
  unit: "g" | "ml" | "pcs";
  location: "PANTRY" | "FRIDGE" | "FREEZER";
  estimated: boolean;
  purchased_on: string | null;
  opened_on: string | null;
  expires_on: string | null;
};

export type PantryResult = { kind: "ready"; items: PantryItem[] } | { kind: "error" };

export function isHouseholdId(value: unknown): value is string;
export function readPantry(householdId: unknown, fetchImpl?: typeof fetch): Promise<PantryResult>;
