"""Rank separate headless opening policies, not native game weights or labels."""
import argparse
import copy
from dataclasses import asdict, dataclass, replace
from itertools import product
import json
import math
from pathlib import Path
import statistics
import sys

import headless_opening as sim


@dataclass(frozen=True)
class Weights:
    food:float
    production:float
    treasury:float
    reserve:int


BASELINE = Weights(1,2,.2,0)
BENEFIT_TICKS = 4


def synthetic_cases():
    """Frozen varied cases, with independent held-aside checks declared first."""
    cases=[]

    def add(name, split, design):
        row=copy.deepcopy(sim.demo_snapshot())
        row.update(map_id="synthetic-"+name)
        design(row)
        cases.append((name,split,sim.snapshot(row)))
    add("balanced","tune",lambda r:None)
    add("tight-wallet","tune",lambda r:r["city"].update(gold_stock=38))
    add("slow-growing-city","tune",lambda r:r["growth_thresholds"].update({"2":7,"3":10}))

    def weak_frontier(row):
        row["tiles"][-1]["yield"].update(food=1,production=1)
        row["tiles"][0]["improvement"].update(production=3)
        row["tiles"][1]["improvement"].update(food=2,production=1)
    add("strong-owned-work","tune",weak_frontier)

    def can_build_and_expand(row):
        row["city"].update(gold_stock=72,builder_charges=1)
        row["tiles"][-1].update(gold_cost=37)
        row["tiles"][-1]["yield"].update(food=4,production=1)
    add("existing-worker","check",can_build_and_expand)

    def save_for_builder(row):
        row["city"].update(gold_stock=120)
        row["tiles"][-1].update(gold_cost=70)
        row["tiles"][0]["improvement"].update(production=2)
    add("expensive-frontier","check",save_for_builder)
    return cases


def after_action(state,action):
    """Deterministic look-ahead only; no native effect or changed common simulator."""
    after,_=sim.step(state,action)
    return after


def yield_delta(before,after,w):
    return (w.food*(after.food-before.food)+w.production*(after.production-before.production)
            +w.treasury*(after.gold-before.gold))/1000


def select_action(state,w):
    best=(0,"hold")
    before,_=sim.total_yield(state)
    for action in sim.legal_actions(state):
        if action=="hold":
            continue
        risk_cost=0
        if action=="buy_builder":
            risk_cost=state.builder_price
        elif action.startswith("buy_tile:"):
            target=action.split(":",1)[1]
            risk_cost=next(t.cost for t in state.tiles if t.id==target)
        if risk_cost and state.treasury-risk_cost < w.reserve*1000:
            continue
        after=after_action(state,action)
        # Use the original population for the marginal effect; don't count a
        # food-driven population tick as immediate extra yield from an action.
        delta_state=replace(after,population=state.population)
        result,_=sim.total_yield(delta_state)
        benefit=BENEFIT_TICKS*yield_delta(before,result,w)
        if action=="buy_builder":
            # One tick to buy, then at most the next two known, legal owned
            # improvements, each retaining only the remaining benefit ticks.
            for remaining in (3,2):
                improvements=[]
                for change in sim.legal_actions(delta_state):
                    if change.startswith("improve:"):
                        projected=replace(after_action(delta_state,change),population=state.population)
                        gained,_=sim.total_yield(projected)
                        improvements.append((-yield_delta(result,gained,w),change,projected,gained))
                if not improvements or min(improvements)[0]>=0:
                    break
                loss,_,delta_state,result=min(improvements)
                benefit+=remaining*(-loss)
        advantage=benefit-w.treasury*risk_cost/1000
        if advantage>0 and (-advantage,action)<best:
            best=(-advantage,action)
    return best[1]


def evaluate(initial,w,turns):
    """All policies evaluated against the same metric; weights only choose actions."""
    state=initial
    production=food=spent=0
    min_treasury=initial.treasury
    immediate_purchase_floor=None
    actions=[]
    for _ in range(turns):
        action=select_action(state,w)
        start_treasury=state.treasury
        state,event=sim.step(state,action)
        cost=sim.amount(event["gold_spent"],"gold spent")
        if cost:
            floor=start_treasury-cost
            immediate_purchase_floor=floor if immediate_purchase_floor is None else min(floor,immediate_purchase_floor)
            min_treasury=min(min_treasury,floor)
        spent+=cost
        min_treasury=min(min_treasury,state.treasury)
        production+=sim.amount(event["yield_per_tick"]["production"],"production")
        food+=sim.amount(event["yield_per_tick"]["food"],"food")
        actions.append(action)
    deadline=initial.turn+turns
    completed=state.completed_turn
    # Fixed economic rubric, not the parameters being optimized or a native win score.
    score=(production+.5*food+.2*state.treasury)/1000+4*(state.population-initial.population)
    if completed is not None:
        score+=2*(deadline-completed+1)
    return dict(first_action=actions[0],score=round(score,4),
                project_completed_turn=completed,gold_stock=sim.units(state.treasury),
                gold_spent=sim.units(spent),min_gold_stock=sim.units(min_treasury),
                min_gold_after_purchase=(None if immediate_purchase_floor is None else
                                         sim.units(immediate_purchase_floor)),
                population=state.population,action_sequence=tuple(actions))


def weight_grid(food,production,treasury,reserve):
    weights=[]
    for f,p,t,r in product(dict.fromkeys(food),dict.fromkeys(production),
                           dict.fromkeys(treasury),dict.fromkeys(reserve)):
        if (not all(type(x) in (int,float) and math.isfinite(x) and 0<=x<=20 for x in (f,p,t))
            or f+p==0 or type(r) is not int or not 0<=r<=10000):
            raise ValueError("weights must be bounded nonnegative numbers, food or production positive; reserve 0..10000")
        weights.append(Weights(f,p,t,r))
        if len(weights)>216:
            raise ValueError("maximum 216 candidate weights")
    if not weights:
        raise ValueError("empty candidate grid")
    return weights


def sweep(cases,weights,turns):
    sim.int_field(turns,"turns",1,sim.MAX_TURNS)
    if not cases or not weights or not any(s=="tune" for _,s,_ in cases):
        raise ValueError("need cases, at least one tuning case, and candidate weights")
    if len(cases)>24 or len(weights)>216 or any(s not in ("tune","check") for _,s,_ in cases):
        raise ValueError("maximum 24 cases and 216 candidates; split must be tune/check")
    if len({n for n,_,_ in cases})!=len(cases):
        raise ValueError("case names must be unique")
    if len({st.fingerprint for _,_,st in cases})!=len(cases):
        raise ValueError("same snapshot cannot appear twice")
    tune_maps={(st.map_id,st.source) for _,s,st in cases if s=="tune"}
    check_maps={(st.map_id,st.source) for _,s,st in cases if s=="check"}
    tune_parents={st.parent_sha256 for _,s,st in cases if s=="tune" and st.parent_sha256}
    check_parents={st.parent_sha256 for _,s,st in cases if s=="check" and st.parent_sha256}
    if tune_maps & check_maps or tune_parents & check_parents:
        raise ValueError("same map or parent cannot be in both splits")
    refs={n:evaluate(st,BASELINE,turns) for n,_,st in cases}
    rows=[]
    options={n:{} for n,_,_ in cases}
    for w in weights:
        metrics={n:evaluate(st,w,turns) for n,_,st in cases}
        for n,report in metrics.items():
            options[n].setdefault(report["first_action"],[]).append(w)
        deltas={n:metrics[n]["score"]-refs[n]["score"] for n,_,_ in cases}
        tuned=[deltas[n] for n,s,_ in cases if s=="tune"]
        checked=[deltas[n] for n,s,_ in cases if s=="check"]
        rows.append(dict(weights=asdict(w),tune_mean_delta=round(statistics.mean(tuned),4),
                         check_mean_delta=round(statistics.mean(checked),4) if checked else None,
                         evaluation=metrics))
    # Hold-aside results do not pick the candidate. Include deterministic
    # tie-breaks uninfluenced by the check split.
    rows.sort(key=lambda r:(-r["tune_mean_delta"],tuple(r["weights"].values())))
    disagreement=[]
    for n,s,_ in cases:
        actions=options[n]
        if len(actions)>1:
            disagreement.append(dict(case=n,split=s,baseline_action=refs[n]["first_action"],
                                    alternatives={a:asdict(group[0]) for a,group in sorted(actions.items())}))
    return dict(schema="civ6-headless-weight-candidates-v1",simulation_only=True,
                policy_promotion=False,native_evidence_validated=False,
                objective="gross production + 0.5*gross food + 0.2*ending gold + 4*population gain + 2*timely completion ticks",
                ranking="mean delta from fixed baseline on tune only; check split diagnostics, not selected on",
                baseline=dict(weights=asdict(BASELINE),evaluation=refs),
                candidate_count=len(rows),turns=turns,
                top_tune_tie_count=sum(row["tune_mean_delta"]==rows[0]["tune_mean_delta"] for row in rows),
                cases=[dict(name=n,split=s,input_source=st.source,snapshot_sha256=st.fingerprint) for n,s,st in cases],
                candidates=rows,first_action_disagreements=disagreement)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tune-snapshot",type=Path,action="append",default=[])
    p.add_argument("--check-snapshot",type=Path,action="append",default=[])
    p.add_argument("--turns",type=int,default=12)
    p.add_argument("--food",type=float,nargs="+",default=[1,3])
    p.add_argument("--production",type=float,nargs="+",default=[1,3])
    p.add_argument("--treasury",type=float,nargs="+",default=[.05,.2])
    p.add_argument("--reserve",type=int,nargs="+",default=[0,25])
    p.add_argument("--top",type=int,default=3,help="display this many from the ranked table; no weights are saved")
    p.add_argument("--summary-only",action="store_true")
    args=p.parse_args()
    try:
        sim.int_field(args.top,"top",1,216)
        cases=[]
        if args.tune_snapshot or args.check_snapshot:
            for split,paths in (("tune",args.tune_snapshot),("check",args.check_snapshot)):
                for file in paths:
                    cases.append((file.stem,split,sim.read_snapshot(file)))
        else:
            cases=synthetic_cases()
        out=sweep(cases,weight_grid(args.food,args.production,args.treasury,args.reserve),args.turns)
        out["candidates"]=out["candidates"][:args.top]
        if args.summary_only:
            for candidate in out["candidates"]:
                del candidate["evaluation"]
        print(json.dumps(out,indent=2))
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
        print(f"Invalid headless sweep: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
