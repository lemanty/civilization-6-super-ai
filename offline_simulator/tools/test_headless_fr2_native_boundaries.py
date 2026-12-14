"""Exact FR2 observations from a single authorized native copy, not training inputs."""
from decimal import Decimal
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from headless_campaign_economy import settler_quote_from_catalog
from headless_multicity_rules import CityRates


class FR2NativeBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[1]
        cls.readback=json.loads((root/"fixtures/fr2-native-expansion-religion-readback.json").read_text())
        cls.catalog=json.loads((root/"runs/headless-native-rules-with-movement.json").read_text())

    def rows(self, name):
        return self.readback["logs"][name]["rows"]

    def test_expected_quote_and_second_city_scope(self):
        first=int(next(r["data"] for r in self.rows("birth_before") if r["stage"]=="first_settler_cost"))
        second=int(next(r["data"] for r in self.rows("birth_after") if r["stage"]=="next_settler_cost"))
        self.assertEqual((first,second), tuple(settler_quote_from_catalog(
            self.catalog,"GAMESPEED_ONLINE",n) for n in (0,1)))
        second_trace={r["stage"]:r["data"] for r in self.rows("second_city")}
        founded=second_trace["second_city_founded"]
        tick=second_trace["first_two_city_tick"]
        self.assertEqual((founded["turn"],tick["turn"]),(16,17))
        self.assertEqual([c[1:3] for c in tick["cities"]],[[55,34],[54,38]])
        self.assertEqual(tick["cities"][1][4:7],[3,4.5,0])
        self.assertFalse(any(u[1]=="UNIT_SETTLER" for u in founded["units"]))

    def test_fr2_second_city_growth_residual_is_not_explained_by_housing_only(self):
        # Same city, one intact tick, same population and displayed food yield.
        # The archive does not give housing, loyalty, or amenities for this city.
        points = {r["stage"]: r["data"] for r in self.rows("second_city")}
        before = points["second_city_founded"]["cities"][1]
        after = points["first_two_city_tick"]["cities"][1]
        self.assertEqual(before[:5], after[:5])
        _, _, _, pop, gross_food = before[:5]
        # Captured gross food minus ordinary consumption: 3 - 2 = 1.
        self.assertEqual((gross_food, pop), (3, 1))
        surplus_milli = (gross_food - 2 * pop) * 1000
        state = SimpleNamespace(population=pop)
        housing_only = {CityRates(self.catalog, h).growth(state, surplus_milli)
                        for h in (1, 2, 3, 5)}
        self.assertEqual(housing_only, {250, 500, 1000})
        credited = Decimal(str(after[7])) - Decimal(str(before[7]))
        self.assertEqual(credited, Decimal("0.851563"))
        observed_milli = round(credited * 1000)
        self.assertNotIn(observed_milli, housing_only)
        self.assertEqual(1000 - observed_milli, 148)

    def test_two_native_river_moves_differ_in_city_endpoint_and_debit(self):
        # The archived ledger proves city occupancy and actual debit; it does not
        # report route/bridge state or the uncapped movement quote. Do not turn
        # either sample into a general rule about rivers or unit type.
        river = {r["stage"]: r["data"] for r in self.rows("river")}
        warrior_before = river["river_before"]["warrior"]
        warrior_after, = river["river_after"]["units"]
        self.assertEqual(warrior_before["id"], warrior_after[0])
        return_edge = (tuple(warrior_before["xy"]), tuple(warrior_after[2:4]))
        self.assertEqual(return_edge, ((53, 33), (54, 34)))
        self.assertEqual(river["river_before"]["edge"]["xy"], list(return_edge[1]))
        self.assertIsNone(river["river_before"]["edge"]["ap_cost"])
        self.assertEqual((warrior_before["moves_remaining"], warrior_after[4]), (2, 0))
        for stage in ("T2_before_river", "river_after"):
            centers = {tuple(c[1:3]) for c in river[stage]["cities"]}
            self.assertTrue(centers.isdisjoint(return_edge))

        before, after = (row["data"] for row in self.rows("moves")[:2])
        self.assertEqual((before["turn"], after["turn"]), (13, 13))
        settler_before, = (u for u in before["units"] if u[1] == "UNIT_SETTLER")
        settler_after, = (u for u in after["units"] if u[1] == "UNIT_SETTLER")
        self.assertEqual(settler_before[0], settler_after[0])
        departure = (tuple(settler_before[2:4]), tuple(settler_after[2:4]))
        self.assertEqual(departure, ((55, 34), (54, 35)))
        self.assertEqual((settler_before[4], settler_after[4]), (2, 1))
        for row in (before, after):
            self.assertEqual({tuple(c[1:3]) for c in row["cities"]} & set(departure),
                             {departure[0]})

    def test_displayed_upkeep_precedes_debit_by_one_turn(self):
        points={int(r["data"]["turn"]):r["data"] for r in self.rows("religion")
                if isinstance(r["data"],dict)}
        for t,done in ((21,"site_done"),(25,"shrine_done")):
            p,x,n=(points[u] for u in (t-1,t,t+1))
            self.assertFalse(p[done])
            self.assertTrue(x[done])
            self.assertEqual(x["upkeep"],p["upkeep"]+1)
            self.assertEqual(x["gold"]-p["gold"],p["gold_yield"]-p["upkeep"])
            self.assertEqual(n["gold"]-x["gold"],x["gold_yield"]-x["upkeep"])
            self.assertEqual(x["faith"]-p["faith"],p["faith_yield"])
            self.assertEqual(n["faith"]-x["faith"],x["faith_yield"])
        self.assertEqual((points[25]["prophet"]-points[24]["prophet"],
                          points[26]["prophet"]-points[25]["prophet"]),(1,2))
