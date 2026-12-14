import unittest
from dataclasses import replace
import json
from pathlib import Path

from headless_builder_bridge import apply_mine
from headless_campaign_economy import CampaignEconomy, CityInputs
from headless_multicity_bridge import City, Empire
import headless_opening as sim

from headless_campaign_world import CampaignWorld, Unit


class WorldBuilderTest(unittest.TestCase):
    def test_requires_arrival_consumes_activity_and_removes_last_charge(self):
        a,b,c=(0,0),(1,0),(2,0)
        w=CampaignWorld(tiles={x:dict(terrain="land",resource=None,owner=-1,
            safe=True,occupied=False,site_allowed=x==a) for x in (a,b,c)},
            edges={(a,b):1,(b,c):1},sight={a:{a,b},b:{a,b,c},c:{b,c}},
            settlers=[Unit("initial",a,2,2)],visible={a,b},layout="axial")
        w.act("initial","FOUND")
        w.spawn_builder("b","city_1",2,1)
        self.assertEqual(w.builder_steps("b"),{})
        w.next_turn()
        with self.assertRaisesRegex(ValueError,"arrived"):
            w.builder_mine_receipt("b",tile=b,eligible_tiles={b:"city_1"})
        self.assertEqual(w.builder_steps("b"),{b:1})
        w.move_builder("b",b)
        with self.assertRaisesRegex(ValueError,"eligible"):
            w.builder_mine_receipt("b",tile=b,eligible_tiles={})
        r=w.builder_mine_receipt("b",tile=b,eligible_tiles={b:"city_1"})
        self.assertEqual(r["charge_before"],1)
        w.finish_builder_mine(r)
        self.assertEqual(w.builders,{})

    def test_plain_hill_arrival_and_ledger_commit(self):
        a,b=(0,0),(1,0)
        w=CampaignWorld(tiles={x:dict(terrain="land",resource=None,owner=-1,
            safe=True,occupied=False,site_allowed=x==a) for x in (a,b)},
            edges={(a,b):2},sight={a:{a,b},b:{a,b}},
            settlers=[Unit("initial",a,2,2)],visible={a,b},layout="axial")
        w.act("initial","FOUND")
        w.spawn_builder("builder","city_1",2,2)
        data=sim.demo_snapshot()
        data["city"].update(turn=1,population=1,builder_charges=0,production_stock=0)
        data["project"]=None
        data["tiles"]=[dict(data["tiles"][1],id="1_0")]
        catalog=json.loads((Path(__file__).resolve().parents[1]/
            "runs/headless-native-rules-with-movement.json").read_text("utf8"))
        state=sim.snapshot(data)
        econ=CampaignEconomy(Empire((City("city_1","0_0",state),),0),catalog,
                            {"city_1":CityInputs(5,(12000,0,0))})
        before=econ.empire,w.builders
        with self.assertRaisesRegex(ValueError,"Mining"):
            apply_mine(w,econ,"builder",b,verified_bare_hills={b})
        self.assertEqual((econ.empire,w.builders),before)
        for _ in range(12):
            if "TECH_MINING" in econ.progression.technologies:
                break
            econ.tick({})
            w.next_turn()
        w.move_builder("builder",b)
        before=econ.empire,w.builders
        with self.assertRaisesRegex(ValueError,"movement"):
            apply_mine(w,econ,"builder",b,verified_bare_hills={b})
        self.assertEqual((econ.empire,w.builders),before)
        econ.tick({})
        w.next_turn()
        receipt=apply_mine(w,econ,"builder",b,verified_bare_hills={b})
        self.assertEqual((receipt["charge_after"],w.builders["builder"][1]),(1,1))
        self.assertEqual(econ.empire.cities[0].state.builder_charges,0)
        before=econ.empire,w.builders
        with self.assertRaisesRegex(ValueError,"already built"):
            apply_mine(w,econ,"builder",b,verified_bare_hills={b})
        self.assertEqual((econ.empire,w.builders),before)
        self.assertEqual(econ.tick({},worked_overrides={"city_1":[]})["city_events"]["city_1"]
                         ["yield_per_tick"]["production"],state.city_base_yield.production/1000)
        w.next_turn()
        self.assertEqual(econ.tick({},worked_overrides={"city_1":["1_0"]})["city_events"]["city_1"]
                         ["yield_per_tick"]["production"],
                         (state.city_base_yield.production+state.tiles[0].yields.production)/1000+1)
