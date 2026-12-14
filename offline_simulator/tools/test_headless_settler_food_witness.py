from pathlib import Path
import unittest

from headless_fr3_production_witness import read, settler_diagnostic


class SettlerFoodWitness(unittest.TestCase):
    def test_real_completion_changes_food_increment(self):
        rows = read(Path(__file__).resolve().parents[1] /
                    "runs/native-fr3-settler-quotes-01.jsonl")
        result = settler_diagnostic(rows)
        diagnostic = result["food_diagnostic"]
        self.assertEqual((result["population_before"], result["population_after"]), (3,2))
        self.assertEqual(result["simulator_pre_action_food_prediction"], 7)
        self.assertEqual(result["engine_food_after_completion"], 6)
        self.assertEqual(diagnostic["predicted_using_observed_new_rate"], 6)
        self.assertTrue(diagnostic["matches_using_observed_new_rate"])
        self.assertFalse(diagnostic["independent_prediction"])
        rows[-2]["food_stock"] = 11
        with self.assertRaisesRegex(ValueError, "growth-crossing"):
            settler_diagnostic(rows)
