import copy
from dataclasses import replace
import unittest

import headless_campaign as camp
import headless_opening as sim
from headless_production_replay import ProductionEvidence


def fixture():
    row=sim.demo_snapshot()
    row["city"].update(turn=0,population=2,food_stock=0)
    row["project"].update(id="UNIT_SCOUT",production_cost=100)
    state=sim.snapshot(row)
    jobs,_=camp.queue_from_json(dict(schema=camp.SCHEMA,projects=[
        dict(id="UNIT_SCOUT",production_cost=100),
        dict(id="UNIT_BUILDER",production_cost=100),
    ]),state)
    p=dict(source="synthetic_test",snapshot_fingerprint=state.fingerprint,map_id=state.map_id,
           ruleset=state.ruleset,game_speed=state.game_speed,quotes=[
        dict(order=0,turn=0,project="UNIT_SCOUT",population=2,cost=7),
        dict(order=1,turn=2,project="UNIT_BUILDER",population=2,cost=9),
    ],carry=[dict(order=0,turn=2,project="UNIT_SCOUT",population=2,gross_excess=1,credit=1)])
    return state,jobs,p


class MeasuredProductionTest(unittest.TestCase):
    def test_capture_changes_schedule_and_credits_once(self):
        s,j,p=fixture()
        run=camp.campaign(s,j,8,"hold",trace=True,measured_production=ProductionEvidence(s,p))
        self.assertEqual([x["completed_turn"] for x in run["milestones"]],[2,4])
        self.assertEqual([x["production_stock"] for x in run["trajectory"][:4]],[4,7,5,9])
        self.assertEqual(run["trajectory"][1]["verified_carry_pending"],1)
        self.assertEqual(run["trajectory"][2]["verified_carry_pending"],0)
        no_credit=copy.deepcopy(p)
        no_credit["carry"][0]["credit"]=0
        run2=camp.campaign(s,j,8,"hold",measured_production=ProductionEvidence(s,no_credit))
        self.assertEqual([x["completed_turn"] for x in run2["milestones"]],[2,5])

    def test_missing_and_wrong_context_stop_replay(self):
        s,j,p=fixture()
        with self.assertRaises(ValueError):
            ProductionEvidence(replace(s,map_id="a-different-map"),p)
        p["quotes"].pop()
        with self.assertRaisesRegex(ValueError,"missing matching effective quote"):
            camp.campaign(s,j,8,"hold",measured_production=ProductionEvidence(s,p))

    def test_cannot_turn_fixture_into_native_evidence(self):
        s,_,p=fixture()
        p["source"]="native_game"
        with self.assertRaisesRegex(ValueError,"synthetic"):
            ProductionEvidence(s,p)


if __name__=="__main__":
    unittest.main()
