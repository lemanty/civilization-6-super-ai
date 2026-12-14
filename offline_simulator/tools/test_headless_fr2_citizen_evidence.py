import unittest

from headless_fr2_foundation_witness import citizen_lock_evidence


class EvidenceTest(unittest.TestCase):
    def test_worked_does_not_imply_lock_or_neutral_focus(self):
        report = citizen_lock_evidence(
            {"tiles": [{"id": 1, "workers": 1, "locked": 0},
                       {"id": 2, "workers": 0, "locked": 0}]},
            plot_ids={1: "1_1", 2: "2_2"})
        self.assertEqual(report["worked"], ["1_1"])
        self.assertEqual(report["locked"], [])
        self.assertIsNone(report["focus_flags"])
        self.assertIsNone(report["raw_city_science"])
        self.assertFalse(report["neutral_default_verified"])

    def test_absent_lock_is_not_unlocked_and_observed_lock_is_distinct(self):
        a = {"id": 1, "workers": 1, "locked": 1}
        b = {"id": 2, "workers": 0}
        ids = {1: "1_1", 2: "2_2"}
        self.assertIsNone(citizen_lock_evidence({"tiles": [a,b]}, plot_ids=ids)["locked"])
        self.assertEqual(citizen_lock_evidence(
            {"tiles": [a,dict(b,locked=0)]}, plot_ids=ids)["locked"], ["1_1"])

    def test_cannot_join_different_candidate_sets(self):
        with self.assertRaises(ValueError):
            citizen_lock_evidence({"tiles": [{"id": 1, "workers": 1, "locked": 0}]},
                                  plot_ids={2: "2_2"})
