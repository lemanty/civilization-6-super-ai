import unittest
from decimal import Decimal as D

from headless_t60_score_audit import audit, crosscheck
from headless_score_v2 import evaluate
from opening_score import v21_capture_query, v21_inputs, FIELDS, V21_EXTRA_FIELDS


class T60ScoreAuditTest(unittest.TestCase):
    def test_future_endpoint_records_income_not_growth_or_stock(self):
        query = v21_capture_query(11,16)
        self.assertIn("c:GetX()==11 and c:GetY()==16",query)
        self.assertIn("food=food+c:GetGrowth():GetFoodSurplus()",query)
        self.assertIn("capital,food,p:GetReligion():GetFaithYield()",query)
        values = {k:0.0 for k in FIELDS+V21_EXTRA_FIELDS}
        values.update(net_food_per_turn=-3.25, faith_per_turn=5.6, treasury=999, population=12)
        self.assertTrue(evaluate(v21_inputs(values))["complete"])
        del values["net_food_per_turn"]
        with self.assertRaisesRegex(ValueError,"all native fields"):
            v21_inputs(values)

    def test_archived_native_score_never_passes_for_offline_or_full(self):
        doc = audit()
        self.assertEqual(doc["count"], 6)
        self.assertEqual(doc["fields_missing"], ["faith_per_turn", "net_food_per_turn"])
        self.assertIsNone(doc["current_offline_empire_mean"])
        self.assertIsNone(doc["full_score_mean"])
        self.assertAlmostEqual(doc["known_fields_score_mean"], 43.5437167)
        self.assertAlmostEqual(doc["production_mean"], 36.9485677)

    def test_independent_formula_counts_deficits_and_integer_counters(self):
        for gold in (-40, -13.5, 0, 40):
            raw = dict(production_per_turn=30, net_food_per_turn=-3.25, net_gold_per_turn=gold,
                       science_per_turn=15, culture_per_turn=10, faith_per_turn=10,
                       technologies=10, civics=5, land_tiles=23, capital_held=1)
            expected = evaluate(raw)
            self.assertEqual(crosscheck(raw),
                             (D(str(expected["points"])), D(100)))
