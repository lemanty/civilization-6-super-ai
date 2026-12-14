import unittest
from pathlib import Path

from headless_jp2_holy_site_audit import audit, screen


RATES = dict(mountain={"TERRAIN_GRASS_MOUNTAIN": 1, "TERRAIN_DESERT_MOUNTAIN": 1},
             desert={"TERRAIN_DESERT": 1, "TERRAIN_DESERT_HILLS": 1},
             japan=1, base=1, base_every=2, plaza=1)


class HolySiteAuditTest(unittest.TestCase):
    def test_japan_replaces_pair_rule_and_desert_mountain_is_not_desert(self):
        tiles = ["TERRAIN_DESERT_MOUNTAIN", "TERRAIN_DESERT", "TERRAIN_DESERT_HILLS"] + ["TERRAIN_GRASS"] * 3
        districts = [None, "DISTRICT_GOVERNMENT", "DISTRICT_CITY_CENTER", "DISTRICT_WONDER",
                     "DISTRICT_CAMPUS", None]
        self.assertEqual(screen(tiles, districts, RATES, japan=False, folklore=False), 3)
        self.assertEqual(screen(tiles, districts, RATES, folklore=False), 5)
        self.assertEqual(screen(tiles, districts, RATES), 7)

    def test_incomplete_ring_is_not_scraped_as_zero(self):
        with self.assertRaises(ValueError):
            screen(["TERRAIN_DESERT"] * 5, [None] * 6, RATES)

    def test_native_checkpoint_localizes_but_does_not_assign_bonus(self):
        path = Path(__file__).resolve().parents[1] / "runs/jp2-demo-capture-20261210/t61.json"
        if not path.is_file():
            self.skipTest("local demonstration fixture not distributed")
        result = audit(path, RATES)
        self.assertEqual(result["native_sum"], 66)
        self.assertEqual(result["combined_sum"], 60)
        self.assertEqual(result["shared_neighbors_of_misses_only"], [2343])
        self.assertFalse(result["eligible_for_training"])
