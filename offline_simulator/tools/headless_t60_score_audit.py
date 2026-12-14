"""Audit recorded empire-wide T60 inputs without treating them as offline training."""
from decimal import Decimal as D
from pathlib import Path
from statistics import mean
import argparse
import json

from headless_score_v2 import evaluate
from headless_six_map_screen import ARCHIVE, OLD_MAPS

RATES = {
    "net_food_per_turn": ("15", 10), "production_per_turn": ("18", 30),
    "science_per_turn": ("9.25", 20), "culture_per_turn": ("9.25", 15),
    "faith_per_turn": ("9", 10), "net_gold_per_turn": ("13.5", 15),
}
STOCK_FREE = {"technologies": (4, 15), "civics": (4, 10), "land_tiles": (6, 40)}
COUNTERS = STOCK_FREE.keys() | {"capital_held"}
REQUIRED = RATES.keys() | COUNTERS
COMMON = REQUIRED - {"net_food_per_turn", "faith_per_turn"}


def crosscheck(raw):
    """Recalculate manually from the documented rubric, independent of evaluator."""
    qty = {k: D(str(x)) for k, x in raw.items()}
    rates = [(D(w), r, qty[k]) for k, (w, r) in RATES.items() if k in qty]
    cap = D(76) * sum(w for w, _, _ in rates) / sum(D(w) for w, _ in RATES.values())
    reference = sum(w * r for w, r, _ in rates)
    basket = max(0, sum(w * qty for w, _, qty in rates))
    points = cap * basket / (reference + basket) if rates else D(0)
    for k, (weight, ref) in STOCK_FREE.items():
        if k in qty:
            points += D(weight) * qty[k] / (ref + qty[k])
            cap += weight
    if "capital_held" in qty:
        points += D(10) * qty["capital_held"]
        cap += 10
    return round(points, 4), round(cap, 4)


def audit(archive=ARCHIVE):
    manifest = json.loads((archive / "maps.json").read_text(encoding="utf-8"))
    sha = {r["slot"]: r["sha"].upper() for r in manifest}
    rows = {}
    with (archive / "events.jsonl").open(encoding="utf-8") as log:
        for line in log:
            row = json.loads(line)
            slot = row.get("slot")
            if slot not in OLD_MAPS or row.get("stage") != "endpoint" or row.get("mode") != "explore":
                continue
            group = slot[5:7]
            if (row.get("map_id") != OLD_MAPS[slot] or row.get("sha", "").upper() != sha[slot]
                    or row.get("group") != group or row.get("protocol") != {"FR": 2, "JP": 3}[group]
                    or row.get("expansion_policy") != 1):
                continue
            if slot in rows:
                raise ValueError("duplicate endpoint; do not overweight one map")
            if row.get("turn", 60) != 60 or row["development"]["version"] != "opening-development-v1":
                raise ValueError("unexpected archived endpoint format")
            raw = row["development"]["raw"]
            available = {k: raw[k] for k in sorted(REQUIRED & raw.keys())}
            if not COMMON <= available.keys():
                raise ValueError("incomplete common baseline metrics")
            # Strictly use only the confirmed common fields; no borrowing from prior turns.
            fields = {k: available[k] for k in sorted(COMMON)}
            result = evaluate(fields, allow_partial=True)
            points, cap = crosscheck(fields)
            if abs(D(str(result["points"])) - points) > D("0.0001") or D(str(result["scoring_ceiling"])) != cap:
                raise ValueError("independent score computation disagrees")
            rows[slot] = dict(source_timestamp=row["time"], city_count=row["cities"], raw=fields,
                              points=result["points"], full_score=None)
    if set(rows) != set(OLD_MAPS):
        raise ValueError("missing a six-map endpoint; no partial-map average")
    return dict(source="archived_native_empire_T60", strategy="explore", count=len(rows),
                full_score_mean=None, current_offline_empire_mean=None,
                fields_missing=sorted(REQUIRED - COMMON), scoring_ceiling=75.3514,
                known_fields_score_mean=mean(r["points"] for r in rows.values()),
                production_mean=mean(r["raw"]["production_per_turn"] for r in rows.values()),
                rows={k:rows[k] for k in sorted(rows)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.dumps(audit(), indent=2, allow_nan=False) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as target:
            target.write(data)
    print(data, end="")
