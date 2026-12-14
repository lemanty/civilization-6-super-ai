import unittest
from pathlib import Path

from headless_fr2_expansion_witness import compare, landmarks


class ExpansionAudit(unittest.TestCase):
    def setUp(self):
        self.native = landmarks(Path(__file__).resolve().parents[1] /
                                "runs/fr2-canary-t21-20261210")

    def test_real_archive(self):
        self.assertEqual(self.native["queue_first_observed"], 5)
        self.assertEqual(self.native["pre_action"][0]["turn"], 11)
        self.assertEqual(self.native["second_city"]["turn"], 19)
        self.assertEqual(self.native["second_city"]["xy"], [54, 38])
        self.assertFalse(self.native["path_between_samples_verified"])

    def test_comparator_reports_earliest_gap_without_claiming_parity(self):
        timeline = [dict(from_turn=t, turn=t+1, settlers_before=[], actions=[],
                         orders={"capital":"UNIT_SETTLER"} if t == 5 else {})
                    for t in range(1, 21)]
        trial = dict(timeline=timeline)
        self.assertEqual(compare(self.native, trial)["first_difference"]["field"],
                         "first_produced_settler_turn")
        for r in self.native["pre_action"]:
            timeline[r["turn"]-1]["settlers_before"].append(
                dict(id="test_unit", origin="production", xy=r["xy"], moves=r["moves"]))
        timeline[0]["actions"].append(dict(action="found", turn=1, xy=[55,34]))
        timeline[18]["actions"].append(dict(action="found", turn=19, xy=[54,38]))
        self.assertIsNone(compare(self.native, trial)["first_difference"])
        self.assertFalse(compare(self.native, trial)["parity_verified"])
        timeline[14]["settlers_before"][0]["moves"] = 1
        self.assertEqual(compare(self.native, trial)["first_difference"]["turn"], 15)
        with self.assertRaises(ValueError):
            compare(self.native, dict(timeline=timeline[:14]))
