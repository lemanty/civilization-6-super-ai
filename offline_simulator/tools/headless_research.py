"""Isolated offline Civ VI technology/civic research with explicit effective costs."""
import argparse
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import sys
from types import MappingProxyType


SCHEMA="civ6-headless-research-rules-v1"
TRACKS=("technology","civic")
YIELDS=("food","production","gold","science","culture","faith")
DRIVER={"technology":"science","civic":"culture"}
TABLES={"technology":("Technologies","TechnologyType","TechnologyPrereqs","Technology","PrereqTech"),
        "civic":("Civics","CivicType","CivicPrereqs","Civic","PrereqCivic")}
SCALE=1000000


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def point(v,field):
    require(type(v) in (int,float,Decimal),f"{field}: expected number")
    try:
        d=Decimal(str(v))
        require(d.is_finite() and 0<=d<=10**9,f"{field}: invalid amount")
        fixed=d*SCALE
        require(fixed==fixed.to_integral_value(),f"{field}: use no more than six decimal places")
        return int(fixed)
    except InvalidOperation as exc:
        raise ValueError(f"{field}: invalid amount") from exc


def shown(v):
    return v//SCALE if v%SCALE==0 else v/SCALE


def identifier(v,field):
    require(isinstance(v,str) and bool(v) and v==v.strip(),f"{field}: missing identifier")
    return v


def supplied_yields(row):
    require(isinstance(row,dict) and set(row)==set(YIELDS),"all six named yields are required")
    return tuple(point(row[key],key) for key in YIELDS)


def as_yields(values):
    return dict(zip(YIELDS,map(shown,values),strict=True))


@dataclass(frozen=True)
class Node:
    id:str
    base_cost:int
    prerequisites:frozenset
    effective_cost:int|None
    effective_cost_source:str|None
    modifier_context:str|None


@dataclass(frozen=True)
class Rules:
    catalogs:object
    fingerprint:str
    game_speed:str
    ruleset:str
    idle_policy:str
    switch_policy:str


@dataclass(frozen=True)
class Queue:
    active:str|None=None
    completed:frozenset=frozenset()
    progress:tuple=()
    overflow:int=0


@dataclass(frozen=True)
class State:
    rules_fingerprint:str
    turn:int
    technology:Queue
    civic:Queue
    gross_yields:tuple=(0,)*6


def ensure_acyclic(all_deps):
    remaining={n:set(reqs) for n,reqs in all_deps.items()}
    while remaining:
        ready={k for k,v in remaining.items() if not v}
        require(ready,"cyclic research prerequisites")
        remaining={k:v-ready for k,v in remaining.items() if k not in ready}


def load_rules(raw,effective_costs=None):
    """Native-style rows plus caller-proven costs; base Cost never auto-multiplies."""
    require(raw.get("schema",SCHEMA)==SCHEMA,"unsupported research rule schema")
    require(not (raw.get("unsupported_effects") or raw.get("active_effects")),
            "active research effects must be reflected in proven frozen costs, not applied implicitly")
    speed=identifier(raw["game_speed"],"game_speed")
    ruleset=identifier(raw["ruleset"],"ruleset")
    idle=raw["idle_policy"]
    switch=raw["switch_policy"]
    require(idle in ("bank","reject_positive_yield"),"unsupported idle research policy")
    require(switch in ("retain_progress","deny"),"unsupported queue-switch policy")
    costs=(raw.get("effective_costs") or {}) if effective_costs is None else effective_costs
    require(isinstance(costs,dict) and set(costs)<=set(TRACKS),"invalid effective_costs tracks")
    catalogs={}
    for track,(table,key,prereq_table,child,prereq) in TABLES.items():
        records=raw[table]
        dependencies=raw[prereq_table]
        require(isinstance(records,list) and len(records)<=512,"invalid research node table")
        require(isinstance(dependencies,list) and len(dependencies)<=4096,"invalid prerequisite table")
        base={}
        for item in records:
            node=identifier(item[key],key)
            cost=point(item["Cost"],"raw Cost")
            require(node not in base,"duplicate research node")
            require(cost>0,"raw Cost must be positive")
            base[node]=cost
        deps={node:set() for node in base}
        for item in dependencies:
            dep,needed=item[child],item[prereq]
            require(dep in base and needed in base,"prerequisite references an unknown node")
            require(needed not in deps[dep],"duplicate prerequisite")
            deps[dep].add(needed)
        ensure_acyclic(deps)
        given=costs.get(track,{})
        require(isinstance(given,dict) and set(given)<=set(base),"effective costs reference an unknown node")
        normalized={}
        for node,data in given.items():
            require(isinstance(data,dict),"effective cost requires value and provenance")
            require(set(data)<={"cost","source","modifier_context","unsupported_effects"},
                    "unsupported cost formula or modifier fields; pass the resolved effective cost")
            cost=point(data["cost"],"effective cost")
            source=identifier(data["source"],"effective cost source")
            context=identifier(data["modifier_context"],"modifier_context")
            require(cost>0,"effective cost must be positive")
            require(data.get("unsupported_effects",[])==[],
                    "unsupported effective-cost effects; supply proven frozen cost first")
            normalized[node]=(cost,source,context)
        catalogs[track]=MappingProxyType({node:Node(node,cost,frozenset(deps[node]),
                     *normalized.get(node,(None,None,None))) for node,cost in base.items()})
    context=dict(raw,effective_costs=costs)
    digest=hashlib.sha256(json.dumps(context,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()
    return Rules(MappingProxyType(catalogs),digest,speed,ruleset,idle,switch)


def valid_progress(queue,catalog):
    require(isinstance(queue,dict),"invalid queue state")
    known=queue.get("completed",[])
    require(isinstance(known,list) and all(isinstance(k,str) for k in known) and len(set(known))==len(known),
            "expected distinct completed and known research ids")
    done=frozenset(known)
    require(done<=set(catalog),"completed research node not in catalog")
    require(all(catalog[node].prerequisites<=done for node in done),
            "completed research has unmet prerequisites")
    prior=queue.get("progress",{})
    require(isinstance(prior,dict) and set(prior)<=set(catalog)-done,
            "unknown or completed research progress")
    values=[]
    for node,v in prior.items():
        progress=point(v,"research progress")
        target=catalog[node]
        require(target.prerequisites<=done and target.effective_cost is not None
                and progress<target.effective_cost,"prior progress is not supported by frozen costs or prereqs")
        if progress:
            values.append((node,progress))
    active=queue.get("active")
    if active is not None:
        require(active in catalog and active not in done,"unknown or completed active research")
        node=catalog[active]
        require(node.effective_cost is not None and node.prerequisites<=done,
                "active item lacks prerequisites or supported effective cost")
    return Queue(active,done,tuple(sorted(values)),point(queue.get("overflow",0),"overflow"))


def load_state(row,rules):
    require(row.get("rules_sha256",rules.fingerprint)==rules.fingerprint,
            "research state cost or rule fingerprint changed")
    turn=row["turn"]
    require(type(turn) is int and 0<=turn<=100000,"invalid turn")
    return State(rules.fingerprint,turn,*(valid_progress(row.get(track,{}),rules.catalogs[track])
                 for track in TRACKS),supplied_yields(row.get("gross_yields",dict.fromkeys(YIELDS,0))))


def verify_state(rules,state):
    require(state.rules_fingerprint==rules.fingerprint,"research state cost or rule fingerprint changed")


def choose(rules,state,track,node):
    """Return original state and an explicit denial for policy-invalid decisions."""
    verify_state(rules,state)
    event=dict(track=track,node=node,turn=state.turn)
    def deny(reason,**extra):
        return state,dict(event,status="denied",reason=reason,**extra)
    if track not in TRACKS:
        return deny("unknown_track")
    queue=getattr(state,track)
    if not isinstance(node,str):
        return deny("invalid_node_id")
    target=rules.catalogs[track].get(node)
    if target is None:
        return deny("unknown_node")
    if node in queue.completed:
        return deny("already_completed")
    if not target.prerequisites<=queue.completed:
        return deny("unmet_prerequisites",missing=sorted(target.prerequisites-queue.completed))
    if target.effective_cost is None:
        return deny("effective_cost_unavailable")
    if queue.active==node:
        return state,dict(event,status="unchanged",reason="already_active")
    if queue.active is not None and rules.switch_policy=="deny":
        return deny("queue_switch_unsupported")
    return replace(state,**{track:replace(queue,active=node)}),dict(event,status="selected",
                         previous=queue.active,effective_cost=shown(target.effective_cost),
                         effective_cost_source=target.effective_cost_source,
                         modifier_context=target.modifier_context)


def update_queue(queue,node,generated,track):
    credit=queue.overflow+generated
    progress=dict(queue.progress)
    previous=progress.get(node.id,0)
    after=previous+credit
    if after<node.effective_cost:
        if after:
            progress[node.id]=after
        later=replace(queue,progress=tuple(sorted(progress.items())),overflow=0)
        event=dict(track=track,node=node.id,status="advanced",progress=shown(after),overflow=0)
    else:
        progress.pop(node.id,None)
        overflow=after-node.effective_cost
        later=Queue(None,queue.completed|{node.id},tuple(sorted(progress.items())),overflow)
        event=dict(track=track,node=node.id,status="completed",progress=shown(node.effective_cost),
                   overflow=shown(overflow))
    return later,dict(event,effective_cost=shown(node.effective_cost),
                      effective_cost_source=node.effective_cost_source,
                      modifier_context=node.modifier_context,generated_yield=shown(generated),
                      previous_progress=shown(previous),previous_overflow=shown(queue.overflow))


def advance(rules,state,yields,*,unsupported_effects=()):
    """Advance both tracks atomically from one turn's caller-supplied yield vector."""
    verify_state(rules,state)
    values=supplied_yields(yields)
    event=dict(turn=state.turn,attempt_to_turn=state.turn+1,yields=as_yields(values))
    if unsupported_effects:
        return state,dict(event,status="denied",reason="unsupported_research_effects",
                          unsupported_effects=list(unsupported_effects))
    by_track={track:values[YIELDS.index(DRIVER[track])] for track in TRACKS}
    if rules.idle_policy=="reject_positive_yield":
        idle=[track for track in TRACKS if by_track[track] and getattr(state,track).active is None]
        if idle:
            return state,dict(event,status="denied",reason="yield_while_idle_not_modeled",tracks=idle)
    updates={}
    outcomes=[]
    for track in TRACKS:
        queue=getattr(state,track)
        delta=by_track[track]
        if queue.active is None:
            updates[track]=replace(queue,overflow=queue.overflow+delta)
            outcomes.append(dict(track=track,status="idle",generated_yield=shown(delta),
                                 overflow=shown(queue.overflow+delta)))
        else:
            node=rules.catalogs[track][queue.active]
            updates[track],outcome=update_queue(queue,node,delta,track)
            outcomes.append(outcome)
    totals=tuple(a+b for a,b in zip(state.gross_yields,values,strict=True))
    later=replace(state,turn=state.turn+1,gross_yields=totals,**updates)
    return later,dict(event,status="advanced",tracks=outcomes)


def state_snapshot(value):
    row=dict(turn=value.turn,rules_sha256=value.rules_fingerprint,gross_yields=as_yields(value.gross_yields))
    for track in TRACKS:
        q=getattr(value,track)
        row[track]=dict(active=q.active,completed=sorted(q.completed),overflow=shown(q.overflow),
                        progress={node:shown(v) for node,v in q.progress})
    return row


def drive(rules,start,turns):
    """Tiny generic replay driver. Each item has selections and one yield vector."""
    require(isinstance(turns,list) and len(turns)<=100,"expected 0-100 scripted turns")
    state=start
    events=[]
    for turn in turns:
        selections=turn.get("select",{})
        require(isinstance(selections,dict) and set(selections)<=set(TRACKS),"invalid scripted selections")
        for track in TRACKS:
            if track in selections:
                state,event=choose(rules,state,track,selections[track])
                events.append(dict(stage="selection",**event))
        state,event=advance(rules,state,turn["yields"],
                            unsupported_effects=turn.get("unsupported_effects",()))
        events.append(dict(stage="turn",**event))
        if event["status"]=="denied":
            break
    return dict(schema="civ6-headless-research-report-v1",simulation_only=True,training_labels=False,
                native_evidence_validated=False,game_speed=rules.game_speed,ruleset=rules.ruleset,
                rules_sha256=rules.fingerprint,initial=state_snapshot(start),end=state_snapshot(state),
                events=events,limitations=[
                    "Raw catalog Cost is metadata; no speed multiplier, boost or policy applied automatically",
                    "Effective costs and yield vectors must be supplied or proven outside this driver",
                    "Prerequisite rows are conjunctive; export distinct alternative/unsupported rules separately",
                    "One completion per track per tick; excess only moves on a later tick",
                    "No research boosts, civic selections, era effects, city trading, or dynamic modifiers modeled"])


def demo_input():
    costs=lambda entries:{key:dict(cost=value,source="synthetic-fixture",modifier_context="none-fixture")
                         for key,value in entries}
    rules=dict(schema=SCHEMA,game_speed="GAMESPEED_ONLINE",ruleset="RULESET_EXPANSION_2",
               idle_policy="bank",switch_policy="retain_progress",
               Technologies=[dict(TechnologyType="TECH_POTTERY",Cost=25),
                             dict(TechnologyType="TECH_WRITING",Cost=50)],
               TechnologyPrereqs=[dict(Technology="TECH_WRITING",PrereqTech="TECH_POTTERY")],
               Civics=[dict(CivicType="CIVIC_CODE_OF_LAWS",Cost=20),
                       dict(CivicType="CIVIC_FOREIGN_TRADE",Cost=40)],
               CivicPrereqs=[dict(Civic="CIVIC_FOREIGN_TRADE",PrereqCivic="CIVIC_CODE_OF_LAWS")],
               effective_costs=dict(technology=costs([("TECH_POTTERY",12),("TECH_WRITING",23)]),
                                    civic=costs([("CIVIC_CODE_OF_LAWS",10),("CIVIC_FOREIGN_TRADE",25)])))
    yield_=dict(food=4,production=3,gold=2,science=7,culture=6,faith=1)
    turns=[dict(select=dict(technology="TECH_WRITING",civic="CIVIC_CODE_OF_LAWS"),yields=yield_),
           dict(select=dict(technology="TECH_POTTERY"),yields=yield_),
           dict(select=dict(civic="CIVIC_FOREIGN_TRADE"),yields=yield_),
           dict(select=dict(technology="TECH_WRITING"),yields=yield_)]
    return dict(rules=rules,state=dict(turn=1),turns=turns)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",nargs="?",type=Path,help="JSON rules + state + scripted turns")
    p.add_argument("--demo",action="store_true")
    args=p.parse_args()
    if bool(args.input)==args.demo:
        p.error("choose one input or --demo")
    try:
        row=demo_input() if args.demo else json.loads(args.input.read_text(encoding="utf-8-sig"))
        rules=load_rules(row["rules"])
        start=load_state(row["state"],rules)
        result=drive(rules,start,row["turns"])
        result["input_source"]="synthetic" if args.demo else "caller_supplied"
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,TypeError,OSError,KeyError,AttributeError) as exc:
        print(f"Unsupported research input: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
