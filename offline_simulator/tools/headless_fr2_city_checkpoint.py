"""Replay city-ledger intervals without waiting for a full map rollout.

Observed gross yields are inputs, not predictions or proof of plot selection.
No hidden map, production queue, tech progress or future balance enters the step.
"""
import argparse
from decimal import Decimal
import json
from pathlib import Path

from headless_fr2_expansion_witness import MAP_ID, PARENT, need
from headless_multicity_bridge import City, Empire
from headless_multicity_rules import CityRates
import headless_opening as sim

INTERVALS = (
    ("capital", "river", "T1_after_found", "T2_before_river", 1, 1),
    ("two_city", "second_city", "second_city_founded", "first_two_city_tick", 16, 2),
)


def row_map(point):
    cities = point["cities"]
    need(all(type(c) is list and len(c) == 10 for c in cities), "invalid native city row")
    by_id = {c[0]:c for c in cities}
    need(len(by_id) == len(cities), "duplicate native city")
    return by_id


def start_city(row, turn):
    ident,x,y,pop,food,prod,gold,stock,_,_ = row
    need(type(ident) is int and ident >= 0 and all(type(k) is int and k >= 0 for k in (x,y)),
         "invalid native city identity")
    state = sim.snapshot(dict(schema=sim.SCHEMA, source="captured", map_id=MAP_ID,
        parent_sha256=PARENT, ruleset="RULESET_EXPANSION_2",game_speed="GAMESPEED_ONLINE",
        city=dict(turn=turn,population=pop,gold_stock=0,food_stock=stock,production_stock=0,
                  builder_charges=0,base_yield=dict(food=food,production=prod,gold=gold)),
        builder_offer=dict(eligible=False,gold_cost=1,charges=1),
        growth_thresholds={},tiles=[],project=None))
    return City(str(ident),f"{x}_{y}",state)


def run(archive, catalog):
    need(archive.get("save_sha256") == PARENT, "not the pinned France 2 source")
    reports = {}
    for label, log, begin, end, turn, count in INTERVALS:
        records = archive["logs"][log]["rows"]
        spans = [[i for i,row in enumerate(records) if row["stage"] == s] for s in (begin,end)]
        need(all(len(index) == 1 for index in spans), "missing or duplicate native boundary")
        i,j = spans[0][0],spans[1][0]
        first,last = records[i]["data"], records[j]["data"]
        need(i+1 == j and (first["turn"],last["turn"]) == (turn,turn+1), "not one paired native tick")
        old,new = row_map(first),row_map(last)
        need(len(old) == count and old.keys() == new.keys()
             and all(before[:4] == new[k][:4] for k,before in old.items())
             and all(u[1] != "UNIT_SETTLER" for u in first["units"]+last["units"]),
             "city identity, population or founding scope changed")
        cities = tuple(start_city(row,turn) for row in old.values())
        empire = Empire(cities,sim.amount(first["gold"],"native initial treasury"))
        actions = {c.id:"hold" for c in cities}
        probes = []
        # Housing is swept to diagnose the discrepancy, never fitted.
        for extra in (2,1,0,-5):
            rates = {c.id:CityRates(catalog,max(0,c.state.population+extra)) for c in cities}
            after,events = empire.tick(actions,rates)
            probes.append((extra,after,events))
        _, after, events = probes[0]
        treasury = sim.units(after.treasury)
        city_reports = []
        for ident,row in old.items():
            actual = Decimal(str(new[ident][7]))
            candidates = sorted({ev[str(ident)]["food_stock"] for _,_,ev in probes})
            primary = events[str(ident)]["food_stock"]
            city_reports.append(dict(city=row[1:3], gross_yields_input=row[4:7],
                native_food_stock=float(actual), no_housing_penalty_food_stock=primary,
                housing_only_candidates=candidates,
                housing_only_matches=actual in {Decimal(str(v)) for v in candidates},
                no_housing_penalty_error=float(Decimal(str(primary))-actual)))
        reports[label] = dict(from_turn=turn,to_turn=after.cities[0].state.turn,city_count=len(cities),
            simulated_treasury=treasury,native_treasury=last["gold"],treasury_matches=treasury==last["gold"],
            cities=city_reports)
    return dict(mode="native checkpoint ledger replay; measured gross rates are inputs",
                autonomous=False, full_rollout=False, training_ready=False, intervals=reports)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("rules",type=Path)
    args=parser.parse_args()
    print(json.dumps(run(*(json.loads(p.read_text("utf-8-sig")) for p in (args.archive,args.rules))),indent=2))
