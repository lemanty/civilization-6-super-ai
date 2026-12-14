"""Controlled policy regression, not an empirical FR3 outcome."""
from dataclasses import replace
import json
from pathlib import Path
import unittest

import headless_opening as sim
from headless_multicity_bridge import City, Empire
from headless_multicity_rules import CityRates, COLONIZATION, URBAN_PLANNING, colonization_available

class PolicyCityRates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "runs/headless-native-rules-with-movement.json"
        cls.rules = json.loads(path.read_text("utf-8"))

    def ledger(self, active, both_settlers=False):
        base = sim.snapshot(sim.demo_snapshot())
        cities=tuple(City(key,key,replace(base,tiles=(),city_base_yield=sim.Yield(4000,rate*1000,0),
                            project=project,project_cost=50000))
            for key,rate,project in (("a",6,"UNIT_SETTLER"),
                    ("b",4,"UNIT_SETTLER" if both_settlers else "BUILDING_MONUMENT")))
        empire = Empire(cities,0)
        rates={i:CityRates(self.rules,4,active) for i in ("a","b")}
        _, result=empire.tick(dict(a="hold",b="hold"),rates)
        observed=tuple(v["yield_per_tick"]["production"] for v in result.values())
        queue=tuple(v["project_production_applied"] for v in result.values())
        return observed,queue,empire.economy(rates=rates)["total_production"]

    def test_five_policy_boundaries(self):
        self.assertFalse(colonization_available(self.rules,[],economic_slots=1,policy_change_allowed=True))
        self.assertFalse(colonization_available(self.rules,["CIVIC_EARLY_EMPIRE"],economic_slots=0,policy_change_allowed=True))
        self.assertEqual(self.ledger(()), ((6,4),(6,4),10))
        self.assertTrue(colonization_available(self.rules,["CIVIC_EARLY_EMPIRE"],economic_slots=1,policy_change_allowed=True))
        self.assertEqual(self.ledger(()), ((6,4),(6,4),10))  # unlocked, not slotted
        self.assertEqual(self.ledger((URBAN_PLANNING,)), ((7,5),(7,5),12))
        self.assertEqual(self.ledger((COLONIZATION,)), ((6,4),(9,4),10))
        self.assertEqual(self.ledger((COLONIZATION,),True), ((6,4),(9,6),10))
