"""Predeclared gold-spending comparison on synthetic opening fixtures only."""
from dataclasses import replace
from pathlib import Path
from statistics import mean
import argparse
import json

from headless_robust_sweep import scenarios
from headless_development_iteration import fixture
from headless_score_v2 import run_case
from headless_weight_sweep import BASELINE

RESERVES=(0,25,50)


def experiment():
    rows=[]
    for name,split,raw in scenarios()[0]:
        initial,queue=fixture(raw)
        base=run_case(initial,queue,BASELINE)
        for reserve in RESERVES[1:]:
            new=run_case(initial,queue,replace(BASELINE,reserve=reserve))
            rows.append(dict(case=name,split=split,reserve=reserve,
                             partial_delta=round(new["score"]["points"]-base["score"]["points"],4),
                             first_settler_baseline=base["settler_turns"][0] if base["settler_turns"] else None,
                             first_settler_candidate=new["settler_turns"][0] if new["settler_turns"] else None))
    summary={}
    for reserve in RESERVES[1:]:
        checks={}
        for split in ("tune","check"):
            candidates=[r for r in rows if r["reserve"]==reserve and r["split"]==split]
            d=[r["partial_delta"] for r in candidates]
            complete=[r["first_settler_candidate"]-r["first_settler_baseline"] for r in candidates
                      if None not in (r["first_settler_candidate"],r["first_settler_baseline"])]
            checks[split]=dict(samples=len(d),mean_partial_delta=round(mean(d),4),
                               wins=sum(x>0 for x in d),ties=sum(x==0 for x in d),losses=sum(x<0 for x in d),
                               first_settler_delta=round(mean(complete),4) if complete else None,
                               comparable_milestones=len(complete))
        summary[str(reserve)]=checks
    return dict(scope="synthetic_single_city_screen_only",baseline_reserve=0,turn=60,
                variants=len(RESERVES),actual_simulations=len(rows)+len(rows)//2,
                full_t60_score=None,stop_target_reached=False,eligible_for_deployment=False,
                summary=summary,rows=rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    data=json.dumps(experiment(),indent=2,allow_nan=False)+"\n"
    if a.output:
        with a.output.open("x",encoding="utf-8") as f:
            f.write(data)
    print(data,end="")
