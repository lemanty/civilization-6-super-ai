"""Read the installed resource-harvest inputs without inventing a price."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceHarvest:
    resource: str
    prerequisite: str
    component: str
    unscaled_base: int


def resource_harvest(catalog, resource, known_technologies):
    """A known and unlocked catalog entry, not a legal action/credit quote.

    Caller supplies the resource visible to the owning player. The installed
    rules snapshot's Resource_Harvests does not describe feature removals.
    """
    if type(resource) is not str or not resource.startswith("RESOURCE_"):
        raise ValueError("specify the visible resource, not a feature or an unknown plot")
    if not isinstance(known_technologies, (set, frozenset)) or any(
            type(t) is not str or not t.startswith("TECH_") for t in known_technologies):
        raise ValueError("explicit known technology set required")
    rows = [r for r in catalog["tables"]["Resource_Harvests"] if r.get("ResourceType") == resource]
    if not rows:
        return None
    if len(rows) != 1:
        raise ValueError("resource harvest row ambiguous")
    row, = rows
    tech, amount, component = (row.get(k) for k in ("PrereqTech", "Amount", "YieldType"))
    if (type(tech) is not str or not tech.startswith("TECH_")
            or type(amount) is not int or amount <= 0
            or component not in ("YIELD_FOOD","YIELD_PRODUCTION","YIELD_GOLD")):
        raise ValueError("unsupported installed harvest parameters")
    if tech not in known_technologies:
        return None
    return ResourceHarvest(resource, tech, component.removeprefix("YIELD_").lower(), amount)
