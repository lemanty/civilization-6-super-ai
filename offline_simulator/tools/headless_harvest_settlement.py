"""Apply a trusted, same-turn harvest receipt to city accounting only.

Receipt production belongs to the world/rules layer (including legal builder
position, resource eligibility and progression modifiers). This module does
not open a harvest action for an agent and does not infer its price.
"""
from dataclasses import dataclass, replace
from fractions import Fraction

from headless_opening import State, Yield


@dataclass(frozen=True)
class HarvestReceipt:
    expected: State
    plot_id: str
    food: Fraction
    production: Fraction
    post_plot_yields: Yield


def fixed_exact(value):
    if type(value) not in (Fraction, int) or value < 0:
        raise ValueError("harvest credits must be nonnegative exact amounts")
    amount = Fraction(value) * 1000
    if amount.denominator != 1:
        raise ValueError("credit not representable by the offline ledger")
    return amount.numerator


def settle_harvest(state, receipt):
    """Atomic accounting for a verified direct credit without growth/overflow.

    A receipt binds the full pre-action state, so it cannot be reused after
    consumption or applied to another turn, city, queue or plot state.
    """
    if type(receipt) is not HarvestReceipt or state != receipt.expected:
        raise ValueError("harvest receipt does not match current city state")
    after_plot = harvest_plot_update(state, receipt.plot_id, receipt.post_plot_yields)
    food, production = map(fixed_exact, (receipt.food, receipt.production))
    if not (food or production):
        raise ValueError("expected a positive food or production credit")
    need = dict(state.growth_thresholds).get(state.population)
    if food and (need is None or state.food + food >= need):
        raise ValueError("harvest crossing growth threshold is not calibrated")
    if production and (state.project is None or state.completed_turn is not None
                       or state.production + production >= state.project_cost):
        raise ValueError("harvest completing or lacking a production queue is not calibrated")
    return replace(after_plot, food=state.food+food, production=state.production+production)


def harvest_plot_update(state, plot_id, y):
    """Pure tile and charge update; caller separately validates the credit."""
    tile = next((t for t in state.tiles if t.id == plot_id), None)
    if (tile is None or not (tile.owned and tile.visible and tile.safe) or tile.improved
            or state.builder_charges < 1):
        raise ValueError("harvest requires a visible owned plot and a builder charge")
    if type(y) is not Yield or any(type(n) is not int or n < 0 for n in (y.food, y.production, y.gold)):
        raise ValueError("explicit post-harvest tile yields required")
    return replace(state, builder_charges=state.builder_charges-1,
                   tiles=tuple(replace(t,yields=y,improvement=None) if t.id==tile.id else t
                               for t in state.tiles))
