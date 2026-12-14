"""Seed independent city ledgers from explicitly supplied founding facts.

Owned plots must be legal, visible, and assigned by the caller; this does not
discover or transfer ownership. Center rates are effective founding rates
before the Palace: any feature removal or center floor is the caller's job.
"""
from collections.abc import Mapping

from headless_campaign_economy import CityInputs, MONUMENT, PALACE
from headless_multicity_bridge import City
from headless_multicity_rules import YIELDS, building_housing, building_yields
import headless_opening as citysim
from headless_settlement import distance


def _xy(value):
    if (not isinstance(value, tuple) or len(value) != 2
            or any(type(v) is not int or v < 0 for v in value)):
        raise ValueError("plot coordinates must be a nonnegative integer pair")
    return value


def plot_id(xy):
    """Stable plot key shared across city ledgers for collision checks."""
    x, y = _xy(xy)
    return f"{x}_{y}"


def _yields(value):
    if callable(getattr(value, "_asdict", None)):
        value = value._asdict()  # StaticYields.TileYields
    if not isinstance(value, Mapping) or set(value) != set(YIELDS):
        raise ValueError("exactly six explicit yield fields are required")
    return {k: citysim.amount(value[k], f"plot.{k}") for k in YIELDS}


def seed_city(*, catalog, city_id, center, center_yields, owned_plots, housing,
              growth_thresholds, turn, capital, source, map_id, initial_project_cost,
              parent_sha256=None, layout="odd-r", ruleset="RULESET_EXPANSION_2",
              game_speed="GAMESPEED_ONLINE", initial_project=MONUMENT):
    """Return (City, CityInputs); no simulation or scope claim is made here.

    owned_plots maps coordinates to six-field intrinsic rates (or TileYields).
    housing and center_yields exclude the Palace. Explicit cost and growth
    threshold numbers use display units; ledger values use thousandths.
    Radius validation uses the provided non-wrapping coordinate layout.
    """
    _xy(center)
    citysim.name(city_id, "city_id", r"[a-zA-Z0-9_-]+")
    if type(capital) is not bool or layout not in ("axial","odd-r","even-r"):
        raise ValueError("explicit capital status and supported layout required")
    citysim.int_field(housing, "base housing")
    if not isinstance(owned_plots, Mapping):
        raise ValueError("owned plots must map coordinates to yields")
    if not isinstance(growth_thresholds, Mapping) or "1" not in growth_thresholds:
        raise ValueError("founding requires an explicit population-one growth threshold")
    if initial_project not in (None, MONUMENT):
        raise ValueError("initial queue must be empty or Monument")
    if (initial_project is None) != (initial_project_cost is None):
        raise ValueError("supply a cost only for an active initial project")
    center_fixed = _yields(center_yields)
    buildings = frozenset((PALACE,)) if capital else frozenset()
    extras = building_yields(catalog, buildings)
    total_center = {k: center_fixed[k] + extras[k]*1000 for k in YIELDS}
    worked = {}
    for xy, rates in owned_plots.items():
        _xy(xy)
        if distance(center, xy, layout) != 1:
            raise ValueError("owned plot must be radius one and not the center")
        worked[plot_id(xy)] = _yields(rates)
    row = dict(schema=citysim.SCHEMA, source=source, map_id=map_id, parent_sha256=parent_sha256,
               ruleset=ruleset, game_speed=game_speed,
               city=dict(turn=turn, population=1, gold_stock=0, food_stock=0, production_stock=0,
                         builder_charges=0,
                         base_yield={k: citysim.units(total_center[k]) for k in YIELDS[:3]}),
               builder_offer=dict(eligible=False, gold_cost=1, charges=1),
               growth_thresholds=dict(growth_thresholds),
               project=None if initial_project is None else
                   dict(id=initial_project, production_cost=initial_project_cost),
               tiles=[dict(id=ident, owned=True, safe=True, visible=True, city_radius=1,
                           buy_eligible=False, improvement=None,
                           **{"yield": {k: citysim.units(rates[k]) for k in YIELDS[:3]}})
                      for ident, rates in sorted(worked.items())])
    state = citysim.snapshot(row)
    # Since only assigned, visible plots enter the ledger, these rates count
    # only when the corresponding citizen selects the plot.
    secondary_by_plot = tuple((ident,tuple(rates[k] for k in YIELDS[3:]))
                              for ident,rates in sorted(worked.items()))
    inputs = CityInputs(housing=housing + building_housing(catalog, buildings),
                        other_yields=tuple(total_center[k] for k in YIELDS[3:]),
                        buildings=buildings, plot_other_yields=secondary_by_plot)
    return City(city_id, plot_id(center), state), inputs
