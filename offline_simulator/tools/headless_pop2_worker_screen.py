"""One-variable offline first-settler screen; synthetic, not an empire score."""
import json
from dataclasses import replace
from statistics import mean

import headless_opening as sim
from headless_robust_sweep import scenarios


def policy_workers(state, policy):
    visible = [t for t in state.tiles if t.owned and t.visible and t.safe]
    if policy == "food" or state.population != 2 or state.completed_turn is not None:
        key = lambda t: (-t.current_yield.food, -t.current_yield.production, t.id)
    else:
        key = lambda t: (-t.current_yield.production, -t.current_yield.food, t.id)
    return tuple(sorted(t.id for t in sorted(visible, key=key)[:state.population]))


def roll(state, policy):
    sequence = []
    for _ in range(16):
        workers = policy_workers(state, policy)
        state, event = sim.step(state, "hold", worked_override=workers)
        sequence.append((workers, event["population"]))
    return dict(finish=state.completed_turn, food=sim.units(state.food),
                population=state.population, gold=sim.units(state.treasury), sequence=sequence)


def report():
    inputs, _ = scenarios()
    # Add a third owned tile with a declared yield vector, one independent
    # factor. The original fixtures were designed for spending, not labor focus.
    stresses=[]
    for name, split, state in inputs:
        for food, prod in ((0,4),(2,2),(4,0)):
            tile=sim.Tile("worker_e", True, 2, True, True, False, None,
                          sim.Yield(food*1000,prod*1000,0), None)
            stresses.append((f"{name}/food{food}-prod{prod}", split,
                             replace(state, tiles=state.tiles+(tile,))))
    pairs = []
    for name, split, state in inputs+stresses:
        assert state.source == "synthetic" and state.project == "UNIT_SETTLER"
        a, b = (roll(state, policy) for policy in ("food", "pop2-production"))
        delay = None if a["finish"] is None or b["finish"] is None else b["finish"]-a["finish"]
        pairs.append(dict(case=name, split=split, baseline=a, candidate=b, finish_delay=delay,
                          changed=a["sequence"]!=b["sequence"]))
    def summarize(rows):
        valid=[p for p in rows if p["finish_delay"] is not None]
        return dict(n=len(rows), changed_choices=sum(p["changed"] for p in rows),
                measurable_pairs=len(valid),
                earlier=sum(p["finish_delay"]<0 for p in valid),
                same=sum(p["finish_delay"]==0 for p in valid),
                later=sum(p["finish_delay"]>0 for p in valid),
                mean_finish_delay=mean(p["finish_delay"] for p in valid) if valid else None,
                mean_end_food_delta=mean(p["candidate"]["food"]-p["baseline"]["food"] for p in rows),
                mean_end_population_delta=mean(p["candidate"]["population"]-p["baseline"]["population"] for p in rows))
    return dict(schema="offline-first-settler-focus-screen-v1", synthetic_only=True, full_score=None,
                pairs=pairs, original=summarize(pairs[:len(inputs)]), extra_plot=summarize(pairs[len(inputs):]),
                not_applied=["settler population cost and legal queue lock", "movement or founding",
                             "later city economics", "native policy timing, opponents, and full score"])


if __name__ == "__main__":
    print(json.dumps(report(),indent=2))
