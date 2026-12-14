"""Deterministic heuristic for the observed-world settler action interface."""
from heapq import heappop, heappush
from math import isfinite

from headless_unit_env import adjacent


def choose_site_action(observation, edges, site_values):
    """Return a legal action ID or None if this observation has no legal action.

    Scores carry caller-supplied site legality, not native future vision.
    Directed edges use the same AP units as the movement observation.
    Travel estimate models waiting to refill AP; native mechanics remain the
    responsibility of the authoritative action mask and transition engine.
    """
    u = observation["settler"]
    allowed = dict(zip(observation["action_ids"], observation["legal_action_mask"], strict=True))
    if not u or not any(allowed.values()):
        return None
    origin = tuple(u["xy"])
    cap, now = u["max_moves"], u["moves_remaining"]
    visible = {tuple(t["xy"]) for t in observation["visible_tiles"]
               if t["terrain"] == "land" and t["safe"] and not t["occupied"]
               and t["owner"] in (-1, u["owner"])}
    graph = {}
    for (source, target), cost in edges.items():
        if source not in visible | {origin} or target not in visible or type(cost) is not int or not 0 < cost <= cap:
            continue
        if any(adjacent(source, observation["coordinate_layout"], d) == target for d in range(6)):
            graph.setdefault(source, []).append((target, cost))
    first_moves = {adjacent(origin, observation["coordinate_layout"], i): f"MOVE_D{i}"
                   for i in range(6) if allowed.get(f"MOVE_D{i}")}
    # Each state is (plot, AP remaining). More AP can break a travel-time tie.
    heap = [(0, 0, origin, -now, "")]
    seen = set()
    viable = []
    horizon = observation["last_turn"] - observation["turn"]
    while heap:
        waits, spent, plot, neg_ap, first = heappop(heap)
        ap = -neg_ap
        if (plot, ap) in seen or waits > horizon:
            continue
        seen.add((plot, ap))
        score = site_values.get(plot)
        if (plot in visible and type(score) in (float, int) and isfinite(score)
                and (first or allowed.get("FOUND"))
                and ap > 0):
            viable.append((score - waits - 0.1 * spent, -waits, -spent, plot, first or "FOUND"))
        for target, cost in graph.get(plot, ()):
            action = first or first_moves.get(target)
            if cost <= ap and action:
                heappush(heap, (waits, spent + cost, target, -(ap-cost), action))
        if ap < cap and (first or allowed.get("WAIT")):
            heappush(heap, (waits + 1, spent, plot, -cap, first or "WAIT"))
    if viable:
        return max(viable)[-1]
    if allowed.get("FOUND"):
        return "FOUND"
    if allowed.get("WAIT"):
        return "WAIT"
    return None
