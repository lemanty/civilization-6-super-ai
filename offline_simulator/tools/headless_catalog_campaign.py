"""T60 catalog-backed mechanics; explicit synthetic inputs, not native replay."""
import argparse
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
from statistics import mean

import headless_campaign as campaign
from headless_development_iteration import fixture
from headless_empire_turn import research_rules
from headless_native_effects import _one, isolated_colonization
import headless_opening as sim
import headless_research as research
from headless_robust_sweep import scenarios
from headless_weight_sweep import BASELINE, select_action


def housing_multiplier(population,housing):
    gap=housing-population
    return (Fraction(1) if gap>=2 else Fraction(1,2) if gap==1
            else Fraction(0) if gap<=-5 else Fraction(1,4))


def exact_scaled(rate,factor):
    result=rate*factor
    if result.denominator!=1:
        raise ValueError("unsupported fractional rounding; no guessed native result")
    return int(result)


class CityRules:
    def __init__(self,catalog,*,housing,colonization_turn,known_tech):
        if type(housing) is not int or housing<0 or (
            colonization_turn is not None and (type(colonization_turn) is not int or colonization_turn<0)
        ):
            raise ValueError("explicit starting housing and policy start turn required")
        t=catalog["tables"]
        fixed={"CITY_FOOD_CONSUMPTION_PER_POPULATION":2,
               "CITY_HOUSING_LEFT_50PCT_GROWTH":1,
               "CITY_HOUSING_LEFT_25PCT_GROWTH":0,
               "CITY_HOUSING_LEFT_ZERO_GROWTH":-4}
        for k,v in fixed.items():
            if int(_one(t,"GlobalParameters",Name=k)["Value"])!=v:
                raise ValueError("unverified rule value: "+k)
        granary=_one(t,"Buildings",BuildingType="BUILDING_GRANARY")
        monument=_one(t,"Buildings",BuildingType="BUILDING_MONUMENT")
        if (granary["Housing"],granary["PrereqTech"],monument["Housing"])!=(2,"TECH_POTTERY",0):
            raise ValueError("building rules differ from audited rules")
        self.catalog=catalog
        self.building_food=_one(t,"Building_YieldChanges",BuildingType="BUILDING_GRANARY",YieldType="YIELD_FOOD")["YieldChange"]
        self.monument_base_culture=_one(t,"Building_YieldChanges",BuildingType="BUILDING_MONUMENT",YieldType="YIELD_CULTURE")["YieldChange"]
        if (self.building_food,self.monument_base_culture)!=(1,1):
            raise ValueError("unverified building yield")
        if "TECH_POTTERY" not in known_tech:
            raise ValueError("fixture must explicitly establish Pottery before granary queue")
        self.housing=housing
        self.built=set()
        self.base_culture=0
        self.colonization_turn=colonization_turn
        self.colonization_rate=isolated_colonization(catalog,"UNIT_SETTLER",1,policy_active=True,isolated=True)
        self.deficit_ticks=0

    def growth(self,state,surplus):
        if surplus<0:
            self.deficit_ticks+=1
            return surplus  # bounds bookkeeping; no starvation population inference
        return exact_scaled(surplus,housing_multiplier(state.population,self.housing))

    def production(self,state,base):
        active=self.colonization_turn is not None and state.turn>=self.colonization_turn
        if active and state.project=="UNIT_SETTLER":
            return exact_scaled(base,1+self.colonization_rate)
        return base

    def completed(self,project):
        if project in ("BUILDING_GRANARY","BUILDING_MONUMENT"):
            if project in self.built:
                raise ValueError("cannot complete a unique city building twice")
            self.built.add(project)
        if project=="BUILDING_GRANARY":
            self.housing+=2
        if project=="BUILDING_MONUMENT":
            self.base_culture+=self.monument_base_culture

    def observables(self):
        return dict(catalog_housing=self.housing,known_building_base_culture=self.base_culture,
                    unsupported_starvation_ticks=self.deficit_ticks)


class ResearchCityRules(CityRules):
    """Controlled integration, explicit effective-cost hypotheses (not native prices)."""
    TECH=("TECH_WRITING",)
    CIVIC=("CIVIC_CODE_OF_LAWS","CIVIC_FOREIGN_TRADE","CIVIC_EARLY_EMPIRE")

    def __init__(self,catalog):
        super().__init__(catalog,housing=4,colonization_turn=None,known_tech={"TECH_POTTERY"})
        declared=lambda values:{k:dict(cost=v,source="synthetic",modifier_context="T60 wiring test")
                                for k,v in values}
        self.research_rules=research_rules(catalog,{
            "technology":declared(zip(self.TECH,(25,),strict=True)),
            "civic":declared(zip(self.CIVIC,(10,20,35),strict=True)),
        })
        self.research=research.load_state(dict(turn=0,technology=dict(completed=["TECH_POTTERY"])),
                                          self.research_rules)
        self.faith=0

    def settled_turn(self,state,event):
        assert self.research.turn==state.turn-1
        for track,choices in (("technology",self.TECH),("civic",self.CIVIC)):
            q=getattr(self.research,track)
            if q.active is None:
                target=next((k for k in choices if k not in q.completed),None)
                if target:
                    new,answer=research.choose(self.research_rules,self.research,track,target)
                    if answer["status"]!="selected":
                        raise ValueError("fixture selected unsupported research: "+str(answer))
                    self.research=new
        self.research,answer=research.advance(self.research_rules,self.research,dict(
            event["yield_per_tick"],science=3,culture=2+self.base_culture,faith=1))
        if answer["status"]!="advanced":
            raise ValueError("unsupported research turn")
        self.faith+=1
        if self.colonization_turn is None and "CIVIC_EARLY_EMPIRE" in self.research.civic.completed:
            # The fixture's explicit choice equips it from the next update.
            self.colonization_turn=state.turn

    def observables(self):
        return dict(super().observables(),research=research.state_snapshot(self.research),
                    colonization_eligible_since=self.colonization_turn,
                    synthetic_faith_stock=self.faith)


def run_one(catalog,state,projects,*,colonization_turn=None,trace=False):
    if state.source!="synthetic":
        raise ValueError("native imports unavailable until actual queue quotes/provenance are aligned")
    rules=CityRules(catalog,housing=4,colonization_turn=colonization_turn,known_tech={"TECH_POTTERY"})
    projects=tuple(replace(job,yields=sim.Yield(rules.building_food*1000,0,0))
                   if job.id=="BUILDING_GRANARY" else job for job in projects)
    return campaign.campaign(campaign.with_synthetic_growth(state),projects,60,"fixed-baseline",
                             rate_rules=rules,require_growth=True,trace=trace,
                             selector=lambda x,_:select_action(x,BASELINE))


def combined_demo(catalog):
    state,jobs=fixture(scenarios()[0][0][2])
    rules=ResearchCityRules(catalog)
    jobs=tuple(replace(j,yields=sim.Yield(rules.building_food*1000,0,0))
               if j.id=="BUILDING_GRANARY" else j for j in jobs)
    row=campaign.campaign(campaign.with_synthetic_growth(state),jobs,60,"fixed-baseline",
                          rate_rules=rules,require_growth=True,trace=True,
                          selector=lambda x,_:select_action(x,BASELINE))
    return dict(used_tech_prices={"TECH_WRITING":25},
                hypothetical_per_turn_base=dict(science=3,culture=2,faith=1),
                scenario_only=True,run=row)


def report(catalog):
    rows=[]
    for name,split,raw in scenarios()[0]:
        state,jobs=fixture(raw)
        full=[run_one(catalog,state,jobs,colonization_turn=t,trace=name=="wallet-ladder-01")
              for t in (None,0)]
        def select(row):
            return dict(end=row["end_state"],settler_turns=[m["completed_turn"] for m in row["milestones"]
                                                            if m["project"]=="UNIT_SETTLER"])
        rows.append(dict(name=name,split=split,policy_off=select(full[0]),policy_on=select(full[1])))
        if name=="wallet-ladder-01":
            witness=dict(policy_off=full[0],policy_on=full[1])
    changed=[b["policy_on"]["settler_turns"][0]-b["policy_off"]["settler_turns"][0]
             for b in rows if b["policy_on"]["settler_turns"] and b["policy_off"]["settler_turns"]]
    return dict(mode="catalog_rules_synthetic_ab",runs=48,scenarios=24,turns=60,training_grade=False,
                runtime_parity=False,paired_first_settler=len(changed),
                mean_first_settler_delta=round(mean(changed),4),
                first_settler_earlier=sum(d<0 for d in changed),
                intentionally_unresolved=["synthetic effective project costs", "growth rounding and overflow",
                    "lifecycle and stacking of modifiers", "starvation", "loyalty-dependent monument culture",
                    "live opponents", "actual research costs, dynamic faith and era bonuses"],
                pairs=rows,demonstration=witness,research_economy_demo=combined_demo(catalog))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog",type=Path,required=True)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    doc=json.dumps(report(json.loads(a.catalog.read_text(encoding="utf-8-sig"))),indent=2,allow_nan=False)
    if a.output:
        with a.output.open("x",encoding="utf8") as f:
            f.write(doc+"\n")
    print(doc)


if __name__=="__main__":
    main()
