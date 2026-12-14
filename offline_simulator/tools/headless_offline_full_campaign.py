"""Drive the offline world and empire on one turn clock.

Inputs are prepared externally; no hidden native defaults or game process.
The policies only get observations, and all founding goes through the world.
"""
from headless_builder_bridge import apply_mine, apply_witnessed_harvest, buy_first_builder
from headless_campaign_city_seed import plot_id
from headless_land_purchase import buy_from_menu
from headless_campaign_economy import CampaignEconomy, GRANARY, MONUMENT, SETTLER, SHRINE
from headless_multicity_bridge import Empire, validate_new_city_state
from headless_offline_settler_policy import choose_site_action
import headless_opening as sim


_SWITCH_PROJECTS = (MONUMENT, GRANARY, SETTLER)


def production_menus(economy):
    """Supported legal projects only; costs are simulator catalog quotes."""
    empire = economy.empire
    speed = empire.cities[0].state.game_speed
    tables = economy.catalog["tables"]
    rate, = [r["CostMultiplier"] for r in tables["GameSpeeds"] if r["GameSpeedType"] == speed]
    building_cost = {r["BuildingType"]:r["Cost"]*rate/100 for r in tables["Buildings"]
                     if r["BuildingType"] in (MONUMENT, GRANARY)}
    reserved_settlers = {c.id for c in empire.cities
                         if c.state.project == SETTLER and c.state.completed_turn is None}
    reserved_settlers.update(city for city, project in economy.shelved_production if project == SETTLER)
    menus = {}
    for city in empire.cities:
        state = city.state
        options = menus[city.id] = {}
        busy = state.project is not None and state.completed_turn is None
        if busy and (not economy.allow_queue_switch or state.project not in _SWITCH_PROJECTS):
            continue
        buildings = economy.city_inputs[city.id].buildings
        for project in (MONUMENT, GRANARY):
            if (project not in buildings
                    and (project != GRANARY or "TECH_POTTERY" in economy.progression.technologies)):
                options[project] = building_cost[project]
        if (state.population >= 2 and not (reserved_settlers - {city.id})
                and economy.completed_settlers is not None):
            options[SETTLER] = economy.settler_production_quote()
        shrine_quote = economy.shrine_quote(city.id)
        if not busy and shrine_quote is not None:
            options[SHRINE] = shrine_quote
        if busy:
            options.pop(state.project, None)
        carry = economy.next_turn_carry.get(city.id, 0)
        for project, cost in tuple(options.items()):
            if carry + economy.shelved_production.get((city.id, project), 0) >= sim.amount(cost, "menu cost"):
                del options[project]
    return menus


def validate_settler_queues(city_view, picks, *, reserved=()):
    """Keep automatic quotes within the verified serial-settler scope."""
    active_or_paused = set(reserved)
    active_or_paused.update(city["id"] for city in city_view
                            if picks.get(city["id"], None if city["idle"] else city["project"]) == SETTLER)
    if len(active_or_paused) > 1:
        raise ValueError("parallel settler re-quote timing remains unverified")


def run_campaign(world, catalog, *, city_factory, queue_policy, terrain_scores,
                 disclosed_resources=(), settler_max_moves, initial_treasury,
                 movement_policy=choose_site_action, worker_policy=None,
                 allow_queue_switch=False, scout_policy=None, end_turn=60,
                 use_production_menu=False, builder_policy=None, verified_bare_hills=(), observed_first_builder_cost=None, adjacent_mines_only=False,economic_policy=None,research_policy=None, holy_site_provider=None, holy_site_policy=None,holy_site_profile=None, witnessed_harvest=None, plot_quote_provider=None, plot_purchase_policy=None):
    if (plot_quote_provider is None) != (plot_purchase_policy is None):
        raise ValueError("plot purchase needs separate quote provider and policy")
    if (holy_site_provider is None) != (holy_site_policy is None):
        raise ValueError("Holy Site needs separate rules provider and policy")
    if world.turn != 1 or world.cities or not world.units or type(end_turn) is not int or end_turn < 2:
        raise ValueError("strictly require a pre-founding T1 world and later endpoint")
    if type(settler_max_moves) is not int or settler_max_moves < 1:
        raise ValueError("explicit movement cap required for produced settlers")
    treasury = sim.amount(initial_treasury, "initial treasury")
    truth = None
    timeline = []
    produced_ids = set()
    for turn in range(1, end_turn):
        if world.turn != turn or (truth is not None and truth.progression.state.turn != turn):
            raise RuntimeError("economy and world clocks diverged")
        actions = []
        settlers_before = [dict(id=u.id, xy=list(u.xy), moves=u.moves_remaining,
                                origin="production" if u.id in produced_ids else "initial")
                           for u in world.units.values()]
        orders = {}
        if scout_policy is not None:
            for uid in sorted(world.scouts, key=str):
                for _ in range(world.scouts[uid].max_moves):
                    if world.scouts[uid].moves_remaining == 0:
                        break
                    obs, edges, scores = world.observations(
                        uid, terrain_scores, disclosed_resources, last_turn=end_turn, scout=True)
                    action = scout_policy(obs, edges, scores)
                    if action not in obs["action_ids"] or not obs["legal_action_mask"][obs["action_ids"].index(action)]:
                        raise ValueError("scout policy selected a masked or unknown action")
                    actions.append(world.act(uid, action, last_turn=end_turn, scout=True))
                    if action == "WAIT":
                        break
        for uid in sorted(world.units, key=str):
            max_decisions = world.units[uid].max_moves + 1
            for _ in range(max_decisions):
                if world.units[uid].moves_remaining == 0:
                    break
                obs, edges, scores = world.observations(
                    uid, terrain_scores, disclosed_resources, last_turn=end_turn)
                action = movement_policy(obs, edges, scores)
                if action not in obs["action_ids"] or not obs["legal_action_mask"][obs["action_ids"].index(action)]:
                    raise ValueError("policy selected a masked or unknown action")
                event = world.act(uid, action, last_turn=end_turn)
                actions.append(event)
                if action == "FOUND":
                    city, inputs = city_factory(event, capital=truth is None)
                    if city.id != event["city_id"] or city.state.turn != turn:
                        raise ValueError("factory returned wrong city or turn")
                    if city.center != plot_id(event["xy"]):
                        raise ValueError("factory ledger center disagrees with the settled plot")
                    if truth is None:
                        validate_new_city_state(city.state)
                        truth = CampaignEconomy(Empire((city,), treasury), catalog,
                                                {city.id: inputs},initial_completed_settlers=0,
                                                allow_queue_switch=allow_queue_switch,economic_policy=economic_policy,research_policy=research_policy,
                                                track_faith=holy_site_provider is not None,holy_site_profile=holy_site_profile)
                    else:
                        truth.add_founded(event,{event["xy"]:(city.center, city.state)},inputs)
                    break
                if action == "WAIT":
                    break
            else:
                raise RuntimeError("unit did not consume movement or yield within action budget")
        # Before founding there are no city ticks and no output score to invent.
        economic = None
        if truth is not None:
            if plot_quote_provider is not None:
                bought = buy_from_menu(world,truth,plot_quote_provider,plot_purchase_policy)
                if bought is not None:
                    actions.append(bought)
            if builder_policy is not None:
                price=observed_first_builder_cost
                mine_sites={(int(t.id.split("_")[0]),int(t.id.split("_")[1])) for c in truth.empire.cities
                    for t in c.state.tiles if t.owned and t.visible and t.safe and not t.improved
                    and t.improvement==sim.Yield(0,1000,0)}
                mine_sites &= set(verified_bare_hills) & world.visible
                purchasable = tuple(cid for cid,xy in world.cities.items()
                    if price == 100 and not getattr(truth,"first_builder_purchased",False)
                    and truth.empire.treasury >= price*1000 and not world.builders
                    and all(u.xy != xy for u in world.units.values())
                    and (not adjacent_mines_only or (
                        "TECH_MINING" in truth.progression.technologies and
                        any(d in mine_sites and cost <= 2 for d,cost in world.outgoing_edges(xy).items()))))
                for uid in tuple(world.builders):
                    # Re-observe after every move; spend the builder's actual
                    # remaining AP rather than imposing a one-action turn.
                    for _ in range(world.builders[uid][0].moves_remaining):
                        u,charges = world.builders[uid]
                        if u.moves_remaining == 0:
                            break
                        visible_steps=world.builder_steps(uid)
                        if adjacent_mines_only:
                            visible_steps={d:n for d,n in visible_steps.items() if d in mine_sites}
                        can_mine=(u.xy in mine_sites and "TECH_MINING" in truth.progression.technologies)
                        action = builder_policy(turn, uid, u.xy, charges, tuple(visible_steps), can_mine, ())
                        if action is None:
                            break
                        if action == "MINE" and can_mine:
                            actions.append(dict(apply_mine(world,truth,uid,u.xy,
                              verified_bare_hills=verified_bare_hills),action="mine"))
                            mine_sites.discard(u.xy)
                            break
                        if action not in visible_steps:
                            raise ValueError("policy selected a masked builder action")
                        world.move_builder(uid,action)
                        actions.append(dict(action="builder_move",unit_id=uid,turn=turn,
                                            source=u.xy,target=action,moves_before=u.moves_remaining,
                                            moves_after=world.builders[uid][0].moves_remaining))
                city = builder_policy(turn, None, None, 0, (), False, purchasable) if purchasable else None
                if city is not None:
                    if city not in purchasable:
                        raise ValueError("policy selected masked builder purchase")
                    actions.append(buy_first_builder(world,truth,city,observed_cost=price))
            if witnessed_harvest is not None:
                # Optional trusted replay, after movement and before city settlement.
                # Never pass map truth or fixture credits to a policy.
                order = witnessed_harvest(world, truth)
                if order is not None:
                    actions.append(apply_witnessed_harvest(world, truth, **order))
            city_view = tuple(dict(id=c.id, population=c.state.population,
                                  project=c.state.project,
                                  idle=c.state.project is None or c.state.completed_turn is not None,
                                  buildings=tuple(sorted(truth.city_inputs[c.id].buildings)))
                              for c in truth.empire.cities)
            if use_production_menu:
                menus = production_menus(truth)
                city_view = tuple(dict(c, production_options=tuple(menus[c["id"]].items()),
                                       production_mode=("start" if c["idle"] else "replace_current"))
                                  for c in city_view)
                # This optional policy interface returns {city: project}, not
                # arbitrary costs. An omitted city retains its current order.
                picks = queue_policy(turn, city_view, truth.progression.technologies,
                                     truth.progression.civics)
                if any(city not in menus or project not in menus[city] for city, project in picks.items()):
                    raise ValueError("policy selected an unavailable production project")
                reserved = {city for city, project in truth.shelved_production if project == SETTLER}
                reserved.update(c["id"] for c in city_view if not c["idle"] and c["project"] == SETTLER)
                validate_settler_queues(city_view, picks, reserved=reserved)
                choices = {city: (project, None if project == SETTLER else menus[city][project])
                           for city, project in picks.items()}
            else:
                choices = queue_policy(turn, city_view, truth.progression.technologies,
                                       truth.progression.civics)
            holy_orders = {}
            if holy_site_provider is not None and "TECH_ASTROLOGY" in truth.progression.technologies:
                # Provider is trusted environment code. Only the returned
                # legal options are passed to the policy, never hidden state.
                offers=holy_site_provider(world,truth)
                for c in city_view:
                    ident=c["id"]
                    if c["idle"] and ident not in choices and ident not in truth.holy_sites and offers.get(ident):
                        options=offers[ident]
                        selected=holy_site_policy(turn,ident,tuple(sorted(options.items())))
                        if selected is not None:
                            if selected not in options:
                                raise ValueError("policy selected a masked Holy Site")
                            holy_orders[ident]=(selected,*options[selected])
            worked = None
            if worker_policy is not None:
                # The policy sees only this city's legal, visible, owned choices,
                # not hidden map truth, future telemetry, or other-city tiles.
                worked = {}
                for city in truth.empire.cities:
                    state = city.state
                    options = tuple((t.id, t.current_yield) for t in state.tiles
                                    if t.owned and t.visible and t.safe
                                    and (city.id not in holy_orders or t.id != holy_orders[city.id][0]))
                    answer = worker_policy(turn, state.population, options)
                    if answer is not None:
                        worked[city.id] = answer
            refresh_adjacency = getattr(holy_site_provider, "refresh_adjacency", None)
            current_adjacency = refresh_adjacency(world, truth) if refresh_adjacency is not None else None
            work_ethic = getattr(holy_site_provider, "work_ethic_cities", None)
            scripture_slots = getattr(holy_site_provider, "scripture_active", None)
            era_faith = getattr(holy_site_provider, "era_faith_context", None)
            economic = truth.tick(choices, worked_overrides=worked,holy_site_orders=holy_orders,
                                  era_faith_context=era_faith(world, truth) if era_faith else None,
                                  scripture_active=scripture_slots(world, truth) if scripture_slots else None,
                                  work_ethic_cities=work_ethic(world, truth) if work_ethic else (),
                                  holy_site_adjacency_updates=current_adjacency,
                                  check_settler_birth=lambda city: world.check_settler_spawn(world.cities[city]))
            orders = {ident: order[0] for ident, order in choices.items()}
            orders.update(dict.fromkeys(holy_orders,"DISTRICT_HOLY_SITE"))
        world.next_turn()
        if economic:
            for i, req in enumerate(economic["birth_requests"]):
                if req["turn"] != world.turn:
                    raise RuntimeError("birth does not match advancing world")
                uid = f"produced-{req['turn']}-{i}"
                world.spawn(uid, world.cities[req["city_id"]], settler_max_moves)
                produced_ids.add(uid)
        timeline.append(dict(from_turn=turn, turn=world.turn, actions=actions,
                             economic=economic, city_count=len(world.cities),
                             settlers_before=settlers_before, orders=orders))
    if truth is None:
        raise RuntimeError("policy never founded a city")
    return dict(turn=world.turn, timeline=timeline, final_city_count=len(world.cities),
                scope="unvalidated offline opening; not native parity",
                full_v21=None, training_ready=False)
