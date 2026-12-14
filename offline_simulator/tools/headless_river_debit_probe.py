"""Scoped rule prediction, separate from captured movement outcomes and the live mask."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RiverDebit:
    nominal: int
    remaining: int


def river_surcharge(catalog):
    values = [r["Value"] for r in catalog["tables"]["GlobalParameters"]
              if r["Name"] == "MOVEMENT_RIVER_COST"]
    if len(values) != 1 or str(values[0]) not in {str(i) for i in range(1, 10)}:
        raise ValueError("missing or invalid river parameter")
    return int(values[0])


def predict(catalog, *, terrain, feature, before, crosses, bridge, city_endpoint):
    """Candidate for an already legal, unmodified, one-edge land movement.

    The charge caps at available movement; this helper does not assert legality.
    A wet route with unknown bridge state or a city endpoint cannot be priced.
    """
    if type(before) is not int or before < 1 or type(crosses) is not bool:
        raise ValueError("invalid movement or unknown shared-edge geometry")
    if (bridge is not None and type(bridge) is not bool) or type(city_endpoint) is not bool:
        raise ValueError("invalid movement contexts")
    if crosses and (bridge is not False or city_endpoint):
        return None
    tables = catalog["tables"]
    land = [r["MovementCost"] for r in tables["Terrains"] if r["TerrainType"]==terrain]
    features = [0] if feature in ("-", None) else [r["MovementChange"]
                 for r in tables["Features"] if r["FeatureType"]==feature]
    if len(land)!=1 or len(features)!=1 or not all(type(x) is int for x in land+features):
        raise ValueError("missing or unsupported land movement data")
    base = max(1, land[0]+features[0])
    nominal = base + (river_surcharge(catalog) if crosses else 0)
    return RiverDebit(nominal, max(before-nominal, 0))


def audit(catalog, *, terrain, feature, before, crosses, bridge, city_endpoint, observed_after):
    """Do not promote a capped, conditional fit to an independently closed item."""
    if type(observed_after) is not int or not 0 <= observed_after <= before:
        raise ValueError("invalid movement receipt")
    kwargs = dict(terrain=terrain, feature=feature, before=before,
                  crosses=crosses, bridge=bridge, city_endpoint=city_endpoint)
    prediction = predict(catalog, **kwargs)
    base = predict(catalog, **dict(kwargs,crosses=False))
    conditional = (predict(catalog, **dict(kwargs,bridge=False))
                   if crosses and bridge is None and not city_endpoint else None)
    return dict(native_after=observed_after, terrain_only_after=base.remaining,
                candidate_after=None if prediction is None else prediction.remaining,
                candidate_nominal=None if prediction is None else prediction.nominal,
                conditional_nonbridged_after=None if conditional is None else conditional.remaining,
                result=("unverified_context" if prediction is None else
                        "matched_observed_debit" if prediction.remaining == observed_after else "mismatch"),
                exact_nominal_verified=False)
