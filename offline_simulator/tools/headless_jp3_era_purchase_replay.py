"""Bounded comparison of one observed JP3 boundary and one city transaction.

The direct native command is deliberately distinguished from the player UI.
Its success must never be converted into a legal policy action.
"""

from fractions import Fraction

from headless_era_transition import classify


def listed_for_faith(*, default_yield, city_enabled, display_gate):
    """ProductionPanel first gates currency, then applies the command display check."""
    if not isinstance(default_yield, str) or type(city_enabled) is not bool or type(display_gate) is not bool:
        raise ValueError("require explicit default yield and two UI gate observations")
    return (default_yield == "YIELD_FAITH" or city_enabled) and display_gate


def replay(doc):
    scope = (doc["map"], doc["ruleset"], doc["speed"], doc["seeds"], doc["city"])
    if scope != ("JP3", "RULESET_EXPANSION_2", "GAMESPEED_ONLINE",
                 [1237172902, 1237172901], 65536) or doc["dramatic_ages"] is not False:
        raise ValueError("does not match the native calibration branch")
    old, new = doc["last_ancient"], doc["first_classical"]
    if (old["turn"], old["era"], old["countdown"], new["turn"], new["era"]) != (27, 0, 0, 28, 1):
        raise ValueError("expected the last Ancient and first Classical turns")
    if new["score"] != old["score"] or len(new["choices"]) < new["choice_count"]:
        raise ValueError("score or dedication snapshot changed")
    predicted_age = classify(old["score"], old["normal_min"], old["golden_min"], "normal")
    a, b = doc["before_purchase"], doc["after_purchase"]
    if any((row["turn"], row["era"], row["age"], row["dedication"]) !=
           (new["turn"], new["era"], new["age"], "COMMEMORATION_INFRASTRUCTURE")
           for row in (a, b)):
        raise ValueError("transaction is not in the observed dedication context")
    price = a["builder_quote"]
    faith = Fraction(a["faith"])
    if type(price) is not int or price <= 0 or faith < price or (
        a["can_purchase"] is not True or a["can_afford"] is not True
    ):
        raise ValueError("purchase lacks a positive quote, affordability or the native action gate")
    spawn = (not a["builders"] and len(b["builders"]) == 1 and
             (b["builders"][0]["x"], b["builders"][0]["y"], b["builders"][0]["charges"]) == (11, 16, 3))
    remaining = faith - price
    gate = doc["post_purchase_ui_gate_readback"]
    if (gate["turn"], gate["era"], gate["age"]) != (new["turn"], new["era"], new["age"]):
        raise ValueError("purchase menu observation is from a different context")
    listed = {name: listed_for_faith(default_yield=gate[name]["default_yield"],
                                    city_enabled=gate[name]["city_faith_enabled"],
                                    display_gate=True)
              for name in ("builder", "settler", "missionary")}
    return dict(age=predicted_age, faith_remaining=remaining, new_builder=bool(spawn),
                matched=(predicted_age == new["age"] and remaining == Fraction(b["faith"])
                         and Fraction(a["gold"]) == Fraction(b["gold"])
                         and a["population"] == b["population"] and spawn),
                passes_faith_menu_currency_gate=listed,
                training_labels=False)
