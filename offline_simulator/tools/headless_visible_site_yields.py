"""Visible-only scoring for unverified opening settlement experiments."""
from headless_unit_env import adjacent


def score_sites(layout, legal_sites, visible, terrain_rates, worked_rates):
    """Score center and known adjacent yields without reading any hidden tile.

    Values are opening priorities, not native score or calibrated model weights.
    Terrain rates exclude removable features. Ignored gold/resources in scope.
    """
    known = {tuple(t["xy"]) for t in visible}
    def value(r, city_center=False):
        f,p = r.food,r.production
        if city_center:
            f,p = max(2,f),max(1,p)
        return f+1.2*p
    scores = {}
    for xy in legal_sites:
        if xy not in known:
            raise ValueError("non-visible site offered to settlement policy")
        nearest = [adjacent(xy,layout,d) for d in range(6)]
        local = sorted((value(worked_rates[a]) for a in nearest if a in known and a in worked_rates),
                       reverse=True)
        center = value(terrain_rates[xy],city_center=True)
        scores[xy] = center + sum(local[:2])
    return scores
