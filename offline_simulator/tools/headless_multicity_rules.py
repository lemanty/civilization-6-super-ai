"""Catalog-backed additive city yields and isolated early policy effects."""
from fractions import Fraction

from headless_native_effects import _one, _rows, isolated_colonization

YIELDS = ("food", "production", "gold", "science", "culture", "faith")
SUPPORTED = {"BUILDING_PALACE", "BUILDING_MONUMENT", "BUILDING_GRANARY", "BUILDING_SHRINE"}
COLONIZATION = "POLICY_COLONIZATION"
URBAN_PLANNING = "POLICY_URBAN_PLANNING"
GOD_KING = "POLICY_GOD_KING"


def urban_planning_production(catalog):
    """Static city-level modifier, not a queue multiplier."""
    tables = catalog["tables"]
    policy = _one(tables, "Policies", PolicyType=URBAN_PLANNING)
    if (policy["PrereqCivic"], policy["GovernmentSlotType"]) != ("CIVIC_CODE_OF_LAWS", "SLOT_ECONOMIC"):
        raise ValueError("unexpected Urban Planning eligibility")
    links = _rows(tables, "PolicyModifiers", PolicyType=URBAN_PLANNING)
    mod_id = "URBAN_PLANNING_ALLCITYPRODUCTION"
    if [link["ModifierId"] for link in links] != [mod_id]:
        raise ValueError("unexpected Urban Planning linkage")
    mod = _one(tables, "Modifiers", ModifierId=mod_id)
    kind = "MODIFIER_PLAYER_CITIES_ADJUST_CITY_YIELD_CHANGE"
    dyn = _one(tables, "DynamicModifiers", ModifierType=kind)
    if (mod["ModifierType"],dyn["CollectionType"],dyn["EffectType"]) != (
        kind,"COLLECTION_PLAYER_CITIES","EFFECT_ADJUST_CITY_YIELD_CHANGE"
    ) or any(mod[k] is not None for k in (
        "OwnerRequirementSetId","SubjectRequirementSetId","OwnerStackLimit","SubjectStackLimit"
    )) or any(mod[k] != 0 for k in ("NewOnly","Permanent","Repeatable","RunOnce")):
        raise ValueError("unexpected Urban Planning modifier scope")
    args = _rows(tables,"ModifierArguments",ModifierId=mod_id)
    if (len(args)!=2 or any((a["Type"],a["Extra"],a["SecondExtra"])!=("ARGTYPE_IDENTITY",None,None) for a in args)
            or {a["Name"]:a["Value"] for a in args}!={"Amount":"1","YieldType":"YIELD_PRODUCTION"}):
        raise ValueError("unexpected Urban Planning modifier amount")
    return 1


def god_king_capital_yields(catalog):
    """A narrow check of the exported, unconditional capital-only effects."""
    tables = catalog["tables"]
    policy = _one(tables, "Policies", PolicyType=GOD_KING)
    if tuple(policy[k] for k in ("PrereqCivic", "GovernmentSlotType", "PrereqTech",
                                "RequiresGovernmentUnlock", "ExplicitUnlock")) != (
            "CIVIC_CODE_OF_LAWS", "SLOT_ECONOMIC", None, None, 0):
        raise ValueError("unexpected God King eligibility")
    links = _rows(tables, "PolicyModifiers", PolicyType=GOD_KING)
    if len(links) != 2 or {r["ModifierId"] for r in links} != {"GOD_KING_GOLD", "GOD_KING_FAITH"}:
        raise ValueError("unexpected God King linkage")
    kind = "MODIFIER_PLAYER_CAPITAL_CITY_ADJUST_CITY_YIELD_CHANGE"
    dyn = _one(tables, "DynamicModifiers", ModifierType=kind)
    if (dyn["CollectionType"], dyn["EffectType"]) != (
            "COLLECTION_PLAYER_CAPITAL_CITY", "EFFECT_ADJUST_CITY_YIELD_CHANGE"):
        raise ValueError("unexpected God King scope")
    for component in ("GOLD", "FAITH"):
        mod_id = "GOD_KING_" + component
        mod = _one(tables, "Modifiers", ModifierId=mod_id)
        if mod["ModifierType"] != kind or any(mod[k] is not None for k in (
            "OwnerRequirementSetId","SubjectRequirementSetId","OwnerStackLimit","SubjectStackLimit"
        )) or any(mod[k] != 0 for k in ("NewOnly","Permanent","Repeatable","RunOnce")):
            raise ValueError("unexpected God King modifier scope")
        args = _rows(tables, "ModifierArguments", ModifierId=mod_id)
        if (len(args) != 2 or any((a["Type"],a["Extra"],a["SecondExtra"]) !=
                ("ARGTYPE_IDENTITY",None,None) for a in args)
                or {a["Name"]:a["Value"] for a in args} !=
                    {"Amount":"1", "YieldType":"YIELD_"+component}):
            raise ValueError("unexpected God King modifier amount")
    return 1, 1


def building_yields(catalog, building_ids):
    """Only static yields; excludes Monument's loyalty-dependent extra culture."""
    buildings = tuple(building_ids)
    if len(set(buildings)) != len(buildings) or not set(buildings) <= SUPPORTED:
        raise ValueError("unsupported or duplicate building")
    totals = dict.fromkeys(YIELDS, 0)
    for building in buildings:
        _one(catalog["tables"], "Buildings", BuildingType=building)
        for row in _rows(catalog["tables"], "Building_YieldChanges", BuildingType=building):
            key = row["YieldType"].removeprefix("YIELD_").lower()
            value = row["YieldChange"]
            if key not in totals or type(value) is not int:
                raise ValueError("unsupported static building yield")
            totals[key] += value
    return totals


def building_housing(catalog, building_ids):
    ids = tuple(building_ids)
    if len(ids) != len(set(ids)) or not set(ids) <= SUPPORTED:
        raise ValueError("unsupported or duplicate building")
    return sum(_one(catalog["tables"], "Buildings", BuildingType=b)["Housing"] for b in ids)


def colonization_available(catalog, completed_civics, *, economic_slots=0, policy_change_allowed=False):
    """Unlock plus explicitly supplied slot/change legality; no automatic insertion."""
    row = _one(catalog["tables"], "Policies", PolicyType=COLONIZATION)
    if (row["GovernmentSlotType"], row["PrereqCivic"], row["PrereqTech"],
        row["RequiresGovernmentUnlock"], row["ExplicitUnlock"]) != (
            "SLOT_ECONOMIC", "CIVIC_EARLY_EMPIRE", None, None, 0):
        raise ValueError("unexpected Colonization eligibility")
    return (policy_change_allowed is True and type(economic_slots) is int
            and economic_slots > 0 and row["PrereqCivic"] in completed_civics)


class CityRates:
    """Pure growth and queue modifiers; integer fixed-point used by city simulator."""

    def __init__(self, catalog, housing, active_policies=(), *, holy_site_multiplier=1, is_capital=False, work_ethic_milli=0):
        if type(housing) is not int or housing < 0:
            raise ValueError("known nonnegative city housing required")
        policies = tuple(active_policies)
        if len(policies) != len(set(policies)) or not set(policies) <= {COLONIZATION, URBAN_PLANNING, GOD_KING}:
            raise ValueError("unsupported or duplicate active policy")
        for name, expected in (("CITY_HOUSING_LEFT_50PCT_GROWTH", 1),
                               ("CITY_HOUSING_LEFT_25PCT_GROWTH", 0),
                               ("CITY_HOUSING_LEFT_ZERO_GROWTH", -4)):
            if int(_one(catalog["tables"], "GlobalParameters", Name=name)["Value"]) != expected:
                raise ValueError("unsupported housing rule")
        if type(holy_site_multiplier) is not int or holy_site_multiplier not in (1,2):
            raise ValueError("unsupported Holy Site production rate")
        self.holy_site_multiplier = holy_site_multiplier
        self.housing = housing
        if type(work_ethic_milli) is not int or work_ethic_milli < 0:
            raise ValueError("invalid Work Ethic production")
        self.flat_city_production = 1000 * urban_planning_production(catalog) if URBAN_PLANNING in policies else 0
        self.flat_city_production += work_ethic_milli
        gold, faith = god_king_capital_yields(catalog) if GOD_KING in policies and is_capital else (0, 0)
        self.flat_city_gold, self.flat_city_faith = gold * 1000, faith * 1000
        self.settler_multiplier = 1 + isolated_colonization(
            catalog, "UNIT_SETTLER", 1, policy_active=COLONIZATION in policies, isolated=True)

    def growth(self, state, surplus):
        if surplus <= 0:
            return surplus
        gap = self.housing - state.population
        factor = (Fraction(1) if gap >= 2 else Fraction(1, 2) if gap == 1
                  else Fraction(0) if gap < -4 else Fraction(1, 4))
        return int(surplus * factor)

    def production(self, state, base):
        if state.project == "DISTRICT_HOLY_SITE":
            return base * self.holy_site_multiplier
        if state.project != "UNIT_SETTLER":
            return base
        return int(base * self.settler_multiplier)

    def city_yield(self, produced):
        from dataclasses import replace
        return replace(produced,production=produced.production+self.flat_city_production,
                       gold=produced.gold+self.flat_city_gold)
