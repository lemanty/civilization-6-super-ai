"""Offline T60 policy selection using the original opening-development-v1 rubric."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

import headless_campaign as campaign
import headless_opening as sim
from headless_robust_sweep import PRESET_GRID, scenarios
from headless_six_map_screen import ARCHIVE, OLD_MAPS
from headless_weight_sweep import BASELINE, select_action, weight_grid
from opening_score import RULES, component_points, score


MODELED = ("production_per_turn", "net_gold_per_turn", "treasury", "land_tiles", "population")
OLD_MODES = ("heuristic", "in_place", "explore")


def replay_archive(archive):
    """Train a group-specific categorical policy on logged actions; no native rollout."""
    expected = {e["slot"]: e["sha"].upper() for e in
                json.loads((archive/"maps.json").read_text(encoding="utf8"))}
    if not OLD_MAPS.keys() <= expected.keys():
        raise ValueError("original map manifest incomplete")
    rows = {}
    for line in (archive/"events.jsonl").read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        slot, mode = row.get("slot"), row.get("mode")
        if row["stage"] != "endpoint" or slot not in OLD_MAPS or mode not in (*OLD_MODES, "learned"):
            continue
        group = slot[5:7]
        if (row.get("group") != group or row.get("protocol") != {"FR":2, "JP":3}[group]
                or row.get("expansion_policy") != 1 or row["map_id"] != OLD_MAPS[slot]
                or row["sha"].upper() != expected[slot]):
            continue
        saved = row["development"]
        computed = score(saved["raw"])
        if (computed["version"],computed["total"]) != (saved["version"],saved["total"]):
            raise ValueError("archived endpoint score mismatch")
        item = dict(total=computed["total"], capital_held=bool(saved["raw"]["capital_held"]),
                    religion_founded=None if not row.get("religion") else row["religion"]["religion_id"]>0,
                    time=row["time"])
        rows.setdefault((slot,mode),[]).append(item)
    def summary(slot,mode):
        samples = rows.get((slot,mode), [])
        if not samples:
            return None
        return dict(mean=round(mean(e["total"] for e in samples),4), samples=samples)
    groups = {}
    for group in ("FR","JP"):
        slots = sorted(s for s in OLD_MAPS if s.startswith("RL60_"+group))
        train, check = slots[:2], slots[2]
        # Avoid rewarding policies with missing results on a tune map. Score
        # each training map equally. Resolve ties in favor of the older default.
        fit = {}
        for mode in OLD_MODES:
            logs = [summary(slot,mode) for slot in train]
            if all(logs):
                fit[mode] = round(mean(e["mean"] for e in logs),4)
        if not fit:
            raise ValueError("no covered archived action for "+group)
        chosen = max(fit,key=fit.get)
        held = {m:summary(check,m) for m in (*OLD_MODES,"learned")}
        base, selected = held["heuristic"], held[chosen]
        groups[group] = dict(training_maps=train, heldout_map=check, scores_train=fit,
                             chosen_logged_action=chosen, heldout_results=held,
                             delta_vs_heuristic=round(selected["mean"]-base["mean"],2)
                             if base and selected else None)
    return dict(endpoint_rows=sum(map(len,rows.values())), groups=groups,
                excluded_legacy_or_other_protocol=True, missing_not_imputed=True,
                policy_scope="categorical opening choice, only on previously logged native branches")


def fixture(raw):
    raw = replace(raw, turn=0, population=max(2,raw.population))
    queue=dict(schema=campaign.SCHEMA,projects=[
        dict(id=raw.project,production_cost=sim.units(raw.project_cost),minimum_population=2,population_cost=1),
        dict(id="UNIT_BUILDER",production_cost=25,builder_charges=3),
        dict(id="BUILDING_GRANARY",production_cost=32,base_yield_add=dict(food=1,production=0,gold=0)),
        dict(id="UNIT_SETTLER",production_cost=48,minimum_population=2,population_cost=1),
        dict(id="UNIT_TRADER",production_cost=48),
        dict(id="BUILDING_MONUMENT",production_cost=34),
        dict(id="UNIT_SETTLER",production_cost=58,minimum_population=2,population_cost=1),
    ])
    projects,_ = campaign.queue_from_json(queue,raw)
    return raw,projects


def rollout(initial,projects,w):
    r = campaign.campaign(initial,projects,60,"fixed-baseline",
                          selector=lambda state,_:select_action(state,w))
    e = r["end_state"]
    # These fixtures contain land only, with no untracked tile changes and
    # zero maintenance. Count the center in addition to tracked owned tiles.
    values = dict(production_per_turn=e["production_per_turn"],net_gold_per_turn=e["gold_per_turn"],
                  treasury=e["gold_stock"],land_tiles=1+e["tracked_owned_tiles"],population=e["population"])
    p = component_points(values)
    return dict(points=round(sum(p.values()),4), components=p, raw=values, gold_spent=e["gold_spent"],
                settler_turns=[m["completed_turn"] for m in r["milestones"] if m["project"]=="UNIT_SETTLER"])


def iterate():
    start = perf_counter()
    source,families = scenarios()
    cases = [(n,s,*fixture(r)) for n,s,r in source]
    grid = list(dict.fromkeys([BASELINE,*weight_grid(*PRESET_GRID)]))
    tune, check = ([c for c in cases if c[1]==split] for split in ("tune","check"))
    def evaluate(items,w):
        return {n:rollout(state,projects,w) for n,_,state,projects in items}
    fits = []
    for w in grid:
        values = evaluate(tune,w)
        fits.append((round(mean(x["points"] for x in values.values()),4), w, values))
    # The baseline precedes candidates in equal-score ties; no held-out
    # outcomes participate in selection or tie breaking.
    best = max(fits,key=lambda f:f[0])
    base = fits[0]
    base_check = evaluate(check,BASELINE)
    best_check = base_check if best[1] == BASELINE else evaluate(check,best[1])
    def compare(items,orig,updated):
        pairs=[]
        for n,*_ in items:
            a,b=orig[n],updated[n]
            pairs.append(dict(case=n,family=families[n],baseline=a,candidate=b,
                              delta=round(b["points"]-a["points"],4)))
        ds=[x["delta"] for x in pairs]
        return dict(mean_delta=round(mean(ds),4),wins=sum(x>0 for x in ds),
                    ties=sum(x==0 for x in ds),losses=sum(x<0 for x in ds),cases=pairs)
    return dict(simulation_only=True, promotion=False, modeled=MODELED,
                unmodeled=[k for k in RULES["metrics"] if k not in MODELED],
                max_component_points=sum(RULES["metrics"][k][0] for k in MODELED),
                candidate_parameters=asdict(best[1]), baseline_parameters=asdict(BASELINE),
                tested_parameters=len(grid), tune_candidate_rollouts=len(grid)*len(tune),
                total_rollouts=len(grid)*len(tune)+len(check)*(1+(best[1]!=BASELINE)),
                compute_seconds=round(perf_counter()-start,3),
                tune=compare(tune,base[2],best[2]), holdout=compare(check,base_check,best_check))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    result=dict(scoring=RULES, native_archive=replay_archive(args.archive), synthetic_t60=iterate())
    doc=json.dumps(result,indent=2,allow_nan=False)
    if args.output:
        with args.output.open("x",encoding="utf8") as f:
            f.write(doc+"\n")
    print(doc)


if __name__ == "__main__":
    main()
