"""Read archived old-six map snapshots and screen citizen policies offline."""
import argparse
import json
from pathlib import Path
from time import perf_counter

from settler_screen import build

ARCHIVE = Path(__file__).resolve().parents[1] / "runs" / "multimap-t60"
OLD_MAPS = {
    "RL60_FR1_2AC6E1B5": "-658714167/-658714168",
    "RL60_FR2_3B8617A6": "956426546/956426545",
    "RL60_FR3_4796172C": "1959513142/1959513141",
    "RL60_JP1_F40BADA4": "-144031698/-144031699",
    "RL60_JP2_67EAA0FB": "562839859/562839858",
    "RL60_JP3_0E34D62C": "1237172902/1237172901",
}


def screen(events, manifest, cost=40):
    if cost <= 0:
        raise ValueError("settler cost must be positive")
    original = json.loads(manifest.read_text(encoding="utf-8"))
    expected_sha = {r["slot"]: r["sha"].upper() for r in original if r["slot"] in OLD_MAPS}
    if set(expected_sha) != set(OLD_MAPS):
        raise ValueError("original six-map manifest is incomplete")
    start = perf_counter()
    jobs = [
        row for row in build(events, cost)["jobs"]
        if OLD_MAPS.get(row["slot"]) == row["map_id"]
        and expected_sha.get(row["slot"]) == row["sha"].upper()
    ]
    jobs.sort(key=lambda job: job["slot"])
    return {
        "source": "archived_native_opening_snapshots",
        "forecasts_are_simulated": True,
        "native_outcomes": False,
        "maps_screened": len(jobs),
        "expected_maps": len(OLD_MAPS),
        "missing_maps": sorted(set(OLD_MAPS) - {j["slot"] for j in jobs}),
        "policy_estimates": sum(len(j["candidates"]) for j in jobs),
        "compute_seconds": round(perf_counter() - start, 3),
        "maps": jobs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, default=ARCHIVE / "events.jsonl")
    parser.add_argument("--manifest", type=Path, default=ARCHIVE / "maps.json")
    parser.add_argument("--cost", type=int, default=40)
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()
    try:
        report = screen(args.events, args.manifest, args.cost)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    if args.summary_only:
        del report["maps"]
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
