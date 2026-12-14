import unittest
from headless_t60_opening_candidate import select
from headless_transfer_gate import HELD_OUT


class DevelopmentPairsTest(unittest.TestCase):
    def test_frozen_candidate_has_development_evidence_not_a_stop_score(self):
        doc=select()
        self.assertTrue(doc["recommend_fresh_paired_validation"])
        self.assertEqual(len(doc["maps"]),3)
        self.assertFalse(HELD_OUT & doc["maps"].keys())
        self.assertFalse(doc["stop_target_reached"])
        self.assertIsNone(doc["full_v21_mean"])
        self.assertAlmostEqual(doc["delta_mean"],1.1906333333)
        self.assertAlmostEqual(doc["earlier_city_average_turns"],10/3)
