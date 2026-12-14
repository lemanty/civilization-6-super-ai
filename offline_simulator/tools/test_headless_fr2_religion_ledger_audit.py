from copy import deepcopy
import json
from pathlib import Path
import unittest

from headless_fr2_religion_ledger_audit import audit
import test_headless_holy_site_campaign as campaign_fixture

ROOT=Path(__file__).resolve().parent.parent


class FR2ReligionLedgerAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=json.loads((ROOT/"fixtures/fr2-native-expansion-religion-readback.json").read_text())
        cls.model=campaign_fixture.TestHolyCampaign().run_fixture(obscure=False,explicit_quote=6,shrine=True)["timeline"]

    def test_all_four_original_boundaries_close_exactly(self):
        result=audit(self.source,self.model)
        self.assertTrue(result["resolved"])
        self.assertFalse(result["independent_actions_or_whole_campaign"])
        self.assertEqual([(r["native_turn"],*r["simulated_closing"].values()) for r in result["rows"]],
                         [(21,137,0,0),(22,143,2,1),(25,161,8,4),(26,166,12,6)])

    def test_wrong_scope_and_early_upkeep_are_detected(self):
        data=deepcopy(self.source)
        data["save_sha256"]="0"*64
        with self.assertRaises(ValueError):
            audit(data,self.model)
        model=deepcopy(self.model)
        last,=(r["economic"] for r in model
               if r["economic"]["city_events"]["city_1"].get("building_completed",{}).get("id")=="BUILDING_SHRINE")
        last["shrine_gold_maintenance"]+=1
        self.assertEqual(audit(self.source,model)["rows"][2]["delta"]["gold"],-1)
        self.assertFalse(audit(self.source,model)["resolved"])
