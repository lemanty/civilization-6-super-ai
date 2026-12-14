import copy
import json
import subprocess
import sys
import unittest

import headless_research as r


def incoming(science=0,culture=0):
    return dict(food=4,production=3,gold=2,science=science,culture=culture,faith=1)


class ResearchTest(unittest.TestCase):
    def setUp(self):
        self.fixture=r.demo_input()
        self.rules=r.load_rules(self.fixture["rules"])
        self.start=r.load_state(self.fixture["state"],self.rules)

    def test_effective_cost_cannot_be_guessed_from_raw_cost(self):
        rows=copy.deepcopy(self.fixture["rules"])
        del rows["effective_costs"]["technology"]["TECH_POTTERY"]
        rules=r.load_rules(rows)
        state=r.load_state(dict(turn=1),rules)
        same,e=r.choose(rules,state,"technology","TECH_POTTERY")
        self.assertIs(same,state)
        self.assertEqual(e["reason"],"effective_cost_unavailable")
        rows["effective_costs"]["civic"]["CIVIC_CODE_OF_LAWS"]["speed_factor"]=.5
        with self.assertRaisesRegex(ValueError,"unsupported cost formula"):
            r.load_rules(rows)

    def test_prerequisite_denial_preserves_state(self):
        same,e=r.choose(self.rules,self.start,"technology","TECH_WRITING")
        self.assertIs(same,self.start)
        self.assertEqual(e["missing"],["TECH_POTTERY"])
        same,e=r.choose(self.rules,self.start,"civic","CIVIC_FOREIGN_TRADE")
        self.assertIs(same,self.start)
        self.assertEqual(e["reason"],"unmet_prerequisites")

    def test_separate_progress_and_overflow_and_six_yield_accounting(self):
        s,_=r.choose(self.rules,self.start,"technology","TECH_POTTERY")
        s,_=r.choose(self.rules,s,"civic","CIVIC_CODE_OF_LAWS")
        s,e=r.advance(self.rules,s,incoming(14.25,6.5))
        self.assertEqual([v["status"] for v in e["tracks"]],["completed","advanced"])
        self.assertEqual(s.technology.overflow,2250000)
        self.assertEqual(s.civic.overflow,0)
        self.assertEqual(dict(s.civic.progress),{"CIVIC_CODE_OF_LAWS":6500000})
        s,_=r.choose(self.rules,s,"technology","TECH_WRITING")
        s,e=r.advance(self.rules,s,incoming(3,4))
        self.assertEqual(dict(s.technology.progress),{"TECH_WRITING":5250000})
        self.assertEqual(s.civic.overflow,500000)
        self.assertEqual(r.state_snapshot(s)["gross_yields"],dict(
            food=8,production=6,gold=4,science=17.25,culture=10.5,faith=2))

    def test_switch_policy_retains_partial_progress(self):
        rules=copy.deepcopy(self.fixture["rules"])
        rules["Technologies"].append(dict(TechnologyType="TECH_MINING",Cost=40))
        rules["effective_costs"]["technology"]["TECH_MINING"]=dict(
            cost=25,source="synthetic",modifier_context="no special effects")
        rules=r.load_rules(rules)
        s=r.load_state(dict(turn=1),rules)
        s,_=r.choose(rules,s,"technology","TECH_POTTERY")
        s,_=r.advance(rules,s,incoming(5,0))
        s,_=r.choose(rules,s,"technology","TECH_MINING")
        s,_=r.advance(rules,s,incoming(8,0))
        s,_=r.choose(rules,s,"technology","TECH_POTTERY")
        s,_=r.advance(rules,s,incoming(4,0))
        self.assertEqual(dict(s.technology.progress),{"TECH_MINING":8000000,"TECH_POTTERY":9000000})

    def test_boost_or_idle_with_unknown_policy_denies_whole_turn(self):
        s,_=r.choose(self.rules,self.start,"technology","TECH_POTTERY")
        same,event=r.advance(self.rules,s,incoming(5,6),unsupported_effects=["eureka not supported"])
        self.assertIs(same,s)
        self.assertEqual(event["reason"],"unsupported_research_effects")
        data=copy.deepcopy(self.fixture["rules"])
        data["idle_policy"]="reject_positive_yield"
        rules=r.load_rules(data)
        state=r.load_state(dict(turn=1),rules)
        state,_=r.choose(rules,state,"technology","TECH_POTTERY")
        same,event=r.advance(rules,state,incoming(5,6))
        self.assertIs(same,state)
        self.assertEqual(event["tracks"],["civic"])
        with self.assertRaisesRegex(ValueError,"fingerprint changed"):
            r.advance(rules,self.start,incoming(0,0))

    def test_invalid_prerequisite_graph_and_no_spontaneous_second_completion(self):
        rows=copy.deepcopy(self.fixture["rules"])
        rows["TechnologyPrereqs"].append(dict(Technology="TECH_POTTERY",PrereqTech="TECH_WRITING"))
        with self.assertRaisesRegex(ValueError,"cyclic"):
            r.load_rules(rows)
        s,_=r.choose(self.rules,self.start,"technology","TECH_POTTERY")
        s,_=r.advance(self.rules,s,incoming(100,0))
        self.assertEqual(s.technology.completed,{"TECH_POTTERY"})
        self.assertEqual(s.technology.overflow,88000000)
        self.assertIsNone(s.technology.active)

    def test_cli_never_labels_native(self):
        out=subprocess.run([sys.executable,"-B",r.__file__,"--demo"],text=True,capture_output=True,check=False)
        self.assertEqual(out.returncode,0,out.stderr)
        meta=json.loads(out.stdout)
        self.assertTrue(meta["simulation_only"])
        self.assertFalse(meta["training_labels"])
        self.assertFalse(meta["native_evidence_validated"])
        self.assertTrue(any(e.get("reason")=="unmet_prerequisites" for e in meta["events"]))
        self.assertEqual(meta["end"]["technology"]["completed"],["TECH_POTTERY"])
        self.assertEqual(meta["end"]["civic"]["completed"],["CIVIC_CODE_OF_LAWS"])


if __name__=="__main__":
    unittest.main()
