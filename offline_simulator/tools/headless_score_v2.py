"""Score the V2.1 rubric; rerun frozen policies without touching model weights."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

import headless_campaign as campaign


VERSION = "opening-development-v2.1"
RATES = dict(net_food_per_turn=15,production_per_turn=18,science_per_turn=9.25,
             culture_per_turn=9.25,faith_per_turn=9,net_gold_per_turn=13.5)
REFERENCE = dict(net_food_per_turn=10,production_per_turn=30,science_per_turn=20,
                 culture_per_turn=15,faith_per_turn=10,net_gold_per_turn=15)
INCOME_CAP = 76
OTHER = dict(technologies=(4,15),civics=(4,10),land_tiles=(6,40),capital_held=(10,1))
ECONOMY_SCOPE = ("net_food_per_turn","production_per_turn","net_gold_per_turn","land_tiles")


def evaluate(raw, *, allow_partial=False):
    required = RATES.keys() | OTHER.keys()
    if not raw or not raw.keys() <= required or (not allow_partial and raw.keys()!=required):
        raise ValueError("missing or unexpected V2.1 fields")
    if any(type(v) not in (int,float) for v in raw.values()):
        raise ValueError("score inputs must be explicit finite numbers")
    values = {k:F(str(v)) for k,v in raw.items()}
    for k,v in values.items():
        if (k not in ("net_food_per_turn","net_gold_per_turn") and v<0 or
            k in OTHER and (v.denominator!=1 or k=="capital_held" and v not in (0,1))):
            raise ValueError("invalid score input: "+k)
    coeff = {k:F(str(v)) for k,v in RATES.items()}
    active = coeff.keys() & values.keys()
    cap = INCOME_CAP*sum((coeff[k] for k in active),F(0))/sum(coeff.values())
    ref = sum((coeff[k]*REFERENCE[k] for k in active),F(0))
    basket = sum((coeff[k]*values[k] for k in active),F(0))
    parts = {}
    if active:
        # Do not clip individual deficits. The same curve applies after
        # summation, so the relative exchange rates stay exact.
        parts["income"] = cap*max(0,basket)/(ref+max(0,basket))
    for k,(weight,scale) in OTHER.items():
        if k in values:
            x=values[k]
            cap+=weight
            parts[k]=weight*x if k=="capital_held" else weight*x/(scale+x)
    return dict(version=VERSION, complete=raw.keys()==required, missing=sorted(required-raw.keys()),
                raw=dict(raw), provisional_reference=True, weighted_income=float(basket),
                components={k:round(float(v),4) for k,v in parts.items()},
                points=round(float(sum(parts.values())),4), scoring_ceiling=round(float(cap),4))


def run_case(state,projects,w,*,first_growth=8):
    from headless_weight_sweep import select_action
    if first_growth is not None:
        state=campaign.with_synthetic_growth(state, first=first_growth)
    run = campaign.campaign(state,projects,60,"fixed-baseline",require_growth=first_growth is not None,
                            selector=lambda s,_:select_action(s,w))
    end=run["end_state"]
    # Explicitly land-only, no untracked tile acquisitions and zero maintenance
    # in these fixtures. Do not impute unsupported research, faith or defense.
    measures=dict(net_food_per_turn=end["net_food_per_turn"],production_per_turn=end["production_per_turn"],
                  net_gold_per_turn=end["gold_per_turn"],land_tiles=1+end["tracked_owned_tiles"])
    assert tuple(measures)==ECONOMY_SCOPE
    return dict(score=evaluate(measures,allow_partial=True), population=end["population"],
                production_scope="single_simulated_city", cities_simulated=1,
                founded_cities_from_settlers=0, empire_production_per_turn=None,
                waiting_for_population=end["waiting_for_population_ticks"],
                settler_turns=[m["completed_turn"] for m in run["milestones"] if m["project"]=="UNIT_SETTLER"])


def report():
    from headless_development_iteration import fixture
    from headless_robust_sweep import scenarios
    from headless_weight_sweep import BASELINE, Weights
    last_candidate = Weights(3,2,.35,0)
    start=perf_counter()
    cases,_=scenarios()
    rows=[]
    for name,split,raw in cases:
        state,projects=fixture(raw)
        a,b=(run_case(state,projects,w) for w in (BASELINE,last_candidate))
        rows.append(dict(case=name,split=split,baseline=a,candidate=b,
                         delta=round(b["score"]["points"]-a["score"]["points"],4)))
    def summarize(selected):
        ds=[r["delta"] for r in selected]
        result=dict(scenarios=len(ds),baseline_mean=round(mean(r["baseline"]["score"]["points"] for r in selected),4),
                    candidate_mean=round(mean(r["candidate"]["score"]["points"] for r in selected),4),
                    delta=round(mean(ds),4),wins=sum(x>0 for x in ds),ties=sum(x==0 for x in ds),losses=sum(x<0 for x in ds))
        for p in ("baseline","candidate"):
            best=max(selected,key=lambda r:r[p]["score"]["points"])
            result[p+"_best"]=dict(case=best["case"],points=best[p]["score"]["points"])
        return result
    return dict(version=VERSION,simulation_only=True,full_scores=0,turns=60,rollouts=2*len(rows),
                synthetic_first_growth_food=8,training_grade=False,
                production_scope="single_simulated_city", empire_production_supported=False,
                policy_retuned=False,current_weights_replaced=False,weight_ratios=RATES,
                income_complete_ceiling=INCOME_CAP,reference=REFERENCE,other_weights=OTHER,
                compute_seconds=round(perf_counter()-start,4),
                all=summarize(rows),prior_holdout=summarize([r for r in rows if r["split"]=="check"]), cases=rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",type=Path)
    ap.add_argument("--require-empire",action="store_true",
                    help="reject this benchmark when an empire-wide result is required")
    args=ap.parse_args()
    if args.require_empire:
        ap.error("this single-city harness cannot score an empire: settlers do not found cities")
    doc=json.dumps(report(),indent=2,allow_nan=False)
    if args.output:
        with args.output.open("x",encoding="utf8") as f:
            f.write(doc+"\n")
    print(doc)


if __name__=="__main__":
    main()
