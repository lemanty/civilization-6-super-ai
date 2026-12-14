"""Bounded 60-turn single-city surrogate with an explicit production queue."""
import argparse
from dataclasses import dataclass, replace
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import time

import headless_opening as sim
import headless_weight_sweep as weighted


SCHEMA="civ6-headless-campaign-queue-v1"
POLICIES=sim.POLICIES+("fixed-baseline","economy-candidate")
MAX_CAMPAIGN_TICKS=60
HEADROOM=.5
CANDIDATE=weighted.Weights(1,1,.12,0)
ZERO=sim.Yield(0,0,0)


@dataclass(frozen=True)
class Project:
    id:str
    production_cost:int
    minimum_population:int
    population_cost:int
    builder_charges:int
    yields:sim.Yield


def queue_from_json(payload,initial):
    sim.require(payload.get("schema")==SCHEMA,"invalid campaign queue schema")
    jobs=payload["projects"]
    sim.require(isinstance(jobs,list) and 1<=len(jobs)<=16,"expected 1-16 explicit projects")
    out=[]
    for row in jobs:
        label=sim.name(row["id"],"project id",r"[A-Z0-9_]+")
        cost=sim.amount(row["production_cost"],"project cost")
        min_pop=sim.int_field(row.get("minimum_population",1),"minimum_population",1,100)
        pop_cost=sim.int_field(row.get("population_cost",0),"population_cost",0,5)
        charges=sim.int_field(row.get("builder_charges",0),"builder_charges",0,10)
        extra=sim.yields(row["base_yield_add"],"base_yield_add") if "base_yield_add" in row else ZERO
        sim.require(cost>0 and min_pop>pop_cost,"project cost must be positive and leave at least 1 citizen")
        out.append(Project(label,cost,min_pop,pop_cost,charges,extra))
    sim.require((out[0].id,out[0].production_cost)==(initial.project,initial.project_cost),
                "first queue item must match the frozen currently active project")
    sim.require(initial.population>=out[0].minimum_population,
                "frozen current project does not meet queue population rule")
    fp=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),
                                allow_nan=False).encode()).hexdigest()
    return tuple(out),fp


def choice(state,policy):
    if policy=="fixed-baseline":
        return weighted.select_action(state,weighted.BASELINE)
    if policy=="economy-candidate":
        return weighted.select_action(state,CANDIDATE)
    return sim.policy_action(state,policy)


def campaign(initial,projects,end_turn,policy,*,trace=False,selector=None,require_growth=False,rate_rules=None,
             measured_production=None):
    ticks=sim.int_field(end_turn-initial.turn,"campaign turns",1,MAX_CAMPAIGN_TICKS)
    sim.require(policy in POLICIES,"unknown campaign policy")
    sim.require(projects and (projects[0].id,projects[0].production_cost)==
                (initial.project,initial.project_cost),"queue does not match initial project")
    selector=choice if selector is None else selector
    state=initial
    index=0
    milestones=[]
    trajectory=[]
    gold_spent=0
    min_gold=state.treasury
    pending=None
    carried=0
    idle_ticks=wait_ticks=0
    for _elapsed in range(ticks):
        # Only start a new project at the next simulated turn boundary. The final
        # tile yields from the finishing turn are not reused by the next project.
        if pending is not None:
            job=projects[pending]
            if state.population>=job.minimum_population:
                index=pending
                quoted=job.production_cost if measured_production is None else measured_production.quote(
                    state,job,index)
                # This adapter only handles carry less than the next order's
                # cost; instant queue completion must have its own evidence.
                sim.require(carried<quoted,"instant completion from prior overflow not verified")
                state=replace(state,project=job.id,project_cost=quoted,
                              production=carried,completed_turn=None)
                carried=0
                pending=None
            else:
                wait_ticks+=1
        elif state.completed_turn is not None:
            idle_ticks+=1
        old_done=state.completed_turn
        old_gold=state.treasury
        if require_growth and state.population not in dict(state.growth_thresholds):
            raise ValueError(f"missing growth threshold at turn {state.turn}, pop {state.population}")
        if measured_production is not None and _elapsed==0:
            state=replace(state,project_cost=measured_production.quote(state,projects[0],0))
        action=selector(state,policy)
        state,event=sim.step(state,action,rate_rules=rate_rules)
        if rate_rules is not None and hasattr(rate_rules,"settled_turn"):
            rate_rules.settled_turn(state,event)
        paid=sim.amount(event["gold_spent"],"gold spent")
        gold_spent+=paid
        min_gold=min(min_gold,old_gold-paid,state.treasury)
        if old_done is None and state.completed_turn is not None:
            job=projects[index]
            sim.require(state.population>job.population_cost,"completed project would leave no citizens")
            state=replace(state,population=state.population-job.population_cost,
                          builder_charges=state.builder_charges+job.builder_charges,
                          city_base_yield=state.city_base_yield+job.yields)
            milestones.append(dict(queue_index=index,project=job.id,completed_turn=state.turn,
                                   population_cost=job.population_cost,builder_charges_added=job.builder_charges,
                                   base_yield_added=job.yields.output()))
            if rate_rules is not None:
                rate_rules.completed(job.id)
            if index+1<len(projects):
                pending=index+1
                if measured_production is not None:
                    carried=measured_production.carry(state,job,index,event)
        if trace:
            trajectory.append(dict(event,project=state.project,campaign_population=state.population,
                                   campaign_builder_charges=state.builder_charges,
                                   queued_next=projects[pending].id if pending is not None else None,
                                   verified_carry_pending=sim.units(carried) if measured_production else None,
                                   **({} if rate_rules is None else rate_rules.observables())))
    final_yield,_=sim.total_yield(state)
    end=dict(turn=state.turn,population=state.population,builder_charges=state.builder_charges,
             net_food_per_turn=sim.units(final_yield.food-2000*state.population),
             production_per_turn=sim.units(final_yield.production),
             gold_per_turn=sim.units(final_yield.gold),
             tracked_owned_tiles=sum(t.owned for t in state.tiles),
             gold_stock=sim.units(state.treasury),food_stock=sim.units(state.food),
             gold_spent=sim.units(gold_spent),min_gold_stock=sim.units(min_gold),
             production_project=state.project,production_stock=sim.units(state.production),
             production_project_complete=state.completed_turn is not None,
             waiting_for_population_ticks=wait_ticks,idle_after_queue_ticks=idle_ticks,
             verified_carry_pending=sim.units(carried) if measured_production else None,
             next_project=projects[pending].id if pending is not None else (
                projects[index+1].id if index+1<len(projects) else None))
    if rate_rules is not None:
        end.update(rate_rules.observables())
    out=dict(policy=policy,start_turn=initial.turn,end_turn=state.turn,ticks=ticks,
             projects_completed=len(milestones),milestones=milestones,end_state=end)
    if trace:
        out["trajectory"]=trajectory
    return out


def with_synthetic_growth(state, *, first=8):
    """Explicit 1->2 and overflow brackets for synthetic fixtures, not native speed constants."""
    sim.require(state.source=="synthetic","do not substitute training growth constants on native maps")
    thresholds={1:sim.amount(first,"synthetic first growth")}
    thresholds.update({p:sim.amount(n,"synthetic additional growth") for p,n in
                       enumerate((51,66,84,105,130,158),5)})
    thresholds.update(dict(state.growth_thresholds))
    return replace(state,growth_thresholds=tuple(sorted(thresholds.items())))


def demo():
    row=sim.demo_snapshot()
    row["map_id"]="synthetic-campaign-t60"
    row["city"].update(turn=0,population=2)
    row["growth_thresholds"].update({"4":36,"5":51,"6":66,"7":84,"8":105,"9":130})
    row["project"].update(id="UNIT_SCOUT",production_cost=14)
    initial=sim.snapshot(row)
    queue=dict(schema=SCHEMA,projects=[
        dict(id="UNIT_SCOUT",production_cost=14),
        dict(id="UNIT_BUILDER",production_cost=20,builder_charges=3),
        dict(id="UNIT_SETTLER",production_cost=36,minimum_population=2,population_cost=1),
        dict(id="BUILDING_GRANARY",production_cost=30,base_yield_add=dict(food=1,production=0,gold=0)),
        dict(id="UNIT_SLINGER",production_cost=19),
        dict(id="BUILDING_MONUMENT",production_cost=30),
        dict(id="UNIT_SETTLER",production_cost=42,minimum_population=2,population_cost=1),
    ])
    projects,fingerprint=queue_from_json(queue,initial)
    return initial,projects,fingerprint


def benchmark(initial,projects,end_turn,policy,count,batches):
    sim.int_field(count,"runs per batch",1,20000)
    sim.int_field(batches,"batches",1,7)
    sim.require(count*batches<=30000,"benchmark is bounded to 30,000 runs")
    expected=campaign(initial,projects,end_turn,policy)
    durations=[]
    for _ in range(batches):
        start=time.perf_counter()
        for _attempt in range(count):
            latest=campaign(initial,projects,end_turn,policy)
        duration=time.perf_counter()-start
        sim.require(latest==expected,"benchmark trajectory was not deterministic")
        durations.append(duration)
    seconds=sum(durations)
    slowest=count/max(durations)
    return dict(policy=policy,same_frozen_snapshot=True,runs_per_batch=count,batches=batches,
                complete_rollouts=count*batches,turn_steps=(end_turn-initial.turn)*count*batches,
                batch_seconds=[round(s,6) for s in durations],compute_seconds=round(seconds,6),
                median_rollouts_per_second=round(count/statistics.median(durations),3),
                slowest_batch_rollouts_per_second=round(slowest,3),headroom_factor=HEADROOM,
                conservative_rolling_24h_sim_rollouts=math.floor(slowest*HEADROOM*86400),
                scope="Single process, same frozen snapshot; pure compute timedelta only. "
                      "Excludes input capture, native replay, training updates, orchestration, disk I/O, "
                      "varied map complexity and resource contention.")


def diverse_benchmark():
    """Independent one-pass multi-fixture throughput reference, not a policy ranker."""
    from headless_robust_sweep import scenarios
    cases,_families=scenarios()
    presets=(
        ("expansion", [("UNIT_BUILDER",20,1,0,3),("BUILDING_GRANARY",30,1,0,0),
                       ("UNIT_SETTLER",42,2,1,0),("UNIT_SLINGER",22,1,0,0)]),
        ("worker-investment", [("UNIT_BUILDER",20,1,0,3),("UNIT_BUILDER",26,1,0,3),
                               ("BUILDING_GRANARY",30,1,0,0),("BUILDING_MONUMENT",34,1,0,0),
                               ("UNIT_SETTLER",42,2,1,0)]),
        ("long-queue", [("UNIT_SLINGER",20,1,0,0),("UNIT_BUILDER",25,1,0,3),
                        ("BUILDING_GRANARY",32,1,0,0),("BUILDING_MONUMENT",36,1,0,0),
                        ("UNIT_SETTLER",48,2,1,0),("UNIT_TRADER",48,1,0,0),
                        ("BUILDING_LIBRARY",60,1,0,0),("UNIT_SETTLER",58,2,1,0)]),
    )
    work=[]
    identity=set()
    for part,tail in presets:
        group=[]
        for name,_split,raw in cases:
            # Normalize the start to T0 and floor pop at 2 so the fixed initial
            # settler is a legal ongoing project for this test harness.
            canonical=(raw.fingerprint+"|campaign-t0-pop-floor2").encode()
            initial=replace(raw,turn=0,population=max(2,raw.population),
                            fingerprint=hashlib.sha256(canonical).hexdigest())
            head=[dict(id=initial.project,production_cost=sim.units(initial.project_cost),
                       minimum_population=2,population_cost=1)]
            queue=dict(schema=SCHEMA,projects=head+[dict(
                id=label,production_cost=cost,minimum_population=min_pop,population_cost=pop_cost,
                builder_charges=charges,**({"base_yield_add":dict(food=1,production=0,gold=0)}
                                           if label=="BUILDING_GRANARY" else {}))
                for label,cost,min_pop,pop_cost,charges in tail])
            projects,queue_sha=queue_from_json(queue,initial)
            for policy in POLICIES:
                key=(initial.fingerprint,queue_sha,policy)
                sim.require(key not in identity,"duplicate diverse workload configuration")
                identity.add(key)
                group.append((name,initial,projects,policy))
        work.append((part,group))
    durations=[]
    outcomes=set()
    total_rollouts=0
    report=[]
    for variant,group in work:
        start=time.perf_counter()
        results=[campaign(initial,projects,60,policy) for _,initial,projects,policy in group]
        duration=time.perf_counter()-start
        durations.append(duration)
        total_rollouts+=len(results)
        for (name,*_),result in zip(group,results,strict=True):
            outcomes.add((name,variant,tuple(m["completed_turn"] for m in result["milestones"]),
                          result["end_state"]["population"],result["end_state"]["gold_stock"],
                          result["end_state"]["gold_spent"]))
        report.append(dict(queue_variant=variant,rollouts=len(results),
                           compute_seconds=round(duration,6),
                           rollouts_per_second=round(len(results)/duration,3),
                           average_idle_ticks=round(statistics.mean(
                               r["end_state"]["idle_after_queue_ticks"] for r in results),3)))
    all_seconds=sum(durations)
    slowest=min(len(group)/duration for (_,group),duration in zip(work,durations,strict=True))
    return dict(independent_configurations=len(identity),complete_rollouts=total_rollouts,
                turn_steps=total_rollouts*60,synthetic_snapshots=len(cases),queue_variants=len(presets),
                policies=list(POLICIES),distinct_case_queue_outcome_signatures=len(outcomes),
                by_queue=report,compute_seconds=round(all_seconds,6),
                observed_rollouts_per_second=round(total_rollouts/all_seconds,3),
                slowest_queue_rollouts_per_second=round(slowest,3),headroom_factor=HEADROOM,
                conservative_rolling_24h_sim_rollouts=math.floor(slowest*HEADROOM*86400),
                scope="One pass, distinct scenario × queue × policy combinations; "
                      "all inputs are synthetic and no model update or true native game is timed.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",nargs="?",type=Path)
    p.add_argument("--queue",type=Path,help="explicit campaign production queue JSON")
    p.add_argument("--demo",action="store_true")
    p.add_argument("--end-turn",type=int,default=60)
    p.add_argument("--policy",choices=POLICIES,action="append")
    p.add_argument("--trace",action="store_true")
    p.add_argument("--benchmark",metavar="RUNS_PER_BATCH",type=int,default=0)
    p.add_argument("--batches",type=int,default=3)
    p.add_argument("--diverse-benchmark",action="store_true",
                   help="also measure 24 synthetic snapshots × 3 queues × 5 policies, 60 steps each")
    args=p.parse_args()
    if args.demo and (args.snapshot or args.queue) or not args.demo and not (args.snapshot and args.queue):
        p.error("use --demo, or supply a frozen snapshot AND --queue")
    try:
        if args.demo:
            initial,projects,queue_sha=demo()
        else:
            initial=sim.read_snapshot(args.snapshot)
            queue=json.loads(args.queue.read_text(encoding="utf-8-sig"))
            projects,queue_sha=queue_from_json(queue,initial)
        policies=list(dict.fromkeys(args.policy or ("fixed-baseline","economy-candidate")))
        simulations=[campaign(initial,projects,args.end_turn,policy,trace=args.trace) for policy in policies]
        capacity=(benchmark(initial,projects,args.end_turn,policies[0],args.benchmark,args.batches)
                  if args.benchmark else None)
        diversity=diverse_benchmark() if args.diverse_benchmark else None
        print(json.dumps(dict(schema="civ6-headless-campaign-report-v1",simulation_only=True,
                              training_labels=False,native_evidence_validated=False,
                              snapshot_sha256=initial.fingerprint,queue_sha256=queue_sha,
                              input_source=initial.source,map_id=initial.map_id,
                              start_turn=initial.turn,end_turn=args.end_turn,
                              limitations=[
                                  "One city; no combat, opponents, diplomacy, movement, research or cultural progress",
                                  "Completed settlers do not found cities; no conquest or victory outcome",
                                  "Predeclared static offer prices, visible plots, growth thresholds and project effects",
                                  "No project overflow, no housing/amenity model, no auto-generated legal future queue",
                                  "All post-turn results remain synthetic/surrogate, even when starting on a native snapshot",
                              ],simulations=simulations,benchmark=capacity,diverse_benchmark=diversity),
                         allow_nan=False,indent=2))
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        print(f"Invalid campaign input: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
