"""Run the captured FR3 opening branch through T60 without the native game.
This is a scoped model rollout, not parity or a V2.1 acceptance score.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import headless_opening as sim
from headless_multicity_bridge import City, Empire
from headless_fr3_settler_q import PARENT
from headless_fr3_two_city_witness import palace_rates
from headless_multicity_rules import CityRates, building_yields, building_housing

MAP = "1959513142/1959513141"

def initial_city(rows, city_id, start, palace):
    plots = [r for r in rows if r[0:2] == ["plot", city_id]]
    center, = [r for r in plots if r[10] == "0"]
    food, production, gold = map(int, center[6:9])
    if city_id == "65536":
        production += palace["YIELD_PRODUCTION"]
        gold += palace["YIELD_GOLD"]
    row = sim.demo_snapshot()
    tile = row["tiles"][0]
    row.update(source="captured", map_id=MAP, parent_sha256=PARENT)
    row["city"].update(turn=start, population=2 if city_id == "65536" else 1,
                       food_stock=10 if city_id == "65536" else 0, gold_stock=0,
                       production_stock=0, base_yield=dict(food=food,production=production,gold=gold))
    row["builder_offer"]["eligible"] = False
    row["growth_thresholds"] = {"1":7,"2":12,"3":16}
    row["project"] = dict(id="UNIT_SLINGER", production_cost=17)
    row["tiles"] = [dict(tile, id=r[2], owned=True, buy_eligible=False, improvement=None,
                         **{"yield":dict(zip(("food","production","gold"),map(int,r[6:9]),strict=True))})
                    for r in plots if r != center]
    return center[2], sim.snapshot(row)

def queued(state, project, cost, carry=0):
    return replace(state,project=project,project_cost=sim.amount(cost,"cost"),
                   production=carry,completed_turn=None)

def pick(city, rules, catalog):
    """Named baseline policy; does not impersonate the learned settler policy."""
    if "BUILDING_MONUMENT" not in rules["buildings"]:
        return "BUILDING_MONUMENT", catalog["BUILDING_MONUMENT"]
    if "BUILDING_GRANARY" not in rules["buildings"] and rules["pottery"]:
        return "BUILDING_GRANARY", catalog["BUILDING_GRANARY"]
    return "UNIT_SLINGER",17

def replay(economy, palace, catalog, journey, quotes, *, final_turn=60):
    """Integrate a policy-produced FOUND event before first independent city tick."""
    rows = [r.split("|") for r in economy["native"]]
    founded = journey["founding_event"]
    start = founded["turn"]
    if start != 17 or tuple(founded["xy"]) != (67,38):
        raise ValueError("No compatible captured capital and new-city boundary")
    h0 = sum(1 for r in rows if r[0:3] == ["city","17","65536"])
    if h0 != 1:
        raise ValueError("Missing FR3 boundary")
    cap, capital = initial_city(rows,"65536",start,palace)
    child, newcity = initial_city(rows,"131073",start,palace)
    empire = Empire((City("65536",cap,capital),),0)
    empire = empire.add_founded(founded,{(67,38):(child,newcity)})
    # Captured city layout is held fixed in this scoped integration; do not
    # extrapolate unknown plots, market expenses, or growth beyond verified thresholds.
    ext = {c.id:dict(buildings=set(),pottery=False,
                     housing=6 if c.id=="65536" else 2) for c in empire.cities}
    tables=catalog["tables"]
    supported={"BUILDING_MONUMENT","BUILDING_GRANARY"}
    if not supported <= {b["BuildingType"] for b in tables["Buildings"]}:
        raise ValueError("Incomplete building catalog")
    if quotes["seed"]!=MAP or quotes["turn"]!=1:
        raise ValueError("Unexpected building cost witness")
    building_costs={name:quotes["native_production_quotes_not_legality"][name] for name in supported}
    trace=[]
    # Gate bonus by an explicit policy decision and verified unlocked status only.
    # The captured economic fixture has no active civic/slot snapshot. Do not
    # guess its adoption turn or fabricate a full score.
    for turn in range(start,final_turn):
        before = []
        for c in empire.cities:
            s=c.state
            if s.completed_turn is not None or turn == start:
                project,cost=pick(c,ext[c.id],building_costs)
                s=queued(s,project,cost)
            before.append(replace(c,state=s))
        empire=Empire(tuple(before),empire.treasury)
        by_id={c.id:CityRates(catalog,ext[c.id]["housing"],()) for c in empire.cities}
        after,events=empire.tick(dict.fromkeys(by_id,"hold"),by_id)
        updated=[]
        for c in after.cities:
            if c.state.completed_turn == c.state.turn and c.state.project.startswith("BUILDING_"):
                project=c.state.project
                ext[c.id]["buildings"].add(project)
                ext[c.id]["housing"] += building_housing(catalog,[project])
                y=building_yields(catalog,[project])
                c=replace(c,state=replace(c.state,city_base_yield=c.state.city_base_yield+
                                          sim.yields(y,"building")))
            updated.append(c)
        after=Empire(tuple(updated),after.treasury)
        trace.append(dict(turn=turn+1,city_events=events,orders={c.id:c.state.project for c in empire.cities},
                          empire=after.economy()))
        empire=after
    return dict(map_id=MAP,scope="captured T17 to T60 two-city integration; policy-driven settler before T17",
                movement=journey,turn=empire.cities[0].state.turn,city_found_turn=start,
                economy=empire.economy(),turns=trace,policy_state="missing verified starting civic and policy slots",
                t60_cities={c.id:dict(population=c.state.population,
                                      buildings=sorted(ext[c.id]["buildings"]),
                                      housing=ext[c.id]["housing"]) for c in empire.cities},
                full_v21=None,training_ready=False,
                limitations=["not a complete T1 start","no new territory growth, tech/civic, amenities or opponents",
                             "production queues chosen by baseline rules, not trained model",
                             "population thresholds only 1 through 3; no scoring/parity claim"])

def main():
    from headless_multicity_movement import journey
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    runs=Path(__file__).resolve().parent.parent/"runs"
    def read(name):
        return json.loads((runs/name).read_text("utf-8"))
    result=replay(read("native-fr3-two-city-t17-economy-01.json"),palace_rates(args.db),
                  read("headless-native-rules-with-movement.json"),journey(),
                  read("native-fr3-economy-01.json"))
    if result["turn"]!=60 or result["economy"]["city_count"]<2 or len(result["turns"])!=43:
        raise RuntimeError("Expected complete T17–T60 multi-city timeline")
    if args.output:
        with args.output.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=True,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ("turns","movement")},indent=2))

if __name__=="__main__":
    main()
