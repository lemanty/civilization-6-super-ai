"""Diagnostic arithmetic only: never supplies a production carry to gameplay."""
from fractions import Fraction


def candidates(raw, remaining):
    if type(raw) is not int or type(remaining) is not int or not 0 < remaining < raw:
        raise ValueError("require an exact whole-unit raw chop larger than remaining cost")
    boosted_remainder = Fraction(3, 2) * raw - remaining
    out = {"boost_leaks": boosted_remainder,
           "full_bonus_removed": Fraction(raw - remaining),
           "remaining_normalized": boosted_remainder / Fraction(3, 2)}
    if any(value.denominator != 1 for value in out.values()) or len(set(out.values())) != 3:
        raise ValueError("choose an input that separates models without rounding")
    return {model: value.numerator for model, value in out.items()}


def compare(raw, remaining, *, boosted_credit, unmodified_credit,
            next_item_unboosted, before_regular_yield, one_completion,
            only_colonization, boosted_end_turn, control_end_turn):
    """Classify supplied same-phase readbacks, never infer game provenance."""
    # The April 2019 2K notes explicitly discard overflow on forced
    # Shift+Enter. Such captures cannot test ordinary harvest settlement.
    if boosted_end_turn != "normal" or control_end_turn != "normal":
        raise ValueError("both arms must record normal End Turn, not forced or unknown")
    if not all(v is True for v in (next_item_unboosted, before_regular_yield,
                                   one_completion, only_colonization)):
        raise ValueError("mixed or ambiguous queue phases/modifiers")
    if any(type(credit) is not int or credit < 0
           for credit in (boosted_credit, unmodified_credit)):
        raise ValueError("compare exact nonnegative progress differences")
    out = candidates(raw, remaining)
    if unmodified_credit != raw - remaining:
        return {"status":"control_mismatch", "matching_candidate":None, "candidates":out}
    winner = next((model for model, expected in out.items() if expected == boosted_credit), None)
    return {"status":"distinguishes" if winner is not None else "none_match",
            "matching_candidate":winner, "candidates":out}
