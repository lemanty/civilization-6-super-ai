import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from headless_static_yields import StaticYields, TileYields


class StaticYieldsTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "rules.sqlite"
        with sqlite3.connect(self.db) as db:
            db.execute("CREATE TABLE Yields(YieldType)")
            db.executemany("INSERT INTO Yields VALUES(?)",
                           [("YIELD_" + name.upper(),) for name in TileYields._fields])
            for name, types, rows in [
                ("Terrain", ["TERRAIN_TUNDRA", "TERRAIN_MOUNTAIN"], [("TERRAIN_TUNDRA", "YIELD_FOOD", 1)]),
                ("Feature", ["FEATURE_FOREST"], [("FEATURE_FOREST", "YIELD_PRODUCTION", 1)]),
                ("Resource", ["RESOURCE_IRON", "RESOURCE_TEST"],
                 [("RESOURCE_IRON", "YIELD_SCIENCE", 1), ("RESOURCE_TEST", "YIELD_FOOD", -1)]),
            ]:
                db.execute(f"CREATE TABLE {name}s({name}Type)")
                db.executemany(f"INSERT INTO {name}s VALUES(?)", [(key,) for key in types])
                db.execute(f"CREATE TABLE {name}_YieldChanges({name}Type, YieldType, YieldChange)")
                db.executemany(f"INSERT INTO {name}_YieldChanges VALUES(?, ?, ?)", rows)
        db.close()
        self.catalog = StaticYields.from_db(self.db)

    def test_composed_intrinsic_components(self):
        self.assertEqual(self.catalog.static_yields("TERRAIN_TUNDRA", "FEATURE_FOREST", "RESOURCE_IRON"),
                         TileYields(1, 1, 0, 1, 0, 0))
        self.assertEqual(self.catalog.static_yields("TERRAIN_TUNDRA", resource="RESOURCE_TEST").food, 0)
        self.assertEqual(self.catalog.static_yields("TERRAIN_MOUNTAIN"), TileYields(0, 0, 0, 0, 0, 0))

    def test_visibility_excludes_undisclosed_resource(self):
        public = self.catalog.visible_yields("TERRAIN_TUNDRA", "FEATURE_FOREST")
        self.assertEqual(public, TileYields(1, 1, 0, 0, 0, 0))
        disclosed = self.catalog.visible_yields("TERRAIN_TUNDRA", "FEATURE_FOREST",
                                                disclosed_resource="RESOURCE_IRON")
        self.assertEqual(disclosed.science, 1)

    def test_exported_tables_match_db_and_reject_duplicates(self):
        names = ("Yields", "Terrains", "Features", "Resources",
                 "Terrain_YieldChanges", "Feature_YieldChanges", "Resource_YieldChanges")
        with sqlite3.connect(self.db) as db:
            db.row_factory = sqlite3.Row
            tables = {name: [dict(row) for row in db.execute("SELECT * FROM " + name)] for name in names}
        args = ("TERRAIN_TUNDRA", "FEATURE_FOREST", "RESOURCE_IRON")
        self.assertEqual(StaticYields.from_catalog({"tables": tables}).static_yields(*args),
                         self.catalog.static_yields(*args))
        tables["Feature_YieldChanges"].extend(tables["Feature_YieldChanges"][:1])
        with self.assertRaisesRegex(ValueError, "invalid Feature yield row"):
            StaticYields.from_catalog({"tables": tables})

    def test_unknown_is_not_zero(self):
        for row in [("MISSING",), ("TERRAIN_TUNDRA", "MISSING"), ("TERRAIN_TUNDRA", None, "MISSING")]:
            with self.assertRaises(KeyError):
                self.catalog.static_yields(*row)

    def test_duplicate_row_is_rejected(self):
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO Terrain_YieldChanges VALUES('TERRAIN_TUNDRA','YIELD_FOOD',5)")
        db.close()
        with self.assertRaisesRegex(ValueError, "duplicate Terrain"):
            StaticYields.from_db(self.db)


if __name__ == "__main__":
    unittest.main()
