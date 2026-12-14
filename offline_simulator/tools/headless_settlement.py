"""Offline evidence-gated movement and founding for one tracked Civ VI settler."""
import argparse
from dataclasses import dataclass, replace
import hashlib
import heapq
from itertools import count
import json
from pathlib import Path
import re
import sys
from types import MappingProxyType


SCHEMA="civ6-settlement-scenario-v1"
LAYOUTS=("axial","odd-r","even-r")
MOVEMENT_SUBSET="visible_safe_land_only_no_wrap"


def require(ok,message):
    if not ok:
        raise ValueError(message)


def number(value,field,low=0,high=1000000):
    require(type(value) is int and low<=value<=high,f"{field}: invalid integer")
    return value


def flag(value,field):
    require(type(value) is bool,f"{field}: expected boolean")
    return value


def text(value,field):
    require(isinstance(value,str) and value and value==value.strip(),f"{field}: missing identifier")
    return value


def coordinates(value):
    require(isinstance(value,(tuple,list)) and len(value)==2,"coordinate must be [x,y]")
    return tuple(number(x,"coordinate",-10000,10000) for x in value)


def axial(xy,layout):
    x,y=xy
    if layout=="odd-r":
        return x-(y-(y&1))//2,y
    if layout=="even-r":
        return x-(y+(y&1))//2,y
    return x,y


def distance(a,b,layout):
    q,r=axial(a,layout)
    s,t=axial(b,layout)
    dx,dy=q-s,r-t
    return (abs(dx)+abs(dy)+abs(dx+dy))//2


@dataclass(frozen=True)
class Tile:
    xy:tuple
    terrain:str
    visible:bool
    safe:bool
    occupied:bool
    owner:int
    founding_observed_legal:bool
    evidence:str


@dataclass(frozen=True)
class Edge:
    target:tuple
    cost:int
    evidence:str


@dataclass(frozen=True)
class City:
    id:str
    xy:tuple
    owner:int
    founded_by:int
    founded_turn:int|None
    evidence:str


@dataclass(frozen=True)
class Unit:
    id:str
    xy:tuple
    owner:int
    moves:int
    max_moves:int


@dataclass(frozen=True)
class Scenario:
    source:str
    fingerprint:str
    map_id:str
    parent_sha256:str|None
    coordinate_layout:str
    movement_units:str
    last_turn:int
    city_min_distance:int
    city_census_complete:bool
    player:int
    target:tuple
    tiles:object
    edges:object


@dataclass(frozen=True)
class State:
    turn:int
    settler:Unit|None
    cities:tuple


def load_row(row):
    require(row.get("schema")==SCHEMA,"expected explicit settlement scenario, not historical checkpoint JSONL")
    source=row["source"]
    require(source in ("synthetic","captured"),"scenario source must be synthetic or captured")
    parent=row.get("parent_sha256")
    map_id=text(row["map_id"],"map_id")
    if source=="captured":
        require(isinstance(parent,str) and re.fullmatch(r"[a-fA-F0-9]{64}",parent) is not None,
                "captured parent needs a SHA-256")
        require(re.fullmatch(r"-?\d+/-?\d+",map_id) is not None,"captured map needs two seed IDs")
        text(row["capture_id"],"capture_id")
    else:
        require(parent is None,"synthetic scenario must not assert native save provenance")
    layout=row["coordinate_layout"]
    require(layout in LAYOUTS,"coordinate layout must be explicit axial/odd-r/even-r")
    require(row.get("movement_subset")==MOVEMENT_SUBSET,
            "wrapped geometry, unseen or hostile traversal, and dynamic terrain are not supported")
    player=number(row["player"],"player",0,63)
    start=number(row["start_turn"],"start turn")
    end=number(row["last_turn"],"last turn",start,start+40)
    spacing=number(row["city_min_distance"],"minimum supported city spacing",4,8)
    census=flag(row["city_census_complete"],"city_census_complete")
    units=text(row["movement_units"],"movement_units")
    u=row["settler"]
    maximum=number(u["max_moves"],"max moves",1,1000)
    unit=Unit(text(u["id"],"settler id"),coordinates(u["xy"]),
              number(u["owner"],"settler owner",0,63),
              number(u["moves_remaining"],"remaining moves",0,maximum),maximum)
    require(u.get("type")=="UNIT_SETTLER" and unit.owner==player,
            "tracked unit must be this player's actual settler")
    text(u["evidence"],"settler observation id")
    tiles={}
    require(isinstance(row["tiles"],list) and 1<=len(row["tiles"])<=256,"tiles must be a 1..256 list")
    for item in row["tiles"]:
        xy=coordinates(item["xy"])
        terrain=text(item["terrain"],"terrain")
        require(xy not in tiles,"duplicate tile coordinates")
        visible=flag(item["visible"],"visible")
        found=flag(item["founding_observed_legal"],"founding_observed_legal")
        require(not found or (visible and terrain=="land"),"founding evidence cannot be hidden or unsupported")
        tiles[xy]=Tile(xy,terrain,visible,flag(item["safe"],"safe"),flag(item["occupied"],"occupied"),
                       number(item["owner"],"tile owner",-1,63),found,text(item["evidence"],"tile evidence id"))
    allowed_edges={}
    require(isinstance(row["edges"],list) and len(row["edges"])<=1536,"invalid edge list")
    for item in row["edges"]:
        a,b=coordinates(item["from"]),coordinates(item["to"])
        require(a in tiles and b in tiles and distance(a,b,layout)==1,"edge is not a recorded adjacent hex")
        require(flag(item["legal"],"edge legal"),"omit blocked edges instead of declaring them traversable")
        edges=allowed_edges.setdefault(a,{})
        require(b not in edges,"duplicate directed edge")
        edges[b]=Edge(b,number(item["cost"],"edge cost",1,maximum),text(item["evidence"],"edge evidence id"))
    cities=[]
    require(isinstance(row["cities"],list) and 1<=len(row["cities"])<=128,"invalid city list")
    for item in row["cities"]:
        xy=coordinates(item["xy"])
        city_id=text(item["id"],"city id")
        owner=number(item["owner"],"owner",0,63)
        founder=number(item["founded_by"],"founded_by",0,63)
        require(all(c.id!=city_id and c.xy!=xy for c in cities),"duplicate city identity or location")
        if xy in tiles:
            require(tiles[xy].owner==owner and tiles[xy].terrain=="land",
                    "existing city/tile ownership or terrain differs")
        city_turn=item.get("founded_turn")
        if city_turn is not None:
            number(city_turn,"prior city founded turn",0,start)
        cities.append(City(city_id,xy,owner,founder,city_turn,text(item["evidence"],"city evidence id")))
    require(any(c.owner==player for c in cities),"expected at least one existing owned city")
    target=coordinates(row["target"])
    require(unit.xy in tiles and target in tiles,"missing observed origin or target tile")
    origin=tiles[unit.xy]
    require(origin.visible and origin.safe and origin.terrain=="land" and origin.owner in (-1,player),
            "tracked unit starts outside supported known land")
    fingerprint=hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":"),
                                         allow_nan=False).encode()).hexdigest()
    sc=Scenario(source,fingerprint,map_id,parent,layout,units,end,spacing,census,player,target,
                MappingProxyType(tiles),MappingProxyType({k:MappingProxyType(v) for k,v in allowed_edges.items()}))
    return sc,State(start,unit,tuple(cities))


def can_found(sc,state):
    u=state.settler
    if u is None:
        return "settler_consumed"
    if u.xy!=sc.target:
        return "not_at_explicit_target"
    tile=sc.tiles[u.xy]
    if not tile.visible or not tile.safe or tile.occupied or tile.terrain!="land":
        return "target_unsupported_blocked_or_hidden"
    if tile.owner!=-1 or any(c.xy==u.xy for c in state.cities):
        return "target_not_unowned"
    if u.moves<=0:
        return "no_movement_remaining_to_found"
    if not sc.city_census_complete:
        return "city_spacing_census_unknown"
    if any(distance(c.xy,u.xy,sc.coordinate_layout)<sc.city_min_distance for c in state.cities):
        return "city_spacing_violation"
    if not tile.founding_observed_legal:
        return "founding_legality_not_observed"
    return None


def movement_reason(sc,state,target):
    u=state.settler
    if u is None:
        return "settler_consumed"
    if distance(u.xy,target,sc.coordinate_layout)!=1:
        return "not_adjacent_no_teleport"
    tile=sc.tiles.get(target)
    if tile is None or not tile.visible:
        return "blind_or_unobserved_plot"
    if not tile.safe or tile.occupied or tile.owner not in (-1,u.owner) or tile.terrain!="land":
        return "blocked_ownership_terrain_or_threat"
    edge=sc.edges.get(u.xy,{}).get(target)
    if edge is None:
        return "directed_edge_not_observed_legal"
    if u.moves<edge.cost:
        return "insufficient_movement_budget"
    return None


def counts(sc,state):
    return dict(owned_cities=sum(c.owner==sc.player for c in state.cities),
                self_founded_owned_cities=sum(c.owner==c.founded_by==sc.player for c in state.cities))


def step(sc,state,action):
    u=state.settler
    require(u is not None and u.owner==sc.player,"tracked settler consumed or no longer owned")
    kind=action["action"]
    if kind=="move":
        target=coordinates(action["to"])
        error=movement_reason(sc,state,target)
        require(error is None,error)
        edge=sc.edges[u.xy][target]
        later=replace(state,settler=replace(u,xy=target,moves=u.moves-edge.cost))
        out=dict(action=kind,turn=state.turn,unit=u.id,from_xy=u.xy,to_xy=target,
                 movement_cost=edge.cost,moves_before=u.moves,moves_after=later.settler.moves,
                 evidence=edge.evidence)
    elif kind=="wait":
        require(state.turn<sc.last_turn,"turn horizon reached")
        later=replace(state,turn=state.turn+1,settler=replace(u,moves=u.max_moves))
        out=dict(action=kind,from_turn=state.turn,turn=later.turn,unit=u.id,xy=u.xy,
                 moves_before=u.moves,moves_after=u.max_moves)
    elif kind=="found":
        error=can_found(sc,state)
        require(error is None,error)
        ident=f"sim-city:{u.id}:{state.turn}:{u.xy[0]}:{u.xy[1]}"
        require(all(c.id!=ident for c in state.cities),"new city identity collision")
        city=City(ident,u.xy,u.owner,u.owner,state.turn,sc.tiles[u.xy].evidence)
        later=replace(state,settler=None,cities=state.cities+(city,))
        out=dict(action=kind,turn=state.turn,unit=u.id,city_id=ident,xy=u.xy,city_owner=u.owner,
                 center_plot_owner_after=u.owner,founder=u.owner,settler_consumed=True,
                 evidence=city.evidence,**counts(sc,later))
    else:
        raise ValueError("unsupported action")
    return later,out


def search(sc,initial):
    """Find the earliest supported founding route; never expands hidden tiles."""
    ids=count()
    frontier=[(initial.turn,0,next(ids),initial,())]
    visited=set()
    while frontier:
        _turn,length,_,state,path=heapq.heappop(frontier)
        u=state.settler
        key=(state.turn,u.xy,u.moves)
        if key in visited:
            continue
        visited.add(key)
        if len(visited)>100000:
            raise ValueError("bounded search exhausted; no result claimed")
        if can_found(sc,state) is None:
            later,out=step(sc,state,{"action":"found"})
            return later,path+(out,)
        moves=[dict(action="move",to=point) for point in sorted(sc.edges.get(u.xy,{}))
               if movement_reason(sc,state,point) is None]
        if state.turn<sc.last_turn:
            moves.append(dict(action="wait"))
        for action in moves:
            future,event=step(sc,state,action)
            heapq.heappush(frontier,(future.turn,length+1,next(ids),future,path+(event,)))
    return initial,()


def report(sc,initial,actions=None):
    if actions is None:
        end,route=search(sc,initial)
        route=list(route)
    else:
        require(isinstance(actions,list) and len(actions)<=500,"too many replay actions")
        end=initial
        route=[]
        for action in actions:
            end,event=step(sc,end,action)
            route.append(event)
    city=next((e for e in route if e["action"]=="found"),None)
    return dict(schema="civ6-settlement-surrogate-report-v1",simulation_only=True,
                training_labels=False,native_evidence_validated=False,
                input_source=sc.source,scenario_sha256=sc.fingerprint,parent_sha256=sc.parent_sha256,
                map_id=sc.map_id,coordinate_layout=sc.coordinate_layout,movement_units=sc.movement_units,
                result="city_founded" if city else "no_supported_founding_route" if actions is None else "replay_not_founded",
                original=counts(sc,initial),end=counts(sc,end),founded_city=city,trajectory=route,
                limitations=["One existing settler only; no fog reveal, combat, enemy turns, terrain changes, or wrapping",
                             "Explicit strict edge budgets; no native last-point cost exceptions or implicit paths",
                             "Frozen city census and ownership; only the center is claimed; no expansion yield modeled",
                             "Evidence references are validated structurally, not verified against the native engine"])


def inspect_native(path,slot):
    """Audit only what an archival event stream actually recorded."""
    attempts={}
    completed=[]
    for number_,line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(),1):
        if not line.strip():
            continue
        item=json.loads(line)
        if item.get("slot")!=slot or item.get("arm") not in ("baseline","challenger"):
            continue
        arm=item["arm"]
        key=(arm,item.get("plan"),item.get("sha"))
        stage=item.get("stage")
        if stage=="loading":
            attempts[key]=[]
        if key not in attempts:
            continue
        attempts[key].append((number_,item))
        if stage=="endpoint":
            prior=attempts.pop(key)
            matches=[(ln,r) for ln,r in prior if r.get("stage")=="settler_tracking"
                     and r.get("turn")==item.get("second_city_turn") and r.get("founded") is True
                     and r.get("action")=="found_requested"]
            if len(matches)!=1:
                continue
            line_no,found=matches[0]
            uid=found.get("unit")
            frames=[dict(line=ln,turn=r["turn"],xy=[r["x"],r["y"]],moves=r["moves"],action=r["action"])
                    for ln,r in prior if ln<=line_no and r.get("stage")=="settler_tracking" and r.get("unit")==uid]
            require(frames and all(a["turn"]<=b["turn"] for a,b in zip(frames,frames[1:])),
                    "native settler snapshots are out of sequence")
            completed.append(dict(arm=arm,plan=key[1],save_sha256=key[2],unit=uid,
                                  found_turn=found["turn"],found_xy=[found["x"],found["y"]],
                                  owned_founding_record_line=line_no,
                                  city_id=found.get("city_id"),snapshots=frames,
                                  endpoint_owned_cities=item.get("cities"),path_verified=False))
    require(completed,"no endpoint with unambiguous recorded founding confirmation")
    require(len({r["arm"] for r in completed})==len(completed),
            "multiple completed attempts per arm; select an unambiguous archive before comparing")
    return dict(schema="civ6-native-settlement-archive-audit-v1",source="archived_native_log",
                slot=slot,observed_endpoints=completed,full_movement_replay=False,
                limitations=["Resident city ownership was checked at founding by the historical controller.",
                             "Snapshots are intermittent; no invented intermediate positions, terrain, "
                             "movement costs, or unrecorded city IDs."])


def demo():
    points=[(0,0),(1,0),(2,0),(3,0),(4,0),(2,1)]
    tiles=[dict(xy=p,terrain="land",visible=(p!=(2,1)),safe=True,occupied=False,
                owner=0 if p==(0,0) else -1,founding_observed_legal=p==(4,0),
                evidence="synthetic-plot:"+str(p)) for p in points]
    edges=[dict(**{"from":a,"to":b},cost=c,legal=True,evidence=f"synthetic-edge-{i}")
           for i,(a,b,c) in enumerate([((0,0),(1,0),1),((1,0),(2,0),1),
                                       ((2,0),(3,0),2),((3,0),(4,0),1)])]
    return dict(schema=SCHEMA,source="synthetic",map_id="synthetic-four-hex-route",player=0,
                coordinate_layout="axial",movement_units="whole movement points",
                movement_subset=MOVEMENT_SUBSET,start_turn=9,last_turn=16,target=(4,0),
                city_min_distance=4,city_census_complete=True,tiles=tiles,edges=edges,
                cities=[dict(id="capital",xy=(0,0),owner=0,founded_by=0,evidence="synthetic-capital")],
                settler=dict(type="UNIT_SETTLER",id="synthetic-settler",xy=(0,0),owner=0,
                             moves_remaining=2,max_moves=2,evidence="synthetic-unit"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario",type=Path,nargs="?")
    p.add_argument("--demo",action="store_true")
    p.add_argument("--inspect-native",type=Path)
    p.add_argument("--slot")
    p.add_argument("--replay",type=Path,help="explicit JSON action list; otherwise earliest supported route")
    args=p.parse_args()
    if sum([bool(args.scenario),args.demo,bool(args.inspect_native)])!=1:
        p.error("choose exactly one scenario, --demo, or --inspect-native")
    if bool(args.inspect_native)!=bool(args.slot) or args.inspect_native and args.replay:
        p.error("native archive audit requires --slot and cannot replay snapshot gaps")
    try:
        if args.inspect_native:
            result=inspect_native(args.inspect_native,args.slot)
        else:
            raw=demo() if args.demo else json.loads(args.scenario.read_text(encoding="utf-8-sig"))
            scenario,initial=load_row(raw)
            actions=json.loads(args.replay.read_text(encoding="utf-8-sig")) if args.replay else None
            result=report(scenario,initial,actions)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,TypeError,OSError,KeyError,AttributeError) as exc:
        print(f"Unsupported settlement evidence or action: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
