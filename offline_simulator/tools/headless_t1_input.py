"""Read a pinned native T1 opening into privileged engine state (never policy input).

The exporter does not prove the live mod set or the loaded file path. Its raw
capture checksum detects accidental edits, not deliberate replacement.
"""
import hashlib
import json
from pathlib import Path
import re

from headless_six_map_screen import OLD_MAPS
from native_t1_map_export import LEADERS, YIELDS


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(data):
    def object_hook(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(data, object_pairs_hook=object_hook)


def token(value, prefix, optional=False):
    return (type(value) is str and
            ((optional and value == "-") or re.fullmatch(prefix + r"_[A-Z0-9_]+", value)))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _grid_check(data):
    grid = data["map"]
    width, height = grid["width"], grid["height"]
    require(type(width) is int and type(height) is int and (width, height) == (74, 46),
            "wrong original Small grid dimensions")
    tiles = grid["tiles"]
    require(isinstance(tiles, list) and len(tiles) == width * height, "incomplete plot grid")
    coords = {}
    civilization = data["civilization"]
    raw_rows = [f"H|{width}|{height}|{len(tiles)}|{civilization}"]
    for i, tile in enumerate(tiles):
        ident = tile["id"]
        xy = tile["xy"]
        require(type(ident) is int and ident == i and isinstance(xy, list) and
                len(xy) == 2 and all(type(n) is int for n in xy), "invalid plot index or XY")
        x, y = xy
        require(0 <= x < width and 0 <= y < height and (x,y) not in coords,
                "invalid or duplicate plot coordinates")
        coords[x, y] = tile
        kinds = [tile[k] for k in ("terrain", "feature", "resource")]
        require(all(token(v, p, optional=j > 0) for j, (v, p) in
                    enumerate(zip(kinds, ("TERRAIN", "FEATURE", "RESOURCE")))), "invalid plot type")
        owner = tile["owner"]
        require(type(owner) is int and owner >= -1, "invalid plot ownership")
        flags = [tile[k] for k in ("revealed", "visible", "water", "impassable", "river")]
        require(all(type(v) is bool for v in flags) and (not flags[1] or flags[0]), "invalid plot flags")
        ylds = tile["yields"]
        require(isinstance(ylds, dict) and set(ylds) == set(YIELDS) and
                all(type(v) is int for v in ylds.values()), "incomplete or invalid plot yields")
        raw_rows.append("|".join(map(str, ("T", ident, x, y, *kinds, owner,
                       *(str(flag).lower() for flag in flags), *(ylds[k] for k in YIELDS)))))
    require(data["cities"] == [], "only unsettled native T1 is supported; city queues were not captured")
    units = data["units"]
    require(isinstance(units, list) and bool(units), "missing local starting units")
    ids = set()
    settlers = 0
    for unit in units:
        uid, xy, kind, moves = (unit[k] for k in ("id", "xy", "type", "moves_remaining"))
        require(type(uid) is int and uid >= 0 and uid not in ids and isinstance(xy, list) and
                len(xy) == 2 and all(type(n) is int for n in xy) and tuple(xy) in coords and
                token(kind, "UNIT") and type(moves) is int and moves >= 0, "invalid local starting unit")
        ids.add(uid)
        require(coords[tuple(xy)]["visible"], "local unit tile must be visible")
        settlers += kind == "UNIT_SETTLER"
        raw_rows.append(f"U|{uid}|{xy[0]}|{xy[1]}|{kind}|{moves}")
    require(settlers > 0, "missing local starting settler")
    return digest(";".join(raw_rows).encode())


def load_native_t1(capture_path, *, slot, pinned_maps_path, rules_catalog_path):
    """Load authoritative fields from a complete capture; raise ValueError on shape/identity errors."""
    require(slot in OLD_MAPS, "slot is not one of the six pinned originals")
    data = read_json(Path(capture_path).read_bytes())
    pinned = read_json(Path(pinned_maps_path).read_bytes())
    rules = Path(rules_catalog_path).read_bytes()
    try:
        rows = [row for row in pinned if row["slot"] == slot]
        require(len(rows) == 1, "pinned manifest entry not unique")
        group = slot[5:7]
        parent_sha = rows[0]["sha"].lower()
        require(re.fullmatch(r"[0-9a-f]{64}", parent_sha) and parent_sha[:8] == slot[-8:].lower(),
                "invalid pinned SHA")
        expected = dict(slot=slot, turn=1, player=0, map_id=OLD_MAPS[slot], leader=LEADERS[group],
                        ruleset="RULESET_EXPANSION_2", game_speed="GAMESPEED_ONLINE")
        identity = data["identity"]
        require(data["schema"] == "civ6-native-t1-map-v1" and identity == expected and
                type(identity["turn"]) is int and type(identity["player"]) is int and
                data["civilization"] == {"FR": "CIVILIZATION_FRANCE", "JP": "CIVILIZATION_JAPAN"}[group],
                "capture identity does not match pinned T1")
        provenance = data["provenance"]
        require(provenance["parent_sha256"] == parent_sha, "capture parent SHA mismatch")
        require(provenance["rules_catalog_sha256"] == digest(rules) and
                provenance["rules_catalog"] == read_json(rules)["provenance"],
                "capture rules catalog mismatch")
        require(provenance["capture_sha256"] == _grid_check(data), "capture payload checksum mismatch")
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("capture or input manifest is missing required fields or has malformed structure") from exc
    return data
