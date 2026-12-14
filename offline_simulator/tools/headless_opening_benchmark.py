"""Time deterministic policy iteration; not a substitute for native throughput."""
import argparse
import itertools
import json
from time import perf_counter

from headless_opening import demo_snapshot, rollout, snapshot


def measure(iterations, turns):
    if not 1 <= iterations <= 100_000 or not 1 <= turns <= 25:
        raise ValueError("expected 1..100000 runs and 1..25 turns")
    initial = snapshot(demo_snapshot())
    policies = itertools.cycle(("hold", "builder_first", "tile_first"))
    summaries = {}
    start = perf_counter()
    for _ in range(iterations):
        policy = next(policies)
        result = rollout(initial, policy, turns)["summary"]
        if summaries.setdefault(policy, result) != result:
            raise RuntimeError("deterministic policy produced inconsistent results")
    return {
        "simulation_only": True,
        "input_source": "synthetic",
        "distinct_policies": len(summaries),
        "rollouts": iterations,
        "turn_steps": iterations * turns,
        "compute_seconds": round(perf_counter() - start, 3),
        "policy_summaries": summaries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=3000)
    parser.add_argument("--turns", type=int, default=12)
    args = parser.parse_args()
    try:
        result = measure(args.iterations, args.turns)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
