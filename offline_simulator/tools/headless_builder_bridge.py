"""Trusted coordinator for an arrived Builder and an eligible city plot."""
from dataclasses import replace

from headless_campaign_city_seed import plot_id
from headless_campaign_world import coordinate
from headless_opening import Yield, units
from headless_harvest_settlement import HarvestReceipt, fixed_exact, harvest_plot_update, settle_harvest
from headless_harvest_catalog import resource_harvest


def apply_mine(world, economy, uid, xy, *, verified_bare_hills):
    # verified_bare_hills comes from world/map evidence, never policy input.
    xy = coordinate(xy)
    if world.turn != economy.progression.state.turn:
        raise ValueError("builder and city clocks differ")
    if "TECH_MINING" not in economy.progression.technologies:
        raise ValueError("mine requires Mining")
    if xy not in verified_bare_hills:
        raise ValueError("no evidence of eligible bare hill")
    ident = plot_id(xy)
    matches = [(c,t) for c in economy.empire.cities for t in c.state.tiles
               if t.id == ident and t.owned and t.visible and t.safe]
    if len(matches) != 1:
        raise ValueError("mine requires one eligible owned city plot")
    city, tile = matches[0]
    if tile.improved or tile.improvement != Yield(0,1000,0):
        raise ValueError("mine already built or unsupported yield")
    receipt = world.builder_mine_receipt(uid,tile=xy,eligible_tiles={xy:city.id})
    # Validate immutable city update before mutating world state. The
    # subsequent assignment cannot fail. The unit owns the only charge.
    updated = replace(city,state=replace(city.state,tiles=tuple(
        replace(t,improved=True) if t.id==ident else t for t in city.state.tiles)))
    new_empire = replace(economy.empire,cities=tuple(
        updated if c.id==city.id else c for c in economy.empire.cities))
    world.finish_builder_mine(receipt)
    economy.empire = new_empire
    return dict(receipt,plot=ident,charge_after=receipt["charge_before"]-1)


def buy_first_builder(world, economy, city_id, *, observed_cost):
    """Explicit FR2 first-buy quote only; no later price extrapolation."""
    if observed_cost != 100 or world.turn != economy.progression.state.turn:
        raise ValueError("requires scoped first-builder quote and synchronized turns")
    if world.builders or getattr(economy,"first_builder_purchased",False):
        raise ValueError("only the first builder purchase is modeled")
    if city_id not in {c.id for c in economy.empire.cities}:
        raise ValueError("purchase requires own city")
    unit, = [u for u in economy.catalog["tables"]["Units"] if u["UnitType"]=="UNIT_BUILDER"]
    if (unit["BaseMoves"],unit["BuildCharges"]) != (2,3):
        raise ValueError("unsupported builder movement or charges")
    before=economy.empire.treasury
    cost=observed_cost*1000
    if before < cost:
        raise ValueError("insufficient treasury for builder")
    updated=replace(economy.empire,treasury=before-cost)
    uid=f"bought-builder-{world.turn}"
    # A blocked spawn raises before any debit. AP=0 is conservative, not verified purchase parity.
    world.spawn_builder(uid,city_id,unit["BaseMoves"],unit["BuildCharges"])
    economy.empire=updated
    economy.first_builder_purchased=True
    return dict(action="buy_builder",unit_id=uid,turn=world.turn,city_id=city_id,
                gold_before=before/1000,gold_after=updated.treasury/1000,charges=3)


def apply_witnessed_harvest(world, economy, uid, xy, *, resource, food,
                            production, post_plot_yields, gold=0):
    """Replay trusted rules inputs only; never infer harvest credits from map data."""
    xy = coordinate(xy)
    if world.turn != economy.progression.state.turn:
        raise ValueError("builder and city clocks differ")
    rule = resource_harvest(economy.catalog, resource, economy.progression.technologies)
    if rule is None:
        raise ValueError("resource cannot be harvested with current technologies")
    credits = {kind: fixed_exact(value) for kind, value in
               (("food", food), ("production", production), ("gold", gold))}
    if any(amount for kind,amount in credits.items() if kind != rule.component):
        raise ValueError("harvest credit disagrees with installed resource yield type")
    if not credits[rule.component]:
        raise ValueError("expected positive harvest credit")
    ident = plot_id(xy)
    matches = [c for c in economy.empire.cities for t in c.state.tiles
               if t.id == ident and t.owned and t.visible and t.safe]
    if len(matches) != 1:
        raise ValueError("harvest requires one eligible owned city plot")
    city, = matches
    if any(plot == ident for plot, _ in economy.holy_sites.values()):
        raise ValueError("harvest plot is reserved by a district")
    if any(dict(economy.city_inputs[city.id].plot_other_yields).get(ident, ())):
        raise ValueError("harvest with secondary tile yields is not calibrated")
    world_receipt = world.builder_harvest_receipt(uid, tile=xy, city_id=city.id,
                                                  resource=resource)
    scoped = replace(city.state, builder_charges=world_receipt["charge_before"])
    if rule.component == "gold":
        after = harvest_plot_update(scoped, ident, post_plot_yields)
    else:
        receipt = HarvestReceipt(scoped, ident, food, production, post_plot_yields)
        after = settle_harvest(scoped, receipt)
    # City ledger's fixture-only builder count is not a second unit charge.
    updated = replace(city, state=replace(after, builder_charges=city.state.builder_charges))
    new_empire = replace(economy.empire, cities=tuple(
        updated if c.id==city.id else c for c in economy.empire.cities),
        treasury=economy.empire.treasury + credits["gold"])
    world.finish_builder_harvest(world_receipt)
    economy.empire = new_empire
    return dict(world_receipt, action="witnessed_harvest", plot=ident,
                prerequisite=rule.prerequisite, yield_component=rule.component,
                charge_after=after.builder_charges,
                food_stock_credit=units(after.food-scoped.food),
                project_stock_credit=units(after.production-scoped.production),
                treasury_stock_credit=units(credits["gold"]))
