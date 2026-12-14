"""Trusted observed-menu land purchase, not native quote parity or generation."""
from collections.abc import Mapping
from dataclasses import replace

import headless_opening as sim
from headless_campaign_city_seed import _yields, plot_id
from headless_multicity_rules import YIELDS


def _prepare(world, economy, offered):
    if world.turn != economy.progression.state.turn or not isinstance(offered, Mapping):
        raise ValueError("land quote menu needs the current turn")
    cities = {c.id: c for c in economy.empire.cities}
    assigned = {p for c in cities.values() for p in (c.center, *(t.id for t in c.state.tiles))}
    prepared = {}
    for key, offer in offered.items():
        if (type(key) is not tuple or len(key) != 2 or type(key[0]) is not str
                or type(key[1]) is not tuple):
            raise ValueError("land quote key must identify one city and plot")
        city_id, xy = key
        if city_id not in cities:
            continue
        radius = world.purchasable_land_radius(city_id, xy)
        if radius is None:
            continue
        ident = plot_id(xy)
        if ident in assigned or cities[city_id].center != plot_id(world.cities[city_id]):
            continue
        if not isinstance(offer, Mapping) or type(offer.get("turn")) is not int or offer["turn"] != world.turn:
            raise ValueError("stale or invalid land quote")
        cost = sim.amount(offer.get("cost"), "plot quote")
        if not 0 < cost <= economy.empire.treasury:
            continue
        rates = _yields(offer.get("yields"))
        tile = sim.Tile(id=ident, owned=True, city_radius=radius, safe=True, visible=True,
                        buy_eligible=False, cost=None, yields=sim.Yield(*(rates[k] for k in YIELDS[:3])),
                        improvement=None)
        prepared[key] = (cost,tile,tuple(rates[k] for k in YIELDS[3:]))
    return prepared


def buy_from_menu(world, economy, provider, policy):
    """Apply at most one selected quote without advancing time.

    Provider is trusted and current; policy gets only legal IDs/quotes, never
    yield inputs of unowned tiles or unrevealed facts. None means no purchase.
    """
    menu = _prepare(world,economy,provider(world,economy))
    if not menu:
        return None
    picked = policy(world.turn, tuple((city,xy,sim.units(menu[(city,xy)][0]))
                                     for city,xy in sorted(menu)))
    if picked is None:
        return None
    if (type(picked) is not tuple or len(picked)!=2 or type(picked[0]) is not str
            or type(picked[1]) is not tuple or len(picked[1]) != 2
            or any(type(v) is not int for v in picked[1]) or picked not in menu):
        raise ValueError("policy selected a masked plot purchase")
    city_id,xy = picked
    cost,tile,other = menu[picked]
    before = economy.empire
    cities = tuple(replace(c,state=replace(c.state,tiles=c.state.tiles+(tile,)))
                   if c.id == city_id else c for c in before.cities)
    new_empire = replace(before,cities=cities,treasury=before.treasury-cost)
    data = economy.city_inputs[city_id]
    new_input = replace(data,plot_other_yields=data.plot_other_yields+((tile.id,other),))
    world.claim_purchased_land(city_id,xy)
    economy.empire = new_empire
    economy.city_inputs[city_id] = new_input
    return dict(action="buy_plot",turn=world.turn,city_id=city_id,xy=xy,
                owner_before=-1,owner_after=world.player,cost=sim.units(cost),
                treasury_before=sim.units(before.treasury),treasury_after=sim.units(new_empire.treasury))
