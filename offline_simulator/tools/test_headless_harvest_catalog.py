import json
from pathlib import Path
import unittest

from headless_harvest_catalog import resource_harvest


class HarvestCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path(__file__).resolve().parents[1]/"runs/headless-native-rules-with-movement.json"
        cls.catalog=json.loads(p.read_text())

    def test_separate_prerequisites_and_ledger_components(self):
        for key,tech,component,base in (("WHEAT","POTTERY","food",20),
                ("STONE","MASONRY","production",20),("COPPER","MINING","gold",40)):
            with self.subTest(key=key):
                key="RESOURCE_"+key
                self.assertIsNone(resource_harvest(self.catalog,key,{"TECH_ASTROLOGY"}))
                spec=resource_harvest(self.catalog,key,{"TECH_"+tech})
                self.assertEqual((spec.component,spec.unscaled_base),(component,base))

    def test_unlocked_resource_does_not_imply_all_resources_or_feature_removal(self):
        techs={"TECH_MINING"}
        self.assertIsNone(resource_harvest(self.catalog,"RESOURCE_IRON",techs))
        with self.assertRaises(ValueError):
            resource_harvest(self.catalog,"FEATURE_FOREST",techs)

    def test_reject_duplicate_or_malformed_catalog_rows(self):
        row={"ResourceType":"RESOURCE_A","PrereqTech":"TECH_MINING",
             "YieldType":"YIELD_FOOD","Amount":10}
        for rows in ([row,row], [dict(row,Amount=True)], [dict(row,YieldType=None)]):
            with self.assertRaises(ValueError):
                resource_harvest({"tables":{"Resource_Harvests":rows}},"RESOURCE_A",{"TECH_MINING"})
