"""Narrow Gathering Storm Work Ethic rule; city following is caller evidence."""
from headless_native_effects import _one


def validate_work_ethic(catalog):
    t = catalog["tables"]
    belief = "BELIEF_WORK_ETHIC"
    modifier = "WORK_ETHIC_ADJACENCY_PRODUCTION_2"
    requirement_set = "WORK_ETHIC_ADJACENCY_PRODUCTION_REQUIREMENTS"
    follows = "REQUIRES_CITY_FOLLOWS_RELIGION"
    district = "REQUIRES_WORK_ETHIC_DISTRICT_IS_HOLY_SITE"
    effect = "MODIFIER_ALL_DISTRICTS_ADJUST_YIELD_BASED_ON_ADJACENCY_BONUS"
    b = _one(t, "Beliefs", BeliefType=belief)
    link = _one(t, "BeliefModifiers", BeliefType=belief)
    m = _one(t, "Modifiers", ModifierId=modifier)
    d = _one(t, "DynamicModifiers", ModifierType=effect)
    r = _one(t, "RequirementSets", RequirementSetId=requirement_set)
    requirements = [row["RequirementId"] for row in t["RequirementSetRequirements"]
                    if row["RequirementSetId"] == requirement_set]
    args = [(row["Name"], row["Value"]) for row in t["ModifierArguments"]
            if row["ModifierId"] == modifier]
    if (b["BeliefClassType"] != "BELIEF_CLASS_FOLLOWER" or link["ModifierID"] != modifier
            or m["ModifierType"] != effect or m["SubjectRequirementSetId"] != requirement_set
            or m["OwnerRequirementSetId"] is not None or m["RunOnce"] or m["Permanent"]
            or (d["CollectionType"], d["EffectType"]) != ("COLLECTION_ALL_DISTRICTS",
                "EFFECT_ADJUST_DISTRICT_YIELD_BASED_ON_ADJACENCY_BONUS")
            or r["RequirementSetType"] != "REQUIREMENTSET_TEST_ALL"
            or sorted(requirements) != sorted((follows, district))
            or sorted(args) != [("YieldTypeToGrant", "YIELD_PRODUCTION"),
                                ("YieldTypeToMirror", "YIELD_FAITH")]):
        raise ValueError("unsupported Work Ethic modifier")
    for ident, kind in ((follows, "REQUIREMENT_CITY_FOLLOWS_RELIGION"),
                        (district, "REQUIREMENT_PLOT_DISTRICT_TYPE_MATCHES")):
        row = _one(t, "Requirements", RequirementId=ident)
        if row["RequirementType"] != kind or row["Inverse"] or row["Reverse"]:
            raise ValueError("unsupported Work Ethic requirement")
    arg = _one(t, "RequirementArguments", RequirementId=district)
    if (arg["Name"], arg["Value"]) != ("DistrictType", "DISTRICT_HOLY_SITE"):
        raise ValueError("Work Ethic must target the Holy Site")
