"""Execute the audited Pingala Librarian subset from an exported rules catalog.

Only an established Pingala in the explicitly observed target city qualifies.
The caller supplies raw city-rate components before percentage modifiers. The
output is an exact rational *isolated* contribution, not a full engine total
or claim about stacking, rounding, active mods, or other governor abilities.
"""
import argparse
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path

SCHEMA="civ6-headless-rules-catalog-v1"
GOVERNOR="GOVERNOR_THE_EDUCATOR"
PROMOTION="GOVERNOR_PROMOTION_EDUCATOR_LIBRARIAN"
MODIFIER_TYPE="MODIFIER_SINGLE_CITY_ADJUST_CITY_YIELD_MODIFIER"
BINDINGS={"LIBRARIAN_CULTURE_YIELD_BONUS":"YIELD_CULTURE",
          "LIBRARIAN_SCIENCE_YIELD_BONUS":"YIELD_SCIENCE"}


class UnsupportedRule(ValueError):
    pass


def _rows(tables, table, **where):
    rows=tables.get(table)
    if not isinstance(rows,list) or any(not isinstance(r,dict) for r in rows):
        raise UnsupportedRule(f"Missing or malformed table: {table}")
    return [r for r in rows if all(r.get(k)==v for k,v in where.items())]


def _one(tables, table, **where):
    rows=_rows(tables,table,**where)
    if len(rows)!=1:
        raise UnsupportedRule(f"Expected one {table} row: {where}")
    return rows[0]


@dataclass(frozen=True)
class Librarian:
    percent_by_yield: tuple
    database_sha256: str
    active_mod_set_verified: bool

    def evaluate(self, city_id, base_yields, context):
        if not isinstance(city_id,str) or not city_id or not isinstance(context,dict) or not isinstance(base_yields,dict):
            raise ValueError("Explicit city ID, base yields and context required")
        promotions=context.get("active_promotions")
        if not (context.get("governor_type")==GOVERNOR and context.get("assigned_city_id")==city_id
                and context.get("established") is True and isinstance(promotions,(list,tuple))
                and PROMOTION in promotions):
            return {"status":"unresolved","deltas":None,"reason":"assigned_established_promotion_not_verified"}
        if context.get("base_yields_pre_percentage") is not True:
            return {"status":"unresolved","deltas":None,"reason":"pre_percentage_rate_not_verified"}
        if any(type(base_yields.get(k)) not in (int,Fraction) for k,_ in self.percent_by_yield):
            return {"status":"unresolved","deltas":None,"reason":"missing_or_unsupported_base_rate"}
        return dict(status="isolated_rule_applied",deltas={
            k:Fraction(base_yields[k])*Fraction(v,100) for k,v in self.percent_by_yield},
            database_sha256=self.database_sha256, active_mod_set_verified=self.active_mod_set_verified,
            modifier_ids=sorted(BINDINGS), engine_totals_validated=False)


def compile_librarian(catalog):
    if not isinstance(catalog,dict) or catalog.get("schema")!=SCHEMA or not isinstance(catalog.get("tables"),dict):
        raise UnsupportedRule("Canonical exported rules catalog required")
    tables=catalog["tables"]
    provenance=catalog.get("provenance",{})
    sha=provenance.get("database_sha256","") if isinstance(provenance,dict) else ""
    if not isinstance(sha,str) or len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha.lower()):
        raise UnsupportedRule("Missing native database SHA256 provenance")
    _one(tables,"Governors",GovernorType=GOVERNOR)
    if _one(tables,"GovernorPromotions",GovernorPromotionType=PROMOTION).get("BaseAbility")!=1:
        raise UnsupportedRule("Librarian no longer the audited base ability")
    membership=_one(tables,"GovernorPromotionSets",GovernorPromotion=PROMOTION)
    if membership.get("GovernorType")!=GOVERNOR:
        raise UnsupportedRule("Librarian ownership has changed")
    for table in ("GovernorPromotionPrereqs","GovernorPromotionConditions"):
        if _rows(tables,table,GovernorPromotionType=PROMOTION):
            raise UnsupportedRule(f"Unhandled {table} conditions")
    bindings=_rows(tables,"GovernorPromotionModifiers",GovernorPromotionType=PROMOTION)
    if sorted(str(r.get("ModifierId")) for r in bindings)!=sorted(BINDINGS):
        raise UnsupportedRule("Librarian requires exactly both audited modifier rows")
    dynamic=_one(tables,"DynamicModifiers",ModifierType=MODIFIER_TYPE)
    if (dynamic.get("CollectionType"),dynamic.get("EffectType"))!=("COLLECTION_OWNER","EFFECT_ADJUST_CITY_YIELD_MODIFIER"):
        raise UnsupportedRule("Librarian modifier semantics changed")
    percents=[]
    for modifier,yield_type in BINDINGS.items():
        _one(tables,"Yields",YieldType=yield_type)
        row=_one(tables,"Modifiers",ModifierId=modifier)
        if row.get("ModifierType")!=MODIFIER_TYPE:
            raise UnsupportedRule(f"Unexpected modifier type: {modifier}")
        null_fields=("OwnerRequirementSetId","SubjectRequirementSetId","OwnerStackLimit","SubjectStackLimit")
        zero_fields=("RunOnce","NewOnly","Permanent","Repeatable")
        if (any(k not in row or row[k] is not None for k in null_fields)
                or any(type(row.get(k)) is not int or row[k]!=0 for k in zero_fields)):
            raise UnsupportedRule(f"Unhandled filter, stack limit or lifecycle: {modifier}")
        args=_rows(tables,"ModifierArguments",ModifierId=modifier)
        if (len(args)!=2 or any(r.get("Type")!="ARGTYPE_IDENTITY" or "Extra" not in r or r["Extra"] is not None
                or "SecondExtra" not in r or r["SecondExtra"] is not None for r in args)):
            raise UnsupportedRule(f"Unsupported argument schema: {modifier}")
        if {r.get("Name"):r.get("Value") for r in args}!={"Amount":"15","YieldType":yield_type}:
            raise UnsupportedRule(f"Arguments differ from audited native rule: {modifier}")
        percents.append((yield_type,15))
    return Librarian(tuple(percents),sha,provenance.get("active_mod_set_verified") is True)


def isolated_colonization(catalog, project, base_production, *, policy_active, isolated):
    """Audited production delta, before runtime stacking, rounding and overflow."""
    if (catalog.get("schema")!=SCHEMA or not isinstance(catalog.get("tables"),dict)
            or type(policy_active) is not bool or isolated is not True):
        raise UnsupportedRule("known policy state and isolated raw production required")
    if type(base_production) not in (int,Fraction) or base_production<0:
        raise ValueError("production must be a nonnegative exact rate")
    data=catalog["tables"]
    policy="POLICY_COLONIZATION"
    mod="COLONIZATION_SETTLERPRODUCTION"
    kind="MODIFIER_PLAYER_UNITS_ADJUST_UNIT_PRODUCTION"
    if [r.get("ModifierId") for r in _rows(data,"PolicyModifiers",PolicyType=policy)]!=[mod]:
        raise UnsupportedRule("policy binding changed")
    dynamic=_one(data,"DynamicModifiers",ModifierType=kind)
    if (dynamic.get("CollectionType"),dynamic.get("EffectType"))!=("COLLECTION_OWNER","EFFECT_ADJUST_UNIT_PRODUCTION"):
        raise UnsupportedRule("production effect changed")
    row=_one(data,"Modifiers",ModifierId=mod)
    if (row.get("ModifierType")!=kind or
        any(row.get(k,"missing") is not None for k in ("OwnerRequirementSetId","SubjectRequirementSetId",
                                                       "OwnerStackLimit","SubjectStackLimit")) or
        any(row.get(k)!=0 for k in ("RunOnce","NewOnly","Permanent","Repeatable"))):
        raise UnsupportedRule("unhandled modifier conditions")
    args=_rows(data,"ModifierArguments",ModifierId=mod)
    if (len(args)!=2 or any(a.get("Type")!="ARGTYPE_IDENTITY" or a.get("Extra","missing") is not None
                            or a.get("SecondExtra","missing") is not None for a in args)
        or {a.get("Name"):a.get("Value") for a in args}!={"Amount":"50","UnitType":"UNIT_SETTLER"}):
        raise UnsupportedRule("audited bonus or target changed")
    return Fraction(base_production,2) if policy_active and project=="UNIT_SETTLER" else Fraction(0)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog",type=Path)
    parser.add_argument("--example",action="store_true",help="show hypothetical assigned city with 20 pre-percent rates")
    args=parser.parse_args()
    try:
        compiled=compile_librarian(json.loads(args.catalog.read_text(encoding="utf-8-sig")))
        out=dict(percent_by_yield=dict(compiled.percent_by_yield),database_sha256=compiled.database_sha256,
                 active_mod_set_verified=compiled.active_mod_set_verified,engine_totals_validated=False)
        if args.example:
            out["hypothetical_example"]=compiled.evaluate("example-city",dict.fromkeys(BINDINGS.values(),20),
                dict(governor_type=GOVERNOR,assigned_city_id="example-city",established=True,
                     active_promotions=[PROMOTION],base_yields_pre_percentage=True))
        print(json.dumps(out,default=str,indent=2))
    except (ValueError,OSError) as exc:
        parser.exit(2,f"unresolved: {exc}\n")


if __name__=="__main__":
    main()
