"""Narrow catalog-backed Scripture policy faith multiplier (not the belief)."""
from headless_native_effects import _one

SCRIPTURE = "POLICY_SCRIPTURE"


def faith_multiplier(catalog):
    tables = catalog["tables"]
    expected = "SCRIPTURE_DISTRICTFAITH"
    modifier_type = "MODIFIER_PLAYER_DISTRICTS_ADJUST_YIELD_MODIFIER"
    policy = _one(tables, "Policies", PolicyType=SCRIPTURE)
    link = _one(tables, "PolicyModifiers", PolicyType=SCRIPTURE)
    modifier = _one(tables, "Modifiers", ModifierId=expected)
    dynamic = _one(tables, "DynamicModifiers", ModifierType=modifier_type)
    args = [(r["Name"], r["Value"]) for r in tables["ModifierArguments"]
            if r["ModifierId"] == expected]
    if ((policy["PrereqCivic"], policy["GovernmentSlotType"]) != ("CIVIC_THEOLOGY","SLOT_ECONOMIC")
        or link["ModifierId"] != expected
        or (modifier["ModifierType"], modifier["SubjectRequirementSetId"],
            modifier["OwnerRequirementSetId"], modifier["RunOnce"], modifier["Permanent"])
           != (modifier_type, "DISTRICT_IS_HOLY_SITE", None, 0, 0)
        or (dynamic["CollectionType"], dynamic["EffectType"])
           != ("COLLECTION_PLAYER_DISTRICTS","EFFECT_ADJUST_DISTRICT_YIELD_MODIFIER")
        or sorted(args) != [("Amount","100"),("YieldType","YIELD_FAITH")]):
        raise ValueError("unsupported Scripture policy modifier")
    return 2
