"""Reconstruct conditional preparation masses for review only. No DB or network."""

import hashlib
import json
from decimal import Context, Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "data/curation/declared-macros-v1/portions.json":
        "b36655788c9447e172cb9c8f4a0a6cc63f3efead80e5b692afa5d410dc001a2b",
    "data/seed/ru_normative_recipe_corpus/mr_2_4_0162_19.bundle.json":
        "ee0aad55080ba09294625af57800172862a53293518f7869e1b974ed7e9ab0b7",
    "data/curation/r1f-cooked-nutrition-authority-gate/"
    "dietetic-recipes-1988-recipe-303-factual-excerpt.txt":
        "1c7ee5c0d09e8dd5872bcee7bd6a7fa2c7d414fa96738a22971cb71c28efd72d",
}
# Exact printed names in the pinned MR cards. Source and footnotes in
# docs/family-food/preparation-reference.md. Alternatives are mutually exclusive.
CARROT = (("до 1 января", 20), ("с 1 января", 25))
TOMATO = (("парниковые неочищенные", 2), ("грунтовые", 15))
EGGS = ("Яйцо куриное", "Яйцо куриное 2 с.")
PREPARATION = {
    "Картофель": (
        ("сентябрь и октябрь", 25),
        ("ноябрь и декабрь", 30),
        ("январь и февраль", 35),
        ("с 1 марта", 40),
    ),
    "Картофель свежий молодой": (("молодой до 1 сентября", 20),),
    "Морковь": CARROT,
    "Морковь свежая": CARROT,
    "Лук репчатый": (("свежий очищенный", 16),),
    "Капуста белокочанная": (("свежая без кочерыги", 20),),
    "Зеленый горошек консервированный": (("после удаления заливки", 35),),
    "Помидоры": TOMATO,
    "Помидоры парниковые или грунтовые": TOMATO,
}


def _checked(path, pin):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"Другая редакция {path.name}")
    return raw


def _grams(value):
    return format(value.quantize(Decimal("0.001")), "f")


def _options(name, net):
    if name in EGGS:
        # Published pair 46/40, not the inversion of a rounded loss rate.
        gross = net * 46 / 40
        return [{
            "basis": "Сборник 1982, яйца II категории, 46 г на 40 г нетто",
            "model_gross_g": _grams(gross),
            "model_difference_g": _grams(gross - net),
        }]
    result = []
    for condition, pct in PREPARATION.get(name, ()):
        gross = net * 100 / (100 - pct)
        result.append({
            "basis": "Сборник 1982, таблица 32",
            "condition": condition,
            "reference_pct": pct,
            "model_gross_g": _grams(gross),
            "model_difference_g": _grams(gross - net),
        })
    return result


def _mr(card, version):
    raw = card["raw_card_text"]
    if hashlib.sha256(raw.encode()).hexdigest() != version["card_sha"]:
        raise ValueError("Изменена карта МР")
    table = raw.split("12 лет и старше\n")[1].split("\nТехнология приготовления:")[0]
    cells = table.strip().splitlines()
    if len(cells) % 4 or cells[-4] != "Выход готовой продукции":
        raise ValueError("Неизвестная структура карты МР")
    rows = []
    for index in range(0, len(cells) - 4, 4):
        name = cells[index]
        if name not in PREPARATION and name not in EGGS:
            continue
        net = Decimal(cells[index + 3].replace(",", "."))
        if not net.is_finite() or net <= 0:
            raise ValueError("Недопустимая масса нетто")
        rows.append({
            "printed_row": index // 4 + 1,
            "item": name,
            "net_g": str(net),
            "observed_gross_g": None,
            "alternatives": _options(name, net),
        })
    return {
        "card": card["source_card_code"],
        "card_sha": version["card_sha"],
        "version": version["version"],
        "declared_hold": version.get("hold"),
        "rows": rows,
    }


def _chicken(excerpt, version):
    # Table 20 breaks down a semi-eviscerated grade II bird. The printed
    # recipe net, not the inferred carcass, is the input to table 23.
    lines = excerpt.decode().splitlines()
    weights = next(s for s in lines if s.startswith("Курица "))
    gross, net = map(Decimal, weights.split()[-2:])
    served = Decimal(next(s for s in lines if s.startswith("Выход:")).split()[-1])
    if (gross, net, served) != (155, 107, 75) or served != Decimal(version["output_g"]):
        raise ValueError("Не подтверждён вариант III")
    cooked = net * Decimal("0.72")
    portion = cooked * Decimal("0.97")
    return {
        "version": version["version"],
        "condition": "Полупотрошёная курица II категории, только для сравнения",
        "source": version["source"],
        "card_g": [str(gross), str(net), str(served)],
        "model_1982_table20_g": {
            name: str(gross * Decimal(rate))
            for name, rate in (
                ("carcass", "0.689"), ("edible_offal", "0.209"),
                ("internal_fat", "0.015"), ("technical_waste_and_losses", "0.087"),
            )
        },
        "model_1982_table23_g": {
            "cooked": str(cooked),
            "heat_difference": str(net - cooked),
            "portion_difference": str(cooked - portion),
            "portion": str(portion),
        },
        "conflicting_1996_table14_carcass_g": str(gross * Decimal("0.663")),
        "edible_meat_g": None,
    }


def report():
    portions, bundle, excerpt = (_checked(ROOT / p, sha) for p, sha in PINS.items())
    versions = json.loads(portions)
    mr = json.loads(bundle)
    chicken = versions["BOILED_CHICKEN_MAIN_PRODUCT"]
    with localcontext(Context(prec=32, rounding=ROUND_HALF_UP)):
        cards = {}
        for code, version in versions.items():
            if not version["source"].startswith("APPENDIX_5_CARD_"):
                continue
            if version["edition"] != mr["document"]["raw_bytes_sha256"]:
                raise ValueError("Другая редакция МР")
            (card,) = (
                c for c in mr["cards"] if c["source_section_code"] == "APPENDIX_5"
                and c["raw_card_sha256"] == version["card_sha"]
            )
            cards[code] = _mr(card, version)
        return {
            "status": "REFERENCE_ONLY",
            "may_publish": False,
            "inputs_sha256": dict(PINS),
            "mr_12_plus": cards,
            "chicken_303_III": _chicken(excerpt, chicken),
        }


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2, sort_keys=True))
