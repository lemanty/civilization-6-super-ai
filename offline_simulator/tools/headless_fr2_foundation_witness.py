"""FR2 T1 founding witness, not a free rollout or a parity claim."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

from headless_campaign_city_seed import plot_id, seed_city
from headless_offline_full_campaign import run_campaign
from headless_multicity_rules import building_yields
from headless_native_campaign_input import HASHES, SCHEMA, _build
from headless_offline_settler_policy import choose_site_action
from headless_static_yields import StaticYields
from headless_t1_input import load_native_t1, require
from headless_unit_env import adjacent
import headless_opening as sim

SLOT = "RL60_FR2_3B8617A6"


def citizen_lock_evidence(snapshot, *, plot_ids):
    """Return measured lock state only for listed candidates, never infer focus."""
    records = snapshot["tiles"]
    require(len(records) == len(plot_ids)
            and {p["id"] for p in records} == set(plot_ids), "citizen candidate list changed")
    worked = [plot_ids[p["id"]] for p in records if p["workers"] == 1]
    locks = [p.get("locked") for p in records]
    known = all(type(v) is int and v in (0, 1) for v in locks)
    locked = [plot_ids[p["id"]] for p in records if p["locked"] == 1] if known else None
    return dict(worked=worked, locked=locked, focus_flags=None,
                raw_city_science=None, neutral_default_verified=False)


def reconstruct(a, rows, catalog, yields, *, compact_end_turn=3, shadow_menu_controller=False, opening_quote_receipt=None, production_pilot=False, queue_switch=False, keep_first_lock=False, scout_shadow=False, shadow_end_turn=21, score_visible_yields=False, continue_child_production=False, river_edges=None, max_settler_orders=1, develop_capital=False, use_production_menu=False, city_water=None, growth_quotes=None, builder_pilot=False, urban_planning_pilot=False, astrology_first=False):
    require(type(compact_end_turn) is int and 3 <= compact_end_turn <= 17, "compact horizon must be T3 through T17")
    if opening_quote_receipt is not None and not (production_pilot and scout_shadow):
        raise ValueError("opening quote witness requires the approximate map pilot")
    if shadow_menu_controller and not (production_pilot and scout_shadow and use_production_menu
                                       and not queue_switch and max_settler_orders == 1):
        raise ValueError("shadow menu controller needs a one-Settler map pilot without prescribed switches")
    if builder_pilot and not (production_pilot and scout_shadow and river_edges is not None):
        raise ValueError("builder pilot requires conservative FR2 original map")
    if use_production_menu and not production_pilot:
        raise ValueError("production menu requires the pilot")
    if develop_capital and not (production_pilot and scout_shadow and continue_child_production):
        raise ValueError("capital development requires the Granary-enabled scout pilot")
    if type(max_settler_orders) is not int or not 1 <= max_settler_orders <= 3:
        raise ValueError("pilot supports one to three settler orders")
    if max_settler_orders > 1 and not (production_pilot and scout_shadow and river_edges is not None):
        raise ValueError("repeated expansion requires the conservative real-map pilot")
    parent = a["provenance"]["parent_sha256"].lower()
    initial, = [u for u in a["units"] if u["type"] == "UNIT_SETTLER"]
    center = tuple(initial["xy"])
    candidates = [r for r in rows if r.get("arm") == "baseline" and r.get("slot") == SLOT]
    found, = [r for r in candidates if r["stage"] == "founded" and r.get("turn") == 1]
    require(found["sha"].lower() == parent and (found["x"], found["y"]) == center,
            "not the pinned in-place opening")
    # Old citizen rows predate explicit run_id. Require the same parent and
    # contiguous found -> verified start -> first native citizen measurement.
    i = rows.index(found)
    verified, snap = rows[i+1:i+3]
    require(verified["stage"] == "start_verified" and verified.get("xy") == list(center)
            and verified.get("run_id",found["run_id"]) == found["run_id"] and verified.get("turn") == 1
            and snap["stage"] == "citizen_snapshot" and snap.get("turn") == 1
            and all(r["sha"].lower() == parent and r.get("arm") == "baseline"
                    and r.get("slot") == SLOT and r.get("plan") == found["plan"] for r in (verified,snap))
            and snap.get("run_id",found["run_id"]) == found["run_id"],
            "unexpected opening capture boundary")
    require(snap["population"] == 1, "expected a new capital")
    by_id = a["map"]["tiles"]
    city_tile, = [t for t in by_id if tuple(t["xy"]) == center]
    require(city_tile["feature"] == "FEATURE_FOREST" and city_tile["resource"] == "-"
            and city_tile["visible"], "unsupported founding fixture")
    # Candidate post-founding rule: removable forest is gone; city center has
    # 2 food / 1 production floors, applied before independently adding Palace.
    cleared = yields.static_yields(city_tile["terrain"])
    palace = building_yields(catalog, ("BUILDING_PALACE",))
    base = dict(food=max(2,cleared.food)+palace["food"],
                production=max(1,cleared.production)+palace["production"],
                gold=cleared.gold+palace["gold"])
    tiles, workers, differences = [], [], []
    secondary = {}
    owned = {}
    for p in snap["tiles"]:
        t = by_id[p["id"]]
        require(t["id"] == p["id"] and t["xy"] == [p["x"],p["y"]] and t["visible"]
                and p["capacity"] >= p["workers"] and p["workers"] in (0,1), "invalid worked plot")
        resource = t["resource"]
        # Ley Line is not used here: no disclosure inferred from the capture.
        require(resource in ("-", "RESOURCE_LEY_LINE", "RESOURCE_WHEAT"),
                "unknown resource or disclosure scope")
        raw = yields.visible_yields(t["terrain"], None if t["feature"] == "-" else t["feature"],
                                    disclosed_resource=resource if resource == "RESOURCE_WHEAT" else None)
        ident = plot_id(tuple(t["xy"]))
        owned[tuple(t["xy"])] = raw
        secondary[ident] = raw.science + raw.culture + raw.faith
        if (raw.food,raw.production) != (p["food"],p["production"]):
            differences.append(ident)
        tiles.append(sim.Tile(ident,True,1,True,True,False,None,
                              sim.Yield(raw.food*1000,raw.production*1000,raw.gold*1000),None))
        if p["workers"]:
            workers.append(ident)
    require(len(workers) == 1, "missing captured worked plot")
    state = SimpleNamespace(tiles=tuple(tiles),population=1,city_base_yield=sim.yields(base,"center"))
    native = dict(food=snap["food_yield"], production=snap["production_yield"], worked=workers)
    def measured(override=None):
        raw, worked = sim.total_yield(state, worked_override=override)
        return dict(food=sim.units(raw.food),production=sim.units(raw.production),worked=list(worked))
    replay, default = measured(workers), measured()
    plot_ids = {p["id"]: plot_id((p["x"], p["y"])) for p in snap["tiles"]}
    lock_evidence = citizen_lock_evidence(snap, plot_ids=plot_ids)
    interventions = [r for r in rows[i+3:] if r.get("stage") == "food_tile_checked"
                     and r.get("turn") == snap["turn"] and r.get("sha") == snap["sha"]
                     and r.get("slot") == snap["slot"] and r.get("arm") == snap["arm"]
                     and r.get("plan") == snap["plan"]]
    if len(interventions) == 1:
        forced = interventions[0]
        checked = citizen_lock_evidence(forced, plot_ids=plot_ids)
        forced_rates = measured(checked["worked"])
        lock_evidence["forced_food_control"] = dict(
            **checked,
            native_food=forced["food_yield"], native_production=forced["production_yield"],
            offline_food=forced_rates["food"], offline_production=forced_rates["production"])
    lock_evidence["static_candidates"] = [
        dict(plot=t.id, static_science=owned[tuple(map(int,t.id.split("_")))].science,
             food=sim.units(t.current_yield.food), production=sim.units(t.current_yield.production),
             offline_food_production_gold_rank=sim.units(sim.tile_value(t.current_yield)))
        for t in tiles]

    # Shadow only: preserve the primary economic ranking; use independent
    # secondary tile yields instead of the string coordinates on a tie.
    ranked = sorted(tiles, key=lambda t: (-sim.tile_value(t.current_yield),
                                           -secondary[t.id], t.id))
    shadow = measured([t.id for t in ranked[:state.population]])
    choice, = [r for r in candidates if r["stage"] == "site_decision"
               and r.get("run_id") == found["run_id"]]
    observed = {x[0]:tuple(x[1:3]) for x in choice["candidates"]}
    require(observed.get(-1) == center and len(observed) == 7, "incomplete T1 directional evidence")
    maps = [(layout,offset) for layout in ("odd-r","even-r") for offset in range(6)
            if all(adjacent(center,layout,(d+offset)%6) == observed[d] for d in range(6))]
    require(len(maps) == 1, "no unique local movement-direction match")
    production = [r for r in candidates if r["stage"] == "production"
                  and r.get("run_id") == found["run_id"] and r.get("turn") in (1,2)]
    require([(r["turn"], r["cities"], r["queues"].split(":")[-1]) for r in production] ==
            [(1,1,"NONE"),(2,1,"BUILDING_MONUMENT")], "unverified first queue timeline")
    unit, = [r for r in catalog["tables"]["Units"] if r["UnitType"] == "UNIT_SETTLER"]
    require(unit["FoundCity"] == 1 and unit["BaseMoves"] == initial["moves_remaining"],
            "unverified settler movement cap")
    # No later view, river crossing or occupancy assumed. This sidecar is for
    # the single witnessed in-place action, not reusable campaign evidence.
    warrior, = [u for u in a["units"] if u["type"] == "UNIT_WARRIOR"]
    warrior_rule, = [r for r in catalog["tables"]["Units"] if r["UnitType"] == "UNIT_WARRIOR"]
    warrior_plot, = [t for t in by_id if t["xy"] == warrior["xy"]]
    require(warrior_plot["visible"] and warrior_rule["BaseMoves"] == warrior["moves_remaining"],
            "unverified T1 Warrior placement or cap")
    # Origin-only entries are conservative stand-ins required to hold each
    # unit in place, not verified personal sight. No routes are available,
    # the Warrior is held still, and the compact check never reads T2 sight.
    sidecar = dict(schema=SCHEMA, capture=dict(a["identity"], **{k:a["provenance"][k] for k in HASHES}),
                   plots=[dict(id=city_tile["id"],safe=True,occupied=False,site_allowed=True,
                               sight=[city_tile["id"]]),
                          dict(id=warrior_plot["id"],safe=True,occupied=False,site_allowed=False,
                               sight=[warrior_plot["id"]])], edges=[], layout=maps[0][0],
                   minimum_city_distance=1,
                   settlers=[dict(id=initial["id"],max_moves=unit["BaseMoves"])],
                   warriors=[dict(id=warrior["id"],max_moves=warrior_rule["BaseMoves"])])
    world = _build(a,sidecar)
    require(len(world.visible) == 31, "unexpected opening sight")
    obs, _, _ = world.observations(str(initial["id"]), {city_tile["terrain"]:0})
    legal = [k for k, enabled in zip(obs["action_ids"],obs["legal_action_mask"]) if enabled]
    require(set(legal) == {"WAIT","FOUND"}, "scope allowed unknown actions")
    event = world.act(str(initial["id"]),"FOUND")
    require(event["xy"] == center and event["turn"] == found["turn"]
            and event["settler_consumed"] and not world.units and len(world.cities) == 1,
            "opening action disagrees with witness")
    def factory(action, *, capital):
        require(capital and action["xy"] == center and action["turn"] == 1,
                "first-capital diagnostic cannot invent a second city")
        # The native screenshot gives treasury 5; the T1 capture marks center
        # river. This one-tick fixture uses freshwater base housing 5 and
        # growth threshold 7 (1 net food, 7 turns in the default T1 snapshot).
        # These are scoped inputs, not a general housing or growth formula.
        require(city_tile["river"] is True and snap["growth_turns"] == 7,
                "missing scoped capital growth inputs")
        center_rates = cleared._asdict()
        center_rates["food"] = max(2,center_rates["food"])
        center_rates["production"] = max(1,center_rates["production"])
        return seed_city(catalog=catalog, city_id=action["city_id"], center=center,
                         center_yields=center_rates, owned_plots=owned, housing=5,
                         growth_thresholds=(growth_quotes or {"1":7,"2":12,"3":16,"4":22}
                                            if production_pilot or compact_end_turn > 3 else {"1":7}),
                         turn=1, capital=True, source="captured",
                         map_id="956426546/956426545", parent_sha256=parent,
                         initial_project=None, initial_project_cost=None)
    first = run_campaign(_build(a,sidecar), catalog, city_factory=factory,
                         queue_policy=lambda *_: {},
                         terrain_scores={city_tile["terrain"]:0}, settler_max_moves=unit["BaseMoves"],
                         initial_treasury=5, end_turn=2,
                         movement_policy=lambda obs, *_: "FOUND")
    frame, = first["timeline"]
    opening_tick, = frame["economic"]["city_events"].values()
    require(opening_tick["yield_per_tick"]["food"] == native["food"]
            and opening_tick["yield_per_tick"]["production"] == native["production"]
            and opening_tick["project_production_applied"] == 0,
            "strict original-map one-tick pipeline no longer matches scoped T1 rates")
    # Follow the witnessed empty T1 queue; at the beginning of T2 the
    # controller, not the archive, picks from the actual simulator menu.
    decisions = []
    def choose_supported_production(turn, city_view, _tech, _civics):
        if turn == 1:
            require(all(c["project"] is None for c in city_view), "expected empty T1 queue")
            return {}
        require(2 <= turn < compact_end_turn and len(city_view) == 1, "outside compact production trial")
        cap, = city_view
        options = cap["production_options"]
        pick = min(options, key=lambda q: (q[0] != "UNIT_SETTLER", q[1], q[0]))[0] if options else None
        decisions.append(dict(turn=turn, menu=dict(options), selected=pick))
        return {} if pick is None else {cap["id"]: pick}

    def compact_movement(obs, edges, scores):
        if obs["turn"] == 1:
            return choose_site_action(obs, edges, scores)
        require(not edges and not scores, "compact lane cannot assert expansion routes")
        return "WAIT"

    compact = run_campaign(_build(a,sidecar), catalog, city_factory=factory,
                           queue_policy=choose_supported_production,
                           terrain_scores={city_tile["terrain"]:0}, settler_max_moves=unit["BaseMoves"],
                           initial_treasury=5, end_turn=compact_end_turn, use_production_menu=True,
                           movement_policy=compact_movement)
    decision = decisions[0]
    t2 = compact["timeline"][1]
    require(tuple(t2["orders"].values()) == (decision["selected"],) and t2["city_count"] == 1,
            "controller did not apply its T2 project")
    t2_tick, = t2["economic"]["city_events"].values()
    compact_found, = compact["timeline"][0]["actions"]
    require(compact_found == event, "restricted settler controller did not reproduce the founding")
    def pin_archive_worker(turn, population, options):
        require(turn == 1 and population == 1 and workers[0] in dict(options),
                "archive-worker diagnostic outside its verified frame")
        return workers
    pinned = run_campaign(_build(a,sidecar), catalog, city_factory=factory,
                          queue_policy=lambda *_: {}, terrain_scores={city_tile["terrain"]:0},
                          settler_max_moves=unit["BaseMoves"], initial_treasury=5,
                          end_turn=2, worker_policy=pin_archive_worker,
                          movement_policy=compact_movement)
    pinned_economic = pinned["timeline"][0]["economic"]
    pinned_tick, = pinned_economic["city_events"].values()
    default_science = sum(owned[tuple(map(int, q.split("_")))].science for q in opening_tick["worked"])
    pinned_science = sum(owned[tuple(map(int, q.split("_")))].science for q in workers)
    continuation = None
    if compact_end_turn > 3:
        nqueues = {r["turn"]:r["queues"].split(":")[-1] for r in candidates
                   if r["stage"] == "production" and r.get("run_id") == found["run_id"]
                   and r["turn"] < compact_end_turn}
        effective_project = "NONE"
        first_queue_difference = None
        completions = []
        births = []
        for t in compact["timeline"]:
            cap, = t["economic"]["city_events"].values()
            orders = tuple(t["orders"].values())
            if orders:
                effective_project, = orders
            nt = nqueues.get(t["from_turn"])
            if nt is not None and first_queue_difference is None and effective_project != nt:
                first_queue_difference = dict(turn=t["from_turn"], offline=effective_project, native=nt)
            if cap["project_completed_turn"] == t["turn"]:
                completions.append(dict(turn=t["turn"], project=effective_project))
            births.extend((dict(q, xy=list(center)) for q in t["economic"]["birth_requests"]))
        continuation = dict(orders=[d for d in decisions if d["selected"] is not None],
                            completions=completions,births=births,
                            first_queue_difference=first_queue_difference,
                            limits=["holding produced settlers; routes masked",
                                    "growth thresholds for population 2+ are diagnostic inputs",
                                    "queue switches are not offered by the current menu"])
    pilot = None
    if production_pilot:
        monument, = [r for r in catalog["tables"]["Buildings"] if r["BuildingType"]=="BUILDING_MONUMENT"]
        speed, = [r for r in catalog["tables"]["GameSpeeds"] if r["GameSpeedType"]=="GAMESPEED_ONLINE"]
        quote,left = divmod(monument["Cost"]*speed["CostMultiplier"],100)
        require(quote > 0 and left == 0, "unsupported monument quote rounding")
        granary_quote = None
        if continue_child_production:
            granary, = [r for r in catalog["tables"]["Buildings"] if r["BuildingType"]=="BUILDING_GRANARY"]
            require(granary["PrereqTech"] == "TECH_POTTERY" and granary["Cost"] > 0,
                    "unsupported granary catalog")
            # Use the exact base x speed estimate, not an unverified native rounding.
            granary_quote = granary["Cost"]*speed["CostMultiplier"]/100
        settler_orders = 0
        def production_policy(turn, cities, technologies, _civics):
            nonlocal settler_orders
            cap = cities[0]
            child_orders = {c["id"]:("BUILDING_MONUMENT",quote) for c in cities[1:]
                            if c["idle"] and "BUILDING_MONUMENT" not in c["buildings"]}
            if granary_quote is not None and "TECH_POTTERY" in technologies:
                child_orders.update({c["id"]:("BUILDING_GRANARY",granary_quote) for c in cities[1:]
                                     if c["idle"] and "BUILDING_MONUMENT" in c["buildings"]
                                     and "BUILDING_GRANARY" not in c["buildings"]})
            def capital_development():
                if (develop_capital and cap["idle"] and "BUILDING_MONUMENT" in cap["buildings"]
                        and "BUILDING_GRANARY" not in cap["buildings"] and "TECH_POTTERY" in technologies):
                    return {**child_orders, cap["id"]:("BUILDING_GRANARY",granary_quote)}
                return child_orders
            if turn == 1 or settler_orders >= max_settler_orders:
                return capital_development()
            # Historical native strategy explicitly uses VALUE_EXCLUSIVE when
            # first able to train a settler, even if Monument is still active.
            if queue_switch and cap["project"] == "BUILDING_MONUMENT" and cap["population"] >= 2:
                settler_orders += 1
                return {**child_orders, cap["id"]:("UNIT_SETTLER",None)}
            if not cap["idle"]:
                return child_orders
            if "BUILDING_MONUMENT" not in cap["buildings"]:
                return {**child_orders, cap["id"]:("BUILDING_MONUMENT",quote)}
            if cap["population"] >= 2:
                settler_orders += 1
                return {**child_orders, cap["id"]:("UNIT_SETTLER",None)}
            return capital_development()
        def choose_from_menu(turn,cities,technologies,civics):
            orders = production_policy(turn,cities,technologies,civics)
            # Record only project IDs; the campaign checks legality and quotes.
            return {city: project for city,(project,_) in orders.items()}
        def shadow_basic_menu_policy(turn, cities, _techs, _civics):
            nonlocal settler_orders
            if turn == 1:  # observed empty opening queue boundary
                return {}
            selected = {}
            for c in cities:
                options = tuple((project, quote) for project, quote in c["production_options"]
                                if project != "UNIT_SETTLER" or
                                (settler_orders == 0 and c["id"] == cities[0]["id"]))
                if options:
                    pick, _ = min(options, key=lambda q:(q[0] != "UNIT_SETTLER", q[1], q[0]))
                    selected[c["id"]] = pick
                    settler_orders += (pick == "UNIT_SETTLER")
            return selected

        def first_worker_food(_turn, pop, options):
            if not options:
                return None
            best = min(options,key=lambda v:(-v[1].food,-v[1].production,-v[1].gold,v[0]))[0]
            if pop == 1:
                return [best]
            if keep_first_lock:
                others = sorted((v for v in options if v[0] != best),
                                key=lambda v:(-sim.tile_value(v[1]), v[0]))
                return [best, *(v[0] for v in others[:pop-1])]
            return None
        # The pre-founding witness grants no traversable edges and only the
        # occupied center. This stops unsupported expansion without teaching
        # the route from the native expansion result. Keep after-birth WAITs.
        def limited_move(obs, *_):
            return "FOUND" if obs["turn"] == 1 else "WAIT"
        world = _build(a,sidecar)
        scout = None
        bare_hills = set()
        pilot_factory, pilot_movement = factory, limited_move
        water_diagnostics = []
        terrain_scores = {city_tile["terrain"]:0}
        if scout_shadow:
            from headless_fr2_scout_shadow import approximate_world, scout_frontier_policy
            sight_filter = None
            if opening_quote_receipt is not None:
                from headless_fr2_opening_witness import deferred_opening_scout_step
                sight_filter = deferred_opening_scout_step(a,opening_quote_receipt)
            world = approximate_world(a,sidecar,catalog,center,river_edges=river_edges,
                                      scout_move_filter=sight_filter)
            terrain_scores = {r["TerrainType"]:0 for r in catalog["tables"]["Terrains"]}
            by_xy = {tuple(t["xy"]):t for t in a["map"]["tiles"]}
            scout = scout_frontier_policy()
            if builder_pilot:
                bare_hills = {xy for xy,t in by_xy.items() if t['terrain'].endswith('_HILLS')
                              and t['feature']==t['resource']=='-' and not t['impassable']}
            def pilot_movement(obs,edges,scores):
                if obs["turn"] == 1 and not shadow_menu_controller:
                    return "FOUND"
                if score_visible_yields and obs["turn"] > 1:
                    from headless_visible_site_yields import score_sites
                    public = {tuple(t["xy"]):by_xy[tuple(t["xy"])] for t in obs["visible_tiles"]}
                    worked = {xy:yields.visible_yields(t["terrain"],
                              None if t["feature"]=="-" else t["feature"],disclosed_resource=None)
                              for xy,t in public.items() if not t["impassable"]}
                    bases = {xy:yields.static_yields(public[xy]["terrain"]) for xy in scores}
                    scores = score_sites(obs["coordinate_layout"],scores,obs["visible_tiles"],bases,worked)
                return choose_site_action(obs,edges,scores)
            def pilot_factory(action, *, capital):
                if capital:
                    if city_water is not None:
                        source, amount = city_water.starting_housing(action["xy"])
                        require(amount == 5, "pinned capital water context diverged")
                        water_diagnostics.append(dict(xy=action["xy"],source=source,base_housing=amount))
                    return factory(action,capital=True)
                loc = action["xy"]
                tile = by_xy[loc]
                center_rates = yields.static_yields(tile["terrain"])._asdict()
                center_rates["food"] = max(2,center_rates["food"])
                center_rates["production"] = max(1,center_rates["production"])
                plots = {}
                for d in range(6):
                    xy = adjacent(loc,"odd-r",d)
                    t = by_xy.get(xy)
                    if (t is None or xy not in world.visible or t["impassable"] or t["owner"]!=-1
                            or xy in owned or xy == center):
                        continue
                    feature = None if t["feature"]=="-" else t["feature"]
                    plots[xy] = yields.visible_yields(t["terrain"],feature,disclosed_resource=None)
                housing = 2
                if city_water is not None:
                    source,housing = city_water.starting_housing(loc)
                    water_diagnostics.append(dict(xy=loc,source=source,base_housing=housing))
                city,inputs = seed_city(catalog=catalog, city_id=action["city_id"], center=loc,
                    center_yields=center_rates, owned_plots=plots, housing=housing,
                    growth_thresholds=growth_quotes or {"1":7,"2":12,"3":16,"4":22}, turn=action["turn"],
                    capital=False, source="captured",map_id="956426546/956426545",
                    parent_sha256=parent,initial_project=None,initial_project_cost=None)
                if builder_pilot:
                    from dataclasses import replace
                    eligible = {plot_id(xy) for xy in plots if xy in bare_hills}
                    city = replace(city,state=replace(city.state,tiles=tuple(
                        replace(t,improvement=sim.Yield(0,1000,0)) if t.id in eligible else t
                        for t in city.state.tiles)))
                return city,inputs
        def builder_action(_turn,uid,_xy,_charges,moves,can_mine,purchases):
            if purchases:
                return purchases[0]
            if can_mine:
                return "MINE"
            return min(moves) if moves else None
        def choose_card(_turn, options, _prior):
            from headless_multicity_rules import COLONIZATION, URBAN_PLANNING
            if COLONIZATION in options:
                return (COLONIZATION,)
            return (URBAN_PLANNING,) if URBAN_PLANNING in options else ()
        def research_choice(_turn,track,options,_completed):
            from headless_offline_progression import ORDERS
            priority = (("TECH_ASTROLOGY",) if track=="technology" else ()) + ORDERS[track]
            rank = {v:i for i,v in enumerate(priority)}
            return min(options,key=lambda pair:(rank.get(pair[0],len(rank)),pair[1],pair[0]))[0]
        pilot = run_campaign(world, catalog, city_factory=pilot_factory,
                             queue_policy=(shadow_basic_menu_policy if shadow_menu_controller else
                                           choose_from_menu if use_production_menu else production_policy),
                             use_production_menu=use_production_menu,
                             worker_policy=None if shadow_menu_controller else first_worker_food,
                             terrain_scores=terrain_scores,
                             settler_max_moves=unit["BaseMoves"],initial_treasury=5,
                             end_turn=shadow_end_turn if scout_shadow else 21,
                             movement_policy=pilot_movement,
                             scout_policy=scout,allow_queue_switch=queue_switch,
                             builder_policy=builder_action if builder_pilot else None,
                             verified_bare_hills=bare_hills,
                             observed_first_builder_cost=100 if builder_pilot else None,
                             adjacent_mines_only=builder_pilot,
                             economic_policy=choose_card if urban_planning_pilot else None,
                             research_policy=research_choice if astrology_first else None)
        pilot["scope"] = "FR2 real T1 start; unmodified capital-production hypothesis only; routes masked"
        pilot["limits"] = ["population 2+ thresholds are pilot inputs",
                           "no dynamic city territory, omitted tile and policy effects",
                           "no movement edges or second city verified"]
        if scout_shadow:
            pilot["scope"] = "FR2 real map, approximate independent Warrior exploration and expansion"
            pilot["limits"] = ["approximate visibility and safe land; intrinsic AP only; river crossings, external units and roads unmodeled",
                               "scoped city yields, growth and housing; not native parity or a score"]

    if pilot is not None and growth_quotes is not None:
        pilot["limits"].append("growth quote candidate matched to native pop 1, 2, 3, 6; other populations unverified")
    if pilot is not None and city_water is not None:
        pilot["starting_housing"] = water_diagnostics
        pilot["limits"].append("lake and coast classifications use unverified water component size")
    if pilot is not None and river_edges is not None:
        pilot["limits"].append("pinned save river geometry: omit crossings entirely pending verified AP")
    if pilot is not None and continue_child_production:
        pilot["limits"].append("Granary uses exact base x speed estimate; native cost rounding unverified")
    return dict(scope="T1 first capital, static catalog; captured city candidate list",
                turn=1, parent_sha256=parent, city=list(center), center_plus_palace=base,
                worked_list_sample_size=len(tiles), individual_food_production_mismatches=differences,
                native=native, same_worked_plot=replay, offline_default=default,
                citizen_lock_evidence=lock_evidence,
                shadow_secondary_tie_break=shadow, shadow_matches_assignment=(shadow["worked"] == native["worked"]),
                local_adjacent_checks=6, local_hex_layout=maps[0][0],
                native_to_offline_local_direction_offset=maps[0][1],
                layout_scope="one even-row interior origin; not proof of wrap/edge legality",
                same_worked_reproduces=(replay == native and not differences),
                default_matches_assignment=(default["worked"] == native["worked"]),
                offline_found=event, verified_pre_found_visible=31,
                native_queue_t1=None,native_queue_t2="BUILDING_MONUMENT",
                one_tick=dict(offline_result_turn=first["turn"], city_count=first["final_city_count"],
                              gross=opening_tick["yield_per_tick"], worked=opening_tick["worked"],
                              secondary=frame["economic"]["gross_secondary_used"],
                              food_stock=opening_tick["food_stock"],
                              production_applied=opening_tick["project_production_applied"],
                              native_t2_verified=False),
                compact_controller=dict(
                    scope="one supported founding site and empty T1 queue; later orders chosen from the supported offline menu",
                    founding=compact_found, continuation=continuation,
                    decision=decision, observed_native_t2_queue=production[1]["queues"].split(":")[-1],
                    city_count=t2["city_count"], simulated_until=compact["turn"],
                    production_applied=t2_tick["project_production_applied"],
                    first_allocation_matches=opening_tick["worked"] == workers,
                    default_worker=opening_tick["worked"], archive_worker=workers,
                    candidate_coordinates=plot_ids,
                    default_gross=opening_tick["yield_per_tick"],
                    worker_tile_science_catalog=dict(default=default_science, pinned=pinned_science),
                    simulated_science_per_turn=dict(
                        default=frame["economic"]["gross_secondary_used"]["science"],
                        pinned_worker_diagnostic=pinned_economic["gross_secondary_used"]["science"]),
                    pinned_worker_gross=pinned_tick["yield_per_tick"],
                    native_total_science_verified=False, post_t1_unit_sight_verified=False),
                production_pilot=pilot, full_v21=None, free_rollout=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="optional installed rules DB instead of catalog")
    parser.add_argument("--capture", default="runs/fr2-native-t1-map-20261210-01.json")
    parser.add_argument("--archive", default="runs/fr2-native-t60-pair-20261210-03.jsonl",type=Path)
    parser.add_argument("--catalog", default="runs/headless-native-rules-with-movement.json",type=Path)
    parser.add_argument("--maps",default="runs/multimap-t60/maps.json")
    parser.add_argument("--compact-end-turn", type=int, default=3)
    parser.add_argument("--production-pilot", action="store_true")
    parser.add_argument("--queue-switch", action="store_true")
    parser.add_argument("--keep-first-lock", action="store_true")
    parser.add_argument("--scout-shadow", action="store_true")
    parser.add_argument("--score-visible-yields", action="store_true")
    parser.add_argument("--shadow-menu-controller", action="store_true")
    parser.add_argument("--opening-quote-receipt",type=Path)
    parser.add_argument("--shadow-end-turn", type=int, choices=(21,60), default=21)
    parser.add_argument("--continue-child-production", action="store_true",
                        help="pilot: queue a catalog-estimated Granary after Monument and Pottery")
    parser.add_argument("--conservative-river-save", type=Path,
                        help="pilot: avoid all known river crossings using the exact pinned save")
    parser.add_argument("--max-settler-orders", type=int, choices=(1,2,3), default=1)
    parser.add_argument("--develop-capital", action="store_true")
    parser.add_argument("--use-production-menu", action="store_true")
    parser.add_argument("--terrain-housing",action="store_true")
    parser.add_argument("--catalog-growth-quotes",action="store_true")
    parser.add_argument("--builder-pilot",action="store_true")
    parser.add_argument("--urban-planning-pilot",action="store_true")
    parser.add_argument("--astrology-first",action="store_true")
    args = parser.parse_args()
    if args.terrain_housing and not (args.production_pilot and args.scout_shadow):
        parser.error("terrain housing requires the pinned real-map shadow")
    if args.conservative_river_save and not (args.production_pilot and args.scout_shadow):
        parser.error("--conservative-river-save requires the production pilot and scout shadow")
    if args.continue_child_production and not (args.production_pilot and args.scout_shadow):
        parser.error("--continue-child-production requires the production pilot and scout shadow")
    a = load_native_t1(args.capture,slot=SLOT,pinned_maps_path=args.maps,rules_catalog_path=args.catalog)
    rows = [json.loads(line) for line in args.archive.read_text(encoding="utf-8-sig").splitlines()]
    catalog=json.loads(args.catalog.read_text(encoding="utf-8-sig"))
    if args.db is None and (args.conservative_river_save or args.catalog_growth_quotes):
        parser.error("these supplemental diagnostics require --db")
    river_edges = None
    if args.conservative_river_save:
        from offline_civ6_terrain import export
        river_edges = export(args.conservative_river_save,args.db,
                             a["provenance"]["parent_sha256"],include_rivers=True,
                             wrap_x=True)["river_edges"]
    city_water = None
    if args.terrain_housing:
        from headless_city_water import CityWater, catalog_settings
        city_water = CityWater(a["map"],catalog_settings(catalog),wrap_x=True)
    growth_quotes = None
    if args.catalog_growth_quotes:
        from headless_city_growth_quote import read_growth_quotes
        growth_quotes = read_growth_quotes(args.db)
    print(json.dumps(reconstruct(a,rows,catalog,(StaticYields.from_db(args.db) if args.db else StaticYields.from_catalog(catalog)),
                                 compact_end_turn=args.compact_end_turn,
                                 shadow_menu_controller=args.shadow_menu_controller,
                                 opening_quote_receipt=(args.opening_quote_receipt.read_bytes()
                                                        if args.opening_quote_receipt else None),
                                 production_pilot=args.production_pilot,
                                 queue_switch=args.queue_switch,
                                 keep_first_lock=args.keep_first_lock,
                                 scout_shadow=args.scout_shadow,
                                 shadow_end_turn=args.shadow_end_turn,
                                 score_visible_yields=args.score_visible_yields,
                                 continue_child_production=args.continue_child_production,
                                 river_edges=river_edges, max_settler_orders=args.max_settler_orders,develop_capital=args.develop_capital,
                                 use_production_menu=args.use_production_menu,city_water=city_water,growth_quotes=growth_quotes,builder_pilot=args.builder_pilot,urban_planning_pilot=args.urban_planning_pilot,astrology_first=args.astrology_first),indent=2))


if __name__ == "__main__":
    main()
