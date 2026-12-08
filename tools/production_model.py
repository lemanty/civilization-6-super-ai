"""CPU XGBoost baseline for capital production outcomes. See docs/WINDOWS_HANDOFF.md."""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import xgboost as xgb


STATE = ("turn", "population", "production_per_turn", "visible_enemy_units")
VERSION = 2
GAME_SPEED = "GAMESPEED_ONLINE"
HORSE_RUSH = "online-horse-rush-v1"
HORSE_STATE = ("horseback_riding", "maneuver_active", "magnus_established", "mining",
               "horse_stock", "horse_cost", "reachable_woods", "builder_charges_ready",
               "fielded_horsemen")


DOMINATION = "online-domination-v1"
DOMINATION_STATE = ("science_per_turn", "culture_per_turn", "gold_stock",
                    "horse_stock", "iron_stock", "fielded_melee", "fielded_ranged",
                    "fielded_cavalry", "fielded_siege", "city_count",
                    "research_turns_left", "civic_turns_left")


def state_fields(record):
    if record["experiment"] == DOMINATION:
        return STATE + DOMINATION_STATE
    return STATE + HORSE_STATE if record["experiment"] == HORSE_RUSH else STATE


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text_field(record, key):
    value = record[key]
    require(isinstance(value, str) and value.strip(), f"{key}: expected nonempty string")
    return value


def number(value, field):
    require(type(value) in (float, int) and math.isfinite(value) and value >= 0,
            f"{field}: expected finite nonnegative number")
    return value


def validate(record, training):
    require(type(record["version"]) is int and record["version"] == VERSION, "unsupported version")
    text_field(record, "experiment")
    require(record.get("game_speed") == GAME_SPEED, "requires verified GAMESPEED_ONLINE")
    for field in state_fields(record):
        number(record["state"][field], field)
    if record["experiment"] == HORSE_RUSH:
        for field in HORSE_STATE[:4]:
            require(record["state"][field] in (0, 1), f"{field}: expected 0 or 1")
    candidates = record["candidates"]
    require(isinstance(candidates, list) and candidates, "empty legal candidate list")
    names = set()
    observed = 0
    for item in candidates:
        name = text_field(item, "action")
        require(name not in names, f"duplicate candidate {name}")
        names.add(name)
        number(item["turns"], "turns")
        if training and item.get("result") is not None:
            result = item["result"]
            require(type(result) is int and result in (0, 1), "result must be 0, 1 or null")
            observed += 1
    if training:
        text_field(record, "map_id")
        text_field(record, "decision_id")
        require(record["source"] in ("demo", "game"), "source must be demo or game")
        require(observed, "training decision has no observed outcome")


def read_records(path):
    records, keys = [], set()
    for lineno, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            validate(row, True)
            key = (row["map_id"], row["decision_id"])
            require(key not in keys, "duplicate map_id/decision_id")
            keys.add(key)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{path}:{lineno}: {exc}") from exc
        records.append(row)
    require(records, "empty dataset")
    require(len({(r["source"], r["experiment"]) for r in records}) == 1,
            "use one data source and one experiment per dataset")
    return records


def vector(record, item, actions):
    return [record["state"][f] for f in state_fields(record)] + [item["turns"]] + [
        int(item["action"] == action) for action in actions]


def matrix(records, actions):
    rows, labels = [], []
    for record in records:
        for item in record["candidates"]:
            if item.get("result") is not None and item["action"] in actions:
                rows.append(vector(record, item, actions))
                labels.append(item["result"])
    return rows, labels


def rank(model, record, actions):
    eligible = [i for i in record["candidates"] if i["action"] in actions]
    if not eligible:
        return []
    scores = model.inplace_predict(np.array([vector(record, i, actions) for i in eligible],
                                            dtype=np.float32))
    return sorted([{"action": i["action"], "score": float(s)} for i, s in zip(eligible, scores)],
                  key=lambda pair: (-pair["score"], pair["action"]))


def train(args):
    records = read_records(args.input)
    maps = sorted({r["map_id"] for r in records})
    require(len(maps) >= 3, "need at least 3 distinct training/validation maps")
    random.Random(args.seed).shuffle(maps)
    val_maps = set(maps[:max(1, len(maps) // 5)])
    train_rows = [r for r in records if r["map_id"] not in val_maps]
    val_rows = [r for r in records if r["map_id"] in val_maps]
    actions = sorted({i["action"] for r in train_rows for i in r["candidates"]
                      if i.get("result") is not None})
    x, y = matrix(train_rows, actions)
    require(set(y) == {0, 1}, "training partition needs both successful and failed outcomes")
    model = xgb.train({"objective": "binary:logistic", "tree_method": "hist", "device": "cpu",
                       "nthread": 2, "seed": args.seed, "max_depth": 3, "eta": 0.1},
                      xgb.DMatrix(np.asarray(x), label=y), num_boost_round=48)
    first = records[0]
    model.set_attr(game_speed=GAME_SPEED, schema_version=str(VERSION), actions=json.dumps(actions), source=first["source"],
                   experiment=first["experiment"])
    vx, vy = matrix(val_rows, actions)
    brier = None
    baseline = None
    if vx:
        estimates = model.inplace_predict(np.array(vx, dtype=np.float32))
        brier = float(np.mean((estimates - np.array(vy)) ** 2))
        baseline = float(np.mean((np.mean(y) - np.array(vy)) ** 2))
    correct = decisive = 0
    for r in val_rows:
        opts = r["candidates"]
        if all(i["action"] in actions and i.get("result") is not None for i in opts):
            if len({i["result"] for i in opts}) == 2:
                best = rank(model, r, actions)[0]["action"]
                correct += next(i["result"] for i in opts if i["action"] == best)
                decisive += 1
    report = {"game_speed": GAME_SPEED, "state_fields": state_fields(first), "experiment": first["experiment"], "source": first["source"], "seed": args.seed,
              "data_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
              "train_maps": sorted(set(maps) - val_maps), "validation_maps": sorted(val_maps),
              "train_labeled": len(y), "validation_scored": len(vy),
              "validation_unknown_action_labels": sum(i.get("result") is not None
                  and i["action"] not in actions for r in val_rows for i in r["candidates"]),
              "validation_brier": brier, "constant_baseline_brier": baseline,
              "decision_top1_successes": correct, "decision_top1_comparisons": decisive}
    args.out.mkdir(parents=True, exist_ok=False)
    model.save_model(args.out / "model.json")
    (args.out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


def predict(args):
    record = json.loads(args.input.read_text(encoding="utf-8-sig"))
    validate(record, False)
    model = xgb.Booster()
    model.load_model(args.model)
    require(model.attr("schema_version") == str(VERSION), "incompatible model")
    require(model.attr("game_speed") == GAME_SPEED, "model speed mismatch")
    require(model.attr("experiment") == record["experiment"], "experiment mismatch")
    actions = json.loads(model.attr("actions"))
    ranked = rank(model, record, actions)
    require(ranked, "no supported legal candidate; use the fixed in-game baseline")
    print(json.dumps({"source": model.attr("source"), "recommended": ranked[0]["action"],
                      "scores": ranked, "unsupported": [i["action"] for i in record["candidates"]
                                                       if i["action"] not in actions]}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    fit = sub.add_parser("train")
    fit.add_argument("input", type=Path)
    fit.add_argument("out", type=Path)
    fit.add_argument("--seed", type=int, default=42)
    infer = sub.add_parser("predict")
    infer.add_argument("model", type=Path)
    infer.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        (train if args.command == "train" else predict)(args)
    except (ValueError, KeyError, TypeError, OSError, xgb.core.XGBoostError) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
