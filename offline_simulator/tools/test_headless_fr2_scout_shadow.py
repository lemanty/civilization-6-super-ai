"""Exercise the diagnostic caller through the strict importer's current interface."""
import copy
import unittest

from headless_fr2_scout_shadow import approximate_world
from headless_native_campaign_input import HASHES, SCHEMA
from headless_t1_input import _grid_check
import test_headless_t1_input as fixture


class ScoutShadowAdapterTest(unittest.TestCase):
    def test_imported_scout_reveals_only_after_moving(self):
        fixture.TestNativeT1Input.setUpClass()
        capture = copy.deepcopy(fixture.TestNativeT1Input.data)
        for i in (1, 2):
            capture["map"]["tiles"][i]["visible"] = True
            capture["map"]["tiles"][i]["revealed"] = True
        capture["units"].append(dict(id=42,xy=[1,0],type="UNIT_WARRIOR",moves_remaining=2))
        capture["provenance"]["capture_sha256"] = _grid_check(capture)
        side = dict(schema=SCHEMA, layout="odd-r",
                    capture=dict(capture["identity"],
                                 **{k:capture["provenance"][k] for k in HASHES}),
                    settlers=[dict(id=65537,max_moves=2)])
        rules = {"tables":dict(Terrains=[dict(TerrainType="TERRAIN_GRASS",MovementCost=1)],
                               Features=[],Units=[dict(UnitType="UNIT_WARRIOR",BaseMoves=2)])}
        world = approximate_world(capture, side, rules, (0,0))
        before,_,_ = world.observations("42", {"TERRAIN_GRASS":1}, scout=True)
        self.assertNotIn((3,0),{tuple(t["xy"]) for t in before["visible_tiles"]})
        move = world.act("42","MOVE_D0",scout=True)
        self.assertIn((3,0),move["newly_revealed"])
        self.assertIn((3,0),move["newly_visible"])
        self.assertEqual((move["moves_before"],move["moves_after"]),(2,1))
        self.assertEqual(world.units["65537"].xy,(0,0))
