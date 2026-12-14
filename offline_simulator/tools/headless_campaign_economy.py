"""Turn-level bridge for a caller-controlled multi-city offline world.

The caller owns map movement, placement, and city inputs. Queue completion
creates a birth request, not a placed unit, and never consumes a city site.
No full score is emitted by this partial economy integration.
"""
from dataclasses import dataclass, replace

from headless_multicity_bridge import Empire
from headless_multicity_rules import CityRates, GOD_KING, building_housing, building_yields, YIELDS
from headless_offline_progression import Progression
from headless_native_effects import _one
from headless_scripture import SCRIPTURE, faith_multiplier
import headless_opening as sim

PALACE = "BUILDING_PALACE"
SETTLER = "UNIT_SETTLER"
MONUMENT = "BUILDING_MONUMENT"
GRANARY = "BUILDING_GRANARY"
HOLY_SITE = "DISTRICT_HOLY_SITE"
SHRINE = "BUILDING_SHRINE"


@dataclass(frozen=True)
class CityInputs:
    housing: int
    # Science/culture/faith not represented by headless_opening's 3-field tiles.
    other_yields: tuple[int, int, int]
    buildings: frozenset[str] = frozenset()
    plot_other_yields: tuple[tuple[str, tuple[int, int, int]], ...] = ()


def _valid(city, data):
    return (isinstance(data, CityInputs) and type(data.housing) is int and data.housing >= 0
            and len(data.other_yields) == 3 and all(type(n) is int and n >= 0 for n in data.other_yields)
            and data.buildings <= {PALACE, MONUMENT, GRANARY}
            and city.state.project != SHRINE
            and len(dict(data.plot_other_yields)) == len(data.plot_other_yields)
            and {k for k, _ in data.plot_other_yields} <= {t.id for t in city.state.tiles}
            and all(len(v) == 3 and all(type(n) is int and n >= 0 for n in v)
                    for _, v in data.plot_other_yields))


def settler_quote_from_catalog(catalog, speed, completed_settlers):
    """Scoped production-only model; not for purchases or native re-quoting."""
    if type(completed_settlers) is not int or completed_settlers < 0:
        raise ValueError("a known nonnegative settler completion count is required")
    tables = catalog["tables"]
    unit = _one(tables,"Units",UnitType=SETTLER)
    rate = _one(tables,"GameSpeeds",GameSpeedType=speed)["CostMultiplier"]
    base, delta = unit["Cost"], unit["CostProgressionParam1"]
    if (unit["CostProgressionModel"] != "COST_PROGRESSION_PREVIOUS_COPIES"
            or any(type(v) is not int or v < 1 for v in (base,delta,rate))):
        raise ValueError("unsupported settler production cost model")
    cost, residual = divmod((base + delta*completed_settlers)*rate,100)
    if residual or not cost:
        raise ValueError("settler cost requires unverified rounding")
    return cost


def population_secondary_rates(catalog, population):
    """Early unmodified city science/culture, before empire-wide modifiers.

    Isolated GS Online readbacks support per-city floor at 1/256. The economy
    ledger stores thousandths, so expose the exact modeled numerator as well.
    """
    return _population_secondary(_population_percentages(catalog), population)


def _population_percentages(catalog):
    tables = catalog["tables"]
    names = ("SCIENCE_PERCENTAGE_YIELD_PER_POP", "CULTURE_PERCENTAGE_YIELD_PER_POP")
    pct = tuple(int(_one(tables, "GlobalParameters", Name=name)["Value"]) for name in names)
    if any(p < 0 or p > 100 for p in pct):
        raise ValueError("unsupported population yield scale")
    return pct


def _population_secondary(pct, population):
    if type(population) is not int or population < 1:
        raise ValueError("positive city population required")
    numerators = tuple(population*p*256//100 for p in pct) + (0,)
    millis = tuple((v*1000+128)//256 for v in numerators)
    return millis, numerators


class CampaignEconomy:
    """Advance queues and research once per world turn on the same city states."""

    def __init__(self, empire, catalog, city_inputs, *, economic_slots=1,
                 initial_completed_settlers=None, allow_queue_switch=False, economic_policy=None,research_policy=None, track_faith=False, holy_site_profile=None):
        self.empire = empire
        self.catalog = catalog
        self.population_percentages = _population_percentages(catalog)
        self.city_inputs = dict(city_inputs)
        if set(self.city_inputs) != {c.id for c in empire.cities}:
            raise ValueError("each existing city needs explicit housing and secondary rates")
        if any(not _valid(c, self.city_inputs[c.id]) for c in empire.cities):
            raise ValueError("unsupported city rules or incomplete rates")
        first = empire.cities[0].state
        self.progression = Progression(catalog, first.game_speed, turn=first.turn,
                                       economic_slots=economic_slots,economic_policy=economic_policy,research_policy=research_policy,
                                       allow_scripture=track_faith)
        if initial_completed_settlers is not None and (type(initial_completed_settlers) is not int
                                                      or initial_completed_settlers < 0):
            raise ValueError("invalid settler completion count")
        self.completed_settlers = initial_completed_settlers
        self.trace = []
        self.next_turn_carry = {}
        self.allow_queue_switch = allow_queue_switch
        self.shelved_production = {}
        if holy_site_profile not in (None,"LEADER_HOJO_TOKIMUNE"):
            raise ValueError("unknown scoped Holy Site production profile")
        # Hojo JP3 archived T10/T11 verifies double *project* production
        # for the ordinary Holy Site, not a discount on its locked quote.
        if holy_site_profile is not None and (not track_faith or first.game_speed != "GAMESPEED_ONLINE"
                or first.ruleset != "RULESET_EXPANSION_2"):
            raise ValueError("Hojo Holy Site modifier requires the measured GS Online scope")
        self.holy_site_multiplier = 2 if holy_site_profile else 1
        self.holy_sites = {}
        self.completed_holy_sites = set()
        self.shrine_rule = None
        self.shrine_prophet_milli = 0
        self.exodus_prophet_milli = 0
        self._era_faith_rule = None
        self.holy_site_gold_maintenance = None
        self.faith_ledger = None
        if track_faith:
            from headless_faith_ledger import FaithLedger
            # JP3 T12→T15 verifies an ordinary Holy Site's base contribution
            # in GS Online. This is not the total player point balance: policy,
            # projects, shrines, recruitment and the end of the race are separate.
            measured_scope = (first.game_speed == "GAMESPEED_ONLINE"
                              and first.ruleset == "RULESET_EXPANSION_2")
            self.faith_ledger = FaithLedger(
                turn=first.turn,
                base_prophet_per_site_milli=1000 if measured_scope else None)
            tables = catalog["tables"]
            if measured_scope and any(r["DistrictType"] == HOLY_SITE for r in tables.get("Districts", ())):
                district = _one(tables, "Districts", DistrictType=HOLY_SITE)
                upkeep = district.get("Maintenance")
                if type(upkeep) is int and upkeep >= 0:
                    self.holy_site_gold_maintenance = upkeep
            if self.holy_site_gold_maintenance is not None and any(
                    r["BuildingType"] == SHRINE for r in tables["Buildings"]):
                row = _one(tables, "Buildings", BuildingType=SHRINE)
                if (row["PrereqDistrict"], row["PrereqTech"], row["PrereqCivic"],
                        row["RequiresReligion"], row["MustPurchase"]) == (
                        HOLY_SITE, "TECH_ASTROLOGY", None, 0, 0):
                    rate = _one(tables, "GameSpeeds", GameSpeedType=first.game_speed)["CostMultiplier"]
                    quote, remainder = divmod(row["Cost"] * rate, 100)
                    if not remainder and quote > 0 and type(row["Maintenance"]) is int and row["Maintenance"] >= 0:
                        self.shrine_rule = (quote, row["Maintenance"])

    def shrine_quote(self, city_id):
        """Only ordinary Shrines in a verified completed Holy Site."""
        if (self.shrine_rule is not None and city_id in self.completed_holy_sites
                and SHRINE not in self.city_inputs[city_id].buildings
                and "TECH_ASTROLOGY" in self.progression.technologies):
            return self.shrine_rule[0]
        return None

    def settler_production_quote(self):
        return settler_quote_from_catalog(self.catalog,self.empire.cities[0].state.game_speed,
                                          self.completed_settlers)

    def add_founded(self, event, sites, inputs):
        """Accept only an externally emitted FOUND; no queue-based auto-founding."""
        after = self.empire.add_founded(event, sites)
        city = after.cities[-1]
        if not _valid(city, inputs) or inputs.buildings:
            raise ValueError("invalid founded-city economy inputs")
        self.city_inputs[city.id] = inputs
        self.empire = after

    def tick(self, orders, *, worked_overrides=None, mine_receipts=None, holy_site_orders=None,
             holy_site_adjacency_updates=None, check_settler_birth=None, harvest_receipts=None,
             work_ethic_cities=(), scripture_active=None, era_faith_context=None):
        """Orders are {(id): (project, explicit effective cost)} for idle/completed slots."""
        before = self.empire
        ids = {c.id for c in before.cities}
        exodus_income_milli = None
        exodus_conversion_milli = 0
        if era_faith_context is not None:
            first = before.cities[0].state
            if (self.faith_ledger is None or first.ruleset != "RULESET_EXPANSION_2"
                    or first.game_speed != "GAMESPEED_ONLINE"):
                raise ValueError("Exodus requires the GS Online faith ledger")
            from headless_era_faith import EX, compile_era_faith
            if (not isinstance(era_faith_context, dict)
                    or type(era_faith_context.get("turn")) is not int
                    or era_faith_context["turn"] != self.progression.state.turn):
                raise ValueError("Exodus needs explicit opening-turn era evidence")
            if self._era_faith_rule is None:
                self._era_faith_rule = compile_era_faith(
                    self.catalog, require_database_provenance=False)
            result = self._era_faith_rule.evaluate(EX, era_faith_context)
            if result["effects"] is None:
                raise ValueError("unverified Exodus effect: " + result["reason"])
            exodus_income_milli = 1000 * result["effects"].get("great_prophet_points_per_turn", 0)
            if exodus_income_milli:
                eligibility = era_faith_context.get("can_earn_prophet_class")
                if type(eligibility) is not bool:
                    raise ValueError("Exodus payout requires explicit Prophet class eligibility")
                if not eligibility:
                    exodus_conversion_milli, exodus_income_milli = exodus_income_milli, 0
        if holy_site_adjacency_updates is not None:
            from headless_faith_ledger import _city_values
            holy_site_adjacency_updates = _city_values(
                holy_site_adjacency_updates, "current Holy Site adjacency")
            if not holy_site_adjacency_updates.keys() <= self.completed_holy_sites:
                raise ValueError("adjacency update requires a previously completed Holy Site")
        simulated_scripture = SCRIPTURE in self.progression.active_policies
        if scripture_active is not None and type(scripture_active) is not bool:
            raise ValueError("require explicit Scripture policy-slot evidence")
        if simulated_scripture and scripture_active is False:
            raise ValueError("Scripture replay disagrees with simulated policy slot")
        scripture_active = simulated_scripture if scripture_active is None else scripture_active
        site_faith_multiplier = 1
        if scripture_active:
            if self.faith_ledger is None:
                raise ValueError("Scripture requires an enabled city faith ledger")
            site_faith_multiplier = faith_multiplier(self.catalog)
        work_ethic_cities = frozenset(work_ethic_cities)
        work_ethic = {}
        if work_ethic_cities:
            if self.faith_ledger is None or not work_ethic_cities <= self.completed_holy_sites:
                raise ValueError("Work Ethic needs a completed own Holy Site")
            from headless_work_ethic import validate_work_ethic
            validate_work_ethic(self.catalog)
            # Native stacking has not been isolated; do not emit a guessed combo.
            if scripture_active:
                raise ValueError("Scripture plus Work Ethic native stacking not verified")
            adjacency = self.faith_ledger.report()["completed_holy_sites_milli"] | (
                holy_site_adjacency_updates or {})
            work_ethic = {city: adjacency[city] for city in sorted(work_ethic_cities)}
        if not set(orders) <= ids:
            raise ValueError("order for nonexistent city")
        # Optional diagnostic: the world-side caller must have already
        # validated builder arrival on an ordinary unfeatured hill. Never
        # infer arrival, terrain, or a charge from a production order.
        mine_receipts = {} if mine_receipts is None else mine_receipts
        if not mine_receipts.keys() <= ids:
            raise ValueError("mine receipt city does not exist")
        if mine_receipts and "TECH_MINING" not in self.progression.technologies:
            raise ValueError("mine requires Mining")
        actions = dict.fromkeys(ids, "hold")
        for c in before.cities:
            if c.id not in mine_receipts:
                continue
            ident = mine_receipts[c.id]
            tile = next((t for t in c.state.tiles if t.id == ident), None)
            if (tile is None or not (tile.owned and tile.safe and tile.visible)
                    or tile.improvement != sim.Yield(0,1000,0) or tile.improved
                    or c.state.builder_charges < 1):
                raise ValueError("mine needs an eligible visible owned plot and an existing charge")
            actions[c.id] = "improve:" + ident
        holy_site_orders = {} if holy_site_orders is None else holy_site_orders
        if (holy_site_orders.keys() & (orders.keys() | mine_receipts.keys())
                or not holy_site_orders.keys() <= ids):
            raise ValueError("Holy Site requires one independent own city order")
        if holy_site_orders and (self.faith_ledger is None or self.holy_site_gold_maintenance is None
                                 or "TECH_ASTROLOGY" not in self.progression.technologies):
            raise ValueError("Holy Site requires Astrology, a known upkeep rule and an enabled faith ledger")
        harvest_receipts = {} if harvest_receipts is None else harvest_receipts
        if (not harvest_receipts.keys() <= ids
                or harvest_receipts.keys() & (orders.keys() | mine_receipts.keys() | holy_site_orders.keys())):
            raise ValueError("harvest requires a separate known city action")
        harvest_events = {}
        holy_sites = dict(self.holy_sites)
        active = self.progression.active_policies
        prepared = []
        accepted_quotes = {}
        shelved = dict(self.shelved_production)
        switched = {}
        switch_details = {}
        carry_applied = {}
        for city in before.cities:
            state = city.state
            if city.id in harvest_receipts:
                from headless_harvest_settlement import settle_harvest
                receipt = harvest_receipts[city.id]
                harvested = settle_harvest(state, receipt)
                if any(dict(self.city_inputs[city.id].plot_other_yields).get(receipt.plot_id, ())):
                    raise ValueError("harvest with secondary tile yields is not calibrated")
                harvest_events[city.id] = dict(plot=receipt.plot_id,
                    food_stock_credit=sim.units(harvested.food-state.food),
                    project_stock_credit=sim.units(harvested.production-state.production),
                    charge_before=state.builder_charges, charge_after=harvested.builder_charges)
                state = harvested
                city = replace(city, state=state)
            if city.id in holy_site_orders:
                if city.id in holy_sites or (state.project is not None and state.completed_turn is None):
                    raise ValueError("Holy Site already placed or city queue busy")
                plot, quote, adjacency_milli = holy_site_orders[city.id]
                candidate = next((t for t in state.tiles if t.id==plot and t.owned and t.visible
                                  and t.safe and not t.improved),None)
                cost = sim.amount(quote,"Holy Site locked cost")
                if candidate is None or cost<=0 or type(adjacency_milli) is not int or adjacency_milli<0:
                    raise ValueError("unsupported Holy Site placement or quote")
                # The verified placement provider determines geography; a placed
                # district immediately takes this plot out of citizen assignment.
                state = replace(state,project=HOLY_SITE,project_cost=cost,production=0,completed_turn=None,
                    tiles=tuple(replace(t,safe=False) if t.id==plot else t for t in state.tiles))
                city = replace(city,state=state)
                holy_sites[city.id]=(plot,adjacency_milli)
            if city.id in orders:
                project, cost = orders[city.id]
                if state.project is not None and state.completed_turn is None:
                    if not self.allow_queue_switch or project == state.project or state.project == HOLY_SITE:
                        raise ValueError("cannot replace an in-flight queue")
                    shelved[city.id,state.project] = state.production
                    switched[city.id] = state.project
                if project not in (SETTLER, MONUMENT, GRANARY, SHRINE):
                    raise ValueError("unsupported campaign project")
                if project == SETTLER and state.population < 2:
                    raise ValueError("settler not legal below population two")
                if project in self.city_inputs[city.id].buildings:
                    raise ValueError("building already completed")
                if project == GRANARY and "TECH_POTTERY" not in self.progression.technologies:
                    raise ValueError("granary requires Pottery")
                if project == SHRINE:
                    quote = self.shrine_quote(city.id)
                    if quote is None or (cost is not None and sim.amount(cost, "Shrine quote") != quote*1000):
                        raise ValueError("Shrine requires a completed Holy Site and its catalog quote")
                    cost = quote
                if cost is None and project == SETTLER:
                    cost = self.settler_production_quote()
                    accepted_quotes[city.id] = dict(project=project, cost=cost,
                        completed_at_order=self.completed_settlers, basis="catalog produced units only")
                cost = sim.amount(cost, "effective project cost")
                if cost <= 0:
                    raise ValueError("project cost must be positive")
                carry = self.next_turn_carry.get(city.id, 0)
                resumed = shelved.pop((city.id,project),0)
                if carry + resumed >= cost:
                    raise ValueError("production carry would finish project before a tick")
                if city.id in switched:
                    prior = switched[city.id]
                    switch_details[city.id] = dict(previous=prior,
                        saved=sim.units(shelved[city.id,prior]), selected=project,
                        resumed=sim.units(resumed), carry=sim.units(carry),
                        cost=sim.units(cost))
                if carry:
                    carry_applied[city.id] = sim.units(carry)
                state = replace(state, project=project, project_cost=cost,
                                production=carry+resumed, completed_turn=None)
                city = replace(city, state=state)
            if state.project == SETTLER and state.completed_turn is None and state.population < 2:
                raise ValueError("invalid settler queue")
            prepared.append(city)
        if GOD_KING in active and sum(PALACE in data.buildings
                                      for data in self.city_inputs.values()) != 1:
            raise ValueError("God King requires exactly one known capital")
        rates = {key: CityRates(self.catalog, data.housing, tuple(p for p in active if p != SCRIPTURE),
                      holy_site_multiplier=self.holy_site_multiplier,
                      is_capital=PALACE in data.buildings, work_ethic_milli=work_ethic.get(key, 0))
                 for key, data in self.city_inputs.items()}
        inputs = dict(self.city_inputs)
        empire = Empire(tuple(prepared), before.treasury)
        next_empire, events = empire.tick(actions, rates,
                                          worked_overrides=worked_overrides)
        for ident, receipt in harvest_events.items():
            events[ident]["harvest_applied"] = receipt
        row_city = {c.id:c.state for c in before.cities}
        for ident, plot in mine_receipts.items():
            events[ident]["mine_applied"] = dict(plot=plot, charge_before=row_city[ident].builder_charges,
                charge_after=events[ident]["builder_charges"],
                worked_production_bonus=int(plot in events[ident]["worked"]))
        secondary = [0, 0, 0]
        population_rates = {}
        base_faith = {}
        holy_completions = {}
        for city in prepared:
            ident = city.id
            data = inputs[ident]
            millis, numerator = _population_secondary(self.population_percentages, city.state.population)
            population_rates[ident] = dict(zip(YIELDS[3:], (n/256 for n in numerator), strict=True))
            per_plot = dict(data.plot_other_yields)
            card_faith = rates[ident].flat_city_faith
            base_faith[ident] = (data.other_yields[2] + card_faith
                + sum(per_plot[p][2] for p in events[ident]["worked"] if p in per_plot))
            secondary[2] += card_faith
            for rates_used in (data.other_yields, millis, *(per_plot[plot] for plot in events[ident]["worked"]
                                                            if plot in per_plot)):
                for i, n in enumerate(rates_used):
                    secondary[i] += n
        births = []
        next_cities = []
        next_turn_carry = {}
        for city in next_empire.cities:
            state = city.state
            data = inputs[city.id]
            if state.completed_turn == state.turn:
                project = state.project
                event = events[city.id]
                # The native FR3 witness establishes the unmodified,
                # immediate-next-queue case only. Never use gross excess
                # as credited carry when a project multiplier was applied.
                if project in (SETTLER, MONUMENT, GRANARY) and (
                    event["project_production_applied"] == event["yield_per_tick"]["production"]
                    and not (project == SETTLER and rates[city.id].settler_multiplier != 1)):
                    carry = sim.amount(event["gross_production_above_cost"], "unmodified excess")
                    if carry:
                        next_turn_carry[city.id] = carry
                if project == SETTLER:
                    # Keep the citizen-growth intermediate distinct from the
                    # final population that the campaign and next tick see.
                    event["population_after_growth"] = state.population
                    event["population_spent_on_settler"] = 1
                    state = replace(state, population=state.population - 1)
                    event["population"] = state.population
                    births.append(dict(city_id=city.id, center=city.center, turn=state.turn,
                                       unit_type=project))
                elif project == HOLY_SITE:
                    plot,adjacency = holy_sites[city.id]
                    holy_completions[city.id] = adjacency
                    event["district_completed"] = dict(id=HOLY_SITE,plot=plot,faith_per_turn_milli=adjacency,
                                                         locked_cost=sim.units(state.project_cost))
                elif project in (MONUMENT, GRANARY, SHRINE):
                    y = building_yields(self.catalog, [project])
                    housing_gain = building_housing(self.catalog, [project])
                    event["building_completed"] = dict(id=project,
                        housing_used=data.housing,housing_after=data.housing+housing_gain,
                        base_food_gain=y["food"],production_threshold=sim.units(state.project_cost))
                    state = replace(state, city_base_yield=state.city_base_yield + sim.yields(y, "building"))
                    inputs[city.id] = replace(data, buildings=data.buildings | {project},
                        housing=data.housing + housing_gain,
                        other_yields=tuple(n + y[k]*1000 for n,k in zip(data.other_yields,YIELDS[3:],strict=True)))
            next_cities.append(replace(city, state=state))
        # Only charge upkeep for Shrines already present on the opening side
        # of this tick. Insolvency and its consequences are not modeled.
        active_shrines = [city for city, data in self.city_inputs.items() if SHRINE in data.buildings]
        shrine_upkeep = (self.shrine_rule[1] * 1000 * len(active_shrines)
                        if self.shrine_rule is not None else 0)
        # Use only sites completed at tick start, not newly placed/finished
        # projects. Native timing of the gold debit still needs a paired run.
        site_upkeep = (self.holy_site_gold_maintenance or 0) * 1000 * len(self.completed_holy_sites)
        religious_upkeep = site_upkeep + shrine_upkeep
        gold_income = {}
        for ident, event in events.items():
            gross = sim.amount(event["yield_per_tick"]["gold"], "city gross gold")
            upkeep = ((self.holy_site_gold_maintenance or 0) * 1000
                      if ident in self.completed_holy_sites else 0)
            if ident in active_shrines:
                upkeep += self.shrine_rule[1] * 1000 if self.shrine_rule is not None else 0
            gold_income[ident] = gross - upkeep
        if next_empire.treasury < religious_upkeep:
            raise ValueError("religious maintenance would require unsupported insolvency")
        if check_settler_birth is not None:
            for birth in births:
                check_settler_birth(birth["city_id"])
        self.progression.tick(sim.units(secondary[0]), sim.units(secondary[1]))
        self.holy_sites = holy_sites
        self.completed_holy_sites.update(holy_completions)
        faith = (self.faith_ledger.settle_tick(self.progression.state.turn-1,base_faith,
                                              completed_this_tick=holy_completions,
                                              current_adjacency_updates=holy_site_adjacency_updates,
                                              site_faith_multiplier=site_faith_multiplier,
                                              exodus_faith_conversion_milli=exodus_conversion_milli)
                 if self.faith_ledger is not None else None)
        if faith is not None:
            # Actual converted faith enters stock, not the still unverified
            # raw standing-income panel used for the future native T60 gate.
            secondary[2] = faith["faith_income_milli"] - exodus_conversion_milli
        self.city_inputs = inputs
        self.next_turn_carry = next_turn_carry
        self.shelved_production = shelved
        self.empire = Empire(tuple(next_cities), next_empire.treasury - religious_upkeep)
        row = dict(turn=self.progression.state.turn, active_policies_used=active,
                   research=self.progression.events[-1], city_events=events, birth_requests=births,
                   economy=self.empire.economy(rates=rates),
                   # Keep the ticks' actual worked plots separate from a
                   # fresh default assignment on the post-tick city states.
                   economy_used=dict(
                       city_production={city: e["yield_per_tick"]["production"] for city,e in events.items()},
                       city_net_food={city: e["net_food_before_growth"] for city,e in events.items()},
                       city_gold_after_modeled_upkeep={city: sim.units(value)
                                                       for city, value in gold_income.items()},
                       total_gold_after_modeled_upkeep=sim.units(sum(gold_income.values())),
                       total_production=sim.units(sum(
                           round(e["yield_per_tick"]["production"] * 1000)
                           for e in events.values())),
                       total_net_food=sim.units(sum(
                           round(e["net_food_before_growth"] * 1000)
                           for e in events.values()))),
                   gross_secondary_used=dict(zip(YIELDS[3:], map(sim.units, secondary),strict=True)),
                   population_secondary_used=population_rates,
                   full_v21=None, training_ready=False)
        if self.completed_settlers is not None:
            self.completed_settlers += len(births)
        if self.holy_site_gold_maintenance is not None:
            row["holy_site_gold_maintenance"] = sim.units(site_upkeep)
            row["shrine_gold_maintenance"] = sim.units(shrine_upkeep)
            row["treasury_after_maintenance"] = sim.units(self.empire.treasury)
        if self.shrine_rule is not None:
            # FR2 Golden-free T24-26: 1 recurring point from site on the
            # Shrine's completion boundary, then 2 on the next clean close.
            previous = self.shrine_prophet_milli
            self.shrine_prophet_milli += 1000 * len(active_shrines)
            row["shrine_base_prophet_points"] = dict(before_milli=previous,
                after_milli=self.shrine_prophet_milli, applied_milli_by_city={
                    city: 1000 if city in active_shrines else 0 for city in self.city_inputs})
        site_points = faith.get("holy_site_base_prophet_points") if faith is not None else None
        shrine_points = row.get("shrine_base_prophet_points")
        if site_points is not None and shrine_points is not None:
            # Comparable only to observed base income before recruitment;
            # projects, policy points and the full player balance are separate.
            by_city = {city: site_points["applied_milli_by_city"][city]
                       + shrine_points["applied_milli_by_city"][city]
                       for city in self.city_inputs}
            row["base_religious_prophet_points"] = dict(
                income_milli=sum(by_city.values()), applied_milli_by_city=by_city,
                before_milli=site_points["before_milli"]+shrine_points["before_milli"],
                after_milli=site_points["after_milli"]+shrine_points["after_milli"])
        if exodus_income_milli is not None:
            previous = self.exodus_prophet_milli
            self.exodus_prophet_milli += exodus_income_milli
            row["exodus_prophet_points"] = dict(
                income_milli=exodus_income_milli, before_milli=previous,
                after_milli=self.exodus_prophet_milli, native_timing_verified=False,
                rules_database_sha256=self._era_faith_rule.database_sha256)
        row["catalog_queue_quotes"] = accepted_quotes
        # Separate the order's committed cost from the live price after birth.
        # This reports the opening queue even when it finished during the tick.
        next_quote = None
        if self.completed_settlers is not None:
            try:
                next_quote = self.settler_production_quote()
            except (ValueError, KeyError):
                # Optional telemetry cannot make an otherwise legal tick fail;
                # unsupported price/rounding remains explicitly unknown.
                pass
        row["settler_quote_boundary"] = dict(
            locked_cost_by_city={c.id: sim.units(c.state.project_cost)
                                 for c in prepared if c.state.project == SETTLER
                                 and c.state.completed_turn is None},
            next_empire_quote=next_quote)
        row["completed_settlers"] = self.completed_settlers
        if work_ethic:
            row["work_ethic_production_milli_by_city"] = work_ethic
        row["production_carry_applied"] = carry_applied
        row["queue_switches"] = switched
        row["queue_switch_details"] = switch_details
        row["unmodified_immediate_carry"] = {k: sim.units(v) for k,v in next_turn_carry.items()}
        if faith is not None:
            row["faith_ledger"] = faith
            # A native panel can already show the freshly completed building
            # while stock still reflects only buildings active at tick start.
            # Expose just the supported structural contribution, not a
            # forecast of worked plots, projects, beliefs, or total faith.
            if self.shrine_rule is not None:
                shrine_faith = building_yields(self.catalog, [SHRINE])["faith"] * 1000
                site_after = self.faith_ledger.report()["completed_holy_sites_milli"]
                applied = {city: faith["district_faith_milli"][city]
                           + (shrine_faith if city in active_shrines else 0)
                           for city in inputs}
                available = {city: site_after.get(city, 0) * site_faith_multiplier
                             + (shrine_faith if SHRINE in data.buildings else 0)
                             for city, data in inputs.items()}
                row["religious_structure_faith"] = dict(
                    applied_milli_by_city=applied, closing_milli_by_city=available)
        self.trace.append(row)
        return row
