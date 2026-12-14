import unittest
from headless_t60_gold_reserve_screen import experiment


class GoldReserveScreenTest(unittest.TestCase):
    def test_uses_24_frozen_cases_and_never_claims_empire_score(self):
        report=experiment()
        self.assertEqual(report["actual_simulations"],72)
        self.assertEqual(len(report["rows"]),48)
        self.assertFalse(report["eligible_for_deployment"])
        self.assertFalse(report["stop_target_reached"])
        self.assertIsNone(report["full_t60_score"])
        for condition in report["summary"].values():
            self.assertEqual((condition["tune"]["samples"],condition["check"]["samples"]),(16,8))
