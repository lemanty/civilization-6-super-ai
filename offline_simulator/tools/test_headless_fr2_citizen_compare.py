from decimal import Decimal
import unittest

from headless_fr2_citizen_compare import compare, PHASE
from native_fr2_citizen_probe import PLOTS


class FR2CitizenCompareTest(unittest.TestCase):
    def setUp(self):
        self.frame = dict(map_sha256="a"*64, profile_sha256="b"*64, start_sha256="c"*64,
                          action_prefix_sha256="d"*64, turn=1, player=0, city_id="65536",
                          city_center=[55,34], phase=PHASE)
        self.native = dict(context=dict(self.frame), turn=1, city_id=65536,
                           managed_plots={p:dict(assigned=int(i==0),locked=0)
                                          for i,p in enumerate(PLOTS)},
                           worker_lock_state_verified=True, neutral_focus_verified=True,
                           city_yields=dict(FOOD="3", PRODUCTION="6", SCIENCE="3.25"),
                           empire_science="3.5")
        self.diagnostic = dict(context=dict(self.frame), archive_worker=["archived"],
                               candidate_coordinates={p:"archived" if i==0 else str(p)
                                                      for i,p in enumerate(PLOTS)},
                               default_gross=dict(food=3,production=6),
                               pinned_worker_gross=dict(food=3,production=6),
                               simulated_science_per_turn=dict(default=2.5,pinned_worker_diagnostic=3.5))

    def read(self):
        return compare(self.native,self.diagnostic,self.frame)

    def test_assignment_differs_only_when_matched_replay_closes_gap(self):
        report=self.read()
        self.assertEqual(report["status"],"assignment_difference")
        self.assertEqual(report["auto_delta"]["empire_science"],Decimal(-1))
        self.assertEqual(report["native_city_science"],Decimal("3.25"))
        self.native["managed_plots"][PLOTS[0]]["locked"]=1
        self.assertEqual(self.read()["status"],"assignment_control_needed")
        self.native["empire_science"]="3.501953125"
        self.assertEqual(self.read()["status"],"ledger_or_missing_modifiers")

    def test_partial_scope_or_different_assignment_is_not_a_mismatch(self):
        self.native["worker_lock_state_verified"]=False
        self.assertEqual(self.read()["status"],"incomplete_native_management")
        self.native["worker_lock_state_verified"]=True
        self.native["empire_science"]=None
        self.assertEqual(self.read()["status"],"incomplete_native_rates")
        self.diagnostic["archive_worker"]=["other"]
        self.assertEqual(self.read()["status"],"pinned_arm_worker_not_native")

    def test_mismatched_phase_or_identity_rejected(self):
        self.diagnostic["context"]["phase"]="post_tick"
        with self.assertRaises(ValueError):
            self.read()
        self.diagnostic["context"]["phase"]=PHASE
        self.diagnostic["context"]["action_prefix_sha256"]="e"*64
        with self.assertRaises(ValueError):
            self.read()
