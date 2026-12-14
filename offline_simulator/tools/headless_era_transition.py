"""Resolve an era boundary only from scoped observed thresholds and age rules."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys


SCHEMA="civ6-era-transition-evidence-v1"
AGES=("dark","normal","golden","heroic")
ERA_RULE="dark_to_golden_is_heroic"
SCOPED=("game_speed","ruleset","map_id","player","from_era","to_era","hd_condition")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def integer(n,label,low=0):
    require(type(n) is int and low<=n<=1000000,f"{label}: invalid integer")
    return n


def text(value,label):
    require(isinstance(value,str) and value and value.strip()==value,f"{label}: missing evidence or identity")
    return value


def classify(score,normal_min,golden_min,prior):
    """Apply the declared standard rule; inclusive minimums must be observed."""
    if score<normal_min:
        return "dark"
    if score<golden_min:
        return "normal"
    return "heroic" if prior=="dark" else "golden"


def moment_audit(row,start_turn,end_turn,start_score,end_score):
    """Credit only explicit bounded event readbacks; never synthesize a moment."""
    entries=row.get("moments",[])
    require(isinstance(entries,list) and len(entries)<=256,"moments must be a bounded list")
    result=[]
    ids=set()
    consumed=0
    previous_score=start_score
    previous_turn=start_turn
    for entry in entries:
        identity=text(entry["instance_id"],"moment instance_id")
        moment=text(entry["moment_id"],"moment catalog id")
        require(identity not in ids,"duplicate moment instance")
        ids.add(identity)
        require(entry.get("status")=="confirmed",f"unconfirmed era moment: {moment}")
        require(entry.get("player")==row["player"] and entry.get("map_id")==row["map_id"]
                and entry.get("era")==row["from_era"] and entry.get("hd_condition")==row["hd_condition"],
                "moment occurred in a different player, map, era or HD scope")
        turn=integer(entry["turn"],"moment turn")
        before=integer(entry["score_before"],"moment score_before")
        after=integer(entry["score_after"],"moment score_after")
        points=integer(entry["confirmed_points"],"moment confirmed_points",1)
        require(start_turn<=turn<=end_turn and turn>=previous_turn,
                "moment occurs outside the era window or is out of order")
        require((previous_score<=before<after<=end_score) and after-before==points,
                "moment score readbacks overlap, disagree or exceed observed window")
        if entry.get("kind")=="wonder":
            text(entry["completed_wonder_id"],"confirmed completed wonder id")
        result.append(dict(instance_id=identity,moment_id=moment,turn=turn,points=points,
                           evidence_id=text(entry["evidence_id"],"moment native event evidence"),
                           score_before=before,score_after=after))
        consumed+=points
        previous_score=after
        previous_turn=turn
    require(consumed<=end_score-start_score,"moment credits exceed observed era score change")
    return dict(confirmed_points=consumed,unattributed_points=end_score-start_score-consumed,
                confirmed_moments=result)


def dedication_context(row,age):
    offer=row.get("dedication_offer")
    if offer is None:
        return dict(era=row["to_era"],age=age,eligible_ids=None,choice_count=None,
                    status="offer_not_observed")
    require(offer.get("era")==row["to_era"] and offer.get("age")==age
            and offer.get("player")==row["player"] and offer.get("map_id")==row["map_id"],
            "dedication eligibility evidence is from a different scope")
    ids=offer["eligible_ids"]
    require(isinstance(ids,list) and len(ids)<=64,"invalid dedication IDs")
    ids=[text(v,"dedication id") for v in ids]
    count=integer(offer["choice_count"],"observed choice count")
    require(len(set(ids))==len(ids) and count<=len(ids),"invalid duplicate or over-counted dedication offer")
    return dict(era=row["to_era"],age=age,eligible_ids=ids,choice_count=count,
                status="observed_offer",evidence_id=text(offer["evidence_id"],"dedication offer capture"))


def evaluate(row):
    require(row.get("schema")==SCHEMA,"expected complete era transition evidence")
    source=row["source"]
    require(source in ("synthetic","captured"),"source must be synthetic or captured")
    for k in SCOPED:
        if k!="player":
            text(row[k],k)
    integer(row["player"],"player")
    require(row["from_era"]!=row["to_era"],"transition must use two different world eras")
    hd=row["hd_condition"]
    require(hd in ("disabled","enabled","unknown"),"HD condition must be explicit")
    phase=row["phase"]
    require(phase in ("preview","finalized"),"phase must be preview or finalized")
    prior=row["prior_age"]
    observed=row.get("observed_next_age")
    require(prior in AGES,"prior age must be observed separately")
    require(source!="captured" or text(row["prior_age_evidence"],"prior age capture"),
            "captured prior age needs evidence")
    require(observed is None or observed in AGES,"invalid observed next age")
    require(not (phase=="preview" and observed is not None),"a preview cannot carry a finalized age")
    require(phase!="finalized" or observed is None or source!="captured" or
            text(row["next_age_evidence"],"final age capture"),"captured final age needs evidence")
    start_turn=integer(row["start_turn"],"era start turn")
    end_turn=integer(row["end_turn"],"era end/current turn")
    require(end_turn>start_turn or (phase=="preview" and end_turn==start_turn),
            "era window must be ordered; finalized boundary must be later")
    start_score=integer(row["start_score"],"era start score")
    end_score=integer(row["end_score"],"era end/current score")
    require(end_score>=start_score,"era scores must use the same cumulative counter without reset")
    require(source!="captured" or (text(row["start_evidence"],"start score capture")
            and text(row["end_evidence"],"end/current score capture")),"missing score readback evidence")
    observations=row["thresholds"]
    require(all(observations.get(k)==row[k] for k in SCOPED),
            "threshold captures must match player/map/rules/era and HD condition")
    threshold_capture=text(observations["evidence_id"],"threshold capture")
    require(observations.get("boundaries")=="inclusive_minimum",
            "threshold interpretation must be observed inclusive minima, not an assumed DB formula")
    basis=observations.get("basis")
    require(basis in ("cumulative","earned_in_era"),"threshold score basis must be explicit")
    normal=integer(observations["normal_min"],"normal age inclusive minimum")
    golden=integer(observations["golden_min"],"golden age inclusive minimum",1)
    require(normal<golden,"normal/golden thresholds out of order")
    contract=row.get("age_resolution_contract",{})
    contract_ok=(contract.get("rule")==ERA_RULE and contract.get("hd_condition")==hd and
                 contract.get("ruleset")==row["ruleset"] and contract.get("game_speed")==row["game_speed"] and
                 isinstance(contract.get("evidence_id"),str) and bool(contract["evidence_id"].strip()))
    legal_rules=contract_ok and hd!="unknown"
    used=end_score if basis=="cumulative" else end_score-start_score
    projection=classify(used,normal,golden,prior) if legal_rules else None
    if not legal_rules:
        status="unsupported_age_resolution_contract"
    elif phase=="preview":
        status="preview_only"
    elif observed is None:
        status="final_age_not_observed"
    elif projection!=observed:
        status="observed_age_conflict"
    else:
        status="matches_observed_age"
    require(phase!="preview" or row.get("dedication_offer") is None,
            "preview cannot claim a native dedication offer")
    dedication=(dedication_context(row,observed) if status=="matches_observed_age" else None)
    return dict(schema="civ6-era-transition-report-v1",simulation_only=True,
                training_labels=False,native_engine_executed=False,input_source=source,
                phase=phase,window={k:row[k] for k in SCOPED},start_turn=start_turn,end_turn=end_turn,
                prior_age=prior,observed_next_age=observed,derived_age=projection,status=status,
                thresholds=dict(basis=basis,normal_min=normal,golden_min=golden,evidence_id=threshold_capture),
                score=dict(start=start_score,end=end_score,earned=end_score-start_score,used_for_threshold=used),
                moments=moment_audit(row,start_turn,end_turn,start_score,end_score),
                dedication_eligibility_context=dedication,
                limitations=[
                    "Uses scoped observed inclusive thresholds, not inferred DB formulas or a fixed threshold",
                    "No preview auto-commit and no inference for unknown HD mode, unobserved ages or choices",
                    "Era-moment credits reconcile observed score; never add points to an already observed score",
                    "No dedication effect, religious pressure, faith purchase, governor or unit effect applies here",
                ])


def audit_jp(paths):
    results=[]
    all_thresholds=Counter()
    for path in paths:
        golden=Counter()
        limits=Counter()
        n=0
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            r=json.loads(line)
            if r.get("stage")!="era" or r.get("civilization")!="CIVILIZATION_JAPAN":
                continue
            n+=1
            if str(r.get("golden","")).lower() in ("true","false"):
                golden[str(r["golden"]).lower()]+=1
            limit=r.get("golden_threshold")
            if limit is not None:
                try:
                    limits[int(limit)]+=1
                except (ValueError,TypeError):
                    pass
        all_thresholds.update(limits)
        results.append(dict(log=path.name,jp_profile_rows=n,golden_or_heroic_flag=dict(golden),
                            observed_golden_thresholds=sorted(limits)))
    return dict(schema="civ6-era-native-archive-audit-v1",source="archived_native_logs",
                inputs=results,jp_profile_rows=sum(row["jp_profile_rows"] for row in results),
                observed_golden_thresholds=sorted(all_thresholds),age_resolution_available=False,
                missing=["normal-age inclusive minimum","separate Heroic/Dark/Normal age observations",
                         "scope-matched paired start/end era boundary and prior age",
                         "known HD condition and observed score basis"],
                limitations=["Historical flag combines Golden and Heroic; profile rows repeat checkpoints.",
                             "No synthetic age results or missing thresholds generated from the archive."])


def demo():
    scope=dict(game_speed="GAMESPEED_ONLINE",ruleset="RULESET_EXPANSION_2",map_id="synthetic-era",
               player=0,from_era="ERA_CLASSICAL",to_era="ERA_MEDIEVAL",hd_condition="disabled")
    return dict(schema=SCHEMA,source="synthetic",phase="finalized",**scope,
                start_turn=20,end_turn=43,start_score=10,end_score=32,prior_age="dark",
                observed_next_age="heroic",age_resolution_contract=dict(rule=ERA_RULE,
                    hd_condition=scope["hd_condition"],ruleset=scope["ruleset"],game_speed=scope["game_speed"],
                    evidence_id="synthetic-age-contract"),
                thresholds=dict(**scope,basis="cumulative",boundaries="inclusive_minimum",
                    normal_min=24,golden_min=32,evidence_id="synthetic-threshold"),
                moments=[dict(instance_id="m1",moment_id="DEMO_WONDER_MOMENT",kind="wonder",
                    completed_wonder_id="DEMO_WONDER",confirmed_points=3,score_before=14,score_after=17,
                    player=0,map_id=scope["map_id"],era=scope["from_era"],hd_condition=scope["hd_condition"],
                    turn=30,status="confirmed",evidence_id="synthetic-wonder-score-readback")],
                dedication_offer=dict(era=scope["to_era"],age="heroic",player=0,map_id=scope["map_id"],
                    eligible_ids=["DEMO_DEDICATION_1","DEMO_DEDICATION_2","DEMO_DEDICATION_3"],
                    choice_count=3,evidence_id="synthetic-offer"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",nargs="?",type=Path)
    p.add_argument("--demo",action="store_true")
    p.add_argument("--inspect-jp",type=Path,nargs="+")
    args=p.parse_args()
    if sum([bool(args.input),args.demo,bool(args.inspect_jp)])!=1:
        p.error("choose exactly one input, --demo, or --inspect-jp")
    try:
        if args.inspect_jp:
            result=audit_jp(args.inspect_jp)
        else:
            row=demo() if args.demo else json.loads(args.input.read_text(encoding="utf-8-sig"))
            result=evaluate(row)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        print(f"Unsupported era evidence: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
