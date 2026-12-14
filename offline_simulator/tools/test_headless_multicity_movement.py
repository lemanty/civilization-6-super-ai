import unittest

from headless_multicity_movement import journey


class TestFR3MovementIntegration(unittest.TestCase):
    def test_frozen_policy_founds_at_verified_boundary(self):
        result = journey()
        self.assertEqual((result["start_turn"], result["end_turn"]), (15, 17))
        events = [row["event"] for row in result["decisions"]]
        self.assertEqual([row["action"] for row in events],
                         ["move", "wait", "move", "wait", "move", "found"])
        self.assertEqual([row["movement_cost"] for row in events if row["action"] == "move"],
                         [2, 1, 1])
        found = result["founding_event"]
        self.assertEqual((found["xy"], found["owned_cities"]), ((67, 38), 2))
        self.assertTrue(found["settler_consumed"])
