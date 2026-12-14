import json
from pathlib import Path
import unittest

from headless_t1_movement_evidence import bounded_edges, read_executed_settler_edge

RUNS = Path(__file__).resolve().parents[1] / "runs"


class MovementEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((RUNS/"headless-native-rules-with-movement.json").read_text("utf-8"))

    def test_native_fr3_witnesses_lower_claim_than_reusable_rule(self):
        targets = {"t14-settler-marsh": (2,"TERRAIN_GRASS","FEATURE_MARSH"),
                   "t15-settler-hill": (2,"TERRAIN_GRASS_HILLS","-"),
                   "t16-settler-tundra": (1,"TERRAIN_TUNDRA","-"),
                   "t16-settler-site": (1,"TERRAIN_TUNDRA","-")}
        for item,expected in targets.items():
            w = read_executed_settler_edge(RUNS/f"native-fr3-{item}-01.jsonl")
            self.assertEqual((w.consumed,w.terrain,w.feature),expected)
            self.assertEqual(w.before_ap-w.after_ap,w.consumed)
            self.assertFalse(w.destination_touches_river)
            self.assertEqual(w.intrinsic_terrain_cost+w.intrinsic_feature_change,w.consumed)

    def test_unverified_or_unsupported_context_never_admits_an_edge(self):
        a,b,c,d = (1,0),(2,0),(3,0),(4,0)
        tiles = {a:dict(terrain="TERRAIN_GRASS",feature=None),
                 b:dict(terrain="TERRAIN_GRASS_HILLS",feature=None),
                 c:dict(terrain="TERRAIN_GRASS",feature="FEATURE_MARSH"),
                 d:dict(terrain="TERRAIN_COAST",feature=None)}
        ctx = dict(river_crossing=False,road=False,zoc=False,movement_modifier=False,safe_and_passable=True)
        for key in ctx:
            partial = {k:v for k,v in ctx.items() if k != key}
            self.assertEqual(bounded_edges(self.catalog,tiles,{(a,b):partial}),{})
        self.assertEqual(bounded_edges(self.catalog,tiles,{(a,b):ctx,(b,a):ctx,(b,c):ctx,(c,d):ctx}),
                         {(a,b):2,(b,a):1})
        with self.assertRaisesRegex(ValueError,"non-adjacent"):
            bounded_edges(self.catalog,tiles,{(a,c):ctx})

    def test_exact_fr2_t1_initial_visibility_not_supplied_by_static_map(self):
        data=json.loads((RUNS/"offline-original-terrain-v2/RL60_FR2_3B8617A6.json").read_text("utf-8"))
        self.assertEqual(data["parent_sha256"][:8],"3b8617a6")
        self.assertEqual(len(data["tile_truth"]),3404)
        self.assertIsNone(data["fog"])
        self.assertIsNone(data["river_edges"])
