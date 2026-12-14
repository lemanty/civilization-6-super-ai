from collections import Counter
import unittest
from unittest.mock import patch

import headless_robust_sweep as r


class RobustSweep(unittest.TestCase):
    def test_prespecified_distinct_family_and_grid_counts(self):
        cases,groups=r.scenarios()
        self.assertEqual(len({s.fingerprint for _,_,s in cases}),24)
        self.assertEqual(Counter(split for _,split,_ in cases),{"tune":16,"check":8})
        self.assertEqual(Counter(groups.values()),{g:4 for g in set(groups.values())})
        self.assertTrue({groups[n] for n,s,_ in cases if s=="tune"}.isdisjoint(
                        {groups[n] for n,s,_ in cases if s=="check"}))
        self.assertEqual(len(r.weights.weight_grid(*r.PRESET_GRID)),180)

    def test_small_grid_report_has_paired_metrics_and_no_promotion(self):
        with patch.object(r,"PRESET_GRID",([1],[1,2],[.12],[0])),patch.object(r,"TURN_BUDGET",5):
            out=r.report(True)
        self.assertEqual(out["ranked_combos"],48)
        self.assertEqual(len(out["full_grid"]),48)
        self.assertEqual(len({(r["candidate_rank"],r["case"]) for r in out["full_grid"]}),48)
        self.assertFalse(out["policy_promotion"])
        self.assertEqual(out["metrics_by_split"]["check"]["n"],8)
        for case in out["comparisons"]:
            self.assertIn("gold_spent",case["candidate"])
            self.assertIn("min_gold_after_purchase",case["candidate"])
            if case["finish_turn_delta"] is not None:
                self.assertIsNotNone(case["baseline"]["project_completed_turn"])
                self.assertIsNotNone(case["candidate"]["project_completed_turn"])
            changed=case["first_different_action"]
            if changed:
                self.assertNotEqual(changed["baseline"],changed["candidate"])


if __name__=="__main__":
    unittest.main()
