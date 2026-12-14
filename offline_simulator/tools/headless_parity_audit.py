"""Reproducible opening audit: synthetic regression, isolated expansion, native endpoint evidence."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from statistics import mean

import headless_campaign as campaign
from headless_development_iteration import fixture
import headless_opening as economy
import headless_score_v2 as rubric
import headless_settlement as settlement
from headless_six_map_screen import ARCHIVE, OLD_MAPS
from headless_robust_sweep import scenarios
from headless_unit_env import UnitEnv, run_external
from headless_weight_sweep import select_action


def growth_check():
    cases,_ = scenarios()
    data=[]
    for first in (None,6,8,10):
        branches=[]
        for name,_,raw in cases:
            state,jobs=fixture(raw)
            run=rubric.run_case(state,jobs,rubric.BASELINE,first_growth=first)
            branches.append(dict(case=name,population=run["population"],settlers=run["settler_turns"],
                                 blocked=run["waiting_for_population"],
                                 production=run["score"]["raw"]["production_per_turn"]))
        data.append(dict(first_growth_food_hypothesis=first,
                         average_production=round(mean(x["production"] for x in branches),4),
                         max_wait=max(x["blocked"] for x in branches),
                         low_wallet=branches[0]))
    return data


def child_snapshot(turn):
    row=economy.demo_snapshot()
    row["map_id"]="synthetic-four-hex-route"
    row["city"].update(turn=turn,population=1,gold_stock=0,food_stock=0)
    row["tiles"]=row["tiles"][:2]
    # The city's owned plots are an explicitly disjoint synthetic fixture.
    # This is not generated from the route graph or projected onto a native map.
    return campaign.with_synthetic_growth(economy.snapshot(row))


def expansion(actions, *, end_turn=60):
    """Two-city synthetic integration probe. Caller picks every settler action."""
    cases,_=scenarios()
    capital,jobs=fixture(cases[0][2])
    cap=campaign.campaign(campaign.with_synthetic_growth(capital),jobs,end_turn,"fixed-baseline",
                          require_growth=True,selector=lambda state,_:select_action(state,rubric.BASELINE))
    settlers=[m["completed_turn"] for m in cap["milestones"] if m["project"]=="UNIT_SETTLER"]
    out=dict(simulation_only=True,source="explicit synthetic disjoint-city fixture",
             supported_settlers=1,first_settler_turn=settlers[0] if settlers else None,city_count=1,
             second_city_founded=None,second_city_yield_ticks=0,second_city_t60_production=0,
             capital_t60_production=cap["end_state"]["production_per_turn"],
             combined_t60_production=cap["end_state"]["production_per_turn"],movement_actions=[])
    if not settlers:
        return out
    row=settlement.demo()
    row.update(start_turn=settlers[0],last_turn=min(settlers[0]+7,end_turn))
    res=run_external(UnitEnv.from_row(row),actions)
    out["movement_actions"]=res["decisions"]
    if res["outcome"]!="city_founded":
        return out
    founded=res["end"]["turn"]
    child=child_snapshot(founded)
    for _ in range(end_turn-founded):
        child,_=economy.step(child,"hold")
    prod=economy.units(economy.total_yield(child)[0].production)
    out.update(city_count=2,second_city_founded=founded,second_city_yield_ticks=end_turn-founded,
               second_city_t60_production=prod,combined_t60_production=out["capital_t60_production"]+prod,
               child_population=child.population)
    return out


def archived_pairs(archive):
    """Filter exact existing archive plan and save identity; do not infer paths."""
    manifest={r["slot"]:r["sha"].upper() for r in json.loads((archive/"maps.json").read_text(encoding="utf8"))}
    groups={}
    for line in (archive/"settler_pairs.jsonl").read_text(encoding="utf8").splitlines():
        e=json.loads(line)
        if (e.get("stage")!="endpoint" or e.get("plan")!="2ddbb2acb212cce9" or
            e.get("slot") not in OLD_MAPS or e.get("arm") not in ("baseline","challenger")):
            continue
        slot=e["slot"]
        if e["sha"].upper()!=manifest[slot]:
            raise ValueError("native save fingerprint mismatch")
        group=groups.setdefault(slot,{})
        if e["arm"] in group:
            raise ValueError("duplicate measurements are not independent")
        group[e["arm"]]=dict(settler_turn=e["settler_turn"],founding_turn=e["second_city_turn"],
                             cities_t60=e["cities"],production_t60=e["development"]["raw"]["production_per_turn"])
    return {s:r for s,r in groups.items() if set(r)=={"baseline","challenger"}}


def report(archive=ARCHIVE):
    route=("MOVE_D0","MOVE_D0","WAIT","MOVE_D0","WAIT","MOVE_D0","FOUND")
    pairs=archived_pairs(archive)
    return dict(schema="civ6-headless-parity-audit-v1",native_endpoint_pairs=pairs,
                matched_native_action_pairs=0, model_training_ready=False,
                blockers=["no original same-initial-state state/action replay with full per-turn yields",
                          "second-city map/ownership/yields integration is synthetic and limited to one extra city",
                          "six yields and era/faith do not share the campaign loop"],
                growth_sensitivity=growth_check(),
                two_city_probe=expansion(route),no_founding_control=expansion(route[:-1]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,default=ARCHIVE)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    doc=json.dumps(report(args.archive),indent=2,allow_nan=False)
    if args.output:
        with args.output.open("x",encoding="utf8") as f:
            f.write(doc+"\n")
    print(doc)


if __name__=="__main__":
    main()
