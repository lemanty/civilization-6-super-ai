"""Archive-only paired probe for district discount refresh and lock timings.

Not an economy quote provider. An observed cost is an assertion here, never
an input to the simulated policy or production menu.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class QuoteFrame:
    turn: int
    city: str
    district: str
    techs: frozenset[str]
    civics: frozenset[str]
    completed_eligible: int
    placed_same_type: int
    eligible_type_count: int
    available_cost: int | None
    locked_cost: int | None = None
    locked_plot: int | None = None

    def __post_init__(self):
        for field in ("turn", "completed_eligible", "placed_same_type", "eligible_type_count"):
            value = getattr(self, field)
            if type(value) is not int or value < 0 or (field == "turn" and value == 0):
                raise ValueError(f"invalid {field}")
        if not self.city or not self.district:
            raise ValueError("explicit city and district required")
        for field in ("available_cost", "locked_cost"):
            value = getattr(self, field)
            if value is not None and (type(value) is not int or value < 1):
                raise ValueError(f"invalid {field}")
        if (self.locked_cost is None) != (self.locked_plot is None) or (
                self.locked_plot is not None and
                (type(self.locked_plot) is not int or self.locked_plot < 0)):
            raise ValueError("locked quote requires an explicit plot")
        for value in (self.techs, self.civics):
            if not isinstance(value, frozenset) or not all(isinstance(k, str) and k for k in value):
                raise ValueError("exact unlocked sets are required")


def discount_boundary_pair(before, after):
    """Compare quotes around one completion with research and type count fixed.

    The completion is in a *different* city, and no same-type placement,
    policy change or other modifier may intervene. Both frames must be from
    the same caller-verified save/profile. A change alone is not proof of 40%.
    """
    if (before.city, before.district) != (after.city, after.district):
        raise ValueError("quote pair refers to different targets")
    n = before.eligible_type_count
    if (n < 1 or n != after.eligible_type_count
            or before.techs != after.techs or before.civics != after.civics
            or before.placed_same_type != after.placed_same_type
            or after.completed_eligible != before.completed_eligible + 1
            or not before.turn <= after.turn <= before.turn + 1
            or before.available_cost is None or after.available_cost is None
            or before.locked_cost is not None or after.locked_cost is not None):
        raise ValueError("not an isolated consecutive completion comparison")
    def predicate(frame):
        return frame.completed_eligible >= n and frame.placed_same_type * n < frame.completed_eligible
    if predicate(before) or not predicate(after):
        raise ValueError("pair does not cross the candidate discount boundary")
    return {
        "before": before.available_cost,
        "after": after.available_cost,
        "observed": ("lower_quote_at_completion" if after.available_cost < before.available_cost
                     else "same_quote_at_completion" if after.available_cost == before.available_cost
                     else "higher_quote_at_completion"),
        "infers_discount_percent": False,
    }


def sixty_percent_quote_check(before, after):
    """Compare a clean archived pair against displayed-price × 0.6.

    This is a diagnostic only: unrounded internal progression and any
    earlier integer conversion may shift an actual offer another way.
    """
    discount_boundary_pair(before, after)
    floor, remainder = divmod(3 * before.available_cost, 5)
    ceiling = floor + bool(remainder)
    if not remainder:
        status = "matches_exact_display_ratio" if after.available_cost == floor else "outside_display_ratio"
    elif floor <= after.available_cost <= ceiling:
        status = "fits_display_rounding_interval"
    else:
        status = "outside_display_ratio"
    return dict(low=floor, high=ceiling, observed=after.available_cost, status=status,
                proves_native_formula=False)


def lock_pair(before, after):
    """Check a district already placed on the same verified plot over a tech/civic event."""
    if (before.city, before.district) != (after.city, after.district):
        raise ValueError("quote pair refers to different targets")
    if (not before.turn <= after.turn <= before.turn + 1
            or not before.techs <= after.techs or not before.civics <= after.civics
            or len(after.techs - before.techs) + len(after.civics - before.civics) != 1
            or before.placed_same_type != after.placed_same_type
            or before.completed_eligible != after.completed_eligible
            or before.locked_cost is None or after.locked_cost is None
            or before.locked_plot != after.locked_plot):
        raise ValueError("not an isolated placed-district progression comparison")
    return dict(before=before.locked_cost, after=after.locked_cost,
                locked_quote_unchanged=before.locked_cost == after.locked_cost)


@dataclass(frozen=True)
class RefreshBranch:
    quote: QuoteFrame
    parent_snapshot: str
    city_count: int
    eligible_types: frozenset[str]
    modifier_signature: str
    phase: str


def discount_refresh_forks(before, after, wait, found, unlock):
    """Require separate wait/founding/unlock controls after one completion.

    Parent identity, phase, and unchanged external modifiers are provided by
    a native capture, not inferred from matching quotes. No game action here.
    """
    frames = (before, after, wait, found, unlock)
    for b in frames:
        if (not isinstance(b, RefreshBranch) or not b.parent_snapshot or not b.phase
                or not b.modifier_signature or type(b.city_count) is not int or b.city_count < 1
                or not isinstance(b.eligible_types, frozenset)
                or len(b.eligible_types) != b.quote.eligible_type_count
                or b.quote.district not in b.eligible_types
                or b.quote.available_cost is None or b.quote.locked_cost is not None):
            raise ValueError("missing explicit fork identity, phase or unplaced quote")
        if (b.eligible_types, b.modifier_signature, b.quote.city, b.quote.district) != (
                after.eligible_types, after.modifier_signature, after.quote.city, after.quote.district):
            raise ValueError("fork changed quote target, eligible types or modifiers")
    if len({b.parent_snapshot for b in (wait, found, unlock)}) != 1 or (
            wait.parent_snapshot != after.parent_snapshot):
        raise ValueError("forks must start from the same post-completion snapshot")
    if len({b.phase for b in frames}) != 1 or len({b.quote.turn for b in (wait, found, unlock)}) != 1:
        raise ValueError("forks must compare the same phase and elapsed turns")
    if not after.quote.turn <= wait.quote.turn <= after.quote.turn + 1:
        raise ValueError("forks are not sampled immediately or one turn later")
    if not before.city_count == after.city_count == wait.city_count == unlock.city_count or (
            found.city_count != after.city_count + 1):
        raise ValueError("only the founding fork may add one city")
    completion = discount_boundary_pair(before.quote, after.quote)
    a = after.quote
    for b in (wait.quote, found.quote, unlock.quote):
        if (b.completed_eligible, b.placed_same_type) != (a.completed_eligible, a.placed_same_type):
            raise ValueError("additional qualifying placement or completion in fork")
    for b in (wait.quote, found.quote):
        if (b.techs, b.civics) != (a.techs, a.civics):
            raise ValueError("research must not finish in wait or founding forks")
    u = unlock.quote
    if (not a.techs <= u.techs or not a.civics <= u.civics
            or len(u.techs - a.techs) + len(u.civics - a.civics) != 1):
        raise ValueError("unlock fork must complete one tech or civic without unlocking a district")
    w = wait.quote.available_cost
    return dict(completion=completion,
                wait_delta_from_post_completion=w - a.available_cost,
                founding_delta_vs_wait=found.quote.available_cost - w,
                unlock_delta_vs_wait=u.available_cost - w,
                inferred_native_rule=None)
