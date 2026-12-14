import json
from pathlib import Path
import unittest
from headless_fr2_scout_compare import HEIGHT, LEADER, MAP_ID, RULESET, SLOT, SPEED, WIDTH, compare


class CompareTest(unittest.TestCase):
    def test_equal_tile_counts_do_not_hide_different_plots(self):
        def row(x, moves, vis, revealed):
            return dict(slot=SLOT,map_id=MAP_ID,ruleset=RULESET,game_speed=SPEED,
                        leader=LEADER,player=0,turn=1,warrior=dict(id=10,xy=[x,0],moves_remaining=moves),
                        fixed_actors=["u,12,7,0,0,2"],visible_plot_ids=vis,revealed_plot_ids=revealed,
                        adjacent=[dict(xy=[1,0],same_turn_quote=True)])
        a,b = row(0,2,[0,1],[0,1]),row(1,1,[1,2],[0,1,2])
        offline=dict(action="move",unit_role="scout",unit_id="10",turn=1,source=[0,0],xy=[1,0],
                     moves_before=2,moves_after=1,newly_visible=[[3,0]],lost_visible=[[0,0]],
                     newly_revealed=[[3,0]])
        result=compare(a,b,offline)
        self.assertEqual(result["first_difference"],"visibility")
        self.assertEqual(result["tiles"]["newly_visible"]["only_native"],[2])
        self.assertEqual(result["tiles"]["newly_visible"]["only_offline"],[3])
        offline["newly_revealed"]=offline["newly_visible"]=[[2,0]]
        self.assertIsNone(compare(a,b,offline)["first_difference"])
        self.assertFalse(compare(a,b,offline)["full_parity"])
        b["fixed_actors"]=[]
        with self.assertRaisesRegex(ValueError,"stable"):
            compare(a,b,offline)

    def test_recorded_fr2_step_matches_intrinsic_shadow_ap_and_sight(self):
        from headless_fr2_scout_shadow import approximate_world
        from headless_native_campaign_input import HASHES, SCHEMA
        from headless_t1_input import load_native_t1
        from headless_unit_env import adjacent

        root = Path(__file__).resolve().parents[1] / "runs"
        catalog_path = root / "headless-native-rules-with-movement.json"
        capture_path = root / "fr2-native-t1-map-20261210-01.json"
        evidence_path = root / "fr2-native-warrior-one-edge-20261211-01.jsonl"
        maps_path = root / "multimap-t60/maps.json"
        if not all(p.exists() for p in (catalog_path, capture_path, evidence_path, maps_path)):
            self.skipTest("local native evidence not distributed with the simulator")
        cap = load_native_t1(capture_path, slot=SLOT, pinned_maps_path=maps_path,
                             rules_catalog_path=catalog_path)
        catalog = json.loads(catalog_path.read_text(encoding="utf-8-sig"))
        records = [json.loads(line) for line in evidence_path.read_text(encoding="utf-8-sig").splitlines()]
        self.assertEqual([r["stage"] for r in records], ["before", "ack", "after"])
        self.assertEqual(records[1]["data"], {"requested_once": True})
        before, after = records[0]["data"], records[2]["data"]
        settler, = [u for u in cap["units"] if u["type"] == "UNIT_SETTLER"]
        start = tuple(settler["xy"])
        scope = dict(schema=SCHEMA, layout="odd-r",
                     capture=dict(cap["identity"], **{k: cap["provenance"][k] for k in HASHES}),
                     settlers=[dict(id=settler["id"], max_moves=settler["moves_remaining"])])
        world = approximate_world(cap, scope, catalog, start)
        origin, target = [tuple(obs["warrior"]["xy"]) for obs in (before, after)]
        # Replay the same observed action, not a policy fit to the destination.
        direction, = [i for i in range(6) if adjacent(origin, "odd-r", i) == target]
        event = world.act(str(before["warrior"]["id"]), f"MOVE_D{direction}", scout=True)
        self.assertEqual((event["moves_before"], event["moves_after"]), (2, 1))
        self.assertIsNone(compare(before, after, event)["first_difference"])
