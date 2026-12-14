"""Exploratory FR2 rules where exact native path/sight evidence is missing.

Only simulation truth contains unrevealed terrain. No later native snapshot
or native second-city coordinate is used in map generation or decisions.
"""
from headless_native_campaign_input import _build
from headless_settlement import distance
from headless_unit_env import adjacent


def approximate_world(capture, original, catalog, center, *, river_edges=None, scout_move_filter=None):
    by_xy = {tuple(t["xy"]):t for t in capture["map"]["tiles"]}
    initial_sight = [t["id"] for t in by_xy.values() if t["visible"]]
    land = {xy:t for xy,t in by_xy.items() if not t["water"] and not t["impassable"]
            and t["owner"] in (-1,0) and distance(center,xy,"odd-r") <= 6}
    rows = catalog["tables"]
    terrain = {r["TerrainType"]:r["MovementCost"] for r in rows["Terrains"]}
    features = {r["FeatureType"]:r["MovementChange"] for r in rows["Features"]}
    warrior, = [u for u in capture["units"] if u["type"]=="UNIT_WARRIOR"]
    raw, = [u for u in rows["Units"] if u["UnitType"]=="UNIT_WARRIOR"]
    cap = raw["BaseMoves"]
    if cap != 2 or warrior["moves_remaining"] != cap:
        raise ValueError("pilot scope requires unmodified AP2 warrior")
    blocked = set(map(tuple,river_edges or ()))
    scope, edges = [], []
    for xy,t in land.items():
        sight = set(initial_sight) if xy == center else set()
        if xy != center:  # Do not expose prospective sight until visiting a location.
            sight = {v["id"] for a,v in by_xy.items() if distance(xy,a,"odd-r") <= 2}
        scope.append(dict(id=t["id"],safe=True,occupied=False,
                          site_allowed=t["owner"] == -1,sight=sorted(sight)))
        for d in range(6):
            dest = adjacent(xy,"odd-r",d)
            if dest not in land:
                continue
            b = land[dest]
            # A known wet edge is not an independently verified movement
            # quote. Omit it in the no-crossing proof run, not in the game.
            if tuple(sorted((t["id"],b["id"]))) in blocked:
                continue
            # Tile-level river flags cannot say which of six edges crosses.
            # Use intrinsic cost only in this exploratory shadow. It can
            # underestimate a true crossing; the strict importer still
            # requires explicit directional evidence before permitting one.
            cost = max(1,min(2,terrain[b["terrain"]] + features.get(b["feature"],0)))
            edges.append(dict(zip(("from","to","cost"),(t["id"],b["id"],cost))))
    side = dict(original, plots=scope, edges=edges, minimum_city_distance=4,
                warriors=[dict(id=warrior["id"], max_moves=cap)])
    return _build(capture, side, scout_move_filter=scout_move_filter)


def scout_frontier_policy():
    """Choose through the current legal mask; never consult private map state."""
    visited = set()
    def policy(obs, edges, sites):
        xy = tuple(obs["settler"]["xy"])
        visited.add(xy)
        allowed = dict(zip(obs["action_ids"],obs["legal_action_mask"],strict=True))
        if sites and obs["turn"] > 1:
            return "WAIT"  # Maintain sight after finding a potential city.
        known = {tuple(t["xy"]) for t in obs["visible_tiles"]}
        layout = obs["coordinate_layout"]
        possible = []
        for d in range(6):
            key = f"MOVE_D{d}"
            if not allowed[key]:
                continue
            target = adjacent(xy,layout,d)
            frontier = sum(adjacent(target,layout,n) not in known for n in range(6))
            possible.append((target not in visited,frontier,-edges[xy,target],key))
        return max(possible)[-1] if possible else "WAIT"
    return policy
