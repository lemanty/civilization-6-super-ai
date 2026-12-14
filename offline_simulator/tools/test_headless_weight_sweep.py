from dataclasses import replace
import json
import subprocess
import sys
import unittest

import headless_weight_sweep as sweep


class WeightSweepTest(unittest.TestCase):
    def test_reserve_is_respected_and_alternatives_are_legal(self):
        cases={n:st for n,_,st in sweep.synthetic_cases()}
        state=cases["tight-wallet"]
        low=sweep.Weights(1,1,.05,0)
        high=sweep.Weights(1,1,.05,25)
        self.assertEqual(sweep.select_action(state,low),"buy_tile:c")
        self.assertEqual(sweep.select_action(state,high),"hold")
        for state in cases.values():
            self.assertIn(sweep.select_action(state,low),sweep.sim.legal_actions(state))
            self.assertIn(sweep.select_action(state,high),sweep.sim.legal_actions(state))

    def test_no_holdout_selection_and_reproducible_disagreement(self):
        cases=sweep.synthetic_cases()
        cfg=sweep.weight_grid([1,3],[1,3],[.05,.2],[0,25])
        out=sweep.sweep(cases,cfg,12)
        no_check=sweep.sweep([row for row in cases if row[1]=="tune"],cfg,12)
        self.assertEqual([r["weights"] for r in out["candidates"]],
                         [r["weights"] for r in no_check["candidates"]])
        self.assertEqual(out,sweep.sweep(cases,cfg,12))
        alternatives={x["case"]:list(x["alternatives"]) for x in out["first_action_disagreements"]}
        self.assertEqual(alternatives["tight-wallet"],["buy_tile:c","hold"])
        self.assertIn("buy_builder",alternatives["strong-owned-work"])
        self.assertEqual(len(out["cases"]),6)

    def test_bad_weights_and_leaked_maps_rejected(self):
        for field in ([float("nan"),1],[float("inf")],[-1],[25]):
            with self.assertRaises(ValueError):
                sweep.weight_grid(field,[1],[.2],[0])
        st=sweep.synthetic_cases()[0][2]
        with self.assertRaisesRegex(ValueError,"both splits"):
            sweep.sweep([("a","tune",st),("b","check",replace(st,fingerprint="another"))],
                        [sweep.BASELINE],5)

    def test_cli_flags_candidates_only(self):
        r=subprocess.run([sys.executable,"-B",sweep.__file__,"--turns","12","--top","3","--summary-only"],
                         capture_output=True,text=True,check=False)
        self.assertEqual(r.returncode,0,r.stderr)
        states=json.loads(r.stdout)
        self.assertEqual(states["candidate_count"],16)
        self.assertEqual(len(states["candidates"]),3)
        self.assertTrue(states["simulation_only"])
        self.assertFalse(states["native_evidence_validated"])
        self.assertFalse(states["policy_promotion"])


if __name__=="__main__":
    unittest.main()
