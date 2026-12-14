import json
from dataclasses import replace
from pathlib import Path
import unittest

from headless_campaign_economy import CampaignEconomy, CityInputs, GRANARY, MONUMENT, PALACE, SETTLER, population_secondary_rates
from headless_multicity_bridge import City, Empire
from headless_multicity_rules import COLONIZATION, GOD_KING, URBAN_PLANNING
import headless_opening as sim


class CampaignEconomyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((Path(__file__).resolve().parents[1] /
            "runs/headless-native-rules-with-movement.json").read_text("utf-8"))

    def base(self, key="cap", population=2):
        row = sim.demo_snapshot()
        row["city"].update(turn=1, population=population, production_stock=0, food_stock=0,
            base_yield={"food":4,"production":2,"gold":3})
        row["tiles"] = []
        row["project"] = {"id":SETTLER,"production_cost":100}
        return City(key, f"{key}_plot", sim.snapshot(row))

    def test_boundaries_and_multi_city_progression_through_60(self):
        first = self.base()
        campaign = CampaignEconomy(Empire((first,),0), self.catalog,
                                    {first.id:CityInputs(5,(6000,12000,0))})
        with self.assertRaisesRegex(ValueError,"in-flight"):
            campaign.tick({"cap": (MONUMENT, 30)})
        self.assertEqual(campaign.progression.state.turn,1)
        for _ in range(30):
            row = campaign.tick({})
            if row["birth_requests"]:
                break
        else:
            # Cost chosen to leave multiple logged production turns after activation.
            while not row["birth_requests"] and row["turn"] < 60:
                row = campaign.tick({})
        self.assertEqual(len(row["birth_requests"]),1)
        self.assertEqual(campaign.empire.cities[0].state.population,1)
        self.assertEqual(row["economy"]["city_count"],1)
        turn = row["turn"]
        old_rate = campaign.trace[0]["city_events"]["cap"]["project_production_applied"]
        self.assertEqual(old_rate,2)
        boosts = [entry for entry in campaign.trace if COLONIZATION in entry["active_policies_used"]]
        self.assertTrue(boosts)
        self.assertEqual(boosts[0]["city_events"]["cap"]["project_production_applied"],3)
        self.assertEqual(boosts[0]["economy"]["total_production"],2)
        added = self.base("new",1)
        child = replace(added.state,turn=turn,project=MONUMENT,project_cost=30000,
                        city_base_yield=sim.Yield(2000,4000,1000))
        event = dict(action="found",settler_consumed=True,turn=turn,owned_cities=2,
                     founder=0,city_owner=0,center_plot_owner_after=0,xy=(2,4),city_id="new")
        campaign.add_founded(event,{(2,4):(added.center,child)},CityInputs(3,(0,6000,2000)))
        with self.assertRaisesRegex(ValueError,"population two"):
            campaign.tick({"cap":(SETTLER,40)})
        campaign.tick({"cap":(MONUMENT,6)})
        while campaign.progression.state.turn < 60:
            campaign.tick({})
        self.assertEqual([r["turn"] for r in campaign.trace], list(range(2,61)))
        final = campaign.trace[-1]
        self.assertEqual(final["economy"]["city_count"],2)
        self.assertEqual(final["economy"]["city_production"],{"cap":2,"new":4})
        self.assertEqual(final["gross_secondary_used"]["faith"],2)
        self.assertEqual(sum(len(r["birth_requests"]) for r in campaign.trace),1)
        self.assertTrue(all(MONUMENT in u.buildings for u in campaign.city_inputs.values()))
        self.assertIsNone(final["full_v21"])
        self.assertFalse(final["training_ready"])


    def test_settler_city_event_agrees_with_final_population_after_growth(self):
        for food_yield, expected in ((4, 1), (5, 2)):
            with self.subTest(food_yield=food_yield):
                city=self.base()
                city=replace(city,state=replace(city.state,project_cost=2000,
                    city_base_yield=sim.Yield(food_yield*1000,2000,3000),
                    growth_thresholds=((2,1000),)))
                campaign=CampaignEconomy(Empire((city,),0),self.catalog,
                                          {"cap":CityInputs(5,(0,0,0))})
                row=campaign.tick({})
                event=row["city_events"]["cap"]
                self.assertEqual(len(row["birth_requests"]),1)
                self.assertEqual(event["population_used"],2)
                self.assertEqual(event["population_after_growth"],expected+1)
                self.assertEqual(event["population_spent_on_settler"],1)
                self.assertEqual(event["population"],expected)
                self.assertEqual(campaign.empire.cities[0].state.population,expected)
                self.assertEqual(campaign.tick({})["city_events"]["cap"]["population_used"],expected)

    def test_placed_holy_site_excludes_tile_and_credits_faith_next_tick(self):
        c=self.base(population=1)
        source=sim.demo_snapshot()
        tile=next(t for t in sim.snapshot(source).tiles if t.id=="b")
        c=replace(c,state=replace(c.state,project=None,project_cost=0,tiles=(tile,)))
        econ=CampaignEconomy(Empire((c,),0),self.catalog,{c.id:CityInputs(5,(15000,0,0))},
                             track_faith=True,research_policy=lambda t,k,o,d:
                             "TECH_ASTROLOGY" if "TECH_ASTROLOGY" in dict(o) else None)
        with self.assertRaisesRegex(ValueError,"Astrology"):
            econ.tick({},holy_site_orders={"cap":("b",2,2000)})
        self.assertEqual(econ.progression.state.turn,1)
        while "TECH_ASTROLOGY" not in econ.progression.technologies:
            econ.tick({})
        complete=econ.tick({},holy_site_orders={"cap":("b",2,2000)})
        self.assertNotIn("b",complete["city_events"]["cap"]["worked"])
        self.assertEqual(complete["city_events"]["cap"]["district_completed"]["locked_cost"],2)
        self.assertEqual(complete["faith_ledger"]["faith_after_milli"],0)
        income=econ.tick({})
        self.assertEqual(income["faith_ledger"]["faith_after_milli"],2000)
        self.assertEqual(income["gross_secondary_used"]["faith"],2)
        with self.assertRaisesRegex(ValueError,"already placed"):
            econ.tick({},holy_site_orders={"cap":("b",2,2000)})

    def test_rejected_second_city_order_leaves_first_city_district_unplaced(self):
        cap, second = self.base(population=1), self.base("second", population=1)
        tile = next(t for t in sim.snapshot(sim.demo_snapshot()).tiles if t.id == "b")
        cap = replace(cap, state=replace(cap.state, project=None, project_cost=0, tiles=(tile,)))
        second = replace(second, state=replace(second.state, project=None, project_cost=0))
        econ = CampaignEconomy(
            Empire((cap, second), 0), self.catalog,
            {"cap": CityInputs(5, (15000, 0, 0)), "second": CityInputs(3, (0, 0, 0))},
            track_faith=True, research_policy=lambda t, k, o, d:
            "TECH_ASTROLOGY" if "TECH_ASTROLOGY" in dict(o) else None)
        while "TECH_ASTROLOGY" not in econ.progression.technologies:
            econ.tick({})
        original_empire, turn, history_size = econ.empire, econ.progression.state.turn, len(econ.trace)
        orders = {"cap": ("b", 2, 2000)}
        with self.assertRaisesRegex(ValueError, "population two"):
            econ.tick({"second": (SETTLER, 40)}, holy_site_orders=orders)
        self.assertEqual(econ.empire, original_empire)
        self.assertEqual(econ.progression.state.turn, turn)
        self.assertEqual(len(econ.trace), history_size)
        self.assertEqual(econ.holy_sites, {})
        self.assertEqual(econ.completed_holy_sites, set())
        placed = econ.tick({}, holy_site_orders=orders)
        self.assertEqual(placed["city_events"]["cap"]["district_completed"]["locked_cost"], 2)
        self.assertEqual(placed["faith_ledger"]["faith_after_milli"], 0)
        self.assertEqual(econ.tick({})["faith_ledger"]["faith_after_milli"], 2000)

    def test_trusted_harvest_commits_once_without_inflating_city_income(self):
        from fractions import Fraction
        from headless_harvest_settlement import HarvestReceipt
        tile = next(t for t in sim.snapshot(sim.demo_snapshot()).tiles if t.id == "a")
        city = self.base()
        state = replace(city.state,tiles=(tile,),builder_charges=2,project=MONUMENT,
                        growth_thresholds=((2,12000),))
        city = replace(city,state=state)
        econ = CampaignEconomy(Empire((city,),0),self.catalog,{"cap":CityInputs(5,(0,0,0))})
        receipt = HarvestReceipt(state,"a",Fraction(5,2),3,sim.Yield(1000,1000,0))
        with self.assertRaisesRegex(ValueError,"separate known city"):
            econ.tick({"cap":(GRANARY,30)},harvest_receipts={"cap":receipt})
        self.assertEqual(econ.empire.cities[0].state,state)
        row = econ.tick({},harvest_receipts={"cap":receipt},worked_overrides={"cap":[]})
        event = row["city_events"]["cap"]
        self.assertEqual(event["harvest_applied"],dict(plot="a",food_stock_credit=2.5,
                         project_stock_credit=3,charge_before=2,charge_after=1))
        self.assertEqual(econ.empire.cities[0].state.food,2500)
        self.assertEqual(econ.empire.cities[0].state.production,5000)
        self.assertEqual(row["economy_used"]["total_production"],2)
        saved = econ.empire
        with self.assertRaisesRegex(ValueError,"receipt does not match"):
            econ.tick({},harvest_receipts={"cap":receipt})
        self.assertEqual(econ.empire,saved)

    def test_research_policy_cannot_choose_locked_tech(self):
        from headless_offline_progression import Progression
        bad = Progression(self.catalog,research_policy=lambda *_:"TECH_WRITING")
        with self.assertRaisesRegex(ValueError,"locked"):
            bad.tick(20,0)
        self.assertEqual(bad.state.turn,1)
        calls=[]
        def choose(turn,track,options,done):
            calls.append((turn,track,dict(options),done))
            return "TECH_ASTROLOGY" if "TECH_ASTROLOGY" in dict(options) else None
        p=Progression(self.catalog,research_policy=choose)
        first=p.tick(1,0)
        self.assertEqual(first["selections"],{"technology":"TECH_ASTROLOGY"})
        self.assertNotIn("TECH_WRITING",calls[0][2])
        p.tick(25,0)
        self.assertIn("TECH_ASTROLOGY",p.technologies)
        self.assertEqual(sum(track=="technology" for _,track,_,_ in calls),1)

    def test_research_menu_cost_matches_queue_in_game_units(self):
        from headless_offline_progression import Progression
        picks = {"technology": "TECH_ASTROLOGY", "civic": "CIVIC_CODE_OF_LAWS"}
        seen = {}
        def choose(turn, track, options, _done):
            self.assertEqual(turn, 1)
            seen[track] = dict(options)[picks[track]]
            return picks[track]
        p = Progression(self.catalog, research_policy=choose)
        started = p.tick(1, 1)
        self.assertEqual(seen, {"technology": 25, "civic": 10})
        self.assertEqual(started["selected_costs"],seen)
        almost = p.tick(23, 8)
        self.assertEqual(almost["technologies"],[])
        self.assertEqual(almost["civics"],[])
        completed = p.tick(1, 1)
        self.assertEqual(completed["technologies"],["TECH_ASTROLOGY"])
        self.assertEqual(completed["civics"],["CIVIC_CODE_OF_LAWS"])

    def test_economic_card_choice_affects_cities_next_tick(self):
        c=self.base()
        calls=[]
        def choose(turn,options,prior):
            calls.append((turn,options,prior))
            return (COLONIZATION,) if COLONIZATION in options else (URBAN_PLANNING,)
        economy=CampaignEconomy(Empire((c,),0),self.catalog,
                                {c.id:CityInputs(5,(0,5000,0))},economic_policy=choose)
        logs=[economy.tick({}) for _ in range(20)]
        urban,= [x for x in logs if x["research"]["activated"]==(URBAN_PLANNING,)]
        self.assertEqual(urban["active_policies_used"],())
        row=logs[logs.index(urban)+1]
        self.assertEqual(row["active_policies_used"],(URBAN_PLANNING,))
        self.assertEqual(row["city_events"][c.id]["yield_per_tick"]["production"],3)
        colon,= [x for x in logs if x["research"]["activated"]==(COLONIZATION,)]
        row=logs[logs.index(colon)+1]
        self.assertEqual(row["active_policies_used"],(COLONIZATION,))
        self.assertEqual(row["city_events"][c.id]["yield_per_tick"]["production"],2)
        self.assertTrue(all(any(log["turn"]==turn and log["research"]["civics"]
             for log in logs) for turn,_,_ in calls))

    def test_god_king_capital_only_on_subsequent_ticks(self):
        for track_faith in (True, False):
            with self.subTest(track_faith=track_faith):
                c, n = self.base(), self.base("new")
                def choose(turn, options, prior):
                    self.assertIn(GOD_KING,options)
                    return (GOD_KING,) if not prior else (URBAN_PLANNING,)
                econ = CampaignEconomy(Empire((c,n),0), self.catalog,
                    {"cap":CityInputs(5,(0,40000,0),frozenset((PALACE,))),
                     "new":CityInputs(5,(0,0,0))}, economic_policy=choose, track_faith=track_faith)
                before, applied, after = (econ.tick({}) for _ in range(3))
                self.assertIn(GOD_KING,before["research"]["activated"])
                self.assertEqual(applied["active_policies_used"],(GOD_KING,))
                self.assertEqual(after["active_policies_used"],(URBAN_PLANNING,))
                self.assertEqual([r["economy_used"]["city_gold_after_modeled_upkeep"]
                                  for r in (before,applied,after)],
                                 [{"cap":3,"new":3},{"cap":4,"new":3},{"cap":3,"new":3}])
                self.assertEqual([r["gross_secondary_used"]["faith"] for r in (before,applied,after)],
                                 [0,1,0])
                self.assertEqual(econ.empire.treasury,19000)
                if track_faith:
                    self.assertEqual([r["faith_ledger"]["faith_after_milli"]
                                      for r in (before,applied,after)],[0,1000,1000])

    def test_native_fr2_first_builder_purchase_debit_only(self):
        root = Path(__file__).resolve().parents[1] / "runs/multimap-t60"
        path = root / "opening-economy-v1/events.jsonl"
        if not path.exists():
            self.skipTest("local recorded original-game trace not distributed")
        rows = [json.loads(l) for l in path.read_text(encoding="utf-8-sig").splitlines()]
        obs, = [r for r in rows if r.get("turn")==21 and r.get("slot")=="RL60_FR2_3B8617A6"
                and r.get("action")=="builder|65536|0" and r.get("verified") is True]
        self.assertEqual((obs["gold_before"],obs["gold"],obs["builders"]),(102,2,1))
        # Compare purchase debit, not end-turn treasury (which also credits income).
        source = sim.demo_snapshot()
        source["city"].update(turn=21,gold_stock=102)
        source["builder_offer"].update(eligible=True,gold_cost=100,charges=3)
        _, event = sim.step(sim.snapshot(source),"buy_builder")
        self.assertEqual(event["gold_spent"],obs["gold_before"]-obs["gold"])

    def test_synthetic_arrived_builder_mine_only_credits_when_worked(self):
        original = sim.snapshot(sim.demo_snapshot())
        first = self.base()
        child = self.base("new")
        # Fixture b is caller-verified bare owned hill in this synthetic case.
        cap = replace(first, state=replace(first.state, tiles=tuple(t for t in original.tiles if t.id == "b"),
                      project=None, project_cost=0, builder_charges=1))
        child = replace(child, state=replace(child.state, project=None, project_cost=0))
        campaign = CampaignEconomy(Empire((cap,child),0),self.catalog,
                                   {"cap":CityInputs(5,(12000,0,0)),"new":CityInputs(5,(0,0,0))})
        with self.assertRaisesRegex(ValueError,"requires Mining"):
            campaign.tick({},mine_receipts={"cap":"b"})
        self.assertEqual(campaign.progression.state.turn,1)
        for _ in range(12):
            if "TECH_MINING" in campaign.progression.technologies:
                break
            campaign.tick({},worked_overrides={"cap":[]})
        self.assertIn("TECH_MINING",campaign.progression.technologies)
        with self.assertRaisesRegex(ValueError,"owned plot"):
            campaign.tick({},mine_receipts={"new":"b"})
        bare, _ = sim.total_yield(campaign.empire.cities[0].state,worked_override=["b"])
        built = campaign.tick({},mine_receipts={"cap":"b"},worked_overrides={"cap":[]})
        self.assertEqual(built["city_events"]["cap"]["mine_applied"],
                         dict(plot="b",charge_before=1,charge_after=0,worked_production_bonus=0))
        self.assertEqual(built["city_events"]["cap"]["yield_per_tick"]["production"],2)
        self.assertEqual(built["city_events"]["new"]["yield_per_tick"]["production"],2)
        after = campaign.tick({},worked_overrides={"cap":["b"]})
        self.assertEqual(after["city_events"]["cap"]["yield_per_tick"]["production"],sim.units(bare.production)+1)
        self.assertEqual(after["city_events"]["new"]["yield_per_tick"]["production"],2)
        with self.assertRaisesRegex(ValueError,"owned plot"):
            campaign.tick({},mine_receipts={"cap":"b"})

    def test_opt_in_queue_switch_does_not_transfer_or_erase_investment(self):
        city = self.base(population=3)
        city = replace(city, state=replace(city.state, project=MONUMENT,
                    project_cost=30000, production=15000))
        campaign = CampaignEconomy(Empire((city,),0),self.catalog,
                                   {city.id:CityInputs(8,(0,0,0))},allow_queue_switch=True)
        first = campaign.tick({city.id:(SETTLER,4)})
        self.assertEqual(first["queue_switches"],{city.id:MONUMENT})
        self.assertEqual(first["city_events"][city.id]["production_stock"],2)
        self.assertEqual(campaign.shelved_production,{(city.id,MONUMENT):15000})
        state_before = campaign.empire
        turn_before = campaign.progression.state.turn
        with self.assertRaisesRegex(ValueError,"granary requires Pottery"):
            campaign.tick({city.id:(GRANARY,30)})
        self.assertIs(campaign.empire,state_before)
        self.assertEqual(campaign.progression.state.turn,turn_before)
        self.assertEqual(campaign.shelved_production,{(city.id,MONUMENT):15000})
        second = campaign.tick({city.id:(MONUMENT,30)})
        self.assertEqual(second["city_events"][city.id]["production_stock"],17)
        self.assertEqual(campaign.shelved_production,{(city.id,SETTLER):2000})

    def test_population_secondary_matches_native_city_rows(self):
        evidence = Path(__file__).resolve().parents[1] / "runs"
        # FR3 new second city has no Palace, observed worked tile has zero secondary
        # yield, and the T1 capital has Palace rates on top of the same pop-1 base.
        row = next(x.split("|") for x in json.loads(
            (evidence / "native-fr3-two-city-t17-economy-01.json").read_text("utf-8"))["native"]
            if x.startswith("city|17|131073|"))
        opening = json.loads((evidence / "native-fr3-t1-growth-01.json").read_text("utf-8"))["cities"][0]
        millis, numer = population_secondary_rates(self.catalog, 1)
        self.assertEqual(tuple(n/256 for n in numer),tuple(map(float, row[11:14])))
        self.assertEqual(tuple(n/256 for n in numer),
            (opening["science"]-2,opening["culture"]-1,opening["faith"]-1))
        self.assertEqual(millis,(500,297,0))
        self.assertEqual(population_secondary_rates(self.catalog, 2)[1], (256,153,0))

    def test_immediate_unmodified_carry_is_credited_only_to_same_city(self):
        cities = (self.base("a"), self.base("b"))
        cities = tuple(replace(c, state=replace(c.state, project=MONUMENT,
            project_cost=17000 if c.id=="a" else 20000, production=15000,
            city_base_yield=sim.Yield(4000,5000,3000))) for c in cities)
        campaign = CampaignEconomy(Empire(cities,0), self.catalog,
                                    {c.id: CityInputs(8,(0,0,0)) for c in cities})
        self.assertEqual(campaign.tick({})["unmodified_immediate_carry"], {"a":3})
        campaign.empire = Empire(tuple(replace(city, state=replace(city.state,
            city_base_yield=sim.Yield(4000,7000,3000))) for city in campaign.empire.cities),0)
        row = campaign.tick({c.id: (SETTLER,40) for c in cities})
        self.assertEqual(row["production_carry_applied"], {"a":3})
        self.assertEqual([row["city_events"][c.id]["production_stock"] for c in cities],[10,7])
        self.assertFalse(row["training_ready"])

    def test_granary_completion_scope_and_next_turn_food_housing(self):
        city = self.base(population=2)
        city = replace(city, state=replace(city.state, project=GRANARY,
            project_cost=32500, production=32250, food=0,
            city_base_yield=sim.Yield(6000,500,3000)))
        campaign = CampaignEconomy(Empire((city,),0), self.catalog,
                                   {"cap":CityInputs(3,(0,0,0))})
        first = campaign.tick({})["city_events"]["cap"]
        self.assertEqual(first["growth_food_applied"],1)
        self.assertEqual(first["gross_production_above_cost"],0.25)
        self.assertEqual(first["building_completed"],dict(id=GRANARY,housing_used=3,
            housing_after=5,base_food_gain=1,production_threshold=32.5))
        next_turn = campaign.tick({})["city_events"]["cap"]
        self.assertEqual(next_turn["growth_food_applied"],3)
        self.assertNotIn("building_completed",next_turn)
        self.assertEqual(campaign.city_inputs["cap"].housing,5)

    def test_unsupported_multiplier_excess_is_not_credited(self):
        city = self.base()
        city = replace(city, state=replace(city.state, project_cost=40000,
                          production=39000))
        campaign = CampaignEconomy(Empire((city,),0), self.catalog,
                                   {city.id:CityInputs(8,(0,0,0))})
        class Progress:
            state, events = campaign.progression.state, [{}]
            active_policies = (COLONIZATION,)
            def tick(self, *_):
                self.state = replace(self.state, turn=self.state.turn+1)
        campaign.progression = Progress()
        row = campaign.tick({})
        self.assertEqual(row["city_events"][city.id]["gross_production_above_cost"],2)
        self.assertEqual(row["unmodified_immediate_carry"],{})


if __name__ == "__main__":
    unittest.main()
