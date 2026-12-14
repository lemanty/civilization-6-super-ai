"""Compare one matched FR2 scout action; never connect to a running game."""
import argparse
import json
from pathlib import Path
from native_fr2_scout_readback import HEIGHT, LEADER, MAP_ID, RULESET, SLOT, SPEED, WIDTH


def compare(before, after, offline):
    expected = (SLOT, MAP_ID, RULESET, SPEED, LEADER, 0)
    keys = ("slot", "map_id", "ruleset", "game_speed", "leader", "player")
    if any(tuple(r[k] for k in keys) != expected for r in (before,after)):
        raise ValueError("not the pinned FR2 readback")
    a,b = (r["warrior"] for r in (before,after))
    if (before["turn"] != after["turn"] or before["turn"] != offline["turn"]
        or a["id"] != b["id"] or str(a["id"]) != offline["unit_id"]
        or offline.get("unit_role") != "scout" or offline.get("action") != "move"
        or list(offline["source"]) != a["xy"]
        or before["fixed_actors"] is None or before["fixed_actors"] != after["fixed_actors"]):
        raise ValueError("need stable same-turn actor and matching origin; no end turn")
    target = list(offline["xy"])
    quoted = [r for r in before["adjacent"] if r["xy"] == target and r["same_turn_quote"]]
    if len(quoted) != 1:
        raise ValueError("missing direct same-turn native path evidence")
    if b["xy"] == a["xy"] or a["moves_remaining"] <= b["moves_remaining"]:
        raise ValueError("need an actual native readback, not just a request")
    if before["revealed_plot_ids"] is None or after["revealed_plot_ids"] is None:
        raise ValueError("need separate visibility and exploration readback")
    v1,v2 = (set(r["visible_plot_ids"]) for r in (before,after))
    r1,r2 = (set(r["revealed_plot_ids"]) for r in (before,after))
    if not r1 <= r2 or not v1 <= r1 or not v2 <= r2:
        raise ValueError("visibility or discovery regressed")
    fields = {}
    for name, game in (("newly_visible",v2-v1),("lost_visible",v1-v2),("newly_revealed",r2-r1)):
        trial = set()
        for x,y in offline[name]:
            if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
                raise ValueError("offline map geometry is out of scope")
            trial.add(x+y*WIDTH)
        fields[name] = dict(only_native=sorted(game-trial), only_offline=sorted(trial-game),
                            native_count=len(game), offline_count=len(trial))
    landing = b["xy"] == target
    movement = (a["moves_remaining"],b["moves_remaining"]) == (
        offline["moves_before"],offline["moves_after"])
    exact_sight_delta = all(not d["only_native"] and not d["only_offline"] for d in fields.values())
    problem = ("landing" if not landing else "movement" if not movement
               else "visibility" if not exact_sight_delta else None)
    return dict(landing_matches=landing,movement_matches=movement,tiles=fields,
                first_difference=problem, single_edge_only=True, full_parity=False)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("before","after","offline"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    print(json.dumps(compare(*(json.loads(getattr(a,n).read_text("utf-8-sig"))
                               for n in ("before","after","offline"))),indent=2))
