import json
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from headless_growth_readback import diagnose, GrowthReadback

ROOT = Path(__file__).resolve().parents[1]

class GrowthReadbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((ROOT / "runs/headless-native-rules-with-movement.json").read_text())

    def test_original_fr2_gap_not_attributed_to_a_missing_modifier(self):
        rows = json.loads((ROOT / "fixtures/fr2-native-expansion-religion-readback.json").read_text())
        ticks = {r["stage"]:r["data"] for r in rows["logs"]["second_city"]["rows"]}
        def entry(stage):
            d=ticks[stage]
            c=d["cities"][1]
            return GrowthReadback(d["turn"],c[0],c[3],c[4]*1000,Decimal(str(c[7])))
        r=diagnose(self.catalog,entry("second_city_founded"),entry("first_two_city_tick"))
        self.assertEqual(r["observed"],Decimal("0.851563"))
        self.assertEqual(r["residuals_milli"],(602,352,-148))
        self.assertFalse(r["housing_only_matches"])
        self.assertFalse(r["isolated_inputs"])
        self.assertIn("loyalty_milli",r["missing"])

    def test_clean_control_and_mixed_boundaries(self):
        a=GrowthReadback(10,5,1,3000,Decimal(0),housing=2,consumption_milli=2000,
                         loyalty_milli=100000,amenities=0,other_food_credit_milli=0)
        b=replace(a,turn=11,stock=Decimal("0.5"))
        self.assertTrue(diagnose(self.catalog,a,b)["isolated_inputs"])
        self.assertTrue(diagnose(self.catalog,a,b)["housing_only_matches"])
        for change in ({"turn":12},{"population":2},{"gross_food_milli":4000},{"loyalty_milli":90000},
                       {"other_food_credit_milli":2000},{"city_id":6}):
            with self.assertRaises(ValueError):
                diagnose(self.catalog,a,replace(b,**change))

    def test_original_two_city_ledger_isolates_gap_to_second_city(self):
        from headless_growth_readback import compare_city_ledger
        p = json.loads((ROOT / "fixtures/fr2-native-expansion-religion-readback.json").read_text())
        turns = {r["stage"]:r["data"] for r in p["logs"]["second_city"]["rows"]}
        def entries(key):
            t=turns[key]
            return [GrowthReadback(t["turn"],c[0],c[3],c[4]*1000,Decimal(str(c[7])))
                    for c in t["cities"]]
        a,b=entries("second_city_founded"),entries("first_two_city_tick")
        result=compare_city_ledger(self.catalog,16,17,a,list(reversed(b)))
        self.assertEqual(result["mismatch_city_ids"],(131073,))
        self.assertEqual(result["per_city"][65536]["observed"],Decimal(0))
        self.assertFalse(result["complete_housing_only_control"])
        with self.assertRaisesRegex(ValueError,"same complete"):
            compare_city_ledger(self.catalog,16,17,a,b[:1])

    def test_city_growth_boundary_does_not_hide_other_city_mismatch(self):
        from headless_growth_readback import compare_city_ledger
        a=GrowthReadback(10,1,1,3000,Decimal(0))
        b=replace(a,city_id=2)
        result=compare_city_ledger(self.catalog,10,11,[a,b],
            [replace(a,turn=11,population=2),replace(b,turn=11,stock=Decimal(".85"))])
        self.assertIn("blocked",result["per_city"][1])
        self.assertEqual(result["mismatch_city_ids"],(2,))
        self.assertFalse(result["complete_housing_only_control"])
        with self.assertRaisesRegex(ValueError,"unique"):
            compare_city_ledger(self.catalog,10,11,[a,a],[replace(a,turn=11)])


    def test_native_forecast_preserves_precision_and_does_not_infer_modifiers(self):
        from headless_growth_readback import compare_native_growth_forecast
        a = GrowthReadback(16, 1, 1, 3000, Decimal("1.125"),
                           other_food_credit_milli=0, native_surplus_food=Decimal(1))
        b = replace(a, turn=17, stock=Decimal("1.9765625"))
        self.assertEqual(compare_native_growth_forecast(a,b)["state"], "missing_native_forecast")
        result = compare_native_growth_forecast(replace(a,native_overall_growth_percent=Decimal(85)),b)
        self.assertEqual(result["forecast_residual"], Decimal("0.0015625"))
        self.assertEqual(result["hypothetical_grid_residual"], Decimal(0))
        neutral = compare_native_growth_forecast(replace(a,native_overall_growth_percent=Decimal(100)),b)
        self.assertEqual(neutral["hypothetical_grid_residual"], Decimal("-0.1484375"))
        with self.assertRaises(ValueError):
            compare_native_growth_forecast(a,replace(b,other_food_credit_milli=None))

    def test_native_forecast_uses_only_pre_tick_rating(self):
        from headless_growth_readback import compare_native_growth_forecast
        a = GrowthReadback(16, 1, 1, 3000, Decimal(0), other_food_credit_milli=0,
                           native_surplus_food=Decimal(2), native_overall_growth_percent=Decimal(50))
        b = replace(a,turn=17,stock=Decimal(1),native_overall_growth_percent=Decimal(100))
        self.assertEqual(compare_native_growth_forecast(a,b)["forecast_residual"], Decimal(0))
        with self.assertRaises(ValueError):
            compare_native_growth_forecast(replace(a,native_surplus_food=Decimal("NaN")),b)

    def test_native_forecast_ledger_distinguishes_missing_from_discrepancy(self):
        from headless_growth_readback import compare_native_forecast_ledger
        a = GrowthReadback(16, 1, 1, 3000, Decimal(0), other_food_credit_milli=0,
                           native_surplus_food=Decimal(1), native_overall_growth_percent=Decimal(100))
        b = replace(a, city_id=2, native_overall_growth_percent=Decimal(85))
        c = replace(a, city_id=3, native_overall_growth_percent=None)
        d = replace(a, city_id=4)
        t17 = [replace(a, turn=17, stock=Decimal(1)),
               replace(b, turn=17, stock=Decimal("0.8515625")),
               replace(c, turn=17, stock=Decimal(1)),
               replace(d, turn=17, stock=Decimal(5), other_food_credit_milli=4000)]
        report = compare_native_forecast_ledger(16, 17, [c,b,a,d], t17)
        self.assertEqual(report["unverified_city_ids"], (3, 4))
        self.assertEqual(report["nonzero_forecast_residual_city_ids"], (2,))
        self.assertEqual(report["per_city"][2]["hypothetical_grid_residual"], Decimal(0))
        with self.assertRaisesRegex(ValueError, "same complete"):
            compare_native_forecast_ledger(16, 17, [a,b,c,d], t17[:-1])

    def test_native_forecast_ledger_does_not_net_two_city_residuals(self):
        from headless_growth_readback import compare_native_forecast_ledger
        a = GrowthReadback(16, 1, 1, 3000, Decimal(0), other_food_credit_milli=0,
                           native_surplus_food=Decimal(1), native_overall_growth_percent=Decimal(100))
        b = replace(a, city_id=2)
        report = compare_native_forecast_ledger(16, 17, [a,b],
            [replace(a, turn=17, stock=Decimal("0.9")), replace(b, turn=17, stock=Decimal("1.1"))])
        self.assertEqual(report["nonzero_forecast_residual_city_ids"], (1, 2))
