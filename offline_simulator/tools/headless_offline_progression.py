"""Endogenous, scoped offline science/civic queues and economic card choice."""
from decimal import Decimal

import headless_research as research
from headless_multicity_rules import COLONIZATION, GOD_KING, URBAN_PLANNING, colonization_available, god_king_capital_yields
from headless_native_effects import _one
from headless_scripture import SCRIPTURE, faith_multiplier

ORDERS = {
    "technology": ("TECH_POTTERY", "TECH_WRITING", "TECH_MINING", "TECH_ANIMAL_HUSBANDRY"),
    "civic": ("CIVIC_CODE_OF_LAWS", "CIVIC_FOREIGN_TRADE", "CIVIC_EARLY_EMPIRE",
              "CIVIC_CRAFTSMANSHIP", "CIVIC_STATE_WORKFORCE", "CIVIC_POLITICAL_PHILOSOPHY"),
}
COST_SCOPE = "catalog base Cost x GameSpeeds.CostMultiplier; no boost, era, dynamic or native rounding"


class Progression:
    def __init__(self, catalog, speed="GAMESPEED_ONLINE", *, turn=1, economic_slots=1, economic_policy=None,research_policy=None,allow_scripture=False):
        if type(economic_slots) is not int or economic_slots < 0:
            raise ValueError("explicit nonnegative economic slot count required")
        self.catalog = catalog
        self.slots = economic_slots
        self.economic_policy = economic_policy
        self.allow_scripture = allow_scripture
        self.research_policy = research_policy
        tables = catalog["tables"]
        amount = _one(tables, "GameSpeeds", GameSpeedType=speed)["CostMultiplier"]
        if type(amount) is not int or amount <= 0:
            raise ValueError("invalid game speed cost multiplier")
        self.active_policies = ()
        self.events = []
        costs = {
            track: {row[key]: dict(cost=Decimal(row["Cost"]) * Decimal(amount) / 100,
                                  source="catalog-speed approximation", modifier_context=COST_SCOPE)
                    for row in tables[table]}
            for track, (table, key, *_) in research.TABLES.items()
        }
        # The existing rules fingerprint uses JSON, so represent exact hundredths as numbers.
        for track in costs.values():
            for row in track.values():
                row["cost"] = float(row["cost"])
        self.rules = research.load_rules(dict(
            game_speed=speed, ruleset="RULESET_EXPANSION_2", idle_policy="bank", switch_policy="deny",
            **{nm: tables[nm] for names in research.TABLES.values() for nm in (names[0], names[2])}), costs)
        self.state = research.load_state(dict(turn=turn), self.rules)

    @property
    def technologies(self):
        return self.state.technology.completed

    @property
    def civics(self):
        return self.state.civic.completed

    def tick(self, science, culture):
        start = self.state
        state = start
        selections = {}
        selected_costs = {}
        for track in research.TRACKS:
            q = getattr(state, track)
            if q.active is not None:
                continue
            graph = self.rules.catalogs[track]
            priority = {x: i for i, x in enumerate(ORDERS[track])}
            available = [node for node, info in graph.items() if node not in q.completed
                         and info.prerequisites <= q.completed]
            if available:
                if self.research_policy is None:
                    target = min(available, key=lambda n: (priority.get(n, len(priority)),
                                                           graph[n].base_cost, n))
                else:
                    # The policy must see the same playable quote as the
                    # research ledger, in game points rather than millionths.
                    options = tuple((n,research.shown(graph[n].effective_cost))
                                    for n in sorted(available))
                    target = self.research_policy(start.turn,track,options,q.completed)
                    if target is None:
                        continue
                    if target not in available:
                        raise ValueError("research policy selected a locked project")
                state, _ = research.choose(self.rules, state, track, target)
                if getattr(state, track).active != target:
                    raise ValueError("research selection rejected")
                selections[track] = target
                selected_costs[track] = research.shown(graph[target].effective_cost)
        yields = dict.fromkeys(research.YIELDS, 0)
        yields.update(science=science, culture=culture)
        after, event = research.advance(self.rules, state, yields)
        if event["status"] != "advanced":
            raise ValueError(f"progression did not advance: {event}")
        civic_gain = after.civic.completed - start.civic.completed
        activated = ()
        colonization = colonization_available(
            self.catalog, after.civic.completed, economic_slots=self.slots,
            policy_change_allowed=bool(civic_gain))
        if self.economic_policy is None:
            if colonization and COLONIZATION not in self.active_policies:
                self.active_policies = activated = (COLONIZATION,)
        elif civic_gain and self.slots:
            urban = _one(self.catalog["tables"],"Policies",PolicyType=URBAN_PLANNING)
            options = []
            if (urban["PrereqCivic"] in after.civic.completed
                    and urban["GovernmentSlotType"]=="SLOT_ECONOMIC"):
                options.append(URBAN_PLANNING)
            if "CIVIC_CODE_OF_LAWS" in after.civic.completed:
                god_king_capital_yields(self.catalog)
                options.append(GOD_KING)
            if colonization:
                options.append(COLONIZATION)
            if self.allow_scripture and "CIVIC_THEOLOGY" in after.civic.completed:
                faith_multiplier(self.catalog)
                options.append(SCRIPTURE)
            prior=self.active_policies
            choices=tuple(self.economic_policy(after.turn,tuple(options),prior))
            if len(choices)>self.slots or len(choices)!=len(set(choices)) or not set(choices)<=set(options):
                raise ValueError("policy picked a locked card or exceeded economic slots")
            self.active_policies=choices
            activated=tuple(card for card in choices if card not in prior)
        entry = dict(turn=after.turn, selections=selections, selected_costs=selected_costs,
                     technologies=sorted(after.technology.completed - start.technology.completed),
                     civics=sorted(civic_gain), activated=activated)
        self.state = after
        self.events.append(entry)
        return entry

    def report(self):
        return dict(turn=self.state.turn, technologies=sorted(self.technologies),
                    civics=sorted(self.civics), active_policies=self.active_policies,
                    cost_scope=COST_SCOPE, native_timing_verified=False,
                    unmodeled=["boosts", "native research costs and rounding",
                               "government transitions and unsupported policies"],
                    events=self.events)
