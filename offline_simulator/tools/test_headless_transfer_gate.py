import copy
import unittest
import headless_transfer_gate as gate


def pair(slot, all_phases=True):
    rows=[]
    required=set(gate.PHASES)
    if slot[5:7]=="FR":
        required.remove("era_faith")
    if not all_phases:
        required={"growth"}
    for turn,phase in enumerate(sorted(required),1):
        rows.append(dict(turn=turn,phase=phase,action="TEST_ACTION",accepted=True,
                         legal_actions=["TEST_ACTION"],after=dict.fromkeys(gate.PHASES[phase],1)))
    native=dict(schema=gate.SCHEMA,source="native_game",slot=slot,map_seed=gate.OLD_MAPS[slot],steps=rows)
    native.update({k:"1"*64 for k in gate.START_FIELDS[2:]})
    off=copy.deepcopy(native)
    off["source"]="offline_replay"
    return native,off


class TransferGateTest(unittest.TestCase):
    def setUp(self):
        self.saves=dict.fromkeys(gate.HELD_OUT,"1"*64)
        self.pairs=[pair(slot) for slot in sorted(gate.HELD_OUT)]

    def test_absent_or_one_heldout_fails(self):
        self.assertFalse(gate.report([],self.saves)["trace_gate_passed"])
        self.assertFalse(gate.report(self.pairs[:1],self.saves)["trace_gate_passed"])

    def test_interface_shape_and_action_mask(self):
        self.pairs[0][1]["steps"][0]["legal_actions"]=[]
        result=gate.report(self.pairs,self.saves)
        self.assertFalse(result["trace_gate_passed"])
        self.assertEqual(result["results"][0]["affected_fields"],["legal_actions"])

    def test_identical_final_state_does_not_hide_intermediate_error(self):
        off=self.pairs[1][1]
        row=next(x for x in off["steps"] if x["phase"]=="growth")
        row["after"]["population"]+=1
        result=gate.report(self.pairs,self.saves)
        self.assertEqual(result["results"][1]["affected_fields"],["population"])

    def test_provenance_and_scope_are_required(self):
        n,o=self.pairs[0]
        o["profile_sha256"]="2"*64
        with self.assertRaises(ValueError):
            gate.compare(n,o,self.saves)
        n,o=pair(n["slot"],False)
        self.assertEqual(gate.compare(n,o,self.saves)["status"],"partial")

    def test_matched_fixture_cannot_deploy(self):
        result=gate.report(self.pairs,self.saves)
        self.assertTrue(result["trace_gate_passed"])
        self.assertFalse(result["production_allowed"])


if __name__=="__main__":
    unittest.main()
