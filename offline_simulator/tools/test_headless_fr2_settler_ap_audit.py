import copy
import json
from pathlib import Path
import unittest

from headless_fr2_settler_ap_audit import compare_settler_steps, observed_opening_exit


class SettlerAPAudit(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]
        self.fixture=json.loads((root/"fixtures/fr2-native-expansion-religion-readback.json").read_text())
        s=(55,34); m=(54,35); t=(54,36)
        self.first=dict(turn=17,unit_id="produced-17-0",action="move",source=s,xy=m,
                        cost=1,moves_before=2,moves_after=1)
        self.second=dict(self.first,source=m,xy=t,moves_before=1,moves_after=0)
        self.trial=dict(timeline=[
            dict(from_turn=16,economic={"birth_requests":[{"turn":17}]},actions=[]),
            dict(from_turn=17,economic={"birth_requests":[]},actions=[self.first,self.second])])

    def test_direction_and_remaining_ap_make_distinct_cases(self):
        def results():
            return [e["result"] for e in compare_settler_steps(self.fixture,self.trial)["steps"]]
        self.assertEqual(results(),["ap_delta_agrees","ap_delta_agrees"])
        self.second.update(moves_before=2,moves_after=1)
        self.assertEqual(results(),["ap_delta_agrees","entry_ap_differs"])
        self.second["source"],self.second["xy"]=self.second["xy"],self.second["source"]
        self.assertEqual(results(),["ap_delta_agrees","no_matching_witness"])
        self.first["moves_after"]=0
        with self.assertRaisesRegex(ValueError,"inconsistent simulator"):
            results()

    def test_rejects_mixed_turn_or_moved_warrior(self):
        for key in ("turn","units"):
            with self.subTest(key=key):
                fixture=copy.deepcopy(self.fixture)
                row=fixture["logs"]["moves"]["rows"][1]["data"]
                if key=="turn":
                    row["turn"]+=1
                else:
                    row["units"][1][-1]=0
                with self.assertRaises(ValueError):
                    observed_opening_exit(fixture)
