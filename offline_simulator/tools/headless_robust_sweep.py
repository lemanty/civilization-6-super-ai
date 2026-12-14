"""Prespecified grouped opening-policy sweep; all outcomes are surrogate-only."""
import argparse
import copy
import json
import statistics
import sys

import headless_opening as sim
import headless_weight_sweep as weights


TURN_BUDGET=16
PRESET_GRID=([.5,1,2,3,4],[.5,1,2,4],[.025,.12,.35],[0,15,35])


def scenarios():
    """Twenty-four distinct variants; declared by mechanism before running."""
    cases=[]
    family_by_case={}

    def add(family,i,split,design):
        case=f"{family}-{i+1:02d}"
        row=copy.deepcopy(sim.demo_snapshot())
        row["map_id"]="synthetic-robust-"+case
        design(row)
        cases.append((case,split,sim.snapshot(row)))
        family_by_case[case]=family

    for i,cash in enumerate((20,48,92,145)):
        def wallet(r,c=cash):
            r["city"]["gold_stock"]=c
            r["city"]["base_yield"]["gold"]=1.5
            r["tiles"][2]["gold_cost"]=30
        add("wallet-ladder",i,"tune",wallet)

    for i,(food,prod,cost) in enumerate(((4,0,30),(1,5,40),(2,3,55),(1,1,20))):
        def frontier(r,f=food,p=prod,c=cost):
            r["tiles"][2]["yield"].update(food=f,production=p)
            r["tiles"][2]["gold_cost"]=c
        add("frontier-food-vs-production",i,"tune",frontier)

    for i,(a,b,cost) in enumerate(((1,3,85),(3,1,100),(2,2,110),(4,0,125))):
        def infrastructure(r,f=a,p=b,c=cost):
            r["city"]["gold_stock"]=125
            r["builder_offer"]["gold_cost"]=c
            r["tiles"][0]["improvement"].update(food=f)
            r["tiles"][1]["improvement"].update(production=p)
            r["tiles"][2]["gold_cost"]=50
        add("builder-returns",i,"tune",infrastructure)

    for i,(pop,threshold,stock) in enumerate(((1,6,2),(2,6,2),(2,21,0),(3,10,1))):
        def growth(r,p=pop,g=threshold,s=stock):
            r["city"].update(population=p,food_stock=s,gold_stock=78)
            r["growth_thresholds"][str(p)]=g
            r["tiles"][2]["yield"].update(food=3,production=2)
        add("growth-pressure",i,"tune",growth)

    # These families are never included in rank/tie-break computations.
    for i,(cash,cost,charges) in enumerate(((43,42,1),(54,50,1),(65,32,1),(80,45,1))):
        def cliff(r,c=cash,p=cost,k=charges):
            r["city"].update(gold_stock=c,builder_charges=k)
            r["tiles"][2]["gold_cost"]=p
            r["tiles"][2]["yield"].update(food=4,production=1)
            r["tiles"].append(dict(id="d",owned=False,city_radius=3,safe=True,visible=True,
                                   buy_eligible=True,gold_cost=p+5,
                                   **{"yield":dict(food=1,production=4,gold=0)}))
        add("reserve-cliff-plus-choice",i,"check",cliff)

    for i,(a,b,housing) in enumerate(((4,0,30),(0,4,30),(4,0,10),(0,4,10))):
        def asymmetric(r,f=a,p=b,h=housing):
            r["city"].update(gold_stock=117,builder_charges=0)
            r["growth_thresholds"]["2"]=h
            r["tiles"][2]["yield"].update(food=2,production=3,gold=0)
            r["tiles"][2]["gold_cost"]=65
            r["tiles"][0]["improvement"].update(food=f,production=p)
            r["tiles"][1]["improvement"].update(food=0,production=1)
            r["tiles"].append(dict(id="d",owned=True,city_radius=2,safe=True,visible=True,
                                   buy_eligible=False,**{"yield":dict(food=1,production=1,gold=1),
                                                         "improvement":dict(food=1,production=1,gold=0)}))
        add("asymmetric-investment",i,"check",asymmetric)
    return cases,family_by_case


def avg(values):
    return round(statistics.mean(values),4) if values else None


def fold(pairs):
    base=[r["baseline"] for r in pairs]
    chosen=[r["candidate"] for r in pairs]
    complete=[r["finish_turn_delta"] for r in pairs if r["finish_turn_delta"] is not None]
    delta=[r["score_delta"] for r in pairs]
    return dict(n=len(pairs),mean_score_delta=avg(delta),
                wins=sum(d>0 for d in delta),ties=sum(d==0 for d in delta),
                losses=sum(d<0 for d in delta),
                baseline_completions=sum(r["project_completed_turn"] is not None for r in base),
                candidate_completions=sum(r["project_completed_turn"] is not None for r in chosen),
                completion_pairs=len(complete),mean_finish_turn_delta=avg(complete),
                mean_gold_spent_baseline=avg([r["gold_spent"] for r in base]),
                mean_gold_spent_candidate=avg([r["gold_spent"] for r in chosen]),
                mean_ending_gold_baseline=avg([r["gold_stock"] for r in base]),
                mean_ending_gold_candidate=avg([r["gold_stock"] for r in chosen]),
                worst_gold_during_rollout_baseline=min(r["min_gold_stock"] for r in base),
                worst_gold_during_rollout_candidate=min(r["min_gold_stock"] for r in chosen))


def report(include_grid=False):
    cases,families=scenarios()
    grid=weights.weight_grid(*PRESET_GRID)
    details=weights.sweep(cases,grid,TURN_BUDGET)
    ref=details["baseline"]["evaluation"]
    best=details["candidates"][0]
    chosen=best["evaluation"]
    pairs=[]
    for name,split,_state in cases:
        b,w=ref[name],chosen[name]
        bf,wf=b["project_completed_turn"],w["project_completed_turn"]
        path_a,path_b=b["action_sequence"],w["action_sequence"]
        first=next((dict(index=i,baseline=a,candidate=c) for i,(a,c) in
                    enumerate(zip(path_a,path_b,strict=True),1) if a!=c),None)
        pairs.append(dict(case=name,family=families[name],split=split,baseline=b,candidate=w,
                          first_different_action=first,score_delta=round(w["score"]-b["score"],4),
                          finish_turn_delta=None if bf is None or wf is None else wf-bf))
    by_split={s:fold([p for p in pairs if p["split"]==s]) for s in ("tune","check")}
    by_family={f:fold([p for p in pairs if p["family"]==f]) for f in families.values()}
    signatures={tuple(row["evaluation"][name]["action_sequence"] for name,_,_ in cases)
                for row in details["candidates"]}
    per_case_counts={n:len({row["evaluation"][n]["action_sequence"] for row in details["candidates"]})
                     for n,_,_ in cases}
    rank=[dict(weights=row["weights"],tune_mean_delta=row["tune_mean_delta"],
               check_mean_delta=row["check_mean_delta"]) for row in details["candidates"]]
    result=dict(schema="civ6-headless-grouped-sweep-v1",simulation_only=True,native_evidence_validated=False,
                policy_promotion=False,objective=details["objective"],ranking=details["ranking"],
                ranked_combos=len(grid)*len(cases),unique_weight_configurations=len(grid),
                unique_snapshots=len(cases),distinct_policy_trajectory_signatures=len(signatures),
                distinct_case_action_trajectories=sum(per_case_counts.values()),
                horizon=TURN_BUDGET,candidate_weights=best["weights"],baseline_weights=details["baseline"]["weights"],
                top_tune_tie_count=details["top_tune_tie_count"],metrics_by_split=by_split,
                metrics_by_family=by_family,first_action_disagreements=details["first_action_disagreements"],
                cases=details["cases"],ranked_candidates=rank,comparisons=pairs,
                candidate_status="diagnostic only; only grouped synthetic evidence")
    if include_grid:
        result["full_grid"]=[
            dict(candidate_rank=i,case=name,family=families[name],split=split,
                 **row["evaluation"][name])
            for i,row in enumerate(details["candidates"],1)
            for name,split,_state in cases
        ]
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    style=p.add_mutually_exclusive_group()
    style.add_argument("--summary-only",action="store_true",help="omit detailed ranking and trajectories")
    style.add_argument("--full-grid",action="store_true",help="include all 4,320 case rows with ranked configuration ids")
    args=p.parse_args()
    out=report(args.full_grid)
    if args.summary_only:
        del out["comparisons"]
        del out["ranked_candidates"]
        del out["cases"]
    print(json.dumps(out,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
