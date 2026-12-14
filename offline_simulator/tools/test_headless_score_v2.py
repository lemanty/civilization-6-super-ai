import unittest
from fractions import Fraction as F
import headless_score_v2 as v


class ScoreV2Test(unittest.TestCase):
    def test_single_city_never_reports_empire_production(self):
        result = v.report()
        self.assertFalse(result["empire_production_supported"])
        self.assertEqual(result["production_scope"], "single_simulated_city")
        for pair in result["cases"]:
            for arm in ("baseline","candidate"):
                row = pair[arm]
                self.assertEqual(row["cities_simulated"], 1)
                self.assertEqual(row["founded_cities_from_settlers"], 0)
                self.assertIsNone(row["empire_production_per_turn"])
                self.assertTrue(row["settler_turns"])

    def test_exact_ratios_and_total(self):
        w={k:F(str(x)) for k,x in v.RATES.items()}
        p=w["production_per_turn"]
        faith=w["faith_per_turn"]
        self.assertEqual((p/w["net_food_per_turn"],w["science_per_turn"]/w["culture_per_turn"],
                          w["net_gold_per_turn"]/faith,p/faith),(F("1.2"),1,F("1.5"),2))
        self.assertEqual(v.OTHER["land_tiles"][0],6)
        self.assertEqual(sum(x[0] for x in v.OTHER.values())+v.INCOME_CAP,100)

    def test_full_reference_and_equivalent_trade(self):
        raw=dict(v.REFERENCE,technologies=15,civics=10,land_tiles=40,capital_held=1)
        result=v.evaluate(raw)
        self.assertTrue(result["complete"])
        self.assertEqual(result["components"]["income"],38)
        self.assertEqual(result["components"]["land_tiles"],3)
        changed=dict(raw,net_food_per_turn=16,production_per_turn=25)
        self.assertEqual(v.evaluate(changed)["points"],result["points"])

    def test_missing_does_not_become_zero_and_deficits_count(self):
        data=dict(net_food_per_turn=10,production_per_turn=30,net_gold_per_turn=15,land_tiles=40)
        result=v.evaluate(data,allow_partial=True)
        self.assertEqual(result["scoring_ceiling"],53.7568)
        self.assertFalse(result["complete"])
        self.assertIn("faith_per_turn",result["missing"])
        loss=dict(data,net_food_per_turn=-2)
        self.assertLess(v.evaluate(loss,allow_partial=True)["points"],result["points"])
        with self.assertRaises(ValueError):
            v.evaluate(data)
        with self.assertRaises(ValueError):
            v.evaluate(dict(data,treasury=100),allow_partial=True)


if __name__=="__main__":
    unittest.main()
