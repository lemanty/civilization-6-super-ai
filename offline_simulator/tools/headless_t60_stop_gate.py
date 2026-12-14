"""Fail-closed 60-point adjudicator. No training mutation or automatic shutdown."""
from fractions import Fraction

from headless_score_v2 import RATES, REFERENCE, INCOME_CAP, OTHER, VERSION, evaluate
from headless_six_map_screen import OLD_MAPS
from headless_transfer_gate import HELD_OUT, TOLERANCE, sha

FIELDS=RATES.keys() | OTHER.keys()
PROFILE=("RULESET_EXPANSION_2","GAMESPEED_ONLINE","single_player")
START=("slot","map_seed","save_sha256","original_capital_plot","start_state_sha256",
       "profile_sha256","observation_schema_sha256","action_schema_sha256")
SOURCE={"native_game":"native_empire_observation","offline_replay":"simulated_empire_observation"}


def points_exact(raw):
    # Reuse strict input validation, but compute a rational value for the stop decision
    # instead of allowing presentation rounding to reach the threshold.
    evaluate(raw)
    values={k:Fraction(str(v)) for k,v in raw.items()}
    weights={k:Fraction(str(v)) for k,v in RATES.items()}
    ref=sum(weights[k]*REFERENCE[k] for k in weights)
    basket=max(0,sum(weights[k]*values[k] for k in weights))
    result=INCOME_CAP*basket/(ref+basket)
    return result+sum(w*values[k] if k=="capital_held" else w*values[k]/(s+values[k])
                      for k,(w,s) in OTHER.items())


def validate_endpoint(row,kind,checkpoint,frozen_starts):
    slot=row.get("slot")
    expected=frozen_starts.get(slot,{})
    if slot not in OLD_MAPS or (row.get("map_seed")!=OLD_MAPS[slot]) or any(
            k not in row or k not in expected or row[k]!=expected[k] for k in START):
        raise ValueError("wrong original map identity or frozen start")
    if any(not sha(row[key]) for key in START if key.endswith("sha256")):
        raise ValueError("missing verified fingerprint")
    if type(row["original_capital_plot"]) is not int or row["original_capital_plot"]<0:
        raise ValueError("original capital is not anchored")
    if (row.get("source")!=kind or row.get("turn")!=60 or row.get("phase")!="settled_pre_action"
            or row.get("player")!=0 or row.get("scope")!="empire_all_owned_cities"
            or tuple(row.get("profile",()))!=PROFILE or row.get("score_version")!=VERSION
            or row.get("policy_sha256")!=checkpoint or not sha(row.get("trace_sha256"))):
        raise ValueError("wrong T60 snapshot provenance or policy")
    raw=row.get("raw")
    origins=row.get("metric_sources")
    if not isinstance(raw,dict) or raw.keys()!=FIELDS:
        raise ValueError("exact V2.1 metric identities required; no legacy or missing fields")
    if not isinstance(origins,dict) or origins.keys()!=FIELDS or any(v!=SOURCE[kind] for v in origins.values()):
        raise ValueError("each rate or counter must be observed, never substituted or imputed")
    if raw["capital_held"] not in (0,1) or type(row.get("original_capital_owned")) is not bool or (
            row["original_capital_owned"]!=bool(raw["capital_held"])):
        raise ValueError("capital counter disagrees with original capital ownership")
    return points_exact(raw)


def assess(pairs,checkpoint,frozen_starts,matched_holdouts):
    """Call after independently validating action parity and frozen start evidence.

    matched_holdouts are slot IDs returned by the trusted trace-comparison stage,
    not declarations from an endpoint file. Caller must bind traces to checkpoint.
    """
    if not sha(checkpoint):
        raise ValueError("one frozen policy fingerprint required")
    if set(frozen_starts)!=set(OLD_MAPS) or not HELD_OUT<=set(matched_holdouts):
        raise ValueError("original map cohort or independently matched holdouts incomplete")
    scores={}
    for native,offline in pairs:
        a=validate_endpoint(native,"native_game",checkpoint,frozen_starts)
        b=validate_endpoint(offline,"offline_replay",checkpoint,frozen_starts)
        slot=native["slot"]
        if slot!=offline["slot"] or slot in scores:
            raise ValueError("duplicate or mispaired map")
        for field in FIELDS:
            difference=abs(Fraction(str(native["raw"][field]))-Fraction(str(offline["raw"][field])))
            if difference>(TOLERANCE if field in RATES else 0):
                raise ValueError("native/offline endpoint mismatch: "+field)
        scores[slot]=(a,b)
    if scores.keys()!=OLD_MAPS.keys():
        raise ValueError("all six original maps are required")
    native=sum(a for a,_ in scores.values())/len(scores)
    offline=sum(b for _,b in scores.values())/len(scores)
    return dict(stop_target_reached=min(native,offline)>=60,
                native_mean=float(native),offline_mean=float(offline),
                full_map_count=len(scores),scorer_version=VERSION,
                policy_sha256=checkpoint)
