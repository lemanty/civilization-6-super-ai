from dataclasses import replace
import json
from pathlib import Path
import unittest

from headless_campaign_city_seed import seed_city
from headless_campaign_economy import GRANARY, MONUMENT, SETTLER, settler_quote_from_catalog
from headless_campaign_world import CampaignWorld, Unit
from headless_offline_full_campaign import run_campaign, validate_settler_queues


class Integrate(unittest.TestCase):
    def test_plot_purchase_debits_once_and_only_worked_plot_adds_output(self):
        catalog = json.loads((Path(__file__).resolve().parents[1] /
            "runs/headless-native-rules-with-movement.json").read_text())
        center, plot, hidden = (0,0),(1,0),(2,0)
        known = {center,plot}
        def rates(p=0,s=0):
            return dict(food=2,production=p,gold=0,science=s,culture=0,faith=0)
        def run(balance, choice=None):
            visits = []
            w = CampaignWorld(tiles={xy:dict(owner=-1,safe=True,terrain="land",occupied=False,
                      site_allowed=xy==center,resource=None) for xy in (center,plot,hidden)},
                      edges={},sight={center:known},settlers=[Unit("s",center,2,2)],visible=known,
                      layout="axial")
            def factory(e, capital):
                return seed_city(catalog=catalog,city_id=e["city_id"],center=center,
                    center_yields=rates(1),owned_plots={},housing=4,growth_thresholds={"1":7},
                    turn=e["turn"],capital=capital,source="synthetic",map_id="plot-menu",
                    initial_project=None,initial_project_cost=None)
            def offer(world, economy):
                quote = dict(turn=world.turn,cost=25,yields=rates(7,3))
                return {("city_1",plot):quote,("city_1",hidden):quote,("foreign",plot):quote}
            def decide(t, menu):
                visits.append((t,menu))
                return ("city_1",plot) if choice is None else choice
            def citizens(t,pop,menu):
                return tuple(x for x,_ in menu) if t == 2 else ()
            result=run_campaign(w,catalog,city_factory=factory,queue_policy=lambda *_:{},
                terrain_scores={"land":0},settler_max_moves=2,initial_treasury=balance,
                movement_policy=lambda *_:"FOUND",worker_policy=citizens,end_turn=3,
                plot_quote_provider=offer,plot_purchase_policy=decide)
            return result["timeline"],visits,w
        frames,calls,w = run(25)
        bought,=[e for f in frames for e in f["actions"] if e["action"]=="buy_plot"]
        self.assertEqual((bought["turn"],bought["xy"],bought["treasury_before"],bought["treasury_after"]),
                         (1,plot,25,0))
        self.assertEqual(calls,[(1,(("city_1",plot,25),))])
        self.assertIsNone(w.purchasable_land_radius("city_1",plot))
        for old,new,expected in zip(run(0)[0],frames,(0,7),strict=True):
            self.assertEqual(new["economic"]["economy_used"]["total_production"]
                             -old["economic"]["economy_used"]["total_production"],expected)
        self.assertEqual(run(0)[1],[])
        funded,funded_calls,_ = run(50)
        repeated = [e for f in funded for e in f["actions"] if e["action"]=="buy_plot"]
        self.assertEqual(len(repeated),1)
        self.assertEqual(repeated[0]["treasury_after"],25)
        self.assertEqual(funded_calls,calls)
        with self.assertRaisesRegex(ValueError,"masked plot purchase"):
            run(25,choice=("city_1",hidden))

    def test_serial_settler_gate_accounts_for_jobs_ordered_on_earlier_turns(self):
        cities = (
            dict(id="capital", idle=False, project=SETTLER),
            dict(id="second", idle=True, project=None),
        )
        with self.assertRaisesRegex(ValueError, "parallel settler"):
            validate_settler_queues(cities, {"second": SETTLER})
        validate_settler_queues(cities, {})
        validate_settler_queues(cities, {"capital": MONUMENT, "second": SETTLER})
        with self.assertRaisesRegex(ValueError, "parallel settler"):
            validate_settler_queues(cities, {"capital": MONUMENT, "second": SETTLER},
                                    reserved={"capital"})

        # A previously finished project may remain attached to the city state.
        completed = (dict(cities[0], idle=True), cities[1])
        validate_settler_queues(completed, {"second": SETTLER})
        with self.assertRaisesRegex(ValueError, "parallel settler"):
            validate_settler_queues(completed, {"capital": SETTLER, "second": SETTLER})

    def test_policy_moves_produced_settler_and_two_cities_tick_to_60(self):
        catalog = json.loads((Path(__file__).resolve().parents[1] /
          "runs/headless-native-rules-with-movement.json").read_text("utf-8"))
        points = [(x, 0) for x in range(7)]
        tiles = {xy: dict(terrain="land", resource=None, safe=True, occupied=False,
            owner=-1, site_allowed=xy in {(0,0),(4,0)}) for xy in points}
        world = CampaignWorld(tiles=tiles, edges={(a,b):1 for a,b in zip(points,points[1:])},
            sight={a:[b for b in points if abs(a[0]-b[0])<=4] for a in points},
            settlers=[Unit("initial",(0,0),2,2)], visible=points[:5], layout="axial")
        def ramp(food, production, science=0):
            return dict(food=food,production=production,gold=0,science=science,culture=0,faith=0)
        def factory(event, *, capital):
            xy=event["xy"]
            return seed_city(catalog=catalog,city_id=event["city_id"],center=xy,
                center_yields=ramp(4,4),owned_plots={(xy[0]+1,0):ramp(2,2,1)},
                housing=5,growth_thresholds={"1":7,"2":12,"3":16},turn=event["turn"],
                capital=capital,source="synthetic",map_id="whole-campaign-fixture",
                layout="axial",initial_project_cost=12)
        def queue(_turn, cities, _tech, _civics):
            for c in cities:
                menu = dict(c["production_options"])
                if not c["idle"]:
                    self.assertFalse(menu)
                if c["population"] < 2:
                    self.assertNotIn(SETTLER,menu)
                if "TECH_POTTERY" not in _tech:
                    self.assertNotIn(GRANARY,menu)
                if MONUMENT in c["buildings"]:
                    self.assertNotIn(MONUMENT,menu)
            if len(cities)==1 and cities[0]["project"] != SETTLER and SETTLER in dict(cities[0]["production_options"]):
                self.assertEqual(dict(cities[0]["production_options"])[SETTLER],40)
                return {cities[0]["id"]:SETTLER}
            return {}
        result = run_campaign(world,catalog,city_factory=factory,queue_policy=queue,
            terrain_scores={"land":1},settler_max_moves=2,initial_treasury=0,use_production_menu=True)
        self.assertEqual(result["turn"],60)
        self.assertEqual(result["final_city_count"],2)
        self.assertEqual([r["turn"] for r in result["timeline"]],list(range(2,61)))
        events = [e for r in result["timeline"] for e in r["actions"]]
        self.assertEqual([e["xy"] for e in events if e["action"]=="found"],[(0,0),(4,0)])
        self.assertEqual(len([e for e in events if e["action"]=="move"]),4)
        ticks=[r["economic"] for r in result["timeline"]]
        quotes=[q for t in ticks for q in t["catalog_queue_quotes"].values()]
        self.assertEqual([(q["cost"],q["completed_at_order"]) for q in quotes],[(40,0)])
        birth_frames=[t for t in ticks if t["birth_requests"]]
        self.assertEqual(len(birth_frames),1)
        self.assertEqual(birth_frames[0]["completed_settlers"],1)
        self.assertEqual(settler_quote_from_catalog(catalog,"GAMESPEED_ONLINE",1),55)
        with self.assertRaises(ValueError):
            settler_quote_from_catalog(catalog,"GAMESPEED_ONLINE",None)
        tick=result["timeline"][-1]["economic"]
        self.assertEqual(len(tick["city_events"]),2)
        self.assertGreaterEqual(tick["gross_secondary_used"]["science"],2)
        self.assertIsNone(result["full_v21"])
        self.assertFalse(result["training_ready"])


    def test_next_settler_price_is_shared_and_founding_does_not_raise_it(self):
        root = Path(__file__).resolve().parents[1]
        catalog = json.loads((root / "runs/headless-native-rules-with-movement.json").read_text())
        logs = json.loads((root / "fixtures/fr2-native-expansion-religion-readback.json").read_text())["logs"]
        first = int(logs["birth_before"]["rows"][0]["data"])
        second = int(logs["birth_after"]["rows"][-1]["data"])
        points = [(x,0) for x in range(10)]
        sites = {(0,0),(4,0),(8,0)}
        w = CampaignWorld(
            tiles={xy: dict(terrain="land", resource=None, owner=-1, safe=True,
                            occupied=False, site_allowed=xy in sites) for xy in points},
            edges={(a,b): 1 for a,b in zip(points,points[1:])},
            sight={a: points for a in points}, settlers=[Unit("s",(0,0),2,2)],
            visible=points, layout="axial")

        def factory(e, *, capital):
            return seed_city(catalog=catalog,city_id=e["city_id"],center=e["xy"],
                center_yields=dict(food=6,production=8,gold=0,science=0,culture=0,faith=0),
                owned_plots={},housing=5,growth_thresholds={"1":4,"2":200},
                turn=e["turn"],capital=capital,source="synthetic",map_id="shared-settler-quote",
                layout="axial",initial_project=None,initial_project_cost=None)

        chosen = []
        def pick(_turn,cities,*_):
            eligible = {c["id"]: dict(c["production_options"])[SETTLER] for c in cities
                        if SETTLER in dict(c["production_options"])}
            if len(chosen)==0 and "city_1" in eligible:
                self.assertEqual(eligible["city_1"],first)
                chosen.append("city_1")
                return {"city_1": SETTLER}
            if len(chosen)==1 and "city_2" in eligible:
                self.assertEqual(eligible, {"city_1": second, "city_2": second})
                chosen.append("city_2")
                return {"city_2": SETTLER}
            return {}

        out = run_campaign(w,catalog,city_factory=factory,queue_policy=pick,
            terrain_scores={"land":1},settler_max_moves=2,initial_treasury=0,
            use_production_menu=True,end_turn=30)
        births = [e for f in out["timeline"] if (e:=f["economic"])["birth_requests"]]
        self.assertEqual(chosen, ["city_1","city_2"])
        self.assertEqual(out["final_city_count"],3)
        self.assertEqual([x["settler_quote_boundary"]["locked_cost_by_city"] for x in births],
                         [{"city_1":first},{"city_2":second}])
        self.assertEqual(births[0]["settler_quote_boundary"]["next_empire_quote"],second)
        founding, = [f for f in out["timeline"] if any(
            e["action"]=="found" and e["city_id"]=="city_2" for e in f["actions"])]
        self.assertEqual(founding["economic"]["settler_quote_boundary"]["next_empire_quote"],second)
        self.assertEqual(founding["economic"]["completed_settlers"],1)

    def test_legal_menu_replace_banks_each_item_and_ticks_once(self):
        catalog = json.loads((Path(__file__).resolve().parents[1] /
            "runs/headless-native-rules-with-movement.json").read_text())
        xy = (0,0)
        world = CampaignWorld(tiles={xy:dict(terrain="land",resource=None,safe=True,
            occupied=False,owner=-1,site_allowed=True)}, edges={},sight={xy:{xy}},
            settlers=[Unit("initial",xy,2,2)],visible={xy},layout="axial")
        def factory(event, *, capital):
            return seed_city(catalog=catalog, city_id=event["city_id"], center=xy,
                center_yields=dict(food=4,production=4,gold=0,science=0,culture=0,faith=0),
                owned_plots={}, housing=5,growth_thresholds={"1":4,"2":99},turn=event["turn"],
                capital=capital,source="synthetic",map_id="menu-replace",layout="axial",
                initial_project=None,initial_project_cost=None)
        opts = {}
        def policy(turn,cities,*_):
            cap, = cities
            opts[turn] = cap
            pick = {1:MONUMENT,4:SETTLER,5:MONUMENT}.get(turn)
            return {} if pick is None else {cap["id"]:pick}
        r = run_campaign(world,catalog,city_factory=factory,queue_policy=policy,
            terrain_scores={"land":1},settler_max_moves=2,initial_treasury=0,
            use_production_menu=True,allow_queue_switch=True,end_turn=6)
        self.assertEqual(opts[4]["production_mode"],"replace_current")
        self.assertNotIn(MONUMENT,dict(opts[4]["production_options"]))
        self.assertEqual(dict(opts[4]["production_options"])[SETTLER],40)
        city = "city_1"
        into = r["timeline"][3]["economic"]
        back = r["timeline"][4]["economic"]
        self.assertEqual(into["queue_switch_details"][city],
            dict(previous=MONUMENT,saved=18,selected=SETTLER,resumed=0,carry=0,cost=40))
        self.assertEqual(into["city_events"][city]["production_stock"],6)
        self.assertEqual(back["queue_switch_details"][city],
            dict(previous=SETTLER,saved=6,selected=MONUMENT,resumed=18,carry=0,cost=30))
        self.assertEqual(back["city_events"][city]["production_stock"],24)

    def test_blocked_civilian_birth_is_rejected_before_world_advances(self):
        catalog=json.loads((Path(__file__).resolve().parents[1] /
            "runs/headless-native-rules-with-movement.json").read_text())
        a=(0,0)
        world=CampaignWorld(tiles={a:dict(terrain="land",resource=None,safe=True,occupied=False,
            owner=-1,site_allowed=True)},edges={},sight={a:{a}},
            settlers=[Unit("initial",a,2,2)],visible={a},layout="axial")

        def factory(event, *, capital):
            return seed_city(catalog=catalog,city_id=event["city_id"],center=a,
                center_yields=dict(food=100,production=100,gold=0,science=0,culture=0,faith=0),
                owned_plots={},housing=5,growth_thresholds={"1":7},turn=event["turn"],
                capital=capital,source="synthetic",map_id="blocked-birth-fixture",
                layout="axial",initial_project=None,initial_project_cost=None)

        def queue(turn,cities,*_):
            if turn==2:
                city=cities[0]["id"]
                # Arrange the unsupported already occupied civilian layer.
                world.spawn_builder("existing",city,2,3)
                return {city:SETTLER}
            return {}

        with self.assertRaisesRegex(ValueError,"settler spawn blocked"):
            run_campaign(world,catalog,city_factory=factory,queue_policy=queue,
                terrain_scores={"land":1},settler_max_moves=2,initial_treasury=0,
                use_production_menu=True,end_turn=4,movement_policy=lambda *_:"FOUND")
        self.assertEqual(world.turn,2)
        self.assertEqual(list(world.builders),["existing"])
        self.assertFalse(world.units)

    def _reject_invalid_capital_ledger(self, edit, expected):
        catalog = json.loads((Path(__file__).resolve().parents[1] /
          "runs/headless-native-rules-with-movement.json").read_text("utf-8"))
        a = (0,0)
        w = CampaignWorld(
            tiles={a:dict(terrain="land",resource=None,owner=-1,safe=True,occupied=False,site_allowed=True)},
            edges={},sight={a:{a}},settlers=[Unit("s",a,2,2)],visible={a},layout="axial")
        def wrong_factory(event, capital):
            city, data = seed_city(catalog=catalog,city_id=event["city_id"],center=a,
                center_yields=dict(food=2,production=1,gold=0,science=0,culture=0,faith=0),
                owned_plots={},housing=5,growth_thresholds={"1":7},turn=event["turn"],
                capital=capital,source="synthetic",map_id="wrong-center",
                initial_project=None,initial_project_cost=None)
            return edit(city), data

        def unexpected_tick(*_):
            self.fail("invalid capital ledger entered the production loop")

        with self.assertRaisesRegex(ValueError, expected):
            run_campaign(w,catalog,city_factory=wrong_factory,queue_policy=unexpected_tick,
                terrain_scores={"land":1},settler_max_moves=2,initial_treasury=0,
                end_turn=2,movement_policy=lambda *_:"FOUND")
        self.assertEqual(w.turn,1)

    def test_campaign_does_not_tick_a_ledger_for_the_wrong_founded_plot(self):
        self._reject_invalid_capital_ledger(lambda city:replace(city,center="1_0"),
                                           "ledger center")

    def test_first_capital_cannot_import_population_food_or_production_stock(self):
        for alteration in (dict(population=2), dict(food=1000), dict(production=1000)):
            with self.subTest(alteration=alteration):
                self._reject_invalid_capital_ledger(
                    lambda city:replace(city,state=replace(city.state,**alteration)),
                    "invalid newly founded state")

    def test_synthetic_builder_spending_to_worked_mine(self):
        for move_cost in (1,2):
            with self.subTest(move_cost=move_cost):
                self.check_builder_spending_to_worked_mine(move_cost)

    def check_builder_spending_to_worked_mine(self,move_cost):
        import headless_opening as sim
        catalog = json.loads((Path(__file__).resolve().parents[1] /
          "runs/headless-native-rules-with-movement.json").read_text("utf-8"))
        a,b=(0,0),(1,0)
        world=CampaignWorld(tiles={x:dict(terrain="land",resource=None,owner=-1,
            safe=True,occupied=False,site_allowed=x==a) for x in (a,b)},
            edges={(a,b):move_cost},sight={a:{a,b},b:{a,b}},settlers=[Unit("initial",a,2,2)],
            visible={a,b},layout="axial")
        def factory(event,capital):
            rates=dict(food=2,production=2,gold=0,science=12,culture=0,faith=0)
            city,data=seed_city(catalog=catalog,city_id=event["city_id"],center=a,
                center_yields=rates,owned_plots={b:dict(rates,science=0)},housing=5,
                growth_thresholds={"1":7,"2":12,"3":16},turn=1,capital=capital,
                source="synthetic",map_id="builder-test",layout="axial",
                initial_project=None,initial_project_cost=None)
            tile=replace(city.state.tiles[0],improvement=sim.Yield(0,1000,0))
            return replace(city,state=replace(city.state,tiles=(tile,))),data
        def builder(turn,uid,xy,charges,moves,mine,purchases):
            if purchases:
                return purchases[0]
            if mine:
                return "MINE"
            return moves[0] if moves else None
        result=run_campaign(world,catalog,city_factory=factory,queue_policy=lambda *_:{},
            terrain_scores={"land":1},settler_max_moves=2,initial_treasury=102,
            builder_policy=builder,verified_bare_hills={b},observed_first_builder_cost=100,
            adjacent_mines_only=True,
            end_turn=20,movement_policy=lambda *_:"FOUND")
        acts=[x for r in result["timeline"] for x in r["actions"]]
        purchase,move,mine=acts[1:]
        self.assertEqual(purchase["gold_before"]-purchase["gold_after"],100)
        self.assertEqual(mine["turn"]-move["turn"],move_cost-1)
        self.assertEqual((move["moves_before"],move["moves_after"]),(2,2-move_cost))
        self.assertEqual(mine["charge_after"],2)
        frames=result["timeline"]
        before=frames[mine["turn"]-2]["economic"]["economy"]["total_production"]
        after=frames[mine["turn"]-1]["economic"]["economy"]["total_production"]
        self.assertEqual(after,before+1)


    def test_witnessed_harvest_links_builder_map_and_city_settlement(self):
        import headless_opening as sim
        catalog = json.loads((Path(__file__).resolve().parents[1] /
          "runs/headless-native-rules-with-movement.json").read_text("utf-8"))
        a,b=(0,0),(1,0)

        def scenario(*, food, move_cost, resource="RESOURCE_WHEAT", production=0, science=50, charges=3, gold=0, tech=None):
            world=CampaignWorld(tiles={x:dict(terrain="land",
                resource=resource if x==b else None, owner=0 if x==b else -1,
                safe=True,occupied=False,site_allowed=x==a) for x in (a,b)},
                edges={(a,b):move_cost},sight={a:{a,b},b:{a,b}},settlers=[Unit("initial",a,2,2)],
                visible={a,b},layout="axial")
            checked = []
            def factory(event,capital):
                world.spawn_builder("fixture",event["city_id"],2,charges)
                rates=dict(food=2,production=1,gold=0,science=science,culture=0,faith=0)
                return seed_city(catalog=catalog,city_id=event["city_id"],center=a,
                    center_yields=rates,owned_plots={b:dict(rates,food=3,science=0)},housing=5,
                    growth_thresholds={"1":12,"2":20,"3":32},turn=1,capital=capital,
                    source="synthetic",map_id="harvest-test",layout="axial",
                    initial_project=None,initial_project_cost=None)
            def replay(w,truth):
                if w.turn != 3:
                    return None
                checked.append(truth)
                return dict(uid="fixture",xy=b,resource=resource,food=food,production=production,gold=gold,
                    post_plot_yields=sim.Yield(1000,1000,0))
            def builder(turn,_uid,_xy,_charges,moves,_mine,_purchases):
                return moves[0] if turn==3 and moves else None
            def run():
                return run_campaign(world,catalog,city_factory=factory,queue_policy=lambda *_:{},
                    terrain_scores={"land":1},settler_max_moves=2,initial_treasury=0,
                    builder_policy=builder,end_turn=4,movement_policy=lambda *_:"FOUND",
                    witnessed_harvest=replay, research_policy=None if tech is None else
                    lambda _t,_kind,options,_done: tech if tech in dict(options) else None)
            return world, checked, run

        world, checked, run = scenario(food=2,move_cost=1)
        frame = run()["timeline"][-1]
        move, harvest=frame["actions"]
        self.assertEqual((move["moves_after"],harvest["charge_before"],harvest["charge_after"]),
                         (1,3,2))
        self.assertEqual(harvest["food_stock_credit"],2)
        self.assertEqual((harvest["prerequisite"],harvest["yield_component"]),("TECH_POTTERY","food"))
        self.assertIsNone(world._tiles[b]["resource"])
        state=checked[0].empire.cities[0].state
        self.assertEqual((state.food,state.builder_charges,state.tiles[0].yields.food),(9000,0,1000))

        world, checked, run = scenario(food=2,move_cost=1,charges=1)
        _, last_harvest = run()["timeline"][-1]["actions"]
        self.assertEqual((last_harvest["charge_before"],last_harvest["charge_after"],
                          last_harvest["food_stock_credit"]), (1,0,2))
        self.assertNotIn("fixture",world.builders)
        self.assertNotIn(b,world._occupied_on_layer())
        self.assertIsNone(world._tiles[b]["resource"])

        world, checked, run = scenario(food=12,move_cost=1,charges=1)
        with self.assertRaisesRegex(ValueError, "crossing growth"):
            run()
        self.assertEqual(world.builders["fixture"][1],1)
        self.assertEqual(world._tiles[b]["resource"],"RESOURCE_WHEAT")
        self.assertEqual(checked[0].empire.cities[0].state.food,6000)

        for food, cost, problem in ((12,1,"crossing growth"),(2,2,"arrived builder")):
            with self.subTest(food=food,cost=cost):
                world, checked, run = scenario(food=food,move_cost=cost)
                with self.assertRaisesRegex(ValueError, problem):
                    run()
                self.assertEqual(world.builders["fixture"][1],3)
                self.assertEqual(world._tiles[b]["resource"],"RESOURCE_WHEAT")
                state=checked[0].empire.cities[0].state
                self.assertEqual((state.food,state.tiles[0].yields.food),(6000,3000))


        args = dict(move_cost=1, resource="RESOURCE_COPPER", charges=1, tech="TECH_MINING")
        world, checked, run = scenario(food=0,gold=15,**args)
        frames = run()["timeline"]
        _, copper = frames[-1]["actions"]
        self.assertEqual((copper["treasury_stock_credit"], copper["food_stock_credit"],
                          copper["project_stock_credit"], copper["charge_after"]), (15,0,0,0))
        self.assertEqual(checked[0].empire.treasury,30000)
        self.assertEqual(frames[-1]["economic"]["economy_used"]["total_gold_after_modeled_upkeep"],5)
        self.assertNotIn("fixture",world.builders)
        self.assertIsNone(world._tiles[b]["resource"])
        world, checked, run = scenario(food=2,gold=15,**args)
        with self.assertRaisesRegex(ValueError, "yield type"):
            run()
        self.assertEqual(checked[0].empire.treasury,10000)
        self.assertEqual(world._tiles[b]["resource"],"RESOURCE_COPPER")
        self.assertEqual(world.builders["fixture"][1],1)

        # These orders previously could supply an arbitrary prerequisite and credit.
        for inputs, problem in (
            (dict(resource="RESOURCE_IRON"), "cannot be harvested"),
            (dict(science=0), "cannot be harvested"),
            (dict(production=2), "yield type"),
        ):
            with self.subTest(inputs=inputs):
                world, checked, run = scenario(food=2, move_cost=1, **inputs)
                with self.assertRaisesRegex(ValueError, problem):
                    run()
                self.assertEqual(world.builders["fixture"][1],3)
                self.assertEqual(world._tiles[b]["resource"],inputs.get("resource","RESOURCE_WHEAT"))
                self.assertEqual(checked[0].empire.cities[0].state.tiles[0].yields.food,3000)


if __name__ == "__main__":
    unittest.main()
