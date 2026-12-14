"""Freeze the next citizen-assignment candidate from development-map pairs only."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path

from headless_score_v2 import evaluate
from headless_six_map_screen import ARCHIVE, OLD_MAPS
from headless_t60_score_audit import COMMON
from headless_transfer_gate import HELD_OUT

ARMS=("baseline","challenger")


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def select(root=ARCHIVE):
    manifest=json.loads((root/"maps.json").read_text(encoding="utf-8"))
    saves={r["slot"]:r["sha"].upper() for r in manifest}
    plan=json.loads((root/"settler_screen.json").read_text(encoding="utf-8"))
    plan_body={k:v for k,v in plan.items() if k!="id"}
    if plan["version"]!=1 or plan["id"]!=hashlib.sha256(
            json.dumps(plan_body,sort_keys=True).encode()).hexdigest()[:16]:
        raise ValueError("historical plan fingerprint differs")
    selected={}
    for job in plan["jobs"]:
        slot=job["slot"]
        if slot in HELD_OUT or slot not in OLD_MAPS or not job["selected"]:
            continue
        if job["map_id"]!=OLD_MAPS[slot] or job["sha"].upper()!=saves[slot] or slot in selected:
            raise ValueError("invalid original development map identity")
        selected[slot]=job
    endpoints={}
    with (root/"settler_pairs.jsonl").open(encoding="utf-8") as log:
        for line in log:
            row=json.loads(line)
            slot=row.get("slot")
            if slot not in selected or row.get("plan")!=plan["id"] or row.get("stage")!="endpoint":
                continue
            arm=row.get("arm")
            if row["sha"].upper()!=saves[slot] or row.get("turn",60)!=60 or arm not in ARMS:
                raise ValueError("incomparable endpoint")
            key=slot,arm
            if key in endpoints:
                raise ValueError("duplicate development-map trial")
            raw=row["development"]["raw"]
            values={k:raw[k] for k in COMMON}
            points=evaluate(values,allow_partial=True)["points"]
            milestones=(row["settler_turn"],row["second_city_turn"])
            if any(type(t) is not int for t in milestones) or not 1<=milestones[0]<=milestones[1]<=60:
                raise ValueError("invalid milestones")
            endpoints[key]=dict(points=points,settler_turn=milestones[0],second_city_turn=milestones[1],
                                production=values["production_per_turn"],capital_held=values["capital_held"],
                                cities=row["cities"])
    if len(selected)<3 or any((s,a) not in endpoints for s in selected for a in ARMS):
        raise ValueError("at least three complete development pairs required")

    def delta(slot,key):
        return Fraction(str(endpoints[slot,"challenger"][key]))-Fraction(str(endpoints[slot,"baseline"][key]))

    slots=sorted(selected)
    deltas={s:delta(s,"points") for s in slots}
    # Require support after withholding any one development map.
    positive=all(sum(deltas[t] for t in slots if t!=s)>0 for s in slots)
    retained=all(endpoints[s,"challenger"]["capital_held"]>=endpoints[s,"baseline"]["capital_held"] for s in slots)
    win=all(delta(s,"second_city_turn")<0 for s in slots)
    contract=dict(baseline="keep_food_first_fixed",candidate="food_first_then_production_at_population_2",
                  release_locks_at_first_settler=True,training_slots=slots,
                  heldout_results_used=False,historical_plan_id=plan["id"])
    return dict(source="archived_native_development_pairs",turn=60,partial_ceiling=75.3514,
                full_v21_mean=None,stop_target_reached=False,
                baseline_mean=float(sum(Fraction(str(endpoints[s,"baseline"]["points"])) for s in slots)/len(slots)),
                candidate_mean=float(sum(Fraction(str(endpoints[s,"challenger"]["points"])) for s in slots)/len(slots)),
                delta_mean=float(sum(deltas.values())/len(slots)),
                earlier_city_average_turns=-float(sum(delta(s,"second_city_turn") for s in slots)/len(slots)),
                recommend_fresh_paired_validation=positive and retained and win,
                contract=contract,contract_sha256=digest(contract),
                frozen_development_actions={s:{a:selected[s][a] for a in ARMS} for s in slots},
                maps={s:{a:endpoints[s,a] for a in ARMS} for s in slots})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    data=json.dumps(select(),indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:
        with args.output.open("x",encoding="utf-8") as f:
            f.write(data)
    print(data,end="")
