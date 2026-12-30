"""Small offline facts ledger for the personal family workspace, outside strict publication."""
from decimal import Decimal as D

from app.services.family_catalogue import read

EDITION = "Порции источника · 29.12.2026"
USDA = "USDA SR28"
DUK = "Diabetes UK"
# Separate presentation from measured facts. Count original measures such as
# heaped spoons as named units. Never turn these measures into food weights.
SPOONS = {"tsp": (D(5), "ч. л."), "tbsp": (D(15), "ст. л.")}


def install_native_cards(catalogue):
    rows = read(catalogue.cur / "pc2-native-v1/cards.json")
    for row in rows:
        ref = row["ref"]
        us = ref.startswith("SR28-")
        source = USDA if us else DUK
        url = ("https://www.ars.usda.gov/ARSUserFiles/80400535/Data/SR/SR28/reports/sr28fg11.pdf#page=1436"
               if us else "https://www.diabetes.org.uk/")
        url = row.get("url", url)
        lines = []
        for amount, unit, name in row["ingredients"]:
            qty = D(amount)
            note = ""
            if unit in SPOONS:
                scale, measure = SPOONS[unit]
                note = f"{amount} {measure}"
                qty *= scale
                unit = "ml"
            if unit not in {"g", "ml", "pcs"} or not qty.is_finite() or qty <= 0:
                raise ValueError("Invalid source measure")
            line = catalogue.line(name, qty, unit, note=note)
            lines.append(line)
        # Reuse the planner's existing marker in both manual and automatic modes.
        variant = ("Порции источника · 30.12.2026" if "url" in row else EDITION) + ("-garnish" if row.get("includes_side") else "")
        card = catalogue.add(source, ref, row["title"], row["role"], lines,
                             base=row["servings"], output=row["portion_g"],
                             macros=row["kcal_p_f_c"], url=url, variant=variant,
                             steps=row["method"] + " " + row["partition"])
        if not card or card["role"] != row["role"] or card["ref"] != ref:
            raise ValueError("Native role or source identity mismatch")
        card["native_partition"] = row["partition"]
        card["carb_scope"] = "По разности, USDA" if us else "Углеводы по карте Diabetes UK"
