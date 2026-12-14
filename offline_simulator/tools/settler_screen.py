"""Screen citizen policies using saved openings, without a game or Tuner connection."""
import argparse
import hashlib
import json
import math
from itertools import combinations
from pathlib import Path

ROOT = Path("runs/multimap-t60")
PLAN = ROOT / "settler_screen.json"
POLICIES = ("food_first", "food_to_production", "production_first")


def rank(state, cost):
    if state["population"] != 1 or state["growth_turns"] < 1:
        return []
    tiles = [t for t in state["tiles"] if t["capacity"] > 0]
    workers = [t for t in tiles if t["workers"]]
    if len(workers) != 1 or len(tiles) < 2 or any(t["locked"] for t in tiles):
        return []
    worker = workers[0]
    base_f = state["food_yield"] - worker["food"]
    base_p = state["production_yield"] - worker["production"]
    surplus = state["food_yield"] - 2
    if surplus <= 0:
        return []
    answers = []
    for name in POLICIES:
        weights = ("production", "food") if name == "production_first" else ("food", "production")
        first = max(tiles, key=lambda t: (t[weights[0]], t[weights[1]], t["workers"], -t["id"]))
        rate = base_f + first["food"] - 2
        pairs = [pair for pair in combinations(tiles, 2)
                 if base_f + sum(t["food"] for t in pair) >= 4 and
                 (name != "food_first" or first in pair)]
        if rate <= 0 or not pairs:
            continue
        def yields(pair):
            return sum(t["food"] for t in pair), sum(t["production"] for t in pair)
        def priority(pair):
            food, prod = yields(pair)
            # Vanilla assignment of the unlocked second citizen is approximated.
            return ((food + prod, food, prod) if name == "food_first" else (prod, food))
        pair = max(pairs, key=priority)
        prod = base_p + yields(pair)[1]
        if prod <= 0:
            continue
        eta = state["growth_turns"]
        early = math.floor((eta - 1) * surplus / rate) + 1
        late = math.ceil(eta * surplus / rate)
        production_turns = math.ceil(cost / prod)
        answers.append(dict(policy=name, first=first["id"], second=sorted(t["id"] for t in pair),
                            settler_eta=[early + production_turns, late + production_turns]))
    return answers


def screen_snapshot(e, founded, cost):
    choices = rank(e, cost)
    if len(choices)<2 or choices[0]["policy"]!="food_first":
        return None
    base, *challengers = choices
    best = min(challengers, key=lambda c: (c["settler_eta"][1], c["settler_eta"][0]))
    return dict(slot=e["slot"],sha=e["sha"],map_id=e["map_id"],xy=[founded["x"],founded["y"]],
                     baseline=base,challenger=best,candidates=choices,
                     selected=best["settler_eta"][1] < base["settler_eta"][1])


def build(log, cost):
    jobs = {}
    founded = None
    for line in log.read_bytes().splitlines(keepends=True):
        if not line.endswith(b"\n"):
            try: json.loads(line)
            except json.JSONDecodeError: break
        e = json.loads(line)
        if e["stage"] == "loading":
            founded = None
        elif e["stage"] == "founded":
            founded = e
        elif (e["stage"] == "citizen_snapshot" and founded and e.get("sha") == founded.get("sha")
              and e.get("mode") == "in_place" and e["turn"] == founded["turn"]):
            key = e["sha"]
            if key in jobs:
                continue
            job = screen_snapshot(e, founded, cost)
            if job:
                jobs[key] = job
    plan = dict(version=1, settler_cost=cost, jobs=list(jobs.values()))
    plan["id"] = hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()[:16]
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--events",type=Path,default=ROOT/"events.jsonl")
    parser.add_argument("--out",type=Path,default=PLAN)
    parser.add_argument("--cost",type=int,default=40)
    args=parser.parse_args()
    if args.cost<=0: parser.error("cost must be positive")
    plan=build(args.events,args.cost)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    tmp=args.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(plan,indent=2),encoding="utf8")
    tmp.replace(args.out)
    print(f"{len(plan['jobs'])} maps screened, {sum(j['selected'] for j in plan['jobs'])} pairs selected; plan {plan['id']}")
