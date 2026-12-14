import unittest

from headless_opening import demo_snapshot, snapshot
from headless_catalog_campaign import exact_scaled, housing_multiplier
from headless_fr3_settler_q import fixture, episode, train, UnitEnv, Random
from headless_multicity_bridge import City, Empire


class Housing:
    def growth(self,state,surplus):
        return exact_scaled(surplus,housing_multiplier(state.population,2))

    def production(self,state,base):
        return base


class MultiCityBridgeTest(unittest.TestCase):
    def test_founding_adds_a_real_turn_not_just_an_extra_city_count(self):
        # First city here is a control, not a reproduction of the FR3 capital.
        # Second city uses the observed FR3 worked tile and housing.
        row=demo_snapshot()
        row["city"].update(turn=17,population=1,food_stock=0,gold_stock=0,
                           base_yield=dict(food=2,production=1,gold=3))
        row["tiles"]=[dict(row["tiles"][0],id="2953",improvement=None,
                          **{"yield":dict(food=1,production=1,gold=0)})]
        row["growth_thresholds"]={"1":7}
        row["project"]=dict(id="UNIT_SLINGER",production_cost=17)
        child=snapshot(row)
        row["tiles"]=[]
        parent=snapshot(row)
        empire=Empire((City("capital","2584",parent),),0)
        env=UnitEnv.from_row(fixture())
        trial=train(128)
        policy={(tuple(key),a):v for key,a,v in trial["weights"]}
        route=episode(env,policy,Random(211),False)["path"]
        self.assertTrue(route)
        env.reset()
        for action in route:
            _,_,_,_,info=env.step(action)
        event=info["event"]
        with self.assertRaisesRegex(ValueError,"economic fixture"):
            empire.add_founded(event,{})
        two=empire.add_founded(event,{(67,38):("2879",child)})
        k=event["city_id"]
        self.assertEqual(two.economy()["total_production"],3)
        with self.assertRaisesRegex(ValueError,"overlapping"):
            empire.add_founded(event,{(67,38):("2584",child)})
        result,logs=two.tick({"capital":"hold",k:"hold"},{"capital":None,k:Housing()})
        self.assertEqual(result.economy()["turn"],18)
        self.assertEqual(result.economy()["city_production"][k],2)
        self.assertEqual((logs[k]["food_stock"],logs[k]["production_stock"]),(.5,2))
        self.assertEqual(result.treasury,6000)
        self.assertIsNone(result.economy()["full_empire_score"])
        for bad in ({k:("foreign",)}, {k:("2953","2953")}, {"foreign":()}):
            with self.assertRaises(ValueError):
                two.tick({"capital":"hold",k:"hold"},{"capital":None,k:Housing()},worked_overrides=bad)
