import copy
import unittest

from headless_t60_stop_gate import assess, PROFILE, SOURCE
from headless_score_v2 import VERSION
from headless_six_map_screen import OLD_MAPS
from headless_transfer_gate import HELD_OUT
from opening_score import FIELDS as LEGACY


class StopGateTest(unittest.TestCase):
    def setUp(self):
        self.starts={}
        self.pairs=[]
        self.policy="1"*64
        for i,(slot,seed) in enumerate(OLD_MAPS.items()):
            s=dict(slot=slot,map_seed=seed,save_sha256="a"*64,original_capital_plot=i+100,
                   start_state_sha256="b"*64,profile_sha256="c"*64,
                   observation_schema_sha256="d"*64,action_schema_sha256="e"*64)
            self.starts[slot]=s.copy()
            raw=dict(net_food_per_turn=-1,faith_per_turn=0,production_per_turn=100,
                     science_per_turn=100,culture_per_turn=100,net_gold_per_turn=100,
                     technologies=50,civics=40,land_tiles=150,capital_held=1)
            pair=[]
            for kind in ("native_game","offline_replay"):
                pair.append(dict(s,profile=PROFILE,score_version=VERSION,phase="settled_pre_action",
                                 turn=60,source=kind,player=0,scope="empire_all_owned_cities",
                                 raw=raw.copy(),metric_sources=dict.fromkeys(raw,SOURCE[kind]),
                                 original_capital_owned=True,policy_sha256=self.policy,trace_sha256="f"*64))
            self.pairs.append(pair)

    def go(self):
        return assess(self.pairs,self.policy,self.starts,HELD_OUT)

    def test_verified_zero_faith_and_negative_food_are_observations(self):
        self.assertTrue(self.go()["stop_target_reached"])

    def test_legacy_ten_numeric_fields_are_rejected(self):
        self.pairs[0][0]["raw"]=dict.fromkeys(LEGACY,100)
        self.assertEqual(len(self.pairs[0][0]["raw"]),10)
        with self.assertRaisesRegex(ValueError,"exact V2.1"):
            self.go()

    def test_mixed_policy_partial_census_duplicate_holdout_and_imputation(self):
        original=copy.deepcopy(self.pairs)
        for edit,pattern in [
                (lambda: self.pairs[0][1].update(policy_sha256="2"*64),"provenance or policy"),
                (lambda: self.pairs[0][1].update(scope="capital_only"),"provenance or policy"),
                (lambda: self.pairs[0][0]["metric_sources"].update(faith_per_turn="imputed"),"observed"),
                (lambda: self.pairs[0][0].update(original_capital_plot=65),"map identity"),
                (lambda: self.pairs.pop(),"all six"),
                (lambda: self.pairs.append(copy.deepcopy(self.pairs[0])),"duplicate")]:
            self.pairs=copy.deepcopy(original)
            edit()
            with self.assertRaisesRegex(ValueError,pattern):
                self.go()
