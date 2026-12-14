"""Scoped, integer-milli faith accounting; not native timing verification."""
from collections.abc import Mapping


def _nonnegative_int(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")
    return value


def _city_values(values, label):
    if not isinstance(values, Mapping):
        raise ValueError(f"{label} must be a city mapping")
    result = {}
    for city, value in values.items():
        if type(city) is not str or not city or city.strip() != city:
            raise ValueError(f"{label} requires nonempty stable city IDs")
        result[city] = _nonnegative_int(value, label)
    return result


class FaithLedger:
    """Credit explicit base faith plus previously completed Holy Sites once.

    All values use thousandths of faith. The caller validates district
    placement, adjacency and eligibility; base yields must exclude the
    Holy Sites accounted for here. The explicit simulator convention is
    that a completion during T -> T+1 earns faith only starting on the
    next tick. Not modeled: automatic modifier recomputation, pantheons, purchases,
    ownership transfers, pillaging, religion spread or native rounding.
    Adjacency updates must be explicitly supplied by the caller with
    current evidence at the opening boundary of the tick.
    """

    def __init__(self, *, turn=1, faith_stock_milli=0,
                 base_prophet_per_site_milli=None):
        if type(turn) is not int or turn < 1:
            raise ValueError("turn must be a positive integer")
        self.turn = turn
        self.faith_stock_milli = _nonnegative_int(faith_stock_milli, "faith stock")
        self._completed = {}
        self._base_prophet_per_site = (
            None if base_prophet_per_site_milli is None else
            _nonnegative_int(base_prophet_per_site_milli, "base Prophet points per Holy Site")
        )
        self._base_prophet_stock = 0

    def settle_tick(self, from_turn, base_faith_milli_by_city, *, completed_this_tick=None,
                    current_adjacency_updates=None, site_faith_multiplier=1,
                    exodus_faith_conversion_milli=0):
        """Advance exactly one turn, with atomic validation before mutation."""
        if type(from_turn) is not int or from_turn != self.turn:
            raise ValueError("faith ledger turn mismatch")
        if type(site_faith_multiplier) is not int or site_faith_multiplier not in (1, 2):
            raise ValueError("unsupported Holy Site faith multiplier")
        conversion = _nonnegative_int(exodus_faith_conversion_milli, "Exodus faith conversion")
        base = _city_values(base_faith_milli_by_city, "base faith")
        completions = _city_values(
            {} if completed_this_tick is None else completed_this_tick, "Holy Site completion"
        )
        if not self._completed.keys() <= base.keys():
            raise ValueError("missing previously completed Holy Site city in base faith")
        if not completions.keys() <= base.keys():
            raise ValueError("completion requires a known city")
        if completions.keys() & self._completed.keys():
            raise ValueError("duplicate Holy Site completion")
        updates = _city_values(
            {} if current_adjacency_updates is None else current_adjacency_updates,
            "current Holy Site adjacency")
        if not updates.keys() <= self._completed.keys():
            raise ValueError("adjacency update requires a previously completed Holy Site")
        completed = self._completed | updates
        district = {city: completed.get(city, 0) * site_faith_multiplier for city in base}
        by_city = {city: base[city] + district[city] for city in base}
        income = sum(by_city.values()) + conversion
        before = self.faith_stock_milli
        self.faith_stock_milli = before + income
        self.turn = from_turn + 1
        row = dict(turn=self.turn, from_turn=from_turn, faith_before_milli=before,
                    faith_after_milli=self.faith_stock_milli, faith_income_milli=income,
                    city_faith_milli=by_city, district_faith_milli=district,
                    completed_this_tick=completions)
        if conversion:
            row["exodus_faith_conversion_milli"] = conversion
        if self._base_prophet_per_site is not None:
            # Unlike faith adjacency, even a zero-adjacency completed site
            # grants the base point on subsequent closing ticks.
            by_city = {city: self._base_prophet_per_site if city in self._completed else 0
                       for city in base}
            before_prophet = self._base_prophet_stock
            self._base_prophet_stock += sum(by_city.values())
            row["holy_site_base_prophet_points"] = dict(
                before_milli=before_prophet, after_milli=self._base_prophet_stock,
                applied_milli_by_city=by_city)
        self._completed = completed | completions
        return row

    def report(self):
        row = dict(turn=self.turn, faith_stock_milli=self.faith_stock_milli,
                   completed_holy_sites_milli=dict(self._completed))
        if self._base_prophet_per_site is not None:
            row["holy_site_base_prophet_points_milli"] = self._base_prophet_stock
        return row
