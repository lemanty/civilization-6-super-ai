import json
from fractions import Fraction as F
from pathlib import Path
import unittest

import headless_catalog_campaign as model


class HousingBracketsTest(unittest.TestCase):
    def test_boundary_and_exactness(self):
        self.assertEqual([model.housing_multiplier(p,5) for p in (3,4,5,9,10)],
                         [F(1),F(1,2),F(1,4),F(1,4),F(0)])
        self.assertEqual(model.exact_scaled(3000,F(1,4)),750)
        with self.assertRaises(ValueError):
            model.exact_scaled(3001,F(1,4))


CATALOG=Path(__file__).resolve().parents[1]/"runs/headless-native-rules-with-movement.json"


@unittest.skipUnless(CATALOG.exists(),"installed-game catalog not distributed with the repo")
class CatalogIntegrationTest(unittest.TestCase):
    def test_research_unlocks_policy_and_only_then_changes_production(self):
        c=json.loads(CATALOG.read_text(encoding="utf8"))
        row=model.combined_demo(c)["run"]
        end=row["end_state"]
        self.assertIn("TECH_WRITING",end["research"]["technology"]["completed"])
        self.assertIn("CIVIC_EARLY_EMPIRE",end["research"]["civic"]["completed"])
        unlock=end["colonization_eligible_since"]
        boosted=0
        for t in row["trajectory"]:
            if t["project_production_applied"]>t["yield_per_tick"]["production"]:
                self.assertEqual(t["project"],"UNIT_SETTLER")
                self.assertGreaterEqual(t["from_turn"],unlock)
                boosted+=1
        self.assertGreater(boosted,0)
        self.assertEqual(end["catalog_housing"],6)
        self.assertEqual(end["known_building_base_culture"],1)
        self.assertEqual(end["synthetic_faith_stock"],60)


if __name__=="__main__":
    unittest.main()
