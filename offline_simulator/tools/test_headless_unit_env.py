import copy
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import headless_unit_env as movement


class UnitBoundary(unittest.TestCase):
    def test_fr3_real_settler_route_and_founding_boundary(self):
        capital = (68, 34)
        route = ((68, 35), (68, 36), (67, 37), (67, 38))
        target = route[-1]
        row = movement.world.demo()
        row.update(source="captured", map_id="1959513142/1959513141",
                   parent_sha256="4796172C2E18DC6D830D992F4B82AC62AB7A31BFBB3DC7264CC74317BBEC13D7",
                   capture_id="native-fr3-second-city-01", coordinate_layout="odd-r",
                   start_turn=15, last_turn=17, target=target)
        row["tiles"] = [
            dict(xy=xy, terrain="land", visible=True, safe=True, occupied=False,
                 owner=0 if xy == capital else -1, founding_observed_legal=xy == target,
                 evidence="native-fr3-diagnostic:" + str(xy))
            for xy in (capital, *route)
        ]
        row["edges"] = [
            {"from": a, "to": b, "cost": cost, "legal": True, "evidence": name}
            for a, b, cost, name in zip(
                route, route[1:], (2, 1, 1),
                ("native-fr3-t15-settler-hill-01", "native-fr3-t16-settler-tundra-01",
                 "native-fr3-t16-settler-site-01"))
        ]
        row["cities"] = [dict(id="65536", xy=capital, owner=0, founded_by=0,
                              evidence="native-fr3-capital")]
        row["settler"].update(id="327683", xy=route[0], evidence="native-fr3-t15-checkpoint-01")
        env = movement.UnitEnv.from_row(row)
        for dest, turn, ap, wait in zip(route[1:], (15, 16, 16), (0, 1, 0), (True, False, True)):
            origin = env.observation()["settler"]["xy"]
            direction = next(i for i in range(6) if movement.adjacent(origin, "odd-r", i) == dest)
            obs, _, _, _, outcome = env.step(f"MOVE_D{direction}")
            self.assertTrue(outcome["accepted"])
            self.assertEqual((obs["turn"], obs["settler"]["xy"], obs["settler"]["moves_remaining"]),
                             (turn, dest, ap))
            if wait:
                self.assertFalse(obs["legal_action_mask"][movement.ACTION_IDS.index("FOUND")])
                env.step("WAIT")
        obs, _, terminated, _, outcome = env.step("FOUND")
        self.assertTrue(terminated and outcome["accepted"])
        self.assertEqual((obs["turn"], obs["own_city_count"], obs["settler"]), (17, 2, None))

    def setUp(self):
        self.env=movement.UnitEnv.from_row(movement.world.demo())

    def test_observation_masks_and_hides_unseen_data(self):
        obs=self.env.observation()
        self.assertEqual(obs["action_ids"],movement.ACTION_IDS)
        self.assertEqual(obs["legal_action_mask"],(True,False,False,False,False,False,True,False))
        self.assertEqual(obs["movement_costs"],(1,None,None,None,None,None,None,None))
        self.assertNotIn((2,1),[p["xy"] for p in obs["visible_tiles"]])
        self.assertNotIn("evidence",json.dumps(obs))
        # Hidden rival city is not displayed; the policy gets no fine-grained
        # reason about hidden city spacing from an illegal action.
        row=copy.deepcopy(movement.world.demo())
        row["cities"].append(dict(id="TOP_SECRET",xy=(4,1),owner=1,founded_by=1,evidence="rival"))
        unknown=movement.UnitEnv.from_row(row)
        self.assertNotIn("TOP_SECRET",json.dumps(unknown.observation()))
        self.assertFalse(any(c["owner"]==1 for c in unknown.observation()["visible_cities"]))

    def test_illegal_and_unknown_do_not_change_observation(self):
        before=self.env.observation()
        for action in ("FOUND","TELEPORT",dict(action="move",to=(4,0)), "MOVE_D2"):
            after,reward,t,tr,info=self.env.step(action)
            self.assertEqual(before,after)
            self.assertEqual((reward,t,tr),(0,False,False))
            self.assertFalse(info["accepted"])
        self.assertEqual(before,self.env.reset())

    def test_one_primitive_change_and_action_directions(self):
        after,_,_,_,info=self.env.step("MOVE_D0")
        self.assertEqual((after["settler"]["xy"],after["settler"]["moves_remaining"],after["turn"]),
                         ((1,0),1,9))
        self.assertEqual(info["event"]["movement_cost"],1)
        for layout in movement.world.LAYOUTS:
            origin=(7,13)
            neighbors={movement.adjacent(origin,layout,i) for i in range(6)}
            self.assertEqual(len(neighbors),6)
            self.assertTrue(all(movement.world.distance(origin,p,layout)==1 for p in neighbors))

    def test_both_external_policies_are_legal_and_search_is_not_called(self):
        with patch.object(movement.world,"search",side_effect=AssertionError("internal policy is forbidden")):
            demo=movement.demo()
        a,b=(demo["comparison"][k] for k in ("corridor","side_branch"))
        self.assertEqual(a["start"],b["start"])
        self.assertTrue(all(d["accepted"] for p in (a,b) for d in p["decisions"]))
        self.assertEqual((a["end"]["turn"],b["end"]["turn"]),(11,11))
        self.assertEqual((a["end"]["own_city_count"],b["end"]["own_city_count"]),(2,1))
        self.assertEqual((a["outcome"],b["outcome"]),("city_founded","turn_limit"))
        self.assertEqual(a["decisions"][-1]["reward"],1)
        self.assertTrue(a["end"]["terminated"])
        self.assertFalse(a["end"]["truncated"])
        self.assertFalse(b["end"]["terminated"])
        self.assertTrue(b["end"]["truncated"])
        self.assertFalse(demo["policy_in_env"])

    def test_reset_after_founding_restores_unit_and_city_count(self):
        actions=("MOVE_D0","MOVE_D0","WAIT","MOVE_D0","WAIT","MOVE_D0","FOUND")
        result=movement.run_external(self.env,actions)
        frozen,_,terminal,_,rejected=self.env.step("WAIT")
        self.assertEqual(frozen,result["end"])
        self.assertTrue(terminal)
        self.assertEqual(rejected["reason"],"episode_finished")
        reset=self.env.reset()
        self.assertEqual(reset,result["start"])
        self.assertEqual(reset["own_city_count"],1)
        self.assertEqual(reset["settler"]["xy"],(0,0))

    def test_cli_external_demonstration(self):
        proc=subprocess.run([sys.executable,"-B",movement.__file__,"--demo"],
                            capture_output=True,text=True,check=False)
        self.assertEqual(proc.returncode,0,proc.stderr)
        report=json.loads(proc.stdout)
        self.assertTrue(report["simulation_only"])
        self.assertFalse(report["training_labels"])
        self.assertFalse(report["native_evidence_validated"])
        self.assertEqual(report["comparison"]["corridor"]["end"]["own_city_count"],2)


if __name__=="__main__":
    unittest.main()
