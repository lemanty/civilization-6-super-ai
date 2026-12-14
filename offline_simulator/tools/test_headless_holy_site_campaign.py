import json
from pathlib import Path
import unittest

from headless_campaign_city_seed import seed_city
from headless_campaign_economy import SHRINE
from headless_campaign_world import CampaignWorld, Unit
from headless_holy_site_campaign import make_provider
from headless_holy_site_placement import Rules
from headless_offline_full_campaign import run_campaign
from headless_unit_env import adjacent


class TestHolyCampaign(unittest.TestCase):
    def run_fixture(self, *, obscure, explicit_quote, hojo=False, shrine=False, initial_treasury=20, known_upkeep=True, changing_survey=False, desert_belief=None, work_ethic=None, bad_belief_rule=False, scripture=None, era_context=None, scripture_policy=False):
        g,m='TERRAIN_GRASS','TERRAIN_GRASS_MOUNTAIN'
        d,h='TERRAIN_DESERT','TERRAIN_DESERT_HILLS'
        rules=Rules({g,d,h},{g,m,d,h},set(),set(),{'DISTRICT_CITY_CENTER','DISTRICT_HOLY_SITE'},set(),set(),
                    (('terrain',m,1,1),),1,3,54)
        site=(2,2)
        around=[adjacent(site,'odd-r',i) for i in range(6)]
        center=around[0]
        known={site, *around}
        if obscure:
            known.remove(around[2])
        tiles={xy:dict(terrain='land',resource=None,owner=-1,safe=True,
                       occupied=False,site_allowed=xy==center) for xy in [site,*around]}
        w=CampaignWorld(tiles=tiles,edges={},sight={center:known},settlers=[Unit('s',center,2,2)],
                        visible=known)
        public={xy:dict(visible=True,terrain=m if xy in {around[1],around[2]} else g,
                        feature=None,resource=None) for xy in tiles}
        if desert_belief is not None:
            for xy, terrain in zip(around[3:5],(d,h),strict=True):
                public[xy]["terrain"]=terrain
        catalog=json.loads((Path(__file__).resolve().parents[1]/
                    'runs/headless-native-rules-with-movement.json').read_text())
        if bad_belief_rule:
            for row in catalog["tables"]["BeliefModifiers"]:
                if row["BeliefType"]=="BELIEF_WORK_ETHIC":
                    row["ModifierID"]="WORK_ETHIC_FOLLOWER_PRODUCTION"
        if not known_upkeep:
            row,=[row for row in catalog['tables']['Districts'] if row['DistrictType']=='DISTRICT_HOLY_SITE']
            del row['Maintenance']
        yields=dict(food=2,production=2,gold=0,science=20,culture=0,faith=0)
        civic_path = ["CIVIC_CODE_OF_LAWS", "CIVIC_FOREIGN_TRADE", "CIVIC_EARLY_EMPIRE",
                      "CIVIC_DRAMA_POETRY", "CIVIC_MYSTICISM", "CIVIC_THEOLOGY",
                      "CIVIC_CRAFTSMANSHIP", "CIVIC_STATE_WORKFORCE"]
        if scripture_policy:
            yields["culture"] = 40
        def research_pick(turn, track, options, done):
            available = dict(options)
            candidates = ["TECH_ASTROLOGY"] if track == "technology" else (
                civic_path if scripture_policy else [])
            return next((item for item in candidates if item in available), None)
        def pick_card(turn, options, previous):
            if "POLICY_SCRIPTURE" not in options:
                return ()
            return ("POLICY_SCRIPTURE",) if "POLICY_SCRIPTURE" not in previous and turn < 9 else ()
        def factory(e,capital):
            return seed_city(catalog=catalog,city_id=e['city_id'],center=center,
               center_yields=yields,owned_plots={site:dict(yields,production=9,science=0)},
               housing=5,growth_thresholds={'1':7,'2':12},turn=1,capital=capital,source='synthetic',
               map_id='holy-fixture',initial_project=None,initial_project_cost=None)
        def public_survey(turn, _visible):
            if not changing_survey or turn < 8:
                return public
            if turn == 8:
                return {xy:t for xy,t in public.items() if xy != around[2]}
            return public | {around[2]:dict(public[around[2]],terrain=g)}
        def choose_shrine(turn, cities, technologies, civics):
            return {city["id"]: SHRINE for city in cities if SHRINE in dict(city["production_options"])}
        return run_campaign(w,catalog,city_factory=factory,
            queue_policy=choose_shrine if shrine else lambda *_:{}, use_production_menu=shrine,
            movement_policy=lambda *_:'FOUND',terrain_scores={'land':0},settler_max_moves=2,
            initial_treasury=initial_treasury,end_turn=19 if shrine else (10 if changing_survey else 9),
            research_policy=research_pick,
            economic_policy=pick_card if scripture_policy else None,
            holy_site_provider=make_provider(rules,public_survey,lambda *_:explicit_quote,
                                                   follows_desert_folklore=desert_belief,
                                                   follows_work_ethic=work_ethic, scripture_slots=scripture,
                                                   era_context=era_context),
            holy_site_policy=lambda t,i,o:o[0][0],
            holy_site_profile="LEADER_HOJO_TOKIMUNE" if hojo else None)

    def test_hidden_neighbor_or_missing_quote_masks_action(self):
        for obscure,quote in ((True,6),(False,None)):
            r=self.run_fixture(obscure=obscure,explicit_quote=quote)
            self.assertFalse(any(frame['orders'] for frame in r['timeline']))

    def test_complete_building_reserves_plot_and_next_tick_credits_faith(self):
        r=self.run_fixture(obscure=False,explicit_quote=6)
        found,=[f for f in r['timeline'] if f['orders']]
        self.assertNotIn('2_2',found['economic']['city_events']['city_1']['worked'])
        tick,=[f for f in r['timeline']
                  if 'district_completed' in f['economic']['city_events']['city_1']]
        self.assertEqual(tick['economic']['city_events']['city_1']['district_completed']['locked_cost'],6)
        self.assertEqual(tick['economic']['faith_ledger']['faith_after_milli'],0)
        later=r['timeline'][r['timeline'].index(tick)+1]
        self.assertEqual(later['economic']['faith_ledger']['faith_after_milli'],2000)
        a,b=tick['economic'],later['economic']
        self.assertEqual((a['holy_site_gold_maintenance'],b['holy_site_gold_maintenance']),(0,1))
        self.assertEqual(b['treasury_after_maintenance'],
             a['treasury_after_maintenance']+b['city_events']['city_1']['yield_per_tick']['gold']-1)
        first = r['timeline'].index(tick)
        for n, frame in enumerate(r['timeline'][first:first+4]):
            points = frame['economic']['faith_ledger']['holy_site_base_prophet_points']
            self.assertEqual(points['after_milli'], n*1000)
        self.assertGreaterEqual(len(r['timeline'][first:first+4]), 4)

    def test_live_adjacency_refresh_requires_a_complete_visible_survey(self):
        r=self.run_fixture(obscure=False,explicit_quote=6,changing_survey=True)
        faith={f['turn']:f['economic']['faith_ledger'] for f in r['timeline']}
        self.assertEqual(faith[8]['district_faith_milli'],{'city_1':2000})
        self.assertEqual(faith[9]['district_faith_milli'],{'city_1':2000})
        self.assertEqual(faith[10]['district_faith_milli'],{'city_1':1000})
        self.assertEqual(faith[10]['holy_site_base_prophet_points']['applied_milli_by_city'],
                         {'city_1':1000})

    def test_desert_folklore_on_both_desert_terrains_only_when_city_follows(self):
        r=self.run_fixture(obscure=False,explicit_quote=6,desert_belief=lambda t,c: c=="city_1" and t<7)
        frames=[f["economic"] for f in r["timeline"]]
        completion,=[i for i,f in enumerate(frames)
                     if "district_completed" in f["city_events"]["city_1"]]
        a,b=frames[completion:completion+2]
        self.assertEqual(a["city_events"]["city_1"]["district_completed"]["faith_per_turn_milli"],4000)
        self.assertEqual(b["faith_ledger"]["district_faith_milli"],{"city_1":4000})
        self.assertEqual(frames[-1]["faith_ledger"]["district_faith_milli"],{"city_1":2000})
        with self.assertRaisesRegex(ValueError,"city-level"):
            self.run_fixture(obscure=False,explicit_quote=6,desert_belief=lambda *_:None)

    def test_work_ethic_mirrors_only_active_site_adjacency_into_real_production(self):
        params=dict(obscure=False,explicit_quote=6,shrine=True,desert_belief=lambda *_:True)
        base=self.run_fixture(**params)["timeline"]
        active=self.run_fixture(**params,work_ethic=lambda t,c:c=="city_1" and t<12)["timeline"]
        for ref, candidate in zip(base,active,strict=True):
            e=candidate["economic"]
            turn=candidate["from_turn"]
            adj=e["faith_ledger"]["district_faith_milli"]["city_1"]
            expected=4 if adj and turn < 12 else 0
            self.assertEqual(e["city_events"]["city_1"]["yield_per_tick"]["production"],
                             ref["economic"]["city_events"]["city_1"]["yield_per_tick"]["production"]+expected)
            self.assertEqual(e.get("work_ethic_production_milli_by_city",{}).get("city_1",0),expected*1000)
        queue=next(f for f in active if SHRINE in f["orders"].values())
        reference_queue=next(f for f in base if SHRINE in f["orders"].values())
        self.assertEqual(queue["economic"]["city_events"]["city_1"]["project_production_applied"],
                         reference_queue["economic"]["city_events"]["city_1"]["project_production_applied"]+4)
        frames=[f["economic"] for f in self.run_fixture(
            **params,work_ethic=lambda *_:True)["timeline"]]
        shrine=next(i for i,f in enumerate(frames) if
                    f["city_events"]["city_1"].get("building_completed",{}).get("id")==SHRINE)
        after=frames[shrine+1]
        self.assertEqual(after["faith_ledger"]["faith_income_milli"],6000)
        self.assertEqual(after["work_ethic_production_milli_by_city"],{"city_1":4000})

    def test_work_ethic_rejects_ambiguous_following_and_untrusted_rule(self):
        params=dict(obscure=False,explicit_quote=6)
        with self.assertRaisesRegex(ValueError,"city-level Work Ethic"):
            self.run_fixture(**params,work_ethic=lambda *_:None)
        with self.assertRaisesRegex(ValueError,"unsupported Work Ethic modifier"):
            self.run_fixture(**params,work_ethic=lambda *_:True,bad_belief_rule=True)

    def test_observed_scripture_doubles_site_not_building_and_does_not_compound(self):
        r=self.run_fixture(obscure=False,explicit_quote=6,shrine=True,
                           desert_belief=lambda *_:True,scripture=lambda t:t<17)
        frames={f["turn"]:f["economic"] for f in r["timeline"]}
        for turn in (15,16,17):
            faith=frames[turn]["faith_ledger"]
            self.assertEqual(faith["district_faith_milli"],{"city_1":8000})
        self.assertEqual(frames[18]["faith_ledger"]["district_faith_milli"],{"city_1":4000})
        self.assertEqual(frames[19]["faith_ledger"]["faith_income_milli"],6000)
        self.assertEqual(frames[17]["faith_ledger"]["faith_income_milli"],10000)
        self.assertEqual(frames[17]["religious_structure_faith"]["closing_milli_by_city"],{"city_1":10000})

    def test_model_can_slot_scripture_only_after_theology(self):
        r=self.run_fixture(obscure=False,explicit_quote=6,shrine=True,scripture_policy=True)
        frames=[f["economic"] for f in r["timeline"]]
        theology, = [i for i,x in enumerate(frames)
                     if "CIVIC_THEOLOGY" in x["research"]["civics"]]
        self.assertEqual(frames[theology]["research"]["activated"],("POLICY_SCRIPTURE",))
        self.assertTrue(all("POLICY_SCRIPTURE" not in x["active_policies_used"]
                            for x in frames[:theology+1]))
        after=frames[theology+1]
        self.assertIn("POLICY_SCRIPTURE",after["active_policies_used"])
        self.assertEqual(after["faith_ledger"]["district_faith_milli"],{"city_1":4000})
        removed=frames[theology+2]
        self.assertNotIn("POLICY_SCRIPTURE",removed["active_policies_used"])
        self.assertEqual(removed["faith_ledger"]["district_faith_milli"],{"city_1":2000})

    def test_missing_scripture_slot_or_unverified_stack_not_inferred(self):
        with self.assertRaisesRegex(ValueError,"policy-slot evidence"):
            self.run_fixture(obscure=False,explicit_quote=6,scripture=lambda _:None)
        with self.assertRaisesRegex(ValueError,"native stacking not verified"):
            self.run_fixture(obscure=False,explicit_quote=6,scripture=lambda _:True,
                             work_ethic=lambda *_:True)

    def test_exodus_credits_one_empire_bonus_and_leaves_faith_and_base_points_alone(self):
        from headless_era_faith import EX
        params = dict(obscure=False, explicit_quote=6, shrine=True)
        def era(t):
            period = "ERA_CLASSICAL" if t < 16 else "ERA_INDUSTRIAL"
            return dict(turn=t, world_era=period, selection_era=period,
                        selected_dedications=[EX], always_allowed_quest=False,
                        age="normal" if t < 12 else "golden", can_earn_prophet_class=True)
        baseline = self.run_fixture(**params)["timeline"]
        enhanced = self.run_fixture(**params, era_context=era)["timeline"]
        accumulated = 0
        for a, b in zip(baseline, enhanced, strict=True):
            old, new = a["economic"], b["economic"]
            for key in ("faith_ledger", "base_religious_prophet_points", "economy"):
                self.assertEqual(old[key], new[key])
            expected = 4000 if 12 <= b["from_turn"] < 16 else 0
            self.assertEqual(new["exodus_prophet_points"], dict(
                income_milli=expected, before_milli=accumulated,
                after_milli=accumulated+expected, native_timing_verified=False, rules_database_sha256=None))
            accumulated += expected
        self.assertEqual(accumulated, 16000)

    def test_exodus_eligibility_routes_once_without_fabricating_city_income(self):
        from headless_era_faith import EX
        params = dict(obscure=False, explicit_quote=6, shrine=True)
        def era(t):
            return dict(turn=t, world_era="ERA_CLASSICAL", selection_era="ERA_CLASSICAL",
                        selected_dedications=[EX], always_allowed_quest=False, age="golden",
                        can_earn_prophet_class=t<12)
        plain = self.run_fixture(**params)["timeline"]
        tested = self.run_fixture(**params, era_context=era)["timeline"]
        faith_total = points_total = 0
        for a,b in zip(plain,tested,strict=True):
            old, new = a["economic"], b["economic"]
            faith = new["faith_ledger"]
            converted = 4000 if b["from_turn"] >= 12 else 0
            faith_total += converted
            points_total += 4000-converted
            self.assertEqual(faith.get("exodus_faith_conversion_milli",0),converted)
            self.assertEqual(faith["city_faith_milli"],old["faith_ledger"]["city_faith_milli"])
            self.assertEqual(faith["faith_after_milli"]-old["faith_ledger"]["faith_after_milli"],faith_total)
            self.assertEqual(new["exodus_prophet_points"]["after_milli"],points_total)
            self.assertEqual(new["gross_secondary_used"],old["gross_secondary_used"])
        self.assertGreater(faith_total,0)
        self.assertGreater(points_total,0)
        with self.assertRaisesRegex(ValueError,"Prophet class eligibility"):
            self.run_fixture(**params,era_context=lambda t: dict(era(t),can_earn_prophet_class=None))

    def test_exodus_stays_off_without_evidence(self):
        r = self.run_fixture(obscure=False, explicit_quote=6)
        self.assertTrue(all("exodus_prophet_points" not in f["economic"] for f in r["timeline"]))

    def test_exodus_rejects_stale_opening_turn_or_stale_era_selection(self):
        from headless_era_faith import EX
        params = dict(obscure=False, explicit_quote=6)
        def era(t, *, turn_offset, selection):
            return dict(turn=t+turn_offset, world_era="ERA_CLASSICAL", selection_era=selection,
                        selected_dedications=[EX], age="golden", always_allowed_quest=False)
        with self.assertRaisesRegex(ValueError, "opening-turn era evidence"):
            self.run_fixture(**params, era_context=lambda t:era(t,turn_offset=-1,selection="ERA_CLASSICAL"))
        with self.assertRaisesRegex(ValueError, "selection_not_verified_for_current_era"):
            self.run_fixture(**params, era_context=lambda t:era(t,turn_offset=0,selection="ERA_ANCIENT"))

    def test_hojo_doubles_project_credit_not_locked_price(self):
        regular=self.run_fixture(obscure=False,explicit_quote=10)
        hojo=self.run_fixture(obscure=False,explicit_quote=10,hojo=True)
        def project_states(result):
            order,=[f for f in result["timeline"] if f["orders"]]
            done,=[f for f in result["timeline"]
                   if "district_completed" in f["economic"]["city_events"]["city_1"]]
            o=order["economic"]["city_events"]["city_1"]
            return (done["turn"],o["project_production_applied"],
                    o["yield_per_tick"]["production"],
                    done["economic"]["city_events"]["city_1"]["district_completed"]["locked_cost"])
        r,j=project_states(regular),project_states(hojo)
        self.assertLess(j[0],r[0])
        self.assertEqual(j[1],2*r[1])
        self.assertEqual(j[2:],r[2:])

    def test_shrine_menu_requires_own_completed_site_and_applies_faith_and_upkeep_later(self):
        result=self.run_fixture(obscure=False,explicit_quote=6,shrine=True)
        frames=result["timeline"]
        holy,=[f for f in frames if "district_completed" in f["economic"]["city_events"]["city_1"]]
        order,=[f for f in frames if SHRINE in f["orders"].values()]
        complete,=[f for f in frames if
            f["economic"]["city_events"]["city_1"].get("building_completed",{}).get("id")==SHRINE]
        self.assertEqual(order["from_turn"], holy["turn"])
        self.assertEqual(complete["economic"]["city_events"]["city_1"]["building_completed"]["production_threshold"],35)
        a=complete["economic"]
        b=frames[frames.index(complete)+1]["economic"]
        self.assertEqual((a["faith_ledger"]["faith_income_milli"],b["faith_ledger"]["faith_income_milli"]),
                         (2000,4000))
        self.assertEqual((a["shrine_gold_maintenance"],b["shrine_gold_maintenance"]),(0,1))
        gold_gross=b["city_events"]["city_1"]["yield_per_tick"]["gold"]
        self.assertEqual((a["holy_site_gold_maintenance"],b["holy_site_gold_maintenance"]),(1,1))
        self.assertEqual(b["treasury_after_maintenance"],a["treasury_after_maintenance"]+gold_gross-2)
        self.assertEqual(a["economy_used"]["total_gold_after_modeled_upkeep"], 4)
        self.assertEqual(b["economy_used"]["city_gold_after_modeled_upkeep"], {"city_1": 3})
        self.assertEqual(b["economy_used"]["total_gold_after_modeled_upkeep"], 3)
        self.assertEqual(b["economy_used"]["total_gold_after_modeled_upkeep"],
                         b["treasury_after_maintenance"] - a["treasury_after_maintenance"])
        self.assertEqual(b["faith_ledger"]["holy_site_base_prophet_points"]["applied_milli_by_city"],
                         {"city_1":1000})
        self.assertEqual(a["shrine_base_prophet_points"]["after_milli"],0)
        self.assertEqual(b["shrine_base_prophet_points"]["after_milli"],1000)

    def test_combined_base_prophet_income_matches_archived_fr2_shrine_boundary(self):
        # Match the relative, clean completion boundary rather than reusing
        # FR2 turns, yields, or archived player totals as simulator inputs.
        root=Path(__file__).resolve().parents[1]
        native=json.loads((root/"fixtures/fr2-native-expansion-religion-readback.json").read_text())
        points={r["data"]["turn"]:r["data"]["prophet"]
                for r in native["logs"]["religion"]["rows"]
                if isinstance(r["data"],dict)}
        frames=self.run_fixture(obscure=False,explicit_quote=6,shrine=True)["timeline"]
        completed,=[i for i,f in enumerate(frames) if
            f["economic"]["city_events"]["city_1"].get("building_completed",{}).get("id")==SHRINE]
        a,b=(f["economic"]["base_religious_prophet_points"]
             for f in frames[completed:completed+2])
        self.assertEqual([a["income_milli"],b["income_milli"]],
                         [1000*(points[t]-points[t-1]) for t in (25,26)])
        self.assertEqual(b["applied_milli_by_city"],{"city_1":2000})
        self.assertEqual(a["after_milli"],b["before_milli"])
        self.assertEqual(b["after_milli"]-b["before_milli"],2000)

    def test_faith_structure_timing_matches_archived_jp3_shrine_boundary(self):
        root = Path(__file__).resolve().parents[1]
        native = json.loads((root / "fixtures/jp3-shrine-boundary-readback.json").read_text())
        records = native["native-jp3-prayers-01.jsonl"]["rows"]
        before, = (r for r in records if r["stage"] == "before")
        done, = (r for r in records if r["stage"] == "shrine_boundary")
        following, = (r for r in records if r["stage"] == "after")
        frames = [f["economic"] for f in self.run_fixture(
            obscure=False, explicit_quote=6, shrine=True)["timeline"]]
        completion, = (i for i, e in enumerate(frames)
                       if e["city_events"]["city_1"].get("building_completed", {}).get("id") == SHRINE)
        a, b = frames[completion:completion+2]
        self.assertEqual(a["religious_structure_faith"], {
            "applied_milli_by_city": {"city_1": 1000 * (done["faith"]-before["faith"])},
            "closing_milli_by_city": {"city_1": 1000 * done["faith_per_turn"]}})
        # The prayer was queued in the native fork, so compare only the
        # stock delta, never its projected mixed UI rate or Prophet award.
        self.assertEqual(b["religious_structure_faith"]["applied_milli_by_city"],
                         {"city_1": 1000 * (following["faith"]-done["faith"])})
        self.assertEqual([e["faith_ledger"]["faith_income_milli"] for e in (a,b)],
                         [2000,4000])

    def test_gold_activation_matches_archived_fr2_site_and_shrine_boundaries(self):
        root=Path(__file__).resolve().parents[1]
        archive=json.loads((root/"fixtures/fr2-native-expansion-religion-readback.json").read_text())
        native={r["data"]["turn"]:r["data"] for r in archive["logs"]["religion"]["rows"]
                if isinstance(r["data"],dict)}
        frames=[f["economic"] for f in self.run_fixture(
            obscure=False,explicit_quote=6,shrine=True)["timeline"]]
        site,=[i for i,f in enumerate(frames)
               if "district_completed" in f["city_events"]["city_1"]]
        shrine,=[i for i,f in enumerate(frames)
                 if f["city_events"]["city_1"].get("building_completed",{}).get("id")==SHRINE]
        for start, turn in ((site,21),(shrine,25)):
            for offset in (0,1):
                f=frames[start+offset]
                cur=native[turn+offset]
                prev=native[turn+offset-1]
                with self.subTest(turn=turn+offset):
                    modeled_income=f["economy_used"]["total_gold_after_modeled_upkeep"]
                    modeled_gross=f["city_events"]["city_1"]["yield_per_tick"]["gold"]
                    native_delta=cur["gold"]-prev["gold"]
                    self.assertEqual(modeled_gross-modeled_income,cur["gold_yield"]-native_delta)
                    self.assertEqual(f["holy_site_gold_maintenance"]+f["shrine_gold_maintenance"],
                                     prev["upkeep"])

    def test_missing_holy_site_quote_keeps_shrine_out_of_menu(self):
        result=self.run_fixture(obscure=False,explicit_quote=None,shrine=True)
        self.assertFalse(any(SHRINE in f["orders"].values() for f in result["timeline"]))

    def test_missing_site_maintenance_is_not_assumed_free(self):
        result=self.run_fixture(obscure=False,explicit_quote=6,shrine=True,known_upkeep=False)
        self.assertFalse(any(frame["orders"] for frame in result["timeline"]))
        self.assertTrue(all("holy_site_gold_maintenance" not in frame["economic"]
                            for frame in result["timeline"]))
