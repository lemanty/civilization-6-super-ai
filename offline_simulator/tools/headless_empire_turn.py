"""First integrated offline turn: map yields, balances, research and civic queues.

This intentionally does not pretend the native engine's action or modifier
semantics are implemented. A future calibrated environment can replace the
approximate yield adapter without changing the research and observation shape.
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

import headless_research as research
from headless_yields import evaluate_plot
from headless_native_effects import compile_librarian


def research_rules(catalog, effective_costs):
    source = catalog["tables"]
    return research.load_rules({
        "game_speed": "GAMESPEED_ONLINE", "ruleset": "RULESET_EXPANSION_2",
        "idle_policy": "bank", "switch_policy": "retain_progress",
        **{name: source[name] for name in ("Technologies", "TechnologyPrereqs", "Civics", "CivicPrereqs")},
    }, effective_costs)


def simulate(catalog, spec):
    if spec.get("approximation_opt_in") is not True or spec.get("input_source") != "synthetic":
        raise ValueError("only explicitly synthetic, approximate trials are accepted until native parity is validated")
    rules = research_rules(catalog, spec["effective_costs"])
    state = research.load_state(spec["research_state"], rules)
    gold = research.point(spec["balances"]["gold"], "gold")
    faith = research.point(spec["balances"]["faith"], "faith")
    if not 1 <= len(spec["turns"]) <= 60:
        raise ValueError("specify 1..60 explicit turns")
    observations = []
    librarian = compile_librarian(catalog) if any("librarian" in t for t in spec["turns"]) else None
    for tick in spec["turns"]:
        # City-center/other yields are explicit hypotheses, not guessed game state.
        gross = research.supplied_yields(tick["base_yields"])
        reasons = []
        for plot in tick["worked_plots"]:
            evaluated = evaluate_plot(catalog, plot["terrain_state"],
                                      context=plot.get("context"), observed_effects=plot.get("effects", ()))
            if evaluated["yields"] is None:
                raise ValueError("invalid tile basis; cannot produce an observation")
            vals = research.supplied_yields({k.removeprefix("YIELD_").lower(): v
                                              for k, v in evaluated["yields"].items()})
            gross = tuple(a+b for a, b in zip(gross, vals, strict=True))
            reasons.extend(evaluated["unresolved"])
        effect_summary = None
        if "librarian" in tick:
            context = tick["librarian"]
            if context.get("only_active_percentage_effect") is not True:
                raise ValueError("cannot apply a standalone percentage effect on an unverified modifier stack")
            source = {f"YIELD_{key.upper()}": Fraction(value, research.SCALE)
                      for key, value in zip(research.YIELDS, gross, strict=True)}
            evaluation = librarian.evaluate(context["city_id"], source, context)
            if evaluation["status"] != "isolated_rule_applied":
                raise ValueError("Librarian effect unresolved: " + evaluation["reason"])
            effects = {key: value*research.SCALE for key, value in evaluation["deltas"].items()}
            if any(v.denominator != 1 for v in effects.values()):
                raise ValueError("percentage effect requires unsupported research precision")
            gross = tuple(value+int(effects.get(f"YIELD_{key.upper()}", 0))
                          for key, value in zip(research.YIELDS, gross, strict=True))
            effect_summary = {key: research.shown(int(value)) for key, value in effects.items()}
        selections = []
        for track, node in tick.get("select", {}).items():
            state, evt = research.choose(rules, state, track, node)
            selections.append(evt)
        yields = research.as_yields(gross)
        state, event = research.advance(rules, state, yields,
                                       unsupported_effects=tick.get("unsupported_research_effects", ()))
        if event["status"] != "advanced":
            observations.append({"status": "blocked", "event": event, "selections": selections})
            break
        gold += gross[research.YIELDS.index("gold")]
        faith += gross[research.YIELDS.index("faith")]
        observations.append({"status": "advanced", "turn": state.turn, "yields": yields,
                             "treasury": research.shown(gold), "faith_stock": research.shown(faith),
                             "research": research.state_snapshot(state), "unresolved_effects": reasons,
                             "isolated_librarian_delta": effect_summary,
                             "selections": selections, "research_result": event})
    return {"schema": "civ6-headless-empire-turn-report-v1", "simulation_only": True,
            "training_labels": False, "native_evidence_validated": False,
            "rules_origin": catalog["provenance"], "input_source": "synthetic",
            "observations": observations,
            "unsupported": ["civilization AI", "combat", "diplomacy", "era transitions and governor assignment",
                            "eurekas, inspirations and automatic conditional modifiers",
                            "net income, full city growth, second-city economy and victory"]}


def demo_spec():
    effects = lambda pairs: {k: {"cost": v, "source": "synthetic", "modifier_context": "explicit-demo"}
                             for k, v in pairs}
    plot = {"terrain_state": {"terrain": "TERRAIN_GRASS", "feature": None,
                              "resource": None, "improvement": None}}
    base = {"food": 2, "production": 3, "gold": 2, "science": 7, "culture": 6, "faith": 1}
    turns = [{"base_yields": base, "worked_plots": [plot]} for _ in range(4)]
    turns[0]["select"] = {"technology": "TECH_POTTERY", "civic": "CIVIC_CODE_OF_LAWS"}
    return {"approximation_opt_in": True, "input_source": "synthetic",
            "effective_costs": {"technology": effects([("TECH_POTTERY", 13)]),
                                "civic": effects([("CIVIC_CODE_OF_LAWS", 10)])},
            "research_state": {"turn": 1}, "balances": {"gold": 25, "faith": 0}, "turns": turns}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog", type=Path, required=True)
    p.add_argument("--input", type=Path)
    p.add_argument("--pingala-example", action="store_true", help="activate the isolated audited effect in the synthetic demo")
    args = p.parse_args()
    if args.input and args.pingala_example:
        p.error("--pingala-example can only be used without --input")
    try:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8-sig"))
        case = demo_spec() if not args.input else json.loads(args.input.read_text(encoding="utf-8-sig"))
        if args.pingala_example:
            for tick in case["turns"]:
                tick["librarian"] = dict(city_id="demo-city", assigned_city_id="demo-city",
                                         governor_type="GOVERNOR_THE_EDUCATOR", established=True,
                                         active_promotions=["GOVERNOR_PROMOTION_EDUCATOR_LIBRARIAN"],
                                         base_yields_pre_percentage=True, only_active_percentage_effect=True)
        result = simulate(catalog, case)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Cannot run approximation: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
