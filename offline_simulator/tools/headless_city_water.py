"""Private world-side starting housing; connected water size is a hypothesis."""
from pathlib import Path
import sqlite3

from headless_unit_env import adjacent

KEYS = dict(dry="CITY_POPULATION_NO_WATER", coast="CITY_POPULATION_COAST",
            fresh="CITY_POPULATION_RIVER_LAKE", max_lake="LAKE_MAX_AREA_SIZE")


def _settings(rows):
    relevant = set(KEYS.values())
    found = {}
    for name,value in rows:
        if name in relevant:
            if name in found:
                raise ValueError("duplicate original housing setting")
            found[name] = value
    if found.keys() != relevant:
        raise ValueError("missing original housing setting")
    values = {k:int(found[v]) for k,v in KEYS.items()}
    if not 0 < values["dry"] < values["coast"] < values["fresh"] or values["max_lake"] < 1:
        raise ValueError("invalid original housing settings")
    return values


def read_settings(db):
    uri = Path(db).resolve().as_uri() + "?mode=ro&immutable=1"
    with sqlite3.connect(uri, uri=True) as conn:
        return _settings(conn.execute("SELECT Name, Value FROM GlobalParameters WHERE Name IN (?,?,?,?)",
                                      tuple(KEYS.values())))


def catalog_settings(catalog):
    """Allow cloud replays to use the pinned export instead of a live DB."""
    return _settings((r["Name"],r["Value"]) for r in catalog["tables"]["GlobalParameters"])


class CityWater:
    def __init__(self, grid, settings, *, wrap_x):
        self.width, self.height = grid["width"], grid["height"]
        self.wrap_x = wrap_x
        self.settings = settings
        self.tiles = {tuple(t["xy"]):t for t in grid["tiles"]}
        if set(self.tiles) != {(x,y) for x in range(self.width) for y in range(self.height)}:
            raise ValueError("complete native map required for water classification")
        todo = {xy for xy,t in self.tiles.items() if t["water"]}
        self.water_sizes = {}
        while todo:
            xy = todo.pop()
            area, stack = [xy], [xy]
            while stack:
                for other in self.neighbors(stack.pop()):
                    if other in todo:
                        todo.remove(other)
                        area.append(other)
                        stack.append(other)
            self.water_sizes.update(dict.fromkeys(area,len(area)))

    def neighbors(self, xy):
        for d in range(6):
            x,y = adjacent(xy,"odd-r",d)
            if self.wrap_x:
                x %= self.width
            if 0 <= x < self.width and 0 <= y < self.height:
                yield x,y

    def starting_housing(self, xy):
        tile = self.tiles[xy]
        if tile["water"] or tile["impassable"]:
            raise ValueError("expected legal land center")
        neighbors = list(self.neighbors(xy))
        if tile["river"]:
            source, amount = "river", "fresh"
        elif any(self.tiles[k]["feature"] == "FEATURE_OASIS" for k in neighbors):
            source, amount = "oasis", "fresh"
        elif any(0 < self.water_sizes.get(k,0) <= self.settings["max_lake"] for k in neighbors):
            source, amount = "lake_candidate", "fresh"
        elif any(k in self.water_sizes for k in neighbors):
            source, amount = "coast_candidate", "coast"
        else:
            source, amount = "dry", "dry"
        return source,self.settings[amount]
