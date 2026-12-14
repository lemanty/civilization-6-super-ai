"""Compare one native city growth tick against the offline housing-only rule."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from types import SimpleNamespace

from headless_multicity_rules import CityRates


@dataclass(frozen=True)
class GrowthReadback:
    turn: int
    city_id: int
    population: int
    gross_food_milli: int
    stock: Decimal
    housing: int | None = None
    consumption_milli: int | None = None
    loyalty_milli: int | None = None
    amenities: int | None = None
    other_food_credit_milli: int | None = None
    native_surplus_food: Decimal | None = None
    native_overall_growth_percent: Decimal | None = None


def diagnose(catalog, before: GrowthReadback, after: GrowthReadback):
    if before.city_id != after.city_id or after.turn != before.turn + 1:
        raise ValueError("require one city and adjacent captured turns")
    if before.population != after.population or before.population < 1:
        raise ValueError("growth/starvation boundary needs a separate ledger")
    if before.gross_food_milli != after.gross_food_milli:
        raise ValueError("displayed food rate changed; use a stable control")
    if not before.stock.is_finite() or not after.stock.is_finite():
        raise ValueError("non-finite food stock")
    keys = ("housing", "consumption_milli", "loyalty_milli", "amenities",
            "other_food_credit_milli")
    missing = tuple(k for k in keys if getattr(before, k) is None or getattr(after, k) is None)
    changed = tuple(k for k in keys[:-1] if k not in missing and
                    getattr(before, k) != getattr(after, k))
    if changed:
        raise ValueError("growth inputs changed: " + ", ".join(changed))
    if any(x not in (0, None) for x in (before.other_food_credit_milli, after.other_food_credit_milli)):
        raise ValueError("separate harvest or other food credits before comparison")
    pop = before.population
    consumed = before.consumption_milli if "consumption_milli" not in missing else 2000 * pop
    surplus = before.gross_food_milli - consumed
    # Represent all four distinct housing-only outcomes when housing wasn't captured.
    housing = (before.housing,) if "housing" not in missing else tuple(sorted({0, 1, pop, pop+1, pop+2, max(0,pop-5)}))
    bucket = tuple(sorted({CityRates(catalog, h).growth(SimpleNamespace(population=pop), surplus)
                           for h in housing}))
    observation = after.stock - before.stock
    observed_milli = int((1000 * observation).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return {"observed": observation, "observed_milli": observed_milli, "candidates_milli": bucket,
            "residuals_milli": tuple(observed_milli - n for n in bucket), "missing": missing,
            "housing_only_matches": observed_milli in bucket,
            "isolated_inputs": not missing}


def _paired_rosters(before_turn, after_turn, before_cities, after_cities):
    def keyed(rows, turn):
        result = {}
        for row in rows:
            if row.turn != turn or row.city_id in result:
                raise ValueError("require unique city IDs captured on the declared turn")
            result[row.city_id] = row
        return result
    if after_turn != before_turn + 1:
        raise ValueError("same-tick empire ledger requires adjacent turns")
    left = keyed(before_cities, before_turn)
    right = keyed(after_cities, after_turn)
    if not left or left.keys() != right.keys():
        raise ValueError("require the same complete, nonempty roster on both turns")
    return left, right


def compare_city_ledger(catalog, before_turn, after_turn, before_cities, after_cities):
    """Compare adjacent same-roster snapshots; never offset one city's gap with another."""
    left, right = _paired_rosters(before_turn, after_turn, before_cities, after_cities)
    per_city = {}
    for city_id in sorted(left):
        try:
            per_city[city_id] = diagnose(catalog, left[city_id], right[city_id])
        except ValueError as exc:
            per_city[city_id] = {"blocked": str(exc)}
    return {
        "per_city": per_city,
        "mismatch_city_ids": tuple(cid for cid, row in per_city.items()
                                   if row.get("housing_only_matches") is False),
        "complete_housing_only_control": all(
            row.get("housing_only_matches") is True and row.get("isolated_inputs") is True
            for row in per_city.values()),
    }


def compare_native_growth_forecast(before: GrowthReadback, after: GrowthReadback):
    """Compare a captured pre-tick native UI forecast, not a simulator rule.

    A 1/256 candidate is a separate diagnostic, not evidence of game rounding.
    This comparison never estimates a missing modifier from the observed stock.
    """
    if (before.city_id != after.city_id or after.turn != before.turn + 1 or
            before.population != after.population or before.population < 1):
        raise ValueError("require one stable city and adjacent turns")
    if before.other_food_credit_milli != 0 or after.other_food_credit_milli != 0:
        raise ValueError("confirm zero non-growth food credits on both turns")
    surplus, modifier = before.native_surplus_food, before.native_overall_growth_percent
    if surplus is None or modifier is None:
        return {"state": "missing_native_forecast"}
    if not all(x.is_finite() for x in (before.stock, after.stock, surplus, modifier)):
        raise ValueError("non-finite native growth input")
    if surplus < 0 or modifier < 0:
        raise ValueError("starvation or negative factor needs separate validation")
    forecast = surplus * modifier / 100
    hypothetical_grid = (forecast * 256).quantize(Decimal(1), rounding=ROUND_HALF_UP) / 256
    observed = after.stock - before.stock
    return {"state": "compared", "forecast": forecast, "observed": observed,
            "forecast_residual": observed - forecast,
            "hypothetical_grid_residual": observed - hypothetical_grid}


def compare_native_forecast_ledger(before_turn, after_turn, before_cities, after_cities):
    """Keep missing inputs, isolated discrepancies and exact matches per city."""
    left, right = _paired_rosters(before_turn, after_turn, before_cities, after_cities)
    per_city = {}
    for cid in sorted(left):
        try:
            per_city[cid] = compare_native_growth_forecast(left[cid], right[cid])
        except ValueError as exc:
            per_city[cid] = {"state": "blocked", "reason": str(exc)}
    return {
        "per_city": per_city,
        "unverified_city_ids": tuple(cid for cid, row in per_city.items()
                                     if row["state"] != "compared"),
        "nonzero_forecast_residual_city_ids": tuple(
            cid for cid, row in per_city.items()
            if row["state"] == "compared" and row["forecast_residual"] != 0),
    }
