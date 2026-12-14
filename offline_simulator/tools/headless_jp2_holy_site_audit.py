"""Offline audit of JP2 Holy Site faith adjacency, not a placement policy."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
from statistics import mean

DESERT = ("TERRAIN_DESERT", "TERRAIN_DESERT_HILLS")
WONDER = "DISTRICT_WONDER"
GOVERNMENT = "DISTRICT_GOVERNMENT"


def screen(terrains, districts, rates, *, japan=True, folklore=True):
    """Known contributions only; no policy, religion, features, or production."""
    if len(terrains) != 6 or len(districts) != 6:
        raise ValueError("six observed neighbors required")
    counts = Counter(terrains)
    mountains = sum(counts[t] * v for t, v in rates["mountain"].items())
    desert = sum(counts[t] * v for t, v in rates["desert"].items()) if folklore else 0
    ordinary = sum(d is not None and d != WONDER for d in districts)
    adjacency = ordinary * rates["japan"] if japan else ordinary // rates["base_every"] * rates["base"]
    plaza = districts.count(GOVERNMENT) * rates["plaza"]
    return mountains + desert + adjacency + plaza


def rates_from_game(path):
    path = path.resolve(strict=True)
    wal = path.with_name(path.name + "-wal")
    if wal.exists() and wal.stat().st_size:
        raise ValueError("take a stable game database snapshot first")
    with sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True) as c:
        rows = c.execute("""SELECT a.ID, a.AdjacentTerrain, a.YieldChange, a.TilesRequired
              FROM District_Adjacencies d JOIN Adjacency_YieldChanges a ON a.ID=d.YieldChangeId
              WHERE d.DistrictType='DISTRICT_HOLY_SITE' AND a.YieldType='YIELD_FAITH'""").fetchall()
        by_id = {i: (t, y, n) for i, t, y, n in rows}
        def amount(key, expected_req):
            row = c.execute("""SELECT a.Value, m.SubjectRequirementSetId FROM ModifierArguments a
                     JOIN Modifiers m USING (ModifierId)
                     WHERE a.ModifierId=? AND a.Name='Amount'""", (key,)).fetchall()
            if len(row) != 1 or row[0][1] != expected_req:
                raise ValueError(f"unexpected installed modifier: {key}")
            return int(row[0][0])
        return {
            "mountain": {t: y for i, (t, y, n) in by_id.items() if i.startswith("Mountain_Faith") and n == 1},
            "plaza": by_id["Government_Faith"][1],
            "base": by_id["District_Faith"][1],
            "base_every": by_id["District_Faith"][2],
            "japan": amount("TRAIT_ADJACENT_DISTRICTS_HOLYSITE_ADJACENCYFAITH", None),
            "desert": dict(zip(DESERT, (amount("DESERT_FOLKLORE_FAITH" + tail + "ADJACENCY",
                       "CITY_FOLLOWS_PANTHEON_REQUIREMENTS") for tail in ("DESERT", "DESERTHILLS")))),
        }


def audit(path, rates):
    raw = path.read_bytes()
    state = json.loads(raw)
    if state["map"] != "JP2" or state["turn"] not in (60, 61):
        raise ValueError("need JP2 native demonstration at T60/T61")
    rows = [r for r in state["mechanics"] if r[0] == "district"]
    # Native map width 74; index matching cross-checks IDs with actual district types.
    by_plot = {int(r[4]) * 74 + int(r[3]): r[2] for r in rows}
    comparisons = []
    for r in rows:
        if r[2] != "DISTRICT_HOLY_SITE" or r[5] != "true":
            continue
        neighbors = [n.split(":") for n in r[7].split(",")]
        terrains = [t for _, t, _ in neighbors]
        districts = []
        for idx, _, type_number in neighbors:
            district = by_plot.get(int(idx))
            if (district is None) != (type_number == "-1"):
                raise ValueError("neighbor district ID did not resolve in native snapshot")
            districts.append(district)
        # These are stipulated toggles, not assertions of individual city religion.
        base = screen(terrains, districts, rates, japan=False, folklore=False)
        jp = screen(terrains, districts, rates, folklore=False)
        combined = screen(terrains, districts, rates)
        native = int(r[6].split(",")[0])
        comparisons.append(dict(city=int(r[1]), xy=[int(r[3]), int(r[4])], native=native,
                                base=base, japan_only=jp, combined=combined,
                                residual=native - combined,
                                neighbor_ids=[int(i) for i, _, _ in neighbors]))
    if not comparisons:
        raise ValueError("no completed Holy Sites")
    # Localization only: not a fitted bonus, and not a training input.
    misses = [set(r["neighbor_ids"]) for r in comparisons if r["residual"]]
    matches = [set(r["neighbor_ids"]) for r in comparisons if not r["residual"]]
    unexplained = set.intersection(*misses).difference(set().union(*matches)) if misses else set()
    return dict(turn=state["turn"], source_sha256=hashlib.sha256(raw).hexdigest(),
                rows=comparisons, native_sum=sum(r["native"] for r in comparisons),
                combined_sum=sum(r["combined"] for r in comparisons),
                metrics={k: {"matches": sum(r[k] == r["native"] for r in comparisons),
                             "mae": mean(abs(r[k] - r["native"]) for r in comparisons)}
                         for k in ("base", "japan_only", "combined")},
                shared_neighbors_of_misses_only=sorted(unexplained), eligible_for_training=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("snapshots", nargs="+", type=Path)
    args = parser.parse_args()
    rates = rates_from_game(args.database)
    print(json.dumps(dict(schema="jp2-holy-site-adjacency-audit-v1", rules=rates,
          excluded=["feature/natural wonder/ley line data not captured",
                    "city religion, active Scripture and Work Ethic production not observed",
                    "legal candidate plots and timing not captured"], audits=[
              audit(f, rates) for f in args.snapshots]), indent=2))


if __name__ == "__main__":
    main()
