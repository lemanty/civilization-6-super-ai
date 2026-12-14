"""Offline yield ledger for one explicitly measured legal Trader route.

Do not manufacture eligible paths, movement, duration, or rate data.
"""
from dataclasses import dataclass
from fractions import Fraction

YIELDS = ("food", "production", "gold", "science", "culture", "faith")


@dataclass(frozen=True)
class Route:
    trader_id: int
    build_city: int
    origin_city: int
    destination_city: int
    destination_owner: int
    decision_turn: int
    first_credit_turn: int
    last_credit_turn: int
    capacity_before: int
    active_before: int
    legal_verified: bool
    rate: tuple[Fraction, ...]
    transfer_verified: bool = False

    def __post_init__(self):
        if (self.legal_verified is not True or not 0 <= self.active_before < self.capacity_before
                or not 0 <= self.decision_turn <= self.first_credit_turn <= self.last_credit_turn
                or self.origin_city == self.destination_city and self.destination_owner == 0
                or self.origin_city != self.build_city and self.transfer_verified is not True
                or len(self.rate) != len(YIELDS)
                or any(type(x) not in (int, Fraction) or x < 0 for x in self.rate)):
            raise ValueError("unverified legal route, transfer, timing, capacity, or rate")


def credits(turn, routes):
    by_city = {}
    seen = set()
    for r in routes:
        if not r.first_credit_turn <= turn <= r.last_credit_turn:
            continue
        if r.trader_id in seen:
            raise ValueError("duplicate trader credit")
        seen.add(r.trader_id)
        current = by_city.setdefault(r.origin_city, dict.fromkeys(YIELDS, Fraction(0)))
        for y, n in zip(YIELDS, r.rate, strict=True):
            current[y] += n
    return by_city
