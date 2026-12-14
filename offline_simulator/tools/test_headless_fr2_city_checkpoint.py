import copy
import json
from pathlib import Path
import unittest

from headless_fr2_city_checkpoint import run


class CheckpointTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.archive = json.loads((root/"fixtures/fr2-native-expansion-religion-readback.json").read_text())
        cls.catalog = json.loads((root/"runs/headless-native-rules-with-movement.json").read_text())

    def test_capital_and_two_city_tick_are_separate(self):
        result = run(self.archive,self.catalog)
        self.assertFalse(result["autonomous"])
        self.assertFalse(result["training_ready"])
        intervals = result["intervals"]
        cap = intervals["capital"]
        self.assertEqual((cap["from_turn"],cap["to_turn"],cap["simulated_treasury"]),(1,2,10))
        self.assertEqual(cap["cities"][0]["no_housing_penalty_food_stock"],1)
        pair = intervals["two_city"]
        self.assertEqual((pair["from_turn"],pair["to_turn"],pair["simulated_treasury"]),(16,17,109))
        self.assertTrue(pair["treasury_matches"])
        city = pair["cities"][1]
        self.assertFalse(city["housing_only_matches"])
        self.assertEqual(city["no_housing_penalty_error"],0.148437)

    def test_outcome_is_not_used_to_seed_simulation(self):
        archive = copy.deepcopy(self.archive)
        end = archive["logs"]["second_city"]["rows"][-1]["data"]
        end["cities"][1][7] = 7
        end["gold"] = 121
        result = run(archive,self.catalog)["intervals"]["two_city"]
        self.assertEqual(result["simulated_treasury"],109)
        self.assertEqual(result["cities"][1]["no_housing_penalty_food_stock"],1)
        self.assertFalse(result["treasury_matches"])

    def test_wrong_source_and_mixed_tick_are_rejected(self):
        archive = copy.deepcopy(self.archive)
        archive["save_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError,"pinned France 2"):
            run(archive,self.catalog)
        archive = copy.deepcopy(self.archive)
        archive["logs"]["second_city"]["rows"][-1]["data"]["turn"] += 1
        with self.assertRaisesRegex(ValueError,"one paired native tick"):
            run(archive,self.catalog)
