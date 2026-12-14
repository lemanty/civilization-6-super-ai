import unittest

from headless_city_water import CityWater, KEYS, catalog_settings
from headless_multicity_rules import CityRates
from pathlib import Path
from types import SimpleNamespace
import json


class HousingTest(unittest.TestCase):
    def grid(self, water=(), river=(), oases=()):
        return dict(width=6,height=5,tiles=[
            dict(xy=(x,y),water=(x,y) in water,river=(x,y) in river,impassable=False,
                 feature="FEATURE_OASIS" if (x,y) in oases else "-")
            for y in range(5) for x in range(6)])

    def test_water_component_wrap_changes_class_not_terrain(self):
        grid = self.grid(water={(0,2),(5,2)})
        settings = dict(dry=2,coast=3,fresh=5,max_lake=1)
        self.assertEqual(CityWater(grid,settings,wrap_x=False).starting_housing((1,2)),("lake_candidate",5))
        self.assertEqual(CityWater(grid,settings,wrap_x=True).starting_housing((1,2)),("coast_candidate",3))

    def test_base_housing_and_growth(self):
        settings = dict(dry=2,coast=3,fresh=5,max_lake=1)
        grid = self.grid(water={(0,0),(1,0)},river={(1,1)},oases={(4,3)})
        water = CityWater(grid,settings,wrap_x=False)
        sites = [(4,1),(0,1),(1,1),(4,2)]
        answers = [water.starting_housing(loc) for loc in sites]
        self.assertEqual(answers,[("dry",2),("coast_candidate",3),("river",5),("oasis",5)])
        catalog = json.loads((Path(__file__).resolve().parents[1] /
            "runs/headless-native-rules-with-movement.json").read_text())
        self.assertEqual([CityRates(catalog,n).growth(SimpleNamespace(population=2),1000)
                          for _,n in answers],[250,500,1000,1000])

    def test_catalog_settings_refuses_missing_and_duplicate_real_rules(self):
        settings = dict(dry=2,coast=3,fresh=5,max_lake=9)
        rows = [dict(Name=v,Value=str(settings[k])) for k,v in KEYS.items()]
        catalog = lambda r: {"tables":{"GlobalParameters":r}}
        self.assertEqual(catalog_settings(catalog(rows)),settings)
        with self.assertRaisesRegex(ValueError,"missing"):
            catalog_settings(catalog(rows[1:]))
        with self.assertRaisesRegex(ValueError,"duplicate"):
            catalog_settings(catalog(rows+rows[:1]))
