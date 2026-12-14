"""Audit the two baseline dedications and evaluate isolated effects, no engine.

Context is observed world era, age, and selected dedication for that same era.
No inferred faith price, city purchase legality, engine rounding, or age score
for a non-qualifying event. Heroic may use the Golden predicate only when known.
"""
from dataclasses import dataclass
from fractions import Fraction
from headless_native_effects import _rows, _one, UnsupportedRule, SCHEMA

MON="COMMEMORATION_INFRASTRUCTURE"
EX="COMMEMORATION_RELIGIOUS"
GOLD="PLAYER_HAS_GOLDEN_AGE"
QUEST="PLAYER_ELIGIBLE_FOR_COMMEMORATION_QUEST"
REL="UNIT_IS_RELIGIOUS"
REL_G="UNIT_IS_GOLDEN_AGE_RELIGIOUS"
BLD_G="UNIT_IS_GOLDEN_AGE_BUILDER"
HAS="REQUIRES_PLAYER_HAS_GOLDEN_AGE"
NOT="REQUIRES_PLAYER_NOT_HAS_GOLDEN_AGE"
ALWAYS="REQUIRES_PLAYER_ALWAYS_ALLOWED_COMMEMORATION_QUEST"
REL_REQ="REQUIRES_UNIT_IS_RELIGIOUS"
REL_UNITS=("APOSTLE","INQUISITOR","MISSIONARY")
UNIT_REQ={"REQUIREMENT_UNIT_IS_BUILDER":"UNIT_BUILDER",
          **{"REQUIRES_UNIT_IS_"+u:"UNIT_"+u for u in REL_UNITS}}
SETS={
    GOLD:("ALL",[HAS]), QUEST:("ANY",[NOT,ALWAYS]),
    REL:("ANY",["REQUIRES_UNIT_IS_"+u for u in REL_UNITS]),
    REL_G:("ALL",[HAS,REL_REQ]), BLD_G:("ALL",[HAS,"REQUIREMENT_UNIT_IS_BUILDER"]),
}
REQS={HAS:("PLAYER_HAS_GOLDEN_AGE",0,{}), NOT:("PLAYER_HAS_GOLDEN_AGE",1,{}),
      ALWAYS:("PLAYER_ALWAYS_ALLOWED_COMMEMORATION_QUEST",0,{}),
      REL_REQ:("REQUIREMENTSET_IS_MET",0,{"RequirementSetId":REL}),
      **{k:("UNIT_TYPE_MATCHES",0,{"UnitType":v}) for k,v in UNIT_REQ.items()}}
# suffix -> type suffix, collection suffix, effect suffix, owner gate, subject gate, exact arguments
ROWS={
 MON:{
    "BUILDER_DISCOUNT_MODIFIER":("PLAYER_CITIES_ADJUST_UNIT_PURCHASE_COST","PLAYER_CITIES","ADJUST_UNIT_PURCHASE_COST",GOLD,None,{"Amount":"30","UnitType":"UNIT_BUILDER"}),
    "SETTLER_DISCOUNT_MODIFIER":("PLAYER_CITIES_ADJUST_UNIT_PURCHASE_COST","PLAYER_CITIES","ADJUST_UNIT_PURCHASE_COST",GOLD,None,{"Amount":"30","UnitType":"UNIT_SETTLER"}),
    "GA_MOVEMENT":("PLAYER_UNITS_ADJUST_MOVEMENT","PLAYER_UNITS","ADJUST_UNIT_MOVEMENT",None,BLD_G,{"Amount":"2"}),
    "GA_PURCHASE_CIVILIAN":("PLAYER_CITIES_ENABLE_UNIT_FAITH_PURCHASE","PLAYER_CITIES","ENABLE_UNIT_FAITH_PURCHASE",GOLD,None,{"Tag":"CLASS_LANDCIVILIAN"}),
    "QUEST":("PLAYER_ADJUST_PLAYER_ERA_SCORE_PER_DISTRICT_CONSTRUCTED","OWNER","ADJUST_PLAYER_ERA_SCORE_PER_DISTRICT_CONSTRUCTED",None,QUEST,{"Amount":"1"}),
 },
 EX:{
    "GA_CHARGES":("PLAYER_CITIES_ATTACH_MODIFIER","PLAYER_CITIES","ATTACH_MODIFIER",GOLD,None,{"ModifierId":EX+"_GA_CHARGES_MODIFIER"}),
    "GA_CHARGES_MODIFIER":("SINGLE_CITY_RELIGIOUS_SPREADS","CITY_TRAINED_UNITS","ADJUST_BUILDING_SPREAD_CHARGES",None,REL,{"Amount":"2"}),
    "GA_GREAT_PROPHET_POINTS":("PLAYER_ADJUST_GREAT_PERSON_POINTS","OWNER","ADJUST_GREAT_PERSON_POINTS",GOLD,None,{"Amount":"4","GreatPersonClassType":"GREAT_PERSON_CLASS_PROPHET"}),
    "GA_MOVEMENT":("PLAYER_UNITS_ADJUST_MOVEMENT","PLAYER_UNITS","ADJUST_UNIT_MOVEMENT",None,REL_G,{"Amount":"2"}),
    "QUEST":("PLAYER_ADJUST_PLAYER_ERA_SCORE_PER_CITY_RELIGION_CONVERSION","OWNER","ADJUST_PLAYER_ERA_SCORE_PER_CITY_RELIGION_CONVERSION",None,QUEST,{"Amount":"2"}),
 },
}


def _args(t,table,key,identity,expected):
    rows=_rows(t,table,**{key:identity})
    if (len(rows)!=len(expected) or any(r.get("Type")!="ARGTYPE_IDENTITY" or "Extra" not in r
            or r["Extra"] is not None or "SecondExtra" not in r or r["SecondExtra"] is not None for r in rows)
            or {r.get("Name"):r.get("Value") for r in rows}!=expected):
        raise UnsupportedRule(f"Changed argument tree: {identity}")


@dataclass(frozen=True)
class EraFaith:
    chronology: tuple
    land_civilian: frozenset
    known_units: frozenset
    database_sha256: str | None

    def evaluate(self,dedication,context,*,unit_type=None):
        meta=dict(database_sha256=self.database_sha256,native_outcomes_validated=False)
        def unresolved(reason):
            return dict(status="unresolved",reason=reason,effects=None,**meta)
        if dedication not in ROWS or not isinstance(context,dict):
            return unresolved("unsupported_dedication_or_context")
        era=context.get("world_era")
        chronology=dict(self.chronology)
        if not isinstance(era,str) or era not in chronology:
            return unresolved("world_era_unknown")
        if not chronology["ERA_CLASSICAL"] <= chronology[era] <= chronology["ERA_RENAISSANCE"]:
            return dict(status="ineligible_era",effects={},**meta)
        if context.get("selection_era") != era:
            return unresolved("selection_not_verified_for_current_era")
        selected=context.get("selected_dedications")
        if not isinstance(selected,(list,tuple)) or not all(isinstance(k,str) for k in selected):
            return unresolved("selected_dedications_unknown")
        if dedication not in selected:
            return dict(status="not_selected",effects={},**meta)
        age=context.get("age")
        if age not in ("dark","normal","golden","heroic"):
            return unresolved("age_unknown")
        golden=(age=="golden") if age!="heroic" else context.get("has_golden_age_requirement")
        if type(golden) is not bool or ("has_golden_age_requirement" in context and
                                       context["has_golden_age_requirement"] is not golden):
            return unresolved("golden_requirement_unverified")
        effects={}
        remaining=[]
        if not golden or context.get("always_allowed_quest") is True:
            event="district_constructed" if dedication==MON else "city_religion_conversion"
            effects["era_score_on_qualifying_event"]=dict(event=event,amount=1 if dedication==MON else 2)
        elif context.get("always_allowed_quest") is not False:
            remaining.append("always_allowed_quest_predicate_unknown")
        if golden:
            if dedication==EX:
                effects["great_prophet_points_per_turn"]=4
            if unit_type is not None and unit_type not in self.known_units:
                remaining.append("unit_type_unknown")
            elif unit_type is not None:
                if dedication==MON:
                    if unit_type in self.land_civilian:
                        effects["faith_purchase_tag_enabled"]="CLASS_LANDCIVILIAN"
                    if unit_type in ("UNIT_BUILDER","UNIT_SETTLER"):
                        effects["isolated_purchase_cost_factor"]=Fraction(7,10)
                    if unit_type=="UNIT_BUILDER":
                        effects["movement_bonus"]=2
                elif unit_type.removeprefix("UNIT_") in REL_UNITS:
                    effects["movement_bonus"]=2
                    if context.get("city_trained_unit") is True:
                        effects["trained_unit_spread_charge_bonus"]=2
                    elif context.get("city_trained_unit") is not False:
                        remaining.append("city_trained_unit_scope_unknown")
        return dict(status="verified_subset",effects=effects,unresolved=remaining,**meta)


def compile_era_faith(catalog, *, require_database_provenance=True):
    """Verify the full rule tree; diagnostic callers may keep source SHA unknown."""

    if not isinstance(catalog,dict) or catalog.get("schema")!=SCHEMA or not isinstance(catalog.get("tables"),dict):
        raise UnsupportedRule("Expected native-exported rules schema")
    p=catalog.get("provenance",{})
    sha=p.get("database_sha256") if isinstance(p,dict) else None
    if not isinstance(sha,str) or len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha.lower()):
        if require_database_provenance:
            raise UnsupportedRule("Database provenance absent")
        sha = None
    t=catalog["tables"]
    chronology={}
    for r in _rows(t,"Eras"):
        k,v=r.get("EraType"),r.get("ChronologyIndex")
        if not isinstance(k,str) or type(v) is not int or k in chronology or v in chronology.values():
            raise UnsupportedRule("Invalid world era chronology")
        chronology[k]=v
    if not all(k in chronology for k in ("ERA_CLASSICAL","ERA_MEDIEVAL","ERA_RENAISSANCE")) or not (
        chronology["ERA_CLASSICAL"]<chronology["ERA_MEDIEVAL"]<chronology["ERA_RENAISSANCE"]):
        raise UnsupportedRule("Changed supported era ordering")
    for set_id,(mode,members) in SETS.items():
        if _one(t,"RequirementSets",RequirementSetId=set_id).get("RequirementSetType")!="REQUIREMENTSET_TEST_"+mode:
            raise UnsupportedRule(f"Changed requirement mode: {set_id}")
        linked=_rows(t,"RequirementSetRequirements",RequirementSetId=set_id)
        if sorted(str(r.get("RequirementId")) for r in linked)!=sorted(members):
            raise UnsupportedRule(f"Changed requirement members: {set_id}")
    for req_id,(typ,inverse,args) in REQS.items():
        row=_one(t,"Requirements",RequirementId=req_id)
        if row.get("RequirementType")!="REQUIREMENT_"+typ or row.get("Inverse")!=inverse or any(
            row.get(k)!=v for k,v in dict(Impact=0,Likeliness=0,Persistent=0,ProgressWeight=1,Reverse=0,Triggered=0).items()
        ):
            raise UnsupportedRule(f"Changed requirement semantics: {req_id}")
        _args(t,"RequirementArguments","RequirementId",req_id,args)
    for dedication,records in ROWS.items():
        record=_one(t,"CommemorationTypes",CommemorationType=dedication)
        if (record.get("MinimumGameEra"),record.get("MaximumGameEra"))!=("ERA_CLASSICAL","ERA_RENAISSANCE"):
            raise UnsupportedRule(f"Changed dedication era bounds: {dedication}")
        seen=_rows(t,"CommemorationModifiers",CommemorationType=dedication)
        direct=[dedication+"_"+s for s in records if s!="GA_CHARGES_MODIFIER"]
        if sorted(str(r.get("ModifierId")) for r in seen)!=sorted(direct):
            raise UnsupportedRule(f"Changed dedication linkage: {dedication}")
        for suffix,(mod,coll,effect,owner,subject,args) in records.items():
            identity=dedication+"_"+suffix
            row=_one(t,"Modifiers",ModifierId=identity)
            permanent=int(suffix=="GA_CHARGES_MODIFIER")
            subject_stack=1 if suffix.endswith("_DISCOUNT_MODIFIER") else None
            if (row.get("ModifierType")!="MODIFIER_"+mod or "OwnerRequirementSetId" not in row
                or "SubjectRequirementSetId" not in row or row["OwnerRequirementSetId"]!=owner
                or row["SubjectRequirementSetId"]!=subject or any(row.get(k)!=0 for k in (
                    "NewOnly","Repeatable","RunOnce")) or row.get("Permanent")!=permanent
                or "OwnerStackLimit" not in row or row["OwnerStackLimit"] is not None
                or "SubjectStackLimit" not in row or row["SubjectStackLimit"]!=subject_stack):
                raise UnsupportedRule(f"Changed modifier semantics: {identity}")
            dynamic=_one(t,"DynamicModifiers",ModifierType="MODIFIER_"+mod)
            if (dynamic.get("CollectionType"),dynamic.get("EffectType"))!=("COLLECTION_"+coll,"EFFECT_"+effect):
                raise UnsupportedRule(f"Changed dynamic modifier: {identity}")
            _args(t,"ModifierArguments","ModifierId",identity,args)
    units=frozenset(r["UnitType"] for r in _rows(t,"Units") if isinstance(r.get("UnitType"),str))
    civilians=frozenset(r["Type"] for r in _rows(t,"TypeTags",Tag="CLASS_LANDCIVILIAN") if r.get("Type") in units)
    if not set(UNIT_REQ.values())<=units or not {"UNIT_BUILDER","UNIT_SETTLER"}<=civilians:
        raise UnsupportedRule("Missing native unit/tag identity")
    return EraFaith(tuple(chronology.items()),civilians,units,sha)
