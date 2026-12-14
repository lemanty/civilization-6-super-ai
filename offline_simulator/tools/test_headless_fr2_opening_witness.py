"""Synthetic mechanics tests; real receipts stay on the authorized game machine."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from headless_fr2_opening_witness import SCHEMA, compare_pinned_opening_step
from headless_t1_input import _grid_check, digest
import test_headless_t1_input as fixture


class OpeningWitnessTest(unittest.TestCase):
    def setUp(self):
        fixture.TestNativeT1Input.setUpClass()
        self.capture = copy.deepcopy(fixture.TestNativeT1Input.data)
        self.capture["units"].append(dict(id=42,xy=[0,0],type="UNIT_WARRIOR",moves_remaining=2))
        self.capture["provenance"]["capture_sha256"] = _grid_check(self.capture)
        b = dict(self.capture["identity"], schema=SCHEMA,
                 warrior=dict(id=42,xy=[0,0],plot=0,moves_remaining=2),
                 visible_plot_ids=[0],revealed_plot_ids=[0],fixed_actors=["u,65537,0,0,0,2"],
                 adjacent=[dict(xy=[1,0],same_turn_quote=True)])
        a = dict(b,warrior=dict(id=42,xy=[1,0],plot=1,moves_remaining=1),
                 visible_plot_ids=[0,1],revealed_plot_ids=[0,1])
        self.rows = [dict(stage="before",data=b),dict(stage="ack",data=dict(requested_once=True)),
                     dict(stage="after",data=a)]
        self.event = dict(turn=1,unit_id="42",action="move",unit_role="scout",source=[0,0],
                          xy=[1,0],moves_before=2,moves_after=1,
                          newly_visible=[[1,0]],lost_visible=[],newly_revealed=[[1,0]])

    def check(self, sha=None):
        with TemporaryDirectory() as d:
            root = Path(d)
            (root/"capture").write_text(json.dumps(self.capture),encoding="utf-8")
            (root/"maps").write_text(json.dumps([dict(slot=fixture.TestNativeT1Input.slot,sha=fixture.TestNativeT1Input.parent)]),encoding="utf-8")
            (root/"rules").write_bytes(fixture.TestNativeT1Input.rules)
            data = "\n".join(map(json.dumps,self.rows)).encode()
            (root/"receipt").write_bytes(data)
            return compare_pinned_opening_step(root/"capture",pinned_maps_path=root/"maps",
                rules_catalog_path=root/"rules",receipt_path=root/"receipt",
                receipt_sha256=digest(data) if sha is None else sha,offline_event=self.event)

    def test_one_matched_step_and_same_count_different_offline_plot(self):
        self.assertIsNone(self.check()["first_difference"])
        self.event["newly_visible"] = [[2,0]]
        self.assertEqual(self.check()["first_difference"],"visibility")

    def test_coordinate_ack_must_match_native_landing(self):
        self.rows[1]["data"] = [1,0]
        self.assertIsNone(self.check()["first_difference"])
        for invalid in ([2,0],[True,0],{"requested_once":1}):
            with self.subTest(invalid=invalid):
                self.rows[1]["data"] = invalid
                with self.assertRaisesRegex(ValueError,"acknowledgement"):
                    self.check()

    def test_wrong_hash_fails_before_comparison(self):
        with self.assertRaisesRegex(ValueError,"hash mismatch"):
            self.check("0"*64)

    def test_same_count_with_different_native_start_plots_fails(self):
        self.rows[0]["data"]["visible_plot_ids"] = [1]
        with self.assertRaisesRegex(ValueError,"different team plot mask"):
            self.check()

    def test_consistent_but_wrong_other_actor_fails(self):
        for i in (0,2):
            self.rows[i]["data"]["fixed_actors"] = ["u,65537,0,0,0,1"]
        with self.assertRaisesRegex(ValueError,"fixed actors do not match"):
            self.check()
