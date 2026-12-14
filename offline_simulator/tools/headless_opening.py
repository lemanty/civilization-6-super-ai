"""Deterministic Civ VI opening surrogate; no game, renderer or training labels.

Run --demo for a neutral synthetic check. demo_snapshot() is the complete input
schema; a native snapshot adapter must supply observed plot yields/offers and
identify the parent, and freeze the assumptions it cannot observe. The city
base yields exclude worked plots. The simulator never verifies native telemetry.
"""
import argparse
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import sys


SCHEMA = "civ6-headless-opening-v1"
MAX_TURNS = 25
POLICIES = ("hold", "builder_first", "tile_first")
LIMITATIONS = (
    "One city; static observed offers, no newly revealed tiles or changing purchase costs",
    "One action per tick; no movement or combat; improvement applies immediately",
    "Workers assigned by a deterministic yield rule; two food per citizen, integer growth per tick",
    "Supplied growth thresholds only; no starvation, housing or amenities",
    "One frozen production project; no unit placement, settler founding, policy cards or AI opponents",
    "No inference about unobserved native results or victory; all outcomes are surrogate only",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def int_field(value, field, minimum=0, maximum=1000000):
    require(type(value) is int and minimum <= value <= maximum,
            f"{field}: expected integer in [{minimum}, {maximum}]")
    return value


def bool_field(value,field):
    require(type(value) is bool,f"{field}: expected boolean")
    return value


def amount(value, field):
    require(type(value) in (int,float,Decimal),f"{field}: expected numeric")
    try:
        d=Decimal(str(value))
        require(d.is_finite() and 0<=d<=1000000, f"{field}: invalid amount")
        fixed=d*1000
        require(fixed==fixed.to_integral_value(),f"{field}: at most three decimal places")
        return int(fixed)
    except InvalidOperation as exc:
        raise ValueError(f"{field}: invalid amount") from exc


def units(fixed):
    return fixed//1000 if fixed%1000==0 else fixed/1000


def name(value,field,pattern=None):
    require(isinstance(value,str) and value and value.strip()==value,f"{field}: expected name")
    if pattern:
        require(re.fullmatch(pattern,value) is not None,f"{field}: invalid identifier")
    return value


@dataclass(frozen=True)
class Yield:
    food:int
    production:int
    gold:int

    def __add__(self, other):
        return Yield(self.food+other.food,self.production+other.production,self.gold+other.gold)

    def output(self):
        return dict(food=units(self.food),production=units(self.production),gold=units(self.gold))


def yields(obj,field):
    return Yield(*(amount(obj[k],f"{field}.{k}") for k in ("food","production","gold")))


@dataclass(frozen=True)
class Tile:
    id:str
    owned:bool
    city_radius:int
    safe:bool
    visible:bool
    buy_eligible:bool
    cost:int|None
    yields:Yield
    improvement:Yield|None
    improved:bool=False

    @property
    def current_yield(self):
        return self.yields+self.improvement if self.improved else self.yields


@dataclass(frozen=True)
class State:
    source:str
    fingerprint:str
    map_id:str
    parent_sha256:str|None
    ruleset:str
    game_speed:str
    turn:int
    population:int
    treasury:int
    food:int
    production:int
    builder_charges:int
    builder_buy_eligible:bool
    builder_price:int
    purchased_builders:int
    builder_charges_per_purchase:int
    city_base_yield:Yield
    tiles:tuple
    growth_thresholds:tuple
    project:str|None
    project_cost:int
    completed_turn:int|None


def snapshot(row):
    require(row.get("schema")==SCHEMA, f"expected {SCHEMA}; native logs are not simulator snapshots")
    source=row["source"]
    require(source in ("synthetic","captured"),"snapshot source must be synthetic or captured")
    map_id=name(row["map_id"],"map_id")
    parent=row.get("parent_sha256")
    if source=="captured":
        name(map_id,"captured map seed/game seed",r"-?\d+/-?\d+")
        parent=name(parent,"parent_sha256",r"[a-fA-F0-9]{64}").lower()
    else:
        require(parent is None,"synthetic input must not assert a native parent save")
    rules=name(row["ruleset"],"ruleset",r"[A-Z0-9_]+")
    speed=name(row["game_speed"],"game_speed",r"GAMESPEED_[A-Z0-9_]+")
    city=row["city"]
    turn=int_field(city["turn"],"turn")
    population=int_field(city["population"],"population",1,100)
    offer=row["builder_offer"]
    builder_price=amount(offer["gold_cost"],"builder_offer.gold_cost")
    require(builder_price>0,"builder purchase must have a positive supplied cost")
    tiles=[]
    taken=set()
    require(isinstance(row["tiles"],list) and len(row["tiles"])<=36,
            "tiles: expected a bounded list of 0-36 plots")
    for item in row["tiles"]:
        ident=name(item["id"],"tile.id",r"[a-zA-Z0-9_-]+")
        require(ident not in taken,"duplicate tile id")
        taken.add(ident)
        owned=bool_field(item["owned"],"tile.owned")
        visible=bool_field(item["visible"],"tile.visible")
        safe=bool_field(item["safe"],"tile.safe")
        eligible=bool_field(item["buy_eligible"],"tile.buy_eligible")
        radius=int_field(item["city_radius"],"tile.city_radius",1,3)
        # No hidden native observations are carried into this schema.
        require(visible,"tile evidence must be visible at capture; omit unknown tiles")
        cost=item.get("gold_cost")
        if cost is not None:
            cost=amount(cost,"tile.gold_cost")
        require(not eligible or (not owned and cost is not None and cost>0),
                "a buy-eligible tile requires a positive observed price and must not already be owned")
        delta=item.get("improvement")
        improved=bool_field(item.get("improved",False),"tile.improved")
        require(not improved or (owned and delta is not None),"improved tile requires owned plot and known delta")
        tiles.append(Tile(ident,owned,radius,safe,visible,eligible,cost,yields(item["yield"],"tile.yield"),
                          yields(delta,"tile.improvement") if delta is not None else None,improved))
    thresholds=row["growth_thresholds"]
    require(isinstance(thresholds,dict),"growth_thresholds must map population to supplied food thresholds")
    growth=[]
    for pop, threshold in thresholds.items():
        size=int_field(int(pop),"growth population",1,100)
        require(pop==str(size),"growth keys must be canonical positive integer strings")
        needed=amount(threshold,"growth threshold")
        require(needed>0,"growth threshold must be positive")
        growth.append((size,needed))
    project=row["project"]
    progress=amount(city["production_stock"],"city.production_stock")
    if project is None:
        require(progress == 0, "an empty queue cannot have project progress")
        project_id, project_cost = None, 0
    else:
        project_id=name(project["id"],"project.id",r"[A-Z0-9_]+")
        project_cost=amount(project["production_cost"],"project.production_cost")
        require(0<=progress<project_cost,"expected one active unfinished project")
    fingerprint=hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":"),
                                        ensure_ascii=True,allow_nan=False).encode()).hexdigest()
    return State(source,fingerprint,map_id,parent,rules,speed,turn,population,
                 amount(city["gold_stock"],"city.gold_stock"),amount(city["food_stock"],"city.food_stock"),
                 progress,int_field(city["builder_charges"],"city.builder_charges",0,25),
                 bool_field(offer["eligible"],"builder_offer.eligible"),builder_price,0,
                 int_field(offer["charges"],"builder_offer.charges",1,10),
                 yields(city["base_yield"],"city.base_yield"),tuple(sorted(tiles,key=lambda t:t.id)),
                 tuple(sorted(growth)),project_id,project_cost,None)


def read_snapshot(path):
    return snapshot(json.loads(Path(path).read_text(encoding="utf-8-sig")))


def legal_actions(state):
    actions=["hold"]
    # MVP supplies at most one builder offer; later prices are unknown.
    if (state.builder_buy_eligible and state.purchased_builders==0 and state.builder_charges==0
        and state.treasury>=state.builder_price):
        actions.append("buy_builder")
    for tile in state.tiles:
        if (tile.buy_eligible and not tile.owned and tile.visible and tile.safe and
            tile.cost is not None and state.treasury>=tile.cost):
            actions.append("buy_tile:"+tile.id)
        if tile.owned and tile.safe and tile.improvement is not None and not tile.improved and state.builder_charges:
            actions.append("improve:"+tile.id)
    return tuple(actions)


def total_yield(state, *, worked_override=None):
    candidates=[t for t in state.tiles if t.owned and t.visible and t.safe]
    candidates.sort(key=lambda t:(-tile_value(t.current_yield),t.id))
    if worked_override is None:
        worked=candidates[:state.population]
    else:
        ids=tuple(worked_override)
        legal={t.id:t for t in candidates}
        require(len(ids)<=state.population and len(ids)==len(set(ids)) and set(ids)<=legal.keys(),
                "worker replay requires distinct safe visible owned plots within population limit")
        worked=[legal[i] for i in ids]
    result=state.city_base_yield
    for tile in worked:
        result=result+tile.current_yield
    return result,tuple(t.id for t in worked)


def tile_value(v):
    # Shared fixed worker preference; not claimed to reproduce native UI focus.
    return 2*v.food+2*v.production+v.gold


def step(state,action,*,rate_rules=None,worked_override=None):
    require(action in legal_actions(state),f"illegal surrogate action: {action}")
    paid=0
    delta={}
    if action=="buy_builder":
        paid=state.builder_price
        delta.update(builder_charges=state.builder_charges_per_purchase,purchased_builders=1)
    elif ":" in action:
        verb,ident=action.split(":",1)
        tile=next(t for t in state.tiles if t.id==ident)
        if verb=="buy_tile":
            paid=tile.cost
            changed=replace(tile,owned=True,buy_eligible=False)
        else:
            changed=replace(tile,improved=True)
            delta["builder_charges"]=state.builder_charges-1
        delta["tiles"]=tuple(changed if t.id==ident else t for t in state.tiles)
    acted=replace(state,treasury=state.treasury-paid,**delta)
    produced,workers=total_yield(acted,worked_override=worked_override)
    if rate_rules is not None and hasattr(rate_rules,"city_yield"):
        produced=rate_rules.city_yield(produced)
    # This deliberately caps at supplied thresholds and never infers starvation.
    surplus=produced.food-2000*acted.population
    applied_growth=surplus if rate_rules is None else rate_rules.growth(acted,surplus)
    unclamped_food=acted.food+applied_growth
    food_floor_correction=max(0,-unclamped_food)
    food=unclamped_food+food_floor_correction
    population=acted.population
    growth_cost=0
    need=dict(acted.growth_thresholds).get(population)
    if need is not None and food>=need:
        population+=1
        growth_cost=need
        food-=growth_cost
    done=acted.completed_turn
    stock=acted.production
    production_applied=0
    available_overflow=0
    if done is None and acted.project is not None:
        production_applied=produced.production if rate_rules is None else rate_rules.production(acted,produced.production)
        stock=min(acted.project_cost,stock+production_applied)
        if stock==acted.project_cost:
            done=acted.turn+1
            available_overflow=acted.production+production_applied-acted.project_cost
    next_state=replace(acted,turn=acted.turn+1,treasury=acted.treasury+produced.gold,
                       food=food,population=population,production=stock,completed_turn=done)
    return next_state,dict(from_turn=acted.turn,turn=next_state.turn,action=action,worked=workers,
                           gold_spent=units(paid),yield_per_tick=produced.output(),
                           population_used=acted.population, net_food_before_growth=units(surplus),
                           growth_food_applied=units(applied_growth),project_production_applied=units(production_applied),
                           gross_production_above_cost=units(available_overflow),
                           gold_stock=units(next_state.treasury),population=population,
                           food_stock=units(food),
                           food_stock_ledger=dict(before=units(acted.food),
                                                  applied_growth=units(applied_growth),
                                                  floor_correction=units(food_floor_correction),
                                                  population_growth_cost=units(growth_cost)),
                           production_stock=units(stock),
                           builder_charges=next_state.builder_charges,project_completed_turn=done)


def policy_action(state,policy):
    require(policy in POLICIES,"unknown policy")
    if policy=="hold":
        return "hold"
    legal=legal_actions(state)
    improves=[]
    buys=[]
    viable=0
    before, _workers=total_yield(state)
    for tile in state.tiles:
        if tile.owned and tile.safe and tile.improvement is not None and not tile.improved:
            viable+=int(tile_value(tile.improvement)>0)
        improve="improve:"+tile.id
        if improve in legal:
            trial=replace(state,tiles=tuple(replace(t,improved=True) if t.id==tile.id else t for t in state.tiles))
            after,_=total_yield(trial)
            gain=tile_value(after)-tile_value(before)
            if gain>0:
                improves.append((-gain,improve))
        buy="buy_tile:"+tile.id
        if buy in legal:
            trial=replace(state,tiles=tuple(replace(t,owned=True) if t.id==tile.id else t for t in state.tiles))
            after,_=total_yield(trial)
            gain=tile_value(after)-tile_value(before)
            if gain>=2000:
                buys.append((-Decimal(gain)/Decimal(tile.cost),buy))
    build="buy_builder" if "buy_builder" in legal and viable>=2 else None
    tile=min(buys)[1] if buys else None
    improvement=min(improves)[1] if improves else None
    if policy=="builder_first":
        return improvement or build or tile or "hold"
    return tile or improvement or build or "hold"


def rollout(initial,policy,turns):
    int_field(turns,"turns",1,MAX_TURNS)
    state=initial
    events=[]
    gross=Yield(0,0,0)
    spent=0
    for _ in range(turns):
        action=policy_action(state,policy)
        state,event=step(state,action)
        events.append(event)
        spent+=amount(event["gold_spent"],"gold spent")
        gross=gross+yields(event["yield_per_tick"],"tick yields")
    return dict(policy=policy,turns=turns,events=events,summary=dict(
        end_turn=state.turn,population=state.population,gold_stock=units(state.treasury),
        food_stock=units(state.food),production_stock=units(state.production),
        project=state.project,project_completed_turn=state.completed_turn,
        gross_yields=gross.output(),gold_spent=units(spent),
        next_growth_threshold_missing=state.population not in dict(state.growth_thresholds)))


def demo_snapshot():
    def tile(ident,owned,yield_,cost=None,improvement=None):
        def make(v):
            return dict(zip(("food","production","gold"),v,strict=True))
        return dict(id=ident,owned=owned,safe=True,visible=True,city_radius=1,**{
            "yield":make(yield_),"buy_eligible":not owned,"gold_cost":cost,
            "improvement":make(improvement) if improvement else None})
    return dict(schema=SCHEMA,source="synthetic",map_id="demo-only",ruleset="RULESET_EXPANSION_2",
                game_speed="GAMESPEED_ONLINE",city=dict(turn=5,population=2,gold_stock=100,
                    food_stock=0,production_stock=0,builder_charges=0,
                    base_yield=dict(food=2,production=1,gold=1)),builder_offer=dict(
                    eligible=True,gold_cost=100,charges=3),project=dict(id="UNIT_SETTLER",production_cost=36),
                growth_thresholds={"2":15,"3":24,"4":36},tiles=[
                    tile("a",True,(2,1,0),improvement=(1,0,0)),
                    tile("b",True,(1,2,0),improvement=(0,1,0)),
                    tile("c",False,(2,3,1),cost=25,improvement=(0,1,0))])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot",nargs="?",type=Path)
    parser.add_argument("--demo",action="store_true",help="use a deliberately synthetic fixture")
    parser.add_argument("--turns",type=int,default=12)
    parser.add_argument("--policy",action="append",choices=POLICIES)
    parser.add_argument("--summary-only",action="store_true")
    args=parser.parse_args()
    if (args.snapshot is None)==(not args.demo):
        parser.error("choose exactly one input snapshot or --demo")
    try:
        state=snapshot(demo_snapshot()) if args.demo else read_snapshot(args.snapshot)
        results=[rollout(state,policy,args.turns) for policy in dict.fromkeys(args.policy or POLICIES)]
        if args.summary_only:
            for result in results:
                del result["events"]
        print(json.dumps(dict(schema="civ6-headless-surrogate-report-v1",simulation_only=True,
                              native_evidence_validated=False,
                              input_source=state.source,input_sha256=state.fingerprint,
                              parent_sha256=state.parent_sha256,map_id=state.map_id,ruleset=state.ruleset,
                              game_speed=state.game_speed,limitations=LIMITATIONS,
                              legal_at_start=legal_actions(state),policies=results),indent=2))
    except (ValueError,TypeError,OSError,AttributeError,KeyError,OverflowError) as exc:
        print(f"Invalid headless snapshot or simulation: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
