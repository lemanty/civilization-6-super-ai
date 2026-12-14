"""FR3 T17–T18 replay: independent child yields, measured capital start rates."""
import argparse
from dataclasses import replace
from decimal import Decimal
import json
from pathlib import Path
import sqlite3

import headless_opening as sim
from headless_catalog_campaign import exact_scaled, housing_multiplier
from headless_multicity_bridge import City, Empire


class Growth:
    def __init__(self, housing):
        self.housing = housing

    def growth(self, state, surplus):
        return exact_scaled(surplus, housing_multiplier(state.population, self.housing))

    def production(self, state, base):
        return base


def palace_rates(path):
    """Read the installed database without writing or contacting the game."""
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    with sqlite3.connect(uri, uri=True) as conn:
        rows = conn.execute("SELECT YieldType, YieldChange FROM Building_YieldChanges "
                            "WHERE BuildingType='BUILDING_PALACE'").fetchall()
    rates = dict(rows)
    if len(rows) != len(rates) or set(rates) != {
            "YIELD_PRODUCTION", "YIELD_GOLD", "YIELD_SCIENCE", "YIELD_CULTURE"
    } or any(type(value) is not int for value in rates.values()):
        raise ValueError("unexpected Palace yield rules")
    return rates


def replay(economy, edge, palace=None):
    capital, child = "65536", "131073"
    ids = {capital, child}
    phases = {}
    for stage in ("queued", "after"):
        rows, = [r["native"] for r in edge if r["stage"] == stage]
        phases[stage] = {r[1]: r for r in (row.split("|") for row in rows.split(";"))}
        if set(phases[stage]) != ids or any(len(r) != 14 for r in phases[stage].values()):
            raise ValueError("incomplete FR3 city boundary")
    starts, ends = (phases[s] for s in ("queued", "after"))
    plots = {key: [] for key in ids}
    cities = {}
    for row in economy["native"]:
        fields = row.split("|")
        if fields[0] == "plot":
            plots[fields[1]].append(fields)
        elif fields[0] == "city":
            cities[fields[2]] = fields
    if any(int(starts[k][0]) != 17 or int(ends[k][0]) != 18
           or starts[k][:10] != cities[k][1:11] or starts[k][10:] !=
           (["1", "17", "15", "1558890441"] if k == capital else ["1", "17", "0", "1558890441"])
           for k in ids):
        raise ValueError("not the controlled FR3 T17–T18 Slinger boundary")

    def yield_from(p):
        return dict(zip(("food", "production", "gold"), map(int, p[6:9]), strict=True))

    def initial(key, measured):
        row = sim.demo_snapshot()
        row["map_id"] = "FR3"
        template = row["tiles"][0]
        center, = [p for p in plots[key] if p[10] == "0"]
        assert center[2] == ("2584" if key == capital else "2879")
        row["tiles"] = [] if measured else [
            dict(template, id=p[2], owned=True, improvement=None, **{"yield": yield_from(p)})
            for p in plots[key] if p is not center
        ]
        s = starts[key]
        base = (dict(food=int(s[5])+2*int(s[2]), production=int(s[8]), gold=int(s[9]))
                if measured else yield_from(center))
        row["city"].update(turn=17, population=int(s[2]), food_stock=int(s[3]),
                           gold_stock=0, production_stock=int(s[12]), base_yield=base)
        row["growth_thresholds"] = {s[2]: int(s[4])}
        row["project"] = dict(id="UNIT_SLINGER", production_cost=17)
        return City(key, center[2], sim.snapshot(row))

    capital_raw = initial(capital, False)
    raw_yield, raw_workers = sim.total_yield(capital_raw.state)
    native_capital_raw_production = sum(
        int(p[7]) for p in plots[capital] if p[9] == "1")
    empire = Empire((initial(capital, True), initial(child, False)), 0)
    after, events = empire.tick(dict.fromkeys(ids, "hold"),
                               {capital: Growth(int(starts[capital][6])), child: Growth(int(starts[child][6]))})
    child_workers=tuple(p[2] for p in plots[child] if p[9:11]==["1","1"])
    if len(child_workers)!=int(starts[child][2]):
        raise ValueError("child observed citizen allocation is incomplete")
    _, replay_events=empire.tick(dict.fromkeys(ids,"hold"),
                                 {k: Growth(int(starts[k][6])) for k in ids},
                                 worked_overrides={child:child_workers})
    child_pair={label:{k:evt[k] for k in ("worked","yield_per_tick","food_stock","production_stock")}
                for label,evt in (("greedy",events[child]),("observed_replay",replay_events[child]))}
    comparisons = {}
    for city in after.cities:
        end = ends[city.id]
        e = events[city.id]
        actual = [e["population"], e["food_stock"],
                  0 if e["project_completed_turn"] else e["production_stock"]]
        actual.append(bool(e["project_completed_turn"]))
        expected = [int(end[2]), float(Decimal(end[3])), int(end[12]), end[13] == "0"]
        comparisons[city.id] = dict(computed=actual, native=expected, match=actual == expected,
                                    worked=e["worked"], production_applied=e["project_production_applied"],
                                    native_worked=[p[2] for p in plots[city.id] if p[9:11] == ["1", "1"]])
    result = dict(cities=comparisons, t17_aggregate=empire.economy(), child_worker_pair=child_pair,
                capital_tile_only=dict(worked=raw_workers, production=sim.units(raw_yield.production),
                                       production_with_native_workers=native_capital_raw_production,
                                       native_effective_production=int(starts[capital][8])),
                t18_native_aggregate=dict(production=sum(int(r[8]) for r in ends.values()),
                                         net_food=sum(int(r[5]) for r in ends.values())),
                all_ledger_transitions_match=all(v["match"] for v in comparisons.values()),
                independent_capital_economy=False, training_ready=False,
                scope="Default capital uses measured rates; optional Palace variant predicts T17 food/production/gold from tiles and building. T18 native rates are comparisons only.")
    if palace is not None:
        # Test the Palace explanation using native worker inputs, not measured city yields.
        workers = {k: tuple(p[2] for p in plots[k] if p[9:11] == ["1", "1"]) for k in ids}
        base = capital_raw.state.city_base_yield
        cap = replace(capital_raw, state=replace(capital_raw.state, city_base_yield=sim.Yield(
            base.food, base.production + sim.amount(palace["YIELD_PRODUCTION"], "Palace production"),
            base.gold + sim.amount(palace["YIELD_GOLD"], "Palace gold"))))
        derived = Empire((cap, initial(child, False)), 0)
        _, steps = derived.tick(dict.fromkeys(ids, "hold"),
                                {k: Growth(int(starts[k][6])) for k in ids},
                                worked_overrides=workers)
        variants = {}
        for k in sorted(ids):
            e = steps[k]
            yields = e["yield_per_tick"]
            computed = [yields["food"] - 2 * int(starts[k][2]), yields["production"], yields["gold"]]
            native = [int(starts[k][j]) for j in (5, 8, 9)]
            ledger = [e["population"], e["food_stock"],
                      0 if e["project_completed_turn"] else e["production_stock"],
                      bool(e["project_completed_turn"])]
            variants[k] = dict(t17_computed=computed, t17_native=native, rates_match=computed == native,
                               t18_ledger=ledger, ledger_matches=ledger == comparisons[k]["native"])
        result["palace_variant"] = dict(city_results=variants, order=["net_food", "production", "gross_gold"],
                                        building_presence_assumed_for_observed_capital=True,
                                        native_worked_plots_replayed=True, database_rates=palace)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("economy", type=Path)
    p.add_argument("edge", type=Path)
    p.add_argument("--gameplay-db", type=Path)
    args = p.parse_args()
    result = replay(json.loads(args.economy.read_text(encoding="utf-8")),
                    [json.loads(line) for line in args.edge.read_text(encoding="utf-8").splitlines()],
                    palace_rates(args.gameplay_db) if args.gameplay_db else None)
    print(json.dumps(result, indent=2))
    palace_pass = all(v["rates_match"] and v["ledger_matches"]
                      for v in result.get("palace_variant", {}).get("city_results", {}).values())
    raise SystemExit(0 if result["all_ledger_transitions_match"] and palace_pass else 1)
