"""Replay verified FR3 T1–T6 production/growth as a mechanism witness.

Per-turn city production and food surplus are captured inputs, not predictions
from an offline tile model. No full-state equivalence or training claim.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import headless_opening as sim


def read(path):
    return [json.loads(x) for x in path.read_text(encoding="utf8").splitlines()]


def check(first,second):
    before=[r for r in first if r["stage"] in ("slinger_queued","turn_start") and r["turn"]<=4]
    if [r["turn"] for r in before]!=[1,2,3,4] or [r["stage"] for r in second]!=[
        "settled_slinger_completion","scout_queued","scout_one_tick"]:
        raise ValueError("incomplete or out-of-order native observations")
    complete,scout,after_scout=second
    if (complete["turn"],scout["turn"],after_scout["turn"],complete["slingers"],
        scout["scout_active"],after_scout["scout_active"])!=(5,5,6,1,True,True):
        raise ValueError("native branch diverged")
    if any(r["slinger_cost"]!=17 or r["city_production"]!=5 or not r["slinger_active"] for r in before):
        raise ValueError("not the controlled no-modifier production case")
    row=sim.demo_snapshot()
    start=before[0]
    row.update(map_id="fr3-production-witness",tiles=[],growth_thresholds={"1":7,"2":12})
    row["city"].update(turn=1,population=1,gold_stock=0,food_stock=start["food_stock"])
    row["project"].update(id="UNIT_SLINGER",production_cost=17,production_stock=0)
    state=sim.snapshot(row)
    results=[]
    carry=0
    for observed,next_obs in zip(before+[scout],before[1:]+[complete,after_scout],strict=True):
        at_start=observed["turn"]
        if at_start==5:
            state=replace(state,project="UNIT_SCOUT",project_cost=sim.amount(scout["scout_cost"],"scout cost"),
                          production=carry,completed_turn=None)
        # Effective city rates are external observations. Only the ledger,
        # population threshold transition and credit arithmetic are predicted.
        state=replace(state,city_base_yield=sim.Yield(
            sim.amount(observed["food_surplus"]+2*observed["population"],"gross food"),
            sim.amount(observed["city_production"],"city production"),0))
        state,event=sim.step(state,"hold")
        if state.turn!=next_obs["turn"]:
            raise ValueError("wrong game turn")
        if state.completed_turn==5:
            carry=sim.amount(event["gross_production_above_cost"],"first order excess")
        observed_progress=(next_obs["scout_progress"] if at_start==5 else
                           next_obs["slinger_cost"] if next_obs is complete and next_obs["slingers"]==1 else
                           next_obs["slinger_progress"])
        a=dict(population=state.population,food=sim.units(state.food),progress=sim.units(state.production),
               completed=state.completed_turn==state.turn)
        b=dict(population=next_obs["population"],food=next_obs["food_stock"],progress=observed_progress,
               completed=(at_start==4 and next_obs["slingers"]==1))
        results.append(dict(turn=state.turn,project=state.project,actual=b,computed=a,match=a==b))
    native_credit=after_scout["scout_progress"]-scout["scout_progress"]-scout["city_production"]
    return dict(turns=results,all_transitions_match=all(x["match"] for x in results) and
                sim.units(carry)==native_credit,production_carry_computed=sim.units(carry),
                production_carry_observed=native_credit,training_ready=False,
                scope="France 3 T1–T6; observed per-turn city input rates; no modifier stacking or full map replay")


def settler_diagnostic(rows):
    first=next(r for r in rows if r["stage"]=="first_settler_order")
    after=next(r for r in rows if r["stage"]=="next_settler_cost")
    index=rows.index(after)
    before=rows[index-1]
    first_tick=rows[rows.index(first)+1]
    if (after["turn"]!=before["turn"]+1 or before["settlers"]!=0 or after["settlers"]!=1 or
        not first["settler_active"] or not before["settler_active"] or not first_tick["settler_active"]):
        raise ValueError("unverified settler outcome")
    if before["stage"] != "settler_tick" or before["population"] != after["population"]+1:
        raise ValueError("need exactly one native population loss at completion")
    basket = before["food_stock"]
    predicted_food = basket + before["food_surplus"]
    changed_pop_candidate = basket + after["food_surplus"]
    # The post-turn net rate is evidence for diagnosis, not an input that the
    # simulator can see before choosing its worked plots or completing a unit.
    if not (0 <= predicted_food < before["food_threshold"]
            and 0 <= changed_pop_candidate < after["food_threshold"]):
        raise ValueError("growth-crossing or deficit case requires separate comparison")
    return dict(first_settler_quote=first["settler_cost"],next_settler_quote=after["settler_cost"],
                completed_turn=after["turn"],population_before=before["population"],
                population_after=after["population"],prior_scout_overflow=
                first_tick["settler_progress"]-first["settler_progress"]-first["city_production"],
                simulator_pre_action_food_prediction=predicted_food,
                engine_food_after_completion=after["food_stock"],
                food_ordering_mismatch=predicted_food!=after["food_stock"],
                food_diagnostic=dict(basket_before=basket,
                    old_population_surplus=before["food_surplus"],
                    new_population_surplus_observed=after["food_surplus"],
                    predicted_using_observed_new_rate=changed_pop_candidate,
                    matches_using_observed_new_rate=changed_pop_candidate==after["food_stock"],
                    independent_prediction=False,
                    causal_limit="no same-turn worked-plot or modifier readback"),
                simulator_training_gate_passed=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("start",type=Path)
    p.add_argument("end",type=Path)
    p.add_argument("--settler",type=Path)
    args=p.parse_args()
    result=check(read(args.start),read(args.end))
    if args.settler is not None:
        result["settler_diagnostic"]=settler_diagnostic(read(args.settler))
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result["all_transitions_match"] else 1


if __name__=="__main__":
    raise SystemExit(main())
