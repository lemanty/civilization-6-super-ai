from dataclasses import replace
import json
import subprocess
import sys
import unittest

import headless_campaign as c


class CampaignTest(unittest.TestCase):
    def setUp(self):
        self.start,self.jobs,_=c.demo()

    def test_full_60_tick_progression_has_distinct_completed_projects(self):
        a=c.campaign(self.start,self.jobs,60,"fixed-baseline",trace=True)
        self.assertEqual((a["start_turn"],a["end_turn"],a["ticks"]),(0,60,60))
        self.assertEqual(len(a["trajectory"]),60)
        self.assertEqual(a["projects_completed"],7)
        milestones=a["milestones"]
        self.assertEqual([m["project"] for m in milestones],[j.id for j in self.jobs])
        endings=[m["completed_turn"] for m in milestones]
        self.assertEqual(endings,sorted(set(endings)))
        self.assertEqual(milestones[1]["builder_charges_added"],3)
        self.assertEqual(milestones[2]["population_cost"],1)
        self.assertEqual(milestones[3]["base_yield_added"]["food"],1)
        self.assertGreater(a["end_state"]["idle_after_queue_ticks"],0)
        self.assertEqual(a,c.campaign(self.start,self.jobs,60,"fixed-baseline",trace=True))
        self.assertEqual(self.start.turn,0)

    def test_queue_waits_for_pop_and_does_not_spawn_cities(self):
        initial=replace(self.start,population=1,growth_thresholds=())
        blocked=replace(self.jobs[1],minimum_population=2)
        result=c.campaign(initial,(self.jobs[0],blocked),15,"hold",trace=True)
        self.assertEqual(result["projects_completed"],1)
        self.assertGreater(result["end_state"]["waiting_for_population_ticks"],0)
        self.assertEqual(result["end_state"]["next_project"],blocked.id)
        self.assertNotIn("second_city_turn",result["end_state"])

    def test_benchmark_checks_replay_and_capacity_is_conservative(self):
        data=c.benchmark(self.start,self.jobs,60,"hold",3,2)
        self.assertEqual((data["complete_rollouts"],data["turn_steps"]),(6,360))
        self.assertTrue(data["same_frozen_snapshot"])
        self.assertLess(data["conservative_rolling_24h_sim_rollouts"],
                        data["slowest_batch_rollouts_per_second"]*86400)
        for field in ("native replay","training updates","disk I/O"):
            self.assertIn(field,data["scope"])
        with self.assertRaisesRegex(ValueError,"bounded"):
            c.benchmark(self.start,self.jobs,60,"hold",10000,4)

    def test_incompatible_queue_and_horizon_are_rejected(self):
        bad=dict(schema=c.SCHEMA,projects=[dict(id="UNIT_SCOUT",production_cost=16)])
        with self.assertRaisesRegex(ValueError,"frozen"):
            c.queue_from_json(bad,self.start)
        with self.assertRaisesRegex(ValueError,"campaign turns"):
            c.campaign(self.start,self.jobs,61,"hold")

    def test_cli_never_labels_native_rollouts(self):
        r=subprocess.run([sys.executable,"-B",c.__file__,"--demo","--end-turn","60",
                          "--benchmark","2","--batches","1"],text=True,capture_output=True,check=False)
        self.assertEqual(r.returncode,0,r.stderr)
        doc=json.loads(r.stdout)
        self.assertTrue(doc["simulation_only"])
        self.assertFalse(doc["training_labels"])
        self.assertFalse(doc["native_evidence_validated"])
        self.assertEqual(doc["benchmark"]["turn_steps"],120)

    def test_diverse_measurement_exercises_distinct_configs_and_longer_queue(self):
        work=c.diverse_benchmark()
        self.assertEqual((work["independent_configurations"],work["complete_rollouts"],
                         work["turn_steps"]),(360,360,21600))
        self.assertEqual([x["rollouts"] for x in work["by_queue"]],[120,120,120])
        self.assertLess(work["by_queue"][-1]["average_idle_ticks"],
                        work["by_queue"][0]["average_idle_ticks"])


if __name__=="__main__":
    unittest.main()
