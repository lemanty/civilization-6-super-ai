import unittest
from unittest.mock import patch

from headless_land_units import LandMovement, WAIT, demo


def fixture():
    units = [dict(UnitType=k, BaseMoves=m, BaseSightRange=s, Domain="DOMAIN_LAND", IgnoreMoves=0)
             for k, m, s in (("UNIT_SETTLER", 2, 3), ("UNIT_SCOUT", 3, 2))]
    terrains = [dict(TerrainType=t, MovementCost=c, Water=w, Impassable=0)
                for t, c, w in (("TERRAIN_GRASS", 1, 0), ("TERRAIN_GRASS_HILLS", 2, 0),
                                ("TERRAIN_COAST", 1, 1))]
    blocks = [
        dict(xy=xy, terrain=t, visible=vis, base_cost_only=base)
        for xy, t, vis, base in (
            ((0, 0), "TERRAIN_GRASS", True, True), ((1, 0), "TERRAIN_GRASS_HILLS", True, True),
            ((1, 1), "TERRAIN_GRASS", True, False), ((2, 0), "TERRAIN_COAST", True, True),
            ((2, -1), "TERRAIN_GRASS", False, True))
    ]
    return (dict(tables={"Units": units, "Terrains": terrains}, provenance={"source": "synthetic"}),
            blocks, [dict(id=9, kind="UNIT_SETTLER", xy=(0, 0))])


class CatalogLandMovementTest(unittest.TestCase):
    def test_fr3_marsh_hill_and_unit_specific_costs(self):
        catalog, _, _ = fixture()
        capital, marsh, hill = (68, 34), (68, 35), (68, 36)
        tiles = [
            dict(xy=xy, terrain=terrain, visible=True, base_cost_only=simple)
            for xy, terrain, simple in (
                (capital, "TERRAIN_GRASS_HILLS", True),
                (marsh, "TERRAIN_GRASS", False),
                (hill, "TERRAIN_GRASS_HILLS", True),
            )
        ]
        measured = [
            {"from": a, "to": b, "unit": unit, "cost": 2, "evidence": name}
            for a, b, unit, name in (
                (capital, marsh, "UNIT_SCOUT", "native-fr3-t13-scout-edge-01"),
                (marsh, hill, "UNIT_SCOUT", "native-fr3-t14-scout-hill-01"),
                (capital, marsh, "UNIT_SETTLER", "native-fr3-t14-settler-marsh-01"),
            )
        ]
        # Independent scout and settler replay: shared starting plot has stacking
        # in the original; that is deliberately not part of this layer's witness.
        for uid, kind in ((262146, "UNIT_SCOUT"), (327683, "UNIT_SETTLER")):
            env = LandMovement(catalog, tiles, [dict(id=uid, kind=kind, xy=capital)],
                               turn=13 if kind == "UNIT_SCOUT" else 14,
                               measured_edges=measured)
            self.assertEqual(env.step(f"move:{uid}:5")["units"][0]["movement"],
                             1 if kind == "UNIT_SCOUT" else 0)
            if kind == "UNIT_SCOUT":
                with self.assertRaises(ValueError):
                    env.step(f"move:{uid}:5")
                read = env.step(WAIT)
                self.assertEqual(read["units"][0]["xy"], marsh)
                landed = env.step(f"move:{uid}:5")
                self.assertEqual((landed["turn"], landed["units"][0]["xy"],
                                  landed["units"][0]["movement"]), (14, hill, 1))

    def test_model_choice_alone_changes_single_unit(self):
        with patch("socket.socket", side_effect=AssertionError("socket opened")):
            a, b = demo(fixture()[0])["externally_selected"]
        self.assertEqual([u["movement"] for u in a["units"]], [0, 3])
        self.assertEqual([u["movement"] for u in b["units"]], [2, 2])

    def test_visibility_water_context_and_reset(self):
        env = LandMovement(*fixture())
        start = env.reset()
        landed = env.step("move:9:0")
        self.assertEqual(landed["units"][0]["movement"], 0)
        self.assertNotIn((2, -1), [q["xy"] for q in landed["visible_tiles"]])
        env.step(WAIT)
        for action in ("move:9:0", "move:9:1", "move:9:5"):
            before = env.observation()
            with self.assertRaises(ValueError):
                env.step(action)
            self.assertEqual(env.observation(), before)
        self.assertEqual(env.reset(), start)
