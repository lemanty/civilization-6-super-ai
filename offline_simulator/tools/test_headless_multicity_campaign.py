import json
from pathlib import Path
import unittest

from headless_multicity_campaign import replay
from headless_multicity_movement import journey

R = Path(__file__).resolve().parents[1] / "runs"

def read(name):
    return json.loads((R/name).read_text("utf-8"))

class MultiCityCampaign(unittest.TestCase):
    def test_model_settles_and_both_queues_tick_until_t60(self):
        movement = journey()
        result = replay(read("native-fr3-two-city-t17-economy-01.json"),
                        dict(YIELD_PRODUCTION=2,YIELD_GOLD=5),
                        read("headless-native-rules-with-movement.json"),movement,
                        read("native-fr3-economy-01.json"))
        self.assertEqual(result["city_found_turn"],17)
        self.assertTrue(movement["founding_event"]["settler_consumed"])
        self.assertEqual([r["turn"] for r in result["turns"]],list(range(18,61)))
        self.assertTrue(all(len(r["city_events"])==2 for r in result["turns"]))
        self.assertTrue(all(c["buildings"]==["BUILDING_MONUMENT"] for c in result["t60_cities"].values()))
        self.assertIsNone(result["full_v21"])
