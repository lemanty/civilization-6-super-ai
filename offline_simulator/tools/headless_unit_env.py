"""External-policy action boundary for one evidence-gated offline Civ VI settler.

No policy, native AI, pathfinder or socket is called by the environment. A
caller supplies exactly one stable action ID at each observation.
"""
import argparse
import copy
import json
from pathlib import Path
import sys

import headless_settlement as world


# Actions are in fixed axial order across scenarios, not native UI compass IDs.
DIRECTIONS=((1,0),(1,-1),(0,-1),(-1,0),(-1,1),(0,1))
ACTION_IDS=tuple(f"MOVE_D{i}" for i in range(len(DIRECTIONS)))+("WAIT","FOUND")
ACTION_SCHEMA="civ6-settler-visible-actions-v1"


def unproject(q,r,layout):
    if layout=="odd-r":
        return q+(r-(r&1))//2,r
    if layout=="even-r":
        return q+(r+(r&1))//2,r
    return q,r


def adjacent(origin,layout,direction):
    q,r=world.axial(origin,layout)
    a,b=DIRECTIONS[direction]
    return unproject(q+a,r+b,layout)


class UnitEnv:
    """Gym-like pure-Python step, with no package or policy dependency."""

    def __init__(self,scenario,state):
        self._scenario=scenario
        self._initial=state
        self.reset()

    @classmethod
    def from_row(cls,row):
        return cls(*world.load_row(row))

    @property
    def completed(self):
        return self._terminal_reason is not None

    def reset(self):
        """Restore the frozen state; deterministic, no side effects."""
        self._state=self._initial
        self._terminal_reason=None
        self._finish_if_no_actions()
        return self.observation()

    def _supported_actions(self):
        if self._terminal_reason is not None or self._state.settler is None:
            return {}
        sc=self._scenario
        state=self._state
        unit=state.settler
        actions={}
        for i in range(len(DIRECTIONS)):
            target=adjacent(unit.xy,sc.coordinate_layout,i)
            if world.movement_reason(sc,state,target) is None:
                edge=sc.edges[unit.xy][target]
                actions[ACTION_IDS[i]]=dict(action="move",to=target,cost=edge.cost)
        if state.turn<sc.last_turn:
            actions["WAIT"]=dict(action="wait")
        if world.can_found(sc,state) is None:
            actions["FOUND"]=dict(action="found")
        return actions

    def _finish_if_no_actions(self):
        # The final turn is inclusive: a still-legal move/found is not cut off.
        if self._terminal_reason is None and not self._supported_actions():
            self._terminal_reason="turn_limit"

    def observation(self):
        sc=self._scenario
        state=self._state
        supported=self._supported_actions()
        unit=state.settler
        # Coordinates, evidence identifiers, owners and terrain of hidden plots
        # are not passed to the policy. Legal-action mask is the engine's gate,
        # not an explanation that could disclose a hidden blocking city.
        known={xy:t for xy,t in sc.tiles.items() if t.visible}
        visible_cities=[]
        city_owner={}
        for c in state.cities:
            if c.xy in known:
                visible_cities.append(dict(xy=c.xy,owner=c.owner,founded_turn=c.founded_turn))
                city_owner[c.xy]=c.owner
        return dict(schema=ACTION_SCHEMA,simulation_only=True,
                    coordinate_layout=sc.coordinate_layout,player=sc.player,turn=state.turn,
                    last_turn=sc.last_turn,movement_units=sc.movement_units,
                    settler=None if unit is None else dict(id=unit.id,owner=unit.owner,xy=unit.xy,
                         moves_remaining=unit.moves,max_moves=unit.max_moves),
                    visible_target=sc.target if sc.target in known else None,
                    visible_tiles=[dict(xy=xy,terrain=t.terrain,safe=t.safe,occupied=t.occupied,
                                        owner=city_owner.get(xy,t.owner)) for xy,t in sorted(known.items())],
                    visible_cities=sorted(visible_cities,key=lambda c:c["xy"]),
                    own_city_count=world.counts(sc,state)["owned_cities"],
                    action_ids=ACTION_IDS,legal_action_mask=tuple(x in supported for x in ACTION_IDS),
                    movement_costs=tuple(supported.get(x,{}).get("cost") for x in ACTION_IDS),
                    terminated=self._terminal_reason=="city_founded",
                    truncated=self._terminal_reason=="turn_limit")

    def step(self,action_id):
        """Apply at most one legal primitive, or return the unchanged observation."""
        before=self._state
        supported=self._supported_actions()
        if self._terminal_reason is not None:
            return self._result(0,accepted=False,reason="episode_finished")
        if not isinstance(action_id,str) or action_id not in ACTION_IDS:
            return self._result(0,accepted=False,reason="unknown_action")
        if action_id not in supported:
            return self._result(0,accepted=False,reason="masked_action")
        action={key:v for key,v in supported[action_id].items() if key!="cost"}
        after,event=world.step(self._scenario,before,action)
        self._state=after
        if event["action"]=="found":
            self._terminal_reason="city_founded"
        else:
            self._finish_if_no_actions()
        return self._result(int(event["action"]=="found"),accepted=True,action_id=action_id,
                            event=event)

    def _result(self,reward,**info):
        info=dict(info,terminal_reason=self._terminal_reason)
        return (self.observation(),reward,self._terminal_reason=="city_founded",
                self._terminal_reason=="turn_limit",info)


def run_external(env,actions):
    """Explicit test driver; policy can be any iterable of stable action IDs."""
    start=env.reset()
    decisions=[]
    for action_id in actions:
        obs,reward,terminated,truncated,info=env.step(action_id)
        decisions.append(dict(action_id=action_id,reward=reward,terminated=terminated,truncated=truncated,**{
            "accepted":info["accepted"],"turn":obs["turn"],
            "settler_xy":obs["settler"]["xy"] if obs["settler"] else None,
            "own_city_count":obs["own_city_count"],"terminal_reason":info["terminal_reason"],
            "event":info.get("event"),"reason":info.get("reason")}))
        if truncated or terminated:
            break
    end=env.observation()
    return dict(start=start,decisions=decisions,end=end,
                outcome="city_founded" if end["terminated"] else (
                    "turn_limit" if end["truncated"] else "controller_stopped"))


def demo():
    row=copy.deepcopy(world.demo())
    row.update(map_id="synthetic-policy-control-fork",last_turn=11)
    row["tiles"].append(dict(xy=(0,1),terrain="land",visible=True,safe=True,occupied=False,
                             owner=-1,founding_observed_legal=False,evidence="synthetic-detour-tile"))
    row["edges"].append(dict(**{"from":(0,0),"to":(0,1)},cost=1,legal=True,
                             evidence="synthetic-side-edge"))
    env=UnitEnv.from_row(row)
    open_corridor=("MOVE_D0","MOVE_D0","WAIT","MOVE_D0","WAIT","MOVE_D0","FOUND")
    side_branch=("MOVE_D5","WAIT","WAIT")
    return dict(schema="civ6-headless-unit-policy-demo-v1",simulation_only=True,training_labels=False,
                native_evidence_validated=False,policy_in_env=False,controller="external_scripted",
                comparison={"corridor":run_external(env,open_corridor),
                            "side_branch":run_external(env,side_branch)})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario",type=Path,nargs="?")
    p.add_argument("--actions",type=Path,help="JSON list of caller-selected discrete IDs")
    p.add_argument("--demo",action="store_true")
    args=p.parse_args()
    if args.demo and (args.scenario or args.actions) or not args.demo and not (args.scenario and args.actions):
        p.error("choose --demo or supply a scenario and --actions")
    try:
        if args.demo:
            result=demo()
        else:
            row=json.loads(args.scenario.read_text(encoding="utf-8-sig"))
            policy=json.loads(args.actions.read_text(encoding="utf-8-sig"))
            world.require(isinstance(policy,list) and len(policy)<=512,"expected bounded JSON action array")
            result=dict(schema="civ6-headless-unit-policy-run-v1",simulation_only=True,
                        training_labels=False,native_evidence_validated=False,
                        policy_in_env=False,controller="external_scripted",
                        replay=run_external(UnitEnv.from_row(row),policy))
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,TypeError,OSError,KeyError,AttributeError) as exc:
        print(f"Unsupported unit scenario or controller: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
