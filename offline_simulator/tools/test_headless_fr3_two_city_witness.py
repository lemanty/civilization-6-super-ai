import json
from pathlib import Path
import unittest

from headless_fr3_two_city_witness import replay


class TestFranceTwoCityWitness(unittest.TestCase):
    def test_real_initial_ledger_and_worker_gap(self):
        runs = Path(__file__).resolve().parent.parent / "runs"
        economy = json.loads((runs / "native-fr3-two-city-t17-economy-01.json").read_text("utf-8"))
        edge = [json.loads(line) for line in
                (runs / "native-fr3-two-city-t18-boundary-01.jsonl").read_text("utf-8").splitlines()]
        result = replay(economy, edge)
        self.assertTrue(result["all_ledger_transitions_match"])
        self.assertEqual(result["t17_aggregate"]["total_production"], 9)
        raw = result["capital_tile_only"]
        self.assertEqual((raw["production"], raw["production_with_native_workers"],
                          raw["native_effective_production"]), (4, 5, 7))
        self.assertNotEqual(list(result["cities"]["131073"]["worked"]), result["cities"]["131073"]["native_worked"])
        pair=result["child_worker_pair"]
        self.assertEqual(pair["greedy"]["worked"],("2804",))
        self.assertEqual(pair["observed_replay"]["worked"],("2953",))
        for label in pair:
            self.assertEqual((pair[label]["food_stock"],pair[label]["production_stock"]),(.5,2))
        self.assertFalse(result["training_ready"])
        palace = dict(YIELD_PRODUCTION=2, YIELD_GOLD=5, YIELD_SCIENCE=2, YIELD_CULTURE=1)
        variant = replay(economy, edge, palace)["palace_variant"]["city_results"]
        self.assertEqual(variant["65536"]["t17_computed"], [3, 7, 5])
        for city in variant.values():
            self.assertTrue(city["rates_match"])
            self.assertTrue(city["ledger_matches"])
        no_palace = dict(palace, YIELD_PRODUCTION=0, YIELD_GOLD=0)
        reduced = replay(economy, edge, no_palace)["palace_variant"]["city_results"]
        self.assertEqual(reduced["65536"]["t17_computed"], [3, 5, 0])
        self.assertFalse(reduced["65536"]["rates_match"])
        self.assertTrue(reduced["131073"]["rates_match"])
        changed = [dict(row) for row in edge]
        after = next(row for row in changed if row["stage"] == "after")
        after["native"] = after["native"].replace("131073|1|0.5", "131073|1|0.6")
        self.assertFalse(replay(economy, changed)["all_ledger_transitions_match"])
