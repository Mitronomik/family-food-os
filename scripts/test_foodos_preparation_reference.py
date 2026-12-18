import json
import unittest
from decimal import Decimal as D
from decimal import localcontext
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

from scripts import foodos_preparation_reference as ref


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.data = ref.report()
        self.cards = {x["card"]: x for x in self.data["mr_12_plus"].values()}

    def options(self, card, item):
        (row,) = (r for r in self.cards[card]["rows"] if r["item"] == item)
        return row["alternatives"]

    def test_population_and_no_update(self):
        self.assertEqual(self.data["status"], "REFERENCE_ONLY")
        self.assertFalse(self.data["may_publish"])
        self.assertEqual(len(self.cards), 11)
        self.assertEqual(
            {k for k, card in self.cards.items() if not card["rows"]}, {"6.9", "6.19"}
        )
        rows = [r for card in self.cards.values() for r in card["rows"]]
        self.assertEqual(len(rows), 24)
        self.assertEqual(sum(len(r["alternatives"]) for r in rows), 45)
        for row in rows:
            self.assertIsNone(row["observed_gross_g"])
            for a in row["alternatives"]:
                gross = D(a["model_gross_g"])
                delta = D(a["model_difference_g"])
                self.assertEqual(gross - delta, D(row["net_g"]))
                if "reference_pct" in a:
                    restored = gross * (100 - a["reference_pct"]) / 100
                    self.assertLessEqual(abs(restored - D(row["net_g"])), D("0.0005"))

    def test_season_does_not_override_young_potato(self):
        young = self.options("1.16", "Картофель свежий молодой")
        self.assertEqual([x["model_gross_g"] for x in young], ["110.000"])
        regular = self.options("1.2а", "Картофель")
        self.assertEqual([x["reference_pct"] for x in regular], [25, 30, 35, 40])
        self.assertEqual(regular[1]["model_gross_g"], "50.000")
        self.assertEqual(self.cards["1.16"]["declared_hold"], "BRANCH_UNRESOLVED")

    def test_drained_vs_fresh_and_unspecified(self):
        (peas,) = self.options("2.11", "Зеленый горошек консервированный")
        self.assertEqual(peas["model_difference_g"], "9.692")
        self.assertEqual(ref._options("Огурцы консервированные", D(21)), [])
        tomato = self.options("2.11", "Помидоры парниковые или грунтовые")
        self.assertEqual([x["model_gross_g"] for x in tomato], ["13.265", "15.294"])
        self.assertEqual(self.cards["2.14"]["declared_hold"], "CARB_ZERO")

    def test_egg_uses_printed_pair(self):
        for card, gross in (("4.1", "46.000"), ("2.9", "9.200"), ("2.15", "18.400")):
            (entry,) = self.cards[card]["rows"]
            (option,) = entry["alternatives"]
            self.assertEqual(option["model_gross_g"], gross)
            self.assertNotIn("reference_pct", option)

    def test_carcass_is_not_edible_meat(self):
        bird = self.data["chicken_303_III"]
        self.assertEqual(bird["card_g"], ["155", "107", "75"])
        cold = bird["model_1982_table20_g"]
        self.assertEqual(sum(map(D, cold.values())), 155)
        self.assertEqual(D(cold["technical_waste_and_losses"]), D("13.485"))
        self.assertEqual(D(cold["edible_offal"]), D("32.395"))
        self.assertEqual(D(cold["internal_fat"]), D("2.325"))
        hot = bird["model_1982_table23_g"]
        self.assertEqual(D(hot["portion"]), D("74.7288"))
        self.assertEqual(D(hot["portion_difference"]), D("2.3112"))
        self.assertEqual(D(bird["conflicting_1996_table14_carcass_g"]), D("102.765"))
        self.assertIsNone(bird["edible_meat_g"])

    def test_input_identity_and_decimal_context(self):
        with TemporaryDirectory() as d:
            for name in ref.PINS:
                target = Path(d) / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ref.ROOT / name).read_bytes())
            with patch.object(ref, "ROOT", Path(d)):
                for name in ref.PINS:
                    target = Path(d) / name
                    original = target.read_bytes()
                    target.write_bytes(original + b" ")
                    with self.assertRaises(ValueError):
                        ref.report()
                    target.write_bytes(original)
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(json.dumps(ref.report()), json.dumps(self.data))


if __name__ == "__main__":
    unittest.main()
