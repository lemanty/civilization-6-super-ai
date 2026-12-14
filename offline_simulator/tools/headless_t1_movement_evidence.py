"""Settler movement inputs supported by a deliberately narrow evidence scope.

Intrinsic movement costs do not prove edge legality. The caller must supply
the positive one-edge context explicitly. A neighboring map tile, a path quote,
or the absence of a river flag on just one tile cannot substitute for it.
"""
from dataclasses import dataclass
import json
from pathlib import Path

from headless_campaign_world import coordinate
from headless_settlement import distance


@dataclass(frozen=True)
class EdgeWitness:
    turn: int
    uid: int
    origin: tuple
    destination: tuple
    consumed: int
    before_ap: int
    after_ap: int
    terrain: str
    feature: str
    intrinsic_terrain_cost: int
    intrinsic_feature_change: int
    destination_touches_river: bool


def read_executed_settler_edge(path, *, layout="odd-r"):
    """One archived readback, not a transferable legality or path statement."""
    rows = [json.loads(s) for s in Path(path).read_text(encoding="utf-8-sig").splitlines()]
    if len(rows) != 3 or [r.get("stage") for r in rows] != ["before", "ack", "after"]:
        raise ValueError("need exactly one movement request and readback")
    before, ack, after = rows
    turn, uid, a, b = (before[k] for k in ("turn", "uid", "origin", "dest"))
    a,b = coordinate(a), coordinate(b)
    if (type(turn) is not int or turn < 1 or type(uid) is not int or uid < 0 or
            distance(a,b,layout) != 1 or ack.get("value") != "requested_once" or
            any(r["turn"] != turn or r["uid"] != uid or coordinate(r["origin"]) != a or
                coordinate(r["dest"]) != b for r in (ack, after))):
        raise ValueError("movement stages refer to different contexts")
    pre, post = (r["native"] for r in (before,after))
    if (len(pre) != 11 or len(post) != 11 or pre[3] != "UNIT_SETTLER"
            or pre[3:8] != post[3:8] or tuple(map(int,pre[:2])) != a
            or tuple(map(int,post[:2])) != b or pre[10] not in ("true","false")
            or post[10] != pre[10]):
        raise ValueError("native arrival or terrain inconsistent")
    start, end, consumed = int(pre[2]), int(post[2]), after.get("consumed")
    if type(consumed) is not int or not (0 <= end < start) or consumed != start-end:
        raise ValueError("AP discrepancy in movement readback")
    return EdgeWitness(turn,uid,a,b,consumed,start,end,pre[4],pre[5],
                       int(pre[6]),int(pre[7]),pre[10]=="true")


def bounded_edges(catalog, tiles, edge_context, *, layout="odd-r"):
    """Return catalog costs only for explicitly supported bare land edges.

    tiles keys are coordinates; rows supply 'terrain' and explicit 'feature'
    (None or '-' for absent). edge_context keys are directed coordinate pairs;
    rows explicitly attest no river, no road, no ZOC, two safe/passable ends,
    and no active movement modifier. An unsupported or unobserved context is
    omitted, never represented as free to traverse.
    """
    tables = catalog["tables"]
    settler, = [r for r in tables["Units"] if r["UnitType"] == "UNIT_SETTLER"]
    cap=settler["BaseMoves"]
    if (settler["Domain"] != "DOMAIN_LAND" or settler["IgnoreMoves"] != 0
            or type(cap) is not int or cap < 1):
        raise ValueError("unsupported settler rules")
    terrains = {r["TerrainType"]:r for r in tables["Terrains"]}
    result = {}
    for (a,b), evidence in edge_context.items():
        a,b = coordinate(a),coordinate(b)
        if a not in tiles or b not in tiles or distance(a,b,layout) != 1:
            raise ValueError("unknown or non-adjacent edge")
        if (any(evidence.get(k) is not False for k in ("river_crossing","road","zoc","movement_modifier"))
                or evidence.get("safe_and_passable") is not True):
            continue
        rows = [tiles[a],tiles[b]]
        if any("feature" not in r or r["feature"] not in (None,"-") for r in rows):
            continue
        raw = [terrains[r["terrain"]] for r in rows]
        if any(v["Water"] != 0 or v["Impassable"] != 0 for v in raw):
            continue
        cost=raw[1]["MovementCost"]
        if type(cost) is int and 0 < cost <= cap:
            result[a,b] = cost
    return result
