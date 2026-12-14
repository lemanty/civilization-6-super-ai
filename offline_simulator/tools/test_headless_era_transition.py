import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import headless_era_transition as era


class EraTransitionTests(unittest.TestCase):
    def test_all_inclusive_boundaries_without_fixed_threshold(self):
        for end,prior,age in [(23,"normal","dark"),(24,"normal","normal"),
                              (31,"dark","normal"),(32,"dark","heroic"),
                              (32,"normal","golden"),(32,"golden","golden"),
                              (32,"heroic","golden")]:
            with self.subTest(end=end, prior=prior):
                r=era.demo()
                r.update(end_score=end,prior_age=prior,observed_next_age=age)
                r.pop("dedication_offer")
                report=era.evaluate(r)
                self.assertEqual(report["derived_age"],age)
                self.assertEqual(report["status"],"matches_observed_age")
        r=era.demo()
        r["thresholds"]["golden_min"]=50
        r.pop("dedication_offer")
        self.assertEqual(era.evaluate(r)["status"],"observed_age_conflict")

    def test_preview_and_earned_basis_do_not_offer_dedications(self):
        r=era.demo()
        r.update(phase="preview",observed_next_age=None)
        r.pop("dedication_offer")
        r["thresholds"].update(basis="earned_in_era",normal_min=10,golden_min=22)
        report=era.evaluate(r)
        self.assertEqual(report["score"]["used_for_threshold"],22)
        self.assertEqual(report["derived_age"],"heroic")
        self.assertEqual(report["status"],"preview_only")
        self.assertIsNone(report["dedication_eligibility_context"])

    def test_hd_unknown_or_different_scope_is_not_supported(self):
        r=era.demo()
        r.update(hd_condition="enabled")
        r["thresholds"].update(hd_condition="enabled")
        for m in r["moments"]:
            m.update(hd_condition="enabled")
        self.assertIsNone(era.evaluate(r)["derived_age"])
        r["age_resolution_contract"].update(hd_condition="enabled",evidence_id="mode-proof")
        self.assertEqual(era.evaluate(r)["derived_age"],"heroic")
        r["thresholds"].update(player=33)
        with self.assertRaisesRegex(ValueError,"threshold captures"):
            era.evaluate(r)

    def test_wonder_moments_require_points_and_readback_not_just_id(self):
        for patch in [lambda e:e.update(status="requested"),
                      lambda e:e.update(score_after=18),
                      lambda e:e.update(confirmed_points=4),
                      lambda e:e.update(completed_wonder_id=""),
                      lambda e:e.update(turn=44),
                      lambda e:e.update(player=1)]:
            r=era.demo()
            patch(r["moments"][0])
            with self.assertRaises(ValueError):
                era.evaluate(r)
        r=era.demo()
        report=era.evaluate(r)
        self.assertEqual(report["score"]["earned"],22)
        self.assertEqual(report["moments"]["confirmed_points"],3)
        self.assertEqual(report["moments"]["unattributed_points"],19)
        r["moments"].append(copy.deepcopy(r["moments"][0]))
        with self.assertRaisesRegex(ValueError,"duplicate moment"):
            era.evaluate(r)

    def test_missing_actual_age_or_mismatching_offer_fails_closed(self):
        r=era.demo()
        r.pop("observed_next_age")
        self.assertEqual(era.evaluate(r)["status"],"final_age_not_observed")
        self.assertIsNone(era.evaluate(r)["dedication_eligibility_context"])
        r=era.demo()
        r["dedication_offer"]["age"]="normal"
        with self.assertRaisesRegex(ValueError,"different scope"):
            era.evaluate(r)

    def test_native_archive_has_no_normal_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"events.jsonl"
            f.write_text("\n".join(json.dumps(dict(stage="era",civilization="CIVILIZATION_JAPAN",
                                                    golden="false",golden_threshold=str(v)))
                                   for v in [19,31,49]),encoding="utf8")
            report=era.audit_jp([f])
            self.assertEqual(report["observed_golden_thresholds"],[19,31,49])
            self.assertFalse(report["age_resolution_available"])

    def test_cli_demo(self):
        proc=subprocess.run([sys.executable,"-B",era.__file__,"--demo"],
                            capture_output=True,text=True,check=False)
        self.assertEqual(proc.returncode,0,proc.stderr)
        report=json.loads(proc.stdout)
        self.assertTrue(report["simulation_only"])
        self.assertFalse(report["training_labels"])
        self.assertEqual(report["derived_age"],"heroic")
        self.assertEqual(report["dedication_eligibility_context"]["choice_count"],3)


if __name__=="__main__":
    unittest.main()
