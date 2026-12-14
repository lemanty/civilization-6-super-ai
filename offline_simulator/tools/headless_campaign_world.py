"""Bounded offline campaign state with caller-supplied movement and sight.

No automatic pathfinding, generated native rules, or access to the running
game. Only the selector sees the public observation, never the scenario.
WAIT ends one settler's activity; the caller advances the shared world turn.
"""
from dataclasses import dataclass, replace

from headless_offline_policy_view import policy_inputs
from headless_settlement import distance
from headless_unit_env import ACTION_IDS, adjacent


def coordinate(xy):
    if not isinstance(xy, (tuple, list)) or len(xy) != 2 or any(type(v) is not int for v in xy):
        raise ValueError("expected integer coordinate pair")
    return tuple(xy)


@dataclass(frozen=True)
class Unit:
    id: str
    xy: tuple
    max_moves: int
    moves_remaining: int


class CampaignWorld:
    """Local settlers and cities on an explicit, directed, non-wrapping grid."""

    def __init__(self, *, tiles, edges, sight, settlers, visible, player=0,
                 layout="odd-r", turn=1, minimum_city_distance=4, scouts=(), scout_move_filter=None):
        if layout not in ("odd-r", "even-r", "axial"):
            raise ValueError("unsupported grid layout")
        if (type(player) is not int or player < 0 or type(turn) is not int or turn < 1
                or type(minimum_city_distance) is not int or minimum_city_distance < 1):
            raise ValueError("invalid starting turn, owner or spacing")
        self.player, self.layout, self.turn = player, layout, turn
        self.minimum_city_distance = minimum_city_distance
        self._start_turn = turn
        if scout_move_filter is not None and not callable(scout_move_filter):
            raise ValueError("scout move filter must be callable")
        self._scout_move_filter = scout_move_filter
        self._tiles = {}
        for xy, row in tiles.items():
            xy = coordinate(xy)
            if (row["terrain"] not in ("land", "water", "impassable")
                    or type(row["owner"]) is not int or row["owner"] < -1
                    or any(type(row[k]) is not bool for k in ("safe", "occupied", "site_allowed"))
                    or not isinstance(row["resource"], (type(None), str))):
                raise ValueError("invalid tile facts")
            terrain_type = row.get("terrain_type", row["terrain"])
            if not isinstance(terrain_type, str) or not terrain_type:
                raise ValueError("invalid terrain identifier")
            self._tiles[xy] = {k:row[k] for k in (
                "terrain", "owner", "safe", "occupied", "site_allowed", "resource")}
            self._tiles[xy]["terrain_type"] = terrain_type
        if not self._tiles:
            raise ValueError("empty grid")
        self._edges = {}
        self._outgoing = {}
        for (a,b), cost in edges.items():
            a,b=coordinate(a),coordinate(b)
            if (a not in self._tiles or b not in self._tiles or distance(a,b,layout) != 1
                    or type(cost) is not int or cost < 1):
                raise ValueError("missing, non-neighbor or invalid directed edge")
            self._edges[a,b] = cost
            self._outgoing.setdefault(a,{})[b] = cost
        self._sight = {coordinate(a):frozenset(coordinate(b) for b in cells)
                       for a,cells in sight.items()}
        if any(a not in self._tiles or a not in cells or not cells <= self._tiles.keys()
               for a,cells in self._sight.items()):
            raise ValueError("invalid explicit survey")
        self._initial_visible = frozenset(coordinate(a) for a in visible)
        if not self._initial_visible <= self._tiles.keys():
            raise ValueError("initial sight outside grid")
        self._units, self._cities, self._scouts = {}, {}, {}
        self._builders, self._builder_charges = {}, {}
        self._known_unit_ids = set()
        self._initial_reveals = set()
        self._ever_revealed = set()
        self._terrain_memory = {}
        self._record_sight(self._initial_visible)
        self._city_serial = 0
        for unit in settlers:
            if not isinstance(unit, Unit):
                raise ValueError("expected explicit initial Unit")
            if coordinate(unit.xy) not in self._initial_visible:
                raise ValueError("starting settler must be visible in supplied snapshot")
            self._put(unit)
        if not self._units:
            raise ValueError("campaign needs an initial settler")
        for scout in scouts:
            if not isinstance(scout, Unit) or coordinate(scout.xy) not in self._initial_visible:
                raise ValueError("scout requires visible starting placement")
            self._put(scout, self._scouts)

    @property
    def units(self):
        return dict(self._units)

    @property
    def cities(self):
        return dict(self._cities)

    @property
    def scouts(self):
        return dict(self._scouts)

    def _put(self, unit, target=None):
        if target is None:
            target = self._units
        xy = coordinate(unit.xy)
        if (not isinstance(unit.id, str) or not unit.id or unit.id in self._known_unit_ids
                or xy not in self._sight or xy not in self._tiles
                or type(unit.max_moves) is not int or unit.max_moves < 1
                or type(unit.moves_remaining) is not int or not 0 <= unit.moves_remaining <= unit.max_moves
                or not self._walkable(self._tiles[xy])
                or any(other.xy == xy for other in target.values())):
            raise ValueError("invalid or blocked unit placement")
        target[unit.id] = replace(unit, xy=xy)
        self._known_unit_ids.add(unit.id)

    def check_settler_spawn(self, xy):
        """Read-only preflight for the verified own-center, empty-layer case."""
        xy = coordinate(xy)
        if xy not in self._cities.values():
            raise ValueError("a produced settler must spawn on an own city center")
        if xy in self._occupied_on_layer():
            raise ValueError("settler spawn blocked by a same-layer civilian")
        return xy

    def spawn(self, unit_id, xy, max_moves):
        xy = self.check_settler_spawn(xy)
        self._put(Unit(unit_id, xy, max_moves, max_moves))

    @property
    def builders(self):
        return {k:(v,self._builder_charges[k]) for k,v in self._builders.items()}

    def spawn_builder(self, uid, city_id, max_moves, charges, *, remaining=0):
        """Insert an explicitly authorized existing Builder at its own city."""
        if city_id not in self._cities or type(charges) is not int or charges < 1:
            raise ValueError("builder needs an own city and explicit charges")
        xy = self._cities[city_id]
        if any(u.xy == xy for u in self._units.values()):
            raise ValueError("same-layer civilian already present")
        self._put(Unit(uid,xy,max_moves,remaining), self._builders)
        self._builder_charges[uid] = charges

    def _occupied_on_layer(self, *, scout=False, exclude=None):
        """Friendly occupancy for the current offline movement model."""
        rosters = (self._scouts,) if scout else (self._units, self._builders)
        return {u.xy for roster in rosters for uid, u in roster.items() if uid != exclude}

    def outgoing_edges(self, xy):
        """Only show surveyed routes between plots in the current sight."""
        origin = coordinate(xy)
        visible = self.visible
        if origin not in visible:
            return {}
        blocked = self._occupied_on_layer()
        return {d:c for d,c in self._outgoing.get(origin,{}).items()
                if d in visible and d in self._sight and d not in blocked
                and self._walkable(self._tiles[d])}

    def builder_steps(self, uid):
        """Visible neighboring edges only, not prospective visibility."""
        u = self._builders[uid]
        occupied = self._occupied_on_layer(exclude=uid)
        return {b:c for b,c in self._outgoing.get(u.xy,{}).items()
                if b in self.visible and b in self._sight and b not in occupied
                and self._walkable(self._tiles[b]) and c <= u.moves_remaining}

    def move_builder(self, uid, target):
        target = coordinate(target)
        cost = self.builder_steps(uid).get(target)
        if cost is None:
            raise ValueError("builder edge is not legal and visible")
        u = self._builders[uid]
        self._builders[uid] = replace(u,xy=target,moves_remaining=u.moves_remaining-cost)
        if self.turn == self._start_turn:
            self._initial_reveals.update(self._sight[target])
        self._record_sight(self.visible)

    def builder_mine_receipt(self, uid, *, tile, eligible_tiles):
        """Validate arrival; eligibility comes from the authoritative city ledger.

        Do not consume a world charge until the caller has applied the receipt.
        """
        u = self._builders[uid]
        xy = coordinate(tile)
        if xy != u.xy or u.moves_remaining < 1 or xy not in self.visible or xy not in eligible_tiles:
            raise ValueError("mine requires an arrived builder with movement on an eligible owned hill")
        return dict(unit_id=uid, turn=self.turn, xy=xy, city_id=eligible_tiles[xy],
                    charge_before=self._builder_charges[uid])

    def finish_builder_mine(self, receipt):
        uid = receipt["unit_id"]
        u = self._builders[uid]
        count = self._builder_charges[uid]
        if (receipt["turn"] != self.turn or tuple(receipt["xy"]) != u.xy
                or count != receipt["charge_before"] or u.moves_remaining < 1):
            raise ValueError("stale builder receipt")
        if count == 1:
            del self._builders[uid], self._builder_charges[uid]
        else:
            self._builder_charges[uid] = count - 1
            self._builders[uid] = replace(u,moves_remaining=0)

    def builder_harvest_receipt(self, uid, *, tile, city_id, resource):
        """Check a witnessed removable resource without changing world state."""
        xy = coordinate(tile)
        u, count = self.builders[uid]
        facts = self._tiles.get(xy)
        if (xy != u.xy or u.moves_remaining < 1 or count < 1 or xy not in self.visible
                or facts is None or facts["terrain"] != "land" or facts["owner"] != self.player
                or not facts["safe"] or facts["occupied"] or xy in self._cities.values()
                or not resource or facts["resource"] != resource):
            raise ValueError("harvest requires an arrived builder and verified owned resource")
        return dict(unit_id=uid, turn=self.turn, xy=xy, city_id=city_id,
                    charge_before=count, resource=resource)

    def finish_builder_harvest(self, receipt):
        current = self.builder_harvest_receipt(receipt["unit_id"], tile=receipt["xy"],
                      city_id=receipt["city_id"], resource=receipt["resource"])
        if current != receipt:
            raise ValueError("stale harvest receipt")
        uid = current["unit_id"]
        self.finish_builder_mine(current)  # same charge and retirement semantics
        self._tiles[current["xy"]]["resource"] = None

    def purchasable_land_radius(self, city_id, xy):
        """Narrow visible, unowned land filter, not a substitute for a priced menu."""
        xy = coordinate(xy)
        center = self._cities.get(city_id)
        if center is None or xy not in self.visible or xy not in self._sight[center]:
            return None
        tile = self._tiles[xy]
        radius = distance(center, xy, self.layout)
        if (not 1 <= radius <= 3 or tile["owner"] != -1 or not self._walkable(tile)
                or xy in self._occupied_on_layer() or xy in self._occupied_on_layer(scout=True)):
            return None
        return radius

    def claim_purchased_land(self, city_id, xy):
        xy = coordinate(xy)
        if self.purchasable_land_radius(city_id, xy) is None:
            raise ValueError("plot is not available for this city")
        self._tiles[xy]["owner"] = self.player

    def next_turn(self):
        self.turn += 1
        self._units = {k:replace(u,moves_remaining=u.max_moves) for k,u in self._units.items()}
        self._scouts = {k:replace(u,moves_remaining=u.max_moves) for k,u in self._scouts.items()}
        self._builders = {k:replace(u,moves_remaining=u.max_moves) for k,u in self._builders.items()}
        self._record_sight(self.visible)
        return self.turn

    @property
    def visible(self):
        # The seed snapshot is authorized T1 input. Thereafter actor/city
        # sight is exactly the explicit survey supplied for each position.
        if self.turn == self._start_turn:
            return self._initial_visible | self._initial_reveals
        visible = set()
        for a in {*self._cities.values(), *(u.xy for u in self._units.values()),
                  *(u.xy for u in self._scouts.values()), *(u.xy for u in self._builders.values())}:
            visible.update(self._sight[a])
        return frozenset(visible)

    def _record_sight(self, visible):
        self._ever_revealed.update(visible)
        for xy in visible:
            tile = self._tiles[xy]
            self._terrain_memory[xy] = (tile["terrain"], tile["terrain_type"])

    def _walkable(self, tile):
        return tile["terrain"] == "land" and tile["safe"] and not tile["occupied"] and tile["owner"] in (-1,self.player)

    def _site_allowed(self, xy, tile):
        return (xy in self._sight and tile["site_allowed"] and self._walkable(tile)
                and tile["owner"] == -1 and all(distance(xy,c,self.layout) >= self.minimum_city_distance
                                                 for c in self._cities.values()))

    @property
    def ever_revealed(self):
        return frozenset(self._ever_revealed)

    def _scout_step_allowed(self, unit, target):
        return self._scout_move_filter is None or self._scout_move_filter(self, unit, target)

    def _mask(self, unit, visible, last_turn, *, scout=False):
        occupied = self._occupied_on_layer(scout=scout, exclude=unit.id)
        choices = dict.fromkeys(ACTION_IDS, False)
        choices["WAIT"] = self.turn < last_turn and unit.moves_remaining > 0
        choices["FOUND"] = (not scout and unit.moves_remaining > 0
                            and self._site_allowed(unit.xy,self._tiles[unit.xy]))
        for i in range(6):
            target = adjacent(unit.xy,self.layout,i)
            cost = self._edges.get((unit.xy,target))
            if (target in visible and target in self._sight and target not in occupied
                    and self._walkable(self._tiles[target]) and cost is not None
                    and cost <= unit.moves_remaining
                    and (not scout or self._scout_step_allowed(unit,target))):
                choices[f"MOVE_D{i}"] = True
        return choices

    def observation_args(self, unit_id, terrain_scores, disclosed_resources=(),
                         resource_scores=None, last_turn=60, *, scout=False):
        if type(last_turn) is not int or last_turn < self.turn:
            raise ValueError("invalid decision horizon")
        roster = self._scouts if scout else self._units
        u = roster[unit_id]
        visible = self.visible
        occupied = self._occupied_on_layer(scout=scout, exclude=unit_id)
        # Remove the full terrain table before policy_inputs. Edges also
        # must be completely visible and traversable for this known unit.
        known={}
        for xy in visible:
            tile = self._tiles[xy]
            known[xy] = dict(tile, occupied=tile["occupied"] or xy in occupied,
                             site_allowed=xy not in occupied and self._site_allowed(xy,tile))
        edges = {(a,b):cost for a in known for b,cost in self._outgoing.get(a,{}).items()
                 if b in known and b in self._sight and not known[b]["occupied"] and self._walkable(known[b])
                 and (not scout or a != u.xy or self._scout_step_allowed(u,b))}
        return dict(state=dict(turn=self.turn,last_turn=last_turn,coordinate_layout=self.layout,
                    settler=dict(xy=u.xy,owner=self.player,max_moves=u.max_moves,moves_remaining=u.moves_remaining)),
                    tile_truth=known,visible=visible,known_edges=edges,
                    disclosed_resources=disclosed_resources,
                    mask=self._mask(u,visible,last_turn,scout=scout),
                    terrain_scores=terrain_scores,resource_scores=resource_scores)

    def observations(self, *args, **kwargs):
        args = self.observation_args(*args, **kwargs)
        observation, edges, scores = policy_inputs(**args)
        observation["explored_fog_terrain"] = [
            dict(xy=xy, terrain=terrain, terrain_type=kind)
            for xy, (terrain, kind) in sorted(self._terrain_memory.items())
            if xy not in args["visible"]
        ]
        return observation, edges, scores

    def act(self, unit_id, action_id, *, last_turn=60, scout=False):
        roster = self._scouts if scout else self._units
        u=roster[unit_id]
        if type(last_turn) is not int or last_turn < self.turn:
            raise ValueError("invalid decision horizon")
        if not isinstance(action_id,str) or not self._mask(u,self.visible,last_turn,scout=scout).get(action_id,False):
            raise ValueError("unknown or masked action")
        event=dict(turn=self.turn,unit_id=unit_id)
        if scout:
            event["unit_role"] = "scout"
        if action_id == "WAIT":
            roster[unit_id] = replace(u,moves_remaining=0)
            return dict(event,action="wait",xy=u.xy)
        if action_id == "FOUND":
            self._city_serial += 1
            city_id = f"city_{self._city_serial}"
            self._cities[city_id] = u.xy
            self._tiles[u.xy]["owner"] = self.player
            if self.turn == self._start_turn:
                self._initial_reveals.update(self._sight[u.xy])
            del self._units[unit_id]
            self._record_sight(self.visible)
            return dict(event,action="found",xy=u.xy,city_id=city_id,settler_consumed=True,
                        owned_cities=len(self._cities),founder=self.player,city_owner=self.player,
                        center_plot_owner_after=self.player)
        target=adjacent(u.xy,self.layout,int(action_id[-1]))
        cost=self._edges[u.xy,target]
        before_sight = self.visible if scout else ()
        roster[unit_id]=replace(u,xy=target,moves_remaining=u.moves_remaining-cost)
        if self.turn == self._start_turn:
            self._initial_reveals.update(self._sight[target])
        after_sight = self.visible
        event["moves_before"] = u.moves_remaining
        event["moves_after"] = roster[unit_id].moves_remaining
        if scout:
            event["newly_visible"] = sorted(after_sight - before_sight)
            event["lost_visible"] = sorted(before_sight - after_sight)
            event["newly_revealed"] = sorted(after_sight - self._ever_revealed)
        self._record_sight(after_sight)
        return dict(event,action="move",source=u.xy,xy=target,cost=cost)
