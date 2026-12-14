"""Rank pre-action harvest captures by their ability to separate hypotheses.

There is deliberately no simulator quote API. Counts and effective base are
explicit test inputs, not inferred from turn number or game speed.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations


@dataclass(frozen=True)
class HarvestFrame:
    key: str
    tech_done: frozenset[str]
    civic_done: frozenset[str]
    tech_tree: frozenset[str]
    civic_tree: frozenset[str]
    effective_base: int
    # Caller attests the original tooltip action is offered and the case has
    # no relevant modifiers. False/unknown frames may not enter the comparison.
    can_harvest: bool | None
    unmodified: bool | None


def hypotheses(frame):
    if not isinstance(frame, HarvestFrame) or not frame.key:
        raise ValueError("explicit pre-action capture identity required")
    if frame.can_harvest is not True or frame.unmodified is not True:
        raise ValueError("require confirmed legal and unmodified harvest")
    for done, tree, prefix in (
        (frame.tech_done, frame.tech_tree, "TECH_"),
        (frame.civic_done, frame.civic_tree, "CIVIC_"),
    ):
        if (not isinstance(done, frozenset) or not isinstance(tree, frozenset)
                or not tree or not done <= tree
                or any(not isinstance(k, str) or not k.startswith(prefix) for k in tree)):
            raise ValueError("require completed IDs and the full counted tree")
    base = frame.effective_base
    if type(base) is not int or base < 1:
        raise ValueError("require a positive whole-unit assumed effective base")
    tech = Fraction(len(frame.tech_done), len(frame.tech_tree))
    civic = Fraction(len(frame.civic_done), len(frame.civic_tree))
    hi,lo = max(tech,civic),min(tech,civic)
    return {
        "leader": "tech" if tech > civic else "civic" if civic > tech else "tie",
        "candidates": {
            "whole_percent_max": base * (100 + 9 * int(hi * 100)) // 100,
            "final_only_max": int(base * (1 + 9 * hi)),
            "final_only_min": int(base * (1 + 9 * lo)),
            "final_only_sum": int(base * (1 + 9 * (hi + lo))),
        },
    }


def rank_frames(frames):
    """Most separated first; equal-prediction frames cannot break a tie."""
    seen = set()
    ranked = []
    for f in frames:
        score = hypotheses(f)
        if f.key in seen:
            raise ValueError("duplicate capture identity")
        seen.add(f.key)
        values = tuple(score["candidates"].values())
        separated = sum(a != b for a, b in combinations(values, 2))
        ranked.append({"key": f.key, **score, "separated_pairs": separated})
    return sorted(ranked, key=lambda row: (-row["separated_pairs"], row["key"]))


def check_tooltip(frame, native_tooltip):
    """Check an observed tooltip; do not infer real ledger or formula parity."""
    if type(native_tooltip) is not int or native_tooltip < 1:
        raise ValueError("explicit positive native tooltip required")
    result = hypotheses(frame)
    matches = tuple(k for k, v in result["candidates"].items() if v == native_tooltip)
    return {**result, "matches": matches,
            "status": ("none_match" if not matches else "ambiguous" if len(matches) > 1
                       else "one_candidate_in_this_frame"), "settlement_verified": False}
