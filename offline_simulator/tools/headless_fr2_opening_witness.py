"""Read-only FR2 opening assertion, never used to construct an action or sight mask."""
from pathlib import Path

from headless_fr2_scout_compare import compare
from headless_t1_input import digest, load_native_t1, read_json, require
from native_fr2_scout_readback import SLOT

SCHEMA = "civ6-native-fr2-warrior-sight-v1"


def compare_pinned_opening_step(capture_path, *, pinned_maps_path, rules_catalog_path,
                                receipt_path, receipt_sha256, offline_event):
    """Compare an already executed offline step using an independently pinned archive."""
    capture = load_native_t1(capture_path, slot=SLOT, pinned_maps_path=pinned_maps_path,
                             rules_catalog_path=rules_catalog_path)
    receipt = Path(receipt_path).read_bytes()
    require(digest(receipt) == receipt_sha256, "native receipt hash mismatch")
    try:
        before, after = bind_opening(capture, [read_json(line)
                                     for line in receipt.decode("utf-8-sig").splitlines()])
        return compare(before, after, offline_event)
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError("malformed native opening witness") from exc


def bind_opening(capture, records):
    """Bind team masks and starting actors; do not assign sight to individual units."""
    require([r["stage"] for r in records] == ["before", "ack", "after"],
            "need one acknowledged native action and before/after")
    before, after = records[0]["data"], records[2]["data"]
    ack = records[1]["data"]
    # Older receipt stores request confirmation; newer receipt stores its XY.
    # For the coordinate form, require the native readback to match exactly.
    acknowledged = (type(ack) is dict and set(ack) == {"requested_once"}
                    and ack["requested_once"] is True)
    at_target = (type(ack) is list and len(ack) == 2 and all(type(n) is int for n in ack)
                 and ack == after["warrior"]["xy"])
    require(acknowledged or at_target, "native acknowledgement does not match the recorded move")
    for row in before, after:
        require(row["schema"] == SCHEMA and type(row["turn"]) is int
                and type(row["player"]) is int
                and all(row[k] == capture["identity"][k] for k in capture["identity"]),
                "native witness identity mismatch")
    tiles = capture["map"]["tiles"]
    units = capture["units"]
    warriors = [u for u in units if u["type"] == "UNIT_WARRIOR"]
    require(len(warriors) == 1, "need one opening warrior")
    warrior = warriors[0]
    require(all(before["warrior"][key] == warrior[key]
                for key in ("id", "xy", "moves_remaining"))
            and after["warrior"]["id"] == warrior["id"],
            "native witness actor mismatch")
    for row in before, after:
        w = row["warrior"]
        pid = w["plot"]
        require(type(w["id"]) is int and type(w["moves_remaining"]) is int
                and w["moves_remaining"] >= 0 and type(pid) is int
                and 0 <= pid < len(tiles) and tiles[pid]["xy"] == w["xy"],
                "native witness has inconsistent actor position or movement")
        for key in ("visible_plot_ids", "revealed_plot_ids"):
            ids = row[key]
            require(type(ids) is list and all(type(i) is int and 0 <= i < len(tiles) for i in ids)
                    and len(ids) == len(set(ids)), "invalid native team plot mask")
    for name in ("visible", "revealed"):
        require(set(before[name + "_plot_ids"]) == {t["id"] for t in tiles if t[name]},
                "native witness starts in a different team plot mask")
    fixed = before["fixed_actors"]
    require(type(fixed) is list and fixed == after["fixed_actors"],
            "other units or cities changed during scout action")
    others = []
    for actor in fixed:
        items = actor.split(",")
        require(len(items) == 6 and items[0] == "u",
                "unexpected actor or city at unestablished opening")
        uid, _, x, y, ap = map(int, items[1:])
        others.append((uid, x, y, ap))
    require(sorted(others) == sorted((u["id"], *u["xy"], u["moves_remaining"])
                   for u in units if u["id"] != warrior["id"]),
            "fixed actors do not match opening capture")
    return before, after

# Original verified first-move receipt, not a general route or AP table.
FR2_FIRST_MOVE_SHA = "8b842739454233871d770f2ce4cd4650c4de643f76f7467303206e6b0456d138"


def deferred_opening_scout_step(capture, receipt):
    """Use a negative native path quote only in its matched T1 state.

    This conservatively suppresses a same-turn step. A deferred quote is not
    an executed move receipt, an AP cost, or proof for a different unit/fork.
    """
    require(digest(receipt) == FR2_FIRST_MOVE_SHA, "native scout path quote hash mismatch")
    before, after = bind_opening(capture, [read_json(line)
                                for line in receipt.decode("utf-8-sig").splitlines()])
    w = after["warrior"]
    require(before["warrior"]["plot"] == 2570 and w["plot"] == 2644
            and w["moves_remaining"] == 1 and after["turn"] == 1, "unexpected native quote context")
    rows = {row["target"]:row for row in after["adjacent"]}
    require(len(rows)==len(after["adjacent"]), "duplicate native quote target")
    deferred = set()
    for pid in (2645,2719):
        q=rows[pid]
        require(q["can_request"] is True and q["two_plot_path"] is True
                and q["path_turns"] == [1,2] and q["same_turn_quote"] is False
                and q["executed"] is False and q["ap_cost"] is None
                and q["units_present"] == 0
                and capture["map"]["tiles"][pid]["xy"] == q["xy"]
                and pid in after["visible_plot_ids"], "unexpected deferred quote")
        deferred.add(tuple(q["xy"]))
    visible = {tuple(capture["map"]["tiles"][i]["xy"]) for i in after["visible_plot_ids"]}
    revealed = {tuple(capture["map"]["tiles"][i]["xy"]) for i in after["revealed_plot_ids"]}
    initial = tuple(sorted((str(u["id"]),tuple(u["xy"]),u["moves_remaining"]) for u in
                           capture["units"] if u["type"]=="UNIT_SETTLER"))
    def allows(world, unit, target):
        if (world.turn!=1 or world.player!=after["player"] or target not in deferred
                or unit.id!=str(w["id"]) or unit.xy!=tuple(w["xy"]) or unit.moves_remaining!=1
                or world.cities or world.builders or len(world.scouts)!=1
                or world.visible!=visible or world.ever_revealed!=revealed):
            return True
        units = tuple(sorted((u.id,u.xy,u.moves_remaining) for u in world.units.values()))
        return units != initial
    return allows
