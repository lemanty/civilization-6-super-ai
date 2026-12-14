"""Adapt a pinned native T1 capture and explicit scoped evidence to CampaignWorld.

The capture identifies the map and starting fog. The sidecar supplies movement,
sight and founding evidence absent from the capture. Missing rows grant no action.
This does not model native AI, wrap seams or dynamic native parity.
"""
from pathlib import Path

from headless_campaign_world import CampaignWorld, Unit
from headless_t1_input import load_native_t1, read_json, require

SCHEMA = "civ6-native-campaign-evidence-v1"
HASHES = ("parent_sha256", "rules_catalog_sha256", "capture_sha256")


def load_native_campaign_world(capture_path, *, slot, pinned_maps_path,
                               rules_catalog_path, sidecar_path):
    """Initialize a bounded world, not an observation or parity claim."""
    capture = load_native_t1(capture_path, slot=slot, pinned_maps_path=pinned_maps_path,
                             rules_catalog_path=rules_catalog_path)
    sidecar = read_json(Path(sidecar_path).read_bytes())
    try:
        return _build(capture, sidecar)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("missing or malformed campaign evidence fields") from exc


def _build(capture, sidecar, *, scout_move_filter=None):
    identity = capture["identity"]
    expected = dict(identity, **{k: capture["provenance"][k] for k in HASHES})
    require(sidecar["schema"] == SCHEMA and sidecar["capture"] == expected,
            "sidecar does not match verified capture identity and hashes")
    require(all(type(sidecar["capture"][k]) is int for k in ("turn", "player")),
            "invalid sidecar identity types")
    rows = capture["map"]["tiles"]

    def tile_id(value):
        require(type(value) is int and 0 <= value < len(rows), "invalid sidecar plot id")
        return value

    def xy(pid):
        return tuple(rows[tile_id(pid)]["xy"])

    scope = {}
    for row in sidecar["plots"]:
        pid = tile_id(row["id"])
        require(pid not in scope and all(type(row[k]) is bool for k in
                ("safe", "occupied", "site_allowed")), "invalid or duplicate sidecar plot evidence")
        sight_ids = row["sight"]
        require(type(sight_ids) is list and all(type(s) is int for s in sight_ids)
                and len(set(sight_ids)) == len(sight_ids) and pid in sight_ids,
                "sight must be explicit, unique and include origin")
        require(not row["site_allowed"] or (row["safe"] and not row["occupied"]
                and rows[pid]["owner"] == -1 and not rows[pid]["water"] and not rows[pid]["impassable"]),
                "sidecar founding contradicts authoritative tile facts")
        scope[pid] = (row, tuple(xy(s) for s in sight_ids))
    require(bool(scope), "missing movement and founding evidence scope")

    tiles = {}
    for row in rows:
        data = scope[row["id"]][0] if row["id"] in scope else {}
        terrain = "impassable" if row["impassable"] else "water" if row["water"] else "land"
        tiles[tuple(row["xy"])] = dict(owner=row["owner"], terrain=terrain,
            terrain_type=row["terrain"], resource=None if row["resource"] == "-" else row["resource"],
            safe=data.get("safe", False), occupied=data.get("occupied", False),
            site_allowed=data.get("site_allowed", False))
    edges = {}
    for row in sidecar["edges"]:
        a, b = tile_id(row["from"]), tile_id(row["to"])
        key = (xy(a), xy(b))
        require(a in scope and b in scope and key not in edges,
                "duplicate edge or no explicit endpoint evidence")
        require(all(t["terrain"] == "land" and t["safe"] and not t["occupied"]
                    and t["owner"] in (-1, identity["player"]) for t in (tiles[key[0]], tiles[key[1]])),
                "sidecar walk edge contradicts authoritative or scoped tile facts")
        edges[key] = row["cost"]

    # Position and current movement come only from the verified T1 capture.
    # Sidecar rows supply caps, never alternate placements or actions.
    def starting_units(kind, caps, label):
        units = {u["id"]:u for u in capture["units"] if u["type"] == kind}
        max_moves = {}
        for row in caps:
            ident, cap = row["id"], row["max_moves"]
            require(type(ident) is int and ident in units and ident not in max_moves
                    and type(cap) is int and cap > 0 and units[ident]["moves_remaining"] <= cap,
                    f"invalid or duplicate {label} movement cap")
            max_moves[ident] = cap
        require(max_moves.keys() == units.keys(),
                f"all starting {label}s require explicit movement cap")
        return [Unit(str(k), tuple(u["xy"]), max_moves[k], u["moves_remaining"])
                for k, u in units.items()]

    settlers = starting_units("UNIT_SETTLER", sidecar["settlers"], "settler")
    scouts = starting_units("UNIT_WARRIOR", sidecar.get("warriors", []), "warrior")
    return CampaignWorld(tiles=tiles, edges=edges,
                         sight={xy(pid):s for pid, (_, s) in scope.items()},
                         settlers=settlers,
                         visible=[tuple(row["xy"]) for row in rows if row["visible"]],
                         player=identity["player"], turn=identity["turn"],
                         layout=sidecar["layout"], minimum_city_distance=sidecar["minimum_city_distance"],
                         scouts=scouts, scout_move_filter=scout_move_filter)
