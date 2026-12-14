"""Diagnose the matched FR2 T1 citizen frame; never change assignment policy."""
from decimal import Decimal
from headless_plot_menu_comparison import _context
from native_fr2_citizen_probe import PLOTS

PHASE = "local_player_post_founding_pre_focus_pre_tick"
CENTER_PLOT = 2571


def compare(native, diagnostic, expected):
    """Consume parsed native data and the two arms of the founding witness.

    The caller independently verifies provenance and supplies the same frame
    identity to both captures. Matching labels alone do not verify provenance.
    """
    target = _context(expected)
    for row in (native, diagnostic):
        if _context(row["context"]) != target or row["context"].get("phase") != PHASE:
            raise ValueError("not the same post-founding citizen frame")
    if (expected.get("phase") != PHASE or target[4:] != (1, 0, "65536", (55, 34))
            or native.get("turn") != 1 or native.get("city_id") != 65536):
        raise ValueError("not the scoped FR2 opening")
    def num(value):
        if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
            raise ValueError("missing or invalid exact rate")
        result = Decimal(str(value))
        if not result.is_finite():
            raise ValueError("nonfinite exact rate")
        return result
    payload = native.get("managed_plots")
    if not native.get("worker_lock_state_verified") or payload is None:
        return {"status": "incomplete_native_management"}
    plots = {int(k):v for k,v in payload.items()}
    mapping = {int(k):v for k,v in diagnostic["candidate_coordinates"].items()}
    if len(plots) != len(payload) or len(mapping) != len(PLOTS) or set(mapping) != set(PLOTS):
        raise ValueError("unsupported citizen candidate frame")
    if not set(PLOTS).issubset(plots):
        return {"status": "incomplete_native_management"}
    assigned = [pid for pid,row in plots.items() if row["assigned"] and pid != CENTER_PLOT]
    if (len(assigned) != 1 or assigned[0] not in mapping or plots[assigned[0]]["assigned"] != 1):
        return {"status": "unsupported_native_assignment"}
    pid = assigned[0]
    worked = mapping[pid]
    if list(diagnostic["archive_worker"]) != [worked]:
        return {"status": "pinned_arm_worker_not_native", "native_worker": worked}
    locked = any(row["locked"] for k,row in plots.items() if k != CENTER_PLOT)
    neutral = native.get("neutral_focus_verified") is True and not locked
    city = native.get("city_yields", {})
    if any(v is None for v in (city.get("FOOD"), city.get("PRODUCTION"),
                                city.get("SCIENCE"), native.get("empire_science"))):
        return {"status": "incomplete_native_rates", "native_worker": worked}
    measured = dict(food=num(city["FOOD"]), production=num(city["PRODUCTION"]),
                    empire_science=num(native["empire_science"]))
    def deltas(gross, science):
        arm = {"food": gross["food"], "production": gross["production"], "empire_science": science}
        return {k:num(v)-measured[k] for k,v in arm.items()}
    science = diagnostic["simulated_science_per_turn"]
    auto = deltas(diagnostic["default_gross"],science["default"])
    replay = deltas(diagnostic["pinned_worker_gross"],science["pinned_worker_diagnostic"])
    status = ("matched_rates" if not any(auto.values()) and not any(replay.values()) else
              "ledger_or_missing_modifiers" if any(replay.values()) else
              "assignment_difference" if neutral else "assignment_control_needed")
    return dict(status=status, native_worker=worked, neutral_unlocked=neutral,
                native_city_science=num(city["SCIENCE"]), auto_delta=auto,
                witnessed_worker_delta=replay)
