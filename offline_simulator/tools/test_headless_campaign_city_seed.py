import json
from pathlib import Path
import unittest

from headless_campaign_economy import CampaignEconomy
from headless_campaign_city_seed import seed_city
from headless_multicity_bridge import Empire
from headless_multicity_rules import YIELDS
from headless_opening import total_yield
from headless_static_yields import TileYields


class CitySeedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((Path(__file__).resolve().parents[1] /
            "runs/headless-native-rules-with-movement.json").read_text("utf-8"))

    def seed(self, **overrides):
        opts = dict(catalog=self.catalog, city_id="cap", center=(10, 10),
                    center_yields=dict(zip(YIELDS,(2,1,0,0,0,1),strict=True)),
                    owned_plots={(9,9): TileYields(1,3,2,0,0,2)},
                    housing=5, growth_thresholds={"1":7,"2":12}, turn=1, capital=True,
                    source="synthetic", map_id="test_city", initial_project_cost=30)
        opts.update(overrides)
        return seed_city(**opts)

    def test_capital_and_secondary_have_explicit_plot_rates(self):
        city, rates = self.seed()
        self.assertEqual((city.id, city.center),("cap","10_10"))
        self.assertEqual(city.state.city_base_yield.output(),dict(food=2,production=3,gold=5))
        self.assertEqual(rates.housing,6)
        self.assertEqual(rates.other_yields,(2000,1000,1000))
        self.assertEqual(rates.plot_other_yields,(("9_9",(0,0,2000)),))
        self.assertEqual(rates.buildings,{"BUILDING_PALACE"})
        produced,worked = total_yield(city.state)
        self.assertEqual(produced.output(),dict(food=3,production=6,gold=7))
        self.assertEqual(worked,("9_9",))

    def test_palace_only_in_first_city_and_overlapping_claims_rejected(self):
        cap, _ = self.seed()
        child, inputs = self.seed(city_id="child",center=(8,10),capital=False,
                                  owned_plots={(9,10):TileYields(1,1,0,0,0,0)})
        self.assertEqual(inputs.housing,5)
        self.assertEqual(child.state.city_base_yield.output(),dict(food=2,production=1,gold=0))
        self.assertEqual(inputs.other_yields,(0,0,1000))
        self.assertFalse(inputs.buildings)
        self.assertEqual(len(Empire((cap,child),0).cities),2)
        overlap, _ = self.seed(city_id="child",center=(9,10),capital=False)
        with self.assertRaisesRegex(ValueError,"overlapping"):
            Empire((cap,overlap),0)

    def test_missing_or_invalid_ownership_does_not_create_a_city_ledger(self):
        capital, _ = self.seed()
        second, _ = self.seed(city_id="second", center=(6,10), owned_plots={}, capital=False)
        empire = Empire((capital,), 0)
        event = dict(action="found",settler_consumed=True,turn=capital.state.turn,owned_cities=2,
                     xy=(6,10),city_id=second.id)
        sites = {(6,10):(second.center,second.state)}
        fields = ("founder","city_owner","center_plot_owner_after")
        for owners in ((), (None,None,None), (True,1,1), (-1,-1,-1), (0,1,0), (0,0)):
            candidate = dict(event, **dict(zip(fields, owners)))
            with self.subTest(owners=owners), self.assertRaisesRegex(ValueError,"founding event"):
                empire.add_founded(candidate,sites)
        self.assertEqual(len(empire.cities),1)
        own = dict(event,founder=0,city_owner=0,center_plot_owner_after=0)
        self.assertEqual(len(empire.add_founded(own,sites).cities),2)

    def test_missing_or_outside_radius_is_not_assumed(self):
        with self.assertRaisesRegex(ValueError,"six"):
            self.seed(center_yields={"food":2,"production":1,"gold":0})
        for xy in ((10,10),(12,10)):
            with self.subTest(xy=xy), self.assertRaisesRegex(ValueError,"radius one"):
                self.seed(owned_plots={xy:TileYields(1,1,0,0,0,0)})
        with self.assertRaisesRegex(ValueError,"population-one"):
            self.seed(growth_thresholds={"2":12})
        with self.assertRaisesRegex(ValueError,"parent"):
            self.seed(source="synthetic",parent_sha256="1"*64)
        with self.assertRaisesRegex(ValueError,"parent"):
            self.seed(source="captured",map_id="1/2")

    def test_empty_foundation_queue_has_no_phantom_production_and_accepts_later_order(self):
        cap, inputs = self.seed(initial_project=None, initial_project_cost=None)
        campaign = CampaignEconomy(Empire((cap,),0), self.catalog, {cap.id:inputs})
        self.assertIsNone(cap.state.project)
        first = campaign.tick({})["city_events"]["cap"]
        self.assertEqual(first["yield_per_tick"]["production"],6)
        self.assertEqual(first["project_production_applied"],0)
        self.assertIsNone(first["project_completed_turn"])
        self.assertEqual(first["food_stock"],1)
        self.assertEqual(first["gold_stock"],7)
        second = campaign.tick({"cap":("BUILDING_MONUMENT",30)})["city_events"]["cap"]
        self.assertEqual(second["production_stock"],6)
        self.assertIsNone(second["project_completed_turn"])

    def test_empty_foundation_queue_rejects_a_fake_cost(self):
        with self.assertRaisesRegex(ValueError,"supply a cost"):
            self.seed(initial_project=None,initial_project_cost=30)

    def test_tick_output_uses_worked_plots_and_start_population_not_recomputed_tiles(self):
        cap, data = self.seed(initial_project=None,initial_project_cost=None)
        child, child_data = self.seed(city_id="low-food",center=(6,10),owned_plots={},
            center_yields=dict(zip(YIELDS,(1,2,0,0,0,0),strict=True)),capital=False,
            initial_project=None,initial_project_cost=None)
        campaign = CampaignEconomy(Empire((cap,child),0),self.catalog,
                                   {cap.id:data,child.id:child_data})
        row = campaign.tick({}, worked_overrides={"cap":[]})
        self.assertEqual(row["city_events"]["cap"]["worked"],())
        self.assertEqual(row["city_events"]["cap"]["population_used"],1)
        self.assertEqual(row["economy_used"],dict(
            city_production={"cap":3,"low-food":2},city_net_food={"cap":0,"low-food":-1},
            city_gold_after_modeled_upkeep={"cap":5,"low-food":0},
            total_gold_after_modeled_upkeep=5,total_production=5,total_net_food=-1))
        self.assertEqual(row["economy"]["total_production"],8)

    def test_economy_credits_only_the_worked_plot_secondary_rates(self):
        cap, inputs = self.seed(owned_plots={
            (9,9):TileYields(1,3,2,0,0,2),
            (9,10):TileYields(1,0,0,0,30,0),
        })
        campaign = CampaignEconomy(Empire((cap,),0), self.catalog, {cap.id:inputs})
        row = campaign.tick({})
        self.assertEqual(row["city_events"]["cap"]["worked"],("9_9",))
        self.assertEqual(row["population_secondary_used"][cap.id],
                         dict(science=.5,culture=.296875,faith=0))
        self.assertEqual(row["gross_secondary_used"],dict(science=2.5,culture=1.297,faith=3))


if __name__ == "__main__":
    unittest.main()
