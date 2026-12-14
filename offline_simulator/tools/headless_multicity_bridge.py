"""Connect a verified FOUND event to independent, caller-driven city ticks.

No generated yields, no game AI and no V2.1 endpoint claim. Per-site snapshots
and rate rules are explicit; missing site data cannot turn into a free city.
"""
from dataclasses import dataclass, replace

import headless_opening as citysim


def validate_new_city_state(state):
    """Newly founded ledgers start empty, not from a later city snapshot."""
    if state.population != 1 or state.food != 0 or state.production != 0:
        raise ValueError("invalid newly founded state")


@dataclass(frozen=True)
class City:
    id: str
    center: str
    state: citysim.State


@dataclass(frozen=True)
class Empire:
    cities: tuple[City, ...]
    treasury: int

    def __post_init__(self):
        if not self.cities or type(self.treasury) is not int or self.treasury < 0:
            raise ValueError("missing city or invalid shared treasury")
        key={(r.state.turn,r.state.map_id,r.state.parent_sha256,r.state.ruleset,
              r.state.game_speed,r.state.source) for r in self.cities}
        if len(key)!=1 or len({r.id for r in self.cities})!=len(self.cities):
            raise ValueError("mixed turn/map/profile or duplicate city")
        seen=set()
        for c in self.cities:
            plots={t.id for t in c.state.tiles if t.owned}
            if not c.id or not c.center or c.center in {t.id for t in c.state.tiles} or seen & (plots|{c.center}):
                raise ValueError("missing center or overlapping city plot ownership")
            seen.update(plots|{c.center})

    def add_founded(self, event, sites):
        # Only accept the emitted settlement event, not a queue completion or route suggestion.
        origin=self.cities[0].state
        ownership = tuple(event.get(field) for field in
                          ("founder", "city_owner", "center_plot_owner_after"))
        if (event.get("action")!="found" or event.get("settler_consumed") is not True
                or event.get("turn")!=origin.turn or event.get("owned_cities")!=len(self.cities)+1
                or any(type(owner) is not int or owner < 0 for owner in ownership)
                or len(set(ownership)) != 1):
            raise ValueError("founding event not applicable to this empire")
        site=sites.get(event.get("xy"))
        if site is None:
            raise ValueError("no measured or explicit economic fixture for city site")
        center,initial=site
        validate_new_city_state(initial)
        return Empire(self.cities+(City(event["city_id"],center,initial),),self.treasury)

    def tick(self, actions, rates, *, worked_overrides=None):
        ids={c.id for c in self.cities}
        if actions.keys()!=ids or rates.keys()!=ids:
            raise ValueError("provide actions and rate rules for every current city")
        overrides={} if worked_overrides is None else worked_overrides
        if not overrides.keys()<=ids or any(v is None for v in overrides.values()):
            raise ValueError("worker replays may only specify plots of existing cities")
        remaining=self.treasury
        collected=0
        advanced=[]
        records={}
        for c in self.cities:
            start=replace(c.state,treasury=remaining)
            after,evt=citysim.step(start,actions[c.id],rate_rules=rates[c.id],
                                   worked_override=overrides.get(c.id))
            spend=citysim.amount(evt["gold_spent"],"gold_spent")
            remaining-=spend
            collected+=after.treasury-remaining
            advanced.append(replace(c,state=replace(after,treasury=0)))
            records[c.id]=evt
        return Empire(tuple(advanced),remaining+collected),records

    def economy(self, *, rates=None):
        if rates is not None and rates.keys() != {c.id for c in self.cities}:
            raise ValueError("provide rates for every current city")
        totals=[]
        for c in self.cities:
            produced=citysim.total_yield(c.state)[0]
            rule=rates[c.id] if rates is not None else None
            totals.append(rule.city_yield(produced) if hasattr(rule,"city_yield") else produced)
        return dict(turn=self.cities[0].state.turn,city_count=len(self.cities),
                    city_production={c.id:citysim.units(y.production) for c,y in zip(self.cities,totals,strict=True)},
                    total_production=citysim.units(sum(y.production for y in totals)),
                    total_net_food=citysim.units(sum(y.food-2000*c.state.population for c,y in
                                                     zip(self.cities,totals,strict=True))),
                    gross_city_gold=citysim.units(sum(y.gold for y in totals)),
                    full_empire_score=None)
