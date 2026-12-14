"""Convert currently visible city-owned Holy Site candidates into locked quotes."""
from headless_campaign_city_seed import plot_id
from headless_holy_site_placement import HOLY_SITE, desert_folklore_rows, holy_site_adjacency, holy_site_options
from headless_unit_env import adjacent


def make_provider(rules, public_tiles, observed_quote, *, japanese=False, follows_desert_folklore=None,
                  follows_work_ethic=None, scripture_slots=None, era_context=None):
    """Build a narrow rules provider, never look up prices from policy output.

    observed_quote(turn, city_id, xy) returns an explicit locked-price
    observation or synthetic fixture value. None means not offered.
    The optional belief callback is trusted city-specific evidence, never a
    policy action or an empire-wide assumption.
    """
    def belief_rows(world,economy,city_id):
        if follows_desert_folklore is None:
            return ()
        follows = follows_desert_folklore(world.turn,city_id)
        if type(follows) is not bool:
            raise ValueError("require explicit city-level Desert Folklore evidence")
        return desert_folklore_rows(economy.catalog) if follows else ()

    def current_public_map(world,economy):
        visible=world.visible
        known={xy:dict(t,city_id=None,visible=True)
               for xy,t in public_tiles(world.turn,visible).items()
               if xy in visible and t.get("visible") is True}
        completed=economy.faith_ledger.report()["completed_holy_sites_milli"]
        for city in economy.empire.cities:
            center=world.cities[city.id]
            if center in known:
                known[center].update(district="DISTRICT_CITY_CENTER",city_id=city.id)
            for tile in city.state.tiles:
                if not (tile.owned and tile.visible):
                    continue
                xy=tuple(map(int,tile.id.split("_")))
                if xy in known:
                    known[xy]["city_id"]=city.id
                    if not tile.safe or tile.improved:
                        known[xy]["blocked"]=True
            if city.id in completed:
                xy=tuple(map(int,economy.holy_sites[city.id][0].split("_")))
                if xy in known:
                    known[xy]["district"]=HOLY_SITE
        return known

    def refresh_adjacency(world,economy):
        if not economy.completed_holy_sites:
            return {}
        known=current_public_map(world,economy)
        updates={}
        for city in sorted(economy.completed_holy_sites):
            xy=tuple(map(int,economy.holy_sites[city][0].split("_")))
            neighbors=[known.get(adjacent(xy,world.layout,i)) for i in range(6)]
            if xy not in known or any(n is None or not {"terrain","feature","resource"}<=n.keys()
                                     for n in neighbors):
                continue
            updates[city]=1000*holy_site_adjacency(rules,neighbors,japanese=japanese,
                                                     desert_folklore=belief_rows(world,economy,city))
        return updates

    def provide(world,economy):
        if economy.holy_site_gold_maintenance is None:
            return {}
        known=current_public_map(world,economy)
        out={}
        for city in economy.empire.cities:
            opts=holy_site_options(rules,city_id=city.id,center=world.cities[city.id],
                population=city.state.population,specialty_used=int(city.id in economy.holy_sites),
                techs=economy.progression.technologies,tiles=known,layout=world.layout,
                japanese=japanese,already_placed=city.id in economy.holy_sites,
                desert_folklore=belief_rows(world,economy,city.id))
            for xy,faith in opts.items():
                quote=observed_quote(world.turn,city.id,xy)
                if quote is not None:
                    out.setdefault(city.id,{})[plot_id(xy)]=(quote,1000*faith)
        return out
    def work_ethic_cities(world,economy):
        if follows_work_ethic is None:
            return ()
        active = []
        for city in sorted(economy.completed_holy_sites):
            follows = follows_work_ethic(world.turn,city)
            if type(follows) is not bool:
                raise ValueError("require explicit city-level Work Ethic evidence")
            if follows:
                active.append(city)
        return tuple(active)

    def scripture_active(world,economy):
        active = scripture_slots(world.turn)
        if type(active) is not bool:
            raise ValueError("require explicit Scripture policy-slot evidence")
        return active

    if era_context is not None:
        provide.era_faith_context = lambda world, economy: era_context(world.turn)
    if scripture_slots is not None:
        provide.scripture_active=scripture_active
    provide.refresh_adjacency=refresh_adjacency
    provide.work_ethic_cities=work_ethic_cities
    return provide
