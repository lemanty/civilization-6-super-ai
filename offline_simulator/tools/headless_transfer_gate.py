"""Fail-closed offline/native trace comparator. Never deploys or executes a policy."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

from headless_six_map_screen import ARCHIVE, OLD_MAPS

SCHEMA="civ6-transfer-trace-v1"
HELD_OUT={"RL60_FR3_4796172C","RL60_JP3_0E34D62C"}
PHASES={
    "growth": {"population","stored_food","food_threshold"},
    "settler_production": {"city_production","production_cost","production_progress","population"},
    "production_overflow": {"production_progress","production_overflow"},
    "unit_move": {"unit_hex","movement_remaining"},
    "settlement": {"chosen_plot","owned_city_count","owned_land"},
    "city_yields": {"net_food","production","science","culture","net_gold","faith"},
    "purchase": {"purchase_price","gold_balance","asset_count"},
    "research": {"tech_completed","civic_completed","science_progress","culture_progress"},
    "era_faith": {"world_era","era_score","age","dedication","prophet_points","faith"},
}
START_FIELDS=("slot","map_seed","save_sha256","start_state_sha256","profile_sha256",
              "observation_schema_sha256","action_schema_sha256")
FLOATS={"stored_food","food_threshold","city_production","production_cost","production_progress",
        "production_overflow","movement_remaining","net_food","production","science","culture",
        "net_gold","faith","purchase_price","gold_balance","science_progress","culture_progress","prophet_points"}
TOLERANCE=Fraction(1,256)


def sha(value):
    return isinstance(value,str) and re.fullmatch(r"[0-9A-Fa-f]{64}",value) is not None


def compare(native,offline,known_saves):
    for trace,expected in ((native,"native_game"),(offline,"offline_replay")):
        if trace.get("schema")!=SCHEMA or trace.get("source")!=expected:
            raise ValueError("unverified trace schema or source")
        slot=trace.get("slot")
        if slot not in OLD_MAPS or trace.get("map_seed")!=OLD_MAPS[slot]:
            raise ValueError("not an original map and seed")
        if not all(sha(trace.get(k)) for k in START_FIELDS[2:]):
            raise ValueError("missing or invalid trace fingerprint")
        if known_saves.get(slot,"").lower()!=trace["save_sha256"].lower():
            raise ValueError("original save fingerprint mismatch")
        if not isinstance(trace.get("steps"),list) or not trace["steps"]:
            raise ValueError("missing actionable trace")
    if any(native.get(k)!=offline.get(k) for k in START_FIELDS):
        raise ValueError("start state, visible policy interface or game profile does not match")
    if len(native["steps"])!=len(offline["steps"]):
        raise ValueError("action count differs")
    phases=set()
    previous=-1
    for i,(a,b) in enumerate(zip(native["steps"],offline["steps"],strict=True)):
        phase=a.get("phase")
        event=[]
        for k in ("turn","phase","action","accepted","legal_actions"):
            if k not in a or k not in b or a[k]!=b[k]:
                event.append(k)
        if (phase not in PHASES or type(a.get("turn")) is not int or a["turn"]<previous or
            not isinstance(a.get("action"),str) or not a["action"] or type(a.get("accepted")) is not bool or
            not isinstance(a.get("legal_actions"),list) or not all(isinstance(x,str) for x in a["legal_actions"]) or
            (a["action"] in a["legal_actions"]) != a["accepted"]):
            event.append("invalid_transition")
        va,vb=a.get("after"),b.get("after")
        required=PHASES.get(phase,set())
        if not isinstance(va,dict) or not isinstance(vb,dict) or va.keys()!=required or vb.keys()!=required:
            event.append("missing_or_extra_observables")
        else:
            for key in sorted(required):
                x,y=va[key],vb[key]
                if key in FLOATS:
                    try:
                        ok=(type(x) in (int,float) and type(y) in (int,float) and
                            abs(Fraction(str(x))-Fraction(str(y)))<=TOLERANCE)
                    except ValueError:
                        ok=False
                else:
                    ok=x is not None and type(x)==type(y) and x==y
                if not ok:
                    event.append(key)
        if event:
            return dict(slot=native["slot"],status="mismatch",step=i,turn=a.get("turn"),
                        affected_fields=event,phases_passed=sorted(phases))
        previous=a["turn"]
        if a["accepted"]:
            phases.add(phase)
    required_phases=set(PHASES)
    if native["slot"][5:7]=="FR":
        required_phases.remove("era_faith")
    missing=sorted(required_phases-phases)
    return dict(slot=native["slot"],status="partial" if missing else "matched",
                steps=len(native["steps"]),phases_passed=sorted(phases),missing_phases=missing)


def report(pairs, known_saves):
    results=[compare(a,b,known_saves) for a,b in pairs]
    matched={row["slot"] for row in results if row["status"]=="matched"}
    coverage=HELD_OUT-matched
    candidate=bool(results) and not coverage and all(r["status"]=="matched" for r in results)
    return dict(trace_gate_passed=candidate,production_allowed=False,
                status="eligible_for_native_shadow_test" if candidate else "blocked",
                compared_pairs=len(results),missing_holdout_maps=sorted(coverage),results=results,
                required_followup="Read-only native shadow policy, then scoped original single-player canary")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pair",nargs=2,type=Path,action="append",default=[])
    p.add_argument("--manifest",type=Path,default=ARCHIVE/"maps.json")
    args=p.parse_args()
    try:
        read=lambda path:json.loads(path.read_text(encoding="utf-8-sig"))
        known={r["slot"]:r["sha"] for r in read(args.manifest)}
        result=report([(read(a),read(b)) for a,b in args.pair],known)
    except (OSError,KeyError,TypeError,ValueError) as exc:
        p.exit(2,f"Native transfer evidence rejected: {exc}\n")
    print(json.dumps(result,indent=2))
    return 0 if result["trace_gate_passed"] else 1


if __name__=="__main__":
    sys.exit(main())
