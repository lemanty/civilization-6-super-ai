import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from headless_native_campaign_input import HASHES, SCHEMA, load_native_campaign_world
from headless_t1_input import _grid_check
import test_headless_t1_input as fixture


class NativeCampaignInputTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = fixture.TestNativeT1Input
        cls.native.setUpClass()

    def sidecar(self):
        capture = self.native.data
        return dict(schema=SCHEMA,
            capture=dict(capture["identity"], **{k: capture["provenance"][k] for k in HASHES}),
            layout="odd-r", minimum_city_distance=4, settlers=[dict(id=65537,max_moves=2)],
            plots=[dict(id=0,safe=True,occupied=False,site_allowed=False,sight=[0,1,2]),
                   dict(id=1,safe=True,occupied=False,site_allowed=True,sight=[0,1,2])],
            edges=[{"from":0,"to":1,"cost":1}])

    def load(self, sidecar, capture=None):
        n=self.native
        with TemporaryDirectory() as temp:
            root=Path(temp)
            paths={"capture":root/"capture","rules":root/"rules","sidecar":root/"sidecar","maps":root/"maps"}
            paths["capture"].write_text(json.dumps(n.data if capture is None else capture),encoding="utf-8")
            paths["rules"].write_bytes(n.rules)
            paths["sidecar"].write_text(json.dumps(sidecar),encoding="utf-8")
            paths["maps"].write_text(json.dumps([{"slot":n.slot,"sha":n.parent}]),encoding="utf-8")
            return load_native_campaign_world(paths["capture"],slot=n.slot,
                pinned_maps_path=paths["maps"],rules_catalog_path=paths["rules"],
                sidecar_path=paths["sidecar"])

    def test_pinned_capture_uses_genuine_t1_fog_and_scoped_future_actions(self):
        world=self.load(self.sidecar())
        uid="65537"
        scores={"TERRAIN_GRASS":1}
        obs, edges, sites=world.observations(uid,scores)
        self.assertEqual(world.visible,{(0,0)})
        self.assertEqual(len(obs["visible_tiles"]),1)
        self.assertNotIn(((0,0),(1,0)),edges)
        with self.assertRaisesRegex(ValueError,"masked"):
            world.act(uid,"MOVE_D0")
        world.act(uid,"WAIT")
        world.next_turn()
        obs, edges, sites=world.observations(uid,scores)
        self.assertEqual(world.visible,{(0,0),(1,0),(2,0)})
        self.assertTrue(obs["legal_action_mask"][0])
        self.assertEqual(edges,{((0,0),(1,0)):1})
        self.assertEqual(sites,{(1,0):1})
        world.act(uid,"MOVE_D0")
        with self.assertRaisesRegex(ValueError,"masked"):
            world.act(uid,"MOVE_D0")
        self.assertEqual(world.act(uid,"FOUND")["xy"],(1,0))

    def warrior_case(self):
        capture=copy.deepcopy(self.native.data)
        capture["units"].append(dict(id=42, xy=[0,0], type="UNIT_WARRIOR", moves_remaining=1))
        capture["provenance"]["capture_sha256"]=_grid_check(capture)
        cfg=self.sidecar()
        cfg["capture"]["capture_sha256"]=capture["provenance"]["capture_sha256"]
        cfg["warriors"]=[dict(id=42,max_moves=2)]
        return cfg,capture

    def test_native_warrior_is_scoped_to_verified_start_and_cannot_found(self):
        cfg,capture=self.warrior_case()
        world=self.load(cfg,capture)
        scout=world.scouts["42"]
        self.assertEqual((scout.xy,scout.moves_remaining,scout.max_moves),((0,0),1,2))
        self.assertEqual(world.visible,{(0,0)})
        with self.assertRaisesRegex(ValueError,"masked"):
            world.act("42","FOUND",scout=True)
        world.next_turn()
        self.assertEqual(world.act("42","MOVE_D0",scout=True)["xy"],(1,0))
        self.assertEqual(world.units["65537"].xy,(0,0))

    def test_native_warrior_caps_do_not_create_or_omit_units(self):
        cfg,capture=self.warrior_case()
        for supplied in ([],[dict(id=43,max_moves=2)],
                         [dict(id=42,max_moves=True)],
                         [dict(id=42,max_moves=2),dict(id=42,max_moves=2)]):
            with self.subTest(supplied=supplied):
                cfg["warriors"]=supplied
                with self.assertRaisesRegex(ValueError,"warrior.*movement cap"):
                    self.load(cfg,capture)

    def test_cross_map_and_wrong_capture_rejected(self):
        for key, value in (("map_id","0/0"),("capture_sha256","a"*64),
                           ("parent_sha256","b"*64),("rules_catalog_sha256","c"*64)):
            with self.subTest(key=key):
                cfg=self.sidecar()
                cfg["capture"][key]=value
                with self.assertRaisesRegex(ValueError,"does not match"):
                    self.load(cfg)

    def test_missing_cap_edges_or_sight_not_inferred(self):
        cfg=self.sidecar()
        cfg["settlers"]=[]
        with self.assertRaisesRegex(ValueError,"movement cap"):
            self.load(cfg)
        cfg=self.sidecar()
        cfg["plots"][0]["sight"]=[1]
        with self.assertRaisesRegex(ValueError,"sight must be explicit"):
            self.load(cfg)
        cfg=self.sidecar()
        cfg["edges"].append({"from":1,"to":2,"cost":1})
        with self.assertRaisesRegex(ValueError,"endpoint evidence"):
            self.load(cfg)
        cfg=self.sidecar()
        cfg["edges"]=[]
        world=self.load(cfg)
        world.next_turn()
        with self.assertRaisesRegex(ValueError,"masked"):
            world.act("65537","MOVE_D0")


if __name__=="__main__":
    unittest.main()
