from copy import deepcopy
import unittest
from unittest.mock import patch

from headless_empire_turn import demo_spec, simulate
from headless_research import demo_input


def catalog_fixture():
    tables = deepcopy(demo_input()["rules"])
    tables.update(Terrains=[{"TerrainType": "TERRAIN_GRASS"}],
                  Terrain_YieldChanges=[{"TerrainType": "TERRAIN_GRASS",
                                        "YieldType": "YIELD_FOOD", "YieldChange": 2}],
                  Yields=[{"YieldType": "YIELD_"+x} for x in
                          ("FOOD", "PRODUCTION", "GOLD", "SCIENCE", "CULTURE", "FAITH")])
    return {"tables": tables, "provenance": {"source": "synthetic-fixture"}}


class OfflineEmpireTurnTest(unittest.TestCase):
    def test_six_yields_and_two_queues_integrate_without_a_socket(self):
        with patch("socket.socket", side_effect=AssertionError("unexpected game I/O")):
            out = simulate(catalog_fixture(), demo_spec())
        end = out["observations"][-1]
        self.assertEqual(len(out["observations"]), 4)
        self.assertEqual(end["research"]["technology"]["completed"], ["TECH_POTTERY"])
        self.assertEqual(end["research"]["civic"]["completed"], ["CIVIC_CODE_OF_LAWS"])
        self.assertEqual((end["treasury"], end["faith_stock"], end["yields"]["food"]), (33, 4, 4))
        self.assertTrue(end["unresolved_effects"])
        self.assertFalse(out["training_labels"])

    def test_unknown_effect_pauses_without_advancing(self):
        spec = demo_spec()
        spec["turns"][0]["unsupported_research_effects"] = ["unknown governor bonus"]
        out = simulate(catalog_fixture(), spec)
        self.assertEqual(len(out["observations"]), 1)
        self.assertEqual(out["observations"][0]["status"], "blocked")

    def test_capture_cannot_be_claimed_equal_to_native(self):
        spec = demo_spec()
        spec["input_source"] = "captured"
        with self.assertRaisesRegex(ValueError, "synthetic"):
            simulate(catalog_fixture(), spec)
