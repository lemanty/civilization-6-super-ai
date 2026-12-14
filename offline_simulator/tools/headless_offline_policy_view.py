"""Construct conservative policy inputs from currently visible map facts only."""
from copy import deepcopy
from math import isfinite

from headless_unit_env import ACTION_IDS, adjacent
from headless_offline_settler_policy import choose_site_action

def policy_inputs(*, state, tile_truth, visible, disclosed_resources, known_edges, mask,
                  terrain_scores, resource_scores=None):
    visible=set(visible)
    if mask.keys()!=set(ACTION_IDS) or any(type(v) is not bool for v in mask.values()):
        raise ValueError("explicit immediate action mask required")
    u=state["settler"]
    origin=tuple(u["xy"])
    if origin not in visible:
        raise ValueError("own settler not visible")
    known=[]
    scores={}
    for xy in sorted(visible):
        t=tile_truth[xy]
        resource=t["resource"] if t["resource"] in disclosed_resources else None
        terrain_type=t.get("terrain_type",t["terrain"])
        known.append(dict(xy=xy,terrain=t["terrain"],terrain_type=terrain_type,safe=t["safe"],
                          occupied=t["occupied"],owner=t["owner"],resource=resource))
        if t.get("site_allowed") is True and t["terrain"]=="land" and t["safe"] and not t["occupied"]:
            value=terrain_scores[terrain_type]+(resource_scores or {}).get(resource,0)
            if type(value) not in (int,float) or not isfinite(value):
                raise ValueError("site score must be finite and computed without undisclosed resources")
            scores[xy]=value
    edges={(a,b):v for (a,b),v in known_edges.items() if a in visible and b in visible}
    layout=state["coordinate_layout"]
    moves=tuple(mask[a] and (not a.startswith("MOVE_D") or
                 adjacent(origin,layout,int(a[-1])) in visible) for a in ACTION_IDS)
    # Allowlist instead of passing seeds, capture IDs, route debug or replay objects.
    observation=dict(coordinate_layout=layout,turn=state["turn"],last_turn=state["last_turn"],
                     settler={k:deepcopy(u[k]) for k in ("xy","owner","max_moves","moves_remaining")},
                     visible_tiles=known,action_ids=ACTION_IDS,legal_action_mask=moves)
    return observation,edges,scores

def choose_from_visible(**kwargs):
    return choose_site_action(*policy_inputs(**kwargs))
