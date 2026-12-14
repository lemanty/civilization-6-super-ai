"""Intrinsic Civ VI plot yields from the installed gameplay database.

This is the sum of terrain, feature and resource yield rows, NOT an emulation
of Plot:GetYield. Adjacency, natural-wonder side effects, improvements, city
changes, policies and other modifiers are outside this catalog. Engine truth
must not be sent to the policy; use the already fog-filtered/disclosed plot
fields with visible_yields instead.
"""
from contextlib import closing
from pathlib import Path
import sqlite3
from typing import NamedTuple


class TileYields(NamedTuple):
    food: int
    production: int
    gold: int
    science: int
    culture: int
    faith: int


_YIELD_TYPES = tuple("YIELD_" + name.upper() for name in TileYields._fields)
_ZERO = TileYields(0, 0, 0, 0, 0, 0)
_NAMES = (("Terrain", "Terrains"), ("Feature", "Features"), ("Resource", "Resources"))


class StaticYields:
    def __init__(self, terrain, features, resources):
        self._terrain = terrain
        self._features = features
        self._resources = resources

    @classmethod
    def from_db(cls, db):
        uri = Path(db).resolve().as_uri() + "?mode=ro"
        result = []
        with closing(sqlite3.connect(uri, uri=True)) as conn:
            yield_types = {row[0] for row in conn.execute("SELECT YieldType FROM Yields")}
            if yield_types != set(_YIELD_TYPES):
                raise ValueError("unexpected yield types in gameplay database")
            for name, types_table in _NAMES:
                column = name + "Type"
                # The table/column names are constants above, not input.
                table = {key: list(_ZERO) for (key,) in conn.execute(f"SELECT {column} FROM {types_table}")}
                if not table:
                    raise ValueError(f"empty {types_table} catalog")
                seen = set()
                for key, kind, amount in conn.execute(
                    f"SELECT {column}, YieldType, YieldChange FROM {name}_YieldChanges"
                ):
                    if key not in table or kind not in yield_types or type(amount) is not int:
                        raise ValueError(f"invalid {name} yield row: {(key, kind, amount)!r}")
                    pair = (key, kind)
                    if pair in seen:
                        raise ValueError(f"duplicate {name} yield row: {pair!r}")
                    seen.add(pair)
                    table[key][_YIELD_TYPES.index(kind)] = amount
                result.append({key: TileYields(*yields) for key, yields in table.items()})
        return cls(*result)

    @classmethod
    def from_catalog(cls, catalog):
        """Read the exported installed rules; fail closed on missing tables."""
        tables = catalog["tables"]
        if {row["YieldType"] for row in tables["Yields"]} != set(_YIELD_TYPES):
            raise ValueError("unexpected yield types in gameplay catalog")
        result = []
        for name, types_table in _NAMES:
            column = name + "Type"
            keys = [row[column] for row in tables[types_table]]
            if not keys or len(keys) != len(set(keys)):
                raise ValueError(f"empty or duplicate {types_table} catalog")
            values = {key: list(_ZERO) for key in keys}
            seen = set()
            for row in tables[name + "_YieldChanges"]:
                key, kind, amount = row[column], row["YieldType"], row["YieldChange"]
                if key not in values or kind not in _YIELD_TYPES or type(amount) is not int or (key, kind) in seen:
                    raise ValueError(f"invalid {name} yield row: {(key, kind, amount)!r}")
                values[key][_YIELD_TYPES.index(kind)] = amount
                seen.add((key, kind))
            result.append({key: TileYields(*yields) for key, yields in values.items()})
        return cls(*result)

    def static_yields(self, terrain, feature=None, resource=None):
        """Intrinsic sum for authoritative simulation state, not policy input."""
        values = (
            self._terrain[terrain],
            _ZERO if feature is None else self._features[feature],
            _ZERO if resource is None else self._resources[resource],
        )
        return TileYields(*map(sum, zip(*values)))

    def visible_yields(self, terrain, feature=None, *, disclosed_resource=None):
        """Only call on a visible plot; pass no resource unless already disclosed."""
        return self.static_yields(terrain, feature, disclosed_resource)
