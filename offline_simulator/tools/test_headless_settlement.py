import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import headless_settlement as s


class Settlement(unittest.TestCase):
    def load(self,row=None):
        return s.load_row(s.demo() if row is None else row)

    def test_demo_walks_adjacent_hexes_and_founds_owned_second_city(self):
        sc,start=self.load()
        out=s.report(sc,start)
        self.assertTrue(out["simulation_only"])
        self.assertFalse(out["training_labels"])
        self.assertEqual((out["original"]["owned_cities"],out["end"]["owned_cities"]),(1,2))
        self.assertEqual(out["end"]["self_founded_owned_cities"],2)
        self.assertEqual(out["founded_city"]["turn"],11)
        self.assertEqual(out["founded_city"]["xy"],(4,0))
        self.assertTrue(out["founded_city"]["settler_consumed"])
        self.assertEqual(out["founded_city"]["center_plot_owner_after"],0)
        audited=[]
        for e in out["trajectory"]:
            action=dict(action=e["action"])
            if e["action"]=="move":
                action["to"]=e["to_xy"]
                self.assertEqual(s.distance(e["from_xy"],e["to_xy"],sc.coordinate_layout),1)
                self.assertEqual(e["moves_before"]-e["moves_after"],e["movement_cost"])
            audited.append(action)
        self.assertEqual(s.report(sc,start,audited),out)

    def test_no_jump_no_blind_and_no_free_movement_after_spending(self):
        sc,st=self.load()
        with self.assertRaisesRegex(ValueError,"no_teleport"):
            s.step(sc,st,dict(action="move",to=(2,0)))
        st,_=s.step(sc,st,dict(action="move",to=(1,0)))
        st,_=s.step(sc,st,dict(action="move",to=(2,0)))
        with self.assertRaisesRegex(ValueError,"blind"):
            s.step(sc,st,dict(action="move",to=(2,1)))
        with self.assertRaisesRegex(ValueError,"insufficient"):
            s.step(sc,st,dict(action="move",to=(3,0)))
        st,_=s.step(sc,st,dict(action="wait"))
        st,_=s.step(sc,st,dict(action="move",to=(3,0)))
        self.assertEqual(st.settler.moves,0)
        with self.assertRaisesRegex(ValueError,"insufficient"):
            s.step(sc,st,dict(action="move",to=(4,0)))

    def test_spacing_and_incomplete_city_census_block_founding(self):
        row=s.demo()
        row["cities"].append(dict(id="nearby rival",xy=(4,1),owner=1,founded_by=1,evidence="rival"))
        sc,st=self.load(row)
        self.assertEqual(s.report(sc,st)["result"],"no_supported_founding_route")
        row=s.demo()
        row["city_census_complete"]=False
        sc,st=self.load(row)
        self.assertEqual(s.report(sc,st)["result"],"no_supported_founding_route")

    def test_terrain_edges_foreign_and_unobserved_founding_fail_closed(self):
        for patch in [lambda x:x["tiles"][2].update(terrain="water"),
                      lambda x:x["tiles"][2].update(terrain="mountain"),
                      lambda x:x["tiles"][2].update(owner=2),
                      lambda x:x["tiles"][2].update(occupied=True),
                      lambda x:x["tiles"][4].update(founding_observed_legal=False),
                      lambda x:x["edges"].pop(2)]:
            row=s.demo()
            patch(row)
            sc,st=self.load(row)
            self.assertEqual(s.report(sc,st)["result"],"no_supported_founding_route")
        row=s.demo()
        row["edges"][0]["to"]=(4,0)
        with self.assertRaisesRegex(ValueError,"adjacent"):
            self.load(row)
        row=s.demo()
        row["settler"]["owner"]=3
        with self.assertRaisesRegex(ValueError,"actual settler"):
            self.load(row)

    def test_captured_input_keeps_native_evidence_flag_false(self):
        row=copy.deepcopy(s.demo())
        row.update(source="captured",map_id="1/2",capture_id="native-t9",parent_sha256="a"*64)
        sc,st=self.load(row)
        out=s.report(sc,st)
        self.assertTrue(out["simulation_only"])
        self.assertFalse(out["native_evidence_validated"])
        self.assertEqual(out["parent_sha256"],"a"*64)

    def test_archive_inspection_refuses_to_infer_intermediate_moves(self):
        with tempfile.TemporaryDirectory() as d:
            log=Path(d)/"evidence.jsonl"
            base=dict(slot="FR2",arm="baseline",plan="p",sha="a"*64)
            log.write_text("\n".join(json.dumps(dict(base,**row)) for row in (
                dict(stage="loading"),
                dict(stage="settler_tracking",unit=1,turn=10,x=55,y=34,moves=2,action="move_requested"),
                dict(stage="settler_tracking",unit=1,turn=19,x=54,y=38,moves=2,action="found_requested",founded=True),
                dict(stage="endpoint",second_city_turn=19,cities=4))),encoding="utf8")
            audit=s.inspect_native(log,"FR2")
            self.assertFalse(audit["full_movement_replay"])
            recorded=audit["observed_endpoints"][0]
            self.assertEqual(recorded["found_turn"],19)
            self.assertEqual(len(recorded["snapshots"]),2)
            self.assertIsNone(recorded["city_id"])
            self.assertFalse(recorded["path_verified"])

    def test_demo_cli(self):
        result=subprocess.run([sys.executable,"-B",s.__file__,"--demo"],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["end"]["owned_cities"],2)


if __name__=="__main__":
    unittest.main()
