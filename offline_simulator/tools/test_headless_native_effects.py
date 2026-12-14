import unittest
from fractions import Fraction
from headless_native_effects import BINDINGS, GOVERNOR, MODIFIER_TYPE, PROMOTION, SCHEMA, UnsupportedRule, compile_librarian


def fixture():
    return dict(schema=SCHEMA,provenance=dict(database_sha256="a"*64),tables=dict(
        Governors=[dict(GovernorType=GOVERNOR)],
        GovernorPromotions=[dict(GovernorPromotionType=PROMOTION,BaseAbility=1)],
        GovernorPromotionSets=[dict(GovernorPromotion=PROMOTION,GovernorType=GOVERNOR)],
        GovernorPromotionPrereqs=[],GovernorPromotionConditions=[],
        GovernorPromotionModifiers=[dict(GovernorPromotionType=PROMOTION,ModifierId=m) for m in BINDINGS],
        Yields=[dict(YieldType=y) for y in BINDINGS.values()],
        DynamicModifiers=[dict(ModifierType=MODIFIER_TYPE,CollectionType="COLLECTION_OWNER",
                               EffectType="EFFECT_ADJUST_CITY_YIELD_MODIFIER")],
        Modifiers=[dict(ModifierId=m,ModifierType=MODIFIER_TYPE,OwnerRequirementSetId=None,
                        SubjectRequirementSetId=None,OwnerStackLimit=None,SubjectStackLimit=None,
                        RunOnce=0,NewOnly=0,Permanent=0,Repeatable=0) for m in BINDINGS],
        ModifierArguments=[dict(ModifierId=m,Name=k,Value=v,Type="ARGTYPE_IDENTITY",Extra=None,SecondExtra=None)
                           for m,y in BINDINGS.items() for k,v in (("Amount","15"),("YieldType",y))]))


class NativeSubsetTest(unittest.TestCase):
    def test_apply_exact_and_guard_scope(self):
        rule=compile_librarian(fixture())
        base={"YIELD_SCIENCE":7,"YIELD_CULTURE":Fraction(5,2)}
        ctx=dict(governor_type=GOVERNOR,assigned_city_id="A",established=True,
                 active_promotions=[PROMOTION],base_yields_pre_percentage=True)
        self.assertEqual({"YIELD_SCIENCE":Fraction(21,20),"YIELD_CULTURE":Fraction(3,8)},rule.evaluate("A",base,ctx)["deltas"])
        self.assertIsNone(rule.evaluate("B",base,ctx)["deltas"])
        for key in ctx:
            uncertain=dict(ctx)
            del uncertain[key]
            with self.subTest(key=key):
                self.assertIsNone(rule.evaluate("A",base,uncertain)["deltas"])

    def test_reject_modified_or_partial_native_tree(self):
        for table,mutate in [
            ("GovernorPromotionModifiers",lambda rows:rows.pop()),
            ("GovernorPromotionConditions",lambda rows:rows.append(dict(GovernorPromotionType=PROMOTION))),
            ("Modifiers",lambda rows:rows[0].update(OwnerRequirementSetId="UNKNOWN")),
            ("DynamicModifiers",lambda rows:rows[0].update(CollectionType="COLLECTION_PLAYER_CITIES")),
            ("ModifierArguments",lambda rows:rows[0].update(Value="17")),
            ("ModifierArguments",lambda rows:rows.append(rows[0])),
            ("GovernorPromotionSets",lambda rows:rows[0].update(GovernorType="UNKNOWN")),
        ]:
            with self.subTest(table=table):
                doc=fixture()
                mutate(doc["tables"][table])
                with self.assertRaises(UnsupportedRule):
                    compile_librarian(doc)
