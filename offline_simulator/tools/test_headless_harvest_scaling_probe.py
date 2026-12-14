from dataclasses import replace
import unittest

from headless_harvest_scaling_probe import HarvestFrame, check_tooltip, rank_frames


def frame(key, tech, civic):
    techs = tuple(f"TECH_{i}" for i in range(77))
    civics = tuple(f"CIVIC_{i}" for i in range(61))
    return HarvestFrame(key, frozenset(techs[:tech]), frozenset(civics[:civic]),
                        frozenset(techs), frozenset(civics), 10, True, True)


class HarvestScalingProbeTest(unittest.TestCase):
    def test_select_cases_in_both_directions(self):
        results = rank_frames([frame("a0", 0, 0), frame("t", 3, 1), frame("c", 1, 3)])
        self.assertEqual([(r["key"],r["leader"],r["separated_pairs"]) for r in results],
                         [("c","civic",6),("t","tech",6),("a0","tie",0)])
        self.assertEqual(tuple(results[0]["candidates"].values()), (13,14,11,15))
        self.assertEqual(tuple(results[1]["candidates"].values()), (12,13,11,14))

    def test_quote_check_cannot_confirm_settlement_or_force_formula(self):
        a,b = frame("t",3,1), frame("same",0,0)
        self.assertEqual(check_tooltip(a,13)["matches"], ("final_only_max",))
        self.assertFalse(check_tooltip(a,13)["settlement_verified"])
        self.assertEqual(check_tooltip(a,99)["status"], "none_match")
        self.assertEqual(check_tooltip(b,10)["status"], "ambiguous")

    def test_missing_inputs_and_duplicate_identity_fail_closed(self):
        a=frame("t",3,1)
        for kw in ({"can_harvest":None}, {"unmodified":False}, {"effective_base":True},
                   {"tech_tree":frozenset()}, {"civic_done":frozenset({"CIVIC_OUTSIDE"})}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                rank_frames([replace(a, **kw)])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            rank_frames([a,a])
