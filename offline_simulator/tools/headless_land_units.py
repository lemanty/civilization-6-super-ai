"""Catalog-backed one-edge movement for externally controlled land units.

Initial scope: explicit local axial maps with flat land/hills, no roads, rivers,
embarkation, ZOC, combat, fog discovery, stack exceptions or last-AP override.
An edge with unmodeled context cannot be selected. Nothing picks a path.
"""
from dataclasses import dataclass, replace
import argparse
import json
from pathlib import Path

DIRECTIONS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))
WAIT = "end_turn"


def native_one_edge_is_current_turn(path, *, source_plot, target_plot):
    """Classify a path estimate, not an execution result or a persisted order."""
    if not isinstance(path,dict) or path.get("plots") != [source_plot,target_plot]:
        raise ValueError("need a verified native path of exactly one directed edge")
    turns=path.get("turns")
    if (not isinstance(turns,list) or len(turns)!=2 or
        any(type(t) is not int or t<0 for t in turns) or turns[1]<turns[0]):
        raise ValueError("missing or invalid native path turn offsets")
    return turns[0]==turns[1]


def native_edge_arrival_observed(*, start, readback, target_plot):
    """Check stable (turn, unit id, plot) snapshots, without predicting auto-move."""
    for sample in (start, readback):
        if (not isinstance(sample, tuple) or len(sample) != 3
                or any(type(value) is not int or value < 0 for value in sample)):
            raise ValueError("need a native (turn, unit id, plot) snapshot")
    if (type(target_plot) is not int or target_plot < 0 or start[2] == target_plot
            or start[1] != readback[1] or readback[0] < start[0]):
        raise ValueError("invalid or unrelated movement witness")
    return readback[2] == target_plot


@dataclass(frozen=True)
class Unit:
    id: int
    kind: str
    xy: tuple
    remaining: int
    max_moves: int
    sight_range: int


@dataclass(frozen=True)
class State:
    turn: int
    units: tuple


class LandMovement:
    def __init__(self, catalog, tiles, initial_units, *, turn=1, measured_edges=()):
        native = catalog["tables"]
        terrain = {r["TerrainType"]: r for r in native["Terrains"]}
        types = {r["UnitType"]: r for r in native["Units"]}
        self.known = {}
        self.land = set()
        for q in tiles:
            xy = tuple(q["xy"])
            if len(xy) != 2 or any(type(x) is not int for x in xy) or xy in self.known:
                raise ValueError("bad or duplicate axial coordinate")
            t = terrain[q["terrain"]]
            if q["visible"] is not True:
                continue
            cost = t["MovementCost"]
            if type(cost) is not int or cost < 1:
                raise ValueError("unsupported terrain cost")
            # No inferred cost for a feature, road, boundary or action context.
            usable = (not t["Water"] and not t["Impassable"] and q["base_cost_only"] is True)
            if not t["Water"] and not t["Impassable"]:
                self.land.add(xy)
            self.known[xy] = (q["terrain"], cost if usable else None)
        self.measured = {}
        for row in measured_edges:
            src, dst = tuple(row["from"]), tuple(row["to"])
            cost, kind = row["cost"], row["unit"]
            edge = kind,src,dst
            if (src not in self.land or dst not in self.land or edge in self.measured
                or tuple(b-a for a,b in zip(src,dst,strict=True)) not in DIRECTIONS
                or kind not in types or types[kind]["Domain"]!="DOMAIN_LAND"
                or type(cost) is not int or cost<1 or not isinstance(row.get("evidence"),str)
                or not row["evidence"].strip()):
                raise ValueError("unsupported measured movement edge")
            self.measured[edge]=cost
        seeds = []
        for q in initial_units:
            raw = types[q["kind"]]
            moves, sight = raw["BaseMoves"], raw["BaseSightRange"]
            uid = q["id"]
            xy = tuple(q["xy"])
            if (type(uid) is not int or uid < 0 or raw["Domain"] != "DOMAIN_LAND" or raw["IgnoreMoves"]
                    or type(moves) is not int or moves < 1 or type(sight) is not int or sight < 0
                    or xy not in self.known or self.known[xy][1] is None
                    or any(u.id == uid or u.xy == xy for u in seeds)):
                raise ValueError("unsupported land-unit starting state")
            seeds.append(Unit(uid, q["kind"], xy, moves, moves, sight))
        if not seeds or type(turn) is not int or turn < 0:
            raise ValueError("need at least one land unit and a nonnegative start turn")
        self.initial = State(turn, tuple(sorted(seeds, key=lambda u: u.id)))
        self.action_ids = (WAIT,) + tuple(f"move:{u.id}:{i}" for u in self.initial.units for i in range(6))
        self.state = self.initial

    def reset(self):
        self.state = self.initial
        return self.observation()

    def _moves(self, state):
        moves = {WAIT: None}
        occupied = {u.xy for u in state.units}
        for u in state.units:
            for i, (x, y) in enumerate(DIRECTIONS):
                dest = (u.xy[0] + x, u.xy[1] + y)
                cost = self.measured.get((u.kind,u.xy,dest))
                if cost is None and self.known[u.xy][1] is not None:
                    _, cost = self.known.get(dest, (None, None))
                if cost is not None and cost <= u.remaining and dest not in occupied:
                    moves[f"move:{u.id}:{i}"] = (u.id, dest, cost)
        return moves

    def observation(self):
        legal = self._moves(self.state)
        return dict(turn=self.state.turn, action_ids=self.action_ids,
                    action_mask=tuple(x in legal for x in self.action_ids),
                    visible_tiles=[dict(xy=xy, terrain=t, base_cost=cost)
                                   for xy, (t, cost) in sorted(self.known.items())],
                    units=[dict(id=u.id, kind=u.kind, xy=u.xy, movement=u.remaining,
                                base_moves=u.max_moves, base_sight_range=u.sight_range)
                           for u in self.state.units])

    def step(self, action_id):
        moves = self._moves(self.state)
        if not isinstance(action_id, str) or action_id not in moves:
            raise ValueError("action is not legal in the current observation")
        if action_id == WAIT:
            self.state = State(self.state.turn+1, tuple(replace(u, remaining=u.max_moves) for u in self.state.units))
        else:
            uid, dest, cost = moves[action_id]
            self.state = replace(self.state, units=tuple(replace(u, xy=dest, remaining=u.remaining-cost)
                                                         if u.id == uid else u for u in self.state.units))
        return self.observation()


def demo(catalog):
    tiles = [dict(xy=(q, 0), terrain=terrain, visible=True, base_cost_only=True)
             for q, terrain in enumerate(("TERRAIN_GRASS", "TERRAIN_GRASS_HILLS", "TERRAIN_GRASS",
                                          "TERRAIN_GRASS", "TERRAIN_GRASS"))]
    env = LandMovement(catalog, tiles, [
        dict(id=10, kind="UNIT_SETTLER", xy=(0, 0)),
        dict(id=20, kind="UNIT_SCOUT", xy=(3, 0)),
    ])
    # The same environment sees different choices of the caller. No AI or solver.
    first = env.step("move:10:0")
    env.reset()
    second = env.step("move:20:0")
    return dict(simulation_only=True, native_evidence_validated=False, fixture="synthetic_axial_tiles",
                rules=catalog["provenance"], externally_selected=[
                    {"action": "move:10:0", "units": first["units"]},
                    {"action": "move:20:0", "units": second["units"]},
                ])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(demo(json.loads(a.catalog.read_text(encoding="utf-8-sig"))), indent=2))
