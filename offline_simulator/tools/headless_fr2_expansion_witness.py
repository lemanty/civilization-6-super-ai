"""Verify FR2 native expansion landmarks, optionally compare an offline trace.

Archive rows are evaluation evidence only. Never use to fill policy visibility.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

PARENT = "3b8617a67cdbb2fce1de2ed9e958767f01f752fec71c909d3d3410a9518e5f7f"
SLOT = "RL60_FR2_3B8617A6"
MAP_ID = "956426546/956426545"
MAP_WIDTH = 74


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def landmarks(archive):
    manifest = json.loads((archive / "manifest.json").read_text(encoding="utf-8-sig"))
    log = "fr2-native-t60-pair-20261210-03.jsonl"
    save = "AutoSave_0021.Civ6Save"
    hashes = {r["name"]: r["sha256"].lower() for r in manifest}
    blobs = {name: (archive / name).read_bytes() for name in (log, save)}
    need(all(sha256(data).hexdigest() == hashes.get(name) for name, data in blobs.items()),
         "archive hash mismatch")
    rows = [json.loads(s) for s in blobs[log].decode("utf-8-sig").splitlines()]
    starts = [r for r in rows if r["stage"] == "founded"]
    need(len(starts) == 1, "ambiguous capital")
    start = starts[0]
    run = start["run_id"]
    seq = [r for r in rows if r.get("run_id") == run]
    need(all(r.get("slot") == SLOT and r.get("sha", "").lower() == PARENT
             and r.get("plan") == start["plan"] and r.get("arm") == "baseline" for r in seq),
         "wrong baseline identity")
    positions = {id(r): i for i, r in enumerate(seq)}
    def order(r):
        return positions[id(r)]
    issued = {r["operation"]: r for r in seq if r["stage"] == "autoplay_pending"}
    confirmed = {}
    for r in seq:
        if r["stage"] != "checkpoint":
            continue
        prior = issued.get(r["operation"])
        need(prior is not None and order(prior) < order(r)
             and prior["map_id"] == r["map_id"] == MAP_ID
             and prior["turn"] == r["from_turn"] and prior["expected_turn"] == r["turn"]
             and r["turn"] not in confirmed, "unmatched tagged native turn")
        confirmed[r["turn"]] = r
    track = [r for r in seq if r["stage"] == "settler_tracking"]
    prod = [r for r in seq if r["stage"] == "production"]
    need(all(r["turn"] in confirmed and order(confirmed[r["turn"]]) < order(r) for r in track),
         "settler not observed after turn confirmation")
    first = track[0]
    path = [r for r in track if r["unit"] == first["unit"]]
    target = path[-1]
    queue = next(r for r in prod if str(r.get("queues", "")).endswith(":UNIT_SETTLER"))
    second = next(r for r in prod if r["cities"] >= 2)
    need(queue["turn"] in confirmed and order(confirmed[queue["turn"]]) < order(queue)
         < order(first) and first["observed_turns"] == 0 and start["turn"] == 1
         and (start["x"], start["y"]) == (first["x"], first["y"])
         and target["action"] == "found_requested" and target["founded"] is True
         and target["target"] == target["x"] + MAP_WIDTH * target["y"]
         and order(target) < order(second) < order(confirmed[21])
         and second["turn"] == target["turn"] and second["cities"] == 2,
         "inconsistent expansion landmarks")
    return dict(map_id=MAP_ID, parent_sha256=PARENT, archive_save_sha256=hashes[save],
                queue_first_observed=queue["turn"], first_produced_unit=first["unit"],
                pre_action=[dict(turn=r["turn"], xy=[r["x"],r["y"]], moves=r["moves"])
                            for r in path],
                second_city=dict(turn=second["turn"], xy=[target["x"],target["y"]],
                                 count=second["cities"], basis="found request then two-city readback"),
                endpoint=21, full_v21=None, path_between_samples_verified=False)


def compare(native, offline):
    timeline = offline["timeline"]
    frames = {r["from_turn"]: r for r in timeline}
    need(list(frames) == list(range(1, len(timeline)+1))
         and len(frames) == len(timeline)
         and all(r["turn"] == r["from_turn"] + 1 for r in timeline)
         and len(frames) >= native["second_city"]["turn"],
         "unordered or incomplete offline turn clock")
    birth = next((u for r in timeline for u in r["settlers_before"]
                  if u["origin"] == "production"), None)
    founded = [e for r in timeline for e in r["actions"] if e["action"] == "found"]
    queue = next((r["from_turn"] for r in timeline for project in r["orders"].values()
                  if project == "UNIT_SETTLER"), None)
    expected_city = native["second_city"]
    rows = [dict(turn=native["queue_first_observed"], field="queue_turn",
                 expected=native["queue_first_observed"], actual=queue),
            dict(turn=native["pre_action"][0]["turn"], field="first_produced_settler_turn",
                 expected=native["pre_action"][0]["turn"], actual=None if birth is None else next(
                     r["from_turn"] for r in timeline if birth in r["settlers_before"]))]
    for p in native["pre_action"]:
        units = frames.get(p["turn"], {}).get("settlers_before", ())
        u = next((u for u in units if birth is not None and u["id"] == birth["id"]), None)
        for field in ("xy", "moves"):
            rows.append(dict(turn=p["turn"], field=field, expected=p[field],
                             actual=None if u is None else u[field]))
    e = founded[1] if len(founded) > 1 else None
    rows.append(dict(turn=expected_city["turn"], field="second_city",
                     expected=[expected_city["turn"], expected_city["xy"]],
                     actual=None if e is None else [e["turn"], list(e["xy"])]))
    return dict(first_difference=next((r for r in rows if r["expected"] != r["actual"]), None),
                checked=len(rows), parity_verified=False, full_v21=None)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--offline-trace", type=Path)
    a = cli.parse_args()
    native = landmarks(a.archive)
    if a.offline_trace:
        out = compare(native, json.loads(a.offline_trace.read_text(encoding="utf-8-sig")))
    else:
        out = native
    print(json.dumps(out, indent=2))
