"""Plain offline faith/Prophet ledger with explicit measured rates and bonuses."""

from dataclasses import dataclass
from fractions import Fraction


def exact(value):
    if type(value) not in (int, Fraction) or value < 0:
        raise ValueError("use nonnegative integer or exact fractional amounts")
    return Fraction(value)


@dataclass(frozen=True)
class ReligionStock:
    faith: Fraction
    prophet: Fraction

    def __post_init__(self):
        object.__setattr__(self, "faith", exact(self.faith))
        object.__setattr__(self, "prophet", exact(self.prophet))


def settle_tick(stock, *, applied_faith, recurring_prophet, can_earn_prophet,
                completed_prayer_award=None):
    """Route known point awards once; the caller supplies eligibility at credit time.

    Do not use the combined UI rate, infer eligibility from point stock,
    choose the native eligibility sampling phase, or infer project amounts.
    Applied faith excludes any point-to-faith conversion performed here.
    """
    if type(can_earn_prophet) is not bool:
        raise ValueError("require explicit Prophet earning eligibility")
    generated = exact(recurring_prophet)
    if completed_prayer_award is not None:
        generated += exact(completed_prayer_award)
    faith = stock.faith + exact(applied_faith)
    if can_earn_prophet:
        return ReligionStock(faith, stock.prophet + generated)
    # Gathering Storm: newly generated points for an unavailable class
    # are converted 1:1; the previous balance is not credited again.
    return ReligionStock(faith + generated, stock.prophet)


def observed_offer_reachable(stock, *, cost, native_can_recruit):
    """A points check alone cannot establish availability in the original."""
    price = exact(cost)
    if price == 0 or type(native_can_recruit) is not bool:
        raise ValueError("require a positive offer and explicit native eligibility")
    return native_can_recruit and stock.prophet >= price


def charge_observed_recruitment(stock, *, cost, native_can_recruit, unit_spawn_confirmed):
    """Points are charged only for an eligible transaction with observed spawn."""
    if type(unit_spawn_confirmed) is not bool or not unit_spawn_confirmed or not observed_offer_reachable(
        stock, cost=cost, native_can_recruit=native_can_recruit
    ):
        raise ValueError("recruitment not confirmed")
    return ReligionStock(stock.faith, stock.prophet - exact(cost))
