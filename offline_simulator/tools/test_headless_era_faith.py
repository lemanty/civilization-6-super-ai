import json
from fractions import Fraction
from pathlib import Path
import unittest

from headless_era_faith import compile_era_faith, EraFaith, MON, EX, UnsupportedRule


class EraFaithTests(unittest.TestCase):
    def setUp(self):
        era="ERA_CLASSICAL"
        self.context=dict(world_era=era,selection_era=era,age="golden",
                          selected_dedications=[MON,EX],always_allowed_quest=False)
        units=frozenset(("UNIT_BUILDER","UNIT_SETTLER","UNIT_MISSIONARY","UNIT_ARCHER"))
        self.rule=EraFaith(((era,2),("ERA_RENAISSANCE",4),("ERA_INDUSTRIAL",5)),
                         frozenset(("UNIT_BUILDER","UNIT_SETTLER")),units,"a"*64)

    def test_monumentality_exact_factor_and_scope(self):
        builder=self.rule.evaluate(MON,self.context,unit_type="UNIT_BUILDER")["effects"]
        self.assertEqual(Fraction(7,10),builder["isolated_purchase_cost_factor"])
        self.assertEqual(2,builder["movement_bonus"])
        self.assertEqual("CLASS_LANDCIVILIAN",builder["faith_purchase_tag_enabled"])
        self.assertNotIn("movement_bonus",self.rule.evaluate(MON,self.context,unit_type="UNIT_SETTLER")["effects"])
        self.assertEqual({},self.rule.evaluate(MON,self.context,unit_type="UNIT_ARCHER")["effects"])

    def test_normal_and_golden_are_distinct(self):
        for dedication,amount in ((MON,1),(EX,2)):
            r=self.rule.evaluate(dedication,dict(self.context,age="normal"),unit_type="UNIT_SETTLER")
            self.assertEqual({"era_score_on_qualifying_event"},set(r["effects"]))
            self.assertEqual(amount,r["effects"]["era_score_on_qualifying_event"]["amount"])
        r=self.rule.evaluate(EX,self.context,unit_type="UNIT_MISSIONARY")
        self.assertEqual({"great_prophet_points_per_turn":4,"movement_bonus":2},r["effects"])
        self.assertIn("city_trained_unit_scope_unknown",r["unresolved"])
        r=self.rule.evaluate(EX,dict(self.context,city_trained_unit=True),unit_type="UNIT_MISSIONARY")
        self.assertEqual(2,r["effects"]["trained_unit_spread_charge_bonus"])
        self.assertNotIn("era_score_on_qualifying_event",r["effects"])

    def test_age_expiry_and_unknown(self):
        for dedication in (MON,EX):
            r=self.rule.evaluate(dedication,dict(self.context,world_era="ERA_INDUSTRIAL"))
            self.assertEqual("ineligible_era",r["status"])
            self.assertEqual({},r["effects"])
            r=self.rule.evaluate(dedication,dict(self.context,world_era="ERA_RENAISSANCE"))
            self.assertEqual("selection_not_verified_for_current_era",r["reason"])
            r=self.rule.evaluate(dedication,dict(self.context,age="heroic"))
            self.assertEqual("golden_requirement_unverified",r["reason"])
            self.assertIsNone(r["effects"])

    @unittest.skipUnless((Path(__file__).resolve().parents[1]/"runs/headless-native-rules-with-movement.json").is_file(),"locally exported native catalog unavailable")
    def test_actual_native_tree_and_mutation_rejection(self):
        path=Path(__file__).resolve().parents[1]/"runs/headless-native-rules-with-movement.json"
        catalog=json.loads(path.read_text(encoding="utf-8"))
        rule=compile_era_faith(catalog)
        self.assertEqual(Fraction(7,10),rule.evaluate(MON,self.context,unit_type="UNIT_SETTLER")["effects"]["isolated_purchase_cost_factor"])
        row=next(x for x in catalog["tables"]["Modifiers"] if x["ModifierId"]==EX+"_GA_CHARGES_MODIFIER")
        row["Permanent"]=0
        with self.assertRaises(UnsupportedRule):
            compile_era_faith(catalog)
